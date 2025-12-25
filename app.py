from flask import Flask, render_template, request, session, redirect
import sqlite3

app = Flask(__name__)
app.secret_key = "secretkey123"


# ================= DATABASE =================
def get_db_connection():
    conn = sqlite3.connect("lostfound.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_tables():
    conn = get_db_connection()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS lost_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT,
        category TEXT,
        description TEXT,
        user_id INTEGER
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS found_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT,
        category TEXT,
        description TEXT,
        user_id INTEGER
    )
    """)

    conn.commit()
    conn.close()


def create_admin():
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", "admin123", "admin")
        )
        conn.commit()
    except:
        pass
    conn.close()


# ================= AUTH =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (request.form["username"], request.form["password"])
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            return redirect("/")

        return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (
                    request.form["username"],
                    request.form["password"],
                    request.form["role"]
                )
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except:
            conn.close()
            return render_template("signup.html", error="Username already exists")

    return render_template("signup.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ================= HOME / LOST =================
@app.route("/", methods=["GET", "POST"])
def home():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO lost_items (item_name, category, description, user_id) VALUES (?, ?, ?, ?)",
            (
                request.form["item_name"],
                request.form["category"],
                request.form["description"],
                session["user_id"]
            )
        )
        conn.commit()
        conn.close()
        return render_template("success.html", message="Lost item added successfully")

    return render_template("index.html")


# ================= VIEW LOST =================
@app.route("/view")
def view_lost():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    if session["role"] == "admin":
        items = conn.execute("SELECT * FROM lost_items").fetchall()
    else:
        items = conn.execute(
            "SELECT * FROM lost_items WHERE user_id=?",
            (session["user_id"],)
        ).fetchall()
    conn.close()

    return render_template("view_lost.html", items=items)


@app.route("/delete_lost/<int:item_id>")
def delete_lost(item_id):
    if session.get("role") != "admin":
        return "Access Denied"

    conn = get_db_connection()
    conn.execute("DELETE FROM lost_items WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return redirect("/view")


# ================= FOUND =================
@app.route("/found", methods=["GET", "POST"])
def found():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db_connection()
        conn.execute(
            "INSERT INTO found_items (item_name, category, description, user_id) VALUES (?, ?, ?, ?)",
            (
                request.form["item_name"],
                request.form["category"],
                request.form["description"],
                session["user_id"]
            )
        )
        conn.commit()
        conn.close()
        return render_template("success.html", message="Found item added successfully")

    return render_template("found.html")


@app.route("/view_found")
def view_found():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    if session["role"] == "admin":
        items = conn.execute("SELECT * FROM found_items").fetchall()
    else:
        items = conn.execute(
            "SELECT * FROM found_items WHERE user_id=?",
            (session["user_id"],)
        ).fetchall()
    conn.close()

    return render_template("view_found.html", items=items)


@app.route("/delete_found/<int:item_id>")
def delete_found(item_id):
    if session.get("role") != "admin":
        return "Access Denied"

    conn = get_db_connection()
    conn.execute("DELETE FROM found_items WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return redirect("/view_found")


# ================= MATCH =================
@app.route("/match")
def match():
    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    lost = conn.execute("SELECT * FROM lost_items").fetchall()
    found = conn.execute("SELECT * FROM found_items").fetchall()
    conn.close()

    matches = []
    for l in lost:
        for f in found:
            if l["category"].lower() == f["category"].lower():
                matches.append((l["item_name"], f["item_name"], l["category"]))

    return render_template("match.html", matches=matches)


# ================= START =================
if __name__ == "__main__":
    init_tables()
    create_admin()
    app.run(debug=True)
