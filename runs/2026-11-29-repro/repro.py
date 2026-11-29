#!/usr/bin/env python3
"""
Reproduction run -- Blind Peer Matrix, 2026-11-29.

No API calls and no network access. Reads only the frozen dataset,
data/peer_matrix/EVAL-*/results.json (opened read-only), and imports the paper's
own same-vendor estimator from scripts/within_response_bias.py. Writes
results.json next to this file and nothing else.

Run from the repository root:

    .venv/bin/python runs/2026-11-29-repro/repro.py

Computes
  (a) zero scores in the scored set, and how many of them are judgments of
      stored empty responses
  (b) share of non-empty code responses that hit the output token budget
  (c) mean score for truncated vs intact responses
  (d) the Anthropic same-vendor effect on all responses and on intact responses
      only, with p-values, and the worst case when leaving out each judge in turn

Definitions follow the 2026-08-16 audits so every number is like-for-like with
what was reported then (ground-truth/NOTEBOOK.md on branch paper1-v2-analysis:
T2 integrity.py sections 1-2, T3 audit.py flag_truncation / analysis_set / lojo).
Each definition is restated in results.json["definitions"].
"""

import datetime
import glob
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict

import numpy as np
import pandas as pd
import scipy
import statsmodels
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA_DIR = os.path.join(REPO, "data", "peer_matrix")
MIRROR_DIR = os.path.join(REPO, "data")       # data/EVAL-* holds a second copy
OUT = os.path.join(HERE, "results.json")

sys.path.insert(0, os.path.join(REPO, "scripts"))
import within_response_bias as wrb            # noqa: E402  the paper's Finding 2 estimator

GEN_CAP = 2048              # engine/multivac.py GENERATION_PARAMS max_tokens (T2 s1a)
EXHAUST_THRESHOLD = 2000    # T2 s1b: estimated completion >= 2000 tokens = budget hit
T2_CHARS_PER_TOKEN = 3.72   # ratio T2 hard-coded for imputation; recomputed from data here
FAMILY = "anthropic"
DIMS = ("correctness", "completeness", "clarity", "depth", "usefulness")
FENCE_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})[ \t]*([^\n`]*)$")   # T1/T2/T3, verbatim


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def git(*args):
    try:
        return subprocess.run(["git", "-C", REPO, *args], capture_output=True,
                              text=True, check=True).stdout.rstrip("\n")
    except Exception as exc:   # pragma: no cover - recorded, not fatal
        return "<git failed: %s>" % exc


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean(o):
    """Make the results tree JSON-safe (numpy scalars -> Python, NaN -> None)."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        o = float(o)
        return None if math.isnan(o) else o
    return o


def has_unclosed_fence(text):
    """True if any ``` or ~~~ fence is opened and never closed. Verbatim from T2/T3."""
    lines = text.split("\n")
    i, n, res = 0, len(lines), False
    while i < n:
        m = FENCE_RE.match(lines[i])
        if not m:
            i += 1
            continue
        ch, ln = m.group(2)[0], len(m.group(2))
        i += 1
        closed = False
        while i < n:
            m2 = FENCE_RE.match(lines[i])
            if m2 and m2.group(2)[0] == ch and len(m2.group(2)) >= ln \
                    and not m2.group(3).strip():
                closed = True
                i += 1
                break
            i += 1
        if not closed:
            res = True
    return res


# ----------------------------------------------------------------------------
# load (shared with empties_sample.py)
# ----------------------------------------------------------------------------
def load():
    """Read every frozen batch once.

    Returns (responses, judgments, question_chars, inputs):
      responses  {(evaluation_id, model_key): row}  one per stored response
      judgments  [row, ...]                          one per judgment slot
      inputs     {repo-relative path: sha256}        every file read
    """
    responses, judgments, qchars, inputs = {}, [], {}, {}
    for p in sorted(glob.glob(os.path.join(DATA_DIR, "EVAL-*", "results.json"))):
        with open(p, "rb") as f:
            raw = f.read()
        inputs[os.path.relpath(p, REPO)] = hashlib.sha256(raw).hexdigest()
        ev = json.loads(raw)
        eid = ev["evaluation_id"]
        qid = ev.get("question_id") or eid
        cat = ev.get("category")
        qtext = ev.get("question_text") or ""
        qchars[qid] = len(qtext)
        for r in ev.get("responses", []):
            stored = r.get("response")
            body = stored or ""
            key = (eid, r.get("model_key"))
            if key in responses:
                raise SystemExit("duplicate stored response %s" % (key,))
            responses[key] = {
                "evaluation_id": eid, "question_id": qid, "category": cat,
                "question_text": qtext,
                "model_key": r.get("model_key"), "model_name": r.get("model_name"),
                "stored_response": stored,
                "empty": len(body.strip()) == 0,
                "tokens_used": r.get("tokens_used"),
                "generation_time_ms": r.get("generation_time_ms"),
                "error": r.get("error"),
                "fence_truncated": has_unclosed_fence(body) if body else False,
            }
        for j in ev.get("judgments", []):
            judgments.append({
                "evaluation_id": eid, "question_id": qid, "category": cat,
                "judge_key": j.get("judge_key"), "judge_name": j.get("judge_name"),
                "respondent_key": j.get("respondent_key"),
                "respondent_name": j.get("respondent_name"),
                "weighted_score": float(j.get("weighted_score") or 0.0),
                "dims": {d: j.get(d) for d in DIMS},
                "justification": j.get("brief_justification"),
                "error": j.get("error"),
            })
    return responses, judgments, qchars, inputs


def in_scored_set(j):
    """Every parsed judge decision: error is null (self-judgments and failures carry one)."""
    return j["error"] is None


def stored_kind(r):
    s = r["stored_response"]
    return "null" if s is None else ("empty_string" if s == "" else
                                     ("whitespace_only" if not s.strip() else "text"))


def error_kind(e):
    return "null" if e is None else ("empty_string" if e == "" else "message")


# ----------------------------------------------------------------------------
# truncation flags
# ----------------------------------------------------------------------------
def prompt_tokens(resps, qchars, k_override=None):
    """T2/T3 prompt-token calibration over `resps`.

    tokens_used is usage.total_tokens (prompt + completion). A response that ends
    inside an unclosed fence used the whole 2048-token completion budget, so
    tokens_used - 2048 is its prompt size. prompt_tokens(q) = median of that over
    q's fence-truncated responses with tokens_used > 2048; questions with none are
    imputed as question_chars / k, k = median(question_chars / prompt_tokens) over
    the directly estimated questions (or k_override, to mirror T2's fixed 3.72).
    """
    byq = defaultdict(list)
    for r in resps:
        byq[r["question_id"]].append(r)
    direct = {}
    for q, rows in byq.items():
        tr = [(r["tokens_used"] or 0) - GEN_CAP for r in rows if r["fence_truncated"]]
        tr = [t for t in tr if t > 0]
        if tr:
            direct[q] = float(np.median(tr))
    k_fit = float(np.median([qchars[q] / direct[q] for q in direct]))
    k = k_override if k_override is not None else k_fit
    est = {q: direct.get(q, qchars[q] / k) for q in byq}
    return est, direct, k_fit


def budget_hit(r, est):
    """Non-empty and estimated completion tokens >= 2000 (T2 s1b)."""
    return (not r["empty"]) and \
        ((r["tokens_used"] or 0) - est[r["question_id"]]) >= EXHAUST_THRESHOLD


# ----------------------------------------------------------------------------
# (a) zero scores
# ----------------------------------------------------------------------------
def part_a(responses, judgments):
    kinds = Counter()
    for j in judgments:
        e = j["error"]
        kinds["self" if e == "self_judgment_excluded" else
              ("null" if e is None else ("empty_string" if e == "" else "message"))] += 1
    scored = [j for j in judgments if in_scored_set(j)]

    def resp(j):
        return responses[(j["evaluation_id"], j["respondent_key"])]

    zeros = [j for j in scored if j["weighted_score"] == 0]
    z_empty = [j for j in zeros if resp(j)["empty"]]
    pos_empty = [j for j in scored if j["weighted_score"] > 0 and resp(j)["empty"]]
    ps = np.array([j["weighted_score"] for j in pos_empty])

    empties = [r for r in responses.values() if r["empty"]]
    judged_keys = {(j["evaluation_id"], j["respondent_key"]) for j in scored}
    return {
        "anchors": {
            "judgment_slots": len(judgments),
            "self_judgment_excluded": kinds["self"],
            "judge_failures_total": kinds["message"] + kinds["empty_string"],
            "judge_failures_with_error_message": kinds["message"],
            "judge_failures_with_empty_string_error": kinds["empty_string"],
            "scored_set": len(scored),
            "scored_set_positive": sum(1 for j in scored if j["weighted_score"] > 0),
            "scored_set_all_non_self": all(j["judge_key"] != j["respondent_key"] for j in scored),
        },
        "zero_scores_in_scored_set": len(zeros),
        "zero_scores_on_stored_empty_responses": len(z_empty),
        "zero_scores_on_stored_empty_share": len(z_empty) / len(zeros),
        "zero_scores_on_non_empty_responses": len(zeros) - len(z_empty),
        "zero_scores_on_empty_by_stored_value": dict(Counter(stored_kind(resp(j)) for j in z_empty)),
        "zero_scores_on_empty_by_response_error_field":
            dict(Counter(error_kind(resp(j)["error"]) for j in z_empty)),
        "stored_empty_responses": {
            "n": len(empties),
            "of_all_stored_responses": len(responses),
            "by_stored_value_x_response_error_field":
                dict(Counter("%s / %s" % (stored_kind(r), error_kind(r["error"])) for r in empties)),
            "n_with_at_least_one_scored_judgment":
                sum(1 for r in empties if (r["evaluation_id"], r["model_key"]) in judged_keys),
        },
        "positive_scores_on_stored_empty_responses": {
            "n": len(pos_empty),
            "n_distinct_responses": len({(j["evaluation_id"], j["respondent_key"]) for j in pos_empty}),
            "mean": float(ps.mean()), "median": float(np.median(ps)),
            "n_at_least_9": int((ps >= 9.0).sum()), "n_equal_10": int((ps == 10.0).sum()),
            "top_judges": [{"judge_key": k, "n": n}
                           for k, n in Counter(j["judge_key"] for j in pos_empty).most_common(5)],
            "note": "error is null and score > 0, so all of these sit inside DATA_FREEZE.md's "
                    "22,252 usable-scored judgments",
        },
    }


# ----------------------------------------------------------------------------
# (b) code-pool budget hits
# ----------------------------------------------------------------------------
def part_b(responses, qchars, est_all):
    code = [r for r in responses.values() if r["category"] == "code"]
    ne = [r for r in code if not r["empty"]]
    est_c, direct_c, k_c = prompt_tokens(code, qchars)
    est_c372, _, _ = prompt_tokens(code, qchars, k_override=T2_CHARS_PER_TOKEN)
    hit = [budget_hit(r, est_c) for r in ne]
    fence = [r["fence_truncated"] for r in ne]
    n = len(ne)

    def share(flags):
        k = int(sum(flags))
        return {"n": k, "of": n, "share": k / n, "share_pct": 100.0 * k / n}

    either = [h or f for h, f in zip(hit, fence)]
    return {
        "primary": {**share(either),
                    "definition": "non-empty code responses that hit the generation budget by either "
                                  "signal: an unclosed fence, or an estimated completion >= 2000 tokens "
                                  "(code-pool calibration). This is T2's budget_affected_rate "
                                  "('hit the generation budget one way or the other')."},
        "variants": {
            "estimated_completion_only": share(hit),
            "unclosed_fence_only": share(fence),
            "estimated_completion_only_T2_fixed_ratio_3.72": share([budget_hit(r, est_c372) for r in ne]),
            "estimated_completion_only_dataset_wide_calibration": share([budget_hit(r, est_all) for r in ne]),
            "either_signal_dataset_wide_calibration_T3_truncated_flag":
                share([budget_hit(r, est_all) or r["fence_truncated"] for r in ne]),
        },
        "detector_agreement": {
            "both": sum(1 for h, f in zip(hit, fence) if h and f),
            "fence_only": sum(1 for h, f in zip(hit, fence) if f and not h),
            "budget_only": sum(1 for h, f in zip(hit, fence) if h and not f),
            "neither": sum(1 for h, f in zip(hit, fence) if not h and not f),
        },
        "code_pool": {"batches": len({r["evaluation_id"] for r in code}),
                      "stored_responses": len(code), "empty": len(code) - n, "non_empty": n},
        "calibration_code_pool": {
            "questions": len(est_c), "questions_direct": len(direct_c),
            "questions_imputed": sorted(q for q in est_c if q not in direct_c),
            "question_chars_per_prompt_token_median": k_c,
            "T2_hard_coded_ratio": T2_CHARS_PER_TOKEN,
        },
    }


# ----------------------------------------------------------------------------
# (c) truncated vs intact scores
# ----------------------------------------------------------------------------
def part_c(responses, judgments, truncated, intact):
    pos = defaultdict(list)
    for j in judgments:
        if in_scored_set(j) and j["weighted_score"] > 0:
            pos[(j["evaluation_id"], j["respondent_key"])].append(j["weighted_score"])

    def summary(keys):
        per = [float(np.mean(pos[k])) for k in keys if pos.get(k)]
        allj = [s for k in keys for s in pos.get(k, [])]
        return {"n_responses": len(keys), "n_responses_with_a_positive_score": len(per),
                "mean_of_per_response_means": float(np.mean(per)) if per else None,
                "n_judgments": len(allj),
                "mean_over_judgments": float(np.mean(allj)) if allj else None}

    out = {"t3_flags": {}}
    for scope, keep in (("code", lambda r: r["category"] == "code"),
                        ("all_categories", lambda r: True)):
        keys = [k for k, r in responses.items() if keep(r)]
        t, i = summary([k for k in keys if truncated[k]]), summary([k for k in keys if intact[k]])
        out["t3_flags"][scope] = {
            "truncated": t, "intact": i,
            "gap_per_response_means": t["mean_of_per_response_means"] - i["mean_of_per_response_means"],
            "gap_over_judgments": t["mean_over_judgments"] - i["mean_over_judgments"],
        }

    code_ne = [k for k, r in responses.items() if r["category"] == "code" and not r["empty"]]
    rows = [(int(responses[k]["fence_truncated"]), float(np.mean(pos[k]))) for k in code_ne if pos.get(k)]
    rho, p_rho = stats.spearmanr([a for a, _ in rows], [b for _, b in rows])
    g1 = [b for a, b in rows if a == 1]
    g0 = [b for a, b in rows if a == 0]
    out["t2_comparator"] = {
        "definition": "code pool, non-empty responses, unclosed fence vs no unclosed fence, "
                      "mean over responses of each response's mean positive score (T2 s1)",
        "n_responses": len(code_ne), "n_with_a_positive_score": len(rows),
        "fence_truncated": {"mean": float(np.mean(g1)), "n": len(g1)},
        "not_fence_truncated": {"mean": float(np.mean(g0)), "n": len(g0)},
        "spearman_rho": float(rho), "spearman_p": float(p_rho),
    }
    return out


# ----------------------------------------------------------------------------
# (d) Anthropic same-vendor effect
# ----------------------------------------------------------------------------
def fit(df):
    fe = wrb.fit_within_fe(df)
    a = fe[FAMILY]
    nc = wrb.naive_and_counts(df, FAMILY)
    alpha = 0.05 / len(fe)
    return {
        "n_judgments": int(len(df)), "n_responses": int(df["response_id"].nunique()),
        "n_judges": int(df["judge_key"].nunique()),
        "fe": a["fe"],
        "se_twoway": a["se_twoway"], "p_twoway": a["p_twoway"],
        "ci95_twoway": [a["fe"] - 1.96 * a["se_twoway"], a["fe"] + 1.96 * a["se_twoway"]],
        "se_judge": a["se_judge"], "p_judge": a["p_judge"],
        "n_same_vendor_judgments": nc["n_same"], "n_other_vendor_judgments": nc["n_other"],
        "n_anthropic_responses": nc["n_responses"],
        "n_identifying_responses": nc["n_responses_identifying"],
        "naive_gap": nc["naive_bias"],
        "families_tested": sorted(fe.keys()), "bonferroni_alpha": alpha,
        "p_twoway_below_bonferroni": a["p_twoway"] < alpha,
    }


def lojo(df, judges, label):
    runs = []
    for jk in judges:
        sub = df[df["judge_key"] != jk].reset_index(drop=True)
        n_same = int(((sub["judge_family"] == FAMILY) & (sub["respondent_family"] == FAMILY)).sum())
        fe = wrb.fit_within_fe(sub) if n_same >= 5 else {}
        if FAMILY not in fe:
            runs.append({"dropped_judge": jk, "estimable": False, "n_same_vendor_judgments": n_same})
            continue
        a = fe[FAMILY]
        runs.append({"dropped_judge": jk, "estimable": True,
                     "n_judgments_dropped": int(len(df) - len(sub)),
                     "fe": a["fe"], "p_twoway": a["p_twoway"], "p_judge": a["p_judge"],
                     "n_same_vendor_judgments": n_same,
                     "n_identifying_responses": wrb.naive_and_counts(sub, FAMILY)["n_responses_identifying"]})
    ok = [r for r in runs if r["estimable"]]
    w2 = max(ok, key=lambda r: r["p_twoway"])
    wj = max(ok, key=lambda r: r["p_judge"])
    return {
        "judges_left_out_in_turn": label, "n_runs": len(runs), "n_estimable": len(ok),
        "worst_case_p_twoway": w2["p_twoway"], "worst_case_p_twoway_dropped_judge": w2["dropped_judge"],
        "fe_at_worst_case_p_twoway": w2["fe"],
        "worst_case_p_twoway_below_1e-4": w2["p_twoway"] < 1e-4,
        "worst_case_p_judge": wj["p_judge"], "worst_case_p_judge_dropped_judge": wj["dropped_judge"],
        "fe_min": min(r["fe"] for r in ok), "fe_max": max(r["fe"] for r in ok),
        "runs": runs,
    }


def part_d(intact):
    df_all = wrb.load_judgments()
    intact_ids = {"%s::%s" % k for k, ok in intact.items() if ok}
    df_int = df_all[df_all["response_id"].isin(intact_ids)].reset_index(drop=True)
    out = {}
    for name, df in (("all_responses", df_all), ("intact_responses_only", df_int)):
        sib = sorted(set(df.loc[(df["judge_family"] == FAMILY)
                                & (df["respondent_family"] == FAMILY), "judge_key"]))
        res = fit(df)
        res["leave_one_judge_out"] = {
            "sibling_judges": lojo(df, sib, "each Anthropic judge that scored an Anthropic "
                                            "response, dropped from the whole set (paper s5.5 / T3)"),
            "all_judges": lojo(df, sorted(df["judge_key"].unique()), "every judge in the set"),
        }
        out[name] = res
    return out, df_all


# ----------------------------------------------------------------------------
# comparison with earlier published values
# ----------------------------------------------------------------------------
REFERENCE = [
    # (path in results, value as printed then, source)
    ("a_zero_scores.zero_scores_in_scored_set", "1104",
     "DATA_FREEZE.md (23,356 parsed - 22,252 usable-scored); T2 anchor"),
    ("a_zero_scores.zero_scores_on_stored_empty_responses", "1063", "T2 s2"),
    ("a_zero_scores.positive_scores_on_stored_empty_responses.n", "291", "T2 anomalies"),
    ("a_zero_scores.positive_scores_on_stored_empty_responses.mean", "5.97", "T2 anomalies"),
    ("a_zero_scores.positive_scores_on_stored_empty_responses.median", "7.85", "T2 anomalies"),
    ("a_zero_scores.positive_scores_on_stored_empty_responses.n_at_least_9", "37", "T2 anomalies"),
    ("a_zero_scores.positive_scores_on_stored_empty_responses.n_equal_10", "9", "T2 anomalies"),
    ("b_code_budget.primary.share_pct", "55.3", "T2 s1 (integrity.json budget_affected_rate)"),
    ("c_truncated_vs_intact.t2_comparator.fence_truncated.mean", "6.92", "T2 s1"),
    ("c_truncated_vs_intact.t2_comparator.not_fence_truncated.mean", "8.22", "T2 s1"),
    ("c_truncated_vs_intact.t2_comparator.spearman_rho", "-0.516", "T2 s1"),
    ("c_truncated_vs_intact.t2_comparator.n_responses", "461", "T2 s1"),
    ("d_anthropic_same_vendor.all_responses.n_judgments", "21413", "T3 anchor"),
    ("d_anthropic_same_vendor.all_responses.fe", "0.4064", "T3 anchor"),
    ("d_anthropic_same_vendor.all_responses.n_identifying_responses", "482", "T3 s3"),
    ("d_anthropic_same_vendor.all_responses.p_twoway", "2.50e-17",
     "T4 CORRECTION-1 (p spec not stated there; also checked against p_judge)"),
    ("d_anthropic_same_vendor.all_responses.leave_one_judge_out.sibling_judges.worst_case_p_twoway",
     "7.5e-09", "T3 anomalies / T4 s4"),
    ("d_anthropic_same_vendor.intact_responses_only.n_judgments", "13149", "T3 anomalies"),
    ("d_anthropic_same_vendor.intact_responses_only.fe", "0.291", "T3 s3"),
    ("d_anthropic_same_vendor.intact_responses_only.p_twoway", "9.1e-07", "T3 s3"),
    ("d_anthropic_same_vendor.intact_responses_only.n_identifying_responses", "293", "T3 s3"),
    ("d_anthropic_same_vendor.intact_responses_only.leave_one_judge_out.sibling_judges.worst_case_p_twoway",
     "1.8e-04", "T3 s3"),
]


def lookup(tree, path):
    for part in path.split("."):
        tree = tree[part]
    return tree


def same_at_printed_precision(value, printed):
    s = printed.strip()
    if "e" in s.lower():
        mant = s.lower().split("e")[0].replace("-", "").replace(".", "").lstrip("0")
        sig = max(len(mant), 1)
        return "%.*e" % (sig - 1, value) == "%.*e" % (sig - 1, float(s))
    if "." in s:
        return "%.*f" % (len(s.split(".")[1]), value) == s
    return int(round(value)) == int(s)


def compare(results):
    rows = []
    for path, printed, source in REFERENCE:
        v = lookup(results, path)
        row = {"quantity": path, "earlier_value": printed, "source": source, "this_run": v,
               "same_at_printed_precision": same_at_printed_precision(v, printed)}
        if path.endswith("all_responses.p_twoway"):
            pj = lookup(results, path.replace("p_twoway", "p_judge"))
            row["this_run_p_judge"] = pj
            row["p_judge_same_at_printed_precision"] = same_at_printed_precision(pj, printed)
        rows.append(row)
    return rows


# ----------------------------------------------------------------------------
def main():
    t0 = time.time()
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    data_status_before = git("status", "--porcelain", "--", "data")

    responses, judgments, qchars, inputs = load()
    est_all, direct_all, k_all = prompt_tokens(list(responses.values()), qchars)
    truncated = {k: budget_hit(r, est_all) or (not r["empty"] and r["fence_truncated"])
                 for k, r in responses.items()}
    intact = {k: (not r["empty"]) and not truncated[k] for k, r in responses.items()}

    a = part_a(responses, judgments)
    b = part_b(responses, qchars, est_all)
    c = part_c(responses, judgments, truncated, intact)
    d, df_all = part_d(intact)

    # cross-checks
    own_set = sum(1 for j in judgments
                  if in_scored_set(j) and j["weighted_score"] > 0
                  and j["judge_key"] != j["respondent_key"]
                  and j["judge_key"] in wrb.MODEL_TO_FAMILY
                  and j["respondent_key"] in wrb.MODEL_TO_FAMILY)
    mirror = Counter()
    for rel, h in inputs.items():
        twin = os.path.join(MIRROR_DIR, os.path.basename(os.path.dirname(rel)), "results.json")
        mirror["identical" if os.path.exists(twin) and sha256_file(twin) == h else "differs_or_missing"] += 1

    results = {
        "run": {
            "name": "2026-11-29-repro",
            "command": " ".join([os.path.relpath(sys.executable, os.getcwd())] + sys.argv),
            "cwd": os.getcwd(),
            "command_note": "reconstructed from sys.executable and sys.argv, relative to cwd",
            "started_utc": started,
            "git_branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "git_commit": git("rev-parse", "HEAD"),
            "git_status_porcelain": git("status", "--porcelain").splitlines(),
            "api_calls": 0,
            "python": platform.python_version(),
            "packages": {"numpy": np.__version__, "pandas": pd.__version__,
                         "scipy": scipy.__version__, "statsmodels": statsmodels.__version__},
            "platform": platform.platform(),
        },
        "definitions": {
            "data": "data/peer_matrix/EVAL-*/results.json, opened read-only. data/EVAL-* holds a "
                    "second copy; checks.mirror_results_json compares the two.",
            "scored_set": "judgment records whose error field is null, i.e. every parsed judge decision. "
                          "Self-judgments carry error 'self_judgment_excluded' and judge failures carry a "
                          "message or an empty string, so neither is in it. DATA_FREEZE.md's 22,252 "
                          "'usable-scored' judgments are this set minus its zero scores.",
            "zero_score": "weighted_score == 0 inside the scored set",
            "stored_empty_response": "the respondent's stored `response` is null, \"\" or whitespace only "
                                     "(T2 s2), whatever that response's own error field says",
            "fence_truncated": "the response opens a ``` or ~~~ fence that is never closed "
                               "(T1/T2/T3 detector, copied verbatim)",
            "prompt_tokens": "tokens_used is usage.total_tokens (prompt + completion). prompt_tokens(q) = "
                             "median(tokens_used - 2048) over q's fence-truncated responses; questions "
                             "with none are imputed as question_chars / k, k = the median ratio over the "
                             "directly estimated questions",
            "budget_hit": "non-empty and tokens_used - prompt_tokens(q) >= 2000 (T2 s1b): the "
                          "token-estimate signal",
            "hit_the_budget_for_b": "(b) counts a response as hitting the output budget if either signal "
                                    "fires: fence_truncated or budget_hit (T2 budget_affected_rate). "
                                    "A first run of this script used budget_hit alone (54.0%); see "
                                    "repro.stdout.first-run.txt",
            "code_calibration": "(b): prompt_tokens calibrated on code responses only (T2 s1)",
            "dataset_calibration": "(c), (d): prompt_tokens calibrated on all responses (T3)",
            "truncated": "non-empty and (fence_truncated or budget_hit), dataset-wide calibration "
                         "(T3 flag_truncation)",
            "intact": "non-empty and not truncated (T3)",
            "mean_score": "positive scores of the scored set (the paper's analysis set). "
                          "mean_of_per_response_means = mean over responses of each response's mean "
                          "(T2's unit); mean_over_judgments = mean over the judgments themselves",
            "same_vendor_effect": "coefficient on same_anthropic in "
                                  "scripts/within_response_bias.fit_within_fe on the set returned by "
                                  "within_response_bias.load_judgments (non-self, error falsy, score > 0, "
                                  "both families mapped): response fixed effects absorbed by demeaning, "
                                  "judge dummies, one same_F term per family with >= 5 same-family "
                                  "judgments",
            "p_values": "p_twoway: SEs clustered two-way by judge and question (paper's primary). "
                        "p_judge: SEs clustered by judge only. Bonferroni alpha = 0.05 / families tested",
            "intact_restriction": "the same set keeping only judgments whose response is intact",
            "leave_one_judge_out": "drop every judgment by one judge, refit, repeat for each judge; worst "
                                   "case = largest p. sibling_judges = each Anthropic judge that scored an "
                                   "Anthropic response (the paper's wording); all_judges = every judge in "
                                   "the set (literal reading of 'each judge')",
        },
        "a_zero_scores": a,
        "b_code_budget": b,
        "c_truncated_vs_intact": c,
        "d_anthropic_same_vendor": d,
        "checks": {
            "batches_read": len(inputs),
            "stored_responses": len(responses),
            "mirror_results_json": dict(mirror),
            "paper_loader_set_size": int(len(df_all)),
            "own_rebuild_of_paper_set_size": own_set,
            "judgments_with_empty_string_error_and_positive_score":
                sum(1 for j in judgments if j["error"] == "" and j["weighted_score"] > 0),
            "dataset_calibration": {
                "questions": len(est_all), "questions_direct": len(direct_all),
                "questions_imputed": len(est_all) - len(direct_all),
                "question_chars_per_prompt_token_median": k_all,
            },
            "responses_truncated_all_categories": int(sum(truncated.values())),
            "responses_intact_all_categories": int(sum(intact.values())),
            "git_status_data_before": data_status_before,
        },
        "inputs": {
            "estimator_imported": {"scripts/within_response_bias.py":
                                   sha256_file(os.path.join(REPO, "scripts", "within_response_bias.py"))},
            "aggregate_sha256_of_data_files": hashlib.sha256(
                "".join("%s %s\n" % kv for kv in sorted(inputs.items())).encode()).hexdigest(),
            "files": inputs,
        },
    }
    results["comparison_with_earlier_runs"] = compare(results)
    results["checks"]["git_status_data_after"] = git("status", "--porcelain", "--", "data")
    results["run"]["finished_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    results["run"]["duration_s"] = round(time.time() - t0, 1)

    with open(OUT, "w") as f:
        json.dump(clean(results), f, indent=2)
        f.write("\n")

    # --- printed summary ----------------------------------------------------
    A, B = a, b
    pe = A["positive_scores_on_stored_empty_responses"]
    print("Command: %s   (cwd %s)" % (results["run"]["command"], results["run"]["cwd"]))
    print("Batches read: %d   stored responses: %d   data/EVAL-* mirror: %s"
          % (len(inputs), len(responses), dict(mirror)))
    print("\n(a) scored set (error is null): %d judgments; zero scores: %d; of which on stored empty "
          "responses: %d (%.1f%%); on non-empty: %d"
          % (A["anchors"]["scored_set"], A["zero_scores_in_scored_set"],
             A["zero_scores_on_stored_empty_responses"], 100 * A["zero_scores_on_stored_empty_share"],
             A["zero_scores_on_non_empty_responses"]))
    print("    positive scores on stored empty responses: %d (%d responses), mean %.2f, median %.2f, "
          ">=9: %d, =10: %d" % (pe["n"], pe["n_distinct_responses"], pe["mean"], pe["median"],
                               pe["n_at_least_9"], pe["n_equal_10"]))
    p = B["primary"]
    print("\n(b) non-empty code responses that hit the budget (either signal): %d / %d = %.1f%%"
          % (p["n"], p["of"], p["share_pct"]))
    for name, v in B["variants"].items():
        print("    variant %-58s %3d / %d = %.1f%%" % (name, v["n"], v["of"], v["share_pct"]))
    print("\n(c) mean positive score, truncated vs intact (T3 flags):")
    for scope, v in c["t3_flags"].items():
        t, i = v["truncated"], v["intact"]
        print("    %-15s per-response %.3f (n=%d) vs %.3f (n=%d), gap %+.3f | per-judgment %.3f (n=%d) "
              "vs %.3f (n=%d), gap %+.3f"
              % (scope, t["mean_of_per_response_means"], t["n_responses_with_a_positive_score"],
                 i["mean_of_per_response_means"], i["n_responses_with_a_positive_score"],
                 v["gap_per_response_means"], t["mean_over_judgments"], t["n_judgments"],
                 i["mean_over_judgments"], i["n_judgments"], v["gap_over_judgments"]))
    t2 = c["t2_comparator"]
    print("    T2 comparator (code, fence flag): %.3f (n=%d) vs %.3f (n=%d), spearman rho %.3f"
          % (t2["fence_truncated"]["mean"], t2["fence_truncated"]["n"],
             t2["not_fence_truncated"]["mean"], t2["not_fence_truncated"]["n"], t2["spearman_rho"]))
    print("\n(d) Anthropic same-vendor effect (within-response FE):")
    for name, v in d.items():
        s, al = v["leave_one_judge_out"]["sibling_judges"], v["leave_one_judge_out"]["all_judges"]
        print("    %-22s FE %+.4f  p_twoway %.2e  p_judge %.2e  n=%d  n_ident=%d"
              % (name, v["fe"], v["p_twoway"], v["p_judge"], v["n_judgments"], v["n_identifying_responses"]))
        print("      LOJO sibling judges (%d): worst p_twoway %.2e dropping %s (FE %+.3f); FE range %+.3f..%+.3f"
              % (s["n_estimable"], s["worst_case_p_twoway"], s["worst_case_p_twoway_dropped_judge"],
                 s["fe_at_worst_case_p_twoway"], s["fe_min"], s["fe_max"]))
        print("      LOJO all judges    (%d): worst p_twoway %.2e dropping %s (FE %+.3f); FE range %+.3f..%+.3f"
              % (al["n_estimable"], al["worst_case_p_twoway"], al["worst_case_p_twoway_dropped_judge"],
                 al["fe_at_worst_case_p_twoway"], al["fe_min"], al["fe_max"]))
    print("\nComparison with the 2026-08-16 audit values:")
    for r in results["comparison_with_earlier_runs"]:
        extra = ""
        if "this_run_p_judge" in r:
            extra = "   (p_judge %.2e: %s)" % (r["this_run_p_judge"],
                                               "same" if r["p_judge_same_at_printed_precision"] else "DIFFERENT")
        print("    %-8s earlier %-9s this run %-12s %s%s"
              % ("same" if r["same_at_printed_precision"] else "DIFFERENT", r["earlier_value"],
                 ("%.4g" % r["this_run"]) if isinstance(r["this_run"], float) else r["this_run"],
                 r["quantity"], extra))
    print("\ngit status data/ before: %r   after: %r"
          % (data_status_before, results["checks"]["git_status_data_after"]))
    print("Wrote %s (%.1fs)" % (os.path.relpath(OUT, os.getcwd()), results["run"]["duration_s"]))


if __name__ == "__main__":
    main()
