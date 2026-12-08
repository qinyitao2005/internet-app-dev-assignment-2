from collections import Counter


def count_attendance_by_course_and_week(records):
    courses = {}
    for record in records:
        try:
            week = int(record["weekNumber"])
        except ValueError:
            continue
        if week < 1:
            continue

        course_weeks = courses.setdefault(record["className"], {})
        if week not in course_weeks:
            course_weeks[week] = Counter()
        course_weeks[week][record["status"]] += 1

    return courses


def summarize_course_attendance(course_weeks, selected_week=None):
    if selected_week is None:
        counts = Counter()
        for week_counts in course_weeks.values():
            counts.update(week_counts)
    else:
        counts = course_weeks.get(selected_week, Counter())

    present = counts["已签到"]
    leave = counts["请假"]
    absent = counts["缺勤"]
    effective_total = present + absent
    total = effective_total + leave

    return {
        "present": present,
        "leave": leave,
        "absent": absent,
        "total": total,
        "attendance_rate": present / effective_total if effective_total else None,
        "leave_rate": leave / total if total else None,
        "absence_rate": absent / effective_total if effective_total else None,
    }
