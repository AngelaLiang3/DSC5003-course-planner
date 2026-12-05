# 报告素材：技术架构与系统设计（成员6 章节草稿）

责任人：成员6（LIANG Fengxiang）。供报告第 4、5、6 章节使用，成员7 定稿时直接取用。
生成日期：2026-11-29；数据为当日实测。

## 4. Technical Design（草稿）

### 4.1 Software Architecture

三层单体架构，前后端同源部署：

```
浏览器（frontend/ 静态页，原生 JS + ECharts）
   │ HTTP (JSON / text/calendar)，会话 Cookie
   ▼
backend/server.py — ThreadingHTTPServer（Python 标准库，无第三方依赖）
   ├─ 规则引擎 rules.py     冲突检测 / 先修检查 / 学分汇总
   ├─ 方案管理 queries.py   plan CRUD、validate、ICS 生成
   ├─ 分析接口 analytics.py 学期对比 / 容量 / 总览聚合
   └─ 数据访问 db.py        SQLite 连接、基线快照初始化、迁移
   ▼
SQLite（基线库只读 + instance/mock 可写库，文件级隔离）
```

要点：
- **单进程内聚**：前端为无构建步骤的静态文件，由后端直接托管（`/`、`/app.js`、`/style.css`），演示与部署零配置。
- **读写分离到文件级**：AIMS 基线库以只读 URI 打开，`initialize()` 先快照复制再挂载可写层，从机制上保证学术事实数据不被污染。
- **无状态 API + Cookie 会话**：`app_session` 仅存 token 哈希与过期时间，服务端不保存明文凭证。
- **数据口径内聚**：多教室 Meeting 在 SQL 层按 (section, day, time, date) 聚合为 time_slot，容量按 section 聚合不与 Meeting 联表——口径只实现一次，前后端不重复处理。

### 4.2 Technology Stack

| 层 | 技术 | 选择理由 |
|---|---|---|
| 数据库 | SQLite 3 | 单文件、零部署、事务与 FOREIGN KEY 支持满足课程项目规模 |
| 后端 | Python 3 标准库（http.server、sqlite3、argparse） | 无依赖安装门槛，评审者 clone 即可运行 |
| 前端 | 原生 HTML/CSS/JS + ECharts | 无构建链，图表能力足够描述性分析 |
| 协作 | GitHub + GitHub Desktop（develop/main 分支流） | 图形界面降低非工程背景成员的上手成本 |
| QA | unittest + 自研冒烟脚本 | 与运行时同语言，测试即文档 |

## 5. Database Design（素材索引）

- ER 图：`docs/erd/ER plot.png`
- Schema：`database/DSC5003_schema.sql`；迁移：`database/migrations/0001_local_plans.sql`（plan 挂 owner_id/term_id）
- 范式：全部关系满足 BCNF；`plan_course` 为 plan 与 section 的纯关联表（主键 (plan_id, section_id)）
- 索引策略（8 个业务索引 + 1 个迁移索引）：
  `idx_meeting_section_day_time`（冲突检测热路径）、`idx_plan_course_section`、`idx_plan_owner_term`（多用户隔离查询）、`idx_term_offering_term`、`idx_section_offering`、`idx_course_prerequisite_required`、`idx_program_course_category`、`idx_data_issue_status`
- 示例查询：成员1 官方验收 SQL `database/DSC5003_CS6290_backend_acceptance.sql`（6 项全过，可作 sample queries 贴入报告）

## 6. Evaluation and Results（素材）

### 6.1 接口延迟实测（2026-11-29，mock 库，每接口 20 次取统计）

环境：Windows 本机，Python 3.12，`python -m backend.server --db database/mock/DSC5003_Project_SemA_SemB_mock.db --port 8124`

| 接口 | HTTP | avg (ms) | min | max |
|---|---|---|---|---|
| GET /api/meta | 200 | 3.4 | 1.4 | 37.2 |
| GET /api/catalog (Sem A 全量) | 200 | 2.2 | 1.8 | 2.8 |
| GET /api/sections (CS6290) | 200 | 1.9 | 1.6 | 2.6 |
| GET /api/analytics/overview | 200 | 2.2 | 1.8 | 3.2 |
| GET /api/analytics/term-comparison | 200 | 2.4 | 2.0 | 3.2 |
| GET /api/analytics/capacity | 200 | 1.9 | 1.7 | 2.6 |
| POST /api/plans/validate | 200 | 2.4 | 2.0 | 4.1 |

结论：全部接口均值 < 4 ms（首请求偏高为 JIT/磁盘缓存预热）。对课程规模数据（13–15 门课、19–24 班次/学期）性能余量充足；延迟主体在 HTTP 往返与 JSON 序列化，SQL 执行占比小。

### 6.2 正确性验证

- 单元/集成测试：`python -m unittest discover tests -v`，阶段二 5/5、成员3 接口 9/9 全过
- 场景回归：P01–P08 两轮冒烟全过（`docs/mock_regression_round1.md` 与第二轮记录）
- 手机实测：ICS 导入 Calendar 类应用通过（ISS-003 修复后）
- 2026-12-02 联调日（成员6）：全量联调脚本 33/33 PASS（含 ISS-007 修复后的 P04 学分上限警告项）；单测 11/11（新增 `test_calendar_aims_extra_notice`，覆盖 AIMS extra 的 ICS DESCRIPTION 与行宽）；图表筛选联动验收：搜索 CS6290 → 容量图实时刷新「1 门课程 · 2 个班次 · 总座位数 80」，与接口契约一致；前端人工过项 P01–P08 共 8 项全过；ICS 手机（Outlook）导入复测通过，调课事件正文备注可见。
- 缺陷最终状态：ISS-006（mock 口令口径）/ 007（学分上限）/ 008（ICS 收尾与 RRULE 口径）/ 009（跨学期方案守卫）/ 010（调课提示与失效来源链接）全部 fixed 并验证，详见 `docs/integration_issues.md`。

### 6.3 Usability

- 零安装演示：clone → 生成 mock 库 → 一条命令启动
- 冲突可视化定位到具体班次与重叠时段；无固定时间课程单独分区不制造"全天占用"假象

### 6.4 Known Limitations（已知限制，成员6 维护，随联调回填）

- **先修课仅提示不判定**：AIMS 快照不含学生修读记录，系统无法核实先修是否已修，统一以"须核实"提示（P03/P05 行为一致，属设计口径）。
- **学分上限阈值无官方依据**（ISS-007 已修，残留限制）：2026-12-02 成员2 已补学分上限检查——超 18 学分（临时阈值）时 validate 追加"须核实"提示型警告，不阻断保存/导出；阈值 18 为本期暂定值，AIMS 无官方上限，最终以学校政策为准。
- **不支持目录外自定义课程**（ISS-004）：本期范围决策，列入未来优化方向。
- **完整多用户未实现**（ISS-005）：当前为演示账号本地口径（app_user + 会话 Cookie），自助注册、跨设备会话、正式权限模型列入未来优化方向。
- **数据时效**：课程事实以 2026-11-10 AIMS 快照为准，节假日、补课与最终教室以学校公告为准。实例：mock 数据含 5 条 `AIMS extra` 调课/补课记录（如 DSC5003 C62 于 2026-09-23 周三 09:00–11:50 在 LI 3505 补课一周，叠加原有周六常规课），系统如实展开并自 2026-12-02 起在周课表与 ICS 导出中给出调课提示（ISS-010）；若学校后续再调课而快照未更新，用户需以院系通知为准手动调整。
- **ICS 逐周 VEVENT 无 RRULE**（ISS-008）：与重复规则功能等价，手机/网页日历导入实测通过， deliberately 选择高兼容性方案。

## 待补（联调后更新）

- [x] 12/3 后：补图表筛选联动的验收结果 → 已回填 6.2（12-02 联调日：CS6290 筛选联动「2 班 / 80 座」验收通过）
- [x] 12/3 后：更新最终签核与 issue 关闭情况 → 12-05 全部七位成员签核通过（含成员7 报告/视频签核），见 INTEGRATION_CHECKLIST 第 6 节；ISS-001~010 全部关闭（ISS-004/005 为 future 决议关闭），无未决问题
- [x] 12/3 后：回填 11-30 提前轮联调（33 项，32 通过）与 ISS-006/007/008/009 最终状态 → 已回填 6.2；12-02 全量轮 33/33 PASS，ISS-006~010 全部 fixed
- [x] 12/3 前：按成员2 对 ISS-007 的回复定稿 6.4 第二条 → 成员2 选 A 已交付（CREDIT_LIMIT=18 提示型警告），6.4 已定稿
- [x] 若 ISS-004 纳入：架构图增加 custom_course 表 → 组内决议不纳入本期（列入未来优化方向），架构图无需改动
