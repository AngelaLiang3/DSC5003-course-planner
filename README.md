# DSC5003 Course Planner

[English Version](#english-version) | 中文版见下文

---

MSDS 选课规划与冲突检测系统 —— DSC5003 *Storing and Retrieving Data* 小组项目（Track 1: Database Application Development）。

系统以 CityU AIMS 课程快照为数据源，为 MSDS 学生提供课程/班次查询、先修课与学分规则检查、时间冲突检测、多方案对比与描述性分析可视化。

## 目录结构

```
├── database/            # 数据库（成员1 维护 Schema，成员5 维护模拟数据）
│   ├── DSC5003_Project_SemA_SemB.db      # AIMS 快照基线库（只读，勿改）
│   └── mock/                             # 模拟测试数据（脚本幂等可重跑）
├── backend/             # 后端 API：规则引擎、方案管理与分析接口（成员2、成员3）
├── frontend/            # 前端界面与可视化（成员4、成员5），由后端静态托管
├── tests/               # 单元与集成测试（成员6 QA 维护）
└── docs/                # 接口约定、ERD、QA 环境、分支规范等文档
```

## 依赖

| 依赖 | 版本要求 | 说明 |
|---|---|---|
| Python | 3.9 或更高 | 仅使用标准库（`sqlite3`、`http.server`、`hashlib` 等），**无需 `pip install` 任何第三方包** |
| 浏览器 | 任意现代浏览器 | 用于访问前端界面 |
| Node.js / 前端构建 | 不需要 | 前端为原生 HTML / CSS / JavaScript，由后端静态托管，无构建步骤 |

数据库使用 Python 内置 SQLite，无独立数据库服务。系统平台无特殊要求（Windows / macOS / Linux 均可）。

## 快速开始

```bash
# 1. 克隆仓库
git clone <repo-url> && cd DSC5003-course-planner

# 2. 生成 mock 联调库（不污染基线库）
cd database/mock
python generate_mock_data.py     # 生成 DSC5003_Project_SemA_SemB_mock.db（自检 8/32/3/3）
cd ../..

# 3. 用 mock 库启动后端（同时托管前端页面）
python -m backend.server --db database/mock/DSC5003_Project_SemA_SemB_mock.db --port 8123
# 打开 http://127.0.0.1:8123 ，用 demo001 / demo002 / demo003 登录（密码同账号名）

# 4. 跑测试
python -m unittest discover tests -v
```

首次使用默认库（`instance/planner.db`，自动从基线快照创建）时，可用
`python -m backend.server --create-user <用户名>` 注册演示账号。联调与验收一律用第 3 步的 mock 库启动，原因见 `docs/QA_ENV.md`。

## 关键文档

- **GitHub Desktop 上手指南：`docs/GITHUB_GUIDE.md`（第一次提交代码前必读）**
- 数据库 Schema 建表脚本：`database/DSC5003_schema.sql`
- 后端验收 SQL（成员1 官方）：`database/DSC5003_CS6290_backend_acceptance.sql`
- 第二阶段手动验收：`docs/STAGE2_HANDOFF.md`
- 枚举与约束速查表：`docs/DSC5003_constraints_cheatsheet.md`
- 接口约定：`docs/DSC5003_backend_sections_contract_v0.md`
- 全部接口清单：`docs/API.md`
- 分析接口字段契约：`docs/MEMBER3_QUERY_API.md`
- 联调环境与重置：`docs/QA_ENV.md`
- 联调日 Runbook（P01–P08 速查、签核、问题分级）：`docs/QA_RUNBOOK.md`
- ER 图：`docs/erd/`
- **分支管理与协作规范：`docs/BRANCHING.md`（提交代码前必读）**
- 模拟测试数据说明：`database/mock/README.md`

## 数据说明

基线库为 AIMS 快照（2026/2027 Semester A & B，MSDS1 资格范围），非实时余量；开发联调统一使用 `database/mock/` 生成的 mock 库副本。

## 小组成员分工

| 成员 | 角色 | 范围 |
|---|---|---|
| 成员1 Wang Zijie | 数据库架构 | ER 图、Schema、查询封装 |
| 成员2 YE Zicong | 后端 1 | 规则过滤、冲突检测、方案保存 |
| 成员3 LI Juncheng | 后端 2 | 分析接口、连接池与路由封装 |
| 成员4 MA Yixiao | 前端 | 页面与交互组件 |
| 成员5 HUANG Haobin | 数据分析 | 描述性分析、图表、模拟数据 |
| 成员6 LIANG Fengxiang | QA & DevOps | 仓库维护、PR Review、集成测试 |
| 成员7 LIU Ke | PM | 报告、演示视频、进度把控 |

---

# English Version

An MSDS course planning and conflict detection system — the group project of DSC5003 *Storing and Retrieving Data* (Track 1: Database Application Development).

The system uses a CityU AIMS course snapshot as its data source and provides MSDS students with course/section search, prerequisite and credit-rule checks, timetable conflict detection, multi-plan comparison, and descriptive analytics visualizations.

## Directory Structure

```
├── database/            # Database (schema by Member 1, mock data by Member 5)
│   ├── DSC5003_Project_SemA_SemB.db      # AIMS snapshot baseline DB (read-only, do not modify)
│   └── mock/                             # Mock data (script is idempotent and re-runnable)
├── backend/             # Backend API: rule engine, plan management, analytics endpoints (Members 2, 3)
├── frontend/            # Frontend UI & visualizations (Members 4, 5), statically served by the backend
├── tests/               # Unit & integration tests (QA by Member 6)
└── docs/                # API contracts, ERD, QA environment, branching rules, etc.
```

## Dependencies

| Dependency | Requirement | Notes |
|---|---|---|
| Python | 3.9 or higher | Standard library only (`sqlite3`, `http.server`, `hashlib`, etc.) — **no `pip install` of any third-party package is needed** |
| Browser | Any modern browser | For accessing the frontend UI |
| Node.js / frontend build | Not required | The frontend is vanilla HTML / CSS / JavaScript, statically served by the backend with no build step |

The database is Python's built-in SQLite — no separate database server. No OS-specific requirements (Windows / macOS / Linux all work).

## Quick Start

```bash
# 1. Clone the repository
git clone <repo-url> && cd DSC5003-course-planner

# 2. Generate the mock integration database (does not touch the baseline DB)
cd database/mock
python generate_mock_data.py     # generates DSC5003_Project_SemA_SemB_mock.db (self-check 8/32/3/3)
cd ../..

# 3. Start the backend with the mock DB (also serves the frontend pages)
python -m backend.server --db database/mock/DSC5003_Project_SemA_SemB_mock.db --port 8123
# Open http://127.0.0.1:8123 and sign in with demo001 / demo002 / demo003 (password = username)

# 4. Run the tests
python -m unittest discover tests -v
```

For first-time use of the default database (`instance/planner.db`, auto-created from the baseline snapshot), register a demo account with
`python -m backend.server --create-user <username>`. For integration and acceptance, always start with the mock DB in step 3 — see `docs/QA_ENV.md` for why.

## Key Documents

- **GitHub Desktop onboarding: `docs/GITHUB_GUIDE.md` (must read before your first commit)**
- Database schema DDL: `database/DSC5003_schema.sql`
- Backend acceptance SQL (official, by Member 1): `database/DSC5003_CS6290_backend_acceptance.sql`
- Stage-2 manual acceptance: `docs/STAGE2_HANDOFF.md`
- Enum & constraint cheatsheet: `docs/DSC5003_constraints_cheatsheet.md`
- Backend contract: `docs/DSC5003_backend_sections_contract_v0.md`
- Full API reference: `docs/API.md`
- Analytics endpoint field contract: `docs/MEMBER3_QUERY_API.md`
- Integration environment & reset: `docs/QA_ENV.md`
- Integration-day Runbook (P01–P08 cheat sheet, sign-off, issue triage): `docs/QA_RUNBOOK.md`
- ER diagram: `docs/erd/`
- **Branching & collaboration rules: `docs/BRANCHING.md` (must read before committing)**
- Mock data notes: `database/mock/README.md`

## Data Notes

The baseline DB is an AIMS snapshot (2026/2027 Semester A & B, within the MSDS1 eligibility scope); it does not reflect live seat availability. All development and integration work uses a mock DB generated under `database/mock/`.

## Team & Responsibilities

| Member | Role | Scope |
|---|---|---|
| Member 1 Wang Zijie | Database architecture | ER diagram, schema, query layer |
| Member 2 YE Zicong | Backend I | Rule filtering, conflict detection, plan persistence |
| Member 3 LI Juncheng | Backend II | Analytics endpoints, connection pool & routing |
| Member 4 MA Yixiao | Frontend | Pages & interactive components |
| Member 5 HUANG Haobin | Data analytics | Descriptive analytics, charts, mock data |
| Member 6 LIANG Fengxiang | QA & DevOps | Repo maintenance, PR review, integration testing |
| Member 7 LIU Ke | PM | Report, demo video, progress control |
