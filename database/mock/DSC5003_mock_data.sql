-- DSC5003 阶段一模拟测试数据（成员五交付，由 generate_mock_data.py 生成）
-- 幂等：先清空本脚本负责的表，再重新写入
BEGIN TRANSACTION;
DELETE FROM plan_course;
DELETE FROM plan;
DELETE FROM analysis_snapshot;
DELETE FROM data_issue;
DELETE FROM app_user;

INSERT INTO app_user VALUES (1, 'demo001', '演示学生 A（稳妥派）', 'c6aa272adfa0c5ce5bff14c0033dda0e:7c14e8fac001673a46574bba118d16e41978f8f8cc5693d98c345a4ea64237f98dc97bf71260c0a3e2d2ca45a13e506fa006b68ff516a5066620debc76d16bbd');
INSERT INTO app_user VALUES (2, 'demo002', '演示学生 B（压力测试）', '085383058bbe92b30aa47affe170577a:e7cfd0e44c8ce9c7c7b92540d91396a28dafd7d05c6a71e6c3c36edeac9c247ff9fa12982459862a9a67067532a4c20254d35fdbeb8044bf66527bb7dfdadfe6');
INSERT INTO app_user VALUES (3, 'demo003', '演示学生 C（Sem B 规划）', '785b7a57afa465856db2cd2f35ca06b7:3b8dca10006f07bfb48c6d74e00e4e8a32cf627ecbfb41f96f880080ea2611095f22f29ff6e6c093280d49d371b6028b9ff6dfb37c659c861a80ad6960ebd747');

INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (1, 1, 'P01-稳妥核心路线（无冲突基准）', 'Sem A 三门核心课，时间互不冲突，作为回归测试基准。含一条 candidate（备选）记录。', '2026-11-15T10:00:00', '2026-11-15T10:00:00', 1, 1);
INSERT INTO plan_course VALUES (1, 1, 'selected', '2026-11-15T10:00:00');  -- DSC5001 C61
INSERT INTO plan_course VALUES (1, 3, 'selected', '2026-11-15T10:00:00');  -- DSC5002 C61
INSERT INTO plan_course VALUES (1, 6, 'selected', '2026-11-15T10:00:00');  -- DSC5003 C62
INSERT INTO plan_course VALUES (1, 14, 'candidate', '2026-11-15T10:00:00');  -- DSC6013 C61
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (2, 1, 'P02-时间冲突压力测试', 'DSC5002 两个班次 + CS5285 CA2 均为周五 19:00-21:50，且同课双选，应触发冲突与重复选课警告。', '2026-11-15T10:05:00', '2026-11-15T10:05:00', 1, 1);
INSERT INTO plan_course VALUES (2, 3, 'selected', '2026-11-15T10:05:00');  -- DSC5002 C61
INSERT INTO plan_course VALUES (2, 4, 'selected', '2026-11-15T10:05:00');  -- DSC5002 C62
INSERT INTO plan_course VALUES (2, 19, 'selected', '2026-11-15T10:05:00');  -- CS5285 CA2
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (3, 1, 'P03-先修课缺失测试', '直接选 CS6290（先修 CS5285），方案内无 CS5285 记录，应触发先修课不满足警告。', '2026-11-15T10:10:00', '2026-11-15T10:10:00', 1, 2);
INSERT INTO plan_course VALUES (3, 22, 'selected', '2026-11-15T10:10:00');  -- CS6290 CP1
INSERT INTO plan_course VALUES (3, 23, 'selected', '2026-11-15T10:10:00');  -- CS6290 TP1
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (4, 1, 'P04-学分超限测试', 'Sem A 8 门课共 24 学分，超过常见单学期上限，用于学分上限规则测试；时间刻意互不冲突，隔离变量。', '2026-11-15T10:15:00', '2026-11-15T10:15:00', 2, 1);
INSERT INTO plan_course VALUES (4, 1, 'selected', '2026-11-15T10:15:00');  -- DSC5001 C61
INSERT INTO plan_course VALUES (4, 3, 'selected', '2026-11-15T10:15:00');  -- DSC5002 C61
INSERT INTO plan_course VALUES (4, 6, 'selected', '2026-11-15T10:15:00');  -- DSC5003 C62
INSERT INTO plan_course VALUES (4, 7, 'selected', '2026-11-15T10:15:00');  -- DSC6004 C01
INSERT INTO plan_course VALUES (4, 12, 'selected', '2026-11-15T10:15:00');  -- DSC6011 C61
INSERT INTO plan_course VALUES (4, 14, 'selected', '2026-11-15T10:15:00');  -- DSC6013 C61
INSERT INTO plan_course VALUES (4, 15, 'selected', '2026-11-15T10:15:00');  -- DSC6016 C61
INSERT INTO plan_course VALUES (4, 17, 'selected', '2026-11-15T10:15:00');  -- DSC6018 C61
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (5, 1, 'P05-CP/TP学分去重测试', 'Sem A 先修 CS5285 + Sem B CS6290 CP1(3学分)+TP1(0学分)。课程累计学分应为 3+3=6，不得把 TP1 计为独立课程。', '2026-11-15T10:20:00', '2026-11-15T10:20:00', 2, NULL);
INSERT INTO plan_course VALUES (5, 18, 'selected', '2026-11-15T10:20:00');  -- CS5285 CA1
INSERT INTO plan_course VALUES (5, 22, 'selected', '2026-11-15T10:20:00');  -- CS6290 CP1
INSERT INTO plan_course VALUES (5, 23, 'selected', '2026-11-15T10:20:00');  -- CS6290 TP1
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (6, 1, 'P06-无固定Meeting课程测试', 'DSC6002 D61 无固定 Meeting，time_slots 应为空数组且不参与冲突检测；搭配一门有固定时间的课验证混合场景。', '2026-11-15T10:25:00', '2026-11-15T10:25:00', 3, 2);
INSERT INTO plan_course VALUES (6, 32, 'selected', '2026-11-15T10:25:00');  -- DSC6002 D61
INSERT INTO plan_course VALUES (6, 21, 'selected', '2026-11-15T10:25:00');  -- CS5487 C61
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (7, 1, 'P07-多方案对比A（Sem B）', '与 P08 覆盖相同课程的不同班次，供方案对比 API 测试。含一条 candidate（备选）记录。', '2026-11-16T09:00:00', '2026-11-16T09:00:00', 3, 2);
INSERT INTO plan_course VALUES (7, 30, 'selected', '2026-11-16T09:00:00');  -- DSC6001 C61
INSERT INTO plan_course VALUES (7, 20, 'selected', '2026-11-16T09:00:00');  -- CS5487 C01
INSERT INTO plan_course VALUES (7, 25, 'selected', '2026-11-16T09:00:00');  -- CS6493 CP1
INSERT INTO plan_course VALUES (7, 28, 'selected', '2026-11-16T09:00:00');  -- CS6493 TP1
INSERT INTO plan_course VALUES (7, 36, 'candidate', '2026-11-16T09:00:00');  -- DSC6007 C01
INSERT INTO plan(plan_id, program_id, plan_name, notes, created_at, updated_at, owner_id, term_id) VALUES (8, 1, 'P08-多方案对比B（Sem B）', '与 P07 同课不同班，供方案对比 API 测试。', '2026-11-16T09:05:00', '2026-11-16T09:05:00', 3, 2);
INSERT INTO plan_course VALUES (8, 31, 'selected', '2026-11-16T09:05:00');  -- DSC6001 C62
INSERT INTO plan_course VALUES (8, 21, 'selected', '2026-11-16T09:05:00');  -- CS5487 C61
INSERT INTO plan_course VALUES (8, 24, 'selected', '2026-11-16T09:05:00');  -- CS6493 CA1
INSERT INTO plan_course VALUES (8, 26, 'selected', '2026-11-16T09:05:00');  -- CS6493 TA1
INSERT INTO plan_course VALUES (8, 36, 'selected', '2026-11-16T09:05:00');  -- DSC6007 C01

INSERT INTO analysis_snapshot(snapshot_name, data_version, filter_context, metrics, generated_at) VALUES ('选课热度（按课程）', 'mock-v1', '{"scope": "all_mock_plans", "selection_status": "selected"}', '{"course_selection_counts": [{"course_code": "CS6290", "selected": 4}, {"course_code": "CS6493", "selected": 4}, {"course_code": "DSC5002", "selected": 4}, {"course_code": "CS5487", "selected": 3}, {"course_code": "CS5285", "selected": 2}, {"course_code": "DSC5001", "selected": 2}, {"course_code": "DSC5003", "selected": 2}, {"course_code": "DSC6001", "selected": 2}, {"course_code": "DSC6002", "selected": 1}, {"course_code": "DSC6004", "selected": 1}, {"course_code": "DSC6007", "selected": 1}, {"course_code": "DSC6011", "selected": 1}, {"course_code": "DSC6013", "selected": 1}, {"course_code": "DSC6016", "selected": 1}, {"course_code": "DSC6018", "selected": 1}]}', '2026-11-16T12:00:00');
INSERT INTO analysis_snapshot(snapshot_name, data_version, filter_context, metrics, generated_at) VALUES ('上课时间段分布（按星期）', 'mock-v1', '{"scope": "all_mock_plans", "basis": "meeting.day_of_week"}', '{"day_of_week_counts": [{"day_of_week": 1, "plan_section_pairs": 2}, {"day_of_week": 2, "plan_section_pairs": 2}, {"day_of_week": 3, "plan_section_pairs": 7}, {"day_of_week": 4, "plan_section_pairs": 9}, {"day_of_week": 5, "plan_section_pairs": 6}, {"day_of_week": 6, "plan_section_pairs": 5}]}', '2026-11-16T12:00:00');
INSERT INTO analysis_snapshot(snapshot_name, data_version, filter_context, metrics, generated_at) VALUES ('各方案学分总量（课程去重）', 'mock-v1', '{"scope": "all_mock_plans", "dedup": "course_code"}', '{"plan_credits": [{"plan_id": 1, "total_credits": 9.0}, {"plan_id": 2, "total_credits": 6.0}, {"plan_id": 3, "total_credits": 3.0}, {"plan_id": 4, "total_credits": 24.0}, {"plan_id": 5, "total_credits": 6.0}, {"plan_id": 6, "total_credits": 6.0}, {"plan_id": 7, "total_credits": 9.0}, {"plan_id": 8, "total_credits": 12.0}]}', '2026-11-16T12:00:00');

INSERT INTO data_issue(source_id, issue_type, related_table, related_key, description, issue_status, resolution_note, created_at) VALUES (2, 'other', 'meeting', 'CS6290-CP1', 'AIMS 同一时间段同时显示两处教室（CMC M3017 / YEUNG LT-8），已按一对多关系原样保留，不能推测学生需同时到两间教室。', 'open', NULL, '2026-11-16T12:00:00');
INSERT INTO data_issue(source_id, issue_type, related_table, related_key, description, issue_status, resolution_note, created_at) VALUES (2, 'missing', 'section', 'CS6290-*', 'Semester B 各班 delivery_mode 未定；AIMS 的 WEB=Y 标记不能解读为线上教学。', 'open', NULL, '2026-11-16T12:00:00');
INSERT INTO data_issue(source_id, issue_type, related_table, related_key, description, issue_status, resolution_note, created_at) VALUES (2, 'invalid', 'section_program_access', 'DSC8014-*', 'DSC8014 在 Sem B 无明确 MSDS1 可选班次，资格查询不得将其混入 MSDS1 结果。', 'resolved', '已在 v_msds1_2026_27_sem_b 视图中按 programmes_allowed 过滤，2026-11-10 只读核验通过。', '2026-11-16T12:00:00');
COMMIT;
