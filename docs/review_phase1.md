# 成员一交付物评审意见（阶段一）

评审范围：`成员一交付/` 下的 4 个文件（SQLite 基线库、接口约定 ×2、ER 图）
评审人：LIANG Fengxiang（成员2 兼代 QA & DevOps） · 2026-11-22
总体评价：Schema 设计扎实（17 表、外键、CHECK 约束、索引策略齐备），接口约定的边界注意事项（双教室、WEB 标志、学分去重）写得非常专业。以下问题按严重程度分级，A 类建议尽快修复。

> **处理进度（2026-11-22 LIANG 代办）**：A2 的 schema.sql 已导出补交（经内存重建验证：17 表 / 7 索引 / 3 视图）；A3 重复文档已删除（保留规范命名版本）；B1 速查表已生成草稿 `DSC5003_constraints_cheatsheet.md`，待成员一确认后合并进 v0.2。
>
> **A1 已修复（2026-11-22，经组内确认）**：统一取值为 `'MSDS1'`，`section_program_access.program_code` 已补外键 `REFERENCES program(program_code)`。回归验证：access 表 43 行不变、与 program 表 JOIN 由 0 行恢复为 43 行、三个视图行数与改前一致（50/24/26）。
>
> **基线已收口（2026-11-22）**：成员一随后交付了自己的修复版（萤火版）与验收 SQL。两版数据逐行比对完全一致，唯一差异为外键行为（代办版 CASCADE / 萤火版 RESTRICT，后者更稳妥）。**现以萤火版为唯一基线**（已转正为标准文件名 `DSC5003_Project_SemA_SemB.db`），mock 库已基于其重建，8 方案校验全量回归通过。A2 的验收 SQL `DSC5003_CS6290_backend_acceptance.sql` 已随萤火版交付并实测通过（6 个测试全绿，已归档 `database/`）；DBML 源文件仍待成员一补交。

---

## A 类：实质性错误（建议优先修复）

### A1. program_code 两套写法不一致，资格数据与 program 表对不上 ⚠️ 最严重
- `section_program_access.program_code` 全部 43 行取值是 `'MSDS1'`
- `program.program_code` 唯一一行取值是 `'MSDS-2026/27'`
- 且 `section_program_access.program_code` **没有外键**指向 `program` 表（该表唯一的 FK 是 section_id）
- 后果：任何把资格表 JOIN 回 program 表的查询都会落空；视图 `v_msds1_2026_27_sem_b` 里 `WHERE a.program_code='MSDS1'` 与 program 表记录互相印证不了。
- 建议：统一取值（二选一，建议保留 `'MSDS1'` 作为项目代码、把 `'MSDS-2026/27'` 挪到 plan/学届字段），并补上 `REFERENCES program(program_code)` 外键。

### A2. 分工要求的两份脚本未交付
- 成员一的分工明确包含"编写数据库 Schema **建表脚本**"，但交付物里只有 `.db` 二进制文件，没有 `.sql` DDL 脚本。二进制库无法做代码评审、无法 diff、无法重建。
- 接口约定文末引用的 `DSC5003_CS6290_backend_acceptance.sql`（验收 SQL）和 `DSC5003_actual_schema_ERD.dbml`（ERD 源文件）也**均未随包交付**。
- 建议：用 `sqlite3 DSC5003_Project_SemA_SemB.db .schema > schema.sql` 导出 DDL 补交；把验收 SQL 和 DBML 源文件一并入库。

### A3. 两份完全相同的约定文档
- `DSC5003_backend_sections_contract_v0.md` 与 `DSC5003_backend_sections_contract_v0(供后端开发同学使用).md` 经 MD5 校验**逐字节相同**（均为 `3368f604...`）。
- 后果：后续改版极易出现"改了 A 忘了 B"的版本分裂。
- 建议：只保留一份，需要区分读者时用文件名不如用文档内的版本历史表。

---

## B 类：文档/约定缺口

### B1. CHECK 约束与枚举值完全未写进接口约定（成员5 已踩坑）
库内实际存在但文档只字未提的约束：
| 表.字段 | 实际约束 |
|---|---|
| `plan_course.selection_status` | 仅允许 `selected` / `candidate`（成员5 第一轮 mock 数据用 waitlisted/dropped 直接触发 IntegrityError） |
| `data_issue.issue_type` | 仅允许 `missing/duplicate/invalid/unmatched/other` |
| `data_issue.issue_status` | 仅允许 `open/resolved/ignored` |
| `meeting.day_of_week` | 1–7 |
| `meeting` | `end_time > start_time`；日期必须成对出现 |
| 实测取值 | `term_offering.status ∈ {scheduled, tentative}`；`access_status ∈ {eligible, approval_required}`；`web_flag ∈ {Y, N}` |

建议：约定文档增加"枚举与约束速查表"一节，前后端都按它校验。

### B2. 错误响应只有状态码、没有响应体结构
约定写了"建议 404 / 建议 400"，但没定义错误体格式（如 `{"error": {"code": "...", "message": "..."}}`）。后端两位同学很可能各自发挥，前端联调时返工。建议补一节错误响应 schema。

### B3. 视图硬编码学期与项目
`v_msds1_2026_27_sem_a/b` 把学年、学期、program_code 全部写死在 WHERE 里。每换一个学期/项目就要改库对象。建议：视图只做到"学期 + 资格"通用层，过滤条件留给后端参数化 SQL（约定本身也要求参数化）。

### B4. 版本号不一致
文件名是 `v0`，正文标题是 `v0.1`。小事，但报告里引用时容易乱，建议统一。

---

## C 类：设计改进建议（不阻塞，可在 v2 处理）

1. **字段类型混用**：同为外键，`course.source_id` 是 `BIGINT`、`section_aims_detail.source_id` 是 `INTEGER`；ER 图上 BIGINT/INTEGER 混排。SQLite 不强制，但建议统一为 INTEGER。
2. **`plan` 表缺学生/用户标识**：无法表达"这是谁的方案"，后续若支持多学生需加列迁移。建议现在加 `owner_label TEXT`（哪怕先填模拟值），比日后改表便宜。
3. **`meeting` 缺防重唯一约束**：CS6290 双教室是"同一时间两条记录"的有意设计，但目前没有任何约束能区分"有意双教室"与"数据录入意外重复"。建议加 `UNIQUE(section_id, day_of_week, start_time, end_time, location)`。
4. **ER 图**：dbdiagram.io 导出图上关系基数（1:N）标注不清晰，且缺标题、版本、日期；报告直接使用前建议补上，并随图交付 DBML 源文件（见 A2）。
5. **建议补一份数据字典**：每张表一句话用途 + 关键字段含义，目前只有接口约定里的零散说明，成员4 做前端时需要逐字段猜。

---

## 修复优先级建议

| 优先级 | 事项 | 预估工作量 |
|---|---|---|
| P0 | A1 program_code 统一 + 补外键 | 0.5 天（含数据订正与视图回归） |
| P0 | A2 补交 schema.sql / 验收 SQL / DBML | 0.5 天 |
| P1 | B1 枚举约束速查表 | 1 小时 |
| P1 | A3 删除重复文档、统一版本号 | 10 分钟 |
| P2 | B2 错误响应结构、B3 视图通用化 | 各 0.5 天 |
| P3 | C 类改进 | 视排期 |
