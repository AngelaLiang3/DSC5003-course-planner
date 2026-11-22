# -*- coding: utf-8 -*-
"""
对指定数据库加载 validation_views.sql 并输出全部方案的校验报告。
用法：python run_validation.py [数据库路径]
默认库：../../../成员五交付/DSC5003_Project_SemA_SemB_mock.db
"""
import sqlite3
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE.parents[3] / "成员五交付" / "DSC5003_Project_SemA_SemB_mock.db"

con = sqlite3.connect(DB)
# 用 TEMP 视图加载：连接级生效，不污染数据库文件
sql = (BASE / "validation_views.sql").read_text(encoding="utf-8")
con.executescript(sql.replace("CREATE VIEW ", "CREATE TEMP VIEW "))
cur = con.cursor()

plans = cur.execute("SELECT plan_id, plan_name FROM plan ORDER BY plan_id").fetchall()
print(f"数据库: {DB.name}\n")

for pid, name in plans:
    print(f"== P{pid:02d} {name}")
    issues = 0
    conflicts = cur.execute(
        """SELECT c.section_a, c.section_b, c.day_of_week, c.a_start, c.a_end
           FROM v_plan_time_conflict c WHERE c.plan_id = ?""", (pid,)).fetchall()
    for r in conflicts:
        sa = cur.execute("SELECT section_code FROM section WHERE section_id=?", (r[0],)).fetchone()[0]
        sb = cur.execute("SELECT section_code FROM section WHERE section_id=?", (r[1],)).fetchone()[0]
        print(f"   [冲突] {sa} × {sb}  周{r[2]} {r[3]}-{r[4]}")
        issues += 1
    for r in cur.execute("SELECT course_code, sections FROM v_plan_duplicate_course WHERE plan_id = ?", (pid,)).fetchall():
        print(f"   [双选] {r[0]} 平行班重复: {r[1]}")
        issues += 1
    for r in cur.execute("SELECT course_code, prerequisite_code FROM v_plan_prereq_missing WHERE plan_id = ?", (pid,)).fetchall():
        print(f"   [先修] {r[0]} 方案内未含先修课 {r[1]}（需确认是否已修读）")
        issues += 1
    for r in cur.execute("SELECT term_name, term_credits FROM v_plan_credit_overload WHERE plan_id = ?", (pid,)).fetchall():
        print(f"   [学分] {r[0]} 合计 {r[1]:.0f} 学分，超过上限 18")
        issues += 1
    credits = cur.execute(
        "SELECT GROUP_CONCAT(term_name || ' ' || term_credits || 'cr', ' / ') FROM v_plan_credits WHERE plan_id = ?",
        (pid,)).fetchone()[0]
    print(f"   学分: {credits or 0}" + ("" if issues else "，校验通过 ✓"))
    print()

con.close()
