# Spec — Extraction Scoring and Correction Echo

Specified 2026-08-11; scoring method decided 2026-08-11 (condition-vector scoring,
below). Extends the Confidence Gate (see `docs/AD.md`, Functional view).
Status: specified, not built. Weights and thresholds are proposed values, provisional
until calibrated on the gold set. D8 (correction grammar) remains open.

## Behavior

Every extraction produces an order-level **score**. When the score falls below the echo
threshold, the system does not silently store the payload and does not only ask
piecemeal questions — it **echoes the entire fetched order back to the sender** as a
readable Hebrew WhatsApp message and asks for corrections. The sender either confirms
("מאושר") or replies with fixes; fixes are merged and the order is re-scored until it
clears the threshold or the round cap is hit.

## Scoring method — condition vector (decided)

The score is derived from a vector of **penalty findings**. A finding is one condition
raised on one field. Conditions:

| # | Condition | Meaning | Raised by |
|---|---|---|---|
| C1 | `unreadable` | Text cannot be read at all — the field is null and the information is absent | Model (during extraction) |
| C2 | `rubric_ambiguity` | Free text was read, but it is unclear which rubric (field) it belongs to or how to map it — e.g. "אינדור ב.ל L.T 15 ל.מ": which tokens are design / coating / diameter? | Model |
| C3 | `value_not_in_catalog` | A value was read but does not exist in the known value space — axis 200, index 1.62, a design name absent from the rubric catalog, an implausible PD | Deterministic validator in code (primary) + model (may also flag; validator dedups) |
| C4 | `ambiguous_reading` | Readable, but two plausible readings — smudged 75 vs 15, ambiguous Hebrew name letters. *Proposed addition — not in the original three; review and drop if unwanted* | Model |

C3 coming from code, not model self-report, is what catches **wrong-but-confident**
misreads on every field whose value space the rubric map defines.

### Weights (proposed — calibration knobs)

Each finding's penalty = condition base weight × field criticality multiplier.

Base weights:

| Condition | Weight | Rationale |
|---|---|---|
| C1 `unreadable` | 3.0 | Information is absent; nothing downstream can act on a null |
| C3 `value_not_in_catalog` | 2.5 | Present-but-impossible — strong evidence of a misread or a catalog gap; either way a human must look |
| C2 `rubric_ambiguity` | 2.0 | The raw text is preserved verbatim in `notes_freetext`; only the mapping is at risk — recoverable |
| C4 `ambiguous_reading` | 2.0 | A concrete best-guess exists and is quoted in the validation question |

Criticality multipliers (unchanged from the original spec):

| Class | Fields | Multiplier |
|---|---|---|
| Critical | Rx values (sph/cyl/axis/add/prism/base), PD (all), segment height, lens index | ×3 |
| Important | lens design/category, coatings, frame dimensions, customer name, form_type | ×2 |
| Auxiliary | date, optician name, ordered_by, notes, order number | ×1 |

### Calculation

```
penalty(finding) = W[condition] × M[criticality(field)]
P                = Σ penalty over all findings
score            = max(0, 1 − P / 20)
```

`20` is the normalizer (provisional): the penalty mass at which a page is considered
fully untrustworthy.

### Worked examples

| Page findings | P | Score | Band |
|---|---|---|---|
| Clean page | 0 | 1.00 | accept |
| One auxiliary ambiguity (ordered_by unclear) | 2 | 0.90 | accept |
| Customer name ambiguous (important × C4) | 4 | 0.80 | targeted questions |
| One critical smudged digit (C4 ×3) | 6 | 0.70 | targeted questions |
| One critical field unreadable (C1 ×3) | 9 | 0.55 | targeted questions |
| Critical unreadable + important ambiguity | 13 | 0.35 | full echo |
| Axis 200 (C3 ×3) + free-text mapping unclear (C2 ×2) | 11.5 | 0.43 | full echo |
| Two critical unreadables | 18 | 0.10 | full echo |

### Bands (proposed thresholds — provisional)

| Band | Condition | Action |
|---|---|---|
| Accept | score ≥ 0.85 | Store payload; send confirmation. Auxiliary-only questions ride along on the confirmation message; answers patch the gold copy |
| Targeted questions | 0.50 ≤ score < 0.85 | Ask each finding's validation question; merge answers |
| Full echo | score < 0.50 | Send the full-order echo below and ask for correction |

Intent behind the 0.50 line: one clean miss on a critical field gets one targeted
question; a critical miss **plus anything else** tips into "show me everything".

Calibration: once `samples/corrected` is large enough, re-fit weights, normalizer, and
thresholds so that every known bad extraction would have been caught while echoing no
more than ~1 in 10 clean pages.

### Value domains for C3 (provisional plausibility ranges)

| Field | Domain |
|---|---|
| sph / cyl / add | 0.25-diopter steps; sph −20..+20, cyl −10..+10, add +0.75..+3.50 |
| axis | integer 0–180 |
| PD per eye | 20–40 mm; binocular 45–80 mm |
| segment height | 10–35 mm |
| index | one of 1.50, 1.56, 1.60, 1.67, 1.74 |
| lens design / variant | must appear in the rubric catalog for the classified form type |
| frame eye width / height / bridge | 40–65 / 20–50 / 10–25 mm |

A C3 finding never blocks storing the raw reading — the value stays in the payload as
written; the finding adds a deterministic Hebrew validation question from a template
(e.g. "רשמתי ציר 200, אבל ציר חייב להיות בין 0 ל־180 — מה הערך הנכון?").

## Full-order echo message

Hebrew, WhatsApp-friendly, grouped the way an optician reads an order. Uncertain fields
are marked inline. Template (values illustrative):

```
קיבלתי את ההזמנה — זה מה שקראתי מהטופס:

📋 לקוח: ניר (ש')  |  תאריך: 9/8/26
👁 מרשם:
  R: PL | — | — | Add +2.00
  L: PL | ‎-0.75 | 10 | Add +2.00
📏 PD רחוק: 32/32 · גובה סגמנט: 24/24
🔍 עדשה: משרדי · אינדקס 1.60 · Blue light PROTECT · INDOOR
🖼 מסגרת: רוחב 56 · גובה 39 · גשר 17

❓ שם האופטיקה לא ברור לי — מה השם?

אם משהו לא נכון — כתבו את התיקון, למשל: PD ימין = 31
אם הכל נכון — השיבו "מאושר".
```

Rules:
- Only fetched (non-null) fields appear; nulls are omitted, not shown as empty.
- Every finding renders as a ❓ line using its `validation_question_he`.
- The message always ends with the correction instruction + the "מאושר" confirmation
  keyword.

## Correction round-trip

```
extract → validate (C3) → score
  accept band ───────────► store extracted; confirmation (+ aux questions if any)
  targeted band ─────────► send finding questions, state = awaiting_correction
  echo band ─────────────► send full-order echo, state = awaiting_correction
      sender "מאושר" ────► store as corrected (gold), confirm
      sender sends fixes ► merge patches (per D8) → re-validate → re-score → loop
      no reply (timeout) ► state = abandoned; payload kept as extracted-only
```

- Round cap: after 2 correction rounds without reaching the accept band, stop looping
  and flag the order for operator review (a third echo reads as nagging).
- Every message and reply is appended to the Validation Exchange entity together with
  the score after each round; the merged result writes to `samples/corrected` only via
  the forward-propagation rule (AD information view) — the extracted payload is never
  edited in place.

## D8 — Correction grammar (open; ties into AD decision D3)

- G1 Structured lines (`<שדה> = <ערך>` per line): deterministic parsing, unambiguous
  audit trail; senders must follow a format, and real WhatsApp replies often won't.
- G2 Free text through the model (reply + pending payload → field patches):
  tolerant of natural replies ("ה-PD זה 31 לא 29 ובלי ציפוי"); adds an inference step
  that can itself mis-map a correction.
- G3 Structured-first with model fallback: parse G1 lines; anything unparsed goes
  through G2 — handles both; two code paths and mixed-mode replies need dedup.

## Schema and storage impact

- `uncertain_fields` items gain a required `condition` field:
  `unreadable | ambiguous_reading | rubric_ambiguity | value_not_in_catalog`
  (model-emitted; the code validator emits its own C3 findings in the same shape and
  dedups against the model's).
- The computed score, the finding vector, and the per-round history are stored in the
  sample metadata beside the payload (`samples/extracted`), never inside the
  model-emitted payload — the model never grades its own aggregate.

## Considered and not chosen (D6 alternatives)

Model self-assessed per-field confidence (miscalibration risk, schema bloat);
two-run consistency ensemble (double cost/latency); hybrid ensemble-on-critical-fields
(bounded cost but two mechanisms). The condition vector was chosen for being
deterministic, auditable, cheap, and — via the C3 code validator — able to catch
wrong-but-confident misreads on catalog-typed fields.
