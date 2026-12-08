def list_students(records, class_name):
    students = {}

    for record in records:
        if record["className"] == class_name:
            student_number = record["studentNumber"]
            students[student_number] = record["studentName"]

    return sorted(students.items())