# -*- coding: utf-8 -*-
"""第二轮 mock 冒烟：P03/P04/P05/P07/P08，驱动 /api/plans/validate 匿名校验。"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 仓库根目录
DB = ROOT / "database" / "mock" / "DSC5003_Project_SemA_SemB_mock.db"
PORT = 8123


def validate(program_code, term_id, section_ids):
    body = json.dumps({"program_code": program_code, "term_id": term_id,
                       "section_ids": section_ids}).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}/api/plans/validate", data=body,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def brief(payload):
    if "summary" not in payload:
        return payload
    s = payload["summary"]
    issue_counts = {}
    for iss in s.get("issues", []):
        issue_counts[iss["kind"]] = issue_counts.get(iss["kind"], 0) + 1
    return {"credits": s.get("credits"), "courses": s.get("course_count"),
            "conflicts": s.get("conflict_count"), "issues": issue_counts,
            "issue_messages": [i["message"] for i in s.get("issues", [])]}


def main():
    proc = subprocess.Popen(
        [sys.executable, "-m", "backend.server", "--db", str(DB), "--port", str(PORT)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/meta", timeout=1)
                break
            except Exception:
                time.sleep(0.2)

        print("== P03 先修课缺失（term 2: CS6290 CP1+TP1）==")
        st, r = validate("MSDS1", 2, [22, 23])
        print(st, json.dumps(brief(r), ensure_ascii=False))
        # 先修课提示原文
        for sec in r.get("sections", []):
            for iss in sec.get("issues", []):
                print("  issue:", json.dumps(iss, ensure_ascii=False))
        print("summary 原文:", json.dumps(r.get("summary", {}), ensure_ascii=False))

        print("\n== P04 学分超限（term 1: 8 门 24 学分）==")
        st, r = validate("MSDS1", 1, [1, 3, 6, 7, 12, 14, 15, 17])
        print(st, json.dumps(brief(r), ensure_ascii=False))

        print("\n== P05 跨学期去重（拆两次：term 1 CS5285 CA1 / term 2 CS6290 CP1+TP1）==")
        st, r1 = validate("MSDS1", 1, [18])
        print("Sem A:", st, json.dumps(brief(r1), ensure_ascii=False))
        st, r2 = validate("MSDS1", 2, [22, 23])
        print("Sem B:", st, json.dumps(brief(r2), ensure_ascii=False))

        print("\n== P07 对比方案A（term 2）==")
        st, r7 = validate("MSDS1", 2, [30, 20, 25, 28])
        print(st, json.dumps(brief(r7), ensure_ascii=False))
        print("\n== P08 对比方案B（term 2）==")
        st, r8 = validate("MSDS1", 2, [31, 21, 24, 26, 36])
        print(st, json.dumps(brief(r8), ensure_ascii=False))

        print("\n== P07 vs P08 集合差异（后端无 compare 端点，脚本侧比对）==")
        def course_map(resp):
            out = {}
            for sec in resp.get("sections", []):
                out.setdefault(sec["course_code"], []).append(
                    (sec["section_id"], sec.get("section_code")))
            return out
        m7, m8 = course_map(r7), course_map(r8)
        for code in sorted(set(m7) | set(m8)):
            a, b = m7.get(code), m8.get(code)
            if a != b:
                print(f"  {code}: P07={a} -> P08={b}")
        for code in sorted(set(m7) & set(m8)):
            if m7[code] == m8[code]:
                print(f"  {code}: 不变 {m8[code]}")
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()
