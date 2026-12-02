import hashlib
import json
import sqlite3
import tempfile
import threading
import unittest
from functools import partial
from http.cookiejar import CookieJar
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

from backend.db import BASELINE, connect, initialize
from backend.rules import overlap, overlap_window
from backend.server import Handler, create_profile


class QuietHandler(Handler):
    def log_message(self, *args):
        pass


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / 'planner.db'
        cls.baseline_digest = hashlib.sha256(BASELINE.read_bytes()).digest()
        initialize(cls.path)
        with connect(cls.path) as db:
            create_profile(db, 'first', 'test-password')
            create_profile(db, 'second', 'other-password')
        initialize(cls.path)
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, db_path=cls.path))
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()
        cls.temp.cleanup()

    def request(self, client, path, method='GET', data=None):
        body = json.dumps(data).encode() if data is not None else None
        headers = {'Content-Type': 'application/json'} if body else {}
        request = Request(self.url + path, body, headers, method=method)
        try:
            response = client.open(request, timeout=8)
        except HTTPError as error:
            response = error
        with response:
            payload = response.read()
            if response.headers.get_content_type() == 'application/json':
                payload = json.loads(payload)
            return response.code, payload

    def client(self, username=None, password=None):
        client = build_opener(HTTPCookieProcessor(CookieJar()))
        if username:
            status, _ = self.request(client, '/api/session', 'POST', {'username': username, 'password': password})
            self.assertEqual(status, 200)
        return client

    @staticmethod
    def scope(route, term='Semester B', **filters):
        return route + '?' + urlencode({'academic_year': '2026/2027', 'term': term, **filters})

    def test_database_integrity_and_acceptance_sql(self):
        with connect(self.path) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
            self.assertEqual(db.execute('SELECT program_code FROM program').fetchone()[0], 'MSDS1')
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE section_program_access SET program_code = 'unknown' WHERE section_id=22")
            acceptance = BASELINE.with_name('DSC5003_CS6290_backend_acceptance.sql').read_text(encoding='utf-8')
            sql = '\n'.join(line for line in acceptance.splitlines() if not line.startswith('--'))
            checks = [db.execute(query).fetchall() for query in sql.split(';') if query.strip()]
            self.assertEqual(len(checks), 6)
            self.assertEqual(len(checks[0]), 4)
            self.assertEqual(tuple(checks[1][0]), (2, 4, 2))
            self.assertEqual([row[-2] for row in checks[2]], [2, 2])
            self.assertEqual([row[-2] for row in checks[3]], [3, 0])
            self.assertEqual(tuple(checks[4][0]), (15, 24, 22))
            self.assertTrue(any(row[0] == 'DSC6002' for row in checks[5]))
        self.assertEqual(hashlib.sha256(BASELINE.read_bytes()).digest(), self.baseline_digest)

    def test_catalog_contract(self):
        client = self.client()
        path = '/api/sections'
        status, result = self.request(client, self.scope(path, course_code=' cs6290 '))
        self.assertEqual(status, 200)
        self.assertEqual(result['catalogue_credits'], 3)
        self.assertEqual([s['section_credits'] for s in result['sections']], [3, 0])
        self.assertEqual([len(s['time_slots']) for s in result['sections']], [1, 1])
        self.assertEqual([len(s['time_slots'][0]['locations']) for s in result['sections']], [2, 2])
        self.assertEqual(self.request(client, self.scope(path, course_code='DSC6002'))[1]['sections'][0]['time_slots'], [])
        self.assertEqual(self.request(client, self.scope(path, course_code='DSC8014'))[1]['sections'], [])
        self.assertEqual(self.request(client, self.scope(path, course_code='NO_SUCH_COURSE'))[0], 404)
        self.assertEqual(self.request(client, self.scope(path, term='unknown', course_code='CS6290'))[0], 400)
        self.assertEqual(self.request(client, self.scope(path))[0], 400)

    def test_analytics(self):
        client = self.client()
        path = '/api/analytics/overview'
        for term, expected in [('Semester A', (13, 19)), ('Semester B', (15, 24))]:
            status, stats = self.request(client, self.scope(path, term=term))
            self.assertEqual((status, stats['course_count'], stats['section_count']), (200, *expected))
            self.assertEqual(sum(stats['by_category'].values()), expected[0])
            self.assertEqual(sum(stats['by_catalogue_credits'].values()), expected[0])
        _, result = self.request(client, self.scope(path, search='CS6290', credits=3, day=4))
        self.assertEqual((result['course_count'], result['section_count']), (1, 2))
        self.assertEqual(result['weekday_hour_sections'][3][19:22], [1, 1, 1])
        self.assertEqual(self.request(client, self.scope(path, day=9))[0], 400)

    def test_conflict_and_time_boundaries(self):
        client = self.client()
        scope = {'program_code': 'MSDS1', 'term_id': 2, 'section_ids': [20, 37]}
        status, result = self.request(client, '/api/plans/validate', 'POST', scope)
        self.assertEqual(status, 200)
        self.assertEqual(result['summary']['conflict_count'], 1)
        issue = next(item for item in result['summary']['issues'] if item['kind'] == 'overlap')
        self.assertEqual(issue['section_ids'], [20, 37])
        self.assertEqual(issue['overlap'], {
            'day_of_week': 4, 'start_time': '15:00', 'end_time': '15:50',
            'start_date': '2027-01-14', 'end_date': '2027-04-15',
        })
        scope['section_ids'] = [22, 23]
        _, result = self.request(client, '/api/plans/validate', 'POST', scope)
        summary = result['summary']
        self.assertEqual((summary['conflict_count'], summary['credits'], summary['course_count']), (0, 3, 1))
        self.assertEqual(summary['daily_minutes'], {'4': 160})
        for invalid in ([22, 22], [True], [1], [99999]):
            scope['section_ids'] = invalid
            self.assertEqual(self.request(client, '/api/plans/validate', 'POST', scope)[0], 400)
        slot = {'day_of_week': 4, 'start_time': '19:00', 'end_time': '20:50',
                'start_date': '2027-01-11', 'end_date': '2027-04-17'}
        self.assertFalse(overlap(slot, {**slot, 'start_time': '20:50', 'end_time': '21:50'}))
        self.assertFalse(overlap(slot, {**slot, 'start_date': '2027-01-15', 'end_date': '2027-01-16'}))
        self.assertFalse(overlap(slot, {**slot, 'start_date': '2027-05-01', 'end_date': '2027-05-20'}))
        one_day = overlap_window(slot, {**slot, 'start_date': '2027-01-13', 'end_date': '2027-01-16'})
        self.assertEqual((one_day['start_date'], one_day['end_date']), ('2027-01-14', '2027-01-14'))
        no_dates = {**slot, 'start_date': None, 'end_date': None}
        self.assertIsNone(overlap_window(no_dates, no_dates)['start_date'])

    def test_semester_credit_limit(self):
        client = self.client()
        p04_sections = [1, 3, 6, 7, 12, 14, 15, 17]
        for label, section_ids, credits in (
            ('P01', [1, 3, 6, 14], 12),
            ('at limit', p04_sections[:6], 18),
            ('P04', p04_sections, 24),
        ):
            with self.subTest(case=label):
                status, result = self.request(client, '/api/plans/validate', 'POST', {
                    'program_code': 'MSDS1', 'term_id': 1, 'section_ids': section_ids,
                })
                self.assertEqual(status, 200)
                summary = result['summary']
                self.assertEqual(summary['credits'], credits)
                warnings = [issue for issue in summary['issues'] if issue['kind'] == 'credit_limit']
                self.assertEqual(len(warnings), 1 if label == 'P04' else 0)
                if label == 'P01':
                    self.assertEqual(summary['issues'], [])

    def test_saved_plans_isolation_transactions_and_calendar(self):
        user = self.client('first', 'test-password')
        other = self.client('second', 'other-password')
        self.assertEqual(self.request(self.client(), '/api/plans')[0], 401)
        self.assertEqual(self.request(other, '/api/plans')[1]['plans'], [])
        plan = {'program_code': 'MSDS1', 'term_id': 2, 'section_ids': [22, 23], 'plan_name': '方案 A'}
        status, result = self.request(user, '/api/plans', 'POST', plan)
        self.assertEqual(status, 201)
        path = f"/api/plans/{result['plan_id']}"
        for method, data in [('GET', None), ('PUT', plan), ('DELETE', None)]:
            self.assertEqual(self.request(other, path, method, data)[0], 404)
        self.assertEqual(self.request(other, path + '/calendar.ics')[0], 404)
        self.assertEqual(self.request(user, path, 'PUT', {**plan, 'section_ids': [99999]})[0], 400)
        self.assertEqual(self.request(user, path)[1]['summary']['credits'], 3)
        status, ics = self.request(user, path + '/calendar.ics')
        self.assertEqual(status, 200)
        self.assertEqual(ics.count(b'BEGIN:VEVENT\r\n'), 28)
        self.assertIn(b'DTSTART:20270114T110000Z\r\n', ics)
        self.assertIn(b'LOCATION:CMC M3017 / YEUNG LT-8\r\n', ics)
        self.assertTrue(all(len(line) <= 75 for line in ics.split(b'\r\n')))
        self.assertEqual(self.request(user, '/api/plans', 'POST', {**plan, 'plan_name': '方案 B',
                                                                 'section_ids': [32]})[0], 201)
        self.assertEqual(len(self.request(user, '/api/plans')[1]['plans']), 2)
        self.assertEqual(self.request(user, path, 'PUT', {**plan, 'section_ids': [23]})[1]['summary']['credits'], 0)
        self.assertEqual(self.request(user, path, 'DELETE')[0], 200)
        self.assertEqual(self.request(user, path)[0], 404)
        self.request(user, '/api/session', 'DELETE')
        self.assertEqual(self.request(user, '/api/plans')[0], 401)

    def test_calendar_aims_extra_notice(self):
        user = self.client('first', 'test-password')
        plan = {'program_code': 'MSDS1', 'term_id': 1, 'section_ids': [6], 'plan_name': 'P01'}
        status, result = self.request(user, '/api/plans', 'POST', plan)
        self.assertEqual(status, 201)
        status, ics = self.request(user, f"/api/plans/{result['plan_id']}/calendar.ics")
        self.assertEqual(status, 200)
        self.assertIn('UID:{}-6-0-2026-09-23@dsc5003.local'.format(result['plan_id']).encode(), ics)
        self.assertIn(b'DESCRIPTION:', ics)
        self.assertIn('AIMS 调课/补课'.encode('utf-8'), ics)
        self.assertTrue(all(len(line) <= 75 for line in ics.split(b'\r\n')))
        regular_only = self.request(user, '/api/plans', 'POST',
                                    {**plan, 'plan_name': 'SemB', 'term_id': 2, 'section_ids': [23]})
        _, ics_plain = self.request(user, f"/api/plans/{regular_only[1]['plan_id']}/calendar.ics")
        self.assertNotIn(b'DESCRIPTION:', ics_plain)
        for created in (result['plan_id'], regular_only[1]['plan_id']):
            self.assertEqual(self.request(user, f'/api/plans/{created}', 'DELETE')[0], 200)


if __name__ == '__main__':
    unittest.main()
