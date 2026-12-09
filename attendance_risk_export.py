from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from attendance_risk_query import is_below_attendance_rate, summarize_students_by_course


def get_attendance_message(student):
    if student["attendance_rate"] is None:
        return "暂无有效考勤记录。"
    if is_below_attendance_rate(student, 60):
        return "你的出勤率已低于 60%。请尽快联系任课老师，核对考勤记录并说明缺勤情况。"
    if is_below_attendance_rate(student, 80):
        return "你的出勤率已低于 80%。请留意后续课程安排，按时上课。"
    return "你的出勤率已达到 80%，请继续保持。"


def build_risk_workbook(records, class_name):
    students = summarize_students_by_course(records, [class_name])[class_name]

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "考勤警告"
    sheet.append(("学号", "姓名", "出勤率", "提示词"))
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(fill_type="solid", fgColor="374151")

    for student in sorted(students, key=lambda student: student["student_number"]):
        rate = student["attendance_rate"]
        sheet.append((
            student["student_number"],
            student["student_name"],
            rate if rate is not None else "无有效考勤",
            get_attendance_message(student),
        ))
        row_number = sheet.max_row
        number_cell, name_cell, rate_cell, message_cell = sheet[row_number]
        number_cell.data_type = "s"
        number_cell.number_format = "@"
        name_cell.data_type = "s"
        rate_cell.number_format = "0.00%"
        message_cell.alignment = Alignment(wrap_text=True, vertical="center")
        sheet.row_dimensions[row_number].height = 32

    for column, width in zip("ABCD", (16, 22, 18, 64)):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:D{sheet.max_row}"

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output
