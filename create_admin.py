from app import app
from models import db, Admin

with app.app_context():
    email = "admin@galaway.co.zw"
    existing_admin = Admin.query.filter_by(email=email).first()

    if existing_admin:
        print("Admin already exists.")
    else:
        admin = Admin(
            username="admin",
            email=email
        )
        admin.set_password("Admin12345")
        db.session.add(admin)
        db.session.commit()
        print("Admin user created successfully.")