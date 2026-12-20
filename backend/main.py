import csv
import io
from io import BytesIO

from PIL import Image

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    UploadFile,
    File
)

from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, defer
from sqlalchemy import text

from backend.database import get_db

from backend.models import (
    User,
    Artwork,
    ArtworkVersion,
    ReviewDecision,
    AuditEvent
)

from backend.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    REVIEW_ROLES
)

from backend.product_master import load_product_master

from backend.audit import verify_audit_history

from backend.workflow import (
    create_artwork,
    upload_version,
    run_compliance_check,
    submit_review
)


app = FastAPI(
    title="PackGuard AI",
    description=(
        "AI-powered artwork compliance checking "
        "and approval management system"
    ),
    version="1.0.0"
)


# Request schemas

class LoginRequest(BaseModel):

    username: str = Field(min_length=1, max_length=100)

    password: str = Field(min_length=1, max_length=72)


class ArtworkRequest(BaseModel):

    product_code: str = Field(
        min_length=1,
        max_length=20
    )

    title: str = Field(
        min_length=1,
        max_length=255
    )


class ReviewRequest(BaseModel):

    decision: str = Field(max_length=20)

    comment: str = Field(
        default="",
        max_length=2000
    )


# Response helpers

def user_response(user):

    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role
    }


def version_response(version, include_details=False):

    next_reviewer = None

    if (
        version.status == "UNDER_REVIEW"
        and version.current_stage < len(REVIEW_ROLES)
    ):

        next_reviewer = REVIEW_ROLES[
            version.current_stage
        ]

    result = {
        "id": version.id,
        "artwork_id": version.artwork_id,
        "version_number": version.version_number,
        "filename": version.filename,
        "status": version.status,
        "current_stage": version.current_stage,
        "next_reviewer": next_reviewer,
        "uploaded_by": version.uploaded_by,
        "uploaded_at": version.uploaded_at,
        "stage_started_at": version.stage_started_at,
        "completed_at": version.completed_at,
        "finding_count": (
            len(version.compliance_findings)
            if version.compliance_findings is not None
            else None
        )
    }

    if include_details:

        result["extracted_data"] = version.extracted_data

        result["compliance_findings"] = (
            version.compliance_findings
        )

        result["image_hash"] = version.image_hash

    return result


def artwork_response(artwork, latest=None):

    return {
        "id": artwork.id,
        "product_code": artwork.product_code,
        "title": artwork.title,
        "created_by": artwork.created_by,
        "created_at": artwork.created_at,
        "latest_version": (
            version_response(latest)
            if latest else None
        )
    }


def find_version(db, version_id):

    version = db.query(ArtworkVersion).options(
        defer(ArtworkVersion.image_data)
    ).filter(
        ArtworkVersion.id == version_id
    ).first()

    if version is None:

        raise HTTPException(
            status_code=404,
            detail="Version not found"
        )

    return version


def find_artwork(db, artwork_id):

    artwork = db.get(Artwork, artwork_id)

    if artwork is None:

        raise HTTPException(
            status_code=404,
            detail="Artwork not found"
        )

    return artwork


# Health endpoints

@app.get("/")
def root():

    return {
        "application": "PackGuard AI",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):

    try:

        db.execute(text("SELECT 1"))

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return {
        "status": "healthy",
        "database": "connected"
    }


# Authentication endpoints

@app.post("/auth/login")
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):

    user = authenticate_user(
        db,
        request.username,
        request.password
    )

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": user_response(user)
    }


@app.get("/auth/me")
def current_user(
    user: User = Depends(get_current_user)
):

    return user_response(user)


# Product master endpoint

@app.get("/products")
def list_products(
    user: User = Depends(get_current_user)
):

    return list(
        load_product_master().values()
    )


# Artwork endpoints

@app.post("/artworks", status_code=201)
def create_new_artwork(
    request: ArtworkRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artwork = create_artwork(
        db,
        user,
        request.product_code,
        request.title
    )

    return artwork_response(artwork)


@app.get("/artworks")
def list_artworks(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artworks = db.query(Artwork).order_by(
        Artwork.created_at.desc()
    ).all()

    versions = db.query(ArtworkVersion).options(
        defer(ArtworkVersion.image_data)
    ).order_by(
        ArtworkVersion.artwork_id,
        ArtworkVersion.version_number.desc()
    ).all()

    latest_versions = {}

    for version in versions:

        if version.artwork_id not in latest_versions:

            latest_versions[version.artwork_id] = version

    return [
        artwork_response(
            artwork,
            latest_versions.get(artwork.id)
        )
        for artwork in artworks
    ]


@app.get("/artworks/{artwork_id}")
def artwork_details(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artwork = find_artwork(db, artwork_id)

    versions = db.query(ArtworkVersion).options(
        defer(ArtworkVersion.image_data)
    ).filter(
        ArtworkVersion.artwork_id == artwork_id
    ).order_by(
        ArtworkVersion.version_number.desc()
    ).all()

    result = artwork_response(
        artwork,
        versions[0] if versions else None
    )

    result["versions"] = [
        version_response(version)
        for version in versions
    ]

    return result


# Version endpoints

@app.post(
    "/artworks/{artwork_id}/versions",
    status_code=201
)
def upload_artwork_version(
    artwork_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    if user.role != "DESIGNER":

        raise HTTPException(
            status_code=403,
            detail="Only designers can upload artworks"
        )

    max_size = 10 * 1024 * 1024

    image_bytes = file.file.read(max_size + 1)

    if len(image_bytes) > max_size:

        raise HTTPException(
            status_code=400,
            detail="Image exceeds the 10 MB limit"
        )

    try:

        with Image.open(BytesIO(image_bytes)) as image:

            image_format = image.format

            if image.width * image.height > 25_000_000:

                raise ValueError("Image dimensions too large")

            image.verify()

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid or unsupported image"
        )

    allowed_formats = {
        "PNG": "image/png",
        "JPEG": "image/jpeg"
    }

    if image_format not in allowed_formats:

        raise HTTPException(
            status_code=400,
            detail="Only PNG and JPEG images are supported"
        )

    version = upload_version(
        db,
        user,
        artwork_id,
        file.filename or "artwork",
        image_bytes,
        allowed_formats[image_format]
    )

    return version_response(version)


@app.get("/versions/{version_id}")
def version_details(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(db, version_id)

    return version_response(
        version,
        include_details=True
    )


@app.get("/versions/{version_id}/image")
def get_version_image(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(db, version_id)

    return Response(
        content=version.image_data,
        media_type=version.mime_type,
        headers={"Cache-Control": "no-store"}
    )


@app.post("/versions/{version_id}/check")
def check_version(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = run_compliance_check(
        db,
        user,
        version_id
    )

    return version_response(
        version,
        include_details=True
    )


# Review endpoints

@app.post("/versions/{version_id}/review")
def review_version(
    version_id: int,
    request: ReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = submit_review(
        db,
        user,
        version_id,
        request.decision,
        request.comment
    )

    return version_response(version)


@app.get("/versions/{version_id}/reviews")
def review_history(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    find_version(db, version_id)

    reviews = db.query(
        ReviewDecision,
        User.full_name
    ).join(
        User,
        ReviewDecision.reviewer_id == User.id
    ).filter(
        ReviewDecision.version_id == version_id
    ).order_by(
        ReviewDecision.stage
    ).all()

    return [
        {
            "id": review.id,
            "reviewer_id": review.reviewer_id,
            "reviewer_name": full_name,
            "reviewer_role": review.reviewer_role,
            "stage": review.stage,
            "decision": review.decision,
            "comment": review.comment,
            "duration_seconds": review.duration_seconds,
            "decided_at": review.decided_at
        }
        for review, full_name in reviews
    ]


# Audit endpoints

@app.get("/artworks/{artwork_id}/audit")
def audit_history(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    find_artwork(db, artwork_id)

    events = db.query(
        AuditEvent,
        User.full_name
    ).join(
        User,
        AuditEvent.actor_id == User.id
    ).filter(
        AuditEvent.artwork_id == artwork_id
    ).order_by(
        AuditEvent.id
    ).all()

    return [
        {
            "id": event.id,
            "version_id": event.version_id,
            "actor_id": event.actor_id,
            "actor_name": full_name,
            "action": event.action,
            "details": event.details,
            "created_at": event.created_at,
            "event_hash": event.event_hash,
            "previous_hash": event.previous_hash
        }
        for event, full_name in events
    ]


@app.get("/artworks/{artwork_id}/audit/verify")
def verify_history(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    find_artwork(db, artwork_id)

    return verify_audit_history(
        db,
        artwork_id
    )


# Compliance report export

@app.get("/versions/{version_id}/report")
def download_report(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(db, version_id)

    if version.compliance_findings is None:

        raise HTTPException(
            status_code=409,
            detail="Compliance check has not been completed"
        )

    output = io.StringIO()

    writer = csv.DictWriter(
        output,
        fieldnames=[
            "artwork",
            "error_type",
            "detail"
        ]
    )

    writer.writeheader()

    if not version.compliance_findings:

        writer.writerow({
            "artwork": version.filename,
            "error_type": "NONE",
            "detail": "No compliance findings detected."
        })

    else:

        for finding in version.compliance_findings:

            writer.writerow({
                "artwork": version.filename,
                "error_type": finding["error_type"],
                "detail": (
                    f"Rule {finding['rule']}: "
                    f"{finding['detail']}"
                )
            })

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": (
                f'attachment; filename="'
                f'compliance_version_{version_id}.csv"'
            )
        }
    )


# Dashboard endpoint

@app.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artworks = db.query(Artwork).count()

    versions = db.query(ArtworkVersion).options(
        defer(ArtworkVersion.image_data)
    ).all()

    status_counts = {}

    my_pending_reviews = 0

    for version in versions:

        status_counts[version.status] = (
            status_counts.get(version.status, 0) + 1
        )

        if (
            version.status == "UNDER_REVIEW"
            and version.current_stage < len(REVIEW_ROLES)
            and REVIEW_ROLES[version.current_stage] == user.role
            and version.uploaded_by != user.id
        ):

            my_pending_reviews += 1

    return {
        "total_artworks": artworks,
        "total_versions": len(versions),
        "status_counts": status_counts,
        "my_pending_reviews": my_pending_reviews,
        "ready_for_print": status_counts.get(
            "READY_FOR_PRINT", 0
        ),
        "rejected": status_counts.get(
            "REJECTED", 0
        ),
        "under_review": status_counts.get(
            "UNDER_REVIEW", 0
        )
    }