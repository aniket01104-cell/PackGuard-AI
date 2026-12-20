
import os

from backend.database import SessionLocal
from backend.models import User
from backend.auth import hash_password


DEMO_USERS = [

    ("designer", "Artwork Designer", "DESIGNER"),

    ("design_lead", "Design Lead", "DESIGN_LEAD"),

    ("brand_manager", "Brand Manager", "BRAND_MANAGER"),

    ("regulatory", "Regulatory Reviewer", "REGULATORY"),

    ("quality", "Quality Reviewer", "QUALITY"),

    ("print_vendor", "Print Vendor", "PRINT_VENDOR"),

    ("product_admin", "Product Administrator", "PRODUCT_ADMIN")

]


def seed_users():

    password = os.getenv("DEMO_PASSWORD")

    if not password:

        raise RuntimeError(
            "DEMO_PASSWORD is not configured"
        )

    db = SessionLocal()

    created = 0
    skipped = 0

    try:

        for username, full_name, role in DEMO_USERS:

            existing_user = db.query(User).filter(
                User.username == username
            ).first()

            if existing_user:

                print(f"Already exists: {username}")

                skipped += 1

                continue

            user = User(
                username=username,
                full_name=full_name,
                password_hash=hash_password(password),
                role=role,
                is_active=True
            )

            db.add(user)

            created += 1

            print(f"Prepared: {username} | {role}")

        db.commit()

        print("\nUser initialization completed.")
        print("Users created:", created)
        print("Existing users skipped:", skipped)

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


if __name__ == "__main__":

    seed_users()
