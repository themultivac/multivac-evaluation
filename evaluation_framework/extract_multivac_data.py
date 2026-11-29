#!/usr/bin/env python3
"""
The Multivac — Data Extraction Pipeline
Extracts all evaluation data from EVAL-* and H2H-BATCH-* folders
and generates the analysis tables.

Usage:
    python3 evaluation_framework/extract_multivac_data.py data/   (from the repository root)
    
Outputs:
    results/       CSVs, markdown tables and dataset_stats.json
"""

import json
import os
import sys
import csv
from collections import defaultdict
from pathlib import Path
import statistics

def load_json(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as e:
        print(f"  WARN: Failed to load {path}: {e}")
        return None

# ─────────────────────────────────────────────
# PHASE 1: Load all EVAL-* peer matrix data
# ─────────────────────────────────────────────
def load_eval_data(outputs_dir):
    """Load all EVAL-* folders (peer matrix evaluations)."""
    evals = []
    eval_dirs = sorted([
        d for d in os.listdir(outputs_dir)
        if d.startswith("EVAL-") and os.path.isdir(os.path.join(outputs_dir, d))
    ])
    print(f"Found {len(eval_dirs)} EVAL-* directories")
    
    for ed in eval_dirs:
        rpath = os.path.join(outputs_dir, ed, "results.json")
        if not os.path.exists(rpath):
            continue
        data = load_json(rpath)
        if data is None:
            continue
        evals.append(data)
    
    print(f"Successfully loaded {len(evals)} EVAL results")
    return evals

# ─────────────────────────────────────────────
# PHASE 2: Load all H2H-BATCH-* data
# ─────────────────────────────────────────────
def load_h2h_data(outputs_dir):
    """Load all H2H batch folders."""
    h2h_questions = []
    h2h_summaries = []
    
    # The head-to-head batches the tables were built from are in head_to_head/.
    # Later batches at the top level of data/ (e.g. OPUS47-H2H-20260416) are not counted.
    h2h_root = os.path.join(outputs_dir, "head_to_head")
    h2h_dirs = sorted([
        d for d in os.listdir(h2h_root)
        if os.path.isdir(os.path.join(h2h_root, d))
    ])
    print(f"Found {len(h2h_dirs)} H2H/BATCH directories in head_to_head/")

    for hd in h2h_dirs:
        hpath = os.path.join(h2h_root, hd)
        for fname in sorted(os.listdir(hpath)):
            fpath = os.path.join(hpath, fname)
            if not fname.endswith(".json"):
                continue
            data = load_json(fpath)
            if data is None:
                continue
            if "summary" in fname.lower():
                data["_batch_dir"] = hd
                h2h_summaries.append(data)
            elif "contestants" in data:
                data["_batch_dir"] = hd
                h2h_questions.append(data)
    
    print(f"Loaded {len(h2h_questions)} H2H questions, {len(h2h_summaries)} summaries")
    return h2h_questions, h2h_summaries

# ─────────────────────────────────────────────
# TABLE 5.1: Overall Cross-Category Rankings
# ─────────────────────────────────────────────
def generate_overall_rankings(evals):
    """Aggregate model scores across all evaluations."""
    model_scores = defaultdict(list)  # model_key -> [weighted_scores]
    model_ranks = defaultdict(list)   # model_key -> [ranks per eval]
    model_wins = defaultdict(int)     # model_key -> count of rank=1
    model_top3 = defaultdict(int)     # model_key -> count of rank<=3
    model_names = {}
    
    for ev in evals:
        rankings = ev.get("rankings", {})
        for mk, rd in rankings.items():
            model_names[mk] = rd.get("display_name", mk)
            avg = rd.get("average_score")
            rank = rd.get("rank")
            if avg is not None and avg > 0:
                model_scores[mk].append(avg)
            if rank is not None:
                model_ranks[mk].append(rank)
                if rank == 1:
                    model_wins[mk] += 1
                if rank <= 3:
                    model_top3[mk] += 1
    
    # Build table
    rows = []
    for mk in model_scores:
        scores = model_scores[mk]
        ranks = model_ranks[mk]
        rows.append({
            "model_key": mk,
            "display_name": model_names.get(mk, mk),
            "avg_score": round(statistics.mean(scores), 3) if scores else 0,
            "median_score": round(statistics.median(scores), 3) if scores else 0,
            "std_score": round(statistics.stdev(scores), 3) if len(scores) > 1 else 0,
            "evaluations": len(scores),
            "avg_rank": round(statistics.mean(ranks), 2) if ranks else 0,
            "wins_rank1": model_wins[mk],
            "top3_finishes": model_top3[mk],
        })
    
    rows.sort(key=lambda r: r["avg_score"], reverse=True)
    return rows

# ─────────────────────────────────────────────
# TABLE 5.2: Category-Specific Rankings
# ─────────────────────────────────────────────
def generate_category_rankings(evals):
    """Per-category model rankings."""
    # category -> model_key -> [scores]
    cat_scores = defaultdict(lambda: defaultdict(list))
    model_names = {}
    
    for ev in evals:
        cat = ev.get("category", "unknown").lower()
        rankings = ev.get("rankings", {})
        for mk, rd in rankings.items():
            model_names[mk] = rd.get("display_name", mk)
            avg = rd.get("average_score")
            if avg is not None and avg > 0:
                cat_scores[cat][mk].append(avg)
    
    result = {}
    for cat in sorted(cat_scores.keys()):
        models = []
        for mk, scores in cat_scores[cat].items():
            models.append({
                "model_key": mk,
                "display_name": model_names.get(mk, mk),
                "avg_score": round(statistics.mean(scores), 3),
                "eval_count": len(scores),
                "std": round(statistics.stdev(scores), 3) if len(scores) > 1 else 0,
            })
        models.sort(key=lambda m: m["avg_score"], reverse=True)
        result[cat] = models
    
    return result

# ─────────────────────────────────────────────
# TABLE 5.3: Judge Behavior Analysis
# ─────────────────────────────────────────────
def generate_judge_analysis(evals):
    """Judge strictness/leniency across all evaluations."""
    # judge_key -> [scores_given]
    judge_scores = defaultdict(list)
    judge_names = {}
    
    for ev in evals:
        judgments = ev.get("judgments", [])
        for j in judgments:
            jk = j.get("judge_key")
            rk = j.get("respondent_key")
            ws = j.get("weighted_score")
            err = j.get("error")
            if jk and rk and jk != rk and ws and ws > 0 and not err:
                judge_scores[jk].append(ws)
                judge_names[jk] = j.get("judge_name", jk)
    
    rows = []
    for jk, scores in judge_scores.items():
        rows.append({
            "judge_key": jk,
            "judge_name": judge_names.get(jk, jk),
            "avg_score_given": round(statistics.mean(scores), 3),
            "median_score_given": round(statistics.median(scores), 3),
            "std": round(statistics.stdev(scores), 3) if len(scores) > 1 else 0,
            "total_judgments": len(scores),
            "min_given": round(min(scores), 2),
            "max_given": round(max(scores), 2),
        })
    
    rows.sort(key=lambda r: r["avg_score_given"])  # strictest first
    return rows

# ─────────────────────────────────────────────
# TABLE 5.4: Disagreement Patterns
# ─────────────────────────────────────────────
def generate_disagreement_analysis(evals):
    """Per-category agreement rates and cross-judge disagreement."""
    # For each eval, compute std of scores per respondent (judge disagreement)
    cat_disagreement = defaultdict(list)  # category -> [stdev values]
    
    # Also: pairwise judge agreement
    # judge_pair -> [agree/disagree on ranking]
    
    for ev in evals:
        cat = ev.get("category", "unknown").lower()
        judgments = ev.get("judgments", [])
        
        # Group scores by respondent
        resp_scores = defaultdict(dict)  # respondent -> {judge: score}
        for j in judgments:
            jk = j.get("judge_key")
            rk = j.get("respondent_key")
            ws = j.get("weighted_score")
            err = j.get("error")
            if jk and rk and jk != rk and ws and ws > 0 and not err:
                resp_scores[rk][jk] = ws
        
        # Compute per-respondent score stdev (measure of judge disagreement)
        for rk, judge_dict in resp_scores.items():
            if len(judge_dict) >= 3:
                scores = list(judge_dict.values())
                cat_disagreement[cat].append(statistics.stdev(scores))
    
    # Aggregate
    rows = []
    for cat in sorted(cat_disagreement.keys()):
        stds = cat_disagreement[cat]
        rows.append({
            "category": cat,
            "avg_judge_disagreement_std": round(statistics.mean(stds), 3) if stds else 0,
            "median_disagreement_std": round(statistics.median(stds), 3) if stds else 0,
            "sample_count": len(stds),
        })
    rows.sort(key=lambda r: r["avg_judge_disagreement_std"], reverse=True)
    return rows

# ─────────────────────────────────────────────
# TABLE 5.5: Self-Enhancement Bias Detection
# ─────────────────────────────────────────────
def generate_self_bias_analysis(evals):
    """Check if models score themselves higher (self-judgments should be excluded,
    but if any leaked through, detect the pattern).
    
    Instead: compare how judge X rates model Y vs how other judges rate model Y.
    Look for systematic over/under-rating of same-family models.
    """
    # judge_key -> respondent_key -> [scores]
    judge_resp_scores = defaultdict(lambda: defaultdict(list))
    
    for ev in evals:
        judgments = ev.get("judgments", [])
        for j in judgments:
            jk = j.get("judge_key")
            rk = j.get("respondent_key")
            ws = j.get("weighted_score")
            err = j.get("error")
            if jk and rk and jk != rk and ws and ws > 0 and not err:
                judge_resp_scores[jk][rk].append(ws)
    
    # Define model families.
    # CANONICAL MAP — must stay identical to `families` in statistical_analysis.py,
    # which defines the published family-bias numbers. A truncated map here was the
    # cause of the "family = unknown" rows in earlier family_bias output.
    families = {
        "anthropic": ["claude_opus_46", "claude_sonnet_46", "claude_opus", "claude_sonnet", "judge_claude_sonnet"],
        "openai": ["gpt_5_4", "gpt_oss_120b", "gpt_codex", "gpt_oss_legal", "judge_gpt54"],
        "google": ["gemini_31_pro", "gemini_3_flash", "gemini_3_pro", "gemini_2_5_flash",
                    "gemini_25_flash", "gemini_2_5_flash_lite", "gemma3_27b", "gemma_3n_4b"],
        "xai": ["grok_420", "grok_direct", "grok_4_1_fast", "grok_code_fast"],
        "deepseek": ["deepseek_v4", "deepseek_v3"],
        "qwen": ["qwen3_8b", "qwen3_32b", "qwen3_coder_next", "qwen35_9b", "qwen35_27b",
                 "qwen35_35b_a3b", "qwen35_122b_a10b", "qwen35_397b_a17b"],
        "minimax": ["minimax_01", "minimax_m1", "minimax_m2", "minimax_m21", "minimax_m25", "minimax_m27"],
        "xiaomi": ["mimo_v2_flash"],
        "mistral": ["mistral_small_creative", "mistral_nemo", "devstral"],
        "bytedance": ["seed_16_flash", "seed_1_6_flash"],
        "meta": ["llama31_8b", "llama4_scout"],
    }
    
    model_to_family = {}
    for fam, models in families.items():
        for m in models:
            model_to_family[m] = fam
    
    # For each judge, compute avg score given to same-family vs other-family
    rows = []
    for jk in judge_resp_scores:
        j_family = model_to_family.get(jk, "unknown")
        same_fam_scores = []
        other_fam_scores = []
        for rk, scores in judge_resp_scores[jk].items():
            r_family = model_to_family.get(rk, "unknown")
            if r_family == j_family and jk != rk:
                same_fam_scores.extend(scores)
            else:
                other_fam_scores.extend(scores)
        
        if same_fam_scores and other_fam_scores:
            rows.append({
                "judge": jk,
                "family": j_family,
                "avg_same_family": round(statistics.mean(same_fam_scores), 3),
                "avg_other_family": round(statistics.mean(other_fam_scores), 3),
                "same_family_bias": round(
                    statistics.mean(same_fam_scores) - statistics.mean(other_fam_scores), 3
                ),
                "n_same": len(same_fam_scores),
                "n_other": len(other_fam_scores),
            })
    
    rows.sort(key=lambda r: r["same_family_bias"], reverse=True)
    return rows

# ─────────────────────────────────────────────
# DIMENSION BREAKDOWN (for appendix)
# ─────────────────────────────────────────────
def generate_dimension_breakdown(evals):
    """Per-model breakdown by scoring dimension."""
    dims = ["correctness", "completeness", "clarity", "depth", "usefulness"]
    model_dims = defaultdict(lambda: defaultdict(list))
    model_names = {}
    
    for ev in evals:
        for j in ev.get("judgments", []):
            jk = j.get("judge_key")
            rk = j.get("respondent_key")
            err = j.get("error")
            if jk and rk and jk != rk and not err:
                model_names[rk] = j.get("respondent_name", rk)
                for dim in dims:
                    val = j.get(dim)
                    if val and val > 0:
                        model_dims[rk][dim].append(val)
    
    rows = []
    for mk in model_dims:
        row = {"model_key": mk, "display_name": model_names.get(mk, mk)}
        for dim in dims:
            vals = model_dims[mk][dim]
            row[f"{dim}_avg"] = round(statistics.mean(vals), 3) if vals else 0
            row[f"{dim}_n"] = len(vals)
        rows.append(row)
    
    rows.sort(key=lambda r: r.get("correctness_avg", 0), reverse=True)
    return rows

# ─────────────────────────────────────────────
# DATASET STATISTICS (for Section 4)
# ─────────────────────────────────────────────
def generate_dataset_stats(evals, h2h_questions, h2h_summaries):
    """Summary statistics for the frozen dataset.

    Judgment counts follow scripts/count_reconciliation.py: parsed = no error;
    usable-scored = parsed with weighted_score > 0; self-excluded = the
    self_judgment_excluded error; genuine failures = every other error.
    """
    categories = defaultdict(int)
    total_judgments = parsed = usable = self_excluded = 0
    models_seen = set()
    questions_seen = set()

    for ev in evals:
        cat = ev.get("category", "unknown")
        categories[cat] += 1
        questions_seen.add(ev.get("question_id", ""))
        for m in ev.get("models_used", []):
            models_seen.add(m)
        for j in ev.get("judgments", []):
            total_judgments += 1
            e, ws = j.get("error"), j.get("weighted_score")
            if e is None:
                parsed += 1
                if ws and ws > 0:
                    usable += 1
            elif e == "self_judgment_excluded":
                self_excluded += 1

    return {
        "total_peer_matrix_evals": len(evals),
        "unique_questions": len(questions_seen),
        "categories": dict(categories),
        "total_judgments": total_judgments,
        "parsed_judgments": parsed,
        "usable_scored_judgments": usable,
        "self_excluded": self_excluded,
        "genuine_failures": total_judgments - parsed - self_excluded,
        "valid_judgments": usable,
        "_note": ("Corrected 2026-07-13: prior 'valid_judgments':22254 was meta_analysis.valid "
                  "(=usable-scored 22252 + 2 pre-clamp); prior 'self_excluded':5286 was the mis"
                  'labelled complement 27540-22254. Real self-exclusions = 2781. See scripts/count_reconciliation.py.'),
        "unique_models": len(models_seen),
        "models": sorted(models_seen),
        "h2h_questions": len(h2h_questions),
        "h2h_batches": len(h2h_summaries),
    }

# ─────────────────────────────────────────────
# OUTPUT HELPERS
# ─────────────────────────────────────────────
def write_csv(rows, path, fieldnames=None):
    if not rows:
        return
    if fieldnames is None:
        fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  Written: {path}")

def write_markdown_table(rows, path, title=""):
    if not rows:
        return
    keys = list(rows[0].keys())
    with open(path, "w") as f:
        if title:
            f.write(f"## {title}\n\n")
        f.write("| " + " | ".join(keys) + " |\n")
        f.write("| " + " | ".join(["---"] * len(keys)) + " |\n")
        for r in rows:
            f.write("| " + " | ".join(str(r.get(k, "")) for k in keys) + " |\n")
    print(f"  Written: {path}")

def write_json(data, path):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  Written: {path}")

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    if len(sys.argv) < 2:
        print("Usage: python3 evaluation_framework/extract_multivac_data.py data/")
        sys.exit(1)
    
    outputs_dir = sys.argv[1]
    # the repository's results/ folder, wherever the script is run from
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
    os.makedirs(out_dir, exist_ok=True)
    
    print("=" * 60)
    print("THE MULTIVAC — Data Extraction Pipeline")
    print("=" * 60)
    
    # Load data
    print("\n[1/2] Loading EVAL-* peer matrix data...")
    evals = load_eval_data(outputs_dir)
    
    print("\n[2/2] Loading H2H batch data...")
    h2h_questions, h2h_summaries = load_h2h_data(outputs_dir)
    
    if not evals:
        print("ERROR: No EVAL data found!")
        sys.exit(1)
    
    # Generate tables
    print("\n" + "=" * 60)
    print("GENERATING TABLES")
    print("=" * 60)
    
    # Dataset stats
    print("\n--- Dataset Statistics ---")
    stats = generate_dataset_stats(evals, h2h_questions, h2h_summaries)
    write_json(stats, os.path.join(out_dir, "dataset_stats.json"))
    print(f"  Peer matrix evals: {stats['total_peer_matrix_evals']}")
    print(f"  Unique questions: {stats['unique_questions']}")
    print(f"  Categories: {stats['categories']}")
    print(f"  Total judgments: {stats['total_judgments']}")
    print(f"  Parsed judgments: {stats['parsed_judgments']}")
    print(f"  Usable-scored judgments: {stats['usable_scored_judgments']}")
    print(f"  Self-excluded: {stats['self_excluded']}")
    print(f"  Genuine failures: {stats['genuine_failures']}")
    print(f"  Unique models: {stats['unique_models']}")
    print(f"  H2H questions: {stats['h2h_questions']}")
    
    # Overall rankings
    print("\n--- Overall Rankings ---")
    overall = generate_overall_rankings(evals)
    write_csv(overall, os.path.join(out_dir, "overall_rankings.csv"))
    write_markdown_table(overall, os.path.join(out_dir, "overall_rankings.md"),
                        "Cross-Category Model Rankings")
    
    # Category rankings
    print("\n--- Category-Specific Rankings ---")
    cat_ranks = generate_category_rankings(evals)
    write_json(cat_ranks, os.path.join(out_dir, "category_rankings.json"))
    # Also write per-category markdown
    for cat, models in cat_ranks.items():
        write_markdown_table(
            models[:10],  # top 10 per category
            os.path.join(out_dir, f"category_{cat}.md"),
            f"Top Models — {cat.title()}"
        )
    
    # Judge behavior
    print("\n--- Judge Behavior ---")
    judges = generate_judge_analysis(evals)
    write_csv(judges, os.path.join(out_dir, "judge_behavior.csv"))
    write_markdown_table(judges, os.path.join(out_dir, "judge_behavior.md"),
                        "Judge Strictness Distribution")
    
    # Judge disagreement
    print("\n--- Disagreement Patterns ---")
    disagree = generate_disagreement_analysis(evals)
    write_csv(disagree, os.path.join(out_dir, "judge_disagreement.csv"))
    write_markdown_table(disagree, os.path.join(out_dir, "judge_disagreement.md"),
                        "Judge Disagreement by Category")
    
    # Family bias
    print("\n--- Family Bias Analysis ---")
    bias = generate_self_bias_analysis(evals)
    write_csv(bias, os.path.join(out_dir, "family_bias.csv"))
    write_markdown_table(bias, os.path.join(out_dir, "family_bias.md"),
                        "Same-Family Rating Bias (per judge)")
    
    # Dimension breakdown
    print("\n--- Dimension Breakdown ---")
    dims = generate_dimension_breakdown(evals)
    write_csv(dims, os.path.join(out_dir, "dimension_breakdown.csv"))
    
    # H2H Summaries
    print("\n--- H2H Batch Summaries ---")
    for s in h2h_summaries:
        write_json(s, os.path.join(out_dir, f"h2h_{s.get('_batch_dir', 'unknown')}.json"))
    
    print("\n" + "=" * 60)
    print(f"DONE. All outputs in: {out_dir}/")
    print("=" * 60)

if __name__ == "__main__":
    main()
