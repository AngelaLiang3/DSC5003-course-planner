from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from itertools import combinations, product


# Provisional threshold for the course-planning demo, pending policy confirmation.
CREDIT_LIMIT = 18


def first_occurrence(start, weekday):
    return start + timedelta(days=(weekday - start.isoweekday()) % 7)


def overlap_window(a, b):
    if a['day_of_week'] != b['day_of_week']:
        return None
    if max(a['start_time'], b['start_time']) >= min(a['end_time'], b['end_time']):
        return None
    start = max(a['start_date'] or date.min.isoformat(), b['start_date'] or date.min.isoformat())
    end = min(a['end_date'] or date.max.isoformat(), b['end_date'] or date.max.isoformat())
    if start > end:
        return None
    start_day, end_day = date.fromisoformat(start), date.fromisoformat(end)
    weekday = a['day_of_week']
    offset = (weekday - start_day.isoweekday()) % 7
    if offset > (end_day - start_day).days:
        return None
    last = end_day - timedelta(days=(end_day.isoweekday() - weekday) % 7)
    return {
        'day_of_week': weekday,
        'start_time': max(a['start_time'], b['start_time']),
        'end_time': min(a['end_time'], b['end_time']),
        'start_date': (start_day + timedelta(days=offset)).isoformat() if a['start_date'] or b['start_date'] else None,
        'end_date': last.isoformat() if a['end_date'] or b['end_date'] else None,
    }


def overlap(a, b):
    return overlap_window(a, b) is not None


def minutes(value):
    hour, minute = value[:5].split(':')
    return int(hour) * 60 + int(minute)


def summarize(db, selected):
    issues, credits, by_day = [], {}, defaultdict(set)
    for section in selected:
        code = section['course_code']
        # A zero-credit tutorial contributes time but does not award catalogue credits.
        section_credits = section['section_credits']
        credit = section['catalogue_credits'] if section_credits is None else section_credits
        credits[code] = (section['category'], max(credit, credits.get(code, (None, 0))[1]))
        label = f"{code} {section['section_code']}"
        if section['access_status'] == 'approval_required':
            issues.append({'kind': 'approval', 'message': f'{label} 需要院系批准'})
        if not section['time_slots']:
            issues.append({'kind': 'unscheduled', 'message': f'{label} 暂无固定上课时间'})
        for slot in section['time_slots']:
            by_day[slot['day_of_week']].add((minutes(slot['start_time']), minutes(slot['end_time'])))
    for a, b in combinations(selected, 2):
        labels = f"{a['course_code']} {a['section_code']} / {b['course_code']} {b['section_code']}"
        if a['course_code'] == b['course_code'] and a['section_credits'] != 0 and b['section_credits'] != 0:
            issues.append({'kind': 'duplicate', 'message': f'{labels} 重复选择有学分的班次'})
        for x, y in product(a['time_slots'], b['time_slots']):
            window = overlap_window(x, y)
            if window:
                start, end = window['start_time'], window['end_time']
                issues.append({
                    'kind': 'overlap', 'section_ids': [a['section_id'], b['section_id']],
                    'overlap': window,
                    'message': f"{labels} 在星期{'一二三四五六日'[x['day_of_week']-1]} {start}–{end} 时间重叠",
                })
    for code, other in db.execute('SELECT course_code, excluded_code FROM course_exclusion ORDER BY 1, 2'):
        if code in credits and other in credits:
            issues.append({'kind': 'exclusion', 'message': f'{code} 与 {other} 互斥'})
    for code, prerequisite in db.execute('SELECT * FROM course_prerequisite ORDER BY 1, 2'):
        if code in credits:
            issues.append({'kind': 'prerequisite', 'message': f'{code} 须核实是否已修读 {prerequisite}'})
    by_category = defaultdict(float)
    for category, credit in credits.values():
        by_category[category] += credit
    daily = {}
    for day, intervals in by_day.items():
        end = total = 0
        for start, stop in sorted(intervals):
            total += max(0, stop - max(start, end))
            end = max(end, stop)
        daily[day] = total
    total = sum(by_category.values())
    if total > CREDIT_LIMIT:
        issues.append({
            'kind': 'credit_limit',
            'message': f'方案共 {total:g} 学分，可能超过单学期学分上限 {CREDIT_LIMIT}（须核实）',
        })
    return {
        'course_count': len(credits), 'credits': total,
        'credits_by_category': dict(by_category), 'scheduled_days': len(daily),
        'daily_minutes': daily, 'conflict_count': sum(x['kind'] == 'overlap' for x in issues),
        'issues': issues,
    }


def calendar_escape(value):
    return value.replace('\\', '\\\\').replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\\n').replace(',', '\\,').replace(';', '\\;')


def fold(line):
    chunks, chunk, size = [], '', 0
    for char in line:
        length = len(char.encode('utf-8'))
        if size + length > 75:
            chunks.append(chunk)
            chunk, size = ' ', 1
        chunk += char
        size += length
    return '\r\n'.join([*chunks, chunk])


def calendar(plan_id, name, sections):
    # The supplied CityUHK schedule falls under UTC+08 throughout its date range.
    hk = timezone(timedelta(hours=8))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//DSC5003//Course Planner//ZH',
             'CALSCALE:GREGORIAN', 'X-WR-CALNAME:' + calendar_escape(name)]
    for section in sections:
        for index, slot in enumerate(section['time_slots']):
            if not slot['start_date'] or not slot['end_date']:
                continue
            day = first_occurrence(date.fromisoformat(slot['start_date']), slot['day_of_week'])
            end = date.fromisoformat(slot['end_date'])
            rooms = dict.fromkeys(item['location'] for item in slot['locations'] if item['location'])
            while day <= end:
                start_at = datetime.combine(day, time.fromisoformat(slot['start_time']), hk)
                end_at = datetime.combine(day, time.fromisoformat(slot['end_time']), hk)
                fmt = '%Y%m%dT%H%M%SZ'
                title = f"{section['course_code']} {section['section_code']} {section['course_title']}"
                lines.extend([
                    'BEGIN:VEVENT', f"UID:{plan_id}-{section['section_id']}-{index}-{day}@dsc5003.local",
                    f'DTSTAMP:{stamp}', 'DTSTART:' + start_at.astimezone(timezone.utc).strftime(fmt),
                    'DTEND:' + end_at.astimezone(timezone.utc).strftime(fmt),
                    'SUMMARY:' + calendar_escape(title),
                    'LOCATION:' + calendar_escape(' / '.join(rooms)),
                ])
                if slot.get('meeting_type') == 'AIMS extra':
                    lines.append('DESCRIPTION:' + calendar_escape(
                        '该时段为 AIMS 调课/补课（extra）记录，请与院系通知核对；'
                        '若属替代当周常规课，请手动删除本周对应常规事件。'))
                lines.append('END:VEVENT')
                day += timedelta(days=7)
    lines.append('END:VCALENDAR')
    return ('\r\n'.join(map(fold, lines)) + '\r\n').encode('utf-8')
