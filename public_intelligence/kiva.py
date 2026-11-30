"""Read the approved broad aggregates reconstructed from Kiva's Kaggle v5 loan file."""

import json
from pathlib import Path


DEFAULT_ARTIFACT = Path(__file__).with_name("kiva_portfolio.json")
SOURCE_URL = "https://www.kaggle.com/datasets/kiva/data-science-for-good-kiva-crowdfunding"
LICENCE_EVIDENCE_URL = "https://api.kaggle.com/v1/datasets/view/kiva/data-science-for-good-kiva-crowdfunding"
METADATA_URL = "https://api.kaggle.com/v1/datasets/metadata/kiva/data-science-for-good-kiva-crowdfunding"
DOWNLOAD_URL = "https://api.kaggle.com/v1/datasets/download/kiva/data-science-for-good-kiva-crowdfunding/kiva_loans.csv?datasetVersionNumber=5"
LICENCE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
SOURCE_SHA256 = "b20efc20de600b27608d69fe07e728b00a075c3db29849e146b717098f778d92"
RECYCLING = "Recycling and reuse"
OTHER = "Other direct SDG 12 candidates"
MATCHED_SCOPE = (
    "2014–2016 descriptive comparison within common country, sector, posting-year and loan-size strata. "
    "Each retained stratum contained at least 3 direct candidates and 10 comparison records. "
    "Rates weight each stratum by its direct candidate count."
)
PORTFOLIO_COUNTS = ("loans", "direct_candidates", "direct_underfunded")
PORTFOLIO_VALUES = (
    "requested_usd", "funded_usd", "direct_requested_usd", "direct_funded_usd", "direct_historical_gap_usd",
)
MATCHED_COUNTS = ("matched_strata", "direct_matched", "direct_eligible", "comparison_matched")
MATCHED_RATES = ("direct_rate", "comparison_rate")


def portfolio_metadata():
    return {
        "dataset": "Data Science for Good: Kiva Crowdfunding",
        "upstream_version": 5,
        "period": "2014–July 2017",
        "source_url": SOURCE_URL,
        "licence_evidence_url": LICENCE_EVIDENCE_URL,
        "metadata_url": METADATA_URL,
        "download_url": DOWNLOAD_URL,
        "source_sha256": SOURCE_SHA256,
        "licence": "CC0 1.0",
        "licence_url": LICENCE_URL,
        "attribution": "Kiva, Data Science for Good: Kiva Crowdfunding, Kaggle v5. Broad aggregates prepared by Capital360.",
        "analysis_version": "kiva-public-aggregate-v5-1",
        "scope": "Fixed dataset-wide historical summary. No link to survey economies, fictional cases or scenario rows.",
        "definition": (
            "A direct SDG 12 candidate is a historical posting with a narrow stated-use lexical signal. "
            "Recorded positive shortfall is the sum of positive loan amount less funded amount, in USD."
        ),
        "methodology": (
            "Applied the research portfolio's historical lexical screen. Retained only broad portfolio totals, "
            "two pooled candidate category counts and funded sums, and the overall 2014–2016 matched comparison."
        ),
        "limits": (
            "Posting-time historical snapshots and exploratory classifications do not establish current demand, "
            "denied credit or measured environmental impact. Individual records, descriptions, exact-gap bins and "
            "category shortfalls are excluded. Matching is descriptive and does not establish causation."
        ),
    }


def _integer(value):
    return type(value) is int and value >= 0


def _in_range(value, maximum):
    return type(value) in (float, int) and 0 <= value <= maximum


def validate_kiva_portfolio(data):
    if not isinstance(data, dict) or set(data) != {
        "schema_version", "metadata", "portfolio", "categories", "matched_comparison",
    }:
        raise ValueError("Public Kiva data has an unexpected structure.")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1 or data["metadata"] != portfolio_metadata():
        raise ValueError("Public Kiva data has an unknown source or scope.")
    portfolio = data["portfolio"]
    if (
        not isinstance(portfolio, dict) or set(portfolio) != {*PORTFOLIO_COUNTS, *PORTFOLIO_VALUES}
        or any(not _integer(portfolio[key]) for key in PORTFOLIO_COUNTS)
        or any(not _in_range(portfolio[key], 10**12) for key in PORTFOLIO_VALUES)
        or not 0 < portfolio["direct_underfunded"] <= portfolio["direct_candidates"] <= portfolio["loans"]
        or portfolio["direct_funded_usd"] > portfolio["funded_usd"]
        or portfolio["direct_requested_usd"] > portfolio["requested_usd"]
        or portfolio["direct_historical_gap_usd"] > portfolio["direct_requested_usd"]
    ):
        raise ValueError("Public Kiva portfolio totals are invalid.")
    categories = data["categories"]
    if (
        not isinstance(categories, list) or len(categories) != 2
        or any(
            not isinstance(row, dict) or set(row) != {"category", "loans", "funded_usd"}
            or not _integer(row["loans"]) or row["loans"] < 100
            or not _in_range(row["funded_usd"], 10**12)
            for row in categories
        )
        or [row["category"] for row in categories] != [RECYCLING, OTHER]
        or sum(row["loans"] for row in categories) != portfolio["direct_candidates"]
        or sum(row["funded_usd"] for row in categories) != portfolio["direct_funded_usd"]
    ):
        raise ValueError("Public Kiva category aggregates do not satisfy the release scope or reconcile.")
    comparison = data["matched_comparison"]
    if (
        not isinstance(comparison, dict) or set(comparison) != {*MATCHED_COUNTS, *MATCHED_RATES, "scope"}
        or any(not _integer(comparison[key]) or comparison[key] == 0 for key in MATCHED_COUNTS)
        or any(not _in_range(comparison[key], 1) for key in MATCHED_RATES)
        or not comparison["direct_matched"] <= comparison["direct_eligible"] <= portfolio["direct_candidates"]
        or comparison["scope"] != MATCHED_SCOPE
    ):
        raise ValueError("Public Kiva matched comparison is invalid.")
    return data


def load_kiva_portfolio(path=DEFAULT_ARTIFACT):
    return validate_kiva_portfolio(json.loads(Path(path).read_text(encoding="utf-8")))
