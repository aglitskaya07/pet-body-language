"""Summarize manually scored, matched A/B/C observations without altering them."""

import argparse
import json
from pathlib import Path


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def unique_fields(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def summarize(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array of cases")
    seen = set()
    conditions = {a: dict(hits=0, misses=0, mistakes=0, overclaims=0) for a in "ABC"}
    comparisons = {
        pair: {k: {"count": 0, "cases": []} for k in ("better", "worse", "same")}
        for pair in ("B_vs_A", "C_vs_B")
    }
    total = 0
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not nonblank(row.get("case")):
            raise ValueError(f"row {i}: expected a nonempty case ID")
        case = row["case"].strip()
        if case in seen:
            raise ValueError(f"row {i}: duplicate case {case!r}")
        seen.add(case)
        for field in ("note", "audio"):
            if not nonblank(row.get(field)):
                raise ValueError(f"{case}.{field}: expected an explanation")
        hits = {}
        for arm, counts in conditions.items():
            values = row.get(arm)
            if (
                not isinstance(values, list)
                or not values
                or any(type(v) is not int or v not in (0, 1) for v in values)
            ):
                raise ValueError(f"{case}.{arm}: expected a nonempty array of integer 0/1")
            if len(values) != len(row["A"]):
                raise ValueError(f"{case}: different numbers of criteria for A and {arm}")
            hits[arm] = sum(values)
            counts["hits"] += hits[arm]
            counts["misses"] += len(values) - hits[arm]
            for field in ("mistakes", "overclaims"):
                group = row.get(field)
                items = group.get(arm) if isinstance(group, dict) else None
                if not isinstance(items, list) or not all(map(nonblank, items)):
                    raise ValueError(
                        f"{case}.{field}.{arm}: expected an array of nonempty strings"
                    )
                counts[field] += len(items)
        total += len(row["A"])
        for new, old in (("B", "A"), ("C", "B")):
            delta = hits[new] - hits[old]
            outcome = "better" if delta > 0 else "worse" if delta < 0 else "same"
            group = comparisons[f"{new}_vs_{old}"][outcome]
            group["cases"].append(case)
            group["count"] += 1
    return dict(
        case_count=len(rows), criteria_total=total, conditions=conditions, comparisons=comparisons
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scores", type=Path, help="path to scores.json")
    args = parser.parse_args()
    try:
        data = json.loads(args.scores.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
        print(json.dumps(summarize(data), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.error(str(error))
