"""User (Trekker) routes – dashboard, booking, profile, history."""

import re
import sqlite3

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
from functools import wraps

from ..models import get_db

user_bp = Blueprint("user", __name__, template_folder="../templates")


def user_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != "user":
            flash("Access denied.", "danger")
            return redirect(url_for("auth.login"))
        if current_user.status == "blacklisted":
            flash("Your account has been blacklisted.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@user_bp.route("/dashboard")
@user_required
def dashboard():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    q = request.args.get("q", "").strip()
    difficulty = request.args.get("difficulty", "")
    location = request.args.get("location", "")

    query = "SELECT t.*, u.full_name AS staff_name FROM treks t LEFT JOIN users u ON t.assigned_staff_id = u.id WHERE t.status = 'Open'"
    params = []

    if q:
        query += " AND (t.name LIKE ? OR t.location LIKE ?)"
        params.extend([f"%{q}%", f"%{q}%"])
    if difficulty:
        query += " AND t.difficulty = ?"
        params.append(difficulty)
    if location:
        query += " AND t.location LIKE ?"
        params.append(f"%{location}%")

    query += " ORDER BY t.start_date ASC"
    treks = conn.execute(query, params).fetchall()

    my_bookings = conn.execute("""
        SELECT b.*, t.name AS trek_name, t.location, t.start_date, t.status AS trek_status
        FROM bookings b JOIN treks t ON b.trek_id = t.id
        WHERE b.user_id = ? AND b.status = 'Booked'
        ORDER BY b.booking_date DESC
    """, (current_user.id,)).fetchall()

    locations = conn.execute("SELECT DISTINCT location FROM treks WHERE status='Open' ORDER BY location").fetchall()
    conn.close()
    return render_template("user/dashboard.html", treks=treks, bookings=my_bookings,
                           search=q, difficulty=difficulty, location=location,
                           locations=locations)


@user_bp.route("/book/<int:trek_id>", methods=["POST"])
@user_required
def book_trek(trek_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    trek = conn.execute("SELECT * FROM treks WHERE id = ?", (trek_id,)).fetchone()

    if not trek:
        conn.close()
        flash("Trek not found.", "danger")
        return redirect(url_for("user.dashboard"))

    if trek["status"] != "Open":
        conn.close()
        flash("This trek is not open for booking.", "warning")
        return redirect(url_for("user.dashboard"))

    existing = conn.execute(
        "SELECT id FROM bookings WHERE user_id = ? AND trek_id = ? AND status = 'Booked'",
        (current_user.id, trek_id),
    ).fetchone()
    if existing:
        conn.close()
        flash("You have already booked this trek.", "info")
        return redirect(url_for("user.dashboard"))

    # Atomically decrement only while slots remain AND the trek is still Open.
    # Doing this in a single guarded UPDATE prevents a race where two requests
    # both pass an availability check and drive available_slots below 0 (which
    # the DB CHECK would reject with a 500).
    cur = conn.execute(
        "UPDATE treks SET available_slots = available_slots - 1 "
        "WHERE id = ? AND status = 'Open' AND available_slots > 0",
        (trek_id,),
    )
    if cur.rowcount == 0:
        conn.close()
        flash("No available slots for this trek.", "warning")
        return redirect(url_for("user.dashboard"))

    conn.execute("INSERT INTO bookings (user_id, trek_id) VALUES (?, ?)",
                 (current_user.id, trek_id))
    conn.commit()
    conn.close()
    flash("Trek booked successfully!", "success")
    return redirect(url_for("user.dashboard"))


@user_bp.route("/cancel/<int:booking_id>", methods=["POST"])
@user_required
def cancel_booking(booking_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    booking = conn.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?",
                           (booking_id, current_user.id)).fetchone()
    if not booking:
        conn.close()
        flash("Booking not found.", "danger")
        return redirect(url_for("user.dashboard"))

    if booking["status"] != "Booked":
        conn.close()
        flash("This booking cannot be cancelled.", "warning")
        return redirect(url_for("user.dashboard"))

    conn.execute("UPDATE bookings SET status = 'Cancelled' WHERE id = ?", (booking_id,))
    # Refund a slot, but never exceed the trek's total capacity (DB CHECK guard).
    conn.execute(
        "UPDATE treks SET available_slots = available_slots + 1 "
        "WHERE id = ? AND available_slots < total_slots",
        (booking["trek_id"],),
    )
    conn.commit()
    conn.close()
    flash("Booking cancelled.", "info")
    return redirect(url_for("user.dashboard"))


@user_bp.route("/history")
@user_required
def history():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    rows = conn.execute("""
        SELECT b.*, t.name AS trek_name, t.location, t.difficulty, t.start_date, t.end_date
        FROM bookings b JOIN treks t ON b.trek_id = t.id
        WHERE b.user_id = ?
        ORDER BY b.booking_date DESC
    """, (current_user.id,)).fetchall()
    conn.close()
    return render_template("user/history.html", bookings=rows)


@user_bp.route("/profile", methods=["GET", "POST"])
@user_required
def profile():
    db = current_app.config["DATABASE"]
    conn = get_db(db)

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        bio = request.form.get("bio", "").strip()

        if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            conn.close()
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("user.profile"))

        try:
            conn.execute("UPDATE users SET full_name=?, email=?, phone=?, bio=? WHERE id=?",
                         (full_name, email, phone, bio, current_user.id))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.rollback()
            conn.close()
            flash("That email is already registered to another account.", "danger")
            return redirect(url_for("user.profile"))
        conn.close()
        flash("Profile updated.", "success")
        return redirect(url_for("user.profile"))

    user = conn.execute("SELECT * FROM users WHERE id = ?", (current_user.id,)).fetchone()
    conn.close()
    return render_template("user/profile.html", user=user)
