# 第一轮 mock 场景回归清单（成员6 QA）

驱动方式：优先用 `/api/plans/validate` 匿名校验；保存/隔离/ICS 用登录后的 `/api/plans`。candidate 记录不送入 validate，只用于 mock 库核对。

启动： `python -m backend.server --db instance
egression.db --port 8000`（首次用 `--create-user demo` 建演示账号）。

## P01 稳妥核心路线（无冲突基准）
- 预期：validate 无 overlap；candidate 不参与 validate
- 涉及学期：[1]
- selected section_ids：term_id 1: [1, 3, 6]
- candidate（仅 mock 核对，不送 validate）：DSC6013 C61=#14
- 结果：pass · credits=9.0 courses=3 conflicts=0 issues={}

## P02 时间冲突压力测试
- 预期：DSC5002 双班次同课重复 + 与 CS5285 CA2 周五 19:00–21:50 全部重叠
- 涉及学期：[1]
- selected section_ids：term_id 1: [3, 4, 19]
- 结果：pass · credits=6.0 courses=2 conflicts=3 issues={'duplicate': 1, 'overlap': 3}

## P03 先修课缺失测试
- 预期：当前 stage2 对含先修课课程统一提示“须核实是否已修读 CS5285”，不能判定缺失/满足，需记录为口径限制
- 涉及学期：[2]
- selected section_ids：term_id 2: [22, 23]
- 结果：pass · credits=3.0 courses=1 conflicts=0 issues={'prerequisite': 1}（“CS6290 须核实是否已修读 CS5285”，与口径限制一致；CP1+TP1 去重为 3 学分）

## P04 学分超限测试
- 预期：总学分 24；stage2 目前只汇总学分，未做上限警告，预期记录缺口
- 涉及学期：[1]
- selected section_ids：term_id 1: [1, 3, 6, 7, 12, 14, 15, 17]
- 结果：pass · credits=24.0 courses=8 conflicts=0 issues={}（学分汇总正确；无单学期上限警告，属已登记缺口）

## P05 CP/TP 学分去重测试
- 预期：跨 Sem A/Sem B；stage2 validate 单次只支持一个 term_id，需拆两次或记录跨学期计划限制；CS6290 内部 CP1=3、TP1=0 应去重为 3
- 涉及学期：[1, 2]
- selected section_ids：term_id 1: [18], term_id 2: [22, 23]
- 结果：pass · 拆两次调用：Sem A credits=3.0 courses=1；Sem B credits=3.0 courses=1（TP1 未计为独立课程，合计 6 学分正确）；跨学期须拆调用，属已登记限制

## P06 无固定 Meeting 课程测试
- 预期：DSC6002 time_slots=[]、unscheduled 提示、不参与冲突；CS5487 C61 单独有固定时间
- 涉及学期：[2]
- selected section_ids：term_id 2: [32, 21]
- 结果：pass · credits=6.0 courses=2 conflicts=0 issues={'unscheduled': 1}

## P07 多方案对比A（Sem B）
- 预期：与 P08 对比新增/移除/更换；candidate 不入 validate
- 涉及学期：[2]
- selected section_ids：term_id 2: [30, 20, 25, 28]
- candidate（仅 mock 核对，不送 validate）：DSC6007 C01=#36
- 结果：pass · credits=9.0 courses=3 conflicts=0 issues={'prerequisite': 1}（“DSC6001 须核实是否已修读 DSC5001”）

## P08 多方案对比B（Sem B）
- 预期：与 P07 对比；CS5487 C01→C61 应标记更换，DSC6007 candidate→selected 标记新增
- 涉及学期：[2]
- selected section_ids：term_id 2: [31, 21, 24, 26, 36]
- 结果：pass · credits=12.0 courses=4 conflicts=0 issues={'prerequisite': 1}；stage2 无方案对比端点（ISS-002），脚本侧集合差异核验：CS5487 C01→C61 更换、CS6493 CP1/TP1→CA1/TA1 更换、DSC6001 C61→C62 更换、DSC6007 新增，全部符合预期

## 第二轮冒烟结论（2026-11-27，成员6）

P03/P04/P05/P07/P08 全部 pass，无新增功能性 bug，成员2 无需修复。驱动方式同第一轮（匿名 `/api/plans/validate`），冒烟脚本为 `tests/qa_smoke_round2.py`（12-05 已入库）。
已知缺口不变：先修课仅提示须核实、无单学期学分上限警告、validate 单学期限制；新增登记 ISS-002（无方案对比端点，P2，待组内确认是否需要）。

## ICS 手机实测（2026-11-27，成员6）

后端直出 `calendar.ics` 提前验证：P01_SemA（42 事件）与 P07_SemB（56 事件）经微信发手机导入成功，课程名、教室、时间显示正常，时间与 AIMS 原始课表一致（X:00–X:50 为学校含 10 分钟休息的排课惯例，非 bug）。
过程中发现并修复 ISS-003（缺 END:VCALENDAR 收尾）。
注意：此为后端文件的提前验证，成员4 前端交付后仍需在完整流程里端到端复测一次。
