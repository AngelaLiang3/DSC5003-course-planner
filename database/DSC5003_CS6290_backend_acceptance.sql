-- DSC5003 / CS6290 backend acceptance: READ ONLY
-- Database: DSC5003_Project_SemA_SemB.db
-- Semester B 2026/27; section credit vs catalogue credit should remain separate.

-- Test 1: raw database rows (should return 4 rows; CP1 x 2, TP1 x 2).
SELECT academic_year, term_name, course_code, course_title,
       section_id, section_code, crn, catalogue_credits, section_credits,
       access_status, instructor, capacity,
       meeting_id, day_of_week, start_time, end_time,
       start_date, end_date, location
FROM v_msds1_2026_27_sem_b
WHERE academic_year = '2026/2027'
  AND term_name = 'Semester B'
  AND course_code = 'CS6290'
ORDER BY section_code, meeting_id;

-- Test 2: 2 distinct sections, 4 meeting/room records, 2 distinct time occupancies.
SELECT COUNT(DISTINCT section_id) AS expected_sections_2,
       COUNT(meeting_id) AS expected_meeting_rows_4,
       COUNT(DISTINCT section_id || '|' || day_of_week || '|' || start_time || '|' || end_time || '|' || IFNULL(start_date,'') || '|' || IFNULL(end_date,'')) AS expected_time_occupancies_2
FROM v_msds1_2026_27_sem_b
WHERE course_code = 'CS6290';

-- Test 3: one occupied timeslot per section + date window + weekday + time.
-- Same timeslot can list multiple locations; do not count as separate conflicts.
SELECT section_id, section_code, day_of_week, start_time, end_time,
       start_date, end_date,
       COUNT(*) AS location_records,
       GROUP_CONCAT(location, ' / ') AS locations
FROM v_msds1_2026_27_sem_b
WHERE course_code = 'CS6290' AND meeting_id IS NOT NULL
GROUP BY section_id, section_code, day_of_week,
         start_time, end_time, start_date, end_date
ORDER BY section_code, start_time;

-- Test 4: main section 3 credits and tutorial TP1 0, in the same catalogue course.
SELECT section_code, crn, MAX(section_credits) AS section_credits,
       MAX(catalogue_credits) AS catalogue_credits
FROM v_msds1_2026_27_sem_b
WHERE course_code = 'CS6290'
GROUP BY section_id, section_code, crn
ORDER BY section_code;

-- Test 5: term-wide counts, note how the LEFT JOIN retains untimed sections.
SELECT COUNT(DISTINCT course_code) AS courses_15,
       COUNT(DISTINCT section_id) AS sections_24,
       COUNT(meeting_id) AS meetings_22
FROM v_msds1_2026_27_sem_b;

-- Test 6: identify sections with no scheduled time; they must still be returned.
SELECT course_code, section_code, crn, section_credits, access_status
FROM v_msds1_2026_27_sem_b
WHERE meeting_id IS NULL
ORDER BY course_code, section_code;

-- Optional: run these statements individually in DB Browser if needed:
-- PRAGMA integrity_check;
-- PRAGMA foreign_key_check;
