from collections import Counter


PASS_RATES = (50, 60, 70, 80, 90, 100)


def summarize_students_by_course(records, course_names):
    students_by_course = {course_name: {} for course_name in course_names}

    for record in records:
        course_name = record["className"]
        if course_name not in students_by_course:
            continue

        students = students_by_course[course_name]
        student_number = record["studentNumber"]
        if student_number not in students:
            students[student_number] = {
                "student_name": record["studentName"],
                "counts": Counter(),
            }
        students[student_number]["counts"][record["status"]] += 1

    summaries = {}
    for course_name, students in students_by_course.items():
        course_summary = []
        for student_number, student in students.items():
            counts = student["counts"]
            present = counts["已签到"]
            absent = counts["缺勤"]
            effective_total = present + absent
            course_summary.append({
                "student_number": student_number,
                "student_name": student["student_name"],
                "present": present,
                "absent": absent,
                "leave": counts["请假"],
                "attendance_rate": present / effective_total if effective_total else None,
            })
        summaries[course_name] = course_summary
    return summaries


def is_below_attendance_rate(student, minimum_percent):
    present = student["present"]
    effective_total = present + student["absent"]
    # 用整数比较，避免把显示时四舍五入的结果用于分档。
    return 100 * present < minimum_percent * effective_total


def find_at_risk_students(records, course_names, pass_rate):
    risk_by_course = {}
    for course_name, students in summarize_students_by_course(records, course_names).items():
        at_risk = [student for student in students if is_below_attendance_rate(student, pass_rate)]
        at_risk.sort(key=lambda student: (student["attendance_rate"], student["student_number"]))
        risk_by_course[course_name] = at_risk

    return risk_by_course
