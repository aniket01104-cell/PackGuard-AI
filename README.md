
# PackGuard AI

### AI-Powered Packaging Artwork Compliance & Version Management

**Inspect. Review. Approve. Print with Confidence.**

Developed by **Aniket Pingle**

Pilgrim AI Hiring Challenge — Track 03: Pack Artwork Checker

---

## 1. Project Overview

PackGuard AI is an AI-powered packaging artwork compliance and
approval management application designed for cosmetic brands.

Packaging artworks must contain accurate product information,
mandatory declarations, approved ingredients and compliant
marketing claims before they are sent for printing.

Manual verification through emails, spreadsheets and messaging
applications can lead to missed errors, version confusion,
approval delays and expensive reprints.

PackGuard AI addresses these problems by combining AI vision,
deterministic compliance validation, centralized product
specifications and a structured human approval workflow.

The application does not replace regulatory or quality reviewers.
It assists them in identifying potential issues and maintaining
a traceable approval history.

---

## 2. Live Application

| Resource | Link |
|---|---|
| Live application | https://packguard-ai.streamlit.app |
| Backend API | https://packguard-ai-backend.onrender.com |
| API documentation | https://packguard-ai-backend.onrender.com/docs |
| Backend health check | https://packguard-ai-backend.onrender.com/health |
| Demonstration video | To be provided through the assessment portal |

### Deployment Architecture

- Frontend: Streamlit Community Cloud.
- Backend: Render Web Service.
- Database: Neon PostgreSQL.
- AI integration: Groq API.
- Source control: GitHub.

The deployed frontend communicates with the backend through HTTPS.

The application uses persistent cloud database storage and does
not require the developer's local computer to remain running.

Free-tier hosting services may sleep during inactivity.
The first request after inactivity may therefore take longer
than subsequent requests.

Reviewer login credentials are provided separately through
the assessment portal.

---

## 3. Key Features

### AI Artwork Inspection

- Upload PNG or JPEG packaging artwork.
- Extract product information using Groq's vision-capable model.
- Compare extracted information with approved product specifications.
- Check mandatory declarations, ingredient order, spelling,
  font-size requirements and marketing claims.
- Display findings with compliance rule references.
- Download compliance reports as CSV files.
- Inspect raw AI extraction results.

### Product Master Management

- Browse approved product specifications.
- Register new products through an authorized administrator.
- Update prices, quantities, ingredients and approved claims.
- Maintain versioned product specification history.
- Record the actor, reason and timestamp of every specification change.
- Preserve historical product specifications for uploaded artworks.
- Prevent approval against outdated product specifications.

### Artwork Version Management

- Register new artworks.
- Upload revised artwork versions.
- Preserve original and revised images.
- Compare versions and compliance findings side by side.
- Archive unfinished drafts without deleting audit history.
- Prevent duplicate image uploads within an artwork's version history.

### Human Approval Workflow

Every inspected artwork must complete five sequential approvals:

1. Design Lead
2. Brand Manager
3. Regulatory
4. Quality
5. Print Vendor

The artwork uploader cannot approve their own submission.

Rejections require an explanatory comment. Approvals with existing
compliance findings require manual verification and justification.

Rejected artworks must be revised and submitted again.

An artwork becomes READY_FOR_PRINT only after completing all
five approval stages.

### Audit History

- Record artwork creation, uploads and compliance inspections.
- Record review decisions, comments, actors and timestamps.
- Track time spent awaiting each review decision.
- Preserve historical version and specification information.
- Verify audit integrity using SHA-256 hash chaining.

The audit mechanism is tamper-evident rather than tamper-proof.

### Dashboard

- Artwork and version statistics.
- Approval status distribution.
- Pending review assignments.
- Approval workflow visualization.
- Recent artwork activity.
- Role-specific navigation.

---

## 4. System Architecture

```mermaid
flowchart TD
    U[User] --> F[Streamlit Frontend]
    F -->|HTTP REST API and JWT| B[FastAPI Backend]
    B --> A[Authentication and Authorization]
    B --> V[AI Vision Extraction]
    V -->|HTTPS| G[Groq API]
    G -->|Structured JSON| V
    V --> C[Compliance Validation Engine]
    P[Approved Product Specifications] --> C
    R[Packaging Compliance Rules] --> C
    C --> W[Human Approval Workflow]
    B --> D[(Neon PostgreSQL)]
    W --> D
    D --> H[Version and Audit History]
    C --> E[CSV Compliance Reports]
```

### Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11 |
| Frontend | Streamlit |
| Backend | FastAPI |
| API server | Uvicorn |
| Database | Neon PostgreSQL |
| ORM | SQLAlchemy |
| AI provider | Groq |
| AI model | Qwen 3.8 27B |
| Image processing | Pillow |
| Data processing | Pandas |
| Authentication | JWT and bcrypt |
| Version control | Git and GitHub |

Google Gemini was evaluated during development but is not required
for the main application.

---

## 5. How the Compliance Engine Works

PackGuard AI uses a hybrid AI and rule-based architecture.

1. The user selects a product and uploads packaging artwork.
2. The application stores a snapshot of the approved product specification.
3. The image is sent to the Groq vision model.
4. The model extracts visible packaging information into structured JSON.
5. Python validation functions compare extracted values against
   approved specifications and packaging rules.
6. Potential violations are displayed with rule references.
7. Human reviewers inspect the artwork and complete the approval workflow.

For example, if the approved MRP is Rs 449 but the artwork contains
Rs 499, the validation engine generates an MRP_MISMATCH finding.

The AI model is not trained or fine-tuned on the supplied CSV.

Approved product information is maintained separately from the AI
model, allowing new products and specification changes without
model retraining.

AI semantic verification is also used to evaluate marketing claims
that do not exactly match the approved wording.

---

## 6. Supplied Assessment Data

The original assessment data is preserved in the data directory.

- brief.md: Business requirements.
- rules.md: Packaging compliance and approval rules.
- product_master.csv: Approved specifications for eight products.
- artworks/: Thirteen supplied artwork images.

The thirteen images consist of twelve original artworks and one
revised artwork, A02_v2.

The original product specifications are imported into PostgreSQL
for use by the web application.

The batch processor uses the original CSV to preserve the
assessment baseline independently of subsequent database edits.

---

## 7. Required Assessment Output

The required compliance report is available at:

**output/check_results.csv**

CSV format:

```csv
artwork,error_type,detail
```

Batch processing results:

| Metric | Result |
|---|---:|
| Required artworks processed | 12/12 |
| Processing failures | 0 |
| Compliance and review findings | 20 |
| Artworks with no detected findings | 3 |
| Total CSV rows | 23 |

A02_v2 is excluded from the required batch report and is used
for artwork revision and approval workflow testing.

These results represent detected findings, not verified accuracy
against the official assessment answer key.

---

## 8. Project Structure

```text
PackGuard-AI/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── auth.py
│   ├── vision.py
│   ├── validator.py
│   ├── product_master.py
│   ├── workflow.py
│   ├── audit.py
│   ├── batch_processor.py
│   ├── init_db.py
│   └── seed_users.py
├── frontend/
│   ├── app.py
│   ├── product_management.py
│   ├── styles.css
│   └── assets/
├── data/
│   ├── artworks/
│   ├── product_master.csv
│   ├── rules.md
│   └── brief.md
├── output/
│   ├── check_results.csv
│   └── extraction_cache/
├── tests/
│   ├── fixtures/
│   ├── generate_unseen_artwork.py
│   └── test scripts
├── experiments/
│   ├── check_api.py
│   ├── compare_vision.py
│   ├── test_small_mrp.py
│   └── requirements.txt
├── .streamlit/
│   └── config.toml
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── BUILD_LOG.md
```

---

## 9. Local Installation

### Prerequisites

- Python 3.11
- Git
- PostgreSQL database
- Groq API key

### Create a Python Environment

```bash
conda create -n packguard python=3.11 -y
conda activate packguard
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Create a local .env file using .env.example as a template.

Required configuration:

```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=qwen/qwen3.8-27b
DATABASE_URL=your_postgresql_connection_string
JWT_SECRET_KEY=your_secure_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
DEMO_PASSWORD=your_demo_password
API_BASE_URL=http://127.0.0.1:8000
```

Use a PostgreSQL connection string compatible with the
postgresql+psycopg2 SQLAlchemy driver.

Generate a secure JWT secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit the actual .env file or private credentials.

### Initialize the Database

```bash
python -m backend.init_db
python -m backend.seed_users
python -m backend.product_master
```

These commands initialize database tables and seed the
demonstration accounts and original product specifications.

### Start the Backend

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Backend:

http://127.0.0.1:8000

Interactive API documentation:

http://127.0.0.1:8000/docs

Health endpoint:

http://127.0.0.1:8000/health

### Start the Frontend

Open a second terminal and activate the same environment.

```bash
python -m streamlit run frontend/app.py
```

Frontend:

http://localhost:8501

---

## 10. Demonstration Accounts

| Role | Username |
|---|---|
| Artwork Designer | designer |
| Design Lead | design_lead |
| Brand Manager | brand_manager |
| Regulatory Reviewer | regulatory |
| Quality Reviewer | quality |
| Print Vendor | print_vendor |
| Product Administrator | product_admin |

The demonstration password is provided separately through
the assessment portal's reviewer-access field.

For a fresh local installation, the password is determined by
DEMO_PASSWORD when the accounts are initially seeded.

These accounts are intended exclusively for demonstration
with synthetic assessment data.

Shared demonstration passwords are not suitable for production.

---

## 11. Recommended Demonstration Workflow

1. Log in as Artwork Designer.
2. Register a Rosemary Hair Growth Oil artwork.
3. Upload A02_Rosemary_Hair_Growth_Oil.png.
4. Inspect the detected MRP mismatch.
5. Download the compliance report.
6. Log in as Design Lead and reject the artwork with a comment.
7. Log in as Designer and upload A02_v2 as a revision.
8. Compare the original and corrected versions.
9. Complete all five reviewer approvals.
10. Verify READY_FOR_PRINT status and audit integrity.

An additional product management demonstration can be performed
using the synthetic TEST_P9 product without modifying the original
assessment product specifications.

---

## 12. Testing

The application was evaluated through validation scripts,
automated assertions, HTTP integration checks and manual
end-to-end browser testing.

### Selected Local Checks

```bash
python -m compileall -q backend frontend tests experiments

python -m tests.test_product_master
python -m tests.test_declaration_formats
python -m tests.test_legibility
python -m tests.test_auth
python -m tests.test_validator
```

Some scripts require database connectivity or live Groq API access.

### Batch Compliance Processing

```bash
python -m backend.batch_processor
```

This generates the required output/check_results.csv report.
Cached extractions may be reused to reduce API consumption.

### Integration Tests

The API, workflow and product management scripts provide
additional integration coverage.

Some integration scripts create persistent synthetic database
records. Run write-based tests against a dedicated test database.

The original API regression script depends on seeded workflow
records and contains assumptions from an earlier application
version. It should be updated before reuse with an expanded
product master.

### Unseen Artwork Test

A separate synthetic artwork was generated using Pillow:

```bash
python -m tests.generate_unseen_artwork
```

Fixture:

tests/fixtures/UNSEEN_P2_Test_Artwork.png

Four intentional defects were introduced.

| Metric | Result |
|---|---:|
| True positives | 4 |
| False positives | 1 |
| False negatives | 0 |
| Precision | 80% |
| Recall | 100% |

These metrics apply only to this single synthetic test image.

The additional false positive was caused by incomplete AI
extraction of a valid printed MRP declaration.

---

### Live Deployment Verification

Live application testing was performed on 21 December 2026.

| Test | Result |
|---|---|
| Public frontend access and login | Passed |
| Backend health and database connectivity | Passed |
| Artwork registration and image upload | Passed |
| Live Groq compliance inspection | Passed |
| MRP mismatch detection | Passed |
| Compliance CSV download | Passed |
| Design Lead rejection | Passed |
| Revised artwork upload | Passed |
| Corrected artwork inspection | Zero findings |
| Sequential reviewer decisions | Passed |
| Final-stage rejection | Passed |
| Existing Ready for Print record retrieval | Passed |
| Artwork 10 audit integrity | Valid |

Artwork 7 demonstrates the completed five-stage approval
workflow previously tested through the local browser interface.
Its Ready for Print status was retrieved successfully through
the deployed application.

Artwork 10 was created during live deployment testing.
Its first version contained the expected MRP mismatch.
Its corrected second version returned zero findings.

Four reviewers approved the corrected version.
The Print Vendor rejection option was accidentally selected
during manual testing.

The application correctly retained the rejection, prevented
Ready for Print status and preserved the review history.

This result demonstrates final-stage rejection handling.
It is not presented as a completed five-approval live test.

See BUILD_LOG.md for detailed deployment results and limitations.

---

## 13. Known Limitations

- AI vision may misread small or unclear printed text.
- Valid declaration formats can occasionally produce false positives.
- Font-size comparison is AI-assisted rather than physically measured.
- Semantic claim verification depends on AI availability.
- Free-tier API and hosting limits may affect response times.
- AI processing is currently synchronous.
- Audit hash chaining is tamper-evident, not tamper-proof.
- Comprehensive concurrency and security testing remain pending.
- The official assessment answer key was not available.
- A single unseen synthetic test does not establish general accuracy.
- Historical versions created before snapshot support may lack
  their original specification snapshot.

All artwork decisions require human review before printing.

---

## 14. Future Improvements

- Targeted extraction and verification of small-print declarations.
- Improved handling of uncertain MRP formats.
- OCR-assisted bounding boxes and visual issue highlighting.
- Background processing and retry queues.
- Email notifications and approval reminders.
- Production-grade user management and account isolation.
- Improved database migration and backup procedures.
- Automated test isolation and expanded regression coverage.
- More comprehensive evaluation against labeled packaging datasets.

---

## 15. Assessment Context

This project was developed as an independent hiring assessment
prototype for Pilgrim's Pack Artwork Checker challenge.

The supplied data and generated test fixtures are used for
assessment and demonstration purposes.

Brand imagery is used to contextualize the prototype and does
not imply official endorsement or production deployment.

AI-assisted development was used during implementation.
Technical decisions, experiments, corrections and limitations
are documented in BUILD_LOG.md.

---

## Author

**Aniket Pingle**

Post Graduate Program in Data Science & Analytics  
Imarticus Learning

GitHub: https://github.com/aniket01104-cell
