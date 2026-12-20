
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
    AuditEvent,
    Product
)

from backend.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    require_roles,
    REVIEW_ROLES
)

from backend.product_master import (
    list_database_products,
    get_database_product,
    register_product,
    update_product,
    get_product_history
)

from backend.audit import verify_audit_history

from backend.workflow import (
    create_artwork,
    upload_version,
    run_compliance_check,
    submit_review,
    delete_draft
)


app = FastAPI(
    title="PackGuard AI",
    description=(
        "AI-powered artwork compliance checking, "
        "product specification management and "
        "approval management system"
    ),
    version="1.1.0"
)


# ==================================================
# 1. REQUEST SCHEMAS
# ==================================================

class LoginRequest(BaseModel):

    username: str = Field(
        min_length=1,
        max_length=100
    )

    password: str = Field(
        min_length=1,
        max_length=72
    )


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


class ProductSpecificationRequest(BaseModel):

    product_name: str = Field(
        min_length=1,
        max_length=255
    )

    variant: str = Field(
        default="",
        max_length=255
    )

    net_quantity: str = Field(
        min_length=1,
        max_length=50
    )

    mrp_inr: float = Field(gt=0)

    ingredients: list[str] = Field(
        min_length=1,
        max_length=200
    )

    approved_claims: list[str] = Field(
        default_factory=list,
        max_length=100
    )

    change_reason: str = Field(
        min_length=1,
        max_length=2000
    )


class ProductCreateRequest(
    ProductSpecificationRequest
):

    product_code: str = Field(
        min_length=1,
        max_length=20
    )


class ProductUpdateRequest(
    ProductSpecificationRequest
):

    expected_version: int = Field(ge=1)


# ==================================================
# 2. RESPONSE HELPERS
# ==================================================

def user_response(user):

    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role
    }


def version_response(
    version,
    include_details=False,
    current_product=None
):

    next_reviewer = None

    if (
        version.status == "UNDER_REVIEW"
        and 0 <= version.current_stage < len(REVIEW_ROLES)
    ):

        next_reviewer = REVIEW_ROLES[
            version.current_stage
        ]

    snapshot = version.product_snapshot

    specification_version = (
        snapshot.get("specification_version")
        if snapshot else None
    )

    current_specification_version = (
        current_product.get("specification_version")
        if current_product else None
    )

    specification_outdated = None

    if (
        specification_version is not None
        and current_specification_version is not None
    ):

        specification_outdated = (
            specification_version
            != current_specification_version
        )

    elif current_specification_version is not None:

        if current_specification_version > 1:

            specification_outdated = True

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
        "specification_version": specification_version,
        "current_specification_version": (
            current_specification_version
        ),
        "specification_outdated": specification_outdated,
        "finding_count": (
            len(version.compliance_findings)
            if version.compliance_findings is not None
            else None
        )
    }

    if include_details:

        result["extracted_data"] = (
            version.extracted_data
        )

        result["compliance_findings"] = (
            version.compliance_findings
        )

        result["image_hash"] = version.image_hash

        result["product_snapshot"] = snapshot

        result["current_product"] = current_product

    return result


def artwork_response(
    artwork,
    latest=None,
    current_product=None
):

    return {
        "id": artwork.id,
        "product_code": artwork.product_code,
        "title": artwork.title,
        "created_by": artwork.created_by,
        "created_at": artwork.created_at,
        "is_archived": artwork.is_archived,
        "latest_version": (
            version_response(
                latest,
                current_product=current_product
            )
            if latest else None
        )
    }


def find_version(db, version_id):

    version = db.query(
        ArtworkVersion
    ).options(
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


def find_artwork(
    db,
    artwork_id,
    include_archived=False
):

    artwork = db.get(
        Artwork,
        artwork_id
    )

    if (
        artwork is None
        or (
            artwork.is_archived
            and not include_archived
        )
    ):

        raise HTTPException(
            status_code=404,
            detail="Artwork not found"
        )

    return artwork


def get_version_product(db, version):

    artwork = find_artwork(
        db,
        version.artwork_id
    )

    return get_database_product(
        db,
        artwork.product_code
    )


# ==================================================
# 3. HEALTH ENDPOINTS
# ==================================================

@app.get("/")
def root():

    return {
        "application": "PackGuard AI",
        "version": "1.1.0",
        "status": "running"
    }


@app.get("/health")
def health(
    db: Session = Depends(get_db)
):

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


# ==================================================
# 4. AUTHENTICATION ENDPOINTS
# ==================================================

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


# ==================================================
# 5. PRODUCT MASTER ENDPOINTS
# ==================================================

@app.get("/products")
def list_products(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return list_database_products(db)


@app.get("/products/{product_code}")
def product_details(
    product_code: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    product = get_database_product(
        db,
        product_code
    )

    if product is None:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product


@app.post(
    "/products",
    status_code=201
)
def create_product(
    request: ProductCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("PRODUCT_ADMIN")
    )
):

    data = request.model_dump(
        exclude={"change_reason"}
    )

    return register_product(
        db,
        user,
        data,
        request.change_reason
    )


@app.put("/products/{product_code}")
def edit_product(
    product_code: str,
    request: ProductUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("PRODUCT_ADMIN")
    )
):

    data = request.model_dump(
        exclude={
            "change_reason",
            "expected_version"
        }
    )

    return update_product(
        db,
        user,
        product_code,
        data,
        request.change_reason,
        request.expected_version
    )


@app.get("/products/{product_code}/history")
def product_history(
    product_code: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return get_product_history(
        db,
        product_code
    )


# ==================================================
# 6. ARTWORK ENDPOINTS
# ==================================================

@app.post(
    "/artworks",
    status_code=201
)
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

    artworks = db.query(Artwork).filter(
        Artwork.is_archived.is_(False)
    ).order_by(
        Artwork.created_at.desc()
    ).all()

    versions = db.query(
        ArtworkVersion
    ).options(
        defer(ArtworkVersion.image_data)
    ).join(
        Artwork,
        ArtworkVersion.artwork_id == Artwork.id
    ).filter(
        Artwork.is_archived.is_(False)
    ).order_by(
        ArtworkVersion.artwork_id,
        ArtworkVersion.version_number.desc()
    ).all()

    latest_versions = {}

    for version in versions:

        if version.artwork_id not in latest_versions:

            latest_versions[
                version.artwork_id
            ] = version

    products = {
        product["product_code"]: product
        for product in list_database_products(db)
    }

    return [
        artwork_response(
            artwork,
            latest_versions.get(artwork.id),
            products.get(artwork.product_code)
        )
        for artwork in artworks
    ]


@app.get("/artworks/archived")
def archived_artworks(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    query = db.query(Artwork).filter(
        Artwork.is_archived.is_(True)
    )

    if user.role == "DESIGNER":

        query = query.filter(
            Artwork.created_by == user.id
        )

    artworks = query.order_by(
        Artwork.created_at.desc()
    ).all()

    return [
        artwork_response(artwork)
        for artwork in artworks
    ]


@app.get("/artworks/{artwork_id}")
def artwork_details(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artwork = find_artwork(
        db,
        artwork_id
    )

    versions = db.query(
        ArtworkVersion
    ).options(
        defer(ArtworkVersion.image_data)
    ).filter(
        ArtworkVersion.artwork_id == artwork_id
    ).order_by(
        ArtworkVersion.version_number.desc()
    ).all()

    product = get_database_product(
        db,
        artwork.product_code
    )

    result = artwork_response(
        artwork,
        versions[0] if versions else None,
        product
    )

    result["versions"] = [
        version_response(
            version,
            current_product=product
        )
        for version in versions
    ]

    return result


@app.delete("/artworks/{artwork_id}")
def remove_artwork_draft(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles("DESIGNER")
    )
):

    return delete_draft(
        db,
        user,
        artwork_id
    )


# ==================================================
# 7. ARTWORK VERSION ENDPOINTS
# ==================================================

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

    image_bytes = file.file.read(
        max_size + 1
    )

    if len(image_bytes) > max_size:

        raise HTTPException(
            status_code=400,
            detail="Image exceeds the 10 MB limit"
        )

    try:

        with Image.open(
            BytesIO(image_bytes)
        ) as image:

            image_format = image.format

            if image.width * image.height > 25_000_000:

                raise ValueError(
                    "Image dimensions too large"
                )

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

    return version_response(
        version,
        current_product=get_version_product(
            db,
            version
        )
    )


@app.get("/versions/{version_id}")
def version_details(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(
        db,
        version_id
    )

    return version_response(
        version,
        include_details=True,
        current_product=get_version_product(
            db,
            version
        )
    )


@app.get("/versions/{version_id}/image")
def get_version_image(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(
        db,
        version_id
    )

    return Response(
        content=version.image_data,
        media_type=version.mime_type,
        headers={
            "Cache-Control": "no-store"
        }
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
        include_details=True,
        current_product=get_version_product(
            db,
            version
        )
    )


# ==================================================
# 8. REVIEW ENDPOINTS
# ==================================================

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

    return version_response(
        version,
        current_product=get_version_product(
            db,
            version
        )
    )


@app.get("/versions/{version_id}/reviews")
def review_history(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    find_version(
        db,
        version_id
    )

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


# ==================================================
# 9. AUDIT ENDPOINTS
# ==================================================

@app.get("/artworks/{artwork_id}/audit")
def audit_history(
    artwork_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artwork = find_artwork(
        db,
        artwork_id,
        include_archived=True
    )

    if (
        artwork.is_archived
        and user.role == "DESIGNER"
        and artwork.created_by != user.id
    ):

        raise HTTPException(
            status_code=403,
            detail="Access to archived draft denied"
        )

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

    artwork = find_artwork(
        db,
        artwork_id,
        include_archived=True
    )

    if (
        artwork.is_archived
        and user.role == "DESIGNER"
        and artwork.created_by != user.id
    ):

        raise HTTPException(
            status_code=403,
            detail="Access to archived draft denied"
        )

    return verify_audit_history(
        db,
        artwork_id
    )


# ==================================================
# 10. COMPLIANCE REPORT EXPORT
# ==================================================

@app.get("/versions/{version_id}/report")
def download_report(
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    version = find_version(
        db,
        version_id
    )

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


# ==================================================
# 11. DASHBOARD ENDPOINT
# ==================================================

@app.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    artworks = db.query(Artwork).filter(
        Artwork.is_archived.is_(False)
    ).count()

    archived_count = db.query(Artwork).filter(
        Artwork.is_archived.is_(True)
    ).count()

    versions = db.query(
        ArtworkVersion
    ).options(
        defer(ArtworkVersion.image_data)
    ).join(
        Artwork,
        ArtworkVersion.artwork_id == Artwork.id
    ).filter(
        Artwork.is_archived.is_(False)
    ).all()

    total_products = db.query(Product).count()

    status_counts = {}

    my_pending_reviews = 0

    for version in versions:

        status_counts[version.status] = (
            status_counts.get(version.status, 0) + 1
        )

        if (
            version.status == "UNDER_REVIEW"
            and 0 <= version.current_stage < len(REVIEW_ROLES)
            and REVIEW_ROLES[version.current_stage] == user.role
            and version.uploaded_by != user.id
        ):

            my_pending_reviews += 1

    return {
        "total_artworks": artworks,
        "total_versions": len(versions),
        "total_products": total_products,
        "archived_drafts": archived_count,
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
