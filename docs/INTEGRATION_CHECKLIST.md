# 集成验收清单（成员6 QA & DevOps）

用途：12/2–12/3 集成测试统一验收口径。任何一项标 ❌ 都必须记录到 `docs/integration_issues.md`，并标明是否阻塞 12/6 23:00 提交。环境重置与演示账号见 `docs/QA_ENV.md`。

## 0. 环境与基线

- [ ] 使用成员一萤火版基线库：`database/DSC5003_Project_SemA_SemB.db`（不直接改基线）。
- [ ] mock 库可重建：`cd database/mock && python generate_mock_data.py`，自检行数为 `plan=8 / plan_course=32 / analysis_snapshot=3 / data_issue=3`。
- [ ] 本地方案归属迁移按成员1会签口径执行：`database/migrations/0001_local_plans.sql` 给 `plan` 加 `owner_id → app_user(user_id)`（`ON DELETE RESTRICT`）与 `term_id`；`app_user/app_session` 由 `backend.initialize()` 在 `instance/` 可写库创建，基线库保持只读。旧 `feature/db-multi-user` / `0001_multi_user.sql` 作废，不合并。
- [ ] 后端启动时显式指向 mock 库：`python -m backend.server --db database/mock/DSC5003_Project_SemA_SemB_mock.db --port 8123`，不得用默认 instance 库联调，不得污染基线库。

## 1. 数据库与规则验收

- [ ] 成员一验收 SQL 全绿：`DSC5003_CS6290_backend_acceptance.sql` 6 个测试全过。
- [ ] `section_program_access.program_code` 统一为 `MSDS1`，JOIN `program` 43 行可回连。
- [ ] CHECK 约束按 `docs/DSC5003_constraints_cheatsheet.md` 校验；非法枚举写入必须报 IntegrityError。
- [ ] 视图行数回归：`v_msds1_2026_27_sem_a=50`、`v_msds1_2026_27_sem_b=24`、`v_msds1_2026_27_electives=26`（如成员一更新库，以其最新验收 SQL 为准）。

## 2. 后端 API 冒烟（成员2/成员3）

- [ ] 服务可启动，未连接真实 AIMS；只读课程/班次数据来自基线，写入只发生在 plan/plan_course。
- [ ] 方案 CRUD：创建、读取、更新、删除；越权访问他人 plan 返回 404。
- [ ] `/api/plans/validate`：能检出时间冲突、同课双选、先修/批准/无固定时间提示与学分汇总；P01 干净方案无 overlap 警告。
- [ ] 冲突明细：P02 类场景返回 `kind=overlap`、受影响 `section_ids`、星期/重叠时段与首次/末次冲突日期，足够前端定位。
- [ ] 方案对比：P07/P08 同课不同班可通过两个 plan 详情或前端对比视图核对新增/移除/更换与学分差异；若后续补独立 compare API，以 `docs/API.md` 为准。
- [ ] `GET /api/plans/{id}/calendar.ics`：返回 `text/calendar`；双教室合并为一个 VEVENT；无固定时间课程不生成 VEVENT，仅在前端或说明中提示。
- [ ] 分析接口（成员3）：课程热度、时间段分布、学分分布返回 JSON，字段名与前端约定一致；空结果不 500。

## 3. 前端验收（成员4/成员5）

- [ ] 课程浏览/搜索：可按 course code、标题、学期、core/elective 过滤。
- [ ] 选课操作：添加/移除 section 后调用后端 validate；冲突、双选、先修、学分警告可见且能定位。
- [ ] 周课表：Sem A / Sem B 可切换；双教室只显示一节课；无固定时间课程有单独区域。
- [ ] 方案管理：至少两个方案可保存、切换、对比；演示账号切换时只能看到自己的 plan。
- [ ] ICS 导出按钮：下载 `.ics` 成功；文件名含 plan 名与学期。

## 4. 日历导入实测

- [ ] Google Calendar 导入 ICS：事件落到正确星期与时间段；教学周全覆盖（逐周事件或 RRULE 均可；当前实现为逐周 VEVENT，与 RRULE 功能等价，手机导入实测通过，见 ISS-008）。
- [ ] Outlook/Apple Calendar 至少抽测一种：时区 Asia/Shanghai 不偏移；地点字段保留 room。
- [ ] 无固定时间课程不生成错误全天事件；只在说明或前端列表中提示。

## 5. 交付物证据

- [ ] 集成测试截图：后端 validate 警告、前端周课表、ICS 下载、日历导入后视图。
- [ ] `docs/integration_issues.md` 记录完整：现象 / 复现步骤 / 责任人 / 严重度 / 是否阻塞 / 修复提交。
- [ ] README 快速开始可复现：新成员按文档能在 15 分钟内跑起 mock 数据与后端。
- [ ] main 分支只通过 PR 更新；develop 保持可集成分支，不直接推 main。

## 6. 签核

| 模块 | 责任人 | 状态 | 签核日期 |
|---|---|---|---|
| 数据库基线 | 成员1 Wang Zijie | ✅ | 2026-12-05 |
| 后端规则引擎 | 成员2 YE Zicong | ✅ | 2026-12-05 |
| 分析接口 | 成员3 LI Juncheng | ✅ | 2026-12-05 |
| 前端交互 | 成员4 MA Yixiao | ✅ | 2026-12-05 |
| 数据与图表 | 成员5 HUANG Haobin | ✅ | 2026-12-05 |
| 集成与 QA | 成员6 LIANG Fengxiang | ✅ | 2026-12-05 |
| 报告与视频 | 成员7 LIU Ke（报告与视频中本模块描述准确） | ✅ | 2026-12-05 |

全部七位成员签核已通过（2026-12-05 确认收齐）。
