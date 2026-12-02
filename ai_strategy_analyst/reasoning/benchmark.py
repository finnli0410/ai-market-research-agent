"""R3. Ratios and growth against named rivals. Levels are not the comparison."""
from __future__ import annotations

from statistics import median


def cagr(start: float, end: float, years: float) -> float:
    if start <= 0 or years <= 0:
        raise ValueError("CAGR needs a positive base and year span")
    return (end / start) ** (1 / years) - 1


def gap_trend(gap_then: float, gap_now: float) -> str:
    """Closing means the company is nearer the best rival than it was. Higher gap is better (company − best)."""
    if abs(gap_now - gap_then) < 1e-9:
        return "unchanged"
    return "closing" if gap_now > gap_then else "widening"


def _series_map(rows: list[dict]) -> dict[tuple[str, str, int], dict]:
    out = {}
    for row in rows:
        out[(row["entity"], row["metric"], int(row["year"]))] = row
    return out


def build_benchmark(rows: list[dict], company: str, peers: list[str],
                    years: tuple[int, int], metrics: list[str]) -> dict:
    """rows: entity, metric, year, value, unit, currency, definition, evidence_id.

    A row whose currency or definition differs from the company's row is excluded.
    Peers with no row are kept and marked insufficient evidence.
    """
    index = _series_map(rows)
    tables = []
    for metric in metrics:
        company_now = index.get((company, metric, years[1]))
        company_then = index.get((company, metric, years[0]))
        if not company_now or not company_then:
            tables.append({"metric": metric, "insufficient": True, "reason": "company series incomplete"})
            continue
        comparable = []
        excluded = []
        missing = []
        for peer in peers:
            now = index.get((peer, metric, years[1]))
            then = index.get((peer, metric, years[0]))
            if now is None or then is None:
                missing.append(peer)
                continue
            if now.get("currency") != company_now.get("currency") or now.get("definition") != company_now.get("definition"):
                excluded.append({
                    "entity": peer,
                    "reason": "currency or metric definition differs; not compared",
                    "evidence_id": now["evidence_id"],
                })
                continue
            comparable.append({
                "entity": peer,
                "now": float(now["value"]),
                "then": float(then["value"]),
                "evidence_ids": [then["evidence_id"], now["evidence_id"]],
                "growth": cagr(float(then["value"]), float(now["value"]), years[1] - years[0]),
            })
        company_growth = cagr(float(company_then["value"]), float(company_now["value"]), years[1] - years[0])
        best = max(comparable, key=lambda r: r["now"]) if comparable else None
        med = median([r["now"] for r in comparable]) if comparable else None
        gap_now = float(company_now["value"]) - best["now"] if best else None
        gap_then = float(company_then["value"]) - best["then"] if best else None
        evidence_ids = [company_then["evidence_id"], company_now["evidence_id"]]
        if best:
            evidence_ids += best["evidence_ids"]
        tables.append({
            "metric": metric,
            "unit": company_now.get("unit", ""),
            "currency": company_now.get("currency", ""),
            "definition": company_now.get("definition", ""),
            "company_now": float(company_now["value"]),
            "company_then": float(company_then["value"]),
            "company_growth": company_growth,
            "rivals": comparable,
            "missing": missing,
            "excluded": excluded,
            "median": med,
            "best_entity": best["entity"] if best else "",
            "best_now": best["now"] if best else None,
            "gap_vs_best": gap_now,
            "gap_vs_median": (float(company_now["value"]) - med) if med is not None else None,
            "trend": gap_trend(gap_then, gap_now) if gap_then is not None and gap_now is not None else "",
            "growth_ratio_vs_best": (company_growth / best["growth"]) if best and best["growth"] else None,
            "level_ratio_now": (float(company_now["value"]) / best["now"]) if best and best["now"] else None,
            "level_ratio_then": (float(company_then["value"]) / best["then"]) if best and best["then"] else None,
            "evidence_ids": evidence_ids,
            "years": years,
        })
    return {"metrics": tables, "peers": list(peers), "company": company, "years": years}


RELATIVE_WORDS = ("leader", "stronger", "faster")


def sentence_has_ratio(sentence: str, rival_names: list[str]) -> bool:
    has_rival = any(name and name in sentence for name in rival_names)
    has_ratio = "/" in sentence or "ratio" in sentence.lower() or "cagr" in sentence.lower() or "gap" in sentence.lower()
    return has_rival and has_ratio
