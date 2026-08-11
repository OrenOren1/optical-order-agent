# optical-order-agent

Turn WhatsApp photos of handwritten optical order forms (SAGAM / Unica) into structured
order payloads, with a human-validation loop for anything the model isn't sure about.

## Why

Orders arrive as photos of handwritten forms. Humans re-type them into the supplier
system. The goals:

1. **Extract** — photo → canonical JSON order payload (Claude vision).
2. **Learn** — collect as many real order pages as possible to map every field
   ("rubric") and every value humans actually write, including free-text conventions.
3. **Validate** — when the model is unsure (smudged digits, ambiguous Hebrew names,
   unclear circles), it sends a short Hebrew question back to the sender on WhatsApp
   instead of guessing.

## Pipeline

```
WhatsApp image → webhook → classify form type → extract payload (Claude vision,
structured output) → confident? ──yes──► store payload (samples/extracted)
                          └──no───► send validation questions back to sender,
                                    merge answers, store corrected payload
```

Every image and every human correction is kept — that corpus is what lets us keep
refining the schema, the prompt, and eventually evaluate accuracy.

## Layout

| Path | What |
|---|---|
| `docs/AD.md` | Architecture description: context / functional / information views, open decisions, risks. |
| `docs/spec-scoring.md` | Spec: extraction scoring + below-threshold full-order echo ("here's what I read — correct me or reply מאושר"). |
| `docs/rubric-map.md` | Field catalog for all 4 known form types + free-text conventions. **Update on every new form type or field.** |
| `schema/order_payload.schema.json` | Canonical payload JSON Schema. Written to be structured-outputs compatible (used directly in the API call). |
| `extraction/prompt.md` | System prompt for the vision extraction call. |
| `extraction/extract.py` | CLI extractor: `python extraction/extract.py photo.jpg` → payload JSON + validation questions. |
| `whatsapp/webhook.py` | FastAPI webhook for the WhatsApp Business Cloud API (verify + receive image → extract → reply). |
| `lambda_api/` | The identification service as an AWS Lambda + Function URL: `handler.py`, `build.sh` (Linux/arm64 zip), `deploy.sh` (role + function + URL). |
| `samples/raw` | Incoming form photos (also drop manually-collected samples here). |
| `samples/extracted` | Model output payloads, one JSON per image. |
| `samples/corrected` | Human-verified payloads (after validation replies) — the gold dataset. |

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill `.env`:
- `ANTHROPIC_API_KEY` — Claude API key.
- `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN` — from a
  Meta WhatsApp Business App (Cloud API). Point the app's webhook at
  `https://<public-host>/webhook` (ngrok works for development).

## Run

Extract from a local photo (no WhatsApp needed):

```bash
python extraction/extract.py samples/raw/some_order.jpg -o samples/extracted/some_order.json
```

Run the webhook:

```bash
uvicorn whatsapp.webhook:app --port 8000
```

## Identification API (Lambda)

The extraction step is deployable standalone as an HTTP API:

```bash
cd lambda_api
./build.sh
AWS_PROFILE=<profile> AWS_REGION=<region> \
  ANTHROPIC_API_KEY=<key> API_SHARED_SECRET=<secret> ./deploy.sh
```

`deploy.sh` creates an IAM role, a `python3.12`/arm64 function (600s timeout, 512 MB)
named `optical-order-identify`, and a public Function URL. A Function URL is used
instead of API Gateway because extraction can exceed API Gateway's 29s cap.

Request — `POST <function-url>`, header `x-api-secret: <secret>`:

```json
{"images": [{"data": "<base64 jpeg/png>", "media_type": "image/jpeg"}]}
```

Response:

```json
{
  "form_type": "sagam_classic_order",
  "needs_validation": true,
  "validation_questions": ["בשדה שם לקוח רשמתי 'ניר'. זה נכון?"],
  "payload": { "…full order payload…" }
}
```

Limits: up to 8 images per request, ~6 MB total request size (Lambda invocation cap),
auth is the shared-secret header (rotate by redeploying with a new `API_SHARED_SECRET`).

## Model

Extraction uses `claude-opus-5` with structured outputs (the payload schema is enforced
by the API) and server-side refusal fallbacks enabled (`fallbacks: "default"`), so a
rare safety-classifier decline is retried on a fallback model automatically.

## Roadmap

- [ ] Collect ≥20 real order pages per form type into `samples/raw`
- [ ] Scoring mechanism: condition-vector score (unreadable / rubric ambiguity /
      value-not-in-catalog / ambiguous reading × field weight); below threshold, echo
      the full fetched order back for correction. Method decided — implement the C3
      validator + scorer per docs/spec-scoring.md (D8 grammar still open)
- [ ] Validation-reply loop: parse the sender's WhatsApp answers and merge them into the
      payload → write to `samples/corrected`
- [ ] Conversation grouping: link an `rx_card` photo to the order photo from the same chat
- [ ] Accuracy eval: extracted vs corrected field-level diff over the gold dataset
- [ ] Output adapter: payload → the actual supplier system format (email to
      orders@sagam.co.il / digital system at myunicalist.com)
