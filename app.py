import csv
from decimal import Decimal, InvalidOperation
from io import TextIOWrapper
from math import isfinite
from secrets import token_hex
from flask import Flask, flash, redirect, render_template, request, send_file, url_for
from attendance_grade_export import build_grade_workbook
from attendance_risk_export import build_risk_workbook
from attendance_risk_query import PASS_RATES, find_at_risk_students
from class_roster import list_students
from course_attendance_query import count_attendance_by_course_and_week, summarize_course_attendance
from course_attendance_trend import TREND_METRICS, build_attendance_trend
from course_query import list_courses
from student_attendance_query import (
    list_attendance_by_course,
    list_students_by_number,
    match_student_names,
)

app = Flask(__name__)
app.secret_key = token_hex(32)

ATTENDANCE_COLUMNS = ("className", "weekNumber", "studentNumber", "studentName", "status")
attendance_records = []


@app.route("/")
def home():
    return render_template("index.html", record_count=len(attendance_records))


@app.route("/import-attendance", methods=["POST"])
def import_attendance():
    uploaded_file = request.files.get("attendance_file")
    if uploaded_file is None or not uploaded_file.filename:
        flash("请先选择 CSV 文件。")
        return redirect(url_for("home"), code=303)

    try:
        with TextIOWrapper(uploaded_file.stream, encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            columns = reader.fieldnames or []
            records = list(reader)
    except (UnicodeDecodeError, csv.Error):
        flash("无法读取文件，请检查它是不是 UTF-8 编码的 CSV。")
        return redirect(url_for("home"), code=303)

    if sorted(columns) != sorted(ATTENDANCE_COLUMNS):
        flash("导入失败，CSV 表头与考勤数据字段不一致。")
    elif not records or any(None in row or None in row.values() for row in records):
        flash("导入失败，CSV 没有考勤记录或有数据行的列数不正确。")
    else:
        attendance_records[:] = records
        flash(f"导入成功，已读取 {uploaded_file.filename}，共 {len(records)} 条记录。")

    return redirect(url_for("home"), code=303)

@app.route("/courses")
def courses():
    course_names = list_courses(attendance_records)
    return render_template("course_query.html", course_names=course_names)


@app.route("/class-roster")
def class_roster():
    records = attendance_records.copy()
    course_names = list_courses(records)
    selected_class = request.args.get("className")
    students = []
    if selected_class and selected_class in course_names:
        students = list_students(records, selected_class)

    return render_template(
        "class_roster.html",
        course_names=course_names,
        selected_class=selected_class,
        students=students,
    )


@app.route("/attendance-risk")
def attendance_risk_query():
    records = attendance_records.copy()
    course_names = list_courses(records)
    pass_rate = request.args.get("passRate", type=int)
    action = request.args.get("action")

    selected_courses = []
    for course_name in request.args.getlist("className"):
        if course_name in course_names and course_name not in selected_courses:
            selected_courses.append(course_name)

    risk_by_course = None
    error = ""
    removed_course = request.args.get("removeClass")
    if removed_course in selected_courses:
        selected_courses.remove(removed_course)
    elif action == "add":
        new_course = request.args.get("newClass")
        if new_course not in course_names:
            error = "请选择要添加的班级。"
        elif new_course not in selected_courses:
            selected_courses.append(new_course)
    elif action == "query":
        if pass_rate not in PASS_RATES:
            error = "请选择出勤及格线。"
        elif not selected_courses:
            error = "请先添加至少一个班级。"
        else:
            risk_by_course = find_at_risk_students(records, selected_courses, pass_rate)

    return render_template(
        "attendance_risk_query.html",
        course_names=course_names,
        pass_rates=PASS_RATES,
        pass_rate=pass_rate,
        available_courses=[name for name in course_names if name not in selected_courses],
        selected_courses=selected_courses,
        risk_by_course=risk_by_course,
        error=error,
    )


@app.route("/student-attendance")
def student_attendance_query():
    records = attendance_records.copy()
    students = list_students_by_number(records)
    search_mode = "number" if request.args.get("mode") == "number" else "name"
    name_query = request.args.get("studentName", "").strip()
    student_number = request.args.get("studentNumber", "").strip() or None

    matched_numbers = []
    if search_mode == "number":
        name_query = ""
    elif student_number is None and name_query:
        matched_numbers = match_student_names(students, name_query)
        if len(matched_numbers) == 1:
            student_number = matched_numbers.pop()

    student_name = students.get(student_number)
    attendance_by_course = {}
    if student_name is not None:
        if search_mode == "name":
            name_query = student_name
        attendance_by_course = list_attendance_by_course(records, student_number)

    return render_template(
        "student_attendance_query.html",
        students=students,
        search_mode=search_mode,
        name_query=name_query,
        matched_numbers=matched_numbers,
        student_number=student_number,
        student_name=student_name,
        attendance_by_course=attendance_by_course,
        no_match=student_name is None and not matched_numbers and bool(name_query or student_number),
    )


@app.route("/course-attendance")
def course_attendance_query():
    records = attendance_records.copy()
    attendance_by_course = count_attendance_by_course_and_week(records)
    weeks_by_course = {
        course_name: sorted(attendance_by_course.get(course_name, {}))
        for course_name in list_courses(records)
    }
    selected_course = request.args.get("className", "")
    mode = request.args.get("mode", "all")
    selected_week = request.args.get("weekNumber", type=int)
    course_weeks = attendance_by_course.get(selected_course, {})

    summary = None
    error = ""
    if selected_course:
        if selected_course not in weeks_by_course:
            error = "请选择已导入的课程。"
        elif mode not in ("single", "all"):
            error = "请选择单周分析或全周分析。"
        elif mode == "single" and selected_week not in course_weeks:
            error = "请选择该课程已有考勤记录的周次。"
        else:
            summary = summarize_course_attendance(
                course_weeks, selected_week if mode == "single" else None
            )

    return render_template(
        "course_attendance_query.html",
        weeks_by_course=weeks_by_course,
        selected_course=selected_course,
        mode=mode,
        selected_week=selected_week,
        summary=summary,
        error=error,
    )


@app.route("/course-attendance-trend")
def course_attendance_trend():
    records = attendance_records.copy()
    course_names = list_courses(records)
    selected_course = request.args.get("className", "")
    submitted = "className" in request.args
    requested_metrics = request.args.getlist("metric") if submitted else ["attendance_rate"]
    selected_metrics = [metric for metric in TREND_METRICS if metric in requested_metrics]
    chart = None
    error = ""

    if submitted:
        if selected_course not in course_names:
            error = "请选择已导入的课程。"
        elif not selected_metrics:
            error = "请至少勾选一项指标。"
        else:
            course_weeks = count_attendance_by_course_and_week(records).get(selected_course, {})
            if course_weeks:
                chart = build_attendance_trend(course_weeks, selected_metrics)
            else:
                error = "该课程暂无可分析的考勤周次。"

    return render_template(
        "course_attendance_trend.html",
        course_names=course_names,
        selected_course=selected_course,
        metrics=TREND_METRICS,
        selected_metrics=selected_metrics,
        chart=chart,
        error=error,
    )


def parse_grade_number(value):
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None

    if not number.is_finite():
        return None
    browser_number = float(number)
    if not isfinite(browser_number) or (number != 0 and browser_number == 0):
        return None
    return number


@app.route("/export/attendance-grades", methods=["GET", "POST"])
def attendance_grade_export():
    records = attendance_records.copy()
    course_names = list_courses(records)
    selected_course = request.form.get("className", "")
    full_score_input = request.form.get("fullScore", "")
    leave_percent_input = request.form.get("leavePercent", "50")
    error = ""

    if request.method == "POST":
        full_score = parse_grade_number(full_score_input)
        leave_percent = parse_grade_number(leave_percent_input)
        if selected_course not in course_names:
            error = "请选择已导入的课程。"
        elif full_score is None or full_score <= 0:
            error = "考勤满分必须大于 0。"
        elif leave_percent is None or not 0 <= leave_percent <= 100:
            error = "请假得分比例必须在 0 到 100 之间。"
        else:
            try:
                workbook = build_grade_workbook(records, selected_course, full_score, leave_percent)
            except ValueError as exc:
                error = str(exc)
            else:
                return send_file(workbook, as_attachment=True, download_name="考勤成绩表.xlsx")

    return render_template(
        "attendance_grade_export.html",
        course_names=course_names,
        selected_course=selected_course,
        full_score=full_score_input,
        leave_percent=leave_percent_input,
        error=error,
    ), 400 if error else 200


@app.route("/export/attendance-risk", methods=["GET", "POST"])
def attendance_risk_export():
    records = attendance_records.copy()
    class_names = list_courses(records)
    error = ""

    if request.method == "POST":
        selected_class = request.form.get("className")
        if selected_class in class_names:
            workbook = build_risk_workbook(records, selected_class)
            return send_file(workbook, as_attachment=True, download_name="考勤警告表.xlsx")
        error = "请选择已导入的班级。"

    return render_template(
        "attendance_risk_export.html",
        class_names=class_names,
        error=error,
    ), 400 if error else 200
