# Multivac Dataset Freeze

This directory contains the frozen dataset of the Blind Peer Matrix
evaluation, a completed project (see `../README.md`).

## Dataset Details

- **Freeze cutoff:** April 3, 2026 (timestamp of the latest EVAL batch)
- **Tables generated:** April 12, 2026
- **Total evaluation batches:** 286 (all EVAL-* prefixed directories)
- **Unique questions:** 198
- **Unique models:** 55
- **Category pools:** 9 (code, analysis, communication, reasoning,
  meta_alignment, edge_cases, SLM, MiniMax, Qwen)

## Judgment Counts

- **Total judgment slots:** 27,540
- **Parsed successfully (`error is None`):** 23,356
- **Usable-scored (analysis set, score > 0):** 22,252
- **Self-excluded (intentional matrix diagonal):** 2,781
- **Genuine judge failures (parse/API errors):** 1,403

The `meta_analysis.valid_judgments` field sums to 22,254 (= 22,252 usable-scored
plus 2 pre-clamp score>10 rows), which is the figure previously published as
"valid." The earlier label "5,286 self-excluded" was the mislabelled complement
27,540 − 22,254; the real self-exclusion count is **2,781**. Run
`../scripts/count_reconciliation.py` for the exact breakdown.

## Reproduction

To reproduce these numbers, run from the repository root:

```bash
python scripts/count_reconciliation.py
```

It recounts every judgment slot from the `results.json` files, prints the
full breakdown, and writes `results/count_reconciliation.json`. Expected
values:

| Metric                       | Value  |
| ---------------------------- | ------ |
| Total judgment slots         | 27,540 |
| Parsed (`error is None`)     | 23,356 |
| Usable-scored (analysis set) | 22,252 |
| Self-excluded (diagonal)     |  2,781 |
| Judge failures (parse/API)   |  1,403 |
| Evaluation batches           |    286 |

The older `extract_multivac_data.py` (in `results/` and `evaluation_framework/`)
predates the 13 July 2026 count correction: its `valid_judgments` (22,254) and
`self_excluded` (5,286) fields use the old definitions. Use
`count_reconciliation.py` for these counts.

## Scope

This directory contains *only* the frozen dataset. Post-freeze
experiments are deliberately excluded to keep the reported results
reproducible against a fixed snapshot. Excluded batch types:

- `ENT-BATCH-*` — Cohere enterprise evaluation (April 26, post-freeze)
- `FRONTIER-Q1-*` — Q1 2026 frontier model fill (April 28, post-freeze)
- `PHYSICS-SYNTH-*` — Physics synthesis protocol (a separate project)
- `H2H-BATCH-*`, `GEMMA4-*`, `OPUS47-*`, `MINIMAX-*`, `QWEN-*`, `SLM-*` — head-to-head and specialty batches not part of the peer-matrix dataset

These experiments are tracked separately from this frozen set.

## Directory Structure

Each `EVAL-*` batch contains:

- `results.json` — full evaluation results, including the `judgments` array
  and per-batch `meta_analysis` field
- `report.md` — human-readable summary (may be empty for some batches)
- `model_metadata.json` — model configuration (present in most batches)
- `summary.json` — batch-level summary statistics (present in some batches)

Per-question and raw-response subdirectories (`per_question/`,
`per_contestant/`, `raw_responses/`) have been excluded from the public repo
for size reasons. All reported numbers are derived from `results.json`
files, which contain everything needed for verification.

## Stability

This dataset is intended to remain static. Any future revision that
changes these numbers will come with a new DATA_FREEZE date and a
corresponding commit in this repository.

## Note on `model_metadata.json`

This file is present in batches from approximately April 2026 onward
(when the metadata-emission feature was added to the eval pipeline) and
absent from earlier batches (February and March 2026). All reported
numbers are derived from `results.json`, which is present in every
batch and contains everything needed for verification. The presence or
absence of `model_metadata.json` does not affect reproducibility.
