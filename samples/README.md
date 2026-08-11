# samples

The data flywheel. Everything here is real customer data — it is gitignored and stays
local.

- `raw/` — original order-page photos, named `YYYYMMDD-HHMMSS_<sender>_<id>.<ext>`
  when they arrive via the webhook. Manually collected photos: any name, but keep one
  order per file set and add the date.
- `extracted/` — model output, `<image-stem>.json`, exactly as the extractor produced it.
- `corrected/` — the same payload after a human confirmed/fixed it (via WhatsApp
  validation replies or manual review). This is the gold dataset for evals and prompt
  tuning. Same filename as in `extracted/`.

Seed task: the 2026-08-11 WhatsApp batch contained at least 4 form types
(SAGAM classic ×1, Unica ×1, SAGAM lens order ×1, Rx card ×1, plus one non-order page).
Save those originals here as the first samples.
