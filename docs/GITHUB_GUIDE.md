# 十分钟上手 GitHub Desktop（DSC5003 小组专用）

> 适用人：**成员2、成员3、成员4**（写代码的三位必须会）。
> 成员7 可以不学：文档类产出微信发给 LIANG Fengxiang（成员2，兼代成员5/成员6 职责），由他代提交。
> 注：成员5、成员6 自任务分配后失联，其职责（数据分析、QA/仓库）暂由 LIANG Fengxiang 兼代；若归队可移交。
> 工具：**GitHub Desktop**（图形界面，不用敲任何命令）。

## 一、一次性准备（约 15 分钟，只做一次）

1. **注册 GitHub 账号**：打开 https://github.com → Sign up，用学校邮箱注册。把用户名发给成员6。
2. **等 LIANG Fengxiang 邀请**：他会把你们加为仓库 collaborator，你的邮箱会收到邀请邮件，点 Accept。
3. **安装 GitHub Desktop**：https://desktop.github.com 下载安装，用你的 GitHub 账号登录。
4. **克隆仓库**：GitHub Desktop 里 File → Clone Repository → 找到 `DSC5003-course-planner` → Clone。本地选一个你找得到的位置（比如 `D:\code\`）。

✅ 完成后你电脑上就有了整个项目的副本，包括数据库、mock 数据、文档。

## 二、每天的工作循环（6 个动作，全是点按钮）

```
① 同步 → ② 建/切分支 → ③ 写代码 → ④ 提交 → ⑤ 上传 → ⑥ 申请合并
```

**① 开工前同步（Fetch/Pull）**
打开 GitHub Desktop，先确认顶部分支显示 `develop`，点右上 **Fetch origin**。如果按钮变成 Pull origin，点它——把别人昨天的成果拉下来。

**② 建自己的功能分支（每个任务建一次）**
顶部中间点 Current Branch → **New Branch**：
- 成员2：`feature/backend-plan-api`
- 成员3：`feature/backend-analytics-api`
- 成员4：`feature/frontend-ui`
- 弹窗问 "based on"，选 **develop**。

**③ 正常写代码**
用你习惯的编辑器（VS Code 等）在克隆下来的文件夹里写。后端代码放 `backend/` 目录，前端放 `frontend/`。

**④ 提交（commit）——建议每天至少一次**
改完文件后，GitHub Desktop 左侧会列出你动过的文件：
- 左下角 Summary 框写一句人话，格式：`feat(backend): 实现方案保存接口`
- 点 **Commit to feature/xxx**。

**⑤ 上传（push）**
点顶部 **Push origin**，你的分支就传到云端了。到这一步，就算你电脑坏了代码也丢不了。

**⑥ 申请合并（PR）——功能做完才做**
菜单 Branch → **Create Pull Request**，会自动打开浏览器：
- 确认是合进 `develop`（不是 main！）
- 描述里写：改了什么 + 怎么验证的（比如"8 个 mock 方案跑 run_validation.py 全过"）
- 点 Create。之后等 LIANG 审，他合并后分支删除，你的代码就进正本了。

## 三、三个人各自的第一步

| 成员 | 第一步做什么 |
|---|---|
| 成员2 | 建 `feature/backend-plan-api` → 在 `backend/` 搭工程骨架 → 方案列表/保存 API 记得带 `owner_id` 过滤（见 `database/migrations/0001_multi_user.sql`）→ commit |
| 成员3 | 建 `feature/backend-analytics-api` → 课程查询接口按 `docs/DSC5003_backend_sections_contract_v0.md` 实现 → commit |
| 成员4 | 建 `feature/frontend-ui` → 在 `frontend/` 起项目 → 先接 mock 库数据做课程列表页 → commit |

## 四、铁律（违反会被 LIANG 打回）

1. **永远不要直接改 `main` 和 `develop`**——仓库已设保护，你也改不动，但别试。
2. **一个分支只做一件事**。方案 API 和图表接口别混在一个分支。
3. **commit 信息必须按格式**：`feat/fix/docs/test(范围): 一句话`。
4. **不要提交这些**：`*_mock.db`（.gitignore 已自动忽略）、账号密码、`node_modules/`。
5. **开 PR 前先自测**：涉及数据库的改动，跑一遍 `database/queries/run_validation.py`，把结果贴进 PR 描述。

## 五、卡住了怎么办

| 症状 | 解法 |
|---|---|
| Push 被拒（rejected） | 有人先传了新代码：先 Fetch → Pull，再 Push |
| 改错分支了 | 别 commit！菜单 Branch → 切回你的分支，未提交的改动会跟着走 |
| 想放弃本地改动 | 右键文件 → Discard Changes（**不可恢复**，慎用） |
| 合并冲突 | 在群里 @LIANG，截图给他，别自己瞎合并 |
| 其他一切问题 | 群里发 GitHub Desktop 截图 + 你在第几步 |

---
*LIANG Fengxiang 维护 · 2026-11-27 · 有问题先查本文档，再喊人*
