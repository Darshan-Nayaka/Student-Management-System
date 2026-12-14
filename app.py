"""Student Management System - application factory."""
import time
from datetime import date, timedelta

from flask import Flask, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.exc import IntegrityError, OperationalError

from config import Config
from models import Admin, Department, Student, db

login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "warning"

    from routes import auth_bp, dashboard_bp, departments_bp, students_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp)
    app.register_blueprint(departments_bp)

    @app.route("/health")
    def health():
        """Used by Docker and Kubernetes probes."""
        return {"status": "ok"}, 200

    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("error.html", code=500, message="Something went wrong on our side."), 500

    with app.app_context():
        init_database(app)

    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


def init_database(app, retries=30, delay=2):
    """Create tables (waits for MySQL to start) and insert first-run data."""
    for attempt in range(1, retries + 1):
        try:
            db.create_all()
            break
        except OperationalError:
            if attempt == retries:
                raise
            app.logger.warning("Database not ready (attempt %s/%s), retrying...", attempt, retries)
            time.sleep(delay)

    try:
        seed_data(app)
    except IntegrityError:
        # Another replica seeded the data at the same moment - safe to ignore.
        db.session.rollback()


def seed_data(app):
    if Admin.query.count() == 0:
        admin = Admin(username=app.config["ADMIN_USERNAME"], email=app.config["ADMIN_EMAIL"])
        admin.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()

    if not app.config["SEED_DEMO_DATA"] or Department.query.count() > 0:
        return

    departments = [
        Department(name="Computer Applications", code="MCA", description="Master of Computer Applications"),
        Department(name="Computer Science", code="CSE", description="Computer Science and Engineering"),
        Department(name="Information Science", code="ISE", description="Information Science and Engineering"),
        Department(name="Electronics", code="ECE", description="Electronics and Communication"),
        Department(name="Mechanical", code="ME", description="Mechanical Engineering"),
    ]
    db.session.add_all(departments)
    db.session.commit()
    d = {dep.code: dep.id for dep in departments}

    today = date.today()
    rows = [
        ("Aarav Sharma", "1AB24MC001", "aarav.sharma@example.com", "9876543201", "Male", date(2001, 3, 14), "MCA", 3, "Indiranagar, Bengaluru"),
        ("Diya Nair", "1AB24MC002", "diya.nair@example.com", "9876543202", "Female", date(2002, 7, 21), "MCA", 3, "Whitefield, Bengaluru"),
        ("Rohan Gowda", "1AB24MC003", "rohan.gowda@example.com", "9876543203", "Male", date(2001, 11, 2), "MCA", 1, "Jayanagar, Bengaluru"),
        ("Ananya Rao", "1AB23CS004", "ananya.rao@example.com", "9876543204", "Female", date(2003, 1, 30), "CSE", 5, "Malleshwaram, Bengaluru"),
        ("Karthik Reddy", "1AB23CS005", "karthik.reddy@example.com", "9876543205", "Male", date(2003, 5, 9), "CSE", 5, "Hebbal, Bengaluru"),
        ("Meera Iyer", "1AB22IS006", "meera.iyer@example.com", "9876543206", "Female", date(2002, 9, 17), "ISE", 7, "BTM Layout, Bengaluru"),
        ("Vikram Patel", "1AB22IS007", "vikram.patel@example.com", "9876543207", "Male", date(2002, 12, 25), "ISE", 7, "Electronic City, Bengaluru"),
        ("Sneha Kulkarni", "1AB24EC008", "sneha.kulkarni@example.com", "9876543208", "Female", date(2004, 2, 11), "ECE", 3, "Yelahanka, Bengaluru"),
        ("Arjun Menon", "1AB24EC009", "arjun.menon@example.com", "9876543209", "Male", date(2004, 6, 6), "ECE", 3, "Basavanagudi, Bengaluru"),
        ("Pooja Hegde", "1AB23ME010", "pooja.hegde@example.com", "9876543210", "Female", date(2003, 8, 19), "ME", 5, "Rajajinagar, Bengaluru"),
        ("Imran Khan", "1AB23ME011", "imran.khan@example.com", "9876543211", "Male", date(2003, 10, 3), "ME", 5, "Shivajinagar, Bengaluru"),
        ("Alex Morgan", "1AB24MC012", "alex.morgan@example.com", "9876543212", "Other", date(2001, 4, 27), "MCA", 1, "HSR Layout, Bengaluru"),
    ]
    for i, (name, usn, email, phone, gender, dob, code, sem, address) in enumerate(rows):
        db.session.add(Student(
            full_name=name, usn=usn, email=email, phone=phone, gender=gender,
            date_of_birth=dob, department_id=d[code], semester=sem, address=address,
            admission_date=today - timedelta(days=(len(rows) - i) * 12),
        ))
    db.session.commit()


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=False)
