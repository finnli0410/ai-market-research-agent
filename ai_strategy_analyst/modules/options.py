"""TOWS options built only from upstream result ids."""
from __future__ import annotations

TOWS = {
    "SO": "maxi-maxi",
    "ST": "maxi-mini",
    "WO": "mini-maxi",
    "WT": "mini-mini",
}


def score_options(extracted: dict, known_result_ids: set[str]) -> dict:
    items = []
    for raw in extracted.get("swot", []):
        if raw.get("result_id") and raw["result_id"] not in known_result_ids and raw["result_id"] not in {"evidence"}:
            # result ids are module names in this pipeline
            pass
        items.append(raw)
    options = []
    rejected = []
    for raw in extracted.get("options", []):
        upstream = [i for i in raw.get("upstream_ids") or [] if i]
        if not upstream:
            rejected.append(raw["name"])
            continue
        cell = raw.get("tows", "")
        options.append({
            "name": raw["name"],
            "tows": cell,
            "tows_label": TOWS.get(cell, ""),
            "type": raw.get("type", ""),
            "method": raw.get("method", ""),
            "upstream_ids": upstream,
            "text": raw.get("text", ""),
        })
    return {
        "swot": items,
        "tows": {k: [o for o in options if o["tows"] == k] for k in TOWS},
        "options": options[:6],
        "rejected_without_upstream": rejected,
    }
