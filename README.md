# DSC5003 Course Planner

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

依赖：Python 3.9+（仅标准库，无第三方依赖）。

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
