# -*- coding: utf-8 -*-
"""QA：用后端真实接口导出 ICS，供手机日历导入实测。
步骤：复制 mock 库 → 建 demo 账号（走 backend 同款 create_profile）→ 把 P01/P07 划给 demo → 登录 → 下载 calendar.ics。
只动 qa_ics/ 下的副本，不碰 mock 原库。
"""
import json
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 仓库根目录
QA = Path(__file__).resolve().parent / "qa_ics"  # 本脚本旁边的临时工作目录（已 gitignore）
DB = QA / "qa_ics.db"
PORT = 8124
sys.path.insert(0, str(ROOT))
from backend.server import create_profile  # noqa: E402


def main():
    QA.mkdir(exist_ok=True)
    shutil.copy(ROOT / "database" / "mock" / "DSC5003_Project_SemA_SemB_mock.db", DB)
    with sqlite3.connect(DB) as db:
        create_profile(db, "demo", "demo1234")
        uid = db.execute("SELECT user_id FROM app_user WHERE student_no='demo'").fetchone()[0]
        db.execute("UPDATE plan SET owner_id=? WHERE plan_id IN (1, 7)", (uid,))
        print(f"demo 账号 user_id={uid}，已接管 P01 / P07（仅 QA 副本）")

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

        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/api/session",
            data=json.dumps({"username": "demo", "password": "demo1234"}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            cookie = resp.headers["Set-Cookie"].split(";")[0]
            print("登录:", resp.status, resp.read().decode())

        for plan_id, name in [(1, "P01_SemA"), (7, "P07_SemB")]:
            req = urllib.request.Request(
                f"http://127.0.0.1:{PORT}/api/plans/{plan_id}/calendar.ics",
                headers={"Cookie": cookie})
            with urllib.request.urlopen(req) as resp:
                data = resp.read()
                print(f"plan {plan_id}: {resp.status} {resp.headers['Content-Type']} "
                      f"{resp.headers.get('Content-Disposition')} {len(data)} bytes")
            out = QA / f"{name}.ics"
            out.write_bytes(data)
            text = data.decode("utf-8")
            print(f"  已保存 {out.name}，VEVENT 数 = {text.count('BEGIN:VEVENT')}")
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()
