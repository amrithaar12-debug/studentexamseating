def add_student(students):
    roll = input("Roll No: ")
    name = input("Name: ")
    dept = input("Dept: ")
    exam = input("Exam: ")

    students.append({
        "roll": roll,
        "name": name,
        "dept": dept,
        "exam": exam
    })

    print("✅ Student added")


def display_students(students):
    if not students:
        print("No students available.")
        return

    for s in students:
        print(f"{s['roll']} | {s['name']} | {s['dept']} | {s['exam']}")


def edit_student(students):
    roll = input("Enter roll to edit: ")

    for s in students:
        if s["roll"] == roll:
            s["name"] = input("New name: ") or s["name"]
            s["dept"] = input("New dept: ") or s["dept"]
            s["exam"] = input("New exam: ") or s["exam"]
            print("✅ Student updated")
            return

    print("❌ Student not found")
