
# PackGuard AI — Build Log

**Developer:** Aniket Pingle

**Assessment:** Pilgrim AI Hiring Challenge

**Track:** 03 — Pack Artwork Checker

**Development period:** December 2026

---

## 1. Business Problem and Target Users

Cosmetic packaging artworks require accurate product declarations,
ingredient information, approved marketing claims and regulatory
verification before printing.

Manual approval processes spread across emails, spreadsheets and
messaging applications can create several problems:

- Incorrect prices or quantities.
- Missing mandatory declarations.
- Incorrect ingredient lists.
- Unapproved marketing claims.
- Confusion between original and revised artwork versions.
- Delayed approvals.
- Unclear responsibility for decisions.
- Expensive printing mistakes and reprints.

The objective was to build an application that detects potential
packaging compliance issues, preserves artwork version history and
provides a structured human approval process.

Target users include artwork designers, design leads, brand
managers, regulatory reviewers, quality reviewers, print vendors
and product administrators.

The application is designed to assist human decision-making,
not replace regulatory approval.

---

## 2. Development Approach

The implementation was divided into the following stages:

1. Understand the business requirements and supplied rules.
2. Inspect the product master and artwork dataset.
3. Evaluate available AI vision providers.
4. Implement structured artwork information extraction.
5. Develop deterministic compliance validation.
6. Generate the required batch compliance report.
7. Implement persistent database storage.
8. Add authentication and role-based authorization.
9. Build artwork versioning and sequential approvals.
10. Implement audit history and integrity verification.
11. Expose functionality through a REST API.
12. Build and refine the Streamlit frontend.
13. Add product specification management and history.
14. Test the complete application and prepare deployment.

Git commits were created incrementally throughout development.

---

## 3. Architecture and Data Flow

```mermaid
flowchart TD
    A[Artwork Upload] --> B[Product Specification Snapshot]
    B --> C[Groq Vision API]
    C --> D[Structured JSON Extraction]
    D --> E[Python Compliance Validator]
    F[Approved Product Data] --> E
    G[Packaging Rules] --> E
    E --> H[Compliance Findings]
    H --> I[Human Review Workflow]
    I --> J{Review Decision}
    J -->|Reject| K[Request Revised Artwork]
    K --> A
    J -->|Approve| L[Next Review Stage]
    L --> M{All Five Approvals?}
    M -->|No| I
    M -->|Yes| N[Ready for Print]
    H --> O[(PostgreSQL)]
    I --> O
    N --> O
    O --> P[Audit and Version History]
```

The Streamlit frontend communicates with the FastAPI backend
through HTTP requests.

The backend handles authentication, validation, AI integration,
database operations, review decisions and report generation.

PostgreSQL provides persistent storage for application records.

---

## 4. Important Technical Decisions

### 4.1 Hybrid AI and Rule-Based Validation

Considered alternatives:

- Traditional OCR followed by text processing.
- Fully AI-generated compliance decisions.
- AI vision extraction combined with deterministic validation.

Selected the hybrid approach.

AI vision is useful for extracting information from packaging
images, including layout-sensitive and visually complex content.

Deterministic Python validation is more suitable for exact
comparisons involving MRP, net quantity, mandatory declarations
and ingredient order.

This approach provides more explainable compliance findings and
reduces dependence on an AI model for final decisions.

Semantic AI verification is used for marketing claims where
exact string comparison may incorrectly reject valid paraphrases.

The supplied CSV is not used to train or fine-tune the model.

### 4.2 Backend Framework

Selected FastAPI for:

- Explicit REST API endpoints.
- Request validation.
- Interactive API documentation.
- Authentication integration.
- Separation of frontend and business logic.

A Streamlit-only implementation was considered but would provide
weaker separation between presentation and application services.

### 4.3 Database

Selected Neon PostgreSQL instead of a local SQLite database.

Reasons:

- Persistent cloud storage.
- Relational constraints.
- Transaction support.
- Row-level locking.
- Compatibility with public deployment.
- Free-tier availability during development.

Artwork images are stored as binary data, while extracted
information, compliance findings and specification snapshots
are stored as JSON.

For larger production workloads, object storage would be more
appropriate for artwork images.

### 4.4 Frontend

Selected Streamlit because it enables rapid development of
interactive Python applications and integrates easily with the
FastAPI backend.

The frontend was redesigned to provide a premium cosmetic-brand
visual style with clear role-specific navigation.

The dashboard, artwork workspace, review queue, audit history
and product management interfaces were separated according to
their responsibilities.

---

## 5. AI Vision Provider Evaluation

Date: 19 December 2026

Providers evaluated:

- Groq: Qwen 3.8 27B
- Google Gemini: Gemini 3.5 Flash

Test artworks: A01 and A02

| Artwork | Groq | Gemini |
|---|---:|---:|
| A01 | 1.88 seconds | 52.53 seconds |
| A02 | 2.10 seconds | 106.60 seconds |
| Average | 1.99 seconds | 79.57 seconds |

Groq was approximately 40 times faster in this limited experiment.

Both providers extracted broadly comparable product information.

The initial Gemini 2.5 Flash request returned a 404 error.
Switching to Gemini 3.5 Flash resolved the issue.

Decision:

Selected Groq as the primary provider due to its faster response
times in these tests and comparable extraction results.

Limitations:

- Only two artworks were used for provider comparison.
- Results do not establish general model accuracy or latency.
- Groq sometimes returns Markdown-wrapped JSON.
- Product name and variant separation required prompt refinement.
- Small text and declaration format extraction remain imperfect.

Provider evaluation scripts are preserved in experiments/.

Gemini is not required for the deployed application.

---

## 6. Compliance Engine Implementation

Implemented validation for:

- Product name.
- Net quantity and units.
- MRP value and declaration format.
- Inclusive-of-all-taxes declaration.
- Batch number and label.
- Manufacturing and expiry dates.
- Manufacturer information and PIN code.
- Manufacturing licence number.
- Customer care information.
- Ingredient completeness and order.
- Directions and cautions.
- Relative font sizes.
- Spelling.
- Approved marketing claims.
- Prohibited medical and absolute claims.

Every compliance finding includes a rule reference, error type
and explanatory detail.

AI extraction results are cached during batch processing to
reduce repeated API calls.

The required report is generated at output/check_results.csv.

---

## 7. Development Problems and Corrections

### 7.1 Product Name Extraction

The AI separated SPF 50 from the main product name in A06.

Correction:

Refined the extraction prompt to preserve the complete product
name and added comparison against the combined approved product
name and variant.

### 7.2 Redundant Findings

A03 generated both a missing quantity finding and an uncertain
font-size finding.

Correction:

Updated validation to avoid redundant font-size findings when
the corresponding declaration is missing.

### 7.3 Manufacturer Extraction

The AI initially confused marketer information with manufacturer
information in A10.

Correction:

Updated the prompt to distinguish actual manufacturing
declarations from marketing information.

Fresh extraction detected the missing manufacturer details.

### 7.4 Small MRP Text

The original A11 extraction returned Rs 449.

Enlarging the entire image using Pillow also returned Rs 449.

Cropping and enlarging the MRP region returned Rs 649.

Fixed crop coordinates were used only for experimentation and
were not integrated into production validation.

Implemented a human-review finding for unreliable small-print
MRP extraction rather than treating it as a confirmed mismatch.

### 7.5 Declaration Labels

Initial validation incorrectly rejected valid batch and expiry
labels when the labels were extracted together with their values.

Correction:

Updated regular expressions to recognize valid label prefixes.

### 7.6 API Rate Limits

Groq output token rate limits interrupted some requests.

Correction:

Reduced maximum completion tokens and introduced extraction
caching and waiting periods during batch processing.

### 7.7 PostgreSQL Driver

The initial database connection attempted to use a PostgreSQL
driver that was not installed.

Correction:

Explicitly configured the postgresql+psycopg2 SQLAlchemy
connection scheme.

### 7.8 Frontend Theme and Navigation

The initial frontend had inconsistent dark-mode presentation
and insufficient separation between artwork inspection and
assigned review responsibilities.

Correction:

Redesigned the interface, improved theme compatibility and
separated the general artwork workspace from the My Reviews queue.

### 7.9 Historical Product Specifications

A mutable product master could cause older artworks to be
interpreted against newer product specifications.

Correction:

Added specification version history and immutable-at-application-
level snapshots for newly uploaded artwork versions.

Added backend and frontend restrictions against approval using
outdated specifications.

### 7.10 Incomplete MRP Declaration Extraction

During unseen artwork testing, the AI extracted:

- mrp: Rs 799 equivalent numeric value
- mrp_printed_label: MRP
- mrp_relative_font_size: larger

The actual printed declaration was MRP Rs 799.00.

The AI correctly recognized the numerical price but did not
preserve the complete printed declaration.

This caused an additional MRP_FORMAT_INVALID finding even
though the declaration format was valid.

Decision:

Retained the conservative validation logic rather than relaxing
format checks immediately before submission.

Relaxing the check could allow genuinely invalid declarations
to pass.

Targeted image extraction and secondary verification are
recommended future improvements.

---

## 8. Batch Compliance Results

| Metric | Result |
|---|---:|
| Required artworks processed | 12/12 |
| Processing failures | 0 |
| Total CSV rows | 23 |
| Compliance and review findings | 20 |
| Artworks with no detected findings | 3 |

Detected findings include incorrect prices, incorrect quantities,
missing declarations, ingredient issues, spelling issues,
prohibited claims and font-size concerns.

A02_v2 was excluded from the required batch CSV and retained
for artwork revision testing.

The official assessment answer key was unavailable.

Therefore, the batch results are not presented as verified
precision, recall or overall accuracy.

---

## 9. Database Architecture

The final database contains seven application tables:

| Table | Purpose |
|---|---|
| users | Authentication and role information |
| artworks | Artwork registration and ownership |
| artwork_versions | Images, findings and version status |
| review_decisions | Reviewer decisions and durations |
| audit_events | Traceable application activity |
| products | Current approved product specifications |
| product_specification_history | Historical specification changes |

Implemented relational constraints and version numbering.

Used PostgreSQL row-level locking to serialize artwork updates.

A partial unique index prevents multiple READY_FOR_PRINT
versions of the same artwork.

Existing records created before product snapshot support may
not contain an original historical snapshot.

The application does not fabricate historical specifications.

---

## 10. Authentication and Authorization

Implemented:

- bcrypt password hashing.
- JWT-based authentication.
- Token expiry.
- Server-side role-based authorization.
- Seven synthetic demonstration accounts.
- Restrictions on unauthorized uploads and review decisions.
- Product administrator permissions.
- Designer-only artwork creation.
- Owner-only unfinished draft archiving.

Authentication checks passed:

1. Correct credentials accepted.
2. Incorrect password rejected.
3. Unknown user rejected.
4. JWT generated and verified.
5. Tampered JWT rejected.
6. All five reviewer roles exist.

Shared demonstration passwords are restricted to the synthetic
assessment environment.

Production account isolation, password management and login
rate limiting remain future improvements.

---

## 11. Artwork Approval and Version Management

The approval workflow follows this order:

Design Lead -> Brand Manager -> Regulatory -> Quality ->
Print Vendor.

Implemented restrictions:

- The artwork uploader cannot approve their own artwork.
- Review stages cannot be skipped.
- Artwork must undergo compliance inspection before review.
- Rejection requires a comment.
- Approval with existing findings requires justification.
- Rejected artwork must be revised.
- Revised artwork restarts the approval workflow.
- Duplicate image uploads are blocked.
- Outdated specifications block approval.
- Only one version per artwork can be READY_FOR_PRINT.

The application does not automatically approve an artwork
based on AI findings.

### End-to-End Test

Tested A02 and its corrected A02_v2 version.

Results:

- Original MRP of Rs 499 detected against approved Rs 449.
- Original artwork rejected with an explanatory comment.
- Corrected artwork uploaded as version 2.
- Corrected artwork returned zero detected findings.
- All five sequential human approvals completed.
- Version 2 reached READY_FOR_PRINT.
- Version 1 rejection history remained available.
- Review comments and stage durations were recorded.

The complete workflow was tested through both backend
integration and the final browser interface.

---

## 12. Audit History

Implemented append-only audit events through application
workflow operations.

Each event records relevant information including:

- Actor.
- Action.
- Artwork and version identifiers.
- Timestamp.
- Review decision and comments.
- Specification information.
- Previous event hash.
- Current event hash.

SHA-256 hash chaining is used to detect inconsistent or
modified event histories.

The final browser workflow produced 12 audit events.

Audit verification returned:

```json
{
    "valid": true,
    "total_events": 12
}
```

This confirms integrity of the tested event chain.

The mechanism is tamper-evident, not tamper-proof against a
privileged database administrator capable of rewriting the
entire chain.

Deliberate audit tampering tests remain future work.

---

## 13. FastAPI and HTTP Integration Testing

Implemented REST API functionality for:

- Authentication.
- Health checks.
- Product specifications.
- Product specification history.
- Artwork registration and archiving.
- Version uploads.
- Compliance inspection.
- Image retrieval.
- Review decisions.
- Audit history.
- Dashboard statistics.
- CSV compliance report downloads.

The initial API integration suite completed 24 HTTP checks.

Verified database connectivity, authentication, image retrieval,
review history, report exports, invalid input handling and
authorization restrictions.

Successful HTTP write operations were subsequently tested
through the Streamlit frontend.

The original API test script contains assumptions about the
initial eight-product database and seeded artwork identifiers.

These assumptions require updating before the entire original
suite is reused against an expanded database.

A final read-only HTTP regression check was performed against
the completed browser workflow.

Results:

| Check | Result |
|---|---|
| Version 1 status | REJECTED |
| Version 1 findings | 1 |
| Version 2 status | READY_FOR_PRINT |
| Version 2 findings | 0 |
| Human approvals | 5/5 |
| Audit events | 12 |
| Audit integrity | Valid |

---

## 14. Product Specification Management

The original CSV contains approved specifications for eight
products.

These specifications were imported into PostgreSQL.

Added administrator functionality to:

- Register new products.
- Edit approved product specifications.
- Record reasons for changes.
- Maintain specification version numbers.
- Preserve previous and updated values.
- Compare historical specifications.
- Detect outdated artwork specifications.

Used an expected specification version during product updates
to reject stale editing requests.

### Product Management Integration Testing

All 36 product management integration checks passed.

Coverage included:

- Administrator authentication.
- Original product data retrieval.
- Unauthorized product registration restrictions.
- Product registration.
- Duplicate product rejection.
- Specification updates.
- Stale update rejection.
- Specification history preservation.
- Unauthorized artwork creation restrictions.
- Secure draft archiving.
- Audit event preservation.
- Original product data preservation.

### Historical Snapshot Test

Used a synthetic Vitamin E Face Serum product, TEST_P9.

| Specification | MRP |
|---|---:|
| Version 1 | Rs 599 |
| Version 2 | Rs 649 |
| Version 3 | Rs 699 |

An artwork was uploaded against specification version 2.

The product master was subsequently updated to version 3.

Verified:

- Historical artwork snapshot retained Rs 649.
- Current product master contained Rs 699.
- Original compliance findings remained unchanged.
- The application displayed an outdated specification warning.
- Frontend approval was unavailable.
- Direct API approval returned HTTP 409 Conflict.
- The reviewer could reject the outdated artwork with a comment.

This demonstrates that historical specifications are preserved
and outdated artwork cannot be approved through the tested
frontend or backend paths.

Comprehensive concurrent product-update and approval testing
remains pending.

---

## 15. Frontend Workflow Verification

Manually verified:

- Designer artwork registration and upload.
- AI inspection and compliance findings.
- Raw extraction inspection.
- Version comparison.
- Reviewer-specific pending assignments.
- Rejection comments.
- Five-stage approval completion.
- Review timing information.
- Audit history and integrity verification.
- Product administrator registration and editing.
- Product specification history.
- Historical snapshot comparison.
- Unfinished draft archiving.

Synthetic test records are retained for testing evidence.

The interface provides filtering for synthetic products and
certain synthetic artwork records.

Some older test records may still appear in dashboard totals
or artwork lists.

A minor review-message inconsistency was identified when an
outdated specification blocks approval. The general findings
warning may still mention approval with justification.

The actual approval restriction was verified successfully.

---

## 16. Final Regression Testing

Python compilation completed without errors.

Installed package dependency checks reported no broken
requirements.

Selected validation checks:

| Test | Result |
|---|---|
| Original product master loading | 8 products |
| Clean declaration formats | 0 findings |
| Defective declaration formats | 6 findings |
| Clean legibility test | 0 findings |
| Defective legibility test | 3 findings |
| Uncertain font sizes | 2 review warnings |
| A02 MRP validation | 1 expected finding |
| Authentication assertions | 6 passed |

Some early validation scripts print findings for manual
verification rather than using automated assertions.

This distinction is retained to avoid overstating automated
test coverage.

---

## 17. Unseen Artwork Testing

Created a new synthetic packaging artwork using Pillow.

Fixture:

tests/fixtures/UNSEEN_P2_Test_Artwork.png

The artwork was not part of the original assessment dataset.

It contains fictional manufacturing information and four
deliberately introduced compliance defects.

### Expected Findings

| Defect | Expected finding |
|---|---|
| Quantity 150 ml instead of 200 ml | NET_QUANTITY_MISMATCH |
| MRP Rs 799 instead of Rs 449 | MRP_MISMATCH |
| Missing Tocopherol | INGREDIENTS_MISSING |
| Cures hair fall claim | PROHIBITED_MEDICAL_CLAIM |

### Actual Results

All four expected defects were detected.

One additional MRP_FORMAT_INVALID finding was generated.

Manual inspection confirmed that the printed MRP declaration
format was valid.

The additional finding was classified as a false positive
caused by incomplete AI extraction.

| Metric | Result |
|---|---:|
| True positives | 4 |
| False positives | 1 |
| False negatives | 0 |
| Precision | 80% |
| Recall | 100% |

Precision = 4 / (4 + 1) = 80%

Recall = 4 / (4 + 0) = 100%

These results apply exclusively to this synthetic test image.

They do not represent general application accuracy or performance
against the official assessment answer key.

The test artwork was rejected through the human approval
workflow, and the reviewer comment documented the additional
false positive.

---

## 18. Edge Cases and Error Handling

Implemented or evaluated handling for:

- Invalid login credentials.
- Missing and invalid authentication tokens.
- Invalid product codes.
- Invalid artwork identifiers.
- Unauthorized uploads.
- Invalid image content.
- File size and image dimension restrictions.
- Duplicate artwork images.
- Approval before AI inspection.
- Unauthorized reviewer actions.
- Skipped approval stages.
- Missing rejection comments.
- Repeated approval attempts.
- Stale product specification updates.
- Approval against outdated specifications.
- Missing declarations.
- Uncertain font-size extraction.
- AI API errors and rate limits.

Further testing is required for simultaneous requests,
database outages, deliberate audit tampering and replacement
of an already approved artwork version.

---

## 19. AI-Assisted Development

ChatGPT was used as a development assistant for:

- Understanding assessment requirements.
- Planning architecture and implementation.
- Generating and refining Python code.
- Debugging errors.
- Designing extraction prompts.
- Developing validation logic.
- Preparing test cases.
- Improving the frontend.
- Reviewing documentation and deployment configuration.

Implementation decisions were evaluated through local execution,
terminal outputs, database checks, API responses and browser tests.

AI-generated suggestions were not treated as automatically correct.

Examples requiring correction included:

- Product name extraction.
- Manufacturer and marketer differentiation.
- Declaration label validation.
- Small-print MRP extraction.
- Redundant findings.
- Frontend theme and navigation issues.
- Outdated test assumptions.

The implementation is intended to remain understandable and
modifiable during the technical interview.

---

## 20. Running Costs

The application uses free-tier services for development
and assessment deployment.

| Service | Usage | Configured cost |
|---|---|---|
| Groq | Vision extraction and claim verification | Free-tier usage |
| Gemini | Provider comparison experiments | Free-tier experimentation |
| Neon PostgreSQL | Persistent cloud database | Free tier |
| GitHub | Source control | Free repository hosting |
| Render | FastAPI backend | Free web service |
| Streamlit Community Cloud | Frontend deployment | Free hosting |

The configured infrastructure cost is USD 0 per month,
subject to the applicable free-tier quotas and service limits.

No paid infrastructure plan was intentionally selected.

Actual provider billing and usage quotas should be monitored.
Free-tier availability and limits may change.

Groq requests are subject to API rate limits.

Render cold starts, Streamlit inactivity behavior and Neon
database wake-up times may increase initial response latency.

Gemini is used only for development experiments and is not
required by the deployed application.

Production costs would depend on artwork volume, image size,
AI usage, database activity, storage and hosting requirements.

Extraction caching reduces repeated API calls during batch
processing.

---

## 21. Security and Deployment Considerations

Implemented security controls:

- Environment-based application configuration.
- .env exclusion through .gitignore.
- Sanitized .env.example configuration template.
- JWT authentication and token expiry.
- bcrypt password hashing.
- Server-side role-based authorization.
- Image content and size validation.
- Synthetic assessment accounts and data.
- HTTPS communication between deployed services.

### Credential Handling Incident

During deployment preparation, actual environment values
were accidentally included in .env.example and committed
to the private GitHub repository.

The issue was identified during repository verification.

Corrective actions:

1. Replaced actual environment values with placeholders.
2. Removed the affected file from reachable Git history
   using git-filter-repo.
3. Restored the sanitized configuration template.
4. Updated the private remote repository using a guarded
   force push.
5. Verified the current remote configuration template.
6. Confirmed that the local working tree was clean.

The existing incremental development commits were retained
through the history rewrite, although their commit hashes changed.

History rewriting does not guarantee that credentials are
removed from all cached objects or previously accessible copies.

Credential rotation was recommended but had not been completed
at the time of this documentation update.

The affected credentials should be treated as potentially exposed
and rotated before wider repository access is granted.

A comprehensive repository secret scan has not been completed.

The demonstration password has been removed from the current
README. Reviewer credentials are to be provided through the
assessment portal rather than repository documentation.

Previously committed demonstration credentials may remain
in older README revisions.

### Remaining Security Improvements

- Rotate potentially exposed credentials.
- Replace shared demonstration passwords.
- Add login throttling and abuse prevention.
- Improve account isolation and operational monitoring.
- Perform comprehensive security and concurrency testing.

The deployed application is an assessment prototype using
synthetic data, not a production regulatory system.

---

## 22. Known Limitations and Future Work

### AI and Compliance

- Small printed text can be misread.
- Incomplete declaration extraction can cause false positives.
- Font-size comparison is not a physical measurement.
- Some ingredient and spelling findings overlap.
- Semantic claim verification depends on AI availability.
- Dynamic region detection and OCR-assisted highlighting
  are not implemented.
- Official answer-key accuracy remains unverified.

### Engineering

- AI processing is synchronous.
- Background processing and retry queues are not implemented.
- Comprehensive concurrency testing remains pending.
- Database migration tooling is basic.
- Images are stored directly in PostgreSQL.
- Some integration tests depend on existing database records.
- Automated test isolation requires improvement.

### Product and Security

- Shared demonstration accounts are not production-ready.
- Audit history is tamper-evident rather than tamper-proof.
- Approval notifications and reminders are not implemented.
- Some historical versions lack specification snapshots.
- Previously approved artworks are not automatically invalidated
  when product specifications subsequently change.
- Synthetic test record filtering can be improved.

The priority was a functional, explainable assessment prototype
rather than a complete production packaging management system.

---

## 23. Final Deliverables

| Deliverable | Status |
|---|---|
| FastAPI backend | Implemented and deployed |
| Streamlit frontend | Implemented and deployed |
| PostgreSQL integration | Connected and verified |
| Real third-party AI integration | Implemented and tested |
| Batch compliance report | Generated |
| Artwork version management | Implemented and tested |
| Human approval workflow | Tested locally and exercised online |
| Product specification management | Implemented and tested locally |
| Audit integrity verification | Tested |
| Unseen artwork test | Completed |
| Incremental Git history | Available |
| README.md | Updated |
| BUILD_LOG.md | Updated |
| Public application deployment | Completed |
| Core live application verification | Completed |
| Demonstration video | Pending recording |
| Reviewer repository access | Pending final configuration |
| Credential rotation | Recommended; not completed |
| Assessment submission | Pending |

### Application Resources

- Frontend: https://packguard-ai.streamlit.app
- Backend: https://packguard-ai-backend.onrender.com
- API documentation: https://packguard-ai-backend.onrender.com/docs
- Health check: https://packguard-ai-backend.onrender.com/health
- Repository: https://github.com/aniket01104-cell/PackGuard-AI
- Required output: output/check_results.csv

The demonstration video and reviewer-access information
will be provided through the assessment portal.

---

## 24. Development Time

The assessment recommended a development window of 10-15 hours.

The actual active development time exceeded this recommended
window. Exact active development hours were not tracked.

Additional time was spent on product specification management,
frontend refinement, integration testing, unseen artwork testing,
debugging and cloud deployment.

The implementation exceeded the recommended time budget.

Further feature development was stopped to prioritize
documentation, demonstration and timely submission.

Elapsed calendar time is not equivalent to active development time.

---

## 25. Conclusion

PackGuard AI demonstrates an end-to-end approach to packaging
artwork compliance and version management.

The system combines AI-assisted information extraction,
deterministic validation, persistent product specifications,
role-based approvals and traceable audit history.

All twelve required original artworks were processed.
The required compliance CSV report was generated.

The complete five-stage approval workflow was demonstrated
through local browser testing.

The frontend and backend were subsequently deployed to
cloud hosting services and connected to Neon PostgreSQL.

Live testing verified artwork uploads, AI inspection,
compliance report downloads, rejection, revision,
sequential reviewer decisions and audit integrity.

An independently generated synthetic artwork was also
evaluated, with its observed false positive documented.

The application preserves human responsibility for final
printing decisions and explicitly documents its AI,
engineering and security limitations.

The remaining priorities are credential remediation,
reviewer access, demonstration recording and submission.

---


## 26. Cloud Deployment and Live Verification

**Deployment and verification date:** 21 December 2026

### Backend Deployment

- Hosting provider: Render.
- Service: packguard-ai-backend.
- Region: Singapore.
- Runtime: Python 3.11.18.
- Hosting plan: Free.
- Source branch: main.
- Build command: pip install -r requirements.txt
- Start command:

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

- Health endpoint: /health.
- Automatic deployment from GitHub commits enabled.

Environment variables are configured through Render rather
than embedded in the application source code.

The deployed root endpoint returned the application name,
version 1.1.0 and running status.

The health endpoint reported a healthy application and
connected database.

Interactive FastAPI documentation was accessible.

### Frontend Deployment

- Hosting provider: Streamlit Community Cloud.
- Application: packguard-ai.
- Source branch: main.
- Entry point: frontend/app.py.
- Runtime: Python 3.11.
- Public application visibility enabled.

The backend URL is configured through Streamlit secrets.

Application authentication remains required for accessing
the artwork management workspace.

### Database Deployment

Neon PostgreSQL provides persistent cloud database storage.

The deployed backend connects to the existing database,
preserving product specifications, artwork versions,
review decisions and audit events.

No database reset was performed during deployment.

### Live Test: Artwork 10

Product: P2 - Rosemary Hair Growth Oil.

| Check | Result |
|---|---|
| Artwork registration | Passed |
| Original artwork | A02 |
| Approved MRP | Rs 449 |
| Detected MRP | Rs 499 |
| Version 1 findings | 1 |
| Error type | MRP_MISMATCH |
| Compliance CSV export | Passed |
| Design Lead rejection | Passed |
| Revised artwork | A02_v2 |
| Version 2 findings | 0 |
| Approval workflow restart | Passed |

The revised artwork proceeded through the following
reviewer decisions:

| Reviewer | Decision | Recorded duration |
|---|---|---|
| Design Lead | Approved | 2m 23s |
| Brand Manager | Approved | 2m 23s |
| Regulatory Reviewer | Approved | 1m 33s |
| Quality Reviewer | Approved | 1m 22s |
| Print Vendor | Rejected | 1m 14s |

The final rejection resulted from an accidental selection
of the rejection option during manual testing.

The application correctly prevented Ready for Print status
and preserved the preceding reviewer decisions.

No database changes were made to reverse the decision.

The recorded durations represent elapsed time awaiting
review decisions, not isolated reviewer processing time.

Audit verification for artwork 10 returned a valid chain
containing 11 events.

### Existing Completed Workflow: Artwork 7

Artwork 7 had previously completed all five approvals
during local browser testing.

The deployed application successfully retrieved the
Ready for Print status and completed approval history.

The original local audit verification recorded 12 valid events.

A separate live audit verification result for artwork 7
was not independently confirmed during final screenshot review.

### Verification Scope

The live tests confirmed communication between:

Streamlit -> FastAPI -> Groq -> PostgreSQL.

The live test demonstrated both first-stage and final-stage
rejection handling, revised artwork inspection and sequential
reviewer decisions.

The complete successful five-stage approval path was tested
locally and retrieved online.

It is not claimed that artwork 10 completed all five
approvals through the deployed frontend.

A separate live version comparison check and full live
product-administrator write regression were not confirmed.

Existing local test evidence is retained for these features.

No further feature development was performed during
final deployment verification.
