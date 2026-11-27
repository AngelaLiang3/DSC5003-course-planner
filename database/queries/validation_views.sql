-- ============================================================================
-- DSC5003 选课方案规则校验查询集（SQL 版）
-- 由成员6 依据 DSC5003_constraints_cheatsheet.md 与接口约定 v0.1 编写
-- 用途：成员2 规则引擎 / 成员3 分析接口的 SQL 基础；可直接在后端参数化复用
-- 用法：sqlite3 DSC5003_Project_SemA_SemB_mock.db < validation_views.sql
--       然后 SELECT * FROM v_plan_time_conflict 等视图即可
-- 说明：
--   1. 视图覆盖全部 plan，按 plan_id 过滤即可查单个方案；
--   2. 仅统计 selection_status='selected' 的记录（candidate 备选不参与校验）；
--   3. 时间冲突按接口约定采用半开区间 [start_time, end_time)，
--      同一 (section 对, 星期) 只报告一次，双教室不产生额外冲突行；
--   4. 无固定 Meeting 的班次（如 DSC6002）自然不产生冲突行，无需特判。
-- ============================================================================

-- 幂等：重复加载先删旧视图
DROP VIEW IF EXISTS v_plan_time_conflict;
DROP VIEW IF EXISTS v_plan_duplicate_course;
DROP VIEW IF EXISTS v_plan_prereq_missing;
DROP VIEW IF EXISTS v_plan_credits;
DROP VIEW IF EXISTS v_plan_credit_overload;
DROP VIEW IF EXISTS v_plan_requirement_progress;

-- ---------- 1. 时间冲突检测 ----------
-- 同一方案内两个 selected 班次：星期相同、半开区间重叠、日期窗口重叠
CREATE VIEW v_plan_time_conflict AS
SELECT DISTINCT
    pc1.plan_id,
    pc1.section_id      AS section_a,
    pc2.section_id      AS section_b,
    m1.day_of_week,
    m1.start_time       AS a_start, m1.end_time AS a_end,
    m2.start_time       AS b_start, m2.end_time AS b_end
FROM plan_course pc1
JOIN plan_course pc2
  ON pc2.plan_id = pc1.plan_id
 AND pc2.section_id > pc1.section_id          -- 每对只出现一次
JOIN meeting m1 ON m1.section_id = pc1.section_id
JOIN meeting m2 ON m2.section_id = pc2.section_id
WHERE pc1.selection_status = 'selected'
  AND pc2.selection_status = 'selected'
  AND m1.day_of_week = m2.day_of_week
  AND m1.start_time < m2.end_time            -- 半开区间重叠
  AND m2.start_time < m1.end_time
  AND (                                     -- 日期窗口重叠（NULL 视为全学期）
        m1.start_date IS NULL OR m2.start_date IS NULL
        OR (m1.start_date <= m2.end_date AND m2.start_date <= m1.end_date)
      );

-- ---------- 2. 同课双选检测 ----------
-- 启发式（待成员1确认）：section_code 首字母相同视为平行班（C61/C62），
-- 首字母不同视为配套教学环节（CS6290 CP1 主课 + TP1 辅导班，属正常组合）。
CREATE VIEW v_plan_duplicate_course AS
SELECT
    pc.plan_id,
    t.course_code,
    GROUP_CONCAT(s.section_code, ' + ') AS sections,
    COUNT(*) AS n_sections
FROM plan_course pc
JOIN section s       ON s.section_id = pc.section_id
JOIN term_offering t ON t.offering_id = s.offering_id
WHERE pc.selection_status = 'selected'
GROUP BY pc.plan_id, t.course_code, SUBSTR(s.section_code, 1, 1)
HAVING COUNT(*) > 1;

-- ---------- 3. 先修课检查 ----------
-- 方案内课程的先修课不在同一方案中时报警。
-- 注意：本库无学生历史修读记录，"以往学期已修"无法核验，
-- 报警语义为"方案内未包含先修课，需人工确认是否已修读"。
CREATE VIEW v_plan_prereq_missing AS
SELECT DISTINCT
    pc.plan_id,
    t.course_code,
    cp.prerequisite_code
FROM plan_course pc
JOIN section s             ON s.section_id = pc.section_id
JOIN term_offering t       ON t.offering_id = s.offering_id
JOIN course_prerequisite cp ON cp.course_code = t.course_code
WHERE pc.selection_status = 'selected'
  AND cp.prerequisite_code NOT IN (
        SELECT t2.course_code
        FROM plan_course pc2
        JOIN section s2       ON s2.section_id = pc2.section_id
        JOIN term_offering t2 ON t2.offering_id = s2.offering_id
        WHERE pc2.plan_id = pc.plan_id
          AND pc2.selection_status = 'selected'
      );

-- ---------- 4. 学分统计（按 course_code 去重，CP/TP 只计一次） ----------
CREATE VIEW v_plan_credits AS
SELECT plan_id, term_name, SUM(credits) AS term_credits
FROM (
    SELECT DISTINCT
        pc.plan_id,
        at.term_name,
        t.course_code,
        c.credits
    FROM plan_course pc
    JOIN section s         ON s.section_id = pc.section_id
    JOIN term_offering t   ON t.offering_id = s.offering_id
    JOIN academic_term at  ON at.term_id = t.term_id
    JOIN course c          ON c.course_code = t.course_code
    WHERE pc.selection_status = 'selected'
)
GROUP BY plan_id, term_name;

-- 单学期学分上限检查（上限值库内无定义，暂以参数化示例给出，默认 18）
-- 后端复用时把 18 换成绑定参数 :credit_cap
CREATE VIEW v_plan_credit_overload AS
SELECT plan_id, term_name, term_credits
FROM v_plan_credits
WHERE term_credits > 18;

-- ---------- 5. 毕业要求进度（对照 program_requirement） ----------
-- 按 core/elective 分类汇总方案内学分，与项目要求对照
CREATE VIEW v_plan_requirement_progress AS
SELECT
    p.plan_id,
    pr.category,
    COALESCE(SUM(pcgc.credits), 0) AS plan_credits,
    pr.min_credits                   AS required_credits
FROM plan p
JOIN program_requirement pr ON pr.program_id = p.program_id
LEFT JOIN (
    SELECT DISTINCT
        pc.plan_id,
        t.course_code,
        c.credits,
        pgc.category
    FROM plan_course pc
    JOIN section s         ON s.section_id = pc.section_id
    JOIN term_offering t   ON t.offering_id = s.offering_id
    JOIN course c          ON c.course_code = t.course_code
    JOIN plan pl           ON pl.plan_id = pc.plan_id
    JOIN program_course pgc
      ON pgc.course_code = t.course_code
     AND pgc.program_id  = pl.program_id
    WHERE pc.selection_status = 'selected'
) pcgc ON pcgc.plan_id = p.plan_id AND pcgc.category = pr.category
WHERE pr.category <> 'total'
GROUP BY p.plan_id, pr.category, pr.min_credits;

-- ============================================================================
-- 常用查询示例（后端直接参数化复用）
-- ============================================================================
-- 查单个方案的全部问题（以 plan_id = 2 为例）：
--   SELECT 'conflict' AS issue, * FROM v_plan_time_conflict WHERE plan_id = 2
--   UNION ALL
--   SELECT 'duplicate_course', plan_id, NULL, course_code, ... 
-- 方案对比（P07 vs P08 类场景）：
--   SELECT pc.plan_id, t.course_code, s.section_code
--   FROM plan_course pc
--   JOIN section s ON s.section_id = pc.section_id
--   JOIN term_offering t ON t.offering_id = s.offering_id
--   WHERE pc.plan_id IN (7, 8) AND pc.selection_status = 'selected'
--   ORDER BY t.course_code, pc.plan_id;
