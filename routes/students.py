import re
from datetime import date, datetime

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from models import Department, Student, db

students_bp = Blueprint("students", __name__, url_prefix="/students")

GENDERS = ["Male", "Female", "Other"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USN_RE = re.compile(r"^[A-Z0-9]{6,20}$")
PHONE_RE = re.compile(r"^\+?\d{10,13}$")


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def validate_student_form(form, student=None):
    """Return (errors, cleaned_data). `student` is the record being edited, if any."""
    errors = []
    data = {
        "full_name": form.get("full_name", "").strip(),
        "usn": form.get("usn", "").strip().upper(),
        "email": form.get("email", "").strip().lower(),
        "phone": form.get("phone", "").strip().replace(" ", ""),
        "gender": form.get("gender", "").strip(),
        "address": form.get("address", "").strip(),
    }

    if not 2 <= len(data["full_name"]) <= 100:
        errors.append("Full name must be between 2 and 100 characters.")

    if not USN_RE.match(data["usn"]):
        errors.append("USN must be 6-20 letters or digits (no spaces).")
    else:
        existing = Student.query.filter_by(usn=data["usn"]).first()
        if existing and (student is None or existing.id != student.id):
            errors.append(f"USN {data['usn']} already belongs to another student.")

    if not EMAIL_RE.match(data["email"]):
        errors.append("Enter a valid email address.")
    else:
        existing = Student.query.filter_by(email=data["email"]).first()
        if existing and (student is None or existing.id != student.id):
            errors.append("This email is already registered to another student.")

    if not PHONE_RE.match(data["phone"]):
        errors.append("Phone number must have 10-13 digits (optional leading +).")

    if data["gender"] not in GENDERS:
        errors.append("Select a gender.")

    dob = _parse_date(form.get("date_of_birth"))
    if dob is None:
        errors.append("Enter a valid date of birth.")
    elif dob >= date.today():
        errors.append("Date of birth must be in the past.")
    data["date_of_birth"] = dob

    admission = _parse_date(form.get("admission_date"))
    if admission is None:
        errors.append("Enter a valid admission date.")
    elif admission > date.today():
        errors.append("Admission date cannot be in the future.")
    data["admission_date"] = admission

    department_id = form.get("department_id", type=int) if hasattr(form, "get") else None
    if department_id is None or db.session.get(Department, department_id) is None:
        errors.append("Select a department.")
    data["department_id"] = department_id

    semester = form.get("semester", type=int)
    if semester is None or not 1 <= semester <= 8:
        errors.append("Semester must be between 1 and 8.")
    data["semester"] = semester

    if len(data["address"]) > 255:
        errors.append("Address must be 255 characters or fewer.")

    return errors, data


@students_bp.route("/")
@login_required
def list_students():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "").strip()
    department_id = request.args.get("department", type=int)
    semester = request.args.get("semester", type=int)

    query = Student.query
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Student.full_name.ilike(like), Student.usn.ilike(like)))
    if department_id:
        query = query.filter(Student.department_id == department_id)
    if semester:
        query = query.filter(Student.semester == semester)

    pagination = query.order_by(Student.full_name).paginate(
        page=page, per_page=current_app.config["STUDENTS_PER_PAGE"], error_out=False
    )
    return render_template(
        "students.html",
        pagination=pagination,
        students=pagination.items,
        departments=Department.query.order_by(Department.name).all(),
        q=q,
        selected_department=department_id,
        selected_semester=semester,
    )


def _form_context(student=None, values=None):
    return {
        "departments": Department.query.order_by(Department.name).all(),
        "genders": GENDERS,
        "student": student,
        "values": values or {},
        "today": date.today().isoformat(),
    }


@students_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_student():
    if request.method == "POST":
        errors, data = validate_student_form(request.form)
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("add_student.html", **_form_context(values=request.form)), 400

        student = Student(**data)
        db.session.add(student)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("That USN or email already exists.", "danger")
            return render_template("add_student.html", **_form_context(values=request.form)), 400

        flash(f"{student.full_name} was added.", "success")
        return redirect(url_for("students.list_students"))

    return render_template("add_student.html", **_form_context(values={"admission_date": date.today().isoformat()}))


@students_bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit_student(student_id):
    student = db.get_or_404(Student, student_id)

    if request.method == "POST":
        errors, data = validate_student_form(request.form, student)
        if errors:
            for message in errors:
                flash(message, "danger")
            return render_template("edit_student.html", **_form_context(student, request.form)), 400

        for field, value in data.items():
            setattr(student, field, value)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("That USN or email already exists.", "danger")
            return render_template("edit_student.html", **_form_context(student, request.form)), 400

        flash(f"{student.full_name} was updated.", "success")
        return redirect(url_for("students.list_students"))

    values = {
        "full_name": student.full_name, "usn": student.usn, "email": student.email,
        "phone": student.phone, "gender": student.gender,
        "date_of_birth": student.date_of_birth.isoformat(),
        "department_id": student.department_id, "semester": student.semester,
        "address": student.address, "admission_date": student.admission_date.isoformat(),
    }
    return render_template("edit_student.html", **_form_context(student, values))


@students_bp.route("/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(student_id):
    student = db.get_or_404(Student, student_id)
    name = student.full_name
    db.session.delete(student)
    db.session.commit()
    flash(f"{name} was deleted.", "success")
    return redirect(url_for("students.list_students"))
