from . import db


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(10), unique=True, nullable=False)
    description = db.Column(db.String(255), default="")

    # One department has many students.
    students = db.relationship("Student", backref="department", lazy=True)

    def __repr__(self):
        return f"<Department {self.code}>"
