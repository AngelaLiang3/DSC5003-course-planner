-- DSC5003 数据库 Schema 建表脚本
-- 由 DSC5003_Project_SemA_SemB.db 导出（sqlite_master），2026-11-22 已含 A1 修复
-- 用法：sqlite3 newdb.db < DSC5003_schema.sql

PRAGMA foreign_keys = ON;

-- ===== 表 =====

CREATE TABLE academic_term (
    term_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    academic_year   VARCHAR(9) NOT NULL,
    term_name       VARCHAR(16) NOT NULL
                    CHECK (term_name IN ('Semester A', 'Semester B', 'Summer')),
    UNIQUE (academic_year, term_name)
);

CREATE TABLE analysis_snapshot (
    snapshot_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_name   VARCHAR(120) NOT NULL,
    data_version    VARCHAR(80) NOT NULL,
    filter_context  TEXT NOT NULL DEFAULT '{}',
    metrics         TEXT NOT NULL DEFAULT '{}',
    generated_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE course (
    course_code     VARCHAR(30) PRIMARY KEY,
    course_title    VARCHAR(250) NOT NULL,
    credits         NUMERIC NOT NULL CHECK (credits > 0 AND credits <= 30),
    description     TEXT,
    source_id       BIGINT NOT NULL REFERENCES data_source(source_id)
                    ON DELETE RESTRICT
);

CREATE TABLE course_exclusion (
    course_code         VARCHAR(30) NOT NULL REFERENCES course(course_code)
                        ON DELETE CASCADE,
    excluded_code       VARCHAR(30) NOT NULL REFERENCES course(course_code)
                        ON DELETE RESTRICT,
    PRIMARY KEY (course_code, excluded_code),
    CHECK (course_code < excluded_code)
);

CREATE TABLE course_prerequisite (
    course_code         VARCHAR(30) NOT NULL REFERENCES course(course_code)
                        ON DELETE CASCADE,
    prerequisite_code   VARCHAR(30) NOT NULL REFERENCES course(course_code)
                        ON DELETE RESTRICT,
    PRIMARY KEY (course_code, prerequisite_code),
    CHECK (course_code <> prerequisite_code)
);

CREATE TABLE data_issue (
    issue_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id       BIGINT REFERENCES data_source(source_id)
                    ON DELETE SET NULL,
    issue_type      VARCHAR(16) NOT NULL
                    CHECK (issue_type IN ('missing', 'duplicate', 'invalid',
                                         'unmatched', 'other')),
    related_table   VARCHAR(64) NOT NULL,
    related_key     VARCHAR(128),
    description     TEXT NOT NULL,
    issue_status    VARCHAR(12) NOT NULL DEFAULT 'open'
                    CHECK (issue_status IN ('open', 'resolved', 'ignored')),
    resolution_note TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE data_source (
    source_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name     VARCHAR(200) NOT NULL,
    source_kind     VARCHAR(12) NOT NULL
                    CHECK (source_kind IN ('official', 'synthetic', 'other')),
    source_url      TEXT,
    accessed_on     TEXT,
    notes           TEXT
);

CREATE TABLE meeting (
    meeting_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    section_id      BIGINT NOT NULL REFERENCES section(section_id)
                    ON DELETE CASCADE,
    day_of_week     INTEGER NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),
    start_time      TEXT NOT NULL,
    end_time        TEXT NOT NULL,
    start_date      TEXT,
    end_date        TEXT,
    location        VARCHAR(150),
    meeting_type    VARCHAR(50),
    CHECK (end_time > start_time),
    CHECK (
        (start_date IS NULL AND end_date IS NULL)
        OR
        (start_date IS NOT NULL AND end_date IS NOT NULL
         AND end_date >= start_date)
    )
);

CREATE TABLE plan (
    plan_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id      BIGINT NOT NULL REFERENCES program(program_id)
                    ON DELETE RESTRICT,
    plan_name       VARCHAR(120) NOT NULL,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE plan_course (
    plan_id         BIGINT NOT NULL REFERENCES plan(plan_id)
                    ON DELETE CASCADE,
    section_id      BIGINT NOT NULL REFERENCES section(section_id)
                    ON DELETE RESTRICT,
    selection_status VARCHAR(12) NOT NULL DEFAULT 'selected'
                    CHECK (selection_status IN ('selected', 'candidate')),
    added_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (plan_id, section_id)
);

CREATE TABLE program (
    program_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    program_code    VARCHAR(30) NOT NULL UNIQUE,
    program_name    VARCHAR(200) NOT NULL
);

CREATE TABLE program_course (
    program_id      BIGINT NOT NULL REFERENCES program(program_id)
                    ON DELETE CASCADE,
    course_code     VARCHAR(30) NOT NULL REFERENCES course(course_code)
                    ON DELETE RESTRICT,
    category        VARCHAR(12) NOT NULL
                    CHECK (category IN ('core', 'elective', 'other')),
    PRIMARY KEY (program_id, course_code)
);

CREATE TABLE program_requirement (
    program_id      BIGINT NOT NULL REFERENCES program(program_id)
                    ON DELETE CASCADE,
    category        VARCHAR(12) NOT NULL
                    CHECK (category IN ('core', 'elective', 'total')),
    min_credits     NUMERIC NOT NULL
                    CHECK (min_credits >= 0 AND min_credits <= 180),
    PRIMARY KEY (program_id, category)
);

CREATE TABLE section (
    section_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    offering_id     BIGINT NOT NULL REFERENCES term_offering(offering_id)
                    ON DELETE CASCADE,
    section_code    VARCHAR(30) NOT NULL,
    instructor      VARCHAR(150),
    capacity        INTEGER CHECK (capacity >= 0),
    delivery_mode   VARCHAR(12)
                    CHECK (delivery_mode IN ('in_person', 'online', 'hybrid')),
    UNIQUE (offering_id, section_code)
);

CREATE TABLE "section_aims_detail" (
    section_id INTEGER PRIMARY KEY REFERENCES section(section_id) ON DELETE CASCADE,
    source_id INTEGER NOT NULL REFERENCES data_source(source_id) ON DELETE RESTRICT,
    crn TEXT NOT NULL,
    section_credits NUMERIC NOT NULL CHECK(section_credits >= 0),
    campus TEXT,
    level_code TEXT,
    web_flag TEXT,
    language TEXT,
    programmes_allowed TEXT NOT NULL,
    access_note TEXT,
    source_url TEXT NOT NULL,
    accessed_on TEXT NOT NULL
);

CREATE TABLE "section_program_access" (
    section_id    INTEGER NOT NULL REFERENCES section(section_id) ON DELETE CASCADE,
    program_code  TEXT    NOT NULL REFERENCES program(program_code) ON DELETE CASCADE,
    access_status TEXT    NOT NULL CHECK(access_status IN ('eligible', 'approval_required')),
    notes         TEXT,
    PRIMARY KEY (section_id, program_code)
);

CREATE TABLE term_offering (
    offering_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code     VARCHAR(30) NOT NULL REFERENCES course(course_code)
                    ON DELETE RESTRICT,
    term_id         BIGINT NOT NULL REFERENCES academic_term(term_id)
                    ON DELETE RESTRICT,
    status          VARCHAR(12) NOT NULL DEFAULT 'scheduled'
                    CHECK (status IN ('scheduled', 'tentative', 'cancelled', 'unknown')),
    UNIQUE (course_code, term_id)
);

-- ===== 索引 =====

CREATE INDEX idx_course_prerequisite_required
    ON course_prerequisite (prerequisite_code);

CREATE INDEX idx_data_issue_status
    ON data_issue (issue_status, issue_type);

CREATE INDEX idx_meeting_section_day_time
    ON meeting (section_id, day_of_week, start_time);

CREATE INDEX idx_plan_course_section
    ON plan_course (section_id);

CREATE INDEX idx_program_course_category
    ON program_course (program_id, category);

CREATE INDEX idx_section_offering
    ON section (offering_id);

CREATE INDEX idx_term_offering_term
    ON term_offering (term_id);

-- ===== 视图 =====

CREATE VIEW v_msds1_2026_27_sem_a AS
SELECT t.academic_year, t.term_name,
       c.course_code, c.course_title, c.credits AS catalogue_credits,
       s.section_id, s.section_code, d.crn,
       d.section_credits, s.instructor, s.capacity,
       a.access_status, d.programmes_allowed, d.access_note,
       m.meeting_id, m.day_of_week, m.start_time, m.end_time,
       m.start_date, m.end_date, m.location, m.meeting_type,
       d.source_url, d.accessed_on
FROM course c
JOIN term_offering o ON o.course_code=c.course_code
JOIN academic_term t ON t.term_id=o.term_id
JOIN section s ON s.offering_id=o.offering_id
JOIN section_program_access a ON a.section_id=s.section_id
JOIN section_aims_detail d ON d.section_id=s.section_id
LEFT JOIN meeting m ON m.section_id=s.section_id
WHERE t.academic_year='2026/2027'
  AND t.term_name='Semester A'
  AND a.program_code='MSDS1'
  AND a.access_status IN ('eligible', 'approval_required');

CREATE VIEW v_msds1_2026_27_sem_b AS
SELECT t.academic_year, t.term_name,
       c.course_code, c.course_title, c.credits AS catalogue_credits,
       s.section_id, s.section_code, d.crn,
       d.section_credits, s.instructor, s.capacity,
       a.access_status, d.programmes_allowed, d.access_note,
       m.meeting_id, m.day_of_week, m.start_time, m.end_time,
       m.start_date, m.end_date, m.location, m.meeting_type,
       d.source_url, d.accessed_on
FROM course c
JOIN term_offering o ON o.course_code=c.course_code
JOIN academic_term t ON t.term_id=o.term_id
JOIN section s ON s.offering_id=o.offering_id
JOIN section_program_access a ON a.section_id=s.section_id
JOIN section_aims_detail d ON d.section_id=s.section_id
LEFT JOIN meeting m ON m.section_id=s.section_id
WHERE t.academic_year='2026/2027'
  AND t.term_name='Semester B'
  AND a.program_code='MSDS1'
  AND a.access_status IN ('eligible', 'approval_required');

CREATE VIEW v_timetable AS
SELECT
    t.academic_year,
    t.term_name,
    c.course_code,
    c.course_title,
    c.credits,
    s.section_id,
    s.section_code,
    s.instructor,
    m.meeting_id,
    m.day_of_week,
    m.start_time,
    m.end_time,
    m.start_date,
    m.end_date,
    m.location
FROM course AS c
JOIN term_offering AS o ON o.course_code = c.course_code
JOIN academic_term AS t ON t.term_id = o.term_id
JOIN section AS s ON s.offering_id = o.offering_id
LEFT JOIN meeting AS m ON m.section_id = s.section_id;

