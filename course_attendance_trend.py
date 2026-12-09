from math import ceil

from course_attendance_query import summarize_course_attendance


TREND_METRICS = {
    "attendance_rate": {"label": "出勤率", "color": "#1859b7", "dash": "none"},
    "absence_rate": {"label": "缺勤率", "color": "#b63b22", "dash": "7 4"},
    "leave_rate": {"label": "请假率", "color": "#137661", "dash": "2 4"},
}


def build_attendance_trend(course_weeks, selected_metrics):
    weeks = sorted(course_weeks)
    first_week, last_week = weeks[0], weeks[-1]
    left, right = 64, 864
    top, bottom = 24, 268
    label_interval = max(1, ceil((len(weeks) - 1) / 15))

    rows = []
    for index, week in enumerate(weeks):
        x = (left + right) / 2
        if first_week != last_week:
            x = left + (right - left) * (week - first_week) / (last_week - first_week)
        rows.append({
            "week": week,
            "x": x,
            "show_label": index % label_interval == 0 or week == last_week,
            "summary": summarize_course_attendance(course_weeks, week),
        })

    series = []
    for metric in selected_metrics:
        segments = []
        segment = []
        for row in rows:
            rate = row["summary"][metric]
            if rate is None:
                segment = []
                continue

            # 缺少记录或没有有效比例的周次不连线。
            if not segment or row["week"] != segment[-1]["week"] + 1:
                segment = []
                segments.append(segment)
            segment.append({
                "week": row["week"],
                "x": row["x"],
                "y": bottom - (bottom - top) * rate,
                "rate": rate,
            })
        series.append({"key": metric, "segments": segments})

    return {"rows": rows, "series": series, "left": left, "right": right, "top": top, "bottom": bottom}
