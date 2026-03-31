from app import app
from models import Admin

with app.app_context():
    admins = Admin.query.all()

    if not admins:
        print("No admin users found.")
    else:
        for admin in admins:
            print(f"ID: {admin.id}, Username: {admin.username}, Email: {admin.email}")