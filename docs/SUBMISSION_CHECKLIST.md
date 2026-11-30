# 最终提交清单（12/6 23:00 截止）

依据课程 rubric（Source Code 30% / Video 20% / Report 50%）逐条核对。
负责人分工：成员6 核对仓库与打包，成员7 负责报告与视频本体，全员配合签核。

## A. Source Code（30%）

- [ ] GitHub 仓库可公开访问（或按老师要求加权限），链接写进报告第 9 节
- [ ] 仓库含全部源码：数据库 schema（`database/DSC5003_schema.sql`）、后端（`backend/`）、前端（`frontend/`）、数据生成脚本（`database/mock/generate_mock_data.py`）、测试（`tests/`）
- [ ] README 清晰说明目录结构、依赖（Python 3.9+ 标准库）、运行方式（含 mock 库启动命令）
- [ ] 默认分支/最终代码在 `main`，`develop` 历史完整可查
- [ ] 检查仓库内无含学号的文件（分工表、work_arrangement 永不入库）、无 `.db` 实例库误提交（基线与 mock 库按既有口径处理）

## B. Video Demonstration（20%）

- [ ] 时长 8–10 分钟，覆盖：用户界面操作、查询执行、数据流、后端操作（如终端/API 调用画面）
- [ ] 演示脚本建议顺序：登录 → 课程浏览/筛选 → 选课与警告定位 → 周课表 → 方案对比 → 分析图表联动 → ICS 导出手机展示
- [ ] 上传到 Google Drive / Dropbox / OneDrive 之一，**用无痕窗口验证链接无需登录即可访问**
- [ ] 视频链接写入报告第 9 节

## C. Written Report（50%，PDF 命名 `XXXX-report.pdf`）

| # | 章节 | 责任人 | 素材 |
|---|---|---|---|
| 1 | Group Information | 成员7 | 分工表（注意最终版不含学号或按课程要求） |
| 2 | Contribution Statement | 成员7 汇总，全员确认 | 交付登记表 + 各人文本 |
| 3 | Project Overview | 成员7 | Track 1：问题陈述、应用目标、目标用户 |
| 4 | Technical Design | **成员6** | 草稿见 `docs/REPORT_TECH_DESIGN_DRAFT.md` |
| 5 | Database Design | **成员6 素材，成员7 排版** | ER 图 `docs/erd/ER plot.png`、schema、范式、索引策略、示例查询 |
| 6 | Evaluation and Results | 成员6 素材，成员7 排版 | 接口计时数据（见草稿文档）、P01–P08 测试结果、两轮 QA 记录 |
| 7 | Challenges and Lessons Learned | 全员各写 2–3 条 | integration_issues.md 是素材库 |
| 8 | References | 成员7 | 课程材料、AIMS 数据来源说明 |
| 9 | Links to Deliverables | 成员7 | 仓库链接 + 视频链接（均须实测可访问） |

## D. 提交日流程（12/6）

1. 上午：报告 PDF 定稿（命名 `XXXX-report.pdf`，XXXX 按课程要求填组号），视频链接最终验证
2. 下午：按课程平台要求打包（PDF + 可能的补充材料），**提前至少 2 小时上传**，不要压 23:00 截止线
3. 上传后：用另一浏览器/无痕窗口验证提交内容可下载、链接可点开
4. 晚上：群内通报"已提交 + 提交时间截图"存档
