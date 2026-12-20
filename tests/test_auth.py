import os

import jwt

from backend.database import SessionLocal
from backend.auth import (
    authenticate_user,
    create_access_token,
    SECRET_KEY,
    ALGORITHM,
    REVIEW_ROLES
)
from backend.models import User


def test_authentication():

    db = SessionLocal()

    try:

        password = os.getenv("DEMO_PASSWORD")

        # Test 1: Correct credentials
        user = authenticate_user(
            db, "designer", password
        )

        assert user is not None
        assert user.role == "DESIGNER"

        print("PASS: Correct credentials accepted")

        # Test 2: Incorrect password
        invalid_user = authenticate_user(
            db, "designer", "wrong_password"
        )

        assert invalid_user is None

        print("PASS: Incorrect password rejected")

        # Test 3: Unknown username
        unknown_user = authenticate_user(
            db, "unknown_user", password
        )

        assert unknown_user is None

        print("PASS: Unknown user rejected")

        # Test 4: JWT generation and verification
        token = create_access_token(user)

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        assert payload["sub"] == str(user.id)

        print("PASS: JWT generated and verified")

        # Test 5: Tampered JWT
        parts = token.split(".")

        parts[2] = (
            ("A" if parts[2][0] != "A" else "B")
            + parts[2][1:]
        )

        tampered_token = ".".join(parts)

        try:

            jwt.decode(
                tampered_token,
                SECRET_KEY,
                algorithms=[ALGORITHM]
            )

        except jwt.InvalidTokenError:

            print("PASS: Tampered JWT rejected")

        else:

            raise AssertionError(
                "Tampered token was accepted"
            )

        # Test 6: Reviewer accounts
        for role in REVIEW_ROLES:

            reviewer = db.query(User).filter(
                User.role == role,
                User.is_active.is_(True)
            ).first()

            assert reviewer is not None

        print("PASS: All five reviewer roles exist")

        print("\nAll 6 authentication checks passed.")

    finally:

        db.close()


if __name__ == "__main__":
    test_authentication()