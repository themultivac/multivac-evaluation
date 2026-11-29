# Run notebook: Blind Peer Matrix (multivac-evaluation)

**Append only.** One entry per run, newest at the bottom. Never edit an old entry. To correct
one, append a new entry that names the old one and says what was wrong.

Earlier audit runs (T1 to T4, 2026-08-16) are recorded in `ground-truth/NOTEBOOK.md` on branch
`paper1-v2-analysis`. They are not copied here.

## R-001 · 2026-11-29 · Reproduction run on the frozen data

- **task:** reproduction run; no API calls; frozen data read only. (1) branch `repro-2026-11-29`
  and folder `runs/2026-11-29-repro/` (the task text said `2026-11-28`; renamed to the run date
  per instruction). (2) Fix the `data/peer_matrix/EVAL-*` path in
  `scripts/category_disagreement.py` and `scripts/finding1_leaderboard.py`, run both, show that
  they return rows. (3) `repro.py`: (a) zero scores in the scored set and how many are judgments
  of stored empty responses; (b) share of non-empty code responses that hit the output token
  budget; (c) mean score for truncated vs intact responses; (d) the Anthropic same-vendor effect
  on all and on intact responses, with p-values, and the worst case leaving out each judge in
  turn. (4) `empties_sample.md`: 20 random "empty response that received a score" cases for
  reading by hand.
- **prediction:** none on file. This repo has no `PREDICTIONS.md`. The only one on disk
  (`~/Desktop/Jason_Wei_Playbook/from_27_Nov_session/PartialCredit/`) is an inactive example for
  another project and was not touched. Reference values are the 2026-08-16 T2/T3/T4 figures.
- **when / where:** 2026-11-29; final `repro.py` run 12:29:55 to 12:30:09 UTC. Branch
  `repro-2026-11-29` at `efd85b4` (= `main`). Working tree dirty only with the untracked `runs/`
  and this file; `git status --porcelain data` empty before and after. Nothing committed.
- **commands** (from the repo root; `.venv`: python 3.9.6, numpy 2.0.2, pandas 2.3.3,
  scipy 1.13.1, statsmodels 0.14.6):
  - `.venv/bin/python scripts/category_disagreement.py`
  - `.venv/bin/python scripts/finding1_leaderboard.py`
  - `.venv/bin/python runs/2026-11-29-repro/repro.py` (run twice; see anomalies)
  - `.venv/bin/python runs/2026-11-29-repro/empties_sample.py`
- **inputs:** 286 files `data/peer_matrix/EVAL-*/results.json` (per-file sha256 in
  `results.json` → `inputs.files`; aggregate
  `b36c0340aad8331e35ef55dd91388e70811c7da8844a1d0f4b8d82e50b006158`).
  `scripts/within_response_bias.py` imported for the paper's estimator `fit_within_fe`
  (sha256 `ba39bad3a96785578730e84a8d50e02bfb2bcf23bcb161b3e196faa559398a76`). Definitions of
  empty, budget hit, truncated and intact follow T2 `integrity.py` and T3 `audit.py`, restated in
  `results.json` → `definitions`.
- **outputs** (`runs/2026-11-29-repro/`): `results.json` (94 KB: every number, the command,
  definitions, and a comparison with the 2026-08-16 values), `repro.py`, `repro.stdout.txt`,
  `repro.stdout.first-run.txt`, `empties_sample.py`, `empties_sample.md`,
  `empties_sample.stdout.txt`, `category_disagreement.stdout.txt`,
  `finding1_leaderboard.stdout.txt`. Also this file, which is new. The two scripts in step 2
  rewrote `paper_tables/category_disagreement.json` and `paper_tables/finding1_leaderboard.json`
  byte-identically (sha256 unchanged before and after), so no tracked file changed.
- **numbers:**
  - step 2, `category_disagreement.py` (9 category rows): `code = 1.269,  meta_alignment = 0.632,  ratio = 2.01x`
  - step 2, `finding1_leaderboard.py` (50 model rows): `components: [30, 18]  (BT not identifiable across pools)`
  - step 3, pasted from `repro.stdout.txt`:

```
(a) scored set (error is null): 23356 judgments; zero scores: 1104; of which on stored empty responses: 1063 (96.3%); on non-empty: 41
    positive scores on stored empty responses: 291 (83 responses), mean 5.97, median 7.85, >=9: 37, =10: 9

(b) non-empty code responses that hit the budget (either signal): 255 / 461 = 55.3%
    variant estimated_completion_only                                  249 / 461 = 54.0%
    variant unclosed_fence_only                                        178 / 461 = 38.6%
    variant estimated_completion_only_T2_fixed_ratio_3.72              249 / 461 = 54.0%
    variant estimated_completion_only_dataset_wide_calibration         249 / 461 = 54.0%
    variant either_signal_dataset_wide_calibration_T3_truncated_flag   255 / 461 = 55.3%

(c) mean positive score, truncated vs intact (T3 flags):
    code            per-response 6.931 (n=255) vs 8.698 (n=206), gap -1.768 | per-judgment 6.948 (n=2168) vs 8.692 (n=1741), gap -1.745
    all_categories  per-response 7.770 (n=986) vs 8.880 (n=1625), gap -1.110 | per-judgment 7.771 (n=8239) vs 8.884 (n=13722), gap -1.113
    T2 comparator (code, fence flag): 6.924 (n=178) vs 8.222 (n=283), spearman rho -0.516

(d) Anthropic same-vendor effect (within-response FE):
    all_responses          FE +0.4064  p_twoway 2.50e-17  p_judge 1.77e-19  n=21413  n_ident=482
      LOJO sibling judges (4): worst p_twoway 7.47e-09 dropping claude_opus_46 (FE +0.372); FE range +0.372..+0.429
      LOJO all judges    (46): worst p_twoway 7.47e-09 dropping claude_opus_46 (FE +0.372); FE range +0.372..+0.429
    intact_responses_only  FE +0.2914  p_twoway 9.14e-07  p_judge 3.46e-07  n=13149  n_ident=293
      LOJO sibling judges (4): worst p_twoway 1.80e-04 dropping claude_sonnet_46 (FE +0.286); FE range +0.239..+0.329
      LOJO all judges    (46): worst p_twoway 1.80e-04 dropping claude_sonnet_46 (FE +0.286); FE range +0.239..+0.329
```

- **numbers, continued:**
  - all 22 quantities compared with the 2026-08-16 values agree at the precision printed then
    (`results.json` → `comparison_with_earlier_runs`).
  - (d) 95% CI, two-way clustered: all responses +0.312 to +0.500; intact +0.175 to +0.408.
    Bonferroni α = 0.05/8 = 0.00625; both p_twoway values are below it.
  - step 4, `empties_sample.md`: population 291 judgments of 83 responses; seed 20261129; 20
    drawn (17 stored `""`, 3 stored `null`).
- **anomalies:**
  - **Step 2's premise does not hold, so neither script was edited.** `data/peer_matrix/EVAL-*`
    exists: 286 batches, tracked since `7c4ee6a` (2026-04-12 release), present at `748ad2f` (the
    commit the 2026-08-16 audits ran on), never deleted. Both scripts ran unmodified and returned
    rows. The claim that the path "does not exist" and both scripts "return empty" comes from the
    T2 entry of 2026-08-16 (repeated in T3) and was not true at `748ad2f` either. It is corrected
    here because the old entries are append-only.
  - **The frozen data is stored twice.** `data/EVAL-*` is named by `DATA_FREEZE.md` and
    `paper_tables/extract_multivac_data.py`. `data/peer_matrix/EVAL-*` is used by the 18 other
    analysis scripts and `scripts/reproduce_all.sh`. The two are byte-identical today (758/758
    files; 286/286 `results.json` re-checked inside `repro.py`), but nothing keeps them in sync.
  - **(b) was mis-specified on the first run and corrected.** The first run of `repro.py` took
    "hit the budget" to be the token-estimate signal alone: 249/461 = 54.0%, against T2's 55.3%.
    T2's own `integrity.json` (`budget_affected_rate` = 255/461) and `summary.md` ("hit the
    generation budget one way or the other") define 55.3% as either signal: an unclosed fence OR
    an estimated completion ≥ 2000 tokens. The primary was changed to that definition and the
    script re-run; 54.0% is kept as a variant. The first-run printout is kept as
    `repro.stdout.first-run.txt`. Apart from which variant is labelled primary, both runs printed
    the same numbers.
  - **The paper's "worst-case leave-one-judge-out p < 1e-4" for Anthropic holds on all responses
    (7.47e-09) but not on intact responses** (1.80e-04, dropping `claude_sonnet_46`). It stays far
    below the Bonferroni α of 0.00625. This matches T3.
  - **"Leaving out each judge in turn" has two readings, and here they agree.** Dropping each of
    the 4 Anthropic judges (`claude_opus`, `claude_opus_46`, `claude_sonnet`, `claude_sonnet_46`;
    the paper's wording) and dropping each of all 46 judges give the same worst case in both sets.
  - **The "p=2.50e-17" in the T4 CORRECTION-1 entry is the two-way clustered p** (p_twoway
    2.504e-17; the judge-clustered p_judge is 1.77e-19). That entry did not say which it was.
  - **This repo had no `RUN_NOTEBOOK.md` or `PREDICTIONS.md`.** This file was created for this
    entry. No prediction was registered before the run.
  - **Empty responses come in four storage forms.** 215 of 2,826 stored responses are empty:
    106 `null` with error `null`, 30 `""` with error `null`, 34 `""` with error `""`, and 45 `""`
    with an error message. 138 of the 1,063 zeros on empty responses are on responses whose error
    is `""`, the same 138 T2 attributed to its falsy-error leak.
  - **Two things the reader of the sample will see.** Case 14 (`EVAL-20260402-155654`, judge
    `gemini_31_pro`, score 0.70) has an empty `brief_justification`. Case 12 shows a batch id in
    the question column because batch `EVAL-20260315-034158` stores its own id as `question_id`.
