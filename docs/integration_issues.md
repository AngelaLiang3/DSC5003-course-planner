# 集成问题记录

规则：只记影响验收的问题。每条必须能复现；修复后由成员6回填验证结果和对应 commit。严重度：P0=阻塞 12/7 提交，P1=影响核心体验，P2=可 polish。状态 `future` = 不阻塞本期交付，列入未来可优化方向（自定义课程 ISS-004、完整多用户 ISS-005）。

| ID | 日期 | 模块 | 现象 | 复现步骤 | 预期 | 实际 | 严重度 | 责任人 | 状态 | 修复 commit / 验证 |
|---|---|---|---|---|---|---|---|---|---|---|
| ISS-001 | 2026-11-27 | 示例 | 冲突提示未显示日期 | 加入 CS5487 C01 + DSC6015 C01 → validate | 显示周四重叠与日期范围 | （填实际） | P1 | 成员2 | open | |
| ISS-002 | 2026-11-27 | 后端 | 无专用方案对比端点 | 查阅 backend/server.py 路由，无 compare 路径 | 若验收要求方案对比，应有 compare API | 前端 app.js 已用现有 GET /api/plans/{id} 在浏览器侧实现方案对比（指标差值表 + 类别学分/每日时间负担对比图） | P2 | 成员6 | closed | 2026-11-27 核实前端对比功能已存在，无需专用端点，关闭 |
| ISS-003 | 2026-11-27 | 后端 ICS | calendar() 未写 END:VCALENDAR 收尾，文件不规范，部分日历 App 可能拒收 | 导出任意 plan 的 calendar.ics，查看末尾 | 以 END:VCALENDAR 结束 | 文件止于 END:VEVENT | P1 | 成员6 代修 | fixed | 修复后重导出 P01/P07 校验收尾通过，5 项单测复跑 OK；手机导入实测通过 |
| ISS-004 | 2026-11-27 | 前后端 | 用户无法自行添加目录外课程：前端无入口，后端 validate/保存拒绝非 MSDS1 目录班次 | 尝试添加不在 AIMS MSDS1 名单内的课程 | 支持用户自定义课程（原始需求“用户需要的话可以自己添加”） | 仅支持目录内班次 | P1 | 成员2 + 成员4 | closed（future） | 2026-11-30 组内决议：联调临近，不纳入本期交付；列入「未来可优化方向」，最终报告写明范围限制后关闭 |
| ISS-005 | 2026-11-30 | 账号体系 | 当前仅演示账号本地口径（app_user + app_session + 0001_local_plans.sql），无自助注册、跨设备会话与正式权限模型 | 以真实多用户场景使用（注册、多人同时维护方案） | 完整多用户支持 | 仅本地演示账号，方案归属按 owner_id 隔离 | P2 | 未来迭代 | future | 列入「未来可优化方向」；旧 feature/db-multi-user / 0001_multi_user.sql 已作废不合并 |
| ISS-006 | 2026-11-30 | mock 数据 | demo001/002/003 无法登录：mock 库口令哈希为 `sha256$salt$hash` 占位格式，与 backend.server 的 scrypt `salt:hash` 不一致，login() 直接抛 ValueError 断连 | mock 库启动后端，POST /api/session {username:demo001,password:demo001} | 登录成功返回会话 | 连接被重置，服务端 ValueError | P0 | 成员5（成员6 代修） | fixed | 2026-11-30 generate_mock_data.py 改为后端 scrypt 口径（密码同账号名，与 README 一致），重建 mock 库并刷新 qa 干净快照（clean_20261129）；三账号登录、P01–P08、隔离、CRUD、ICS、分析接口 33 项联调 32 项通过 |
| ISS-007 | 2026-11-30 | 后端规则 | validate 无单学期学分上限检查：P04（Sem A 八门 24 学分）返回 0 警告 | POST /api/plans/validate，P04 的 8 个 section | 学分上限警告（runbook P04 预期） | 仅学分汇总 24.0，无警告 | P1 | 成员2 | fixed | 2026-12-02 成员2 选 A 交付：rules.py 新增 CREDIT_LIMIT=18（临时阈值，提示型警告「须核实」不阻断），summarize 超限时追加 credit_limit issue；新增 test_semester_credit_limit 覆盖 P01(12)/恰好 18(无警告)/P04(24 有警告) 三档；6/6 unittest OK + mock 库实跑冒烟三档一致；入库 commit 见交付登记表 |
| ISS-008 | 2026-11-30 | 后端 ICS | calendar() 逐周展开 VEVENT，无 RRULE；与 INTEGRATION_CHECKLIST 4.1「重复规则覆盖教学周」表述不一致 | 导出任意 plan ICS 查看 | 文档与实现一致 | 42 个逐周 VEVENT 替代 RRULE；功能等价，手机导入实测通过（ISS-003） | P2 | 成员6（文档口径） | fixed | 2026-11-30 决议：逐周 VEVENT 与 RRULE 功能等价（手机导入实测通过，ISS-003），不按缺陷处理；已修订 INTEGRATION_CHECKLIST 4.1 表述 |
| ISS-009 | 2026-11-30 | 前端/数据 | P05 跨学期方案 term_id 为 NULL，前端打开时学期选择为空、课程目录加载失败 | demo002 打开已保存方案 P05 | 正常展示或明确提示 | loadCatalog 因学期为空报错 | P2 | 成员4（成员6 代修） | fixed | 2026-11-30 app.js openPlan 增加 term 守卫：未知学期给出状态栏提示，不再静默失败；P05 仍按 runbook 拆两次 validate 做规则测试 |
