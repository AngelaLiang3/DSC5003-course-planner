# DSC5003 枚举与约束速查表（草稿）

> 由 LIANG Fengxiang（成员2 兼代 QA）从 `DSC5003_Project_SemA_SemB.db` 实际 DDL 逐项提取（2026-11-22），用于补齐接口约定缺失的约束说明。**待成员一确认后合并进接口约定 v0.2。**
> 前后端在写入/校验数据前都应先对照本表，否则会被 SQLite CHECK 约束直接拒绝（IntegrityError）。

## 枚举字段（CHECK IN 约束）

| 表.字段 | 允许取值 | 说明 |
|---|---|---|
| `academic_term.term_name` | `Semester A` / `Semester B` / `Summer` | 接口参数 term 必须与此完全一致（区分大小写） |
| `plan_course.selection_status` | `selected` / `candidate` | 不允许 waitlisted/dropped 等其它写法；退选用删除记录表达 |
| `data_issue.issue_type` | `missing` / `duplicate` / `invalid` / `unmatched` / `other` | |
| `data_issue.issue_status` | `open` / `resolved` / `ignored` | 默认 `open` |
| `data_source.source_kind` | `official` / `synthetic` / `other` | mock 数据来源应标 `synthetic` |
| `program_course.category` | `core` / `elective` / `other` | |
| `program_requirement.category` | `core` / `elective` / `total` | |
| `section.delivery_mode` | `in_person` / `online` / `hybrid` | Sem B 目前大量为 NULL（未定），注意 NULL 不参与 CHECK |
| `section_program_access.access_status` | `eligible` / `approval_required` | |
| `term_offering.status` | `scheduled` / `tentative` / `cancelled` / `unknown` | 默认 `scheduled` |

## 数值与逻辑约束

| 表 | 约束 | 含义 |
|---|---|---|
| `course.credits` | `0 < credits <= 30` | |
| `section.capacity` | `>= 0` | |
| `section_aims_detail.section_credits` | `>= 0` | 允许 0 学分辅导班（如 CS6290 TP1） |
| `program_requirement.min_credits` | `0 <= x <= 180` | |
| `meeting.day_of_week` | 1–7 | 接口约定示例中周四 = 4，即周一为 1 |
| `meeting` | `end_time > start_time` | 半开区间 `[start, end)` 由后端冲突检测实现 |
| `meeting` | `start_date`/`end_date` 必须同时 NULL 或同时非空，且 `end_date >= start_date` | 无固定日期课程两者都为空 |
| `course_exclusion` | `course_code < excluded_code` | 排除关系只存单向（字典序小者在前），查询时需双向检查 |
| `course_prerequisite` | `course_code <> prerequisite_code` | 禁止自引用 |

## 唯一性约束（重复写入会报错）

| 表 | 唯一键 |
|---|---|
| `academic_term` | (academic_year, term_name) |
| `course` | course_code（主键） |
| `course_exclusion` / `course_prerequisite` | (course_code, excluded_code / prerequisite_code) |
| `plan_course` | (plan_id, section_id) —— 同一方案不能重复添加同一班次 |
| `program_course` / `program_requirement` | (program_id, course_code) / (program_id, category) |
| `section` | (offering_id, section_code) |
| `section_aims_detail` | section_id（1:1） |
| `section_program_access` | (section_id, program_code) |
| `term_offering` | (course_code, term_id) —— 一门课一学期最多一条开课记录 |

## 已知待修复项（见评审意见）

- ~~`section_program_access.program_code` 取值不一致 + 缺外键~~ **已修复（2026-11-22）**：统一为 `'MSDS1'`，外键已补，JOIN 回归验证 43 行全通。
- ⚠️ `meeting` 表无防重唯一约束，双教室课程（同一时间两条 location 不同的记录）与意外重复无法区分（评审意见 C3）。
