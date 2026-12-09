from collections import Counter
from fractions import Fraction
from io import BytesIO
from math import floor

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from class_roster import list_students


def build_grade_workbook(records, course_name, full_score, leave_percent):
    course_records = [record for record in records if record["className"] == course_name]
    students = list_students(course_records, course_name)
    attendance_by_student = {student_number: {} for student_number, _ in students}
    course_weeks = set()

    for record in course_records:
        student_number = record["studentNumber"]
        status = record["status"]
        try:
            week = int(record["weekNumber"])
        except ValueError:
            week = 0
        if week < 1 or not student_number.strip() or status not in ("已签到", "缺勤", "请假"):
            raise ValueError("该课程有无效的周次、学号或考勤状态，请检查 CSV 后重新导入。")

        student_weeks = attendance_by_student[student_number]
        if week in student_weeks and student_weeks[week] != status:
            raise ValueError(f"学号 {student_number} 在第 {week} 周有冲突的考勤状态，请检查 CSV。")
        student_weeks[week] = status
        course_weeks.add(week)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "考勤成绩"
    sheet.merge_cells("A1:G1")
    sheet["A1"] = (
        f"课程：{course_name}  ｜  考勤满分：{full_score:f} 分  ｜  "
        f"请假得分比例：{leave_percent:f}%  ｜  缺勤得 0 分"
    )
    sheet["A1"].alignment = Alignment(vertical="center", wrap_text=True)
    sheet["A1"].font = Font(bold=True)
    sheet.row_dimensions[1].height = 32

    sheet.append(("学号", "姓名", "签到次数", "缺勤次数", "请假次数", "未记录次数", "最终得分"))
    for cell in sheet[2]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor="374151")

    week_count = len(course_weeks)
    points_per_week = Fraction(full_score) / week_count
    leave_weight = Fraction(leave_percent) / 100
    for student_number, student_name in students:
        student_weeks = attendance_by_student[student_number]
        counts = Counter(student_weeks.values())
        present = counts["已签到"]
        absent = counts["缺勤"]
        leave = counts["请假"]
        unrecorded = week_count - len(student_weeks)
        score = points_per_week * (present + leave * leave_weight)
        final_score = floor(score + Fraction(1, 2))
        sheet.append((student_number, student_name, present, absent, leave, unrecorded, final_score))

        # 学号和姓名来自 CSV，按文本写入，包括以等号开头的内容。
        number_cell = sheet.cell(sheet.max_row, 1)
        number_cell.data_type = "s"
        number_cell.number_format = "@"
        sheet.cell(sheet.max_row, 2).data_type = "s"

    for column, width in zip("ABCDEFG", (16, 22, 14, 14, 14, 16, 14)):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "A3"
    sheet.auto_filter.ref = f"A2:G{sheet.max_row}"

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output
