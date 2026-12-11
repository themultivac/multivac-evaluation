#!/usr/bin/env python3
"""Export the frozen Blind Peer Matrix data as the flat release files.

Reads data/peer_matrix/EVAL-*/results.json and model_metadata.json (read-only) and
writes, into the target folder:

    data/questions.jsonl    one row per unique question (198)
    data/responses.jsonl    one row per stored response (2,826), with truncation flags
    data/judgments.jsonl    one row per judgment slot (27,540), self-exclusions included
    data/models.jsonl       one row per model key (55): display name, family, API id if recorded
    data/MANIFEST.json      row counts and sha256 of every file written

Truncation flags reuse runs/2026-11-29-repro/repro.py unchanged, so the release's
"truncated" and "intact" match the 2026-11-29 reproduction run exactly.

Usage:
    .venv/bin/python scripts/export_release.py /path/to/blind-peer-matrix
"""
import glob
import hashlib
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(REPO, "runs", "2026-11-29-repro"))
sys.path.insert(0, HERE)

import repro  # noqa: E402
import within_response_bias as wrb  # noqa: E402


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    out = os.path.join(os.path.abspath(sys.argv[1]), "data")
    os.makedirs(out, exist_ok=True)

    responses, judgments, qchars, _ = repro.load()
    est, _, _ = repro.prompt_tokens(list(responses.values()), qchars)

    # questions: one row per id; text and category must agree across re-runs
    questions = {}
    for r in responses.values():
        q = questions.setdefault(r["question_id"], {
            "question_id": r["question_id"], "category": r["category"],
            "question_text": r["question_text"], "n_evaluations": 0, "_evals": set()})
        if q["question_text"] != r["question_text"] or q["category"] != r["category"]:
            raise SystemExit("question %s differs across evaluations" % r["question_id"])
        q["_evals"].add(r["evaluation_id"])
    for q in questions.values():
        q["n_evaluations"] = len(q.pop("_evals"))

    # models: display name and family from the data, API id from model_metadata.json
    api_ids, settings, names = {}, {}, {}
    for p in sorted(glob.glob(os.path.join(repro.DATA_DIR, "EVAL-*", "model_metadata.json"))):
        with open(p) as f:
            meta = json.load(f)
        for k, m in meta.items():
            if m.get("model_id"):
                api_ids.setdefault(k, set()).add(m["model_id"])
            if m.get("inference_settings"):
                settings.setdefault(k, set()).add(json.dumps(m["inference_settings"], sort_keys=True))
    for r in responses.values():
        names.setdefault(r["model_key"], set()).add(r["model_name"])
    models = []
    for k in sorted(names):
        ids = sorted(api_ids.get(k, []))
        models.append({
            "model_key": k,
            "display_names": sorted(n for n in names[k] if n),
            "family": wrb.MODEL_TO_FAMILY.get(k, "unknown"),
            "api_model_ids": ids,
            "api_model_id_recorded": bool(ids),
            "inference_settings_recorded": [json.loads(s) for s in sorted(settings.get(k, []))],
        })

    resp_rows = []
    for (eid, mk), r in sorted(responses.items()):
        fence = (not r["empty"]) and r["fence_truncated"]
        budget = repro.budget_hit(r, est)
        truncated = fence or budget
        resp_rows.append({
            "evaluation_id": eid, "question_id": r["question_id"], "category": r["category"],
            "model_key": mk, "model_name": r["model_name"],
            "response": r["stored_response"],
            "tokens_used": r["tokens_used"], "generation_time_ms": r["generation_time_ms"],
            "error": r["error"],
            "empty": r["empty"],
            "fence_truncated": fence,
            "budget_hit": budget,
            "truncated": truncated,
            "intact": (not r["empty"]) and not truncated,
        })

    judg_rows = []
    for j in judgments:
        row = {"evaluation_id": j["evaluation_id"], "question_id": j["question_id"],
               "category": j["category"],
               "judge_key": j["judge_key"], "respondent_key": j["respondent_key"]}
        row.update(j["dims"])
        row.update({"weighted_score": j["weighted_score"],
                    "justification": j["justification"], "error": j["error"]})
        judg_rows.append(row)

    files = {
        "questions.jsonl": sorted(questions.values(), key=lambda q: q["question_id"]),
        "responses.jsonl": resp_rows,
        "judgments.jsonl": judg_rows,
        "models.jsonl": models,
    }
    manifest = {"source": "themultivac/multivac-evaluation data/peer_matrix (frozen)",
                "exported_by": "scripts/export_release.py", "files": {}}
    for name, rows in files.items():
        path = os.path.join(out, name)
        write_jsonl(path, rows)
        manifest["files"][name] = {"rows": len(rows), "sha256": sha256(path)}
    manifest["counts"] = {
        "evaluations": len({r["evaluation_id"] for r in resp_rows}),
        "unique_questions": len(questions),
        "models": len(models),
        "models_with_api_id_recorded": sum(m["api_model_id_recorded"] for m in models),
        "judgment_errors": dict(Counter(
            "none" if j["error"] is None else
            ("self_judgment_excluded" if j["error"] == "self_judgment_excluded" else "judge_failure")
            for j in judg_rows)),
    }
    with open(os.path.join(out, "MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(json.dumps(manifest["counts"], indent=2))


if __name__ == "__main__":
    main()
