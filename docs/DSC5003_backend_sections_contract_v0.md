# DSC5003 课程班次查询接口约定（建议稿 v0.1）

**状态：待后端组员确认。** 这是依据上传的 `DSC5003_Project_SemA_SemB.db` 结构起草的对接约定，不是现有后端 API。数据库只读验证于 2026-11-10；数据源为 AIMS 快照，非实时余量。

## 输入

建议 `GET /api/sections?academic_year=2026%2F2027&term=Semester%20B&course_code=CS6290`。

- `academic_year`：必填，形如 `2026/2027`。
- `term`：必填，`Semester A` / `Semester B`，与数据库 `academic_term.term_name` 一致。
- `course_code`：必填，去首尾空格后大写，示例 `CS6290`。
- 当前版本资格范围固定 `MSDS1`；若未来支持更多专业，需单独明确权限与数据范围。
- 只读请求；使用参数化 SQL；时间使用学校本地时间，不引入未经证实的时区换算。

## 输出结构（建议，待接口评审）

```json
{
  "academic_year": "2026/2027",
  "term": "Semester B",
  "course_code": "CS6290",
  "course_title": "Privacy-enhancing Technologies",
  "catalogue_credits": 3,
  "sections": [
    {
      "section_id": 22,
      "section_code": "CP1",
      "crn": "12937",
      "section_credits": 3,
      "access_status": "eligible",
      "instructor": "CHEN Yufei",
      "capacity": 40,
      "time_slots": [
        {
          "day_of_week": 4,
          "start_time": "19:00",
          "end_time": "20:50",
          "start_date": "2027-01-11",
          "end_date": "2027-04-17",
          "locations": [
            {"meeting_id": 24, "location": "CMC M3017"},
            {"meeting_id": 25, "location": "YEUNG LT-8"}
          ]
        }
      ]
    },
    {
      "section_id": 23,
      "section_code": "TP1",
      "crn": "12938",
      "section_credits": 0,
      "access_status": "eligible",
      "instructor": "CHEN Yufei",
      "capacity": 40,
      "time_slots": [
        {
          "day_of_week": 4,
          "start_time": "21:00",
          "end_time": "21:50",
          "start_date": "2027-01-11",
          "end_date": "2027-04-17",
          "locations": [
            {"meeting_id": 26, "location": "CMC M3017"},
            {"meeting_id": 27, "location": "YEUNG LT-8"}
          ]
        }
      ]
    }
  ]
}
```

注意：两条教室记录并不能证明学生同时去两间教室；目前只确认 AIMS 同时显示两处地点。不能推测未来的教学地点安排。

## 查询数据源和分组规则

- `v_msds1_2026_27_sem_b` 包含学期、课程、班次、AIMS 细节、MSDS1 资格与 Meeting 信息；`Semester A` 使用对应的 A 视图。
- SQL 每行表示一条 AIMS Meeting；多间教室时一个 Section 被重复为多行是正常的一对多 JOIN 结果。
- 先按 `section_id` 建立 Section，随后把 Meeting 按 `(section_id, day_of_week, start_time, end_time, start_date, end_date)` 分组为 `time_slots`。将分组中全部 `(meeting_id, location)` 放入 `locations` 数组。
- 时间冲突检测根据日期窗口、星期和半开区间 `[start_time, end_time)` 判断重叠；同一组 `time_slots` 只计算一次。不同 Section 之间仍需进行正常冲突检测。没有固定 Meeting 的 Section 必须返回 `time_slots: []`。
- 课程累计学分以去重的 `course_code` 为单位并使用确认后的项目计分规则；不能将主课 CP1 与 0 学分辅导班 TP1 计为两门课程。`catalogue_credits` 与 `section_credits` 应分别返回，且不能暗中互相覆盖。
- 不要将 `WEB = Y` 解读为线上教学；`delivery_mode` 在 Semester B 未定。

## 最小验收测试

| 场景 | 预期 |
|---|---|
| Semester B + CS6290 | 2 Sections、4 location/meeting records、2 time slots |
| CS6290 CP1 | CRN 12937，3 section credits，周四 19:00–20:50，两处教室 |
| CS6290 TP1 | CRN 12938，**0 section credits**，周四 21:00–21:50，两处教室 |
| 总时间负担或冲突检测 | CP1 和 TP1 各计一个时间段，不能因为两处教室而重复计算 |
| Semester B + DSC6002 | 无固定 Meeting，但 D61 Section 仍返回，`time_slots: []` |
| Semester B + DSC8014 | 无明确 MSDS1 可选 Section，不得错误混入 MSDS1 查询 |
| 不存在的课程代码 | 建议返回 404；若课程存在但指定学期没有合资格开课，则 200 + 空 sections |
| 缺失 / 不支持的学期参数 | 建议 400 + 清晰错误说明 |

SQL 核验文件：`DSC5003_CS6290_backend_acceptance.sql`，在已验证的合并数据库上通过只读执行。待后端组员发回已实现的路由/请求响应定义后，应按真实接口调整本约定。

## ERD 使用

完整物理模型为 17 张业务表；SQLite 自动表 `sqlite_sequence` 不应加入 ERD。视图 `v_timetable`、`v_msds1_2026_27_sem_a`、`v_msds1_2026_27_sem_b` 应作为查询层标注，不应画成基础实体。完整 DBML 源文件见 `DSC5003_actual_schema_ERD.dbml`。
