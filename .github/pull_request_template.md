## 本次改动

- 目标分支：`develop`（除阶段同步外，不直接 PR 到 `main`）
- 关联模块：数据库 / 后端规则 / 分析接口 / 前端 / 数据分析 / QA
- 改动摘要：

## 验收前自检

- [ ] 未修改基线库 `database/DSC5003_Project_SemA_SemB.db`；如需 mock 数据，走 `database/mock/generate_mock_data.py`。
- [ ] 写入值符合 `docs/DSC5003_constraints_cheatsheet.md` 的枚举与 CHECK 约束。
- [ ] API 变更已同步更新接口文档，并说明请求/响应字段与错误格式。
- [ ] 本地已跑过最小验证：相关脚本、TestClient 冒烟或页面手工流程。
- [ ] 新增问题已写入 `docs/integration_issues.md`（现象/复现/责任人/是否阻塞）。

## 集成影响

- [ ] 无跨模块影响
- [ ] 影响后端接口：需要成员3/成员4 联调
- [ ] 影响数据库/schema：需要成员1 会签
- [ ] 影响演示流程：需要更新 README 快速开始或截图

## 证据

贴关键输出、截图或测试记录链接；不要只写“已测试”。
