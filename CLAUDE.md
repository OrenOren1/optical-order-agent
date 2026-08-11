# CLAUDE.md

WhatsApp → optical-order payload extraction project. Read `README.md` for the pipeline
and `docs/rubric-map.md` for the field catalog before changing anything.

Conventions:
- `schema/order_payload.schema.json` must stay structured-outputs compatible: every
  object has `additionalProperties: false` and a full `required` list; optionality is
  expressed with `["<type>", "null"]` unions. It is passed verbatim to the API.
- `extraction/prompt.md`: only the text after the `---` separator is sent as the system
  prompt. Keep it in sync with the schema and the rubric map.
- Extraction model is `claude-opus-5` with `fallbacks: "default"`
  (beta `server-side-fallback-2026-07-01`). Always check `stop_reason == "refusal"`.
- The extractor must never guess: unreadable → null + an `uncertain_fields` entry with a
  Hebrew validation question. Validation questions are user-facing WhatsApp text.
- When a new sample image shows a field or value not in `docs/rubric-map.md`, update the
  rubric map, the schema, and the prompt together.
- No comments in code files.
- `samples/` contents (real customer data) are gitignored except `.gitkeep` and README.
