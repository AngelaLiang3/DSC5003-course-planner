# 成员三课程查询与分析接口

## 范围

成员三接口负责只读课程目录、班次结构化和描述性分析。账号、方案写入、冲突规则和 ICS 由现有后端继续负责。所有 SQL 使用绑定参数，查询代码不修改基线或运行时数据库。

数据范围目前为 `MSDS1`、`2026/2027`、Semester A 与 Semester B。

## 共同数据口径

- 课程按 `course_code` 去重。
- 班次按 `section_id` 去重。
- AIMS 可能用多条 Meeting 表示同一时间的多个教室。相同 `section_id + day + start/end time + start/end date` 合并为一个 `time_slot`，原始地点保存在 `locations`。
- 无固定 Meeting 的班次返回 `time_slots: []`，不会产生虚假的全天事件。
- 容量按 Section 聚合，不与 Meeting 联表，避免多教室导致容量翻倍。
- 取消的开课不进入新增的学期对比和容量分析。
- 空筛选结果返回 200、零计数和空数组。

## 课程目录

### GET /api/catalog

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `academic_year` | 是 | 当前为 `2026/2027` |
| `term` | 是 | `Semester A` 或 `Semester B` |
| `program_code` | 否 | 默认 `MSDS1` |

响应的 `courses` 数组包含课程字段和 `sections`。Section 包含 CRN、学分、教师、容量、资格、授课方式、状态和 `time_slots`。

### GET /api/sections

参数与目录接口相同，并增加必填的 `course_code`。课程编号去除首尾空格后转成大写。

- 课程编号不存在：404。
- 课程存在但所选学期没有合资格班次：200，`sections: []`。
- 参数或范围无效：400。

## 分析总览

### GET /api/analytics/overview

参数：`academic_year`、`term`、可选 `program_code`、`search`、`category`、`credits`、`day`。

| 字段 | 含义 |
| --- | --- |
| `course_count` | 过滤后课程数 |
| `section_count` | 过滤后班次数 |
| `by_category` | core、elective、other 的课程数量 |
| `by_catalogue_credits` | 目录学分对应的课程数量 |
| `weekday_hour_sections` | 7×24 的班次密度矩阵 |

每个班次在同一星期和小时最多计一次，多教室不会使热力图重复计数。

## 学期对比

### GET /api/analytics/term-comparison

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `academic_year` | 是 | 要比较的学年 |
| `program_code` | 否 | 默认 `MSDS1` |

示例响应：

```json
{
  "academic_year": "2026/2027",
  "program_code": "MSDS1",
  "terms": [
    {
      "term_id": 1,
      "term_name": "Semester A",
      "course_count": 13,
      "section_count": 19,
      "scheduled_section_count": 16,
      "unscheduled_section_count": 3,
      "multi_section_course_count": 6
    },
    {
      "term_id": 2,
      "term_name": "Semester B",
      "course_count": 15,
      "section_count": 24,
      "scheduled_section_count": 20,
      "unscheduled_section_count": 4,
      "multi_section_course_count": 5
    }
  ]
}
```

## 容量分析

### GET /api/analytics/capacity

| 参数 | 必填 | 说明 |
| --- | --- | --- |
| `academic_year` | 是 | 学年 |
| `term` | 是 | 学期 |
| `program_code` | 否 | 默认 `MSDS1` |
| `search` | 否 | 课程编号或名称，最长 100 字符 |
| `category` | 否 | `core`、`elective` 或 `other` |

查询 CS6290 的关键响应如下：

```json
{
  "course_count": 1,
  "section_count": 2,
  "total_capacity": 80,
  "courses": [
    {
      "course_code": "CS6290",
      "course_title": "Privacy-enhancing Technologies",
      "catalogue_credits": 3,
      "category": "core",
      "section_count": 2,
      "total_capacity": 80,
      "average_capacity": 40.0,
      "maximum_capacity": 40
    }
  ]
}
```

## 前端兼容

成员四现有页面继续使用 `/api/catalog`、`/api/plans/validate` 和 `/api/analytics/overview`，这些响应字段未改变。两个新增分析接口是增量接口，可由后续图表直接使用，不要求改动当前课程规划流程。
