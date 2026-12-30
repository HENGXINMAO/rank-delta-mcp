"""Compare two retrieval runs judged against the same queries."""

import argparse
import json
import math
import sys
from pathlib import Path
from statistics import fmean
from typing import Any


def _ids(row, key):
    values = row.get(key)
    if not isinstance(values, list) or not all(
        isinstance(v, str) and v.strip() for v in values
    ):
        raise ValueError(f"{key} must be an array of nonempty string IDs")
    return values


def score(ranking, relevant, k):
    """Repeated hits consume slots, but only the first earns credit."""
    seen, hits = set(), []
    for rank, doc in enumerate(ranking[:k], 1):
        if doc in relevant and doc not in seen:
            hits.append(rank)
        seen.add(doc)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(len(relevant), k)))
    return {
        "recall": len(hits) / len(relevant),
        "mrr": 1 / hits[0] if hits else 0.0,
        "ndcg": sum(1 / math.log2(rank + 1) for rank in hits) / ideal,
        "duplicates": len(ranking[:k]) - len(seen),
    }


def compare(rows: list[dict], k: int = 5) -> dict[str, Any]:
    """Report paired Recall, MRR and binary nDCG at k. No network or file access."""
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a nonempty array of queries")
    cases, ids = [], set()
    for i, row in enumerate(rows, 1):
        try:
            qid = row.get("id") if isinstance(row, dict) else None
            if not isinstance(qid, str) or not qid.strip() or qid in ids:
                raise ValueError("expected a unique nonempty query id")
            ids.add(qid)
            relevant = set(_ids(row, "relevant"))
            if not relevant:
                raise ValueError("at least one relevance judgment is required")
            base = _ids(row, "base")
            trial = _ids(row, "trial")
        except ValueError as error:
            raise ValueError(f"row {i}: {error}") from error
        a, b = score(base, relevant, k), score(trial, relevant, k)
        cases.append(
            {
                "id": qid,
                "lost": sorted((set(base[:k]) - set(trial[:k])) & relevant),
                "gained": sorted((set(trial[:k]) - set(base[:k])) & relevant),
                "base": a,
                "trial": b,
                "delta": {key: b[key] - a[key] for key in a},
            }
        )
    summary = {
        key: {
            side: fmean(c[side][key] for c in cases)
            for side in ("base", "trial", "delta")
        }
        for key in cases[0]["base"]
    }
    cases.sort(key=lambda c: (c["delta"]["ndcg"], c["id"]))
    return {"k": k, "queries": len(cases), "metrics": summary, "cases": cases}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON array of paired rankings")
    parser.add_argument("-k", type=int, default=5)
    parser.add_argument(
        "--max-ndcg-drop", type=float, help="absolute mean drop allowed"
    )
    parser.add_argument(
        "--fail-on-lost", action="store_true", help="flag any lost relevant ID"
    )
    args = parser.parse_args(argv)
    limit = args.max_ndcg_drop
    if limit is not None and not 0 <= limit <= 1:
        parser.error("max-ndcg-drop must be between 0 and 1")
    try:
        report = compare(json.loads(args.input.read_text(encoding="utf-8-sig")), args.k)
    except (OSError, ValueError) as err:
        parser.error(str(err))
    # Redirected stdout can use a legacy code page even for UTF-8 input.
    encoding = getattr(sys.stdout, "encoding", None)
    escape_ids = encoding not in (None, "utf-8", "utf8")
    print(json.dumps(report, ensure_ascii=escape_ids, indent=2))
    dropped = limit is not None and report["metrics"]["ndcg"]["delta"] < -limit - 1e-12
    return int(
        dropped or (args.fail_on_lost and any(c["lost"] for c in report["cases"]))
    )


if __name__ == "__main__":
    sys.exit(main())
