"""Compare complete-gap strategies against an approved historical histogram."""

import argparse
import json
import math
from pathlib import Path

import pandas as pd

DEFAULT_HISTOGRAM = Path(__file__).resolve().parents[1] / "data" / "gap_histogram.csv"
STRATEGIES = ("smallest_first", "largest_first")


def validate_budget(value):
    """Return a finite, non-negative USD budget for both entry points."""
    try:
        if isinstance(value, bool):
            raise ValueError
        budget = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("Budget must be a finite, non-negative USD amount.") from None
    if not math.isfinite(budget) or budget < 0:
        raise ValueError("Budget must be a finite, non-negative USD amount.")
    return budget


def simulate(histogram, budget, strategy="smallest_first"):
    budget = validate_budget(budget)
    if strategy not in STRATEGIES:
        raise ValueError("Unknown allocation strategy.")
    ordered = histogram.sort_values(
        ["gap", "country", "category"], ascending=[strategy == "smallest_first", True, True]
    )
    remaining = budget
    covered = 0
    allocation = []
    for row in ordered.itertuples(index=False):
        count = min(int(row.count), int(remaining // row.gap))
        if count:
            amount = count * row.gap
            allocation.append(
                dict(country=row.country, category=row.category, fully_covered=count, allocated_usd=float(amount))
            )
            covered += count
            remaining -= amount
    shortfall = float((ordered.gap * ordered["count"]).sum())
    allocated = sum(row["allocated_usd"] for row in allocation)
    return {
        "strategy": strategy,
        "budget_usd": budget,
        "historical_shortfall_usd": shortfall,
        "eligible_records": int(ordered["count"].sum()),
        "fully_covered_records": covered,
        "allocated_usd": allocated,
        "unused_usd": budget - allocated,
        "share_gap_covered": allocated / shortfall if shortfall else 0,
        "allocation": allocation,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", default=100_000)
    parser.add_argument("--country")
    parser.add_argument("--category")
    parser.add_argument("--hist", type=Path, default=DEFAULT_HISTOGRAM)
    args = parser.parse_args()
    try:
        budget = validate_budget(args.budget)
        histogram = pd.read_csv(args.hist)
        numerics = histogram[["gap", "count"]].apply(pd.to_numeric, errors="raise")
        if (
            not numerics.map(math.isfinite).all().all()
            or (numerics <= 0).any().any()
            or (numerics["count"] % 1 != 0).any()
        ):
            raise ValueError("Histogram gaps and counts must be positive, finite, and counts must be whole.")
        histogram = histogram.assign(gap=numerics["gap"], count=numerics["count"])
        if args.country:
            histogram = histogram[histogram.country.eq(args.country)]
        if args.category:
            histogram = histogram[histogram.category.eq(args.category)]
        results = [simulate(histogram, budget, strategy) for strategy in STRATEGIES]
    except (OSError, ValueError, KeyError, AttributeError) as exc:
        parser.error(str(exc))
    summary = [{key: value for key, value in result.items() if key != "allocation"} for result in results]
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
