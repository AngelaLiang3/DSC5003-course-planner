import json
import tempfile
import threading
import unittest
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend.db import initialize
from backend.server import Handler


class QuietHandler(Handler):
    def log_message(self, *args):
        pass


class MemberThreeQueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / 'planner.db'
        initialize(cls.path)
        cls.server = ThreadingHTTPServer(
            ('127.0.0.1', 0), partial(QuietHandler, db_path=cls.path)
        )
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()
        cls.temp.cleanup()

    def get(self, route, **query):
        suffix = '?' + urlencode(query) if query else ''
        request = Request(self.url + route + suffix)
        try:
            response = urlopen(request, timeout=8)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.loads(response.read())

    def test_term_comparison_counts_without_meeting_duplication(self):
        status, result = self.get(
            '/api/analytics/term-comparison',
            academic_year='2026/2027', program_code='MSDS1',
        )
        self.assertEqual(status, 200)
        self.assertEqual(result['terms'], [
            {
                'term_id': 1, 'term_name': 'Semester A',
                'course_count': 13, 'section_count': 19,
                'scheduled_section_count': 16, 'unscheduled_section_count': 3,
                'multi_section_course_count': 6,
            },
            {
                'term_id': 2, 'term_name': 'Semester B',
                'course_count': 15, 'section_count': 24,
                'scheduled_section_count': 20, 'unscheduled_section_count': 4,
                'multi_section_course_count': 5,
            },
        ])

    def test_capacity_filters_and_multilocation_section_count(self):
        status, result = self.get(
            '/api/analytics/capacity', academic_year='2026/2027',
            term='Semester B', program_code='MSDS1', search='CS6290',
        )
        self.assertEqual(status, 200)
        self.assertEqual((result['course_count'], result['section_count'], result['total_capacity']),
                         (1, 2, 80))
        course = result['courses'][0]
        self.assertEqual(course['course_code'], 'CS6290')
        self.assertEqual((course['section_count'], course['total_capacity'],
                          course['average_capacity'], course['maximum_capacity']),
                         (2, 80, 40.0, 40))

        status, core = self.get(
            '/api/analytics/capacity', academic_year='2026/2027',
            term='Semester B', program_code='MSDS1', category='core',
        )
        self.assertEqual(status, 200)
        self.assertEqual(core['course_count'], 2)
        self.assertTrue(all(item['category'] == 'core' for item in core['courses']))

    def test_empty_and_invalid_analysis_requests(self):
        status, empty = self.get(
            '/api/analytics/capacity', academic_year='2026/2027',
            term='Semester B', program_code='MSDS1', search='not-a-real-course',
        )
        self.assertEqual(status, 200)
        self.assertEqual((empty['course_count'], empty['section_count'],
                          empty['total_capacity'], empty['courses']), (0, 0, 0, []))

        invalid_cases = [
            {'academic_year': 'unknown', 'program_code': 'MSDS1'},
            {'academic_year': '2026/2027', 'program_code': 'unknown'},
        ]
        for query in invalid_cases:
            self.assertEqual(self.get('/api/analytics/term-comparison', **query)[0], 400)
        self.assertEqual(self.get(
            '/api/analytics/capacity', academic_year='2026/2027',
            term='Semester B', program_code='MSDS1', category='invalid',
        )[0], 400)

    def test_catalog_contract_used_by_timetable(self):
        common = {'academic_year': '2026/2027', 'term': 'Semester B'}
        status, course = self.get('/api/sections', **common, course_code='CS6290')
        self.assertEqual(status, 200)
        self.assertEqual(len(course['sections']), 2)
        self.assertEqual([len(item['time_slots']) for item in course['sections']], [1, 1])
        self.assertEqual([len(item['time_slots'][0]['locations']) for item in course['sections']], [2, 2])

        status, unscheduled = self.get('/api/sections', **common, course_code='DSC6002')
        self.assertEqual(status, 200)
        self.assertEqual(unscheduled['sections'][0]['time_slots'], [])


if __name__ == '__main__':
    unittest.main()
