"""Authentication routes – login, register, logout."""

import re

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user

from ..models import authenticate_user, register_user

auth_bp = Blueprint("auth", __name__, template_folder="../templates")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user.role)

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = current_app.config["DATABASE"]
        user = authenticate_user(db, username, password)

        if user is None:
            flash("Invalid username or password.", "danger")
            return redirect(url_for("auth.login"))

        if user.status == "blacklisted":
            flash("Your account has been blacklisted. Contact the admin.", "danger")
            return redirect(url_for("auth.login"))

        if user.role == "staff" and user.status == "pending":
            flash("Your staff account is pending admin approval.", "warning")
            return redirect(url_for("auth.login"))

        login_user(user)
        flash(f"Welcome back, {user.full_name or user.username}!", "success")
        return _redirect_by_role(user.role)

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user.role)

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        role = request.form.get("role", "user")
        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip()
        experience = request.form.get("experience", "").strip()

        # Server-side validation
        if not username or not email or not password:
            flash("All required fields must be filled.", "danger")
            return redirect(url_for("auth.register"))

        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("auth.register"))

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("auth.register"))

        if len(password) < 4:
            flash("Password must be at least 4 characters.", "danger")
            return redirect(url_for("auth.register"))

        if role not in ("user", "staff"):
            flash("Invalid role selected.", "danger")
            return redirect(url_for("auth.register"))

        if role == "staff" and not experience:
            flash("Experience is required for staff registration.", "danger")
            return redirect(url_for("auth.register"))

        db = current_app.config["DATABASE"]
        ok, msg = register_user(db, username, email, password, role, full_name, phone, experience)

        if ok:
            if role == "staff":
                flash("Registration submitted! Your account needs admin approval before you can log in.", "info")
            else:
                flash("Registration successful! Please log in.", "success")
            return redirect(url_for("auth.login"))
        else:
            flash(msg, "danger")
            return redirect(url_for("auth.register"))

    return render_template("auth/register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


def _redirect_by_role(role: str):
    if role == "admin":
        return redirect(url_for("admin.dashboard"))
    elif role == "staff":
        return redirect(url_for("staff.dashboard"))
    return redirect(url_for("user.dashboard"))
