from collections import Counter

from .rules import minutes


def overview(courses, search='', category='', credits=None, day=None):
    by_category = Counter()
    by_credits = Counter()
    heat = [[0] * 24 for _ in range(7)]
    section_count = 0
    for course in courses:
        if search and search not in (course['course_code'] + ' ' + course['course_title']).lower():
            continue
        if category and category != course['category']:
            continue
        if credits is not None and credits != course['catalogue_credits']:
            continue
        sections = [section for section in course['sections']
                    if day is None or any(slot['day_of_week'] == day for slot in section['time_slots'])]
        if not sections:
            continue
        by_category[course['category']] += 1
        by_credits[course['catalogue_credits']] += 1
        section_count += len(sections)
        for section in sections:
            cells = {
                (slot['day_of_week'] - 1, hour)
                for slot in section['time_slots'] if day is None or slot['day_of_week'] == day
                for hour in range(minutes(slot['start_time']) // 60, (minutes(slot['end_time']) + 59) // 60)
            }
            for weekday, hour in cells:
                heat[weekday][hour] += 1
    return {
        'course_count': sum(by_category.values()),
        'section_count': section_count,
        'by_category': dict(by_category),
        'by_catalogue_credits': dict(sorted(by_credits.items())),
        'weekday_hour_sections': heat,
    }
