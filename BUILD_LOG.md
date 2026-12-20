## AI Vision Provider Evaluation

Date: 19 December 2026

Tested providers:
- Groq: Qwen 3.8 27B
- Google Gemini: Gemini 3.5 Flash

Test artworks: A01 and A02

Response times:
- Groq A01: 1.88 seconds
- Groq A02: 2.10 seconds
- Gemini A01: 52.53 seconds
- Gemini A02: 106.60 seconds

Initial Gemini 2.5 Flash request returned a 404 error.
Switching to Gemini 3.5 Flash resolved the issue.

Decision:
Selected Groq as the primary vision provider due to
faster response times and comparable extraction results.

Limitations:
- Groq returns Markdown-wrapped JSON.
- Product name and variant separation needs improvement.
- Missing field detection and font-size validation
  require further testing.
- Only two artworks were used for provider selection.

## Compliance Engine and Batch Validation

### Implementation

- Built a reusable AI vision extraction module using Groq.
- Implemented deterministic validation for mandatory
  declarations, product master comparisons, ingredients,
  declaration formats, font sizes and prohibited claims.
- Used AI semantic verification for unmatched marketing claims.
- Added extraction caching to reduce repeated API calls.
- Generated the required output/check_results.csv.

### Problems Encountered and Corrections

1. Product Name Extraction:
   The AI separated SPF 50 from the main product name in A06.
   Improved the extraction prompt and added an exact combined
   product name and variant comparison.

2. Redundant Findings:
   A03 generated both a missing quantity finding and an
   uncertain font-size finding. Updated the validator to
   avoid redundant findings for missing declarations.

3. Manufacturer Extraction:
   The AI confused marketer details with manufacturer
   details in A10. Updated the prompt to distinguish them.
   Fresh extraction successfully detected the missing
   manufacturer information.

4. Small MRP Text:
   The original A11 extraction returned Rs 449.
   Enlarging the full image using Pillow also returned Rs 449.
   Cropping and enlarging the MRP region returned Rs 649.

   Fixed crop coordinates were used only for experimentation,
   not in the production validation logic.

   Implemented a human-review finding for small-print MRP
   values instead of treating unreliable extraction as a
   confirmed price mismatch.

5. Declaration Labels:
   Initial validation incorrectly rejected valid batch and
   expiry labels when extracted together with their values.
   Updated the regular expressions to recognize valid
   label prefixes.

6. API Rate Limits:
   Encountered Groq output token rate limits.
   Reduced maximum completion tokens and introduced
   extraction caching and waiting periods.

### Final Batch Results

- Required artworks processed: 12/12
- Processing failures: 0
- Total CSV rows: 23
- Compliance and review findings: 20
- Artworks with no detected findings: 3
- Revised A02_v2 excluded from the required batch CSV
  and retained for version workflow testing.

### Known Limitations

- AI vision may misread extremely small printed text.
- Dynamic MRP region detection is not yet implemented.
- Font-size comparison is AI-based rather than a precise
  physical measurement.
- Some spelling and ingredient findings overlap.
- Cached extractions may require refreshing after prompt changes.
- Semantic verification remains subject to API availability
  and rate limits.
- Detection accuracy has not been measured against the
  official assessment answer key.
- Human approval remains necessary before printing.

## Database, Authentication and Approval Workflow

### Database Architecture

Selected Neon PostgreSQL for persistent cloud storage
and SQLAlchemy for database access.

Implemented five related tables:
- Users
- Artworks
- Artwork Versions
- Review Decisions
- Audit Events

Artwork images are stored as binary data.
AI extraction results and compliance findings are
stored as JSON.

### Authentication and Authorization

- Implemented bcrypt password hashing.
- Implemented JWT-based authentication.
- Created six synthetic demonstration accounts.
- Implemented server-side role-based permissions.
- Passed all six authentication checks, including
  invalid credentials and tampered JWT rejection.

### Approval Workflow

Implemented sequential approval stages:

Design Lead -> Brand Manager -> Regulatory ->
Quality -> Print Vendor.

Enforced uploader restrictions, mandatory rejection
comments, version numbering and approval order.

Used PostgreSQL row-level locking to serialize
artwork updates and a partial unique index to
prevent multiple ready-for-print versions.

### Audit History

Implemented append-only audit events through the
application workflow, with SHA-256 hash chaining.

Recorded actors, actions, timestamps, review
comments and stage durations.

### End-to-End Workflow Test

Successfully tested the original A02 artwork and
its corrected A02_v2 version using live AI calls.

Results:
- Version 1 incorrect MRP detected.
- Version 1 rejected with a mandatory comment.
- Corrected Version 2 uploaded successfully.
- Version 2 returned zero compliance findings.
- All five sequential approvals completed.
- Version 2 reached READY_FOR_PRINT.
- Version 1 rejection history preserved.
- Unauthorized and invalid actions blocked.
- Review durations recorded.
- All 12 audit events passed integrity verification.

### Design Decisions and Limitations

- Shared demonstration password is used only for
  synthetic test accounts.
- AI processing is synchronous.
- Human reviewers can approve AI findings with
  a mandatory explanatory comment.
- Audit history is tamper-evident, not tamper-proof.
- Concurrent request testing, deliberate audit
  tampering tests and replacement of an existing
  approved version remain to be tested.
- API-level authorization tests are still pending.

## FastAPI Backend and HTTP Integration Testing

Implemented 18 REST API endpoints covering authentication,
product master, artwork management, version management,
compliance checking, approvals, audit history, dashboard
metrics and CSV report downloads.

Added image content validation, file size restrictions,
image dimension limits and server-side authorization.

Successfully completed 24 HTTP integration checks
against the running FastAPI server.

Verified:
- Database connectivity
- Valid and invalid login credentials
- Missing and invalid JWT tokens
- Product master retrieval
- Dashboard metrics
- Artwork and version history
- Image retrieval
- Review history and audit integrity
- Compliance CSV downloads
- Unauthorized artwork creation and uploads
- Invalid image rejection
- Invalid product and artwork handling

All API integration checks passed.

The tests reused existing synthetic workflow records
without additional AI API calls.

Successful write operations through HTTP remain to be
tested during frontend integration.

Production-grade account isolation, pagination and
login rate limiting remain future improvements.