# -*- coding: utf-8 -*-
"""DSC5003 联调环境一键重置脚本。

把 mock 库恢复为干净快照、删除 instance 库（下次启动后端自动重建）。
用法：
    python tests/reset_qa_env.py            # 执行重置
    python tests/reset_qa_env.py --dry-run  # 只打印将执行的操作，不动文件
    python tests/reset_qa_env.py --snap DIR # 指定快照目录（默认取仓库 qa_backups/ 下最新 clean_*）

注意：重置前请先停止后端服务（占用 .db 文件的进程会导致复制失败）。
干净快照由成员6 保管在工作区 qa_backups/（不进 git），仓库内默认无快照；
请用 --snap 指向外部快照目录，或先把快照复制到仓库 qa_backups/ 下。
"""
import argparse
import sqlite3
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent  # 仓库根目录
MOCK_DB = REPO / "database" / "mock" / "DSC5003_Project_SemA_SemB_mock.db"
INSTANCE_DB = REPO / "instance" / "planner.db"
BACKUP_DIR = REPO / "qa_backups"


def latest_snapshot():
    snaps = sorted((d for d in BACKUP_DIR.glob("clean_*") if d.is_dir()),
                   key=lambda d: d.name)
    if not snaps:
        sys.exit(f"错误：{BACKUP_DIR} 下没有 clean_* 快照目录，无法重置。")
    return snaps[-1]


def verify(path, expect_users):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    bad = db.execute("PRAGMA foreign_key_check").fetchall()
    users = db.execute("SELECT COUNT(*) FROM app_user").fetchone()[0]
    plans = db.execute("SELECT COUNT(*) FROM plan").fetchone()[0]
    db.close()
    ok = not bad and users == expect_users
    return ok, f"app_user={users}, plan={plans}, 外键违规={len(bad)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只打印不执行")
    ap.add_argument("--snap", help="快照目录（默认最新 clean_*）")
    args = ap.parse_args()

    snap = Path(args.snap) if args.snap else latest_snapshot()
    clean_mock = snap / "mock_clean_20261129.db"
    if not clean_mock.exists():
        sys.exit(f"错误：快照 {snap} 中缺少 {clean_mock.name}")

    print(f"快照目录：{snap}")
    print(f"1. mock 库 ← {clean_mock.name}")
    print(f"   目标：{MOCK_DB}")
    print(f"2. 删除 instance 库：{INSTANCE_DB}（重启后端自动重建）")

    if args.dry_run:
        print("\n[dry-run] 未执行任何操作。")
        return

    if not MOCK_DB.parent.exists():
        sys.exit(f"错误：找不到仓库路径 {REPO}，请确认目录结构。")

    MOCK_DB.write_bytes(clean_mock.read_bytes())
    ok, info = verify(MOCK_DB, expect_users=3)
    print(f"   mock 库重置完成（{info}）")

    if INSTANCE_DB.exists():
        INSTANCE_DB.unlink()
        print("   instance 库已删除")
    else:
        print("   instance 库本就不存在，跳过")

    if ok:
        print("\n✅ 重置完成，可以启动后端开始联调。")
    else:
        sys.exit("\n❌ 重置后校验未通过，请检查快照文件。")


if __name__ == "__main__":
    main()
