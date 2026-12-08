from collections import Counter


PASS_RATES = (50, 60, 70, 80, 90, 100)


def find_at_risk_students(records, course_names, pass_rate):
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

    risk_by_course = {}
    for course_name, students in students_by_course.items():
        at_risk = []
        for student_number, student in students.items():
            counts = student["counts"]
            present = counts["已签到"]
            absent = counts["缺勤"]
            effective_total = present + absent

            # 用整数比较，避免四舍五入影响及格判断。
            if effective_total and 100 * present < pass_rate * effective_total:
                at_risk.append({
                    "student_number": student_number,
                    "student_name": student["student_name"],
                    "present": present,
                    "absent": absent,
                    "leave": counts["请假"],
                    "attendance_rate": present / effective_total,
                })

        at_risk.sort(key=lambda student: (student["attendance_rate"], student["student_number"]))
        risk_by_course[course_name] = at_risk

    return risk_by_course
