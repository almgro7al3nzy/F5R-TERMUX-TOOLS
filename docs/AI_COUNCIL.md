# F5R AI COUNCIL

## Architecture
Isolated module mounted at /council. Includes parallel provider calls, optional cross-review, local SQLite history and a transparent scorecard.

## Safe mode
Mock mode is the default and makes no network requests. Live mode is explicit. Configure keys as local process environment variables: OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, DEEPSEEK_API_KEY, OPENROUTER_API_KEY. Keys are never stored in the database. Do not commit credentials, .env files, databases, logs or backups.

Live requests send the prompt to selected external providers. Do not submit confidential material unless you accept their data terms. OpenAI API credentials are separate from a ChatGPT subscription. No browser-session scraping is used.

## Providers
OpenAI, Anthropic, Google Gemini, DeepSeek and OpenRouter. Model overrides: F5R_OPENAI_MODEL, F5R_ANTHROPIC_MODEL, F5R_GEMINI_MODEL, F5R_DEEPSEEK_MODEL, F5R_OPENROUTER_MODEL. Optional OpenAI-compatible base URL: F5R_OPENAI_BASE_URL.

## Attachments\nTXT, Markdown, CSV, JSON, DOCX and text-based PDF extraction are accepted up to 5 MB per file. DOCX is parsed locally; PDF extraction requires the optional `pypdf` package. Only extracted text is sent to selected providers in live mode, and the resulting prompt is saved in local session history. Scanned PDFs and image OCR are not supported yet.\n\n## Known limitations in this increment
File uploads and extraction, token streaming, cancellation, encrypted credential vault, and a model-based independent judge are not implemented yet. Cross-review creates an additional call for each successful provider and may incur extra charges. Synthesis is deterministic and does not claim fact verification. Provider models, quotas and API formats can change.

Open http://127.0.0.1:8765/council after starting F5R. Start with mock mode.
