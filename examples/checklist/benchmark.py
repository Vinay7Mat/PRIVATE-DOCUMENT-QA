"""Small local benchmark of the complete checklist pipeline."""

import argparse
import json
import statistics
import time

from checklist import DEMO, checklist

CASES = [
    ("fair", DEMO, [(2, "submit the budget", "Maya", "Friday"),
                    (3, "send the invitations", "Leo", "June 5"),
                    (4, "return the keys", None, None)]),
    ("info", "Campus update\nThe library is closed on Monday.", []),
    ("handoff", "Alex signed the form yesterday.\nPriya must send the receipt by Tuesday.",
     [(2, "send the receipt", "Priya", "Tuesday")]),
    ("request", "Please renew your membership by March 1.", [(1, "renew your membership", None, "March 1")]),
]


def score(items, expected):
    remaining = list(expected)
    for item in items:
        key = tuple(item[k] for k in ("line", "action", "owner", "deadline"))
        if key in remaining:
            remaining.remove(key)
    hits = len(expected) - len(remaining)
    return hits, len(items) - hits, len(remaining)


def benchmark(model, repeats=1, reader=checklist):
    # Exclude model loading from measured calls.
    reader("Please close the door.", model)
    runs = []
    for _ in range(repeats):
        for name, text, expected in CASES:
            start = time.perf_counter()
            result = reader(text, model)
            elapsed = time.perf_counter() - start
            tp, fp, fn = score(result["items"], expected)
            runs.append(dict(case=name, seconds=round(elapsed, 4), tp=tp, fp=fp, fn=fn,
                             skipped=result["skipped"], items=result["items"]))
    tp, fp, fn = (sum(r[key] for r in runs) for key in ("tp", "fp", "fn"))
    return dict(model=model, exact_matches=tp, extra=fp, missed=fn,
                f1=round(2 * tp / (2 * tp + fp + fn), 4),
                median_seconds=statistics.median(r["seconds"] for r in runs), runs=runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", default=["qwen3.5:0.8b", "gemma4:e4b"])
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    print(json.dumps([benchmark(model, args.repeats) for model in args.models], indent=2))
