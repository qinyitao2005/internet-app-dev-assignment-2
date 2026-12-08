def list_courses(records):
    course_names = set()

    for record in records:
        course_names.add(record["className"])

    return sorted(course_names)