# 联调环境说明（QA 环境备忘录）

负责人：成员6（LIANG Fengxiang）
建立日期：2026-11-29，适用于 12/2–12/3 端到端联调期

## 1. 环境快照（干净副本）

联调基线的干净副本由成员6 保管在**工作区 `qa_backups/clean_20261129/`（不进 git 仓库）**，2026-11-29 建立时已校验：

| 副本 | 内容 | 校验结果 |
|---|---|---|
| `baseline_clean_20261129.db` | 成员1 的 AIMS 基线快照 | 外键 0 违规，无用户数据、plan 为空（符合数据纪律） |
| `mock_clean_20261129.db` | 成员5 口径 mock 库 | 外键 0 违规，demo001/002/003 三账号 + 8 方案 32 条；**2026-11-30 刷新**：demo 账号口令哈希对齐后端 scrypt 格式（ISS-006 修复，密码同账号名） |

需要副本或重置支持，找成员6；重置脚本已入库：`tests/reset_qa_env.py`。

## 2. 一键重置

`tests/reset_qa_env.py`（仅用 Python 标准库）：

```bash
python tests/reset_qa_env.py            # 执行重置
python reset_qa_env.py --dry-run  # 只打印将执行的操作
python tests/reset_qa_env.py --snap DIR # 指定外部快照目录（干净快照不进 git，见第 1 节）
```

重置内容：
1. mock 库 ← 干净副本（重置后自动校验 app_user=3、plan=8、外键 0 违规）
2. 删除 `instance/planner.db`（**重启后端时由 `initialize()` 自动重建，不要手改**）

**注意：重置前必须先停止后端**，否则 .db 被进程占用会复制失败。

## 3. 联调用库口径

- 联调一律用 `--db` 显式指定 mock 库启动后端，**不要用默认的 `instance/planner.db`**——demo 账号与 P01–P08 场景只在 mock 库中，默认库登录 demo001 会查无此账号。启动命令（同 `qa_smoke_round2.py` 的做法）：

```bash
python -m backend.server --db database/mock/DSC5003_Project_SemA_SemB_mock.db --port 8123
```
- 基线库 `database/DSC5003_Project_SemA_SemB.db` 全程只读，任何人不得写入。
- 写入测试只落 mock 库 / instance 库；写脏后按第 2 节重置。

## 4. 演示账号

| 账号 | 人设 | 名下方案 |
|---|---|---|
| demo001 | 演示学生 A（稳妥派） | P01–P03 |
| demo002 | 演示学生 B（压力测试） | P04–P05 |
| demo003 | 演示学生 C（Sem B 规划） | P06–P08 |

方案场景与预期后端行为见 `database/mock/README.md`。

## 5. 快照刷新条件

出现以下任一情况，成员6 重新做干净快照并更新本文档日期：
1. ISS-004（用户自定义课程）通过并落地迁移（须在 12/4 代码冻结前完成）
2. 成员1 更新基线库
3. 成员5 重新生成 mock 数据（2026-11-30 已发生一次：ISS-006 修复后重建并刷新快照）
