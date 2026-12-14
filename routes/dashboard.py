from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from models import Department, Student, db

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    total = Student.query.count()
    male = Student.query.filter_by(gender="Male").count()
    female = Student.query.filter_by(gender="Female").count()
    other = total - male - female

    dept_rows = (
        db.session.query(Department.name, func.count(Student.id))
        .outerjoin(Student, Student.department_id == Department.id)
        .group_by(Department.id, Department.name)
        .order_by(Department.name)
        .all()
    )
    recent = Student.query.order_by(Student.id.desc()).limit(5).all()

    return render_template(
        "dashboard.html",
        total=total,
        male=male,
        female=female,
        other=other,
        department_count=len(dept_rows),
        recent=recent,
        dept_labels=[row[0] for row in dept_rows],
        dept_counts=[row[1] for row in dept_rows],
    )
