"""Admin routes – dashboard, trek CRUD, staff/user management."""

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
from functools import wraps

from ..models import get_db

admin_bp = Blueprint("admin", __name__, template_folder="../templates")


def admin_required(f):
    """Decorator: must be logged in AND have role == 'admin'."""
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        if current_user.role != "admin":
            flash("Access denied. Admin privileges required.", "danger")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------

@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    stats = {
        "total_treks": conn.execute("SELECT COUNT(*) FROM treks").fetchone()[0],
        "total_users": conn.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        "total_staff": conn.execute("SELECT COUNT(*) FROM users WHERE role='staff'").fetchone()[0],
        "total_bookings": conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "pending_staff": conn.execute("SELECT COUNT(*) FROM users WHERE role='staff' AND status='pending'").fetchone()[0],
        "open_treks": conn.execute("SELECT COUNT(*) FROM treks WHERE status='Open'").fetchone()[0],
    }
    recent_bookings = conn.execute("""
        SELECT b.*, u.username, u.full_name, t.name AS trek_name
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN treks t ON b.trek_id = t.id
        ORDER BY b.booking_date DESC LIMIT 5
    """).fetchall()
    conn.close()
    return render_template("admin/dashboard.html", stats=stats, recent_bookings=recent_bookings)


# ------------------------------------------------------------------
# Trek CRUD
# ------------------------------------------------------------------

@admin_bp.route("/treks")
@admin_required
def treks():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    q = request.args.get("q", "").strip()
    if q:
        rows = conn.execute(
            "SELECT * FROM treks WHERE name LIKE ? OR location LIKE ? OR id = ? ORDER BY created_at DESC",
            (f"%{q}%", f"%{q}%", q if q.isdigit() else -1),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM treks ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("admin/treks.html", treks=rows, search=q)


@admin_bp.route("/treks/add", methods=["GET", "POST"])
@admin_required
def add_trek():
    db = current_app.config["DATABASE"]
    conn = get_db(db)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        location = request.form.get("location", "").strip()
        difficulty = request.form.get("difficulty", "Easy")
        duration = request.form.get("duration_days", 1, type=int)
        slots = request.form.get("total_slots", 10, type=int)
        start_date = request.form.get("start_date", "")
        end_date = request.form.get("end_date", "")
        description = request.form.get("description", "").strip()
        price = request.form.get("price", 0, type=float)
        status = request.form.get("status", "Pending")
        staff_id_raw = request.form.get("staff_id", "").strip()
        staff_id = int(staff_id_raw) if staff_id_raw else None

        if not name or not location:
            flash("Trek name and location are required.", "danger")
            return redirect(url_for("admin.add_trek"))

        conn.execute(
            """INSERT INTO treks (name, location, difficulty, duration_days, total_slots,
               available_slots, status, start_date, end_date, description, price, assigned_staff_id)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (name, location, difficulty, duration, slots, slots, status,
             start_date, end_date, description, price, staff_id),
        )
        conn.commit()
        conn.close()
        flash(f'Trek "{name}" created successfully!', "success")
        return redirect(url_for("admin.treks"))

    staff = conn.execute("SELECT id, username, full_name FROM users WHERE role='staff' AND status='active'").fetchall()
    conn.close()
    return render_template("admin/trek_form.html", trek=None, staff=staff, action="Add")


@admin_bp.route("/treks/<int:trek_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_trek(trek_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    trek = conn.execute("SELECT * FROM treks WHERE id = ?", (trek_id,)).fetchone()
    if not trek:
        conn.close()
        flash("Trek not found.", "danger")
        return redirect(url_for("admin.treks"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        location = request.form.get("location", "").strip()
        difficulty = request.form.get("difficulty", "Easy")
        duration = request.form.get("duration_days", 1, type=int)
        total_slots = request.form.get("total_slots", 10, type=int)
        start_date = request.form.get("start_date", "")
        end_date = request.form.get("end_date", "")
        description = request.form.get("description", "").strip()
        price = request.form.get("price", 0, type=float)
        status = request.form.get("status", trek["status"])
        staff_id_raw = request.form.get("staff_id", "").strip()
        staff_id = int(staff_id_raw) if staff_id_raw else None

        # Recalculate available slots
        booked = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE trek_id = ? AND status = 'Booked'", (trek_id,)
        ).fetchone()[0]
        available = max(0, total_slots - booked)

        conn.execute(
            """UPDATE treks SET name=?, location=?, difficulty=?, duration_days=?,
               total_slots=?, available_slots=?, status=?, start_date=?, end_date=?,
               description=?, price=?, assigned_staff_id=? WHERE id=?""",
            (name, location, difficulty, duration, total_slots, available,
             status, start_date, end_date, description, price, staff_id, trek_id),
        )
        conn.commit()
        conn.close()
        flash(f'Trek "{name}" updated.', "success")
        return redirect(url_for("admin.treks"))

    staff = conn.execute("SELECT id, username, full_name FROM users WHERE role='staff' AND status='active'").fetchall()
    conn.close()
    return render_template("admin/trek_form.html", trek=trek, staff=staff, action="Edit")


@admin_bp.route("/treks/<int:trek_id>/delete", methods=["POST"])
@admin_required
def delete_trek(trek_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("DELETE FROM bookings WHERE trek_id = ?", (trek_id,))
    conn.execute("DELETE FROM treks WHERE id = ?", (trek_id,))
    conn.commit()
    conn.close()
    flash("Trek deleted.", "success")
    return redirect(url_for("admin.treks"))


@admin_bp.route("/treks/<int:trek_id>/assign", methods=["POST"])
@admin_required
def assign_staff(trek_id):
    staff_id = request.form.get("staff_id", type=int)
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE treks SET assigned_staff_id = ? WHERE id = ?", (staff_id, trek_id))
    conn.commit()
    conn.close()
    flash("Staff assigned to trek.", "success")
    return redirect(url_for("admin.treks"))


# ------------------------------------------------------------------
# Staff management
# ------------------------------------------------------------------

@admin_bp.route("/staff")
@admin_required
def staff_list():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    q = request.args.get("q", "").strip()
    if q:
        rows = conn.execute(
            "SELECT * FROM users WHERE role='staff' AND (username LIKE ? OR full_name LIKE ? OR id = ?) ORDER BY created_at DESC",
            (f"%{q}%", f"%{q}%", q if q.isdigit() else -1),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM users WHERE role='staff' ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("admin/staff.html", staff=rows, search=q)


@admin_bp.route("/staff/<int:staff_id>/approve", methods=["POST"])
@admin_required
def approve_staff(staff_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE users SET status = 'active' WHERE id = ? AND role = 'staff'", (staff_id,))
    conn.commit()
    conn.close()
    flash("Staff member approved.", "success")
    return redirect(url_for("admin.staff_list"))


@admin_bp.route("/staff/<int:staff_id>/blacklist", methods=["POST"])
@admin_required
def blacklist_staff(staff_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE users SET status = 'blacklisted' WHERE id = ? AND role = 'staff'", (staff_id,))
    conn.commit()
    conn.close()
    flash("Staff member blacklisted.", "warning")
    return redirect(url_for("admin.staff_list"))


@admin_bp.route("/staff/<int:staff_id>/activate", methods=["POST"])
@admin_required
def activate_staff(staff_id):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE users SET status = 'active' WHERE id = ? AND role = 'staff'", (staff_id,))
    conn.commit()
    conn.close()
    flash("Staff member re-activated.", "success")
    return redirect(url_for("admin.staff_list"))


# ------------------------------------------------------------------
# User management
# ------------------------------------------------------------------

@admin_bp.route("/users")
@admin_required
def user_list():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    q = request.args.get("q", "").strip()
    if q:
        rows = conn.execute(
            "SELECT * FROM users WHERE role='user' AND (username LIKE ? OR full_name LIKE ? OR id = ?) ORDER BY created_at DESC",
            (f"%{q}%", f"%{q}%", q if q.isdigit() else -1),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM users WHERE role='user' ORDER BY created_at DESC").fetchall()
    conn.close()
    return render_template("admin/users.html", users=rows, search=q)


@admin_bp.route("/users/<int:uid>/blacklist", methods=["POST"])
@admin_required
def blacklist_user(uid):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE users SET status = 'blacklisted' WHERE id = ? AND role = 'user'", (uid,))
    conn.commit()
    conn.close()
    flash("User blacklisted.", "warning")
    return redirect(url_for("admin.user_list"))


@admin_bp.route("/users/<int:uid>/activate", methods=["POST"])
@admin_required
def activate_user(uid):
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    conn.execute("UPDATE users SET status = 'active' WHERE id = ? AND role = 'user'", (uid,))
    conn.commit()
    conn.close()
    flash("User re-activated.", "success")
    return redirect(url_for("admin.user_list"))


# ------------------------------------------------------------------
# Bookings overview
# ------------------------------------------------------------------

@admin_bp.route("/bookings")
@admin_required
def bookings():
    db = current_app.config["DATABASE"]
    conn = get_db(db)
    rows = conn.execute("""
        SELECT b.*, u.username, u.full_name, t.name AS trek_name, t.location
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN treks t ON b.trek_id = t.id
        ORDER BY b.booking_date DESC
    """).fetchall()
    conn.close()
    return render_template("admin/bookings.html", bookings=rows)
