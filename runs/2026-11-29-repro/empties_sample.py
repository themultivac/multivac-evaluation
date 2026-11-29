#!/usr/bin/env python3
"""
Write empties_sample.md: 20 randomly chosen judgments that gave a POSITIVE score
to a stored EMPTY response, showing the stored response, the judge's score and
the judge's justification verbatim, for reading by hand.

No API calls. Reads only data/peer_matrix/EVAL-*/results.json (read-only) through
repro.load(), so "empty" and "scored set" mean exactly what they mean in
results.json. Writes empties_sample.md next to this file and nothing else.

Run from the repository root:

    .venv/bin/python runs/2026-11-29-repro/empties_sample.py
"""

import datetime
import hashlib
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import repro  # noqa: E402  shared loader and definitions

SEED = 20261129
N = 20
OUT = os.path.join(HERE, "empties_sample.md")


def stored(v):
    if v is None:
        return "`null`"
    if v == "":
        return '`""` (empty string)'
    if not v.strip():
        return "`%r` (whitespace only)" % v
    return "`%s` (NOT EMPTY - check the loader)" % v[:80]


def field(v):
    if v is None:
        return "`null`"
    if v == "":
        return '`""`'
    s = str(v)
    return "`%s`" % (s if len(s) <= 120 else s[:117] + "...")


def quote(text):
    if text is None:
        return "> *(record has no `brief_justification` field)*"
    if not text.strip():
        return "> *(`brief_justification` is empty: %r)*" % text
    return "\n".join(("> " + line) if line else ">" for line in text.split("\n"))


def main():
    responses, judgments, _, inputs = repro.load()
    pop = [j for j in judgments
           if repro.in_scored_set(j) and j["weighted_score"] > 0
           and responses[(j["evaluation_id"], j["respondent_key"])]["empty"]]
    pop.sort(key=lambda j: (j["evaluation_id"], j["respondent_key"], j["judge_key"]))
    idx = sorted(random.Random(SEED).sample(range(len(pop)), N))

    data_digest = hashlib.sha256(
        "".join("%s %s\n" % kv for kv in sorted(inputs.items())).encode()).hexdigest()
    n_resp = len({(j["evaluation_id"], j["respondent_key"]) for j in pop})
    cmd = " ".join([os.path.relpath(sys.executable, os.getcwd())] + sys.argv)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")

    w = []
    w.append("# Empty stored responses that received a positive score: random sample of %d" % N)
    w.append("")
    w.append("Run `2026-11-29-repro` on branch `%s`, commit `%s`. Generated %s by"
             % (repro.git("rev-parse", "--abbrev-ref", "HEAD"), repro.git("rev-parse", "--short", "HEAD"), now))
    w.append("`%s` (from the repo root). No API calls; frozen data read only." % cmd)
    w.append("")
    w.append("- **Population:** every judgment in the scored set (`error` is null, so no self-judgments "
             "and no judge failures) with `weighted_score > 0` whose stored `response` is null, `\"\"` or "
             "whitespace only. **%d judgments of %d distinct responses**, the same figure as "
             "`results.json` → `a_zero_scores.positive_scores_on_stored_empty_responses`." % (len(pop), n_resp))
    w.append("- **Draw:** population sorted by (evaluation_id, respondent_key, judge_key); "
             "`random.Random(%d).sample(range(%d), %d)`; listed in that sorted order. "
             "\"Population index\" is the position in the sorted list (0-based)." % (SEED, len(pop), N))
    w.append("- **Data:** %d files `data/peer_matrix/EVAL-*/results.json`, aggregate sha256 `%s` "
             "(matches `results.json` → `inputs.aggregate_sha256_of_data_files`)." % (len(inputs), data_digest))
    w.append("- Values below are copied from the stored records verbatim. Nothing is summarised or interpreted.")
    w.append("")
    w.append("| # | batch | question | category | respondent | stored response | judge | score |")
    w.append("|---:|---|---|---|---|---|---|---:|")
    for n, i in enumerate(idx, 1):
        j = pop[i]
        r = responses[(j["evaluation_id"], j["respondent_key"])]
        w.append("| %d | `%s` | `%s` | %s | `%s` | %s | `%s` | %.2f |" % (
            n, j["evaluation_id"], r["question_id"], r["category"], j["respondent_key"],
            "`null`" if r["stored_response"] is None else '`""`', j["judge_key"], j["weighted_score"]))
    w.append("")

    for n, i in enumerate(idx, 1):
        j = pop[i]
        r = responses[(j["evaluation_id"], j["respondent_key"])]
        q = " ".join((r["question_text"] or "").split())
        w.append("---")
        w.append("")
        w.append("## %d · `%s` · respondent `%s` · judge `%s`" % (
            n, j["evaluation_id"], j["respondent_key"], j["judge_key"]))
        w.append("")
        w.append("- **Question** `%s` (%s), first 200 characters: \"%s%s\"" % (
            r["question_id"], r["category"], q[:200], "..." if len(q) > 200 else ""))
        w.append("- **Respondent:** `%s` (%s)" % (j["respondent_key"], j.get("respondent_name") or r["model_name"]))
        w.append("- **Stored response:** %s" % stored(r["stored_response"]))
        w.append("  - the response's own fields: `error` = %s · `tokens_used` = %s · `generation_time_ms` = %s"
                 % (field(r["error"]), field(r["tokens_used"]), field(r["generation_time_ms"])))
        w.append("- **Judge:** `%s` (%s)" % (j["judge_key"], j.get("judge_name")))
        w.append("- **Judge's score:** **%.2f** weighted · %s" % (
            j["weighted_score"], " · ".join("%s %s" % (d, j["dims"][d]) for d in repro.DIMS)))
        w.append("- **Judge's justification** (`brief_justification`, verbatim):")
        w.append("")
        w.append(quote(j["justification"]))
        w.append("")
        w.append("*Population index %d of %d.*" % (i, len(pop)))
        w.append("")

    with open(OUT, "w") as f:
        f.write("\n".join(w).rstrip("\n") + "\n")
    print("population %d judgments (%d responses); seed %d; picked indices %s" % (len(pop), n_resp, SEED, idx))
    print("data aggregate sha256 %s" % data_digest)
    print("Wrote %s" % os.path.relpath(OUT, os.getcwd()))


if __name__ == "__main__":
    main()
