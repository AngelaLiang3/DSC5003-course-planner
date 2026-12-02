import sqlite3
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'database' / 'DSC5003_Project_SemA_SemB.db'
DEFAULT_DB = ROOT / 'instance' / 'planner.db'


@contextmanager
def connect(path):
    db = sqlite3.connect(path, timeout=10, uri=True)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path):
    path = path.resolve()
    if path == BASELINE.resolve():
        raise ValueError('Use a separate writable database for the app')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with TemporaryDirectory(dir=path.parent) as staging:
            snapshot = Path(staging) / 'baseline.db'
            with connect(BASELINE.as_uri() + '?mode=ro') as src, connect(snapshot) as copy:
                src.backup(copy)
            try:
                path.hardlink_to(snapshot)
            except FileExistsError:
                # Another initializer published its baseline first.
                pass
    with connect(path) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute("""
            CREATE TABLE IF NOT EXISTS app_user (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_no TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS app_session (
                token_hash TEXT PRIMARY KEY,
                owner_id INTEGER NOT NULL REFERENCES app_user(user_id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            )
        """)
        columns = {row['name'] for row in db.execute('PRAGMA table_info(plan)')}
        migration = ROOT / 'database' / 'migrations' / '0001_local_plans.sql'
        for statement in migration.read_text(encoding='utf-8').split(';'):
            sql = statement.strip()
            if sql.startswith('ALTER'):
                if sql.split()[5] not in columns:
                    db.execute(sql)
            elif sql:
                db.execute(sql.replace('CREATE INDEX', 'CREATE INDEX IF NOT EXISTS'))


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

