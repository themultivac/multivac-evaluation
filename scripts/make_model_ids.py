#!/usr/bin/env python3
"""
Exact model identifiers for every registry key in the frozen peer-matrix data,
written to results/model_ids.md.

Pulled ENTIRELY from the frozen data (data/peer_matrix/*/model_metadata.json for the
API model string and routing provider; results.json timestamps for the call date range).
Nothing is reconstructed from display names: keys with no recorded model_metadata entry
are listed explicitly as "not recorded in the frozen data" rather than inferred.

No API calls -- frozen data only.
"""
import json
import glob
import os
from collections import defaultdict

HERE = os.path.dirname(__file__)
DATA = sorted(glob.glob(os.path.join(HERE, "..", "data", "peer_matrix", "EVAL-*")))
OUT = os.path.join(HERE, "..", "results", "model_ids.md")


def md(s):
    return str(s).replace("|", "\\|")


def main():
    meta = {}                       # key -> {model_id, provider}
    dates = defaultdict(list)       # key -> [YYYY-MM-DD]
    names = {}                      # key -> display name
    for d in DATA:
        rp = os.path.join(d, "results.json")
        if not os.path.exists(rp):
            continue
        ev = json.load(open(rp))
        day = (ev.get("timestamp") or "")[:10]
        for k in ev.get("models_used", []):
            if day:
                dates[k].append(day)
        for j in ev.get("judgments", []):
            if j.get("respondent_name"):
                names[j["respondent_key"]] = j["respondent_name"]
            if j.get("judge_name"):
                names.setdefault(j["judge_key"], j["judge_name"])
        mp = os.path.join(d, "model_metadata.json")
        if os.path.exists(mp):
            for k, v in json.load(open(mp)).items():
                if k not in meta and v.get("model_id"):
                    meta[k] = {"model_id": v.get("model_id"),
                               "provider": v.get("provider") or "not recorded"}

    keys = sorted(dates)
    have = [k for k in keys if k in meta]
    lack = [k for k in keys if k not in meta]

    L = ["## Model identifiers", "",
         "Exact model identifiers for the registry keys in `model_list.md`, taken from the frozen "
         "data. *API model string* and *routing* are read from `model_metadata.json`; *call dates* "
         "are the first and last peer-matrix evaluation timestamps in which the key appears. Keys "
         "whose identifier was not recorded in the frozen data are listed separately below and are "
         "*not* reconstructed.",
         "",
         "| Registry key | API model string | Routing | Call dates |",
         "| --- | --- | --- | --- |"]
    for k in have:
        ds = sorted(dates[k])
        span = ds[0] if ds[0] == ds[-1] else f"{ds[0]} to {ds[-1]}"
        L.append(f"| `{md(k)}` | `{md(meta[k]['model_id'])}` | {md(meta[k]['provider'])} | {span} |")
    n_meta = len([d for d in DATA if os.path.exists(os.path.join(d, "model_metadata.json"))])
    L += ["",
          f"**Identifiers not recorded in the frozen data ({len(lack)} of {len(keys)} registry "
          f"keys).** The per-evaluation `model_metadata.json` file was added to the pipeline partway "
          f"through the campaign and is present in {n_meta} of {len(DATA)} peer-matrix evaluations. "
          "For the following keys no API model string is recorded anywhere in the frozen dataset, "
          "and we do not reconstruct one; only the display name and call dates are known:",
          ""]
    for k in lack:
        ds = sorted(dates[k])
        span = ds[0] if ds[0] == ds[-1] else f"{ds[0]} to {ds[-1]}"
        L.append(f"- `{md(k)}` ({md(names.get(k, k))}) — {span}")

    open(OUT, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"Wrote {OUT}: {len(have)} keys with recorded identifiers, {len(lack)} without.")


if __name__ == "__main__":
    main()
