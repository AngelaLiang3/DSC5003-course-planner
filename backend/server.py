import argparse
import getpass
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import time
from functools import partial
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .analytics import overview
from .db import DEFAULT_DB, ROOT, catalog, connect, initialize
from .queries import capacity_overview, term_comparison
from .rules import calendar, summarize

SESSION_SECONDS = 12 * 60 * 60
ASSETS = {'/': ('index.html', 'text/html'), '/app.js': ('app.js', 'text/javascript'),
          '/style.css': ('style.css', 'text/css')}


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def password_digest(password, salt):
    return hashlib.scrypt(password.encode('utf-8'), salt=salt, n=2**14, r=8, p=1).hex()


def token_digest(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def create_profile(db, username, password):
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,40}', username) or not 8 <= len(password) <= 256:
        raise ValueError('用户名须为 1–40 位字母、数字、点、横线或下划线，密码须为 8–256 个字符')
    salt = secrets.token_bytes(16)
    db.execute('INSERT INTO app_user(student_no, display_name, password_hash) VALUES (?, ?, ?)',
               (username, username, salt.hex() + ':' + password_digest(password, salt)))


def field(body, key, expected, limit=None):
    item = body.get(key)
    if type(item) is not expected or (limit is not None and len(item) > limit):
        raise ApiError(400, f'{key} 参数无效')
    if expected is int and not 1 <= item <= 2**63 - 1:
        raise ApiError(400, f'{key} 参数无效')
    return item


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, db_path, **kwargs):
        self.db_path = db_path
        super().__init__(*args, **kwargs)

    def reply(self, payload, status=200, media='application/json', headers=()):
        if media == 'application/json':
            payload = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', media + '; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        for key, value in headers:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(payload)

    def body(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 65536 or self.headers.get_content_type() != 'application/json':
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (UnicodeError, ValueError):
            raise ApiError(400, '请求须为 JSON 对象，且不超过 64 KiB') from None

    def token(self):
        try:
            cookie = SimpleCookie(self.headers.get('Cookie', ''))
            return token_digest(cookie['planner_session'].value) if 'planner_session' in cookie else ''
        except CookieError:
            return ''

    def profile(self, db):
        result = db.execute("""
            SELECT p.user_id AS owner_id, p.student_no AS username FROM app_session AS s
            JOIN app_user AS p ON p.user_id = s.owner_id
            WHERE s.token_hash = ? AND s.expires_at > ?
        """, (self.token(), int(time.time()))).fetchone()
        if result is None:
            raise ApiError(401, '请登录本地演示账号')
        return dict(result)

    def login(self, db):
        body = self.body()
        username, password = field(body, 'username', str, 40), field(body, 'password', str, 256)
        profile = db.execute('SELECT * FROM app_user WHERE student_no = ?', (username,)).fetchone()
        salt, stored = profile['password_hash'].split(':') if profile else ('00' * 16, '')
        if not hmac.compare_digest(password_digest(password, bytes.fromhex(salt)), stored):
            raise ApiError(401, '账号或密码有误')
        token = secrets.token_urlsafe(32)
        now = int(time.time())
        db.execute('DELETE FROM app_session WHERE expires_at <= ? OR token_hash = ?', (now, self.token()))
        db.execute('INSERT INTO app_session VALUES (?, ?, ?)', (token_digest(token), profile['user_id'], now + SESSION_SECONDS))
        db.commit()
        self.reply({'username': profile['student_no']}, headers=[
            ('Set-Cookie', f'planner_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_SECONDS}'),
        ])

    def owned_plan(self, db, owner, plan_id):
        row = db.execute("""
            SELECT pl.*, p.program_code, t.academic_year, t.term_name
            FROM plan AS pl JOIN program AS p USING (program_id)
            LEFT JOIN academic_term AS t USING (term_id)
            WHERE plan_id = ? AND owner_id = ?
        """, (plan_id, owner)).fetchone()
        if row is None:
            raise ApiError(404, '方案不存在')
        return dict(row)

    def selection(self, db, program_code, term_id, ids):
        available = {
            section['section_id']: {**section, **{k: course[k] for k in (
                'course_code', 'course_title', 'category', 'catalogue_credits',
            )}}
            for course in catalog(db, program_code, term_id)
            for section in course['sections'] if section['status'] != 'cancelled'
        }
        if set(ids) - available.keys():
            raise ApiError(400, '班次不属于所选专业或学期，或已经取消')
        return [available[section_id] for section_id in ids]

    def selection_ids(self, db, plan_id):
        return [r[0] for r in db.execute("""
            SELECT section_id FROM plan_course
            WHERE plan_id = ? AND selection_status = 'selected' ORDER BY section_id
        """, (plan_id,))]

    def scope(self, db, body):
        program = field(body, 'program_code', str, 30)
        term = field(body, 'term_id', int)
        row = db.execute('SELECT program_id FROM program WHERE program_code = ?', (program,)).fetchone()
        if row is None or not db.execute('SELECT 1 FROM academic_term WHERE term_id=?', (term,)).fetchone():
            raise ApiError(400, '专业或学期无效')
        ids = field(body, 'section_ids', list, 200)
        if any(type(i) is not int or i < 1 for i in ids) or len(ids) != len(set(ids)):
            raise ApiError(400, 'section_ids 须为没有重复的正整数列表')
        return row['program_id'], term, ids, self.selection(db, program, term, ids)

    def save(self, db, owner, plan_id=None):
        data = self.body()
        name = field(data, 'plan_name', str, 120).strip()
        notes = field(data, 'notes', str, 2000) if 'notes' in data else ''
        if not name:
            raise ApiError(400, '请输入方案名称')
        db.execute('BEGIN IMMEDIATE')
        if plan_id is not None:
            self.owned_plan(db, owner, plan_id)
        program_id, term_id, ids, sections = self.scope(db, data)
        if plan_id is None:
            plan_id = db.execute("""
                INSERT INTO plan (program_id, term_id, owner_id, plan_name, notes) VALUES (?, ?, ?, ?, ?)
            """, (program_id, term_id, owner, name, notes)).lastrowid
            status = 201
        else:
            db.execute("""
                UPDATE plan SET program_id=?, term_id=?, plan_name=?, notes=?, updated_at=CURRENT_TIMESTAMP
                WHERE plan_id=? AND owner_id=?
            """, (program_id, term_id, name, notes, plan_id, owner))
            db.execute('DELETE FROM plan_course WHERE plan_id = ?', (plan_id,))
            status = 200
        db.executemany('INSERT INTO plan_course(plan_id, section_id) VALUES (?, ?)',
                       [(plan_id, section_id) for section_id in ids])
        payload = {**self.owned_plan(db, owner, plan_id), 'sections': sections, 'summary': summarize(db, sections)}
        db.commit()
        self.reply(payload, status)

    def read_catalog(self, db, path, query):
        academic_year = query.get('academic_year', '')
        term = query.get('term', '')
        program = query.get('program_code', 'MSDS1')
        scope = db.execute('SELECT term_id FROM academic_term WHERE academic_year=? AND term_name=?',
                           (academic_year, term)).fetchone()
        if scope is None or not db.execute('SELECT 1 FROM program WHERE program_code=?', (program,)).fetchone():
            raise ApiError(400, '请提供有效的 academic_year、term 和 program_code')
        code = query.get('course_code', '').strip().upper()
        result = {'academic_year': academic_year, 'term': term, 'program_code': program}
        if path == '/api/analytics/overview':
            try:
                day = int(query['day']) if 'day' in query else None
                credits = float(query['credits']) if 'credits' in query else None
                category = query.get('category', '')
                if day is not None and not 1 <= day <= 7:
                    raise ValueError()
                if credits is not None and not 0 < credits <= 30:
                    raise ValueError()
                if category not in ('', 'core', 'elective', 'other'):
                    raise ValueError()
            except ValueError:
                raise ApiError(400, '类别、学分或上课日无效') from None
            filters = {'search': query.get('search', '').strip().lower(),
                       'category': category, 'credits': credits, 'day': day}
            self.reply({**result, 'filters': filters, **overview(catalog(db, program, scope['term_id']), **filters)})
            return
        if path == '/api/catalog':
            self.reply({**result, 'courses': catalog(db, program, scope['term_id'])})
            return
        if not code:
            raise ApiError(400, '请提供 course_code')
        course = db.execute('SELECT course_title, credits FROM course WHERE course_code=?', (code,)).fetchone()
        if course is None:
            raise ApiError(404, '课程不存在')
        courses = catalog(db, program, scope['term_id'], code)
        self.reply({**result, 'course_code': code, 'course_title': course['course_title'],
                    'catalogue_credits': course['credits'], 'sections': courses[0]['sections'] if courses else []})

    def read_additional_analysis(self, db, path, query):
        academic_year = query.get('academic_year', '')
        program = query.get('program_code', 'MSDS1')
        if not db.execute('SELECT 1 FROM academic_term WHERE academic_year=?',
                          (academic_year,)).fetchone():
            raise ApiError(400, '请提供有效的 academic_year')
        if not db.execute('SELECT 1 FROM program WHERE program_code=?', (program,)).fetchone():
            raise ApiError(400, '请提供有效的 program_code')
        result = {'academic_year': academic_year, 'program_code': program}
        if path == '/api/analytics/term-comparison':
            self.reply({**result, 'terms': term_comparison(db, academic_year, program)})
            return
        term = query.get('term', '')
        scope = db.execute('SELECT term_id FROM academic_term WHERE academic_year=? AND term_name=?',
                           (academic_year, term)).fetchone()
        category = query.get('category', '')
        search = query.get('search', '').strip().lower()
        if scope is None or category not in ('', 'core', 'elective', 'other') or len(search) > 100:
            raise ApiError(400, '学期、类别或搜索条件无效')
        filters = {'search': search, 'category': category}
        self.reply({**result, 'term': term, 'filters': filters,
                    **capacity_overview(db, program, scope['term_id'], **filters)})

    def route(self, db, method, path, query):
        if method == 'GET' and path == '/api/meta':
            self.reply({
                'programs': [dict(row) for row in db.execute('SELECT * FROM program ORDER BY program_code')],
                'terms': [dict(row) for row in db.execute('SELECT * FROM academic_term ORDER BY academic_year, term_name')],
                'sources': [dict(row) for row in db.execute('SELECT * FROM data_source ORDER BY source_id')],
            })
            return
        if method == 'GET' and path in ('/api/catalog', '/api/sections', '/api/analytics/overview'):
            self.read_catalog(db, path, query)
            return
        if method == 'GET' and path in ('/api/analytics/term-comparison', '/api/analytics/capacity'):
            self.read_additional_analysis(db, path, query)
            return
        if method == 'POST' and path == '/api/session':
            self.login(db)
            return
        if method == 'DELETE' and path == '/api/session':
            db.execute('DELETE FROM app_session WHERE token_hash=?', (self.token(),))
            db.commit()
            self.reply({}, headers=[('Set-Cookie', 'planner_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0')])
            return
        if method == 'GET' and path == '/api/session':
            self.reply(self.profile(db))
            return
        if method == 'POST' and path == '/api/plans/validate':
            *_, sections = self.scope(db, self.body())
            self.reply({'sections': sections, 'summary': summarize(db, sections)})
            return
        owner = self.profile(db)['owner_id']
        if path == '/api/plans':
            if method == 'GET':
                self.reply({'plans': [dict(row) for row in db.execute("""
                    SELECT plan_id, plan_name, term_id, updated_at
                    FROM plan WHERE owner_id=? ORDER BY updated_at DESC, plan_id DESC
                """, (owner,))]})
                return
            if method == 'POST':
                self.save(db, owner)
                return
        match = re.fullmatch(r'/api/plans/([1-9][0-9]{0,17})(/calendar\.ics)?', path)
        if match:
            plan_id = int(match[1])
            if method == 'DELETE' and not match[2]:
                if db.execute('DELETE FROM plan WHERE plan_id=? AND owner_id=?', (plan_id, owner)).rowcount != 1:
                    raise ApiError(404, '方案不存在')
                db.commit()
                self.reply({})
                return
            if method == 'PUT' and not match[2]:
                self.save(db, owner, plan_id)
                return
            if method == 'GET':
                db.execute('BEGIN')
                plan = self.owned_plan(db, owner, plan_id)
                sections = self.selection(db, plan['program_code'], plan['term_id'], self.selection_ids(db, plan_id))
                if match[2]:
                    self.reply(calendar(plan_id, plan['plan_name'], sections), media='text/calendar',
                               headers=[('Content-Disposition', f'attachment; filename="plan-{plan_id}.ics"')])
                else:
                    self.reply({**plan, 'sections': sections, 'summary': summarize(db, sections)})
                return
        raise ApiError(404, '接口不存在')

    def run_request(self):
        url = urlsplit(self.path)
        try:
            origin = self.headers.get('Origin')
            if self.command != 'GET' and origin and origin != 'http://' + self.headers.get('Host', ''):
                raise ApiError(403, '仅接受同源请求')
            if self.command == 'GET' and url.path in ASSETS:
                filename, media = ASSETS[url.path]
                self.reply((ROOT / 'frontend' / filename).read_bytes(), media=media)
                return
            query = {key: values[-1] for key, values in parse_qs(url.query).items()}
            with connect(self.db_path) as db:
                self.route(db, self.command, url.path, query)
        except ApiError as error:
            self.reply({'error': str(error)}, error.status)
        except sqlite3.Error as error:
            self.log_error('%s', error)
            self.reply({'error': HTTPStatus.INTERNAL_SERVER_ERROR.phrase}, 500)

    do_GET = do_POST = do_PUT = do_DELETE = run_request


def main():
    parser = argparse.ArgumentParser(description='DSC5003 local demo')
    parser.add_argument('--db', type=Path, default=DEFAULT_DB)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--create-user', metavar='USERNAME')
    parser.add_argument('--init-db', action='store_true')
    options = parser.parse_args()
    initialize(options.db)
    if options.create_user:
        password = getpass.getpass('演示密码（至少 8 个字符）: ')
        if password != getpass.getpass('再次输入: '):
            parser.error('两次密码不同')
        try:
            with connect(options.db) as db:
                create_profile(db, options.create_user, password)
        except (ValueError, sqlite3.IntegrityError) as error:
            parser.error(str(error))
        print('演示账号已创建')
    elif options.init_db:
        print(options.db.resolve())
    else:
        with ThreadingHTTPServer(('127.0.0.1', options.port), partial(Handler, db_path=options.db)) as server:
            print(f'http://127.0.0.1:{server.server_port}', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == '__main__':
    main()
