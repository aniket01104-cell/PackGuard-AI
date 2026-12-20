
import os
import html
import base64
from pathlib import Path
from datetime import datetime, timezone
from io import BytesIO

import requests
import pandas as pd
import streamlit as st

from PIL import Image, ImageOps
from dotenv import load_dotenv
from product_management import product_management_page


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

st.set_page_config(
    page_title="PackGuard AI | Pilgrim Assessment",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

CSS_FILE = ROOT / "frontend" / "styles.css"

if CSS_FILE.exists():
    st.markdown(
        f"<style>{CSS_FILE.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True
    )

REVIEW_ROLES = [
    "DESIGN_LEAD",
    "BRAND_MANAGER",
    "REGULATORY",
    "QUALITY",
    "PRINT_VENDOR"
]

ROLE_NAMES = {
    "DESIGNER": "Artwork Designer",
    "PRODUCT_ADMIN": "Product Administrator",
    "DESIGN_LEAD": "Design Lead",
    "BRAND_MANAGER": "Brand Manager",
    "REGULATORY": "Regulatory Reviewer",
    "QUALITY": "Quality Reviewer",
    "PRINT_VENDOR": "Print Vendor"
}

STATUS_NAMES = {
    "PENDING_CHECK": "Pending AI Check",
    "CHECK_FAILED": "Check Failed",
    "UNDER_REVIEW": "Under Review",
    "REJECTED": "Rejected",
    "READY_FOR_PRINT": "Ready for Print",
    "SUPERSEDED": "Superseded"
}

ROLE_RESPONSIBILITIES = {
    "DESIGN_LEAD": (
        "Inspect design, layout, spelling, readability "
        "and AI compliance findings."
    ),
    "BRAND_MANAGER": (
        "Verify branding, product positioning "
        "and marketing claims."
    ),
    "REGULATORY": (
        "Verify mandatory declarations, prohibited "
        "claims and regulatory compliance."
    ),
    "QUALITY": (
        "Verify ingredients, product specifications "
        "and packaging accuracy."
    ),
    "PRINT_VENDOR": (
        "Inspect final artwork and confirm "
        "production and print readiness."
    )
}


# ==================================================
# 2. SESSION STATE AND API COMMUNICATION
# ==================================================

if "token" not in st.session_state:
    st.session_state.token = None

if "user" not in st.session_state:
    st.session_state.user = None


def api_request(method, endpoint, raw=False, **kwargs):

    headers = {}

    if st.session_state.token:
        headers["Authorization"] = (
            f"Bearer {st.session_state.token}"
        )

    try:
        response = requests.request(
            method,
            API_URL + endpoint,
            headers=headers,
            timeout=120,
            **kwargs
        )

    except requests.Timeout:
        st.error(
            "The server is taking longer than expected. "
            "Refresh the artwork status before retrying."
        )
        return None

    except requests.RequestException:
        st.error(
            "Unable to connect to the PackGuard AI server."
        )
        return None

    if response.status_code == 401:
        if endpoint != "/auth/login":
            st.session_state.clear()
            st.rerun()

    if not response.ok:

        try:
            detail = response.json().get(
                "detail", "Request failed"
            )
        except ValueError:
            detail = "Unexpected server response"

        st.error(str(detail))
        return None

    if raw:
        return response.content

    return response.json()


def logout():

    st.session_state.clear()
    st.rerun()


def navigate(page):

    st.session_state.page = page


# ==================================================
# 3. REUSABLE UI COMPONENTS
# ==================================================

def safe(value):

    return html.escape(
        str(value if value is not None else "")
    )


def render_html(content):

    content = "".join(
        line.strip()
        for line in content.splitlines()
    )

    st.markdown(
        content,
        unsafe_allow_html=True
    )


def role_name(role):

    return ROLE_NAMES.get(role, role or "—")


def status_name(status):

    return STATUS_NAMES.get(
        status, status or "Not Uploaded"
    )


def format_date(value):

    if not value:
        return "—"

    try:
        date = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.astimezone(timezone.utc).strftime(
            "%d %b %Y, %H:%M"
        ) + " UTC"

    except ValueError:
        return value


def format_duration(seconds):

    if seconds is None:
        return "—"

    hours, remainder = divmod(int(seconds), 3600)
    minutes, seconds = divmod(remainder, 60)

    if hours:
        return f"{hours}h {minutes}m {seconds}s"

    if minutes:
        return f"{minutes}m {seconds}s"

    return f"{seconds}s"


@st.cache_data(show_spinner=False)
def asset_uri(name):

    path = ROOT / "frontend" / "assets" / name

    if not path.exists():
        return ""

    image = Image.open(path).convert("RGB")

    if name == "pilgrim_logo.webp":

        mask = ImageOps.invert(
            ImageOps.grayscale(image)
        )

        mask = mask.point(
            lambda x: 0 if x < 25 else x
        )

        logo = Image.new(
            "RGBA", image.size, "#F6DCA1"
        )

        logo.putalpha(mask)

        bounds = mask.getbbox()

        image = logo.crop(bounds) if bounds else logo

    elif name == "botanical_pattern.webp":

        image = image.convert("RGBA")

        image.putdata([
            (
                r, g, b,
                0 if min(r, g, b) > 225
                else 255 - min(r, g, b)
            )
            for r, g, b, a in image.getdata()
        ])

    else:

        image = image.convert("RGBA")

        image.putdata([
            (
                r, g, b,
                0 if min(r, g, b) > 242 else 255
            )
            for r, g, b, a in image.getdata()
        ])

    image.thumbnail((1400, 1000))

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    return (
        "data:image/png;base64,"
        + base64.b64encode(
            buffer.getvalue()
        ).decode()
    )


def hero(title, subtitle, dashboard=False):

    botanical = asset_uri("botanical_pattern.webp")

    products = (
        asset_uri("products.webp")
        if dashboard else ""
    )

    hero_class = (
        "hero-dashboard" if dashboard else ""
    )

    botanical_html = (
        f'<img class="hero-botanical" '
        f'src="{botanical}" alt="">'
        if botanical else ""
    )

    product_html = (
        f'<img class="hero-products" '
        f'src="{products}" alt="Pilgrim products">'
        if products else ""
    )

    tagline = (
        '<div class="hero-tagline">'
        'Inspect · Review · Approve · Print with Confidence'
        '</div>'
        if dashboard else ""
    )

    render_html(f"""
        <div class="hero-banner {hero_class}">
            {botanical_html}
            <div class="hero-copy">
                <div class="eyebrow">
                    PILGRIM · AI INTERN ASSESSMENT
                </div>
                <h1>{safe(title)}</h1>
                <p>{safe(subtitle)}</p>
                {tagline}
            </div>
            {product_html}
        </div>
    """)


def status_badge(status):

    classes = {
        "READY_FOR_PRINT": "status-ready",
        "UNDER_REVIEW": "status-review",
        "REJECTED": "status-rejected",
        "CHECK_FAILED": "status-rejected",
        "PENDING_CHECK": "status-pending"
    }

    css_class = classes.get(
        status, "status-neutral"
    )

    render_html(f"""
        <span class="status-pill {css_class}">
            {safe(status_name(status))}
        </span>
    """)


def footer():

    render_html("""
        <div class="pg-footer">
            <strong>PackGuard AI</strong>
            <br>Developed by Aniket Pingle
            <br>Independent assessment project for Pilgrim
            <br>AI-assisted compliance screening · Human-led approvals
        </div>
    """)


def display_image(version_id, caption=None):

    image = api_request(
        "GET",
        f"/versions/{version_id}/image",
        raw=True
    )

    if image:
        st.image(
            BytesIO(image),
            caption=caption,
            width="stretch"
        )


# FINAL_FRONTEND_UPDATE

def is_test_artwork(artwork):

    product_code = str(
        artwork.get("product_code", "")
    ).upper()

    return product_code.startswith("TEST_")


def artwork_label(artwork):

    version = artwork.get("latest_version") or {}

    if artwork.get("is_archived"):
        label = "Archived Draft"

    elif not version:
        label = "Unfinished Draft"

    else:
        label = status_name(version.get("status"))

    return (
        f"#{artwork['id']} · {artwork['title']}"
        f" — {label}"
    )


# ==================================================
# 4. LOGIN PAGE
# ==================================================

def login_page():

    left, right = st.columns([1.2, 1])

    with left:

        hero(
            "PackGuard AI",
            "Intelligent packaging compliance "
            "and artwork approval management."
        )

        st.subheader(
            "From artwork to print-ready confidence."
        )

        st.write(
            "PackGuard AI brings artwork inspection, "
            "regulatory checks and approval workflows "
            "into one connected workspace."
        )

        for title, description in [
            (
                "AI-Powered Compliance",
                "Extract packaging information and "
                "identify compliance discrepancies."
            ),
            (
                "Controlled Version Management",
                "Track revisions and preserve approval history."
            ),
            (
                "Accountable Human Approvals",
                "Five sequential review stages with audit records."
            )
        ]:

            render_html(f"""
                <div class="pg-card">
                    <div class="pg-card-title">
                        {safe(title)}
                    </div>
                    {safe(description)}
                </div>
            """)

    with right:

        render_html("""
            <div class="brand-name">PILGRIM</div>
            <div class="brand-subtitle">
                AI Intern Hiring Assessment
            </div>
        """)

        st.subheader("Sign in to your workspace")

        with st.form("login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password", type="password"
            )

            submitted = st.form_submit_button(
                "Sign In",
                type="primary",
                width="stretch"
            )

        if submitted:

            if not username or not password:
                st.warning("Enter your username and password.")

            else:

                with st.spinner("Signing in..."):

                    result = api_request(
                        "POST",
                        "/auth/login",
                        json={
                            "username": username,
                            "password": password
                        }
                    )

                if result:

                    st.session_state.token = result["access_token"]
                    st.session_state.user = result["user"]
                    st.session_state.page = "Dashboard"

                    st.rerun()

        with st.expander("Available demo accounts"):

            for username, role in [
                ("designer", "Artwork Designer"),
                ("design_lead", "Design Lead"),
                ("brand_manager", "Brand Manager"),
                ("regulatory", "Regulatory Reviewer"),
                ("quality", "Quality Reviewer"),
                ("print_vendor", "Print Vendor"),
                ("product_admin", "Product Administrator")
            ]:

                st.write(f"`{username}` — {role}")

            st.caption(
                "Use the demo password supplied "
                "with the assessment documentation."
            )

    footer()


# ==================================================
# 5. DASHBOARD
# ==================================================

def dashboard_page():

    hero(
        "PackGuard AI",
        "AI-Powered Artwork Compliance & Approval Management",
        dashboard=True
    )

    data = api_request("GET", "/dashboard")
    artworks = api_request("GET", "/artworks")

    if data is None or artworks is None:
        return

    counts = data["status_counts"]

    metrics = [
        ("Total Artworks", data["total_artworks"], "◇", "plum"),
        ("Total Versions", data["total_versions"], "▤", "plum"),
        ("Under Review", data["under_review"], "◷", "gold"),
        ("Ready for Print", data["ready_for_print"], "✓", "green"),
        ("Rejected", counts.get("REJECTED", 0), "!", "rose")
    ]

    cards = ""

    for label, value, icon, color in metrics:

        cards += (
            f'<div class="kpi {color}">'
            f'<span class="kpi-icon">{icon}</span>'
            f'<div>{label}<strong>{value}</strong>'
            f'</div></div>'
        )

    render_html(
        f'<div class="kpi-grid">{cards}</div>'
    )

    st.caption(
        "Version counts include historical versions."
    )

    user = st.session_state.user

    if user["role"] == "DESIGNER":

        pending = [
            a for a in artworks
            if a["created_by"] == user["id"]
            and (a.get("latest_version") or {}).get("status")
            in ("PENDING_CHECK", "CHECK_FAILED")
        ]

        if pending:

            st.warning(
                f"{len(pending)} artwork(s) require "
                "an AI compliance check or retry."
            )

            st.button(
                "Open Pending Artworks",
                on_click=navigate,
                args=("Artworks",)
            )

    elif user["role"] in REVIEW_ROLES and data["my_pending_reviews"]:

        st.info(
            f"You have {data['my_pending_reviews']} "
            "artwork(s) awaiting your review."
        )

        st.button(
            "Open My Review Queue",
            on_click=navigate,
            args=("My Reviews",)
        )

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Version Status Overview")

            palette = {
                "READY_FOR_PRINT": "#559447",
                "REJECTED": "#C76C87",
                "UNDER_REVIEW": "#C99A46",
                "PENDING_CHECK": "#B8A0AE",
                "CHECK_FAILED": "#9E394C",
                "SUPERSEDED": "#817487"
            }

            total = sum(counts.values())
            offset = 0
            segments = []
            rows = []

            for status, color in palette.items():

                n = counts.get(status, 0)

                pct = n / total * 100 if total else 0

                if n:
                    segments.append(
                        f"{color} {offset}% {offset + pct}%"
                    )

                offset += pct

                rows.append(
                    f'<div class="legend-row">'
                    f'<i style="background:{color}"></i>'
                    f'<span>{status_name(status)}</span>'
                    f'<b>{n}</b><small>{pct:.0f}%</small>'
                    f'</div>'
                )

            gradient = (
                "conic-gradient(" + ",".join(segments) + ")"
                if segments else "#E7DBD5"
            )

            render_html(f"""
                <div class="donut-layout">
                    <div class="donut" style="background:{gradient}">
                        <div>
                            <strong>{total}</strong>
                            <span>Versions</span>
                        </div>
                    </div>
                    <div class="legend">
                        {"".join(rows)}
                    </div>
                </div>
            """)

    with right:

        with st.container(border=True):

            st.subheader("Approval Pipeline")

            available = {
                a["id"]: a
                for a in artworks
                if a.get("latest_version")
            }

            if available:

                selected = st.selectbox(
                    "Current artwork",
                    list(available),
                    format_func=lambda aid: artwork_label(
                        available[aid]
                    ),
                    key="pipeline_artwork"
                )

                version = available[selected]["latest_version"]

                reviews = api_request(
                    "GET",
                    f"/versions/{version['id']}/reviews"
                )

                if reviews is not None:

                    decisions = {
                        r["stage"]: r["decision"]
                        for r in reviews
                    }

                    steps = []

                    for i, role in enumerate(REVIEW_ROLES):

                        decision = decisions.get(i)

                        if decision == "APPROVE":
                            state, icon, label = "done", "✓", "Approved"

                        elif decision == "REJECT":
                            state, icon, label = "failed", "×", "Rejected"

                        elif version.get("next_reviewer") == role:
                            state, icon, label = "waiting", "◷", "Awaiting"

                        else:
                            state, icon, label = "idle", str(i + 1), "Pending"

                        steps.append(
                            f'<div class="pipeline-step {state}">'
                            f'<i>{icon}</i>'
                            f'<b>{safe(role_name(role))}</b>'
                            f'<small>{label}</small></div>'
                        )

                    render_html(
                        '<div class="pipeline">'
                        + "".join(steps)
                        + '</div>'
                    )

                    status_badge(version["status"])

            else:
                st.info("Upload artwork to begin the approval pipeline.")

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Recent Artwork Activity")

            if not artworks:
                st.info("No artworks yet.")

            for artwork in sorted(
                artworks,
                key=lambda a: a["id"],
                reverse=True
            )[:3]:

                version = artwork.get("latest_version") or {}

                thumb, info = st.columns([1, 3])

                with thumb:

                    if version.get("id"):
                        display_image(version["id"])

                with info:

                    st.markdown(f"**{safe(artwork['title'])}**")

                    st.caption(
                        f"Product: {artwork['product_code']} · "
                        f"Version: {version.get('version_number', '—')}"
                    )

                    status_badge(version.get("status"))

    with right:

        with st.container(border=True):

            st.subheader("Quick Actions")

            if user["role"] == "DESIGNER":

                st.button(
                    "＋ Upload Artwork",
                    width="stretch",
                    type="primary",
                    on_click=navigate,
                    args=("New Artwork",)
                )

            elif user["role"] == "PRODUCT_ADMIN":

                st.button(
                    "Manage Product Specifications",
                    width="stretch",
                    type="primary",
                    on_click=navigate,
                    args=("Product Master",)
                )

            else:

                st.button(
                    f"My Reviews ({data['my_pending_reviews']})",
                    width="stretch",
                    type="primary",
                    on_click=navigate,
                    args=("My Reviews",)
                )

            st.button(
                "⌕ Inspect Artworks",
                width="stretch",
                on_click=navigate,
                args=("Artworks",)
            )

            st.button(
                "View Audit History",
                width="stretch",
                on_click=navigate,
                args=("Audit History",)
            )

            checked = {
                a["id"]: a
                for a in artworks
                if (a.get("latest_version") or {}).get(
                    "finding_count"
                ) is not None
            }

            if checked:

                selected = st.selectbox(
                    "Compliance Report",
                    list(checked),
                    format_func=lambda aid: artwork_label(checked[aid]),
                    key="quick_report"
                )

                vid = checked[selected]["latest_version"]["id"]

                if st.button("Prepare Report", width="stretch"):

                    report = api_request(
                        "GET",
                        f"/versions/{vid}/report",
                        raw=True
                    )

                    if report:
                        st.session_state.prepared_report = (vid, report)

                prepared = st.session_state.get("prepared_report")

                if prepared and prepared[0] == vid:

                    st.download_button(
                        "Download CSV",
                        prepared[1],
                        file_name=f"compliance_version_{vid}.csv",
                        mime="text/csv"
                    )


# ==================================================
# 6. AI CHECK AND IMAGE UPLOAD
# ==================================================

def run_ai_check(version_id):

    with st.status(
        "Running AI compliance inspection...",
        expanded=True
    ) as progress:

        st.write(
            "Sending the packaging image to the "
            "AI vision and compliance engine."
        )

        st.caption(
            "The engine extracts printed declarations, "
            "compares approved product specifications "
            "and checks packaging rules and marketing claims."
        )

        result = api_request(
            "POST",
            f"/versions/{version_id}/check"
        )

        if result:

            findings = result.get("compliance_findings") or []

            st.write(
                f"Inspection completed: "
                f"{len(findings)} finding(s)."
            )

            st.write(
                "Artwork assigned to the Design Lead "
                "for human review."
            )

            progress.update(
                label="AI inspection completed",
                state="complete",
                expanded=False
            )

        else:

            progress.update(
                label="Check not confirmed — refresh status or retry",
                state="error",
                expanded=True
            )

    return result


def upload_image(artwork_id, key):

    uploaded_file = st.file_uploader(
        "Upload packaging artwork",
        type=["png", "jpg", "jpeg"],
        key=f"upload_{key}"
    )

    if uploaded_file is None:
        return

    st.image(
        uploaded_file,
        caption="Artwork preview",
        width=500
    )

    if st.button(
        "Upload & Run AI Check",
        type="primary",
        key=f"submit_upload_{key}"
    ):

        with st.spinner("Saving artwork version..."):

            result = api_request(
                "POST",
                f"/artworks/{artwork_id}/versions",
                files={
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type
                    )
                }
            )

        if not result:
            return

        version_id = result["id"]

        st.session_state.new_artwork_id = None
        st.session_state.open_artwork_id = artwork_id

        st.success(
            f"Version {result['version_number']} saved."
        )

        checked = run_ai_check(version_id)

        if checked:

            count = len(
                checked.get("compliance_findings") or []
            )

            st.session_state.flash_message = (
                f"Artwork uploaded and checked. "
                f"{count} AI finding(s). "
                "Sent to the Design Lead for review."
            )

        else:

            st.session_state.flash_warning = (
                "Artwork was saved successfully, but the AI "
                "check was not confirmed. Open the artwork "
                "to refresh its status or retry."
            )

        st.session_state.page = "Artworks"

        st.rerun()


# ==================================================
# 7. NEW ARTWORK AND DRAFT RECOVERY
# ==================================================



def delete_draft_controls(artwork_id, location):

    with st.expander("Delete Unfinished Draft"):

        st.warning(
            "This draft will be removed from active artworks. "
            "Its audit history will remain preserved."
        )

        confirmed = st.checkbox(
            "Confirm draft deletion",
            key=f"delete_confirm_{location}_{artwork_id}"
        )

        if st.button(
            "Delete Draft",
            disabled=not confirmed,
            key=f"delete_draft_{location}_{artwork_id}"
        ):

            result = api_request(
                "DELETE",
                f"/artworks/{artwork_id}"
            )

            if result:

                st.session_state.new_artwork_id = None
                st.session_state.pop("open_artwork_id", None)

                st.session_state.flash_message = (
                    "Unfinished draft removed. "
                    "Audit history preserved."
                )

                st.rerun()


def new_artwork_page():

    hero(
        "Create New Artwork",
        "Upload packaging, run AI inspection "
        "and begin human approvals."
    )

    products = api_request("GET", "/products")
    artworks = api_request("GET", "/artworks")

    if not products or artworks is None:
        return

    user = st.session_state.user

    product_map = {
        product["product_code"]: product
        for product in products
    }

    drafts = {
        a["id"]: a
        for a in artworks
        if a["created_by"] == user["id"]
        and not a.get("latest_version")
    }

    existing_id = st.session_state.get("new_artwork_id")

    if existing_id not in drafts:

        st.session_state.new_artwork_id = None
        existing_id = None

    if existing_id:

        st.success(
            f"Artwork #{existing_id} registered: "
            f"{drafts[existing_id]['title']}"
        )

        upload_image(existing_id, f"new_{existing_id}")
        delete_draft_controls(existing_id, "new")

        if st.button("Back to Artwork Registration"):

            st.session_state.new_artwork_id = None
            st.rerun()

        return

    if drafts:

        with st.container(border=True):

            st.subheader("Resume Unfinished Artwork")

            st.caption(
                "These artworks have been registered "
                "but do not yet contain an uploaded image."
            )

            draft_id = st.selectbox(
                "Select unfinished artwork",
                list(drafts),
                format_func=lambda aid: artwork_label(drafts[aid])
            )

            if st.button("Resume Draft", type="primary"):

                st.session_state.new_artwork_id = draft_id
                st.rerun()

    st.subheader("Register New Artwork")

    with st.form("create_artwork_form"):

        product_code = st.selectbox(
            "Product",
            list(product_map),
            format_func=lambda code: (
                f"{code} — {product_map[code]['product_name']}"
            )
        )

        title = st.text_input(
            "Artwork title",
            placeholder="e.g. Rosemary Hair Oil — New Packaging"
        )

        submitted = st.form_submit_button(
            "Register Artwork",
            type="primary"
        )

    if submitted:

        if not title.strip():
            st.warning("Please enter an artwork title.")
            return

        matching_draft = next(
            (
                a for a in drafts.values()
                if a["product_code"] == product_code
                and a["title"].strip().casefold()
                == title.strip().casefold()
            ),
            None
        )

        if matching_draft:

            st.session_state.new_artwork_id = matching_draft["id"]
            st.rerun()

        result = api_request(
            "POST",
            "/artworks",
            json={
                "product_code": product_code,
                "title": title
            }
        )

        if result:

            st.session_state.new_artwork_id = result["id"]
            st.rerun()


# ==================================================
# 8. COMPLIANCE INSPECTOR
# ==================================================



def specification_panel(version):

    snapshot = version.get("product_snapshot")
    current = version.get("current_product")

    if version.get("specification_outdated"):

        st.error(
            "OUTDATED PRODUCT SPECIFICATION — "
            "This artwork must not be treated as approved "
            "against the current product specifications. "
            "A revised artwork and new approvals are required."
        )

    if not snapshot:

        st.info(
            "No historical specification snapshot is available "
            "for this legacy artwork version."
        )

        return

    st.caption(
        f"Checked against specification version "
        f"{snapshot.get('specification_version', 'Unknown')}"
    )

    with st.expander("Approved Product Specification Snapshot"):

        st.write(
            "**Product:**",
            snapshot.get("product_name")
        )

        left, right = st.columns(2)

        left.metric(
            "Approved MRP",
            f"₹{float(snapshot['mrp_inr']):,.2f}"
        )

        right.metric(
            "Approved Quantity",
            snapshot.get("net_quantity")
        )

        st.markdown("**Approved Ingredients — Required Order**")

        for number, ingredient in enumerate(
            snapshot.get("ingredients", []), 1
        ):

            st.write(f"{number}. {ingredient}")

        st.markdown("**Approved Marketing Claims**")

        for claim in snapshot.get("approved_claims", []):

            st.write(f"• {claim}")

        st.caption(
            "This snapshot preserves the approved product "
            "specifications captured at artwork upload."
        )

    if current and version.get("specification_outdated"):

        with st.expander("Compare With Current Specification"):

            rows = []

            for key, label in [
                ("product_name", "Product Name"),
                ("variant", "Variant"),
                ("mrp_inr", "MRP"),
                ("net_quantity", "Net Quantity"),
                ("ingredients", "Ingredients"),
                ("approved_claims", "Marketing Claims")
            ]:

                previous = snapshot.get(key)
                updated = current.get(key)

                if previous != updated:

                    rows.append({
                        "Field": label,
                        "Artwork Specification": str(previous),
                        "Current Specification": str(updated)
                    })

            if rows:

                st.dataframe(
                    pd.DataFrame(rows),
                    hide_index=True,
                    width="stretch"
                )


def compliance_panel(version):

    specification_panel(version)

    findings = version.get("compliance_findings")

    if findings is None:

        if version["status"] == "CHECK_FAILED":

            st.error(
                "The AI compliance check failed. "
                "The artwork uploader can retry it."
            )

        else:

            st.info(
                "The AI compliance check has not been completed. "
                "Human reviews begin after the check succeeds."
            )

        return

    st.caption(
        "AI-assisted screening · Human verification required"
    )

    if not findings:

        st.success(
            "No compliance findings detected. "
            "All five human approvals are still required."
        )

    else:

        st.warning(
            f"{len(findings)} compliance finding(s) detected. "
            "These findings do not automatically reject the artwork."
        )

        for finding in findings:

            error_type = finding["error_type"].replace(
                "_", " "
            ).title()

            render_html(f"""
                <div class="finding-card">
                    <div class="rule-label">
                        Rule {safe(finding['rule'])}
                    </div>
                    <strong>{safe(error_type)}</strong>
                    <p>{safe(finding['detail'])}</p>
                </div>
            """)

    report = api_request(
        "GET",
        f"/versions/{version['id']}/report",
        raw=True
    )

    if report:

        st.download_button(
            "Download Compliance Report",
            data=report,
            file_name=f"compliance_version_{version['id']}.csv",
            mime="text/csv",
            key=f"report_{version['id']}"
        )

    with st.expander("AI-extracted packaging information"):

        extracted = version.get("extracted_data") or {}

        fields = [
            ("product_name", "Product name"),
            ("product_variant", "Variant"),
            ("net_quantity", "Net quantity"),
            ("mrp", "MRP"),
            ("batch_number", "Batch number"),
            ("manufacturing_date", "Manufacturing date"),
            ("expiry_date", "Expiry date"),
            ("manufacturer_name_and_address", "Manufacturer"),
            ("manufacturing_licence_number", "Licence number"),
            ("customer_care_email", "Customer care email"),
            ("customer_care_phone", "Customer care phone"),
            ("directions_for_use", "Directions"),
            ("cautions", "Cautions")
        ]

        for key, label in fields:

            value = extracted.get(key)

            st.write(
                f"**{label}:** "
                f"{value if value is not None else 'Not detected'}"
            )

        st.markdown("**Extracted ingredients**")

        for ingredient in extracted.get("ingredients") or []:
            st.write(f"• {ingredient}")

        st.markdown("**Extracted marketing claims**")

        for claim in extracted.get("marketing_claims") or []:
            st.write(f"• {claim}")

        st.caption(
            "Extracted information may contain AI reading errors. "
            "Verify against the original packaging."
        )

    with st.expander("Raw AI extraction — JSON"):

        st.json(version.get("extracted_data") or {})


# ==================================================
# 9. APPROVAL TIMELINE AND REVIEW DECISIONS
# ==================================================

def approval_timeline(version):

    reviews = api_request(
        "GET",
        f"/versions/{version['id']}/reviews"
    )

    if reviews is None:
        return

    review_map = {
        review["stage"]: review
        for review in reviews
    }

    for stage, role in enumerate(REVIEW_ROLES):

        review = review_map.get(stage)

        if review:

            approved = review["decision"] == "APPROVE"

            css_class = (
                "timeline-approved"
                if approved else "timeline-rejected"
            )

            decision = "Approved" if approved else "Rejected"

            render_html(f"""
                <div class="timeline-item {css_class}">
                    <strong>
                        {stage + 1}. {safe(role_name(role))}
                        — {decision}
                    </strong>
                    <p>
                        Reviewer: {safe(review['reviewer_name'])}
                        <br>{safe(format_date(review['decided_at']))}
                        <br>Time taken:
                        {safe(format_duration(review['duration_seconds']))}
                    </p>
                    <p>
                        Comment: {safe(review['comment'] or '—')}
                    </p>
                </div>
            """)

        else:

            if (
                version["status"] == "UNDER_REVIEW"
                and version["current_stage"] == stage
            ):
                label = "Awaiting Review"

            elif version["status"] == "REJECTED":
                label = "Not Reached — Version Rejected"

            else:
                label = "Not Started"

            render_html(f"""
                <div class="timeline-item timeline-pending">
                    <strong>
                        {stage + 1}. {safe(role_name(role))}
                    </strong>
                    <p>{label}</p>
                </div>
            """)


def previous_reviewer_decisions(version):

    st.subheader("Previous Reviewer Decisions")

    reviews = api_request(
        "GET",
        f"/versions/{version['id']}/reviews"
    )

    if reviews is None:
        return

    completed = [
        review for review in reviews
        if review["stage"] < version["current_stage"]
    ]

    if not completed:

        st.info(
            "No previous reviewer decisions. "
            "You are the first reviewer for this version."
        )

        return

    for review in sorted(
        completed,
        key=lambda item: item["stage"]
    ):

        approved = review["decision"] == "APPROVE"

        css_class = (
            "timeline-approved"
            if approved else "timeline-rejected"
        )

        decision = "Approved" if approved else "Rejected"

        render_html(f"""
            <div class="timeline-item {css_class}">
                <strong>
                    {safe(role_name(review['reviewer_role']))}
                    — {decision}
                </strong>
                <p>
                    Reviewer: {safe(review['reviewer_name'])}
                    <br>
                    Date: {safe(format_date(review['decided_at']))}
                    <br>
                    Time taken:
                    {safe(format_duration(review['duration_seconds']))}
                </p>
                <p>
                    Comments: {safe(review['comment'] or '—')}
                </p>
            </div>
        """)


def can_review(version):

    user = st.session_state.user

    return (
        version["status"] == "UNDER_REVIEW"
        and version.get("next_reviewer") == user["role"]
        and version["uploaded_by"] != user["id"]
    )


def review_controls(version):

    if not can_review(version):
        return

    user = st.session_state.user

    findings = version.get("compliance_findings") or []

    with st.container(border=True):

        st.subheader("Your Review Decision")

        if version.get("specification_outdated"):
            st.error(
                "The product specification has changed. "
                "Reject this version and request a revision."
            )

        st.caption(
            ROLE_RESPONSIBILITIES.get(user["role"], "")
        )

        if findings:

            st.warning(
                f"AI detected {len(findings)} issue(s). "
                "You may approve if you have manually verified "
                "the artwork and can justify your decision."
            )

            st.caption(
                "Approval does not remove AI findings. "
                "They remain visible to all subsequent reviewers."
            )

        else:

            st.info(
                "AI detected no issues. "
                "Manual inspection is still required."
            )

        with st.form(f"review_form_{version['id']}"):

            decision = st.radio(
                "Decision",
                (["REJECT"] if version.get("specification_outdated")
                 else ["APPROVE", "REJECT"]),
                index=None,
                format_func=lambda value: (
                    "Approve & Forward"
                    if value == "APPROVE"
                    else "Reject & Request Revision"
                )
            )

            comment = st.text_area(
                "Review justification / comments",
                max_chars=2000,
                help=(
                    "Mandatory for rejection or approval "
                    "of artwork containing AI findings."
                )
            )

            confirmed = st.checkbox(
                "I have inspected the artwork and reviewed "
                "the available compliance findings."
            )

            submitted = st.form_submit_button(
                "Submit Review Decision",
                type="primary",
                width="stretch"
            )

        if submitted:

            if decision is None:
                st.warning("Select a review decision.")
                return

            if not confirmed:
                st.warning("Confirm that you inspected the artwork.")
                return

            if (
                decision == "REJECT" or findings
            ) and not comment.strip():

                st.warning("A review justification is required.")
                return

            with st.spinner("Recording review decision..."):

                result = api_request(
                    "POST",
                    f"/versions/{version['id']}/review",
                    json={
                        "decision": decision,
                        "comment": comment
                    }
                )

            if result:

                if result["status"] == "REJECTED":

                    message = (
                        "Artwork rejected and returned "
                        "to the designer for revision."
                    )

                elif result["status"] == "READY_FOR_PRINT":

                    message = (
                        "All five approvals completed. "
                        "Artwork is now Ready for Print."
                    )

                else:

                    message = (
                        "Artwork approved and forwarded to "
                        + role_name(result.get("next_reviewer"))
                        + "."
                    )

                st.session_state.flash_message = message

                st.rerun()


# ==================================================
# 10. VERSION COMPARISON
# ==================================================

def version_comparison(versions):

    if len(versions) < 2:

        st.info(
            "Upload a revised version to enable comparison."
        )

        return

    version_map = {
        version["id"]: version
        for version in versions
    }

    ids = list(version_map)

    artwork_id = versions[0]["artwork_id"]

    left, right = st.columns(2)

    with left:

        first = st.selectbox(
            "Original version",
            ids,
            index=len(ids) - 1,
            format_func=lambda vid: (
                f"Version {version_map[vid]['version_number']}"
            ),
            key=f"compare_original_{artwork_id}"
        )

    with right:

        second = st.selectbox(
            "Comparison version",
            ids,
            index=0,
            format_func=lambda vid: (
                f"Version {version_map[vid]['version_number']}"
            ),
            key=f"compare_revised_{artwork_id}"
        )

    if first == second:
        st.info("Select two different versions.")
        return

    for column, version_id in [
        (left, first),
        (right, second)
    ]:

        with column:

            version = version_map[version_id]

            status_badge(version["status"])

            display_image(
                version_id,
                version["filename"]
            )

            count = version["finding_count"]

            st.metric(
                "Compliance findings",
                count if count is not None else "Not checked"
            )

            details = api_request(
                "GET",
                f"/versions/{version_id}"
            )

            if details:

                findings = details.get("compliance_findings")

                if findings is None:
                    st.info("AI check not completed.")

                elif not findings:
                    st.success("No compliance findings.")

                else:

                    for finding in findings:

                        st.write(
                            f"**Rule {finding['rule']} — "
                            f"{finding['error_type']}**"
                        )

                        st.write(finding["detail"])

    first_count = version_map[first]["finding_count"]
    second_count = version_map[second]["finding_count"]

    if first_count is not None and second_count is not None:

        difference = first_count - second_count

        if difference > 0:

            st.success(
                f"{difference} fewer compliance findings "
                "in the comparison version."
            )

        elif difference < 0:

            st.warning(
                f"{abs(difference)} additional findings "
                "in the comparison version."
            )

        else:

            st.info(
                "Both versions have the same number of findings."
            )


# ==================================================
# 11. ARTWORK WORKSPACE
# ==================================================

def artwork_workspace(artwork_id, review_mode=False):

    artwork = api_request(
        "GET",
        f"/artworks/{artwork_id}"
    )

    if artwork is None:
        return

    st.subheader(artwork["title"])

    st.caption(
        f"Artwork #{artwork['id']} · "
        f"Product {artwork['product_code']}"
    )

    versions = artwork["versions"]
    user = st.session_state.user

    if review_mode:

        if not versions:
            st.info("No version available for review.")
            return

        version = api_request(
            "GET",
            f"/versions/{versions[0]['id']}"
        )

        if not version:
            return

        if not can_review(version):
            st.info("This artwork is no longer assigned to you.")
            return

        status_badge(version["status"])

        st.caption(
            f"Version {version['version_number']} · "
            f"Assigned to {role_name(user['role'])}"
        )

        left, right = st.columns([1.5, 1])

        with left:

            st.subheader("Artwork Preview")

            display_image(
                version["id"],
                version["filename"]
            )

        with right:

            st.subheader("Compliance Results")

            compliance_panel(version)

        st.divider()

        previous_reviewer_decisions(version)

        st.divider()

        review_controls(version)

        return

    is_owner = (
        user["role"] == "DESIGNER"
        and artwork["created_by"] == user["id"]
    )

    if not versions:

        st.info("Registered draft — no image uploaded yet.")

        if is_owner:

            upload_image(
                artwork_id,
                f"first_{artwork_id}"
            )
            delete_draft_controls(artwork_id, "workspace")

        return

    version_map = {
        version["id"]: version
        for version in versions
    }

    version_id = st.selectbox(
        "Select artwork version",
        list(version_map),
        format_func=lambda vid: (
            f"Version {version_map[vid]['version_number']}"
            f" — {status_name(version_map[vid]['status'])}"
        ),
        key=f"version_select_{artwork_id}"
    )

    version = api_request(
        "GET",
        f"/versions/{version_id}"
    )

    if version is None:
        return

    status_badge(version["status"])

    st.caption(
        f"Uploaded: {format_date(version['uploaded_at'])}"
    )

    if version.get("next_reviewer"):

        st.write(
            "**Awaiting:** "
            + role_name(version["next_reviewer"])
        )

    if version["status"] in (
        "PENDING_CHECK",
        "CHECK_FAILED"
    ):

        if is_owner and version["uploaded_by"] == user["id"]:

            label = (
                "Retry AI Compliance Check"
                if version["status"] == "CHECK_FAILED"
                else "Run AI Compliance Check"
            )

            st.warning(
                "This version has not entered the human review queue."
            )

            if st.button(
                label,
                type="primary",
                key=f"check_{version_id}"
            ):

                result = run_ai_check(version_id)

                if result:

                    st.session_state.flash_message = (
                        "AI check completed. "
                        "Sent to the Design Lead."
                    )

                    st.rerun()

        else:

            st.info(
                "Waiting for the artwork uploader to "
                "complete the AI compliance check."
            )

    elif version["status"] == "REJECTED":

        st.error(
            "This version was rejected by a human reviewer. "
            "See Approval Timeline for the rejection reason."
        )

    elif version["status"] == "READY_FOR_PRINT":

        st.success(
            "All five human approval stages are complete."
        )

    if can_review(version):

        st.info(
            "This version is awaiting your review. "
            "Open My Reviews to submit a decision."
        )

        st.button(
            "Go to My Reviews",
            on_click=navigate,
            args=("My Reviews",),
            key=f"go_review_{version_id}"
        )

    tabs = [
        "Compliance Inspector",
        "Approval Timeline",
        "Version Comparison"
    ]

    if is_owner and versions[0]["status"] in (
        "REJECTED",
        "READY_FOR_PRINT"
    ):
        tabs.append("Upload Revision")

    tab_key = f"workspace_tab_{artwork_id}"

    if st.session_state.get(tab_key) not in tabs:
        st.session_state.pop(tab_key, None)

    selected_tab = st.radio(
        "Workspace section",
        tabs,
        horizontal=True,
        label_visibility="collapsed",
        key=f"workspace_tab_{artwork_id}"
    )

    if selected_tab == "Compliance Inspector":

        left, right = st.columns([1.2, 1])

        with left:

            st.subheader("Artwork Preview")

            display_image(
                version_id,
                version["filename"]
            )

        with right:

            st.subheader("AI Compliance Results")

            compliance_panel(version)

        if user["role"] in REVIEW_ROLES:

            st.caption(
                "Read-only inspection workspace. "
                "Review decisions are submitted in My Reviews."
            )

    elif selected_tab == "Approval Timeline":

        approval_timeline(version)

    elif selected_tab == "Version Comparison":

        version_comparison(versions)

    elif selected_tab == "Upload Revision":

        latest = versions[0]

        if latest["status"] not in (
            "REJECTED",
            "READY_FOR_PRINT"
        ):

            st.info(
                "The latest version must complete "
                "its current workflow before revision."
            )

        else:

            if latest["status"] == "REJECTED":

                reviews = api_request(
                    "GET",
                    f"/versions/{latest['id']}/reviews"
                )

                if reviews is not None:

                    for review in reviews:

                        if review["decision"] == "REJECT":

                            st.error(
                                f"Rejected by "
                                f"{role_name(review['reviewer_role'])}: "
                                f"{review['comment']}"
                            )

            st.info(
                "Upload the corrected packaging image. "
                "The new version will receive a fresh AI "
                "check and restart all five approval stages."
            )

            upload_image(
                artwork_id,
                f"revision_{artwork_id}_{latest['id']}"
            )


# ==================================================
# 12. ARTWORKS AND MY REVIEWS
# ==================================================

def artworks_page(only_pending=False):

    user = st.session_state.user

    prefix = "reviews" if only_pending else "all"

    if only_pending:

        hero(
            "My Reviews",
            "Your assigned artwork inspections and approval decisions."
        )

    else:

        hero(
            "Artwork Workspace",
            "Browse artwork history, compliance results and revisions."
        )

    artworks = api_request("GET", "/artworks")

    if artworks is None:
        return

    include_tests = st.checkbox(
        "Include synthetic test artworks",
        value=False,
        key=f"include_tests_{prefix}"
    )

    if not include_tests:

        artworks = [
            artwork for artwork in artworks
            if not is_test_artwork(artwork)
        ]

    if only_pending:

        artworks = [
            artwork for artwork in artworks
            if artwork.get("latest_version")
            and artwork["latest_version"]["status"] == "UNDER_REVIEW"
            and artwork["latest_version"]["next_reviewer"] == user["role"]
            and artwork["latest_version"]["uploaded_by"] != user["id"]
        ]

        left, right = st.columns(2)

        left.metric("Awaiting Your Review", len(artworks))

        right.metric(
            "Your Approval Stage",
            f"{REVIEW_ROLES.index(user['role']) + 1} of 5"
        )

        st.markdown("**Your review responsibility**")

        st.write(
            ROLE_RESPONSIBILITIES.get(user["role"], "")
        )

        if not artworks:

            st.success("Your review queue is currently empty.")

            st.caption(
                "New assignments appear here when the preceding "
                "workflow stages are completed."
            )

            st.button(
                "View All Artworks",
                on_click=navigate,
                args=("Artworks",)
            )

            return

        st.subheader("Pending Review Queue")

        search = st.text_input(
            "Search assigned artworks",
            placeholder="Search by title or product code",
            key="search_reviews"
        )

        selected_status = "All"

    else:

        left, right = st.columns([2, 1])

        with left:

            search = st.text_input(
                "Search artworks",
                placeholder="Search by title or product code",
                key="search_all"
            )

        with right:

            selected_status = st.selectbox(
                "Filter by status",
                ["All", "DRAFT"] + list(STATUS_NAMES),
                format_func=lambda status: (
                    "Unfinished Draft"
                    if status == "DRAFT"
                    else status if status == "All"
                    else status_name(status)
                ),
                key="filter_all"
            )

    filtered = []

    for artwork in artworks:

        version = artwork.get("latest_version") or {}

        search_text = (
            artwork["title"] + " " + artwork["product_code"]
        ).lower()

        if search.lower() not in search_text:
            continue

        actual_status = version.get("status", "DRAFT")

        if (
            selected_status != "All"
            and actual_status != selected_status
        ):
            continue

        filtered.append(artwork)

    st.caption(f"{len(filtered)} artwork(s) found")

    if not filtered:

        st.info("No matching artworks found.")

        return

    artwork_map = {
        artwork["id"]: artwork
        for artwork in filtered
    }

    ids = list(artwork_map)

    if only_pending:

        rows = []

        for artwork in filtered:

            version = artwork["latest_version"]

            rows.append({
                "Artwork": artwork["title"],
                "Product": artwork["product_code"],
                "Version": version["version_number"],
                "AI Findings": version.get("finding_count"),
                "Assigned Since": format_date(
                    version.get("stage_started_at")
                )
            })

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            width="stretch"
        )

    preferred = st.session_state.pop(
        "open_artwork_id", None
    )

    widget_key = f"open_artwork_{prefix}"

    if preferred in artwork_map:
        st.session_state[widget_key] = preferred

    if (
        widget_key in st.session_state
        and st.session_state[widget_key] not in ids
    ):
        del st.session_state[widget_key]

    selected = st.selectbox(
        "Select artwork to review"
        if only_pending else "Open artwork",
        ids,
        format_func=lambda aid: artwork_label(artwork_map[aid]),
        key=widget_key
    )

    st.divider()

    artwork_workspace(
        selected,
        review_mode=only_pending
    )


# ==================================================
# 13. AUDIT HISTORY
# ==================================================

def audit_page():

    hero(
        "Audit History",
        "Trace artwork activity and verify "
        "the integrity of historical events."
    )

    artworks = api_request("GET", "/artworks")

    include_archived = st.checkbox(
        "Include archived drafts",
        value=False
    )

    if include_archived and artworks is not None:

        archived = api_request(
            "GET",
            "/artworks/archived"
        )

        if archived is not None:

            artworks = artworks + archived

    if artworks is None:
        return

    include_tests = st.checkbox(
        "Include synthetic test artworks",
        value=False,
        key="audit_include_tests"
    )

    if not include_tests:

        artworks = [
            artwork for artwork in artworks
            if not is_test_artwork(artwork)
        ]

    if not artworks:

        st.info("No artwork history available.")
        return

    artwork_map = {
        artwork["id"]: artwork
        for artwork in artworks
    }

    artwork_id = st.selectbox(
        "Select artwork",
        list(artwork_map),
        format_func=lambda aid: artwork_label(artwork_map[aid]),
        key="audit_artwork"
    )

    events = api_request(
        "GET",
        f"/artworks/{artwork_id}/audit"
    )

    if events is None:
        return

    st.metric("Recorded Audit Events", len(events))

    if st.button(
        "Verify Audit Integrity",
        type="primary"
    ):

        verification = api_request(
            "GET",
            f"/artworks/{artwork_id}/audit/verify"
        )

        if verification is not None:

            valid = verification.get("valid")

            if valid is True:

                st.success(
                    "Audit hash-chain verification passed."
                )

            elif valid is False:

                st.error(
                    "Audit hash-chain verification failed."
                )

            st.json(verification)

    st.caption(
        "Hash-chain verification helps detect historical "
        "changes. It is not a guarantee against all tampering."
    )

    for event in reversed(events):

        action = event["action"].replace("_", " ").title()

        with st.expander(
            f"#{event['id']} · {action} · "
            f"{event['actor_name']}"
        ):

            st.write(
                f"**Date:** {format_date(event['created_at'])}"
            )

            st.write(
                f"**Version ID:** {event.get('version_id') or '—'}"
            )

            st.json(event.get("details") or {})

            st.caption("Event hash")

            st.code(event["event_hash"])

            st.caption("Previous hash")

            st.code(event.get("previous_hash") or "Genesis event")


# ==================================================
# 14. PRODUCT MASTER
# ==================================================

def product_master_page():

    product_management_page(
        api_request,
        hero,
        format_date
    )


def main():

    if not st.session_state.token or not st.session_state.user:

        login_page()
        return

    user = st.session_state.user

    pages = [
        ("Dashboard", "⌂"),
        ("Artworks", "▤")
    ]

    if user["role"] == "DESIGNER":

        pages.append(("New Artwork", "＋"))

    elif user["role"] in REVIEW_ROLES:

        pages.append(("My Reviews", "✓"))

    pages.extend([
        ("Audit History", "◷"),
        ("Product Master", "◇")
    ])

    allowed_pages = [
        page for page, icon in pages
    ]

    if st.session_state.get("page") not in allowed_pages:

        st.session_state.page = "Dashboard"

    with st.sidebar:

        logo = asset_uri("pilgrim_logo.webp")
        botanical = asset_uri("botanical_pattern.webp")

        logo_html = (
            f'<img src="{logo}" '
            f'style="width:110px;max-width:90%;">'
            if logo else ""
        )

        render_html(f"""
            <div style="text-align:center;padding:20px 0;">
                {logo_html}
                <h2 style="color:#F6DCA1;margin:12px 0 4px;">
                    PackGuard AI
                </h2>
                <div style="font-size:11px;letter-spacing:2px;color:#F8E5EB;">
                    ARTWORK INTELLIGENCE
                </div>
            </div>
        """)

        st.divider()

        render_html(f"""
            <div style="padding:0 10px 10px;">
                <strong style="color:#FFF7EE;">
                    {safe(user['full_name'])}
                </strong>
                <div style="font-size:12px;color:#E9CBDC;">
                    {safe(role_name(user['role']))}
                </div>
            </div>
        """)

        for page, icon in pages:

            st.button(
                f"{icon} {page}",
                key=f"nav_{page}",
                width="stretch",
                type=(
                    "primary"
                    if st.session_state.page == page
                    else "secondary"
                ),
                on_click=navigate,
                args=(page,)
            )

        if botanical:

            render_html(f"""
                <div style="padding:15px 8px;">
                    <img src="{botanical}"
                         style="width:85px;opacity:0.65;">
                </div>
            """)

        if st.button(
            "Sign Out",
            width="stretch"
        ):

            logout()

        render_html("""
            <div style="text-align:center;padding:10px;">
                <div style="font-size:11px;color:#E9CBDC;">
                    Developed by
                </div>
                <strong style="color:#F6DCA1;">
                    Aniket Pingle
                </strong>
                <div style="font-size:10px;color:#E9CBDC;">
                    PackGuard AI · Version 1.1
                </div>
            </div>
        """)

    message = st.session_state.pop(
        "flash_message", None
    )

    warning = st.session_state.pop(
        "flash_warning", None
    )

    if message:
        st.success(message)

    if warning:
        st.warning(warning)

    page = st.session_state.page

    if page == "Dashboard":

        dashboard_page()

    elif page == "Artworks":

        artworks_page()

    elif page == "New Artwork":

        new_artwork_page()

    elif page == "My Reviews":

        artworks_page(only_pending=True)

    elif page == "Audit History":

        audit_page()

    elif page == "Product Master":

        product_master_page()

    footer()


if __name__ == "__main__":

    main()
