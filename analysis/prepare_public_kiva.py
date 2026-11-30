"""Generate only broad, non-identifiable historical research totals from the pinned Kaggle loan file."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.analyze import CLEAN, PATTERNS, codes
from public_intelligence.kiva import (
    DEFAULT_ARTIFACT, MATCHED_SCOPE, OTHER, RECYCLING, SOURCE_SHA256, portfolio_metadata, validate_kiva_portfolio,
)


def matched_comparison(data):
    eligible = data.loc[
        data.year.isin((2014, 2015, 2016)) & data.code.notna() & data.text_available
        & (data.direct | ~data.clean),
        ["code", "sector", "year", "loan_amount", "direct", "under"],
    ].copy()
    eligible["amount_band"] = pd.cut(eligible.loan_amount, [-np.inf, 250, 500, 1000, 2000, np.inf], labels=False)
    strata = eligible.groupby(["code", "sector", "year", "amount_band", "direct"], observed=True).under.agg(
        ["size", "mean"]
    ).unstack("direct").dropna()
    strata = strata.loc[(strata[("size", False)] >= 10) & (strata[("size", True)] >= 3)]
    weights = strata[("size", True)]
    return {
        "direct_rate": float(np.average(strata[("mean", True)], weights=weights)),
        "comparison_rate": float(np.average(strata[("mean", False)], weights=weights)),
        "matched_strata": len(strata),
        "direct_matched": int(weights.sum()),
        "direct_eligible": int(eligible.direct.sum()),
        "comparison_matched": int(strata[("size", False)].sum()),
        "scope": MATCHED_SCOPE,
    }


def prepare_kiva(source_path, output_path):
    with source_path.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != SOURCE_SHA256:
            raise ValueError("Source does not match the pinned Kaggle v5 loan CSV.")
    data = pd.read_csv(
        source_path, usecols=["id", "loan_amount", "funded_amount", "country", "country_code", "sector", "use", "posted_time"]
    )
    if not data.id.is_unique:
        raise ValueError("Unexpected duplicate Kiva source records.")
    posted = pd.to_datetime(data.posted_time, utc=True, errors="raise")
    data["year"] = posted.dt.year
    data["code"] = data.country_code.map({value: codes(value) for value in data.country_code.dropna().unique()})
    data.loc[data.country.eq("Namibia") & data.code.isna(), "code"] = "NAM"
    data["gap"] = (data.loan_amount - data.funded_amount).clip(lower=0)
    data["under"] = data.gap.gt(0)
    description = data["use"].fillna("").str.lower()
    data["text_available"] = description.str.strip().ne("")
    matches = pd.DataFrame({name: description.str.contains(pattern, regex=True) for name, pattern in PATTERNS.items()})
    data["direct"] = matches.any(axis=1)
    data["clean"] = description.str.contains(CLEAN, regex=True)
    direct = data.loc[data.direct]
    recycling_only = matches[RECYCLING] & matches.sum(axis=1).eq(1)
    groups = (
        (RECYCLING, data.loc[recycling_only]),
        (OTHER, data.loc[data.direct & ~recycling_only]),
    )
    artifact = validate_kiva_portfolio({
        "schema_version": 1,
        "metadata": portfolio_metadata(),
        "portfolio": {
            "loans": len(data),
            "requested_usd": float(data.loan_amount.sum()),
            "funded_usd": float(data.funded_amount.sum()),
            "direct_candidates": len(direct),
            "direct_requested_usd": float(direct.loan_amount.sum()),
            "direct_funded_usd": float(direct.funded_amount.sum()),
            "direct_historical_gap_usd": float(direct.gap.sum()),
            "direct_underfunded": int(direct.under.sum()),
        },
        "categories": [
            {"category": name, "loans": len(group), "funded_usd": float(group.funded_amount.sum())}
            for name, group in groups
        ],
        "matched_comparison": matched_comparison(data),
    })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    return artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT_ARTIFACT)
    args = parser.parse_args()
    try:
        artifact = prepare_kiva(args.source, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Prepared broad historical aggregates from {artifact['portfolio']['loans']:,} Kiva v5 postings.")


if __name__ == "__main__":
    main()
