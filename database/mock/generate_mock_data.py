# -*- coding: utf-8 -*-
"""
DSC5003 小组项目 - 阶段一模拟测试数据生成脚本（成员五交付）

用途：
    在成员一交付的干净数据库基础上，注入模拟的选课方案（plan / plan_course）、
    分析快照（analysis_snapshot）与数据问题记录（data_issue），
    供成员2/3 的后端规则引擎、成员4 的前端界面联调测试使用。

原则：
    1. 不修改成员一原始库 DSC5003_Project_SemA_SemB.db，输出副本 *_mock.db；
    2. 所有班次均按 (course_code, section_code) 从库内实时解析 section_id，
       成员一更新库结构后重跑本脚本即可自动对齐；
    3. 幂等：重复运行会先清空本脚本负责的表再重新写入；
    4. 同步导出 DSC5003_mock_data.sql，便于代码评审与手动核验。

运行：
    python generate_mock_data.py
"""

import hashlib
import json
import shutil
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
# 成员一原始库默认放在同级 ../成员一交付/ 下；如已合并进仓库 database/ 目录，改这里即可
CANDIDATES = [
    BASE_DIR / "DSC5003_Project_SemA_SemB.db",
    BASE_DIR.parent / "DSC5003_Project_SemA_SemB.db",
    BASE_DIR.parent / "成员一交付" / "DSC5003_Project_SemA_SemB.db",
    BASE_DIR.parent / "database" / "DSC5003_Project_SemA_SemB.db",
]
SRC = next((p for p in CANDIDATES if p.exists()), None)
if SRC is None:
    sys.exit("找不到成员一原始数据库，请把 DSC5003_Project_SemA_SemB.db 放到脚本旁或 ../成员一交付/ 下")

DST = BASE_DIR / "DSC5003_Project_SemA_SemB_mock.db"
SQL_OUT = BASE_DIR / "DSC5003_mock_data.sql"
PROGRAM_ID = 1  # MSDS-2026/27，库内唯一项目

# ---------------------------------------------------------------------------
# 本地方案归属补丁（镜像仓库 database/migrations/0001_local_plans.sql，成员1已会签 app_user 口径）
# 成员1 正式合并后，基线库自带 app_user / plan.owner_id / plan.term_id，本段自动跳过
# ---------------------------------------------------------------------------
SCHEMA_PATCH = """
CREATE TABLE app_user (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    student_no    VARCHAR(20)  NOT NULL UNIQUE,
    display_name  VARCHAR(100) NOT NULL,
    password_hash TEXT         NOT NULL
);
ALTER TABLE plan ADD COLUMN owner_id INTEGER REFERENCES app_user(user_id) ON DELETE RESTRICT;
ALTER TABLE plan ADD COLUMN term_id INTEGER REFERENCES academic_term(term_id);
CREATE INDEX idx_plan_owner_term ON plan (owner_id, term_id);
"""

# 演示账号；口令哈希必须与 backend.server 的格式一致（salt_hex:scrypt_hex），
# 否则 mock 库中 demo 账号无法登录（ISS-006）。密码同账号名，见 README 快速开始。
def _demo_hash(student_no: str) -> str:
    salt = hashlib.sha256(f"dsc5003-{student_no}".encode()).digest()[:16]
    digest = hashlib.scrypt(student_no.encode("utf-8"), salt=salt, n=2**14, r=8, p=1).hex()
    return salt.hex() + ":" + digest


DEMO_USERS = [
    (1, "demo001", "演示学生 A（稳妥派）", _demo_hash("demo001")),
    (2, "demo002", "演示学生 B（压力测试）", _demo_hash("demo002")),
    (3, "demo003", "演示学生 C（Sem B 规划）", _demo_hash("demo003")),
]

# ---------------------------------------------------------------------------
# 模拟选课方案：8 个 plan，覆盖后端规则引擎需要的典型与边界场景
# ---------------------------------------------------------------------------
# selection_status 取值由表 CHECK 约束限定：selected（已选）/ candidate（备选）
PLANS = [
    {
        "id": 1,
        "owner": 1,  # 归属 app_user：P01–P03→demo001，P04–P05→demo002，P06–P08→demo003
        "name": "P01-稳妥核心路线（无冲突基准）",
        "notes": "Sem A 三门核心课，时间互不冲突，作为回归测试基准。含一条 candidate（备选）记录。",
        "created_at": "2026-11-15T10:00:00",
        "items": [
            ("DSC5001", "C61", "selected"),
            ("DSC5002", "C61", "selected"),
            ("DSC5003", "C62", "selected"),
            ("DSC6013", "C61", "candidate"),
        ],
    },
    {
        "id": 2,
        "owner": 1,
        "name": "P02-时间冲突压力测试",
        "notes": "DSC5002 两个班次 + CS5285 CA2 均为周五 19:00-21:50，且同课双选，应触发冲突与重复选课警告。",
        "created_at": "2026-11-15T10:05:00",
        "items": [
            ("DSC5002", "C61", "selected"),
            ("DSC5002", "C62", "selected"),
            ("CS5285", "CA2", "selected"),
        ],
    },
    {
        "id": 3,
        "owner": 1,
        "name": "P03-先修课缺失测试",
        "notes": "直接选 CS6290（先修 CS5285），方案内无 CS5285 记录，应触发先修课不满足警告。",
        "created_at": "2026-11-15T10:10:00",
        "items": [
            ("CS6290", "CP1", "selected"),
            ("CS6290", "TP1", "selected"),
        ],
    },
    {
        "id": 4,
        "owner": 2,
        "name": "P04-学分超限测试",
        "notes": "Sem A 8 门课共 24 学分，超过常见单学期上限，用于学分上限规则测试；时间刻意互不冲突，隔离变量。",
        "created_at": "2026-11-15T10:15:00",
        "items": [
            ("DSC5001", "C61", "selected"),
            ("DSC5002", "C61", "selected"),
            ("DSC5003", "C62", "selected"),
            ("DSC6004", "C01", "selected"),
            ("DSC6011", "C61", "selected"),
            ("DSC6013", "C61", "selected"),
            ("DSC6016", "C61", "selected"),
            ("DSC6018", "C61", "selected"),
        ],
    },
    {
        "id": 5,
        "owner": 2,
        "name": "P05-CP/TP学分去重测试",
        "notes": "Sem A 先修 CS5285 + Sem B CS6290 CP1(3学分)+TP1(0学分)。课程累计学分应为 3+3=6，不得把 TP1 计为独立课程。",
        "created_at": "2026-11-15T10:20:00",
        "items": [
            ("CS5285", "CA1", "selected"),
            ("CS6290", "CP1", "selected"),
            ("CS6290", "TP1", "selected"),
        ],
    },
    {
        "id": 6,
        "owner": 3,
        "name": "P06-无固定Meeting课程测试",
        "notes": "DSC6002 D61 无固定 Meeting，time_slots 应为空数组且不参与冲突检测；搭配一门有固定时间的课验证混合场景。",
        "created_at": "2026-11-15T10:25:00",
        "items": [
            ("DSC6002", "D61", "selected"),
            ("CS5487", "C61", "selected"),
        ],
    },
    {
        "id": 7,
        "owner": 3,
        "name": "P07-多方案对比A（Sem B）",
        "notes": "与 P08 覆盖相同课程的不同班次，供方案对比 API 测试。含一条 candidate（备选）记录。",
        "created_at": "2026-11-16T09:00:00",
        "items": [
            ("DSC6001", "C61", "selected"),
            ("CS5487", "C01", "selected"),
            ("CS6493", "CP1", "selected"),
            ("CS6493", "TP1", "selected"),
            ("DSC6007", "C01", "candidate"),
        ],
    },
    {
        "id": 8,
        "owner": 3,
        "name": "P08-多方案对比B（Sem B）",
        "notes": "与 P07 同课不同班，供方案对比 API 测试。",
        "created_at": "2026-11-16T09:05:00",
        "items": [
            ("DSC6001", "C62", "selected"),
            ("CS5487", "C61", "selected"),
            ("CS6493", "CA1", "selected"),
            ("CS6493", "TA1", "selected"),
            ("DSC6007", "C01", "selected"),
        ],
    },
]

DATA_ISSUES = [
    # (source_id, issue_type, related_table, related_key, description, issue_status, resolution_note)
    (2, "other", "meeting", "CS6290-CP1",
     "AIMS 同一时间段同时显示两处教室（CMC M3017 / YEUNG LT-8），已按一对多关系原样保留，不能推测学生需同时到两间教室。",
     "open", None),
    (2, "missing", "section", "CS6290-*",
     "Semester B 各班 delivery_mode 未定；AIMS 的 WEB=Y 标记不能解读为线上教学。",
     "open", None),
    (2, "invalid", "section_program_access", "DSC8014-*",
     "DSC8014 在 Sem B 无明确 MSDS1 可选班次，资格查询不得将其混入 MSDS1 结果。",
     "resolved", "已在 v_msds1_2026_27_sem_b 视图中按 programmes_allowed 过滤，2026-11-10 只读核验通过。"),
]


def resolve_section(cur, course_code, section_code):
    row = cur.execute(
        """SELECT s.section_id, t.term_id FROM section s
           JOIN term_offering t ON s.offering_id = t.offering_id
           WHERE t.course_code = ? AND s.section_code = ?""",
        (course_code, section_code),
    ).fetchone()
    if row is None:
        raise ValueError(f"库中找不到班次 {course_code} {section_code}，成员一的库可能已更新")
    return row[0], row[1]


def resolve_section_id(cur, course_code, section_code):
    return resolve_section(cur, course_code, section_code)[0]


def plan_term_id(cur, plan):
    terms = {resolve_section(cur, course_code, section_code)[1]
             for course_code, section_code, status in plan["items"] if status == "selected"}
    return terms.pop() if len(terms) == 1 else None


def q(v):
    """把 Python 值转义成 SQL 字面量，用于导出 .sql 文件。"""
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def main():
    shutil.copy(SRC, DST)
    con = sqlite3.connect(DST)
    cur = con.cursor()

    # 本地方案归属补丁：基线库未含 app_user 时应用
    if not cur.execute("SELECT name FROM sqlite_master WHERE name='app_user'").fetchone():
        cur.executescript(SCHEMA_PATCH)
        print("已应用本地方案归属 Schema 补丁（app_user + plan.owner_id/term_id）")

    sql_lines = [
        "-- DSC5003 阶段一模拟测试数据（成员五交付，由 generate_mock_data.py 生成）",
        "-- 幂等：先清空本脚本负责的表，再重新写入",
        "BEGIN TRANSACTION;",
        "DELETE FROM plan_course;",
        "DELETE FROM plan;",
        "DELETE FROM analysis_snapshot;",
        "DELETE FROM data_issue;",
        "DELETE FROM app_user;",
        "",
    ]

    # ---- app_user 演示账号 ----
    for uid, sno, name, ph in DEMO_USERS:
        cur.execute(
            "INSERT INTO app_user(user_id, student_no, display_name, password_hash) VALUES (?,?,?,?)",
            (uid, sno, name, ph),
        )
        sql_lines.append(
            f"INSERT INTO app_user VALUES ({q(uid)}, {q(sno)}, {q(name)}, {q(ph)});"
        )
    sql_lines.append("")

    # ---- plan / plan_course ----
    for plan in PLANS:
        updated_at = plan["created_at"]
        term_id = plan_term_id(cur, plan)
        cur.execute(
            "INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (?,?,?,?,?,?,?,?)",
            (plan["id"], PROGRAM_ID, plan["name"], plan["notes"], plan["created_at"], updated_at, plan["owner"], term_id),
        )
        sql_lines.append(
            f"INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES "
            f"({q(plan['id'])}, {q(PROGRAM_ID)}, {q(plan['name'])}, {q(plan['notes'])}, {q(plan['created_at'])}, {q(updated_at)}, {q(plan['owner'])}, {q(term_id)});"
        )
        for course_code, section_code, status in plan["items"]:
            sid = resolve_section_id(cur, course_code, section_code)
            cur.execute(
                "INSERT INTO plan_course(plan_id, section_id, selection_status, added_at) VALUES (?,?,?,?)",
                (plan["id"], sid, status, plan["created_at"]),
            )
            sql_lines.append(
                f"INSERT INTO plan_course VALUES ({q(plan['id'])}, {q(sid)}, {q(status)}, {q(plan['created_at'])});  -- {course_code} {section_code}"
            )
    sql_lines.append("")

    # ---- analysis_snapshot：基于刚注入的 mock 数据实时计算，保证与库内一致 ----
    heat = cur.execute(
        """SELECT t.course_code, COUNT(*) AS n
           FROM plan_course pc JOIN section s ON pc.section_id = s.section_id
           JOIN term_offering t ON s.offering_id = t.offering_id
           WHERE pc.selection_status = 'selected'
           GROUP BY t.course_code ORDER BY n DESC, t.course_code"""
    ).fetchall()
    timeslots = cur.execute(
        """SELECT m.day_of_week, COUNT(DISTINCT pc.plan_id || '-' || m.section_id) AS n
           FROM plan_course pc JOIN meeting m ON pc.section_id = m.section_id
           WHERE pc.selection_status = 'selected'
           GROUP BY m.day_of_week ORDER BY m.day_of_week"""
    ).fetchall()
    credits = cur.execute(
        """SELECT plan_id, SUM(credits) FROM (
               SELECT DISTINCT pc.plan_id, t.course_code, c.credits
               FROM plan_course pc
               JOIN section s ON pc.section_id = s.section_id
               JOIN term_offering t ON s.offering_id = t.offering_id
               JOIN course c ON t.course_code = c.course_code
               WHERE pc.selection_status = 'selected'
           ) GROUP BY plan_id ORDER BY plan_id"""
    ).fetchall()

    snapshots = [
        ("选课热度（按课程）", "mock-v1", {"scope": "all_mock_plans", "selection_status": "selected"},
         {"course_selection_counts": [{"course_code": c, "selected": n} for c, n in heat]}),
        ("上课时间段分布（按星期）", "mock-v1", {"scope": "all_mock_plans", "basis": "meeting.day_of_week"},
         {"day_of_week_counts": [{"day_of_week": d, "plan_section_pairs": n} for d, n in timeslots]}),
        ("各方案学分总量（课程去重）", "mock-v1", {"scope": "all_mock_plans", "dedup": "course_code"},
         {"plan_credits": [{"plan_id": p, "total_credits": float(t)} for p, t in credits]}),
    ]
    for name, ver, ctx, metrics in snapshots:
        generated_at = "2026-11-16T12:00:00"
        cur.execute(
            "INSERT INTO analysis_snapshot(snapshot_name, data_version, filter_context, metrics, generated_at) VALUES (?,?,?,?,?)",
            (name, ver, json.dumps(ctx, ensure_ascii=False), json.dumps(metrics, ensure_ascii=False), generated_at),
        )
        sql_lines.append(
            f"INSERT INTO analysis_snapshot(snapshot_name, data_version, filter_context, metrics, generated_at) VALUES "
            f"({q(name)}, {q(ver)}, {q(json.dumps(ctx, ensure_ascii=False))}, {q(json.dumps(metrics, ensure_ascii=False))}, {q(generated_at)});"
        )
    sql_lines.append("")

    # ---- data_issue ----
    for source_id, itype, rtable, rkey, desc, status, note in DATA_ISSUES:
        cur.execute(
            "INSERT INTO data_issue(source_id, issue_type, related_table, related_key, description, issue_status, resolution_note, created_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (source_id, itype, rtable, rkey, desc, status, note, "2026-11-16T12:00:00"),
        )
        sql_lines.append(
            f"INSERT INTO data_issue(source_id, issue_type, related_table, related_key, description, issue_status, resolution_note, created_at) VALUES "
            f"({q(source_id)}, {q(itype)}, {q(rtable)}, {q(rkey)}, {q(desc)}, {q(status)}, {q(note)}, '2026-11-16T12:00:00');"
        )

    sql_lines.append("COMMIT;")
    con.commit()

    # ---- 验证输出 ----
    checks = {
        "plan": 8,
        "plan_course": sum(len(p["items"]) for p in PLANS),
        "analysis_snapshot": 3,
        "data_issue": 3,
        "app_user": 3,
    }
    for table, expect in checks.items():
        actual = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        flag = "OK" if actual == expect else "!! 与预期不符"
        print(f"{table:20s} 行数 = {actual:3d}（预期 {expect}） {flag}")
    con.close()

    SQL_OUT.write_text("\n".join(sql_lines) + "\n", encoding="utf-8")
    print(f"\n已生成: {DST.name}")
    print(f"已生成: {SQL_OUT.name}")


if __name__ == "__main__":
    main()
