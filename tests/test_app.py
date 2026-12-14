"""Basic automated tests. Jenkins runs these before building the Docker image."""
import pytest

from app import create_app
from config import TestingConfig
from models import Department, Student, db


@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def logged_in(client):
    client.post("/login", data={"username": "admin", "password": TestingConfig.ADMIN_PASSWORD})
    return client


def student_payload(app, **overrides):
    with app.app_context():
        dept_id = Department.query.filter_by(code="MCA").first().id
    data = {
        "full_name": "Test Student", "usn": "1ab24mc999", "email": "Test.Student@example.com",
        "phone": "9000000001", "gender": "Male", "date_of_birth": "2001-01-15",
        "department_id": dept_id, "semester": 2, "address": "Bengaluru", "admission_date": "2024-08-01",
    }
    data.update(overrides)
    return data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_dashboard_requires_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_success_and_failure(client):
    bad = client.post("/login", data={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401
    good = client.post("/login", data={"username": "admin", "password": TestingConfig.ADMIN_PASSWORD})
    assert good.status_code == 302


def test_password_is_hashed(app):
    from models import Admin
    with app.app_context():
        admin = Admin.query.first()
        assert admin.password_hash != TestingConfig.ADMIN_PASSWORD
        assert admin.check_password(TestingConfig.ADMIN_PASSWORD)


def test_dashboard_shows_statistics(logged_in):
    page = logged_in.get("/").get_data(as_text=True)
    assert "Total students" in page
    assert "Recently registered" in page


def test_add_student_and_normalisation(app, logged_in):
    response = logged_in.post("/students/add", data=student_payload(app))
    assert response.status_code == 302
    with app.app_context():
        student = Student.query.filter_by(usn="1AB24MC999").first()
        assert student is not None
        assert student.email == "test.student@example.com"


def test_duplicate_usn_rejected(app, logged_in):
    logged_in.post("/students/add", data=student_payload(app))
    response = logged_in.post("/students/add", data=student_payload(app, email="other@example.com"))
    assert response.status_code == 400
    assert "already belongs" in response.get_data(as_text=True)


@pytest.mark.parametrize("field,value", [
    ("email", "not-an-email"), ("phone", "123"), ("gender", "Robot"),
    ("date_of_birth", "2999-01-01"), ("semester", 12), ("full_name", "A"),
])
def test_invalid_student_input_rejected(app, logged_in, field, value):
    response = logged_in.post("/students/add", data=student_payload(app, **{field: value}))
    assert response.status_code == 400


def test_edit_and_delete_student(app, logged_in):
    logged_in.post("/students/add", data=student_payload(app))
    with app.app_context():
        student_id = Student.query.filter_by(usn="1AB24MC999").first().id
    edit = logged_in.post(f"/students/{student_id}/edit", data=student_payload(app, full_name="Renamed Student"))
    assert edit.status_code == 302
    with app.app_context():
        assert db.session.get(Student, student_id).full_name == "Renamed Student"
    assert logged_in.post(f"/students/{student_id}/delete").status_code == 302
    with app.app_context():
        assert db.session.get(Student, student_id) is None


def test_search_and_filters(app, logged_in):
    by_name = logged_in.get("/students/?q=aarav").get_data(as_text=True)
    assert "Aarav Sharma" in by_name and "Diya Nair" not in by_name
    by_usn = logged_in.get("/students/?q=1AB23CS004").get_data(as_text=True)
    assert "Ananya Rao" in by_usn
    with app.app_context():
        ece_id = Department.query.filter_by(code="ECE").first().id
    by_dept = logged_in.get(f"/students/?department={ece_id}").get_data(as_text=True)
    assert "Sneha Kulkarni" in by_dept and "Aarav Sharma" not in by_dept
    by_sem = logged_in.get("/students/?semester=7").get_data(as_text=True)
    assert "Meera Iyer" in by_sem and "Aarav Sharma" not in by_sem


def test_department_crud_and_delete_protection(app, logged_in):
    logged_in.post("/departments/add", data={"name": "Physics", "code": "PHY", "description": "Science"})
    with app.app_context():
        physics = Department.query.filter_by(code="PHY").first()
        mca = Department.query.filter_by(code="MCA").first()
        physics_id, mca_id = physics.id, mca.id

    logged_in.post(f"/departments/{physics_id}/edit", data={"name": "Applied Physics", "code": "PHY", "description": ""})
    with app.app_context():
        assert db.session.get(Department, physics_id).name == "Applied Physics"

    # Department with students cannot be deleted
    logged_in.post(f"/departments/{mca_id}/delete")
    with app.app_context():
        assert db.session.get(Department, mca_id) is not None

    # Empty department can be deleted
    logged_in.post(f"/departments/{physics_id}/delete")
    with app.app_context():
        assert db.session.get(Department, physics_id) is None


def test_department_student_list(app, logged_in):
    with app.app_context():
        mca_id = Department.query.filter_by(code="MCA").first().id
    page = logged_in.get(f"/departments/{mca_id}").get_data(as_text=True)
    assert "Aarav Sharma" in page and "Sneha Kulkarni" not in page


def test_logout(logged_in):
    assert logged_in.post("/logout").status_code == 302
    assert logged_in.get("/").status_code == 302
