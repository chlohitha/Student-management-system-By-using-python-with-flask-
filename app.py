from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps # Its modifies another function’s behavior without changing its code

app = Flask(__name__) # Initialize the Flask application
app.secret_key = "secret-key-change-this" # It required for session management and security

# DATABASE SECTION 
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row # allows accessing columns using names
    return conn

def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            roll TEXT,
            course TEXT
        )
    """)

    admin = conn.execute(
        "SELECT * FROM users WHERE username='admin'"
    ).fetchone()

    if not admin:
        conn.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123"))
        )

    conn.commit()
    conn.close()

init_db()

#LOGIN SECTION
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

#ROUTES SECTION
@app.route("/", methods=["GET", "POST"]) #Creates a session if valid it redirected to login page
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username=?", (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = username
            return redirect(url_for("students"))
        else:
            flash("Invalid username or password")

    return render_template("login.html")

@app.route("/logout") # Signout the user from dashboard
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/students")
@login_required
def students():
    conn = get_db()
    students = conn.execute("SELECT * FROM students").fetchall()
    conn.close()
    return render_template("index.html", students=students)

@app.route("/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        conn = get_db()
        conn.execute(
            "INSERT INTO students (name, roll, course) VALUES (?, ?, ?)",
            (request.form["name"], request.form["roll"], request.form["course"])
        )
        conn.commit()
        conn.close()
        return redirect(url_for("students"))

    return render_template("add_student.html")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
@login_required
def edit_student(id):
    conn = get_db()
    student = conn.execute(
        "SELECT * FROM students WHERE id=?", (id,)
    ).fetchone()

    if request.method == "POST":
        conn.execute(
            "UPDATE students SET name=?, roll=?, course=? WHERE id=?",
            (request.form["name"], request.form["roll"], request.form["course"], id)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("students"))

    conn.close()
    return render_template("edit_student.html", student=student)

@app.route("/delete/<int:id>")
@login_required
def delete_student(id):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("students"))

if __name__ == "__main__":
    app.run(debug=True)