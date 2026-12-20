
import streamlit as st
import pandas as pd


def split_lines(value):

    return [
        line.strip()
        for line in value.splitlines()
        if line.strip()
    ]


# ==================================================
# 1. PRODUCT SPECIFICATION DISPLAY
# ==================================================

def display_specification(product):

    st.subheader(product["product_name"])

    st.caption(
        f"Product Code: {product['product_code']} | "
        f"Specification Version: "
        f"{product['specification_version']}"
    )

    left, middle, right = st.columns(3)

    left.metric(
        "Approved MRP",
        f"₹{product['mrp_inr']:,.2f}"
    )

    middle.metric(
        "Net Quantity",
        product["net_quantity"]
    )

    right.metric(
        "Specification Version",
        product["specification_version"]
    )

    st.write(
        "**Variant:**",
        product.get("variant") or "Not specified"
    )

    st.markdown("#### Approved Ingredients — Required Order")

    st.caption(
        "Rule 1.11: Ingredients must appear on the "
        "packaging in the approved sequence."
    )

    ingredients = product.get("ingredients", [])

    if ingredients:

        st.dataframe(
            pd.DataFrame({
                "Position": range(1, len(ingredients) + 1),
                "Ingredient": ingredients
            }),
            hide_index=True,
            width="stretch"
        )

    else:

        st.info("No approved ingredients available.")

    st.markdown("#### Approved Marketing Claims")

    claims = product.get("approved_claims", [])

    if claims:

        for claim in claims:

            st.write(f"• {claim}")

    else:

        st.info("No approved marketing claims registered.")


# ==================================================
# 2. REGISTER NEW PRODUCT
# ==================================================

def register_product_form(api_request):

    st.subheader("Register New Product")

    st.caption(
        "Create approved product specifications "
        "for future packaging compliance checks."
    )

    with st.form("register_product_form"):

        left, right = st.columns(2)

        with left:

            product_code = st.text_input(
                "Product Code",
                placeholder="e.g. P9",
                max_chars=20
            )

            product_name = st.text_input(
                "Product Name",
                max_chars=255
            )

            variant = st.text_input(
                "Product Variant",
                max_chars=255
            )

        with right:

            net_quantity = st.text_input(
                "Net Quantity",
                placeholder="e.g. 50 ml"
            )

            mrp = st.number_input(
                "Approved MRP (₹)",
                min_value=0.01,
                value=499.00,
                step=1.00,
                format="%.2f"
            )

        ingredients = st.text_area(
            "Approved Ingredients",
            height=200,
            placeholder="Aqua\nGlycerin\nNiacinamide",
            help=(
                "Enter one ingredient per line "
                "in the exact approved order."
            )
        )

        claims = st.text_area(
            "Approved Marketing Claims",
            height=150,
            placeholder=(
                "Lightweight formula\n"
                "Helps hydrate skin"
            ),
            help="Enter one approved claim per line."
        )

        reason = st.text_area(
            "Registration Reason",
            placeholder="Reason for registering this product",
            max_chars=2000
        )

        confirmed = st.checkbox(
            "I confirm these are the approved "
            "product specifications."
        )

        submitted = st.form_submit_button(
            "Register Product",
            type="primary",
            width="stretch"
        )

    if not submitted:
        return

    if not all([
        product_code.strip(),
        product_name.strip(),
        net_quantity.strip(),
        split_lines(ingredients),
        reason.strip()
    ]):

        st.warning(
            "Complete all required product fields."
        )

        return

    if not confirmed:

        st.warning(
            "Confirm the approved specifications."
        )

        return

    payload = {
        "product_code": product_code.strip().upper(),
        "product_name": product_name.strip(),
        "variant": variant.strip(),
        "net_quantity": net_quantity.strip(),
        "mrp_inr": mrp,
        "ingredients": split_lines(ingredients),
        "approved_claims": split_lines(claims),
        "change_reason": reason.strip()
    }

    with st.spinner("Registering product..."):

        result = api_request(
            "POST",
            "/products",
            json=payload
        )

    if result:

        st.session_state.flash_message = (
            f"Product {result['product_code']} "
            "registered successfully."
        )

        st.rerun()


# ==================================================
# 3. EDIT PRODUCT SPECIFICATIONS
# ==================================================

def edit_product_form(product, api_request):

    code = product["product_code"]

    revision = product["specification_version"]

    st.subheader("Update Approved Specifications")

    st.warning(
        "Changes create a new specification version. "
        "Historical artwork snapshots and previous "
        "approval records are preserved."
    )

    st.caption(
        f"Editing {code} — Specification Version {revision}"
    )

    with st.form(f"edit_product_{code}_{revision}"):

        left, right = st.columns(2)

        with left:

            product_name = st.text_input(
                "Product Name",
                value=product["product_name"],
                max_chars=255
            )

            variant = st.text_input(
                "Product Variant",
                value=product.get("variant") or "",
                max_chars=255
            )

        with right:

            net_quantity = st.text_input(
                "Net Quantity",
                value=product["net_quantity"]
            )

            mrp = st.number_input(
                "Approved MRP (₹)",
                min_value=0.01,
                value=float(product["mrp_inr"]),
                step=1.00,
                format="%.2f"
            )

        ingredients = st.text_area(
            "Approved Ingredients",
            value="\n".join(
                product.get("ingredients", [])
            ),
            height=220,
            help=(
                "One ingredient per line, "
                "in the exact approved order."
            )
        )

        claims = st.text_area(
            "Approved Marketing Claims",
            value="\n".join(
                product.get("approved_claims", [])
            ),
            height=150
        )

        reason = st.text_area(
            "Reason for Specification Change",
            placeholder=(
                "e.g. Approved MRP revision "
                "or formulation update"
            ),
            max_chars=2000
        )

        confirmed = st.checkbox(
            "I confirm that these changes are approved "
            "and understand that affected artworks "
            "may require revision."
        )

        submitted = st.form_submit_button(
            "Save New Specification Version",
            type="primary",
            width="stretch"
        )

    if not submitted:
        return

    if not all([
        product_name.strip(),
        net_quantity.strip(),
        split_lines(ingredients),
        reason.strip()
    ]):

        st.warning(
            "Complete the required fields and change reason."
        )

        return

    if not confirmed:

        st.warning(
            "Confirm the specification changes."
        )

        return

    payload = {
        "product_name": product_name.strip(),
        "variant": variant.strip(),
        "net_quantity": net_quantity.strip(),
        "mrp_inr": mrp,
        "ingredients": split_lines(ingredients),
        "approved_claims": split_lines(claims),
        "change_reason": reason.strip(),
        "expected_version": revision
    }

    with st.spinner("Saving new specification version..."):

        result = api_request(
            "PUT",
            f"/products/{code}",
            json=payload
        )

    if result:

        st.session_state.flash_message = (
            f"Product {code} updated successfully. "
            f"Specification Version "
            f"{result['specification_version']} created."
        )

        st.rerun()


# ==================================================
# 4. SPECIFICATION CHANGE HISTORY
# ==================================================

def display_product_history(
    product_code,
    api_request,
    format_date
):

    history = api_request(
        "GET",
        f"/products/{product_code}/history"
    )

    if history is None:
        return

    if not history:

        st.info("No specification history available.")

        return

    st.metric(
        "Recorded Specification Versions",
        len(history)
    )

    labels = {
        "product_name": "Product Name",
        "variant": "Variant",
        "net_quantity": "Net Quantity",
        "mrp_inr": "Approved MRP",
        "ingredients": "Ingredients",
        "approved_claims": "Marketing Claims"
    }

    def display_value(key, value):

        if value is None:
            return "—"

        if key == "mrp_inr":
            return f"₹{float(value):,.2f}"

        if isinstance(value, list):
            return "; ".join(str(item) for item in value)

        return str(value)

    for event in history:

        revision = event["specification_version"]

        action = event["action"].replace(
            "_", " "
        ).title()

        with st.expander(
            f"Version {revision} — {action}",
            expanded=(event == history[0])
        ):

            st.caption(
                format_date(event["changed_at"])
            )

            st.write(
                "**Changed by:**",
                event.get("changed_by_name") or "System"
            )

            st.write(
                "**Reason:**",
                event["change_reason"]
            )

            previous = (
                event.get("previous_specification") or {}
            )

            current = (
                event.get("new_specification") or {}
            )

            if previous:

                changes = []

                for key, label in labels.items():

                    old_value = previous.get(key)

                    new_value = current.get(key)

                    if old_value != new_value:

                        changes.append({
                            "Field": label,
                            "Previous": display_value(
                                key, old_value
                            ),
                            "Updated": display_value(
                                key, new_value
                            )
                        })

                if changes:

                    st.dataframe(
                        pd.DataFrame(changes),
                        hide_index=True,
                        width="stretch"
                    )

                else:

                    st.info(
                        "No displayed field differences."
                    )

            else:

                st.info(
                    "Initial approved product specification."
                )

            with st.expander("Complete specification record"):

                st.json(current)


# ==================================================
# 5. MAIN PRODUCT MASTER PAGE
# ==================================================

def product_management_page(
    api_request,
    hero,
    format_date
):

    hero(
        "Product Master",
        "Manage approved product specifications "
        "and trace every specification revision."
    )

    products = api_request(
        "GET",
        "/products"
    )

    if products is None:
        return

    user = st.session_state.user

    is_admin = user["role"] == "PRODUCT_ADMIN"

    original_products = [
        p for p in products
        if not p["product_code"].startswith("TEST_")
    ]

    test_products = [
        p for p in products
        if p["product_code"].startswith("TEST_")
    ]

    left, right = st.columns(2)

    left.metric(
        "Products",
        len(original_products)
    )

    right.metric(
        "Products With Specification Revisions",
        sum(
            p["specification_version"] > 1
            for p in original_products
        )
    )

    if is_admin:

        st.info(
            "Product Administrator access — "
            "registration and specification editing enabled."
        )

        modes = [
            "Browse Products",
            "Register Product",
            "Edit Specifications",
            "Specification History"
        ]

    else:

        st.caption(
            "Read-only access to approved specifications."
        )

        modes = [
            "Browse Products",
            "Specification History"
        ]

    mode = st.radio(
        "Product Management",
        modes,
        horizontal=True,
        key="product_management_mode"
    )

    st.divider()

    if mode == "Register Product":

        register_product_form(api_request)

        return

    show_test = False

    if test_products:

        show_test = st.checkbox(
            "Include synthetic integration test products",
            value=False
        )

    visible_products = (
        products if show_test else original_products
    )

    if not visible_products:

        st.info("No products available.")

        return

    if mode == "Browse Products":

        search = st.text_input(
            "Search products",
            placeholder="Search by product name or code"
        ).strip().lower()

        visible_products = [
            p for p in visible_products
            if search in (
                p["product_code"] + " " + p["product_name"]
            ).lower()
        ]

        if not visible_products:

            st.info("No matching products found.")

            return

        table = [
            {
                "Code": p["product_code"],
                "Product": p["product_name"],
                "Net Quantity": p["net_quantity"],
                "MRP (₹)": p["mrp_inr"],
                "Specification Version": p[
                    "specification_version"
                ]
            }
            for p in visible_products
        ]

        st.dataframe(
            pd.DataFrame(table),
            hide_index=True,
            width="stretch"
        )

    product_map = {
        p["product_code"]: p
        for p in visible_products
    }

    selected = st.selectbox(
        "Select Product",
        list(product_map),
        format_func=lambda code: (
            f"{code} — "
            f"{product_map[code]['product_name']}"
        ),
        key=f"product_selection_{mode}"
    )

    product = product_map[selected]

    st.divider()

    if mode == "Browse Products":

        display_specification(product)

    elif mode == "Edit Specifications" and is_admin:

        edit_product_form(
            product,
            api_request
        )

    elif mode == "Specification History":

        display_product_history(
            selected,
            api_request,
            format_date
        )
