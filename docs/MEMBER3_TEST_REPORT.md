# 成员三查询接口测试记录

测试日期：2026-11-29  
测试命令：`python -m unittest discover -s tests -v`

## 结果

```text
Ran 9 tests in 2.340s
OK
```

## 成员三新增测试

| 测试 | 验证内容 |
| --- | --- |
| `test_term_comparison_counts_without_meeting_duplication` | A/B 学期课程、班次、有/无固定时间和多班次课程统计 |
| `test_capacity_filters_and_multilocation_section_count` | 容量、搜索、类别筛选及多地点不重复计数 |
| `test_empty_and_invalid_analysis_requests` | 空结果返回零值；非法学年、专业和类别返回 400 |
| `test_catalog_contract_used_by_timetable` | CS6290 多地点合并及 DSC6002 无固定时间结构 |

## 继承回归测试

原有 5 项测试继续通过，覆盖数据库完整性、课程查询、分析总览、冲突边界、方案隔离、事务和 ICS。新增接口没有改变现有前端所依赖的响应字段。

## HTTP 冒烟测试

实际启动服务器后，三个只读请求均返回 200：

- 学期对比：Semester A 为 13 门课程、19 个班次；Semester B 为 15 门课程、24 个班次。
- 容量查询：CS6290 为 1 门课程、2 个班次、总容量 80。
- 班次查询：CS6290 返回 2 个班次，每个班次的单一时间段包含 2 个地点。
