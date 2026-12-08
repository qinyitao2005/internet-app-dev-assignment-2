def list_students_by_number(records):
    students = {}
    for record in records:
        students[record["studentNumber"]] = record["studentName"]
    return students


def match_student_names(students, name_query):
    exact_matches = []
    prefix_matches = []
    for student_number, student_name in students.items():
        if student_name == name_query:
            exact_matches.append(student_number)
        elif student_name.startswith(name_query):
            prefix_matches.append(student_number)
    return exact_matches or prefix_matches


def _week_order(record):
    week = record["weekNumber"]
    try:
        return (0, int(week))
    except ValueError:
        return (1, week)


def list_attendance_by_course(records, student_number):
    attendance_by_course = {}
    for record in records:
        if record["studentNumber"] == student_number:
            course_name = record["className"]
            attendance_by_course.setdefault(course_name, []).append(record)

    for course_records in attendance_by_course.values():
        course_records.sort(key=_week_order)

    return dict(sorted(attendance_by_course.items()))
