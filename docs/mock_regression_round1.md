# 第一轮 mock 场景回归清单（成员6 QA）

驱动方式：优先用 `/api/plans/validate` 匿名校验；保存/隔离/ICS 用登录后的 `/api/plans`。candidate 记录不送入 validate，只用于 mock 库核对。

启动： `python -m backend.server --db instanceegression.db --port 8000`（首次用 `--create-user demo` 建演示账号）。

## P01 稳妥核心路线（无冲突基准）
- 预期：validate 无 overlap；candidate 不参与 validate
- 涉及学期：[1]
- selected section_ids：term_id 1: [1, 3, 6]
- candidate（仅 mock 核对，不送 validate）：DSC6013 C61=#14
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P02 时间冲突压力测试
- 预期：DSC5002 双班次同课重复 + 与 CS5285 CA2 周五 19:00–21:50 全部重叠
- 涉及学期：[1]
- selected section_ids：term_id 1: [3, 4, 19]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P03 先修课缺失测试
- 预期：当前 stage2 对含先修课课程统一提示“须核实是否已修读 CS5285”，不能判定缺失/满足，需记录为口径限制
- 涉及学期：[2]
- selected section_ids：term_id 2: [22, 23]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P04 学分超限测试
- 预期：总学分 24；stage2 目前只汇总学分，未做上限警告，预期记录缺口
- 涉及学期：[1]
- selected section_ids：term_id 1: [1, 3, 6, 7, 12, 14, 15, 17]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P05 CP/TP 学分去重测试
- 预期：跨 Sem A/Sem B；stage2 validate 单次只支持一个 term_id，需拆两次或记录跨学期计划限制；CS6290 内部 CP1=3、TP1=0 应去重为 3
- 涉及学期：[1, 2]
- selected section_ids：term_id 1: [18], term_id 2: [22, 23]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P06 无固定 Meeting 课程测试
- 预期：DSC6002 time_slots=[]、unscheduled 提示、不参与冲突；CS5487 C61 单独有固定时间
- 涉及学期：[2]
- selected section_ids：term_id 2: [32, 21]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P07 多方案对比A（Sem B）
- 预期：与 P08 对比新增/移除/更换；candidate 不入 validate
- 涉及学期：[2]
- selected section_ids：term_id 2: [30, 20, 25, 28]
- candidate（仅 mock 核对，不送 validate）：DSC6007 C01=#36
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）

## P08 多方案对比B（Sem B）
- 预期：与 P07 对比；CS5487 C01→C61 应标记更换，DSC6007 candidate→selected 标记新增
- 涉及学期：[2]
- selected section_ids：term_id 2: [31, 21, 24, 26, 36]
- 结果：☐ pass ☐ fail（fail 写入 `docs/integration_issues.md`）
