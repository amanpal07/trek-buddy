"""Trek Staff routes – dashboard, trek management, participant lists."""

import sqlite3

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
from functools import wraps

from ..models import get_db

staff_bp = Blueprint("staff", __name__, template_folder="../templates")


def staff_required(f):
    """Decorator: must be logged in, role == 'staff', and status == 'active'."""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != "staff":
            flash("Access denied. Staff privileges required.", "danger")
            return redirect(url_for("auth.login"))
        if current_user.status != "active":
            flash("Your account is not active.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@staff_bp.route("/dashboard")
@staff_required
def dashboard():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    treks = conn.execute(
        "SELECT * FROM treks WHERE assigned_staff_id = ? ORDER BY start_date DESC",
        (current_user.id,),
    ).fetchall()

    trek_stats = []
    for t in treks:
        booked = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE trek_id = ? AND status = 'Booked'",
            (t["id"],),
        ).fetchone()[0]
        trek_stats.append({"trek": t, "booked_count": booked})

    conn.close()
    return render_template("staff/dashboard.html", trek_stats=trek_stats)


@staff_bp.route("/trek/<int:trek_id>")
@staff_required
def trek_detail(trek_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    trek = conn.execute(
        "SELECT * FROM treks WHERE id = ? AND assigned_staff_id = ?",
        (trek_id, current_user.id),
    ).fetchone()
    if not trek:
        conn.close()
        flash("Trek not found or not assigned to you.", "danger")
        return redirect(url_for("staff.dashboard"))

    participants = conn.execute("""
        SELECT b.*, u.username, u.full_name, u.email, u.phone
        FROM bookings b JOIN users u ON b.user_id = u.id
        WHERE b.trek_id = ? AND b.status = 'Booked'
        ORDER BY b.booking_date
    """, (trek_id,)).fetchall()

    conn.close()
    return render_template("staff/trek_detail.html", trek=trek, participants=participants)


@staff_bp.route("/trek/<int:trek_id>/update", methods=["POST"])
@staff_required
def update_trek(trek_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    trek = conn.execute(
        "SELECT * FROM treks WHERE id = ? AND assigned_staff_id = ?",
        (trek_id, current_user.id),
    ).fetchone()
    if not trek:
        conn.close()
        flash("Trek not found or not assigned to you.", "danger")
        return redirect(url_for("staff.dashboard"))

    status = request.form.get("status", trek["status"])
    available_slots = request.form.get("available_slots", trek["available_slots"], type=int)

    valid_statuses = ("Open", "Closed", "Completed")
    if status not in valid_statuses:
        flash("Invalid status.", "danger")
        conn.close()
        return redirect(url_for("staff.trek_detail", trek_id=trek_id))

    # Server-side slot bounds: the DB CHECK (0 <= available_slots <= total_slots)
    # would otherwise reject an out-of-range value with a 500. Reject early with
    # a friendly flash and leave the trek unchanged.
    total_slots = trek["total_slots"]
    if available_slots < 0 or available_slots > total_slots:
        flash(f"Available slots must be between 0 and {total_slots}.", "danger")
        conn.close()
        return redirect(url_for("staff.trek_detail", trek_id=trek_id))

    try:
        conn.execute(
            "UPDATE treks SET status = ?, available_slots = ? WHERE id = ?",
            (status, available_slots, trek_id),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.rollback()
        conn.close()
        flash("Update failed: slot values are out of range.", "danger")
        return redirect(url_for("staff.trek_detail", trek_id=trek_id))
    conn.close()
    flash("Trek updated successfully.", "success")
    return redirect(url_for("staff.trek_detail", trek_id=trek_id))
