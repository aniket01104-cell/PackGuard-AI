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