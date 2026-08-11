# Architecture Description — optical-order-agent

Initialized 2026-08-11. This document describes the target architecture; the
**Current state** markers say what exists today. Companion docs: `README.md` (pipeline +
run instructions), `docs/rubric-map.md` (field catalog), `schema/order_payload.schema.json`
(canonical payload).

## Purpose

Optical stores send order pages — photos of handwritten SAGAM / Unica forms — over
WhatsApp. Today a human re-types them into the supplier system. The system converts each
photo into a structured order payload, and asks the sender a short Hebrew question
whenever a field cannot be read with confidence, instead of guessing.

Three goals drive the design:

1. **Extract** — photo → canonical JSON payload.
2. **Learn** — accumulate every real order page and every human correction, to map the
   full space of rubrics (fields), values, and free-text conventions humans actually use.
3. **Validate** — uncertainty is a first-class outcome: unclear → targeted WhatsApp
   question back to the sender → merged, human-confirmed payload.

## Stakeholders and concerns

| Stakeholder | Concern |
|---|---|
| Order sender (optician staff) | Fast turnaround; questions only when genuinely needed; questions answerable in one short WhatsApp reply |
| Order recipient (supplier intake) | Payload correctness — a wrong Sph/Axis produces a wrong lens |
| Operator (project owner) | Sample corpus grows safely; customer data never leaks; cost per page stays low |

## Context view

The system is a black box that exchanges messages and payloads with its environment.

**Actors and external systems**

| Actor | Exchange with the system |
|---|---|
| Order sender | Sends order-page photos and free-text messages in; receives validation questions and confirmations out (WhatsApp conversation) |
| Messaging platform | Delivers inbound media/messages via webhook; accepts outbound replies via API |
| Vision-extraction service | Receives image + extraction instructions; returns schema-conforming payload |
| Supplier order intake | Receives the finished order (email inbox / digital order system) — target, not yet built |
| Operator | Reviews samples and corrections; curates the rubric catalog |

**Controls at the boundary**

- Webhook access is gated by the platform's verify-token handshake.
- The standalone identification API is gated by a shared-secret header.
- Order pages contain customer personal data: they leave the boundary only toward the
  vision-extraction service, and are never committed to version control.

## Functional view

Elements are responsibilities, not products.

```mermaid
flowchart LR
  A["WhatsApp image"] --> B["Classify form type"]
  B --> C["Extract<br/>(Claude vision)"]
  C --> D["Catalog validation"]
  D --> E{"Score<br/>(0&ndash;1)"}
  E -->|"&ge; 0.85"| F["Accept:<br/>store + confirm"]
  E -->|"0.50&ndash;0.85"| H["Targeted questions"]
  E -->|"&lt; 0.50"| I["Full-order echo"]
  F --> G[("Gold dataset")]
  H --> J["Sender replies<br/>merge forward-only"]
  I --> J
  J -->|"re-score (max 2 rounds)"| E
  J -->|"cap reached"| K["Operator review"]
```

| Element | Responsibility |
|---|---|
| **Message Gateway** | Terminate the WhatsApp conversation: receive images and replies, send questions and confirmations, keep per-conversation threading |
| **Document Classifier** | Decide what a page is: one of the known form types, `rx_card`, `not_an_order`, or `unknown` |
| **Field Extractor** | Transcribe the page into the canonical payload; apply known free-text conventions; never guess — unreadable becomes null |
| **Confidence Gate** | Score the extraction (per-field confidence → weighted order score; see `docs/spec-scoring.md`) and route by threshold: clears → store (plus targeted questions for stragglers); below → hand the full order to the Validation Dialogue for an echo-and-correct round |
| **Validation Dialogue** | Below-threshold orders: echo the entire fetched order back to the sender in Hebrew and ask for corrections or "מאושר". Otherwise: ask the targeted open questions. Parse replies, patch the payload field-by-field, re-score, and produce the corrected (gold) payload (round-capped) |
| **Conversation Linker** | Associate pages of one logical order across messages (e.g. an `rx_card` photo that supplies the prescription for an order page sent minutes later) |
| **Sample Corpus** | Keep every raw page, every model output, and every corrected payload as an append-only dataset |
| **Rubric Curation** | Human-in-the-loop: distill new fields, values, and conventions from the corpus into the rubric map, schema, and extraction instructions |
| **Output Adapter** | Convert a confirmed payload into the supplier's intake format — target, not yet built |

**Current state (2026-08-11)**: Field Extractor + Confidence Gate exist as a CLI
(`extraction/extract.py`) and as a deployable HTTP function (`lambda_api/`). Message
Gateway exists as a webhook stub without platform credentials. Validation Dialogue,
Conversation Linker, and Output Adapter are not built. Sample Corpus and Rubric Curation
run manually via the repo layout.

## Information view

| Entity | Born | Changes | Dies |
|---|---|---|---|
| Order Page Image | Received from the sender (or dropped in manually) | Never — immutable original | Kept indefinitely (corpus) |
| Order Payload (extracted) | Produced by the Field Extractor from one image | Never — it records what the model saw | Kept indefinitely (corpus) |
| Uncertain Field | Born inside a payload when confidence is low | Resolved by a validation answer | Ends when its answer is merged |
| Validation Exchange | First question or full-order echo sent for a payload | Accumulates question/answer and echo/correction turns, plus the score after each round | Ends on confirmation ("מאושר"), full resolution, round-cap escalation to the operator, or sender abandonment |
| Corrected Payload (gold) | Extracted payload + merged human answers | Only via further explicit corrections | Kept indefinitely (evaluation set) |
| Rubric Catalog | Seeded from first samples | Grows with every new field/value/convention observed | Never |
| Finished Order | Confirmed corrected payload accepted for the supplier | Never after submission | Owned downstream by the supplier system |

**Integrity rules**

- *Uniqueness*: one extracted payload per image; corrected payloads reference the image
  and extraction they correct.
- *Never-stored*: customer data (images, payloads) never enters version control and is
  never sent to any destination other than the vision-extraction service and the sender's
  own conversation.
- *Propagation*: corrections flow forward only — extracted payloads are never edited in
  place; the corrected store is the only merge target.
- *Append-only*: the sample corpus only grows; no overwrites, no deletions as part of
  normal operation.
- *Naming*: extracted and corrected payloads carry the source image's identifier.

**Permission overlay**

| Data | Who may read | Who may write |
|---|---|---|
| Raw images + payloads (customer data) | Operator; vision-extraction service (transient) | Message Gateway / Field Extractor only |
| Rubric catalog, schema, prompts | Public repo readers | Operator |
| Platform + API credentials | Runtime only (env) | Operator |

## Deployment view — current state

- Local: Python CLI + FastAPI webhook (dev via tunnel).
- Cloud: one serverless function (`optical-order-identify`, python3.12/arm64, 600s,
  Function URL because the extraction call can exceed the 29s gateway cap), built but
  **not deployed** — hosting account undecided.
- Extraction model: `claude-opus-5`, structured outputs (schema enforced by the API),
  server-side refusal fallbacks enabled.

## Open decisions

Presented as equal options; none chosen yet.

**D1 — Hosting account for the cloud function**
- Personal AWS account: clean separation from work accounts; new account setup + billing overhead.
- Existing personal infrastructure elsewhere: less new setup; mixes projects in one place.

**D2 — WhatsApp connectivity**
- Meta Cloud API direct: no per-message vendor margin; requires Meta Business app setup, webhook hosting, token lifecycle.
- Business Solution Provider (e.g. Twilio): faster onboarding, sandbox available; ongoing per-message cost, extra vendor in the data path (customer data transits the BSP).

**D3 — Validation-reply merge**
- Deterministic patch: each question carries its `field_path`; the reply patches exactly that field. Predictable, auditable; struggles when the sender answers several questions in one free-form message.
- Model-mediated merge: the reply plus pending questions go through the model to produce patches. Handles free-form multi-answers; adds a second inference step and a second place to be wrong.

**D4 — Conversation grouping (rx_card ↔ order page)**
- Time-window heuristic within a chat: simple, no state model; wrong when two orders arrive close together.
- Explicit session state per chat (open order awaiting parts): correct pairing and resumable; requires conversation state storage and expiry rules.

**D5 — Corpus storage once volume grows**
- Stay on filesystem layout: zero infra, works with current tooling; single-machine, no concurrent writers, backup is manual.
- Object store + index (e.g. bucket + table): durable, multi-writer, queryable; infra to provision and secure, ties into D1.

**D6 — Scoring method — DECIDED 2026-08-11**: condition-vector scoring. Findings are
(condition × field) pairs — `unreadable`, `rubric_ambiguity`, `value_not_in_catalog`
(raised by a deterministic code validator against the rubric catalog), plus proposed
`ambiguous_reading` — each weighted by condition and field criticality. Full definition,
weights, and formula in `docs/spec-scoring.md`.

**D7 — Aggregation and banding — formula decided, values provisional**:
`score = max(0, 1 − Σ(W×M)/20)`, three bands (accept ≥ 0.85 / targeted questions /
full-order echo < 0.50). Weights, normalizer, and thresholds are calibration knobs to
re-fit on the gold set.

**D8 — Correction-reply grammar** (ties into D3; detail in `docs/spec-scoring.md`)
- Structured `שדה = ערך` lines: deterministic parsing; senders won't always follow a format.
- Free text through the model: tolerant of natural replies; adds an inference step that can itself mis-map.
- Structured-first with model fallback: handles both; two code paths.

## Risks

- **Wrong-but-confident extraction** — a misread digit that never reaches validation is
  the worst failure (wrong lens manufactured). Mitigation: never-guess rule, gold-set
  accuracy eval (roadmap), and biasing toward validation questions for digits.
- **Sample scarcity** — rubric coverage is only as good as the corpus; current corpus is
  a handful of pages. Mitigation: the Learn goal — actively collect ≥20 pages per form type.
- **Handwritten Hebrew names** — systematically ambiguous; policy is to always validate
  names unless unambiguous.
- **New form variants** — suppliers print new revisions (seen already: optoVision /
  BAR VISION variant of the lens-order form). The classifier must prefer `unknown` over
  forcing a known type; every new variant gets folded into the rubric map.
