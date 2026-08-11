# Rubric Map — Optical Order Forms

Field inventory ("rubrics") derived from real order pages received via WhatsApp.
This document is the living catalog of every field, its possible values, and how it is
marked on paper (checkbox / circle / free text). Update it every time a new sample
teaches us a new field or value.

Sample count so far: 4 order-form types (one with a printed variant) + 1 non-order page
(2026-08-11). `sagam_lens_order` has two printed revisions: the SAGAM-only layout (C1)
and an optoVision / BAR VISION co-branded layout (C2).

---

## Document classification

Every incoming image is first classified as one of:

| `form_type` | Description | Identifying features |
|---|---|---|
| `sagam_classic_order` | SAGAM "מוצרי אופטיקה" order form | Blue SAGAM logo, RTL layout, Rx grid with Dec + Special Base columns, גלם row (1.50–1.74, Blue light PROTECT) |
| `sagam_lens_order` | SAGAM "טופס הזמנת עדשות" (two printed variants: SAGAM-only; optoVision / BAR VISION co-branded) | Lens-family checkbox catalog (Challenge, Perfect, Indoor Fit, Orgalit…), lens-shape tracing grid with T/N markers |
| `unica_order` | SAGAM × Unica "דף הזמנה" | Unica logo, אינדקס 1.60/1.67 checkboxes, פרטי דגם Unica section (שם צורה / מספר פרינט / דגם מסגרת) |
| `rx_card` | Small printed Rx card (English) | "Rx DISTANCE / near" tables with sph/cyl/ax/pd/b columns |
| `not_an_order` | Anything else (e.g. a handwritten weekly schedule was received in the same batch) | — reply politely that it isn't an order page |
| `unknown` | Cannot classify confidently | triggers a validation message |

---

## Form type A — `sagam_classic_order`

**Header fields** (free text):
- מספר הזמנה (order number)
- תאריך (date — handwritten, formats seen: `9/8/26`)
- שם אופטיקה (optician / store name)
- שם לקוח (customer name)
- Corner annotation (unstructured): e.g. "הוזמן ע\"י …" (ordered by)

**Rx grid** — rows R / L, columns:
`Sph` · `Cyl` · `Axis` · `Add` · `Prism` · `Base` · `Dec` · `Special Base`
- Values seen: `PL` (plano), signed decimals (`-0.75`, `+2.00`), axis integers.
- Add is often written once spanning both rows → applies to both eyes.

**Measurements grid** — rows R / L:
- `P.D. רחוק` (far PD, per eye — e.g. 32/32)
- `P.D. קרוב` (near PD)
- `גובה סגמנט` (segment height — e.g. 24/24)
- `ברגים` (drilled/screw mount — X mark)
- `ניילון` (nylon/semi-rimless — X mark)
- `רגילה` (regular full rim — X mark)
- מסגרת sub-rows: `מדף` (stock) / `ייצור` (production)
- Lens design row: `פרוגרסיב / ביפוקל / משרדי` — one circled (sample: משרדי)

**Material row (גלם)** — circle any that apply:
`Q Change` · `TR` · `IMPACT` · `Blue light PROTECT` · index `1.74 / 1.67 / 1.60 / 1.56 / 1.50`
(sample: Blue light PROTECT + 1.60 circled)

**Right block** (free text + checkboxes):
- `סוג העדשה` — free text (sample: "INDOOR")
- `קוטר` (diameter)
- `תכנון` (design)
- `הוראות מיוחדות`: ☐ עובי בטיחות · ☐ דק סכין · ☐ עובי ניילון

**Left block**:
- `צבע` (tint color): ☐ אפור · ☐ חום · ☐ ירוק · ☐ אחר · ☐ לפי דוגמא · ☐ U.V · ☐ מדורג
- `ציפויים` (coatings): ☐ LT · ☐ מראה · ☐ נס צביע · ☐ נס יהלום · ☐ Clear

**הערות** (notes, free text) — frequently used for frame dimensions, e.g.:
`רוחב = 56`, `אורך = 39`, `גשר = 17`

---

## Form type B — `unica_order` (SAGAM × Unica דף הזמנה)

**Header**: שם האופטיקה · מספר לקוח · שם לקוח/ה · תאריך

**Rx grid** — R / L: `Sph` · `Cyl` · `Axis` · `Add` · `Prism` · `Base`
(sample: R +0.25 −1.50 90 1.75 · L +0.75 −1.75 86 1.75)

**Measurements** — R / L: `P.D רחוק` · `P.D קרוב` · `גובה סגמנט`
(sample: 33/33 · 32/32 · 30/30)

**אינדקס**: ☐ 1.60 · ☐ 1.67 — note printed on form: כל העדשות כוללות ציפוי LT

**סוג עדשה** (one checked, with sub-options):
- ☐ חד מוקדי (single vision)
- ☐ Protect
- ☐ מולטיפוקל + סוג: ___ (free text)
- ☐ משרדיות + סוג: ___ (free text — sample: "קלאסיק + AR", partly hard to read)
- ☐ Transition → Gray / Brown
- ☐ Photo Active → Green / Blue / Purple / Pink / Gray / Brown
- צבע: ☐ מלא / ☐ גרדל (full / gradient tint)

**פרטי דגם Unica** (model details):
- `שם צורה` (shape name — sample: "Round"; printed example: Soho Round)
- `מספר צורה` (shape number — sample: 32)
- `גודל עדשה` — S / M / L (sample: L)
- `מספר פרינט` (print number — sample: 7012; printed example: 6355)
- `דגם מסגרת`: ☐ Black · ☐ Gold · ☐ Gun (sample: Gold)
- Free-text finish notes near the section (sample: "Gold on black finishes" + additional
  hard-to-read Hebrew scribbles) → goes to `notes_freetext` + validation if relevant.

---

## Form type C — `sagam_lens_order` (טופס הזמנת עדשות)

Two printed revisions exist. C1 is the SAGAM-only layout; C2 (below) is the
optoVision / BAR VISION co-branded layout. Both normalize to the same payload.

### Variant C1 — SAGAM-only layout

**Header**: תאריך · שם החנות · שם הלקוח/ה

**Lens catalog checkboxes** (exactly one design usually selected; variant letters circled):

| Group | Designs and variants |
|---|---|
| מולטיפוקל | Challenge (S/M/L) · Perfect (S/M/L; Balance/Far/Near) · I'Vision You (S/M/L Flex; Balance/Far/Near) · Top Clear (S/L) · Sharp (S/M/L) · Extra Short (XS) · Wise (S/M/L) · O'Design You (S/M/L) · Multikid (XS) · Wise Gold (S/M/L) · Vista Pro (XS/S/M/L) |
| משרדיות (office) | Indoor Fit (Book/Pc/Room) · Perfect Office (Book/Pc/Room) · Class One · Studio |
| חד מוקדיות (SV) | Orgalit Wellness (0.5/0.8) · Orgalit Premium · Perfect 40+ (0.5/0.75/1.0/1.25) · SV ייצור |

- `סוג עדשות אחר` — free text line (sample: handwritten "אינדור ב.ל L.T 15 ל.מ" — a good
  example of free text that needs interpretation + validation)

**ציפוי** (coating) row: Tint · צבע · Index · L.T. · Hard Coat

**Rx grid** — R / L: `Sph` · `Cyl` · `Axis` · `Add` · `Pd` · `גובה` · `Prism` · `Base` (×2)
(sample: R +0.50 −1.00 75 2.25 29 24 · L +0.25 −0.75 85 2.25 29 24)

**נתונים אינדיבידואליים** (individual fit parameters):
`CVD` · `P.Angle` · `F.F.A` · `קימור (°)` · `זוית פנטוסקופית` · `מרחק (מ"מ)`

**Frame Information**:
- `סוג מסגרת` — free text (handwritten, hard to read in sample)
- `רוחב עינית` / `גובה עינית` / `רוחב נשר` (printed English: Length / Height / Bridge)
  (sample: 52 / 45 / —)
- Lens-shape **tracing grid** with T (temporal) / N (nasal) markers and a hand-drawn
  outline → capture as `has_shape_tracing: true`; the drawing itself can't be encoded.
- `קוטר`: Ø ___ או MDM
- `עובי קצה` (edge thickness) R / L
- `הערות` (free text)

### Variant C2 — optoVision / BAR VISION layout

Sample: order 13714, dated 9-8-26 (2026-08-11 batch).

**Header differences vs C1**:
- optoVision GERMANY logo + "SAGAM / BAR VISION" title.
- Order number is a red handwritten/stamped number at the top of the page (sample:
  `13714`) → `order.order_number`.
- שם החנות (store name) → maps to `order.optician_name` (sample: "עולם העין בית הנציב").
- Dates may be crossed out and rewritten — use the rewritten value, keep the correction
  in `notes_freetext`.

**Lens catalog differences** (checkbox layout regrouped, some designs numeric-variant):

| Group | Designs and variants |
|---|---|
| optoVision מולטיפוקל | I'vision You (S/M/L Flex; מרחק קריאה; Balance/Far/Near) · O'design You (S/M/L) |
| optoVision משרדיות | Indor fit (Book/Pc/Room) |
| optoVision חד מוקדיות | Orgalit Wellness Premium (0.5/0.8, גובה אישון line) · Orgalit Premium (גובה line) |
| מולטיפוקל | Challenge (S/M/L) · Perfect (S/M/L; Balance/Far/Near) · Sharp (S/M/L) · Wise Gold (S/M/L) · Top Clear (14/18) · Wise Premium (10/14/16/18) · Multikid (14) · Wise (S/M/L) |
| משרדיות | perfect office (Book/pc/room) |
| חד מוקדיות | ייצור חד מוקדי |

Printed footnote: בעדשה אספרית המדידה היא גובה אישון פחות 2 מ"מ (aspheric: measured
height = pupil height minus 2 mm).

**ציפויים row (richer than C1)**:
`Tint` · `צבע` · `Index` (free text — sample: "CR" = CR-39 standard material) · `Clear` ·
`L.T. פנימי` · `L.T.` · `Blue Cut L.T.` · `Hard Coat` · `A.R./L.T. פנימי` ·
`Pure HT (חו"ל בלבד)` — selections are circled (sample: L.T. circled).

**Rx grid**: same columns as C1. Sample shows the implied-decimal convention:
`+125` = +1.25, `−050` = −0.50, Add `200` = 2.00 written once spanning both rows.
`PD 58` written once in a single cell = binocular PD (do NOT copy to both eyes; goes to
`measurements.pd_far_bin`). `גובה 26` written once spanning = per-eye height 26/26.

**סוג עדשות אחר** free text (sample: "Eyeclass Gold Short" with scribbled-out words —
scribbles noted in `unreadable_regions`).

**Frame Information**: סוג מסגרת free text (sample: "מלאה" — full rim);
רוחב עינית / גובה עינית / רוחב גשר (sample: 54 / 44 / 18); shape tracing grid with
hand-drawn outline; קוטר Ø/MDM; עובי קצה R/L; הערות.

---

## Form type D — `rx_card`

Small printed card, English labels, often photographed rotated.

- `Rx DISTANCE` table — R / L: `sph` · `cyl` · `ax` · `pd` · `b` (base)
- `near` table — same columns
- `P.D.` lines
- Hebrew annotations alongside (sample: "מרחוק" / "מקרוב")
- Sample values: distance R +1.25 −0.75 ax25 · L +0.50 −3.00 ax140;
  near R +3.50 −0.75 ax25 · L +2.25 −3.00 ax140; base column reads "In" (base-in) — low
  confidence, flagged for validation.

An `rx_card` alone is not an order — it supplies the prescription that a separate order
page references. The pipeline should link it to an order from the same WhatsApp
conversation when possible.

---

## Cross-form canonical mapping

All form types normalize into one payload (see `schema/order_payload.schema.json`):

| Canonical field | A (classic) | B (unica) | C (lens order) | D (rx card) |
|---|---|---|---|---|
| prescription.distance/near per eye | Rx grid | Rx grid | Rx grid | both tables |
| measurements.pd_far / pd_near | P.D. רחוק/קרוב | P.D רחוק/קרוב | Pd | pd |
| measurements.segment_height | גובה סגמנט | גובה סגמנט | גובה | — |
| lens.category | פרוגרסיב/ביפוקל/משרדי | סוג עדשה checkboxes | catalog group | — |
| lens.design_name / variant | סוג העדשה free text | סוג free text | catalog design + S/M/L etc. | — |
| lens.index | 1.50–1.74 circled | 1.60/1.67 | ציפוי Index | — |
| lens.material_options | Q Change/TR/IMPACT/Blue light | — | — | — |
| lens.coatings | ציפויים block | LT (always) + AR free text | L.T./Hard Coat | — |
| frame.eye_width/height/bridge | הערות free text | — | Frame Information | — |
| frame.supply_type | רגילה/ניילון/ברגים/מדף/ייצור | — | סוג מסגרת free text | — |
| frame.unica_* | — | פרטי דגם section | — | — |

## Free-text conventions observed (grow this list)

- `רוחב = N` / `אורך = N` / `גשר = N` in notes → frame eye width / height / bridge (mm)
- Implied decimals: 3-digit powers written without a point are hundredths — `+125` =
  +1.25, `−050` = −0.50, `200` (Add) = 2.00. Normalize to the dotted form.
- A single PD value ≥ 45 written once for both rows is a **binocular** PD (e.g. 58) →
  `measurements.pd_far_bin`; never split it per-eye and never copy it to both eyes.
- A red handwritten/stamped number at the top of a page is the order number.
- Crossed-out value with a rewrite nearby → the rewrite wins; keep the correction event
  in `notes_freetext`.
- `CR` in an Index/material box = CR-39 standard plastic (record in
  `lens.material_options` as written).
- `INDOOR` / `אינדור` → office/indoor lens design
- `ב.ל` → Blue light (blue-light filter)
- `L.T` → LT coating
- `AR` → anti-reflective coating
- `PL` → plano (Sph 0.00)
- Dates are D/M/YY, handwritten
- Hebrew handwriting for names is frequently ambiguous → always low confidence, always
  worth a validation question unless the sender confirms
