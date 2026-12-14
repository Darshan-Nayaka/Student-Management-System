import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from models import Department, Student, db

departments_bp = Blueprint("departments", __name__, url_prefix="/departments")

CODE_RE = re.compile(r"^[A-Z0-9]{2,10}$")


def _validate(form, department=None):
    name = form.get("name", "").strip()
    code = form.get("code", "").strip().upper()
    description = form.get("description", "").strip()
    errors = []

    if not 2 <= len(name) <= 100:
        errors.append("Department name must be between 2 and 100 characters.")
    if not CODE_RE.match(code):
        errors.append("Department code must be 2-10 letters or digits.")
    if len(description) > 255:
        errors.append("Description must be 255 characters or fewer.")

    for field, value, label in (("name", name, "name"), ("code", code, "code")):
        if value:
            existing = Department.query.filter(getattr(Department, field) == value).first()
            if existing and (department is None or existing.id != department.id):
                errors.append(f"A department with this {label} already exists.")

    return errors, {"name": name, "code": code, "description": description}


@departments_bp.route("/")
@login_required
def list_departments():
    rows = (
        db.session.query(Department, func.count(Student.id))
        .outerjoin(Student, Student.department_id == Department.id)
        .group_by(Department.id)
        .order_by(Department.name)
        .all()
    )
    return render_template("departments.html", rows=rows)


@departments_bp.route("/add", methods=["POST"])
@login_required
def add_department():
    errors, data = _validate(request.form)
    if errors:
        for message in errors:
            flash(message, "danger")
        return redirect(url_for("departments.list_departments"))

    db.session.add(Department(**data))
    try:
        db.session.commit()
        flash(f"{data['name']} department was added.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("That department already exists.", "danger")
    return redirect(url_for("departments.list_departments"))


@departments_bp.route("/<int:department_id>/edit", methods=["POST"])
@login_required
def edit_department(department_id):
    department = db.get_or_404(Department, department_id)
    errors, data = _validate(request.form, department)
    if errors:
        for message in errors:
            flash(message, "danger")
        return redirect(url_for("departments.list_departments"))

    for field, value in data.items():
        setattr(department, field, value)
    try:
        db.session.commit()
        flash(f"{department.name} department was updated.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("That name or code is already in use.", "danger")
    return redirect(url_for("departments.list_departments"))


@departments_bp.route("/<int:department_id>/delete", methods=["POST"])
@login_required
def delete_department(department_id):
    department = db.get_or_404(Department, department_id)
    if department.students:
        flash(
            f"{department.name} still has {len(department.students)} student(s). "
            "Move or delete them first.",
            "danger",
        )
        return redirect(url_for("departments.list_departments"))

    db.session.delete(department)
    db.session.commit()
    flash(f"{department.name} department was deleted.", "success")
    return redirect(url_for("departments.list_departments"))


@departments_bp.route("/<int:department_id>")
@login_required
def department_students(department_id):
    department = db.get_or_404(Department, department_id)
    students = Student.query.filter_by(department_id=department.id).order_by(Student.semester, Student.full_name).all()
    return render_template("department_students.html", department=department, students=students)
