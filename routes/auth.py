from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from models import Admin

auth_bp = Blueprint("auth", __name__)


def _is_safe_url(target):
    """Only allow redirects to paths on this site."""
    parsed = urlparse(target or "")
    return target and not parsed.netloc and not parsed.scheme and target.startswith("/")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Enter both username and password.", "danger")
            return render_template("login.html"), 400

        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            login_user(admin)
            flash(f"Welcome back, {admin.username}.", "success")
            next_url = request.args.get("next")
            return redirect(next_url if _is_safe_url(next_url) else url_for("dashboard.index"))

        flash("Username or password is incorrect.", "danger")
        return render_template("login.html"), 401

    return render_template("login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))
