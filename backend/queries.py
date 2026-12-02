"""Read-only course catalogue and descriptive analysis queries.

The functions in this module receive an existing SQLite connection.  They do
not open databases, apply migrations, or write application data, which keeps
the member-three query layer independent from the local account and plan
storage owned by the main backend.
"""


def catalog_rows(db, program_code, term_id, course_code=None):
    return db.execute("""
        SELECT c.course_code, c.course_title, c.credits AS catalogue_credits,
               COALESCE(pc.category, 'other') AS category, o.status,
               s.section_id, s.section_code, s.instructor, s.capacity, s.delivery_mode,
               d.crn, d.section_credits, d.access_note, a.access_status,
               m.meeting_id, m.day_of_week, m.start_time, m.end_time,
               m.start_date, m.end_date, m.location, m.meeting_type
        FROM program AS p
        JOIN section_program_access AS a ON a.program_code = p.program_code
        JOIN section AS s ON s.section_id = a.section_id
        JOIN term_offering AS o ON o.offering_id = s.offering_id
        JOIN course AS c ON c.course_code = o.course_code
        LEFT JOIN program_course AS pc ON pc.program_id = p.program_id
            AND pc.course_code = c.course_code
        LEFT JOIN section_aims_detail AS d ON d.section_id = s.section_id
        LEFT JOIN meeting AS m ON m.section_id = s.section_id
        WHERE p.program_code = ? AND o.term_id = ?
          AND (? IS NULL OR c.course_code = ?)
        ORDER BY c.course_code, s.section_code, s.section_id,
                 m.day_of_week, m.start_time, m.start_date, m.meeting_id
    """, (program_code, term_id, course_code, course_code))


def catalog(db, program_code, term_id, course_code=None):
    """Return courses with one section object and grouped time slots per section.

    AIMS can contain more than one meeting row for the same date/time because a
    section lists multiple locations.  Those rows become one time slot whose
    ``locations`` array preserves every source meeting.
    """
    courses, sections, slots = {}, {}, {}
    for row in catalog_rows(db, program_code, term_id, course_code):
        course_key = row['course_code']
        if course_key not in courses:
            courses[course_key] = {
                **{key: row[key] for key in ('course_code', 'course_title', 'catalogue_credits', 'category')},
                'sections': [],
            }
        section_id = row['section_id']
        if section_id not in sections:
            section = {key: row[key] for key in (
                'section_id', 'section_code', 'crn', 'section_credits', 'instructor',
                'capacity', 'access_status', 'access_note', 'delivery_mode', 'status',
            )}
            section['time_slots'] = []
            sections[section_id] = section
            courses[course_key]['sections'].append(section)
        if row['meeting_id'] is None:
            continue
        timing = {key: row[key] for key in (
            'day_of_week', 'start_time', 'end_time', 'start_date', 'end_date', 'meeting_type',
        )}
        key = (section_id, *timing.values())
        if key not in slots:
            slots[key] = {**timing, 'locations': []}
            sections[section_id]['time_slots'].append(slots[key])
        slots[key]['locations'].append({'meeting_id': row['meeting_id'], 'location': row['location']})
    return list(courses.values())


def term_comparison(db, academic_year, program_code):
    """Compare course and section availability across terms in one year."""
    rows = db.execute("""
        WITH scoped_sections AS (
            SELECT t.term_id, t.term_name, o.course_code, s.section_id,
                   EXISTS (
                       SELECT 1 FROM meeting AS m WHERE m.section_id = s.section_id
                   ) AS has_meeting
            FROM academic_term AS t
            JOIN term_offering AS o ON o.term_id = t.term_id
            JOIN section AS s ON s.offering_id = o.offering_id
            JOIN section_program_access AS a ON a.section_id = s.section_id
            WHERE t.academic_year = ?
              AND a.program_code = ?
              AND a.access_status IN ('eligible', 'approval_required')
              AND o.status <> 'cancelled'
        ),
        per_term AS (
            SELECT term_id, term_name,
                   COUNT(DISTINCT course_code) AS course_count,
                   COUNT(DISTINCT section_id) AS section_count,
                   COUNT(DISTINCT CASE WHEN has_meeting THEN section_id END)
                       AS scheduled_section_count,
                   COUNT(DISTINCT CASE WHEN NOT has_meeting THEN section_id END)
                       AS unscheduled_section_count
            FROM scoped_sections
            GROUP BY term_id, term_name
        ),
        per_course AS (
            SELECT term_id, course_code, COUNT(DISTINCT section_id) AS section_count
            FROM scoped_sections
            GROUP BY term_id, course_code
        ),
        multi_section AS (
            SELECT term_id, COUNT(*) AS multi_section_course_count
            FROM per_course
            WHERE section_count > 1
            GROUP BY term_id
        )
        SELECT t.term_id, t.term_name,
               COALESCE(pt.course_count, 0) AS course_count,
               COALESCE(pt.section_count, 0) AS section_count,
               COALESCE(pt.scheduled_section_count, 0) AS scheduled_section_count,
               COALESCE(pt.unscheduled_section_count, 0) AS unscheduled_section_count,
               COALESCE(ms.multi_section_course_count, 0) AS multi_section_course_count
        FROM academic_term AS t
        LEFT JOIN per_term AS pt ON pt.term_id = t.term_id
        LEFT JOIN multi_section AS ms ON ms.term_id = t.term_id
        WHERE t.academic_year = ?
        ORDER BY t.term_id
    """, (academic_year, program_code, academic_year))
    return [dict(row) for row in rows]


def capacity_overview(db, program_code, term_id, search='', category=''):
    """Aggregate section capacity once per section, never once per meeting row."""
    rows = db.execute("""
        SELECT c.course_code, c.course_title,
               c.credits AS catalogue_credits,
               COALESCE(pc.category, 'other') AS category,
               COUNT(DISTINCT s.section_id) AS section_count,
               COALESCE(SUM(s.capacity), 0) AS total_capacity,
               ROUND(AVG(s.capacity), 2) AS average_capacity,
               MAX(s.capacity) AS maximum_capacity
        FROM program AS p
        JOIN section_program_access AS a ON a.program_code = p.program_code
        JOIN section AS s ON s.section_id = a.section_id
        JOIN term_offering AS o ON o.offering_id = s.offering_id
        JOIN course AS c ON c.course_code = o.course_code
        LEFT JOIN program_course AS pc ON pc.program_id = p.program_id
            AND pc.course_code = c.course_code
        WHERE p.program_code = ?
          AND o.term_id = ?
          AND o.status <> 'cancelled'
          AND (? = '' OR INSTR(LOWER(c.course_code || ' ' || c.course_title), ?) > 0)
          AND (? = '' OR COALESCE(pc.category, 'other') = ?)
        GROUP BY c.course_code, c.course_title, c.credits, COALESCE(pc.category, 'other')
        ORDER BY c.course_code
    """, (program_code, term_id, search, search.lower(), category, category))
    courses = [dict(row) for row in rows]
    return {
        'course_count': len(courses),
        'section_count': sum(row['section_count'] for row in courses),
        'total_capacity': sum(row['total_capacity'] for row in courses),
        'courses': courses,
    }
