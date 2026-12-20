
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    LargeBinary,
    JSON,
    Numeric,
    UniqueConstraint,
    Index,
    text
)

from backend.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)

    username = Column(
        String(100),
        unique=True,
        nullable=False
    )

    full_name = Column(String(150), nullable=False)

    password_hash = Column(String(255), nullable=False)

    role = Column(String(50), nullable=False)

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class Product(Base):

    __tablename__ = "products"

    product_code = Column(
        String(20),
        primary_key=True
    )

    product_name = Column(
        String(255),
        nullable=False
    )

    variant = Column(
        String(255),
        nullable=False,
        default=""
    )

    net_quantity = Column(
        String(50),
        nullable=False
    )

    mrp_inr = Column(
        Numeric(12, 2),
        nullable=False
    )

    ingredients = Column(
        JSON,
        nullable=False
    )

    approved_claims = Column(
        JSON,
        nullable=False
    )

    specification_version = Column(
        Integer,
        default=1,
        nullable=False
    )

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    updated_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )


class ProductSpecificationHistory(Base):

    __tablename__ = "product_specification_history"

    __table_args__ = (
        UniqueConstraint(
            "product_code",
            "specification_version",
            name="unique_product_specification_version"
        ),
    )

    id = Column(Integer, primary_key=True)

    product_code = Column(
        String(20),
        ForeignKey("products.product_code"),
        nullable=False,
        index=True
    )

    specification_version = Column(
        Integer,
        nullable=False
    )

    action = Column(
        String(50),
        nullable=False
    )

    previous_specification = Column(
        JSON,
        nullable=True
    )

    new_specification = Column(
        JSON,
        nullable=False
    )

    change_reason = Column(
        Text,
        nullable=False
    )

    changed_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    changed_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class Artwork(Base):

    __tablename__ = "artworks"

    id = Column(Integer, primary_key=True)

    product_code = Column(String(20), nullable=False)

    title = Column(String(255), nullable=False)

    created_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    is_archived = Column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class ArtworkVersion(Base):

    __tablename__ = "artwork_versions"

    __table_args__ = (
        UniqueConstraint(
            "artwork_id",
            "version_number",
            name="unique_artwork_version"
        ),
        Index(
            "unique_ready_artwork_version",
            "artwork_id",
            unique=True,
            postgresql_where=text(
                "status = 'READY_FOR_PRINT'"
            )
        ),
    )

    id = Column(Integer, primary_key=True)

    artwork_id = Column(
        Integer,
        ForeignKey("artworks.id"),
        nullable=False
    )

    version_number = Column(Integer, nullable=False)

    filename = Column(String(255), nullable=False)

    image_data = Column(LargeBinary, nullable=False)

    mime_type = Column(String(50), nullable=False)

    image_hash = Column(String(64), nullable=False)

    uploaded_by = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    extracted_data = Column(JSON, nullable=True)

    compliance_findings = Column(JSON, nullable=True)

    product_snapshot = Column(
        JSON,
        nullable=True
    )

    status = Column(
        String(50),
        default="PENDING_CHECK",
        nullable=False
    )

    current_stage = Column(Integer, default=0, nullable=False)

    uploaded_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    stage_started_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )


class ReviewDecision(Base):

    __tablename__ = "review_decisions"

    __table_args__ = (
        UniqueConstraint(
            "version_id",
            "stage",
            name="unique_version_stage_decision"
        ),
    )

    id = Column(Integer, primary_key=True)

    version_id = Column(
        Integer,
        ForeignKey("artwork_versions.id"),
        nullable=False
    )

    reviewer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    stage = Column(Integer, nullable=False)

    reviewer_role = Column(String(50), nullable=False)

    decision = Column(String(20), nullable=False)

    comment = Column(Text, nullable=True)

    duration_seconds = Column(Integer, nullable=False)

    decided_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class AuditEvent(Base):

    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)

    artwork_id = Column(
        Integer,
        ForeignKey("artworks.id"),
        nullable=False
    )

    version_id = Column(
        Integer,
        ForeignKey("artwork_versions.id"),
        nullable=True
    )

    actor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    action = Column(String(100), nullable=False)

    details = Column(JSON, nullable=False, default=dict)

    previous_hash = Column(String(64), nullable=True)

    event_hash = Column(String(64), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )
