#!/usr/bin/env python3
"""
Generate reference tables from the frozen peer-matrix data, as Markdown in results/:
  model_list.md                every model configuration, with counts and mean score
  dimension_means_by_model.md  per-model dimension means (models with >=100 judgments)
  score_matrix_example.md      the full judge-by-respondent matrix of one evaluation
No API calls -- frozen data only. Also prints diagnostics (distinct-family count,
duplicate display names).
"""
import json, glob, os, re
from collections import defaultdict

HERE = os.path.dirname(__file__)
DATA = sorted(glob.glob(os.path.join(HERE, "..", "data", "peer_matrix", "EVAL-*")))
OUT = os.path.join(HERE, "..", "results")

FAMILY = [
    ("claude", "Anthropic"), ("gpt_oss", "OpenAI"), ("gpt_codex", "OpenAI"),
    ("gpt", "OpenAI"), ("judge_gpt", "OpenAI"), ("judge_claude", "Anthropic"),
    ("judge_gemini", "Google"),
    ("gemini", "Google"), ("gemma", "Google"), ("grok", "xAI"),
    ("deepseek", "DeepSeek"), ("mimo", "Xiaomi"), ("minimax", "MiniMax"),
    ("qwen", "Qwen/Alibaba"), ("devstral", "Mistral"), ("mistral", "Mistral"),
    ("seed", "ByteDance"), ("llama", "Meta"), ("kimi", "Moonshot"),
    ("phi", "Microsoft"), ("granite", "IBM"), ("olmo", "Ai2"),
    ("glm", "Zhipu"), ("nemotron", "NVIDIA"),
]
def fam(key):
    for pre, f in FAMILY:
        if key.startswith(pre):
            return f
    return "UNMAPPED"

def md(s):
    return str(s).replace("|", "\\|")

def main():
    evals_of = defaultdict(set)          # key -> set(eval ids) via models_used
    cats_of = defaultdict(set)           # key -> categories (as respondent participant)
    names = {}
    recv = defaultdict(lambda: {"s": 0.0, "n": 0})   # key -> incl-zeros mean of received
    given = defaultdict(int)             # key -> judgments given (as judge, non-self, no error)
    dims = defaultdict(lambda: defaultdict(list))    # key -> dim -> list (received, zeros incl)
    DIMS = ["correctness", "completeness", "clarity", "depth", "usefulness"]

    for p in DATA:
        ev = json.load(open(os.path.join(p, "results.json")))
        eid = os.path.basename(p); cat = ev.get("category", "?")
        for m in set(ev.get("models_used", [])):
            evals_of[m].add(eid); cats_of[m].add(cat)
        for j in ev.get("judgments", []):
            if j.get("respondent_name"):
                names[j["respondent_key"]] = j["respondent_name"]
            if j.get("judge_name"):
                names.setdefault(j["judge_key"], j["judge_name"])
            self_j = j.get("judge_key") == j.get("respondent_key")
            if j.get("error") is None and not self_j:
                given[j["judge_key"]] += 1
                rk = j["respondent_key"]; ws = float(j.get("weighted_score") or 0.0)
                recv[rk]["s"] += ws; recv[rk]["n"] += 1
                for d in DIMS:
                    if j.get(d) is not None:
                        dims[rk][d].append(float(j[d]))

    keys = sorted(evals_of, key=lambda k: (fam(k), -len(evals_of[k]), k))
    # ---- diagnostics ----
    fams = defaultdict(list)
    for k in keys:
        fams[fam(k)].append(k)
    dispnames = defaultdict(list)
    for k in keys:
        dispnames[names.get(k, k)].append(k)
    dupes = {n: ks for n, ks in dispnames.items() if len(ks) > 1}
    print(f"DIAGNOSTICS: {len(keys)} model keys in models_used; "
          f"{len(dispnames)} distinct display names; {len(fams)} distinct families.")
    print("Families:", ", ".join(f"{f}({len(v)})" for f, v in sorted(fams.items())))
    print("Duplicate display names (same name, >1 key):")
    for n, ks in dupes.items():
        print(f"   {n}: {ks}")
    if "UNMAPPED" in fams:
        print("UNMAPPED KEYS:", fams["UNMAPPED"])

    # ---- model list ----
    a = ["## Model list", "",
         "All 55 model configurations in `models_used` (50 distinct by display name). Mean is the "
         "received composite score with genuine zero-scores included; *n/a* marks roster "
         "configurations that produced no parseable judgment in the frozen data (issued and received "
         "none). Judgments given counts the non-self judgments a model issued as judge, zero-scores "
         "included, so it can exceed the scored-judgment counts behind the judge-leniency means "
         "(e.g. Mistral Small Creative: 423 issued, 422 scored). Parameter counts are omitted: the "
         "repository records them only for the open ≤32B pool, not for the proprietary majority.",
         "",
         "| Family | Model | Evals | Judgments given | Mean | Categories |",
         "| --- | --- | ---: | ---: | ---: | --- |"]
    CATABBR = {"code": "code", "reasoning": "reas", "analysis": "anly", "communication": "comm",
               "meta_alignment": "meta", "meta-alignment": "meta", "edge_cases": "edge",
               "edge": "edge", "slm": "slm", "qwen": "qwen", "minimax": "mmax"}
    for k in keys:
        nm = names.get(k, k)
        mean_str = f"{recv[k]['s'] / recv[k]['n']:.2f}" if recv[k]["n"] else "n/a"
        cats = sorted({CATABBR.get(c, c) for c in cats_of[k]})
        a.append(f"| {md(fam(k))} | {md(nm)} | {len(evals_of[k])} | "
                 f"{given.get(k,0)} | {mean_str} | {md(', '.join(cats))} |")
    open(os.path.join(OUT, "model_list.md"), "w", encoding="utf-8").write("\n".join(a) + "\n")

    # ---- per-model dimension means (n>=100 received judgments) ----
    e = ["## Dimension means by model", "",
         "Per-model mean scores by dimension (zero-scores included), for all models with at least "
         "100 received judgments. Δ is the clarity − depth gap.",
         "",
         "| Model | Correctness | Completeness | Clarity | Depth | Usefulness | Δ (clarity − depth) |",
         "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    erows = []
    for k, dd in dims.items():
        if len(dd.get("clarity", [])) >= 100:
            mv = {d: (sum(dd[d]) / len(dd[d]) if dd.get(d) else 0.0) for d in DIMS}
            erows.append((names.get(k, k), mv, mv["clarity"] - mv["depth"]))
    for nm, mv, gap in sorted(erows, key=lambda x: -x[2]):
        e.append(f"| {md(nm)} | {mv['correctness']:.2f} | {mv['completeness']:.2f} | "
                 f"{mv['clarity']:.2f} | {mv['depth']:.2f} | {mv['usefulness']:.2f} | {gap:.2f} |")
    open(os.path.join(OUT, "dimension_means_by_model.md"), "w", encoding="utf-8").write("\n".join(e) + "\n")
    print(f"\nDimension means: {len(erows)} models with >=100 received judgments.")

    # ---- score matrix for one evaluation ----
    EID = "EVAL-20260403-112809"
    ev = json.load(open(os.path.join(HERE, "..", "data", "peer_matrix", EID, "results.json")))
    order = list(ev.get("models_used", []))
    nm = {}
    cell = {}
    for j in ev.get("judgments", []):
        nm[j["judge_key"]] = j.get("judge_name", j["judge_key"])
        nm[j["respondent_key"]] = j.get("respondent_name", j["respondent_key"])
        cell[(j["respondent_key"], j["judge_key"])] = (None if j.get("error") else
                                                       float(j.get("weighted_score") or 0.0))
    c = ["## Score matrix example", "",
         f"The complete score matrix for evaluation {EID} (category: {ev.get('category','?')}). "
         "Rows are respondents and columns are judges; each cell is the weighted composite score "
         "(0–10). The diagonal (self-judgment) is excluded (•); a blank cell is a judge failure.",
         "",
         "| Respondent / judge | " + " | ".join(md(nm.get(k, k)) for k in order) + " |",
         "| --- |" + " ---: |" * len(order)]
    for ri in order:
        row = [md(nm.get(ri, ri))]
        for ci in order:
            if ri == ci:
                row.append("•")
            else:
                v = cell.get((ri, ci))
                row.append("" if v is None else f"{v:.1f}")
        c.append("| " + " | ".join(row) + " |")
    open(os.path.join(OUT, "score_matrix_example.md"), "w", encoding="utf-8").write("\n".join(c) + "\n")
    print(f"Score matrix: {len(order)} models in {EID} (category={ev.get('category')}).")
    print("\nWrote model_list.md, dimension_means_by_model.md, score_matrix_example.md")

if __name__ == "__main__":
    main()
