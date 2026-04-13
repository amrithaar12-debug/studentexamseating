from flask import Flask, render_template, request, jsonify, send_file
from database import init_db, get_connection
import os
import sqlite3
import json
from seating import arrange_seating
from pdf_generator import generate_pdf
from werkzeug.utils import secure_filename
import openpyxl

latest_seating = None

ALLOWED_EXTENSIONS = {"xlsx"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "uploads"

if not os.path.exists(app.config["UPLOAD_FOLDER"]):
    os.makedirs(app.config["UPLOAD_FOLDER"])

# ----------------------------- Home
@app.route("/welcome")
def welcome():
    return render_template("welcome.html")

@app.route("/")
def home():
    return render_template("welcome.html")

@app.route("/dashboard")
def dashboard():
    return render_template("index.html")

# ----------------------------- Students CRUD

@app.route("/add_student", methods=["POST"])
def add_student_route():
    data = request.json
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO students (roll, name, dept, exam)
            VALUES (?, ?, ?, ?)
        """, (data["roll"], data["name"], data["dept"], data["exam"]))
        conn.commit()
        return jsonify({"message": "Student added"})
    except sqlite3.IntegrityError:
        return jsonify({"error": f"Student with roll {data['roll']} already exists"})
    finally:
        conn.close()

@app.route("/edit_student/<roll>", methods=["POST"])
def edit_student_route(roll):
    data = request.json
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE students
            SET name=?, dept=?, exam=?
            WHERE roll=?
        """, (data["name"], data["dept"], data["exam"], roll))
        conn.commit()
        return jsonify({"message": "Student updated"})
    finally:
        conn.close()

@app.route("/delete_student/<roll>", methods=["POST"])
def delete_student_route(roll):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE roll=?", (roll,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Student deleted"})

@app.route("/get_students", methods=["GET"])
def get_students_route():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students")
    rows = cursor.fetchall()
    conn.close()
    students = [dict(row) for row in rows]
    return jsonify(students)


# ----------------------------- Halls CRUD

@app.route("/configure_halls", methods=["POST"])
def configure_halls_route():
    """
    Expects: { "HallA": [[true,true,false,true], [true,true,true,true]] }
    Each sub-array = one column, each boolean = bench exists (true) or missing (false).
    """
    hall_data = request.json
    conn = get_connection()
    cursor = conn.cursor()
    for hall_name, layout in hall_data.items():
        cursor.execute("""
            INSERT OR REPLACE INTO halls (hall_name, benches)
            VALUES (?, ?)
        """, (hall_name, json.dumps(layout)))
    conn.commit()
    conn.close()
    return jsonify({"message": "Halls configured"})

@app.route("/edit_hall/<hall_name>", methods=["POST"])
def edit_hall_route(hall_name):
    data = request.json
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE halls SET benches=? WHERE hall_name=?
    """, (json.dumps(data["layout"]), hall_name))
    conn.commit()
    conn.close()
    return jsonify({"message": "Hall updated"})

@app.route("/delete_hall/<hall_name>", methods=["POST"])
def delete_hall_route(hall_name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM halls WHERE hall_name=?", (hall_name,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Hall deleted"})

@app.route("/get_halls", methods=["GET"])
def get_halls_route():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM halls")
    hall_rows = cursor.fetchall()
    conn.close()
    halls_list = []
    for row in hall_rows:
        layout = json.loads(row["benches"])
        # Support old format (list of ints) -> auto-convert to new format
        if layout and isinstance(layout[0], int):
            layout = [[True] * n for n in layout]
        halls_list.append({
            "hall_name": row["hall_name"],
            "columns": len(layout),
            "layout": layout   # [[bool,...], [bool,...], ...]
        })
    return jsonify(halls_list)


# ----------------------------- Arrange Seating
@app.route("/arrange", methods=["POST"])
def arrange_route():
    global latest_seating

    data = request.json or {}
    default_seats        = int(data.get("default_seats", 2))
    allow_same_exam      = bool(data.get("allow_same_exam", False))
    allow_fill_same_exam = bool(data.get("allow_fill_same_exam", False))
    fill_count           = int(data.get("fill_count_per_bench", 1))

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM halls")
    hall_rows = cursor.fetchall()
    # halls dict: { hall_name: [benches_per_col, ...] }
    halls_raw = {row["hall_name"]: json.loads(row["benches"]) for row in hall_rows}
    # Normalise to layout format [[bool,...],...]
    halls = {}
    for name, data in halls_raw.items():
        if data and isinstance(data[0], int):
            halls[name] = [[True] * n for n in data]
        else:
            halls[name] = data

    cursor.execute("SELECT * FROM students")
    students = [dict(row) for row in cursor.fetchall()]

    # Load seating history for hall rotation
    cursor.execute("SELECT roll, last_hall FROM seating_history")
    history = {row["roll"]: row["last_hall"] for row in cursor.fetchall()}
    conn.close()

    if not halls:
        return jsonify({"error": "Configure halls first"}), 400

    arranged, unseated, reason = arrange_seating(
        students,
        halls,
        default_seats=default_seats,
        allow_same_exam=allow_same_exam,
        allow_fill_same_exam=allow_fill_same_exam,
        fill_count_per_bench=fill_count,
        history=history,
    )

    # Save new seating history (roll → hall they were just placed in)
    conn2 = get_connection()
    cur2  = conn2.cursor()
    for hall, rows in arranged.items():
        for row in rows:
            for bench_no, bench in row:
                if bench is not None:
                    for student in bench:
                        cur2.execute("""
                            INSERT OR REPLACE INTO seating_history (roll, last_hall)
                            VALUES (?, ?)
                        """, (student["roll"], hall))
    conn2.commit()
    conn2.close()

    latest_seating = (arranged, unseated, reason)

    return jsonify({
        "data": arranged,
        "unseated": unseated,
        "reason": reason
    })


# ----------------------------- Generate PDF
@app.route("/generate_pdf", methods=["GET"])
def generate_pdf_route():
    global latest_seating

    if not latest_seating:
        return jsonify({"error": "Please arrange seating first"}), 400

    exam_date = request.args.get("exam_date", None)
    session   = request.args.get("session", "FN")
    exam_time = request.args.get("exam_time", None)

    filename = "seating_output.pdf"
    generate_pdf(latest_seating, filename, exam_date=exam_date, session=session, exam_time=exam_time)

    return send_file(filename, as_attachment=True)


# ----------------------------- Delete all
@app.route("/delete_all_students", methods=["POST"])
def delete_all_students():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students")
    conn.commit()
    conn.close()
    return jsonify({"message": "All students deleted successfully"})

@app.route("/delete_all_halls", methods=["POST"])
def delete_all_halls():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM halls")
    conn.commit()
    conn.close()
    return jsonify({"message": "All halls deleted successfully"})


# ----------------------------- Upload Excel
@app.route("/upload_excel", methods=["POST"])
def upload_excel():
    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Only .xlsx files allowed"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    added_count = 0
    skipped_rows = 0
    conn = get_connection()
    cursor = conn.cursor()

    try:
        wb = openpyxl.load_workbook(filepath)
        sheet = wb.active
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                skipped_rows += 1
                continue
            roll = str(row[0]).strip() if row[0] else ""
            name = str(row[1]).strip() if row[1] else ""
            dept = str(row[2]).strip() if row[2] else ""
            exam = str(row[3]).strip() if row[3] else ""
            if not roll or not name:
                skipped_rows += 1
                continue
            cursor.execute("SELECT 1 FROM students WHERE roll=?", (roll,))
            if cursor.fetchone():
                skipped_rows += 1
                continue
            cursor.execute("""
                INSERT INTO students (roll, name, dept, exam)
                VALUES (?, ?, ?, ?)
            """, (roll, name, dept, exam))
            added_count += 1
        conn.commit()
        return jsonify({"message": f"Successfully added {added_count} students from Excel.", "skipped_rows": skipped_rows})
    except Exception as e:
        return jsonify({"error": f"Failed to read Excel: {str(e)}"}), 500
    finally:
        conn.close()


# ----------------------------- Run server
if __name__ == "__main__":
    init_db()
    app.run(debug=True)