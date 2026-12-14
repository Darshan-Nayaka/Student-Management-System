from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .admin import Admin  # noqa: E402
from .department import Department  # noqa: E402
from .student import Student  # noqa: E402

__all__ = ["db", "Admin", "Department", "Student"]
