
import csv
import re

from pathlib import Path
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from backend.database import SessionLocal
from backend.models import (
    Product,
    ProductSpecificationHistory,
    User,
    utc_now
)


ROOT = Path(__file__).resolve().parents[1]

MASTER_PATH = ROOT / "data" / "product_master.csv"


# Original assessment product master

def load_original_product_master():

    products = {}

    with open(
        MASTER_PATH,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            code = row["product_code"]

            products[code] = {
                "product_code": code,
                "product_name": row["product_name"],
                "variant": row["variant"],
                "net_quantity": row["net_quantity"],
                "mrp_inr": float(row["mrp_inr"]),
                "ingredients": [
                    item.strip()
                    for item in row["ingredients_in_order"].split(";")
                    if item.strip()
                ],
                "approved_claims": [
                    item.strip()
                    for item in row["approved_claims"].split(";")
                    if item.strip()
                ]
            }

    return products


# Convert database records into dictionaries

def product_to_dict(product):

    return {
        "product_code": product.product_code,
        "product_name": product.product_name,
        "variant": product.variant,
        "net_quantity": product.net_quantity,
        "mrp_inr": float(product.mrp_inr),
        "ingredients": list(product.ingredients),
        "ingredients_in_order": list(product.ingredients),
        "approved_claims": list(product.approved_claims),
        "specification_version": product.specification_version
    }


# Preserve original CSV behavior for assessment batch tests

def load_product_master():

    return load_original_product_master()


def get_product(product_code):

    return load_original_product_master().get(product_code)


# Database-backed product retrieval

def list_database_products(db):

    products = db.query(Product).order_by(
        Product.product_code
    ).all()

    return [
        product_to_dict(product)
        for product in products
    ]


def get_database_product(db, product_code):

    product = db.get(
        Product,
        product_code.strip().upper()
    )

    if product is None:
        return None

    return product_to_dict(product)


# Product management permissions

def require_product_admin(user):

    if user.role != "PRODUCT_ADMIN":

        raise HTTPException(
            status_code=403,
            detail="Only product administrators can manage specifications"
        )


# Validate product specifications

def validate_product_data(data):

    code = str(
        data.get("product_code") or ""
    ).strip().upper()

    name = str(
        data.get("product_name") or ""
    ).strip()

    variant = str(
        data.get("variant") or ""
    ).strip()

    quantity = str(
        data.get("net_quantity") or ""
    ).strip().lower()

    if not re.fullmatch(r"[A-Z0-9_-]{1,20}", code):

        raise HTTPException(
            status_code=400,
            detail="Invalid product code"
        )

    if not name or len(name) > 255:

        raise HTTPException(
            status_code=400,
            detail="Invalid product name"
        )

    if len(variant) > 255:

        raise HTTPException(
            status_code=400,
            detail="Product variant is too long"
        )

    quantity_match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*(ml|l|g|kg)",
        quantity
    )

    if (
        not quantity_match
        or len(quantity) > 50
        or Decimal(quantity_match.group(1)) <= 0
    ):

        raise HTTPException(
            status_code=400,
            detail="Enter a valid net quantity, such as 30 ml or 50 g"
        )

    quantity = (
        f"{quantity_match.group(1)} "
        f"{quantity_match.group(2)}"
    )

    try:

        mrp = Decimal(str(data.get("mrp_inr")))

        if (
            not mrp.is_finite()
            or mrp <= 0
            or mrp > Decimal("9999999999.99")
            or mrp != mrp.quantize(Decimal("0.01"))
        ):
            raise ValueError()

    except (InvalidOperation, ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="MRP must be a positive amount with at most two decimal places"
        )

    raw_ingredients = data.get("ingredients")
    raw_claims = data.get("approved_claims")

    if not isinstance(raw_ingredients, list):

        raise HTTPException(
            status_code=400,
            detail="Ingredients must be provided as a list"
        )

    if not isinstance(raw_claims, list):

        raise HTTPException(
            status_code=400,
            detail="Approved claims must be provided as a list"
        )

    if not all(
        isinstance(item, str)
        for item in raw_ingredients + raw_claims
    ):

        raise HTTPException(
            status_code=400,
            detail="Ingredients and claims must contain text values"
        )

    ingredients = [
        item.strip()
        for item in raw_ingredients
        if item.strip()
    ]

    claims = [
        item.strip()
        for item in raw_claims
        if item.strip()
    ]

    if not ingredients:

        raise HTTPException(
            status_code=400,
            detail="At least one ingredient is required"
        )

    if (
        len(ingredients) > 200
        or len(claims) > 100
        or any(
            len(item) > 500
            for item in ingredients + claims
        )
    ):

        raise HTTPException(
            status_code=400,
            detail="Ingredients or claims exceed allowed limits"
        )

    return {
        "product_code": code,
        "product_name": name,
        "variant": variant,
        "net_quantity": quantity,
        "mrp_inr": mrp,
        "ingredients": ingredients,
        "approved_claims": claims
    }


def validate_change_reason(reason):

    reason = str(reason or "").strip()

    if not reason or len(reason) > 2000:

        raise HTTPException(
            status_code=400,
            detail="A valid change reason is required"
        )

    return reason


# Register a new product

def register_product(db, user, data, reason):

    require_product_admin(user)

    values = validate_product_data(data)

    reason = validate_change_reason(reason)

    if db.get(Product, values["product_code"]):

        raise HTTPException(
            status_code=409,
            detail="Product code already exists"
        )

    product = Product(
        **values,
        specification_version=1,
        created_by=user.id,
        updated_by=user.id
    )

    try:

        db.add(product)

        db.flush()

        history = ProductSpecificationHistory(
            product_code=product.product_code,
            specification_version=1,
            action="PRODUCT_REGISTERED",
            previous_specification=None,
            new_specification=product_to_dict(product),
            change_reason=reason,
            changed_by=user.id
        )

        db.add(history)

        db.commit()

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Product registration conflict"
        )

    return product_to_dict(product)


# Update existing product specifications

def update_product(
    db,
    user,
    product_code,
    data,
    reason,
    expected_version
):

    require_product_admin(user)

    code = product_code.strip().upper()

    product = db.query(Product).filter(
        Product.product_code == code
    ).with_for_update().first()

    if product is None:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    if product.specification_version != expected_version:

        raise HTTPException(
            status_code=409,
            detail="Specifications have changed. Refresh and try again."
        )

    reason = validate_change_reason(reason)

    values = validate_product_data({
        **data,
        "product_code": code
    })

    previous = product_to_dict(product)

    editable_fields = [
        "product_name",
        "variant",
        "net_quantity",
        "mrp_inr",
        "ingredients",
        "approved_claims"
    ]

    changed = any(
        getattr(product, field) != values[field]
        for field in editable_fields
    )

    if not changed:

        raise HTTPException(
            status_code=400,
            detail="No specification changes detected"
        )

    for field in editable_fields:

        setattr(
            product,
            field,
            values[field]
        )

    product.specification_version += 1

    product.updated_by = user.id

    product.updated_at = utc_now()

    history = ProductSpecificationHistory(
        product_code=code,
        specification_version=product.specification_version,
        action="SPECIFICATION_UPDATED",
        previous_specification=previous,
        new_specification=product_to_dict(product),
        change_reason=reason,
        changed_by=user.id
    )

    db.add(history)

    db.commit()

    return product_to_dict(product)


# Retrieve specification history

def get_product_history(db, product_code):

    code = product_code.strip().upper()

    if db.get(Product, code) is None:

        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    records = db.query(
        ProductSpecificationHistory,
        User.full_name
    ).outerjoin(
        User,
        ProductSpecificationHistory.changed_by == User.id
    ).filter(
        ProductSpecificationHistory.product_code == code
    ).order_by(
        ProductSpecificationHistory.specification_version.desc()
    ).all()

    return [
        {
            "id": history.id,
            "product_code": history.product_code,
            "specification_version": history.specification_version,
            "action": history.action,
            "previous_specification": history.previous_specification,
            "new_specification": history.new_specification,
            "change_reason": history.change_reason,
            "changed_by": history.changed_by,
            "changed_by_name": full_name or "System",
            "changed_at": history.changed_at
        }
        for history, full_name in records
    ]


# Import the original assessment products into PostgreSQL

def seed_products():

    db = SessionLocal()

    created = 0
    skipped = 0

    try:

        products = load_original_product_master()

        for code, data in products.items():

            if db.get(Product, code):

                print(f"Already exists: {code}")

                skipped += 1

                continue

            product = Product(
                **validate_product_data(data),
                specification_version=1
            )

            db.add(product)

            db.flush()

            history = ProductSpecificationHistory(
                product_code=code,
                specification_version=1,
                action="INITIAL_IMPORT",
                previous_specification=None,
                new_specification=product_to_dict(product),
                change_reason="Imported from original assessment product master",
                changed_by=None
            )

            db.add(history)

            created += 1

            print(
                f"Prepared: {code} | "
                f"{product.product_name}"
            )

        db.commit()

        print("\nProduct initialization completed.")
        print("Products created:", created)
        print("Existing products skipped:", skipped)

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


if __name__ == "__main__":

    seed_products()
