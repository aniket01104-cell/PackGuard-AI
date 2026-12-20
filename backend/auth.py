import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import jwt

from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
TOKEN_EXPIRY = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")
)

if not SECRET_KEY or len(SECRET_KEY) < 64:
    raise RuntimeError("JWT secret key is missing or too short")

if ALGORITHM != "HS256":
    raise RuntimeError("Unsupported JWT algorithm")


security = HTTPBearer(auto_error=False)


# Approval stages in their required order
REVIEW_ROLES = [
    "DESIGN_LEAD",
    "BRAND_MANAGER",
    "REGULATORY",
    "QUALITY",
    "PRINT_VENDOR"
]


def hash_password(password):

    return bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password, password_hash):

    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


def authenticate_user(db, username, password):

    user = db.query(User).filter(
        User.username == username.strip().lower()
    ).first()

    if not user or not user.is_active:
        return None

    if not verify_password(password, user.password_hash):
        return None

    return user


def create_access_token(user):

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user.id),
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRY)
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "iat", "exp"]}
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise unauthorized

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise unauthorized

    return user


def require_roles(*allowed_roles):

    def check_role(
        current_user: User = Depends(get_current_user)
    ):

        if current_user.role not in allowed_roles:

            raise HTTPException(
                status_code=403,
                detail="You do not have permission for this action"
            )

        return current_user

    return check_role 