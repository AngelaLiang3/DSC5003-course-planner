# 前后端接口

前端与 API 共用地址。写入请求使用 JSON，错误返回 {"error":"说明"}。

| 接口 | 用途 |
| --- | --- |
| GET /api/meta | 获取专业、学期和数据来源 |
| GET /api/catalog | 获取课程、班次和时间 |
| GET /api/sections | 按课程编号获取班次 |
| GET /api/analytics/overview | 获取课程类别、目录学分和每小时班次分布 |
| GET /api/analytics/term-comparison | 对比同一学年各学期的课程/班次供给（成员3） |
| GET /api/analytics/capacity | 按课程统计班次数与容量，支持 search/category 过滤（成员3） |
| GET / POST / DELETE /api/session | 查身份、登录、退出 |
| POST /api/plans/validate | 校验班次并返回方案摘要，可匿名使用 |
| GET / POST /api/plans | 列出或创建当前账号的方案 |
| GET / PUT / DELETE /api/plans/{id} | 读取、替换或删除方案 |
| GET /api/plans/{id}/calendar.ics | 下载方案日历 |

## 查询课程和统计

目录、班次与分析接口都需要 academic_year 和 term，program_code 默认 MSDS1。班次查询另需 course_code。分析接口支持关键词 search、类别 category、目录学分 credits 和星期 day。星期一为 1。

`/api/analytics/term-comparison` 只需 academic_year 和 program_code，返回各学期课程数、班次数、有固定时间/无固定时间班次数与多班次课程数，容量按班次聚合、同一时段多教室不重复计数；空结果返回空 JSON，不报错。接口契约详见 `docs/MEMBER3_QUERY_API.md`（随成员3 交付入库）。

~~~http
GET /api/sections?academic_year=2026%2F2027&term=Semester%20B&course_code=CS6290
~~~

班次的 time_slots 按星期、时间和日期范围分组，每组 locations 保留所有教室记录，并带 meeting_type 字段（`AIMS regular` / `AIMS extra` / `AIMS timetable`）。meeting_type 为 `AIMS extra` 的时段是 AIMS 记录的调课/补课，仅存在于个别日期范围（如 DSC5003 C62 的 2026-09-23 周三），前端在对应周显示调课注解，日历导出为其 VEVENT 附加 DESCRIPTION 提醒核对。没有固定时间时返回空数组。未知课程返回 404；已知课程在当前范围无班次时返回 200 和空数组。

## 校验和保存方案

~~~json
{
  "program_code": "MSDS1",
  "term_id": 2,
  "section_ids": [22, 23],
  "plan_name": "方案 B"
}
~~~

校验只需要前三个字段。保存时需要 plan_name，notes 可选。登录请求提交 username 和 password，后续通过会话 Cookie 访问方案。未登录返回 401，访问他人的方案返回 404。

校验和方案详情都返回 sections 和 summary。summary 包含课程数、学分及类别构成、有课天数、每日分钟、冲突数和 issues。每条 issue 提供 kind 和 message。时间冲突还提供 section_ids 和 overlap，后者包含星期、重叠起止时间及首次和末次冲突日期。没有日期记录时日期为 null。允许保存有冲突的方案，方便演示和比较。
