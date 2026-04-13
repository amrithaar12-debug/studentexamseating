import openpyxl
import os

def load_from_excel(students):
    filename = input("Enter Excel file path (.xlsx): ").strip()

    if not filename.endswith(".xlsx"):
        print("❌ Only .xlsx files are supported")
        return

    if not os.path.exists(filename):
        print("❌ File not found")
        return

    try:
        wb = openpyxl.load_workbook(filename)
    except Exception as e:
        print("❌ Cannot open Excel file:", e)
        return

    sheet = wb.active
    students.clear()

    for row in sheet.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue

        students.append({
            "roll": str(row[0]).strip(),
            "name": str(row[1]).strip(),
            "dept": str(row[2]).strip(),
            "exam": str(row[3]).strip()
        })

    print(f"✅ Loaded {len(students)} students from Excel")
