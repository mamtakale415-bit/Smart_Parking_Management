from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key-before-deployment"
DB = Path(__file__).with_name("parking.db")

def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user')""")
        con.execute("""CREATE TABLE IF NOT EXISTS slots(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_name TEXT UNIQUE NOT NULL, vehicle_type TEXT NOT NULL DEFAULT 'Car',
            active INTEGER NOT NULL DEFAULT 1)""")
        con.execute("""CREATE TABLE IF NOT EXISTS bookings(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            slot_id INTEGER NOT NULL REFERENCES slots(id),
            vehicle_number TEXT NOT NULL,
            booking_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Booked')""")
        if con.execute("SELECT COUNT(*) FROM slots").fetchone()[0] == 0:
            con.executemany("INSERT INTO slots(slot_name, vehicle_type) VALUES(?,?)",
                [(f"A{i:02d}", "Car") for i in range(1, 9)] +
                [(f"B{i:02d}", "Bike") for i in range(1, 5)])
        admin = con.execute("SELECT id FROM users WHERE email=?", ("admin@parking.local",)).fetchone()
        if not admin:
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                ("Administrator", "admin@parking.local", generate_password_hash("Admin@123"), "admin"))

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Administrator access is required.", "danger")
            return redirect(url_for("dashboard"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def index():
    with connect() as con:
        slots = con.execute("""SELECT s.*,
            CASE WHEN EXISTS(SELECT 1 FROM bookings b WHERE b.slot_id=s.id AND b.status='Booked')
            THEN 1 ELSE 0 END AS occupied
            FROM slots s ORDER BY s.slot_name""").fetchall()
    return render_template("index.html", slots=slots)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "danger")
        else:
            try:
                with connect() as con:
                    con.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                (name, email, generate_password_hash(password)))
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email address is already registered.", "danger")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        with connect() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(url_for("admin" if user["role"] == "admin" else "dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    with connect() as con:
        slots = con.execute("""SELECT s.*,
            CASE WHEN EXISTS(SELECT 1 FROM bookings b WHERE b.slot_id=s.id AND b.status='Booked')
            THEN 1 ELSE 0 END AS occupied
            FROM slots s WHERE s.active=1 ORDER BY s.slot_name""").fetchall()
        bookings = con.execute("""SELECT b.*,s.slot_name FROM bookings b
            JOIN slots s ON s.id=b.slot_id WHERE b.user_id=?
            ORDER BY b.id DESC""", (session["user_id"],)).fetchall()
    return render_template("dashboard.html", slots=slots, bookings=bookings)

@app.route("/book/<int:slot_id>", methods=["POST"])
@login_required
def book(slot_id):
    vehicle = request.form["vehicle_number"].strip().upper()
    date = request.form["booking_date"]
    if not vehicle or not date:
        flash("Enter your vehicle number and booking date.", "danger")
        return redirect(url_for("dashboard"))
    with connect() as con:
        slot = con.execute("SELECT * FROM slots WHERE id=? AND active=1", (slot_id,)).fetchone()
        occupied = con.execute("SELECT id FROM bookings WHERE slot_id=? AND status='Booked'", (slot_id,)).fetchone()
        if not slot or occupied:
            flash("This slot is not available. Please choose another.", "danger")
        else:
            con.execute("""INSERT INTO bookings(user_id,slot_id,vehicle_number,booking_date)
                VALUES(?,?,?,?)""", (session["user_id"], slot_id, vehicle, date))
            flash(f"Parking slot {slot['slot_name']} booked successfully!", "success")
    return redirect(url_for("dashboard"))

@app.route("/cancel/<int:booking_id>", methods=["POST"])
@login_required
def cancel(booking_id):
    with connect() as con:
        con.execute("""UPDATE bookings SET status='Cancelled'
            WHERE id=? AND user_id=? AND status='Booked'""", (booking_id, session["user_id"]))
    flash("Booking cancellation processed.", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin")
@login_required
@admin_required
def admin():
    with connect() as con:
        slots = con.execute("""SELECT s.*,
            CASE WHEN EXISTS(SELECT 1 FROM bookings b WHERE b.slot_id=s.id AND b.status='Booked')
            THEN 1 ELSE 0 END AS occupied FROM slots s ORDER BY s.slot_name""").fetchall()
        bookings = con.execute("""SELECT b.*,s.slot_name,u.name,u.email FROM bookings b
            JOIN slots s ON s.id=b.slot_id JOIN users u ON u.id=b.user_id ORDER BY b.id DESC""").fetchall()
        users = con.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0]
    return render_template("admin.html", slots=slots, bookings=bookings, users=users)

@app.route("/admin/slot/add", methods=["POST"])
@login_required
@admin_required
def add_slot():
    name = request.form["slot_name"].strip().upper()
    kind = request.form["vehicle_type"]
    try:
        with connect() as con:
            con.execute("INSERT INTO slots(slot_name,vehicle_type) VALUES(?,?)", (name, kind))
        flash("Parking slot added.", "success")
    except sqlite3.IntegrityError:
        flash("That slot name already exists.", "danger")
    return redirect(url_for("admin"))

@app.route("/admin/slot/<int:slot_id>/toggle", methods=["POST"])
@login_required
@admin_required
def toggle_slot(slot_id):
    with connect() as con:
        con.execute("UPDATE slots SET active=CASE active WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (slot_id,))
    flash("Slot availability updated.", "success")
    return redirect(url_for("admin"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
