# 分支管理与协作规范

负责人：LIANG Fengxiang（成员2 兼代 QA & DevOps；原成员6 自 11/27 起失联，职责移交）
版本：v1.0 · 2026-11-22 · 全组成员提交代码前必读

## 1. 分支模型（简化 Git Flow）

```
main ───────●──────────────●──────────►   可随时演示的稳定版本
             \            /
develop ──────●──●──●──●──●──●────────►   日常集成分支
               \  \  \
feature/xxx ────●──●──●                    功能分支（从 develop 切出）
hotfix/xxx                                 紧急修复（从 main 切出）
```

| 分支 | 寿命 | 说明 |
|---|---|---|
| `main` | 永久 | 始终保持可运行、可演示；只接受 `develop` 和 `hotfix/*` 的 PR |
| `develop` | 永久 | 阶段集成分支；功能分支合并到这里 |
| `feature/<模块>-<简述>` | 短期 | 个人开发分支，完成后 PR 回 `develop` |
| `hotfix/<简述>` | 短期 | 演示/交付前紧急修复，修复后同时合并回 `main` 和 `develop` |

## 2. 分支命名

统一小写、连字符分隔，前缀体现模块归属：

- `feature/backend-conflict-detection` —— 成员2 冲突检测
- `feature/backend-analytics-api` —— 成员3 分析接口
- `feature/frontend-timetable-grid` —— 成员4 课表组件
- `feature/analytics-charts` —— 成员5 图表
- `feature/db-schema-v2` —— 成员1 Schema 变更
- `fix/...`、`docs/...`、`test/...` 同理

## 3. 提交信息规范（Conventional Commits）

```
<type>(<scope>): <一句话说明>

示例：
feat(backend): 实现半开区间时间冲突检测
fix(db): 修正 CS6290 双教室重复分组
docs(readme): 补充 mock 数据生成步骤
test(e2e): 增加 P02 冲突方案用例
```

`type` 取值：`feat` / `fix` / `docs` / `test` / `refactor` / `chore`。
一次提交只做一件事；禁止把无关改动混入同一提交。

## 4. Pull Request 流程

1. **自测**：推送前本地跑通；涉及数据库改动必须重跑 `database/mock/generate_mock_data.py` 验证脚本通过。
2. **开 PR**：目标分支为 `develop`；标题即提交信息规范格式；描述里写清"改了什么、怎么验证"。
3. **评审**：每个 PR 至少 1 人 Review（LIANG Fengxiang 负责兜底）；接口或 Schema 变更必须由成员1 + 对应后端成员会签。
4. **合并**：一律使用 **Squash and merge**，保持 `develop` 历史线性可读；合并后删除功能分支。
5. **禁区**：禁止直接 push 到 `main` / `develop`（仓库已开启保护规则）；禁止 force-push 共享分支。

## 5. 阶段里程碑与合并节奏

| 阶段 | 时间 | 合入 main 的条件 |
|---|---|---|
| 一、需求与数据库设计 | Week 1–2 | Schema + ERD + mock 数据评审通过 → `milestone/phase-1` 标签 |
| 二、核心功能与 API | Week 3–4 | 后端接口通过最小验收测试（见接口约定文档）+ 前端可联调 → `milestone/phase-2` 标签 |
| 三、集成测试与交付 | Week 5–Deadline | 端到端测试全绿 → 打 `v1.0` 标签并锁定 main |

## 6. 数据库文件协作约定

- `DSC5003_Project_SemA_SemB.db`（基线库）视为**只读资产**，仅成员1 可提交变更，且必须在 PR 中说明变更内容并附影响分析。
- `*_mock.db` 不入库（见 `.gitignore`），由脚本本地生成，避免二进制冲突。
- Schema 变更一律走 `feature/db-*` 分支 + PR，禁止各自本地改库后直接分发文件。

## 7. 集成测试约定

- 测试基线有两套，缺一不可：
  1. **成员1 官方验收 SQL**：`database/DSC5003_CS6290_backend_acceptance.sql`（6 项只读测试，Schema 或视图变更后必跑）；
  2. **成员5 模拟方案集**：8 个固定场景（P01 基准、P02 冲突、P03 先修、P04 学分、P05 学分去重、P06 无 Meeting、P07/P08 方案对比），用 `database/queries/run_validation.py` 一键回归。
- 每次 `develop → main` 合并前，LIANG Fengxiang 跑全量用例并在 PR 中贴出结果。
