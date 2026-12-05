# -*- coding: utf-8 -*-
"""端到端联调（提前轮 2026-11-30）：P01-P08 + 多账号隔离 + CRUD + ICS + 分析接口 + 前端托管。
口径：docs/QA_RUNBOOK.md + docs/INTEGRATION_CHECKLIST.md。环境：mock 库，端口 8123。
"""
import json
import sqlite3
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 仓库根目录
DB = ROOT / "database" / "mock" / "DSC5003_Project_SemA_SemB_mock.db"
PORT = 8123
BASE = f"http://127.0.0.1:{PORT}"

results = []  # (name, ok, detail)


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail) if detail else ""))


def req(method, path, body=None, cookie=None, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    if data:
        r.add_header("Content-Type", "application/json")
    if cookie:
        r.add_header("Cookie", cookie)
    try:
        with urllib.request.urlopen(r) as resp:
            payload = resp.read()
            return resp.status, dict(resp.headers), (payload if raw else json.loads(payload))
    except urllib.error.HTTPError as e:
        payload = e.read()
        try:
            payload = json.loads(payload)
        except Exception:
            pass
        return e.code, dict(e.headers), payload


def login(user):
    st, _, body = req("POST", "/api/session", {"username": user, "password": user})
    assert st == 200, (user, st, body)
    # 后端把 session id 放 cookie；从 Set-Cookie 取
    return body, None


def main():
    proc = subprocess.Popen(
        [sys.executable, "-m", "backend.server", "--db", str(DB), "--port", str(PORT)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"{BASE}/api/meta", timeout=1)
                break
            except Exception:
                time.sleep(0.25)

        # 从 mock 库读方案结构（与验收同一事实来源）
        conn = sqlite3.connect(DB)
        plans = conn.execute("SELECT plan_id, plan_name, owner_id, term_id FROM plan ORDER BY plan_name").fetchall()
        by_name = {}
        for pid, name, owner, term in plans:
            secs = [r[0] for r in conn.execute(
                "SELECT section_id FROM plan_course WHERE plan_id=?", (pid,)).fetchall()]
            by_name[name] = {"id": pid, "owner": owner, "term": term, "sections": secs}
        owners = {r[0]: r[1] for r in conn.execute("SELECT user_id, student_no FROM app_user").fetchall()}
        conn.close()
        demo = {owners[o]: o for o in owners}
        print("plans:", {k: (v["id"], v["owner"], len(v["sections"])) for k, v in by_name.items()})

        # ---- 会话与多账号隔离 ----
        cookies = {}
        for user in ("demo001", "demo002", "demo003"):
            st, hdrs, body = req("POST", "/api/session", {"username": user, "password": user})
            sc = hdrs.get("Set-Cookie") or hdrs.get("set-cookie") or ""
            cookies[user] = sc.split(";")[0]
            check(f"登录 {user}", st == 200 and body.get("username") == user, f"status={st}")
        st, _, _ = req("GET", "/api/plans", cookie=cookies["demo001"])
        check("未隔离基线：demo001 列方案 200", st == 200)

        st, _, body = req("GET", "/api/plans", cookie=cookies["demo001"])
        check("demo001 只见自己 3 个方案", st == 200 and len(body.get("plans", [])) == 3,
              f"got={len(body.get('plans', []))}")
        st, _, body = req("GET", "/api/plans", cookie=cookies["demo002"])
        owner2_expect = sum(1 for v in by_name.values() if v["owner"] == demo["demo002"])
        check("demo002 只见自己方案（P04/P05 共 2 个）", st == 200 and len(body.get("plans", [])) == owner2_expect,
              f"got={len(body.get('plans', []))} expect={owner2_expect}")
        p01 = by_name.get("P01") or by_name.get("plan01") or None
        p01 = p01 or next(v for k, v in by_name.items() if "P01" in k)
        st, _, _ = req("GET", f"/api/plans/{p01['id']}", cookie=cookies["demo002"])
        check("越权读他人方案返回 404", st == 404, f"status={st}")

        # ---- P01 干净基准 ----
        st, body = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p01["term"], "section_ids": p01["sections"]})[0], None
        st, _, r = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p01["term"], "section_ids": p01["sections"]})
        s = r.get("summary", {})
        check("P01 无警告回归基准", st == 200 and s.get("conflict_count") == 0 and not s.get("issues"),
              f"conflicts={s.get('conflict_count')} issues={len(s.get('issues', []))} credits={s.get('credits')}")

        # ---- P02 冲突与双选 ----
        p02 = next(v for k, v in by_name.items() if "P02" in k)
        st, _, r = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p02["term"], "section_ids": p02["sections"]})
        s = r.get("summary", {})
        kinds = {}
        for i in s.get("issues", []):
            kinds[i["kind"]] = kinds.get(i["kind"], 0) + 1
        overlaps = [i for i in s.get("issues", []) if i["kind"] == "overlap"]
        detail_ok = all(i.get("section_ids") and i.get("overlap") for i in overlaps)
        check("P02 时间冲突 ×3", kinds.get("overlap") == 3, f"kinds={kinds}")
        check("P02 同课双选警告", kinds.get("duplicate") == 1, f"kinds={kinds}")
        check("P02 冲突含 section_ids 与日期", detail_ok,
              f"sample={overlaps[0] if overlaps else None}")

        # ---- P03 先修 ----
        p03 = next(v for k, v in by_name.items() if "P03" in k)
        st, _, r = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p03["term"], "section_ids": p03["sections"]})
        msgs = " ".join(i["message"] for i in r.get("summary", {}).get("issues", []))
        check("P03 先修不满足警告（须核实口径）", "须核实" in msgs or "先修" in msgs, f"issues={len(r.get('summary', {}).get('issues', []))}")

        # ---- P04 学分上限 ----
        p04 = next(v for k, v in by_name.items() if "P04" in k)
        st, _, r = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p04["term"], "section_ids": p04["sections"]})
        kinds = {i["kind"] for i in r.get("summary", {}).get("issues", [])}
        check("P04 学分上限警告", "credit_limit" in kinds or any("学分" in i["message"] for i in r.get("summary", {}).get("issues", [])),
              f"credits={r.get('summary', {}).get('credits')} kinds={kinds}")

        # ---- P05 跨学期场景：按 runbook 拆两次 validate ----
        p05 = next(v for k, v in by_name.items() if "P05" in k)
        check("P05 term_id 为空属预期（跨学期场景）", p05["term"] is None, f"term={p05['term']}")
        sem_a = [sid for sid in p05["sections"] if sid in (18,)]
        sem_b = [sid for sid in p05["sections"] if sid in (22, 23)]
        st, _, ra = req("POST", "/api/plans/validate",
                        {"program_code": "MSDS1", "term_id": 1, "section_ids": sem_a})
        st2, _, rb = req("POST", "/api/plans/validate",
                         {"program_code": "MSDS1", "term_id": 2, "section_ids": sem_b})
        sa, sb = ra.get("summary", {}), rb.get("summary", {})
        kinds_b = [i["kind"] for i in sb.get("issues", [])]
        check("P05 Sem A 单课 3 学分", st == 200 and sa.get("credits") == 3, f"credits={sa.get('credits')}")
        check("P05 Sem B CP1+TP1 学分按课程去重 = 3（TP1 零学分不计）",
              st2 == 200 and sb.get("credits") == 3, f"credits={sb.get('credits')}")
        check("P05 先修按已知口径提示「须核实」（后端不判定是否已修，登记缺口）",
              "prerequisite" in kinds_b, f"kinds={kinds_b}")

        # ---- P06 无固定时间 ----
        p06 = next(v for k, v in by_name.items() if "P06" in k)
        st, _, r = req("POST", "/api/plans/validate",
                       {"program_code": "MSDS1", "term_id": p06["term"], "section_ids": p06["sections"]})
        secs = r.get("sections", [])
        unsched = [x for x in secs if not x.get("time_slots")]
        check("P06 无固定 Meeting 班次 time_slots 为空", bool(unsched), f"unscheduled={len(unsched)}/{len(secs)}")

        # ---- P07/P08 对比数据 ----
        p07 = next(v for k, v in by_name.items() if "P07" in k)
        p08 = next(v for k, v in by_name.items() if "P08" in k)
        st7, _, d7 = req("GET", f"/api/plans/{p07['id']}", cookie=cookies["demo003"])
        st8, _, d8 = req("GET", f"/api/plans/{p08['id']}", cookie=cookies["demo003"])
        same_course_diff = any(
            sorted(x["section_code"] for x in d7["sections"] if x["course_code"] == c) !=
            sorted(x["section_code"] for x in d8["sections"] if x["course_code"] == c)
            for c in {x["course_code"] for x in d7["sections"]} & {x["course_code"] for x in d8["sections"]})
        check("P07/P08 同课不同班可对比", st7 == 200 and st8 == 200 and same_course_diff)

        # ---- 方案 CRUD ----
        st, _, created = req("POST", "/api/plans",
                             {"program_code": "MSDS1", "term_id": 1, "section_ids": p01["sections"][:1],
                              "plan_name": "QA-CRUD-联调", "notes": ""}, cookie=cookies["demo001"])
        new_id = created.get("plan_id")
        check("CRUD 创建", st in (200, 201) and new_id, f"status={st}")
        st, _, got = req("GET", f"/api/plans/{new_id}", cookie=cookies["demo001"])
        check("CRUD 读取", st == 200 and got.get("plan_name") == "QA-CRUD-联调")
        st, _, _ = req("PUT", f"/api/plans/{new_id}",
                       {"program_code": "MSDS1", "term_id": 1, "section_ids": p01["sections"][:1],
                        "plan_name": "QA-CRUD-联调-v2", "notes": "updated"}, cookie=cookies["demo001"])
        st2, _, got2 = req("GET", f"/api/plans/{new_id}", cookie=cookies["demo001"])
        check("CRUD 更新改名", st == 200 and got2.get("plan_name") == "QA-CRUD-联调-v2", f"put={st}")
        st, _, _ = req("DELETE", f"/api/plans/{new_id}", cookie=cookies["demo001"])
        st2, _, _ = req("GET", f"/api/plans/{new_id}", cookie=cookies["demo001"])
        check("CRUD 删除后 404", st == 200 and st2 == 404, f"del={st} get={st2}")

        # ---- ICS ----
        st, hdrs, ics = req("GET", f"/api/plans/{p01['id']}/calendar.ics", cookie=cookies["demo001"], raw=True)
        text = ics.decode("utf-8", "replace")
        ctype = hdrs.get("Content-Type", "")
        check("ICS content-type 正确", st == 200 and "calendar" in ctype, ctype)
        check("ICS 以 END:VCALENDAR 收尾", text.rstrip().endswith("END:VCALENDAR"))
        vevents = text.count("BEGIN:VEVENT")
        check("ICS 事件覆盖教学周（逐周展开）", vevents >= len(p01["sections"]),
              f"VEVENTs={vevents}")
        st, _, ics6 = req("GET", f"/api/plans/{p06['id']}/calendar.ics", cookie=cookies["demo003"], raw=True)
        t6 = ics6.decode("utf-8", "replace")
        check("P06 无固定时间课程不生成 VEVENT", "DSC6002" not in t6 and t6.count("BEGIN:VEVENT") >= 0,
              f"VEVENTs={t6.count('BEGIN:VEVENT')}")

        # ---- 分析接口 ----
        st, _, ov = req("GET", "/api/analytics/overview?academic_year=2026%2F2027&term=Semester+A&program_code=MSDS1&category=core")
        check("overview category 过滤 200", st == 200 and ov.get("course_count", 0) > 0,
              f"courses={ov.get('course_count')}")
        st, _, tc = req("GET", "/api/analytics/term-comparison?academic_year=2026%2F2027&program_code=MSDS1")
        check("term-comparison 两学期齐", st == 200 and len(tc.get("terms", [])) == 2)
        st, _, cp = req("GET", "/api/analytics/capacity?academic_year=2026%2F2027&term=Semester+B&program_code=MSDS1&search=CS6290")
        check("capacity CS6290 = 2 班 80 座", st == 200 and cp.get("section_count") == 2 and cp.get("total_capacity") == 80,
              f"{cp.get('section_count')}班/{cp.get('total_capacity')}座")
        st, _, cpz = req("GET", "/api/analytics/capacity?academic_year=2026%2F2027&term=Semester+A&program_code=MSDS1&search=ZZZNOPE")
        check("capacity 空结果 200 零计数", st == 200 and cpz.get("course_count") == 0 and cpz.get("courses") == [])

        # ---- 前端托管 ----
        st, _, html = req("GET", "/", raw=True)
        page = html.decode("utf-8", "replace")
        check("前端页面托管 + 新区域/图表容器", st == 200 and "unscheduled-wrap" in page
              and "term-comparison-chart" in page and "capacity-chart" in page)
        st, _, js = req("GET", "/app.js", raw=True)
        check("app.js 含图表联动逻辑", st == 200 and "renderCapacity" in js.decode("utf-8", "replace"))

        print("\n===== 汇总 =====")
        fails = [r for r in results if not r[1]]
        print(f"共 {len(results)} 项，PASS {len(results) - len(fails)}，FAIL {len(fails)}")
        for name, _, d in fails:
            print("  FAIL:", name, d)
        return 1 if fails else 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
