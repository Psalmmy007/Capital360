"""Read the standalone, country-level Global Findex 2024 indicators."""

import json
from pathlib import Path
import re


DEFAULT_ARTIFACT = Path(__file__).with_name("findex_countries.json")
SOURCE_URL = "https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/GlobalFindexDatabase2025.csv"
RELEASE_URL = "https://www.worldbank.org/en/publication/globalfindex/download-data"
GLOSSARY_URL = "https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/GlobalFindex2025-glossary.xlsx"
METHODOLOGY_URL = "https://www.worldbank.org/en/publication/globalfindex/methodology"
LICENCE_URL = "https://creativecommons.org/licenses/by/4.0/"
LICENCE_EVIDENCE_URL = "https://reproducibility.worldbank.org/catalog/693/study-description"
TERMS_URL = "https://www.worldbank.org/ext/en/legal/terms-conditions/datasets"
SOURCE_SHA256 = "dce89f60a9aceaf60a7be62b56b6a52e4d47405ee48fe2e2227da60f2a9d51cd"
GLOSSARY_SHA256 = "8eb99754e6e18d6831c133cc743d8207cc657baedc3447588a574fd3d935f923"
SURVEY_YEAR = 2024
EXPECTED_ECONOMIES = 141
EXPECTED_MOBILE_MISSING = 60
FIELDS = ("fi_account_pct", "mobile_money_account_pct")
INDICATORS = {
    "fi_account_pct": {
        "source_field": "fiaccount_t_d",
        "glossary_code": "fiaccount.t.d",
        "name": "Bank or similar financial institution account (%, age 15+)",
        "definition": (
            "The percentage of respondents who report having an account (by themselves or together "
            "with someone else) at a bank or another similar financial institution."
        ),
    },
    "mobile_money_account_pct": {
        "source_field": "mobileaccount_t_d",
        "glossary_code": "mobileaccount.t.d",
        "name": "Mobile money account (%, age 15+)",
        "definition": "The percentage of respondents who report personally using a mobile money service in the past year.",
    },
}
ACCESS_GAP_DEFINITION = (
    "100 minus the financial institution account percentage. This is the share without a bank or similar "
    "financial institution account. It can include mobile money users and does not measure the share without any account."
)


def artifact_metadata():
    return {
        "dataset": "Global Findex Database 2025",
        "dataset_version": "findex-country-2024-v1",
        "survey_year": SURVEY_YEAR,
        "population": "National civilian, noninstitutionalized adults aged 15 and above",
        "source_url": SOURCE_URL,
        "release_url": RELEASE_URL,
        "glossary_url": GLOSSARY_URL,
        "methodology_url": METHODOLOGY_URL,
        "licence": "CC BY 4.0",
        "licence_url": LICENCE_URL,
        "licence_evidence_url": LICENCE_EVIDENCE_URL,
        "terms_url": TERMS_URL,
        "source_sha256": SOURCE_SHA256,
        "glossary_sha256": GLOSSARY_SHA256,
        "attribution": "The World Bank: Global Findex Database 2025: World Bank country-level data, based on Gallup World Poll surveys.",
        "definitions": {
            **{key: indicator["definition"] for key, indicator in INDICATORS.items()},
            "financial_access_gap_pct": ACCESS_GAP_DEFINITION,
        },
        "indicators": INDICATORS,
        "transformation": (
            "Selected survey year 2024, all-adult national groups and economy rows. Retained economy code and name "
            "and two indicators, expressed source proportions as percentages, and preserved missing estimates as null."
        ),
        "limits": (
            "National survey estimates describe adults aged 15 and above in the surveyed economy. "
            "Account measures can overlap. Missing values are unavailable. Neither account ownership nor its "
            "complement measures an individual borrower, present investment demand or portfolio credit risk."
        ),
    }


def _valid_percent(value):
    return value is None or (type(value) in (float, int) and 0 <= value <= 100)


def validate_findex(data):
    if not isinstance(data, dict) or set(data) != {"schema_version", "metadata", "countries"}:
        raise ValueError("Findex data has an unexpected structure.")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1 or data["metadata"] != artifact_metadata():
        raise ValueError("Findex data has an unknown schema, release or attribution.")
    countries = data["countries"]
    if not isinstance(countries, list) or len(countries) != EXPECTED_ECONOMIES:
        raise ValueError("Findex data has unexpected national economy coverage.")
    codes = set()
    for row in countries:
        if (
            not isinstance(row, dict) or set(row) != {"code", "country", *FIELDS}
            or not isinstance(row["code"], str) or not re.fullmatch(r"[A-Z]{3}", row["code"])
            or not isinstance(row["country"], str) or not row["country"].strip()
            or row["code"] in codes or any(not _valid_percent(row[field]) for field in FIELDS)
        ):
            raise ValueError("Findex data contains a malformed or duplicate economy row.")
        codes.add(row["code"])
    if any(row["fi_account_pct"] is None for row in countries) or (
        sum(row["mobile_money_account_pct"] is None for row in countries) != EXPECTED_MOBILE_MISSING
    ):
        raise ValueError("Findex data has unexpected missing indicator coverage.")
    return data


def load_findex(path=DEFAULT_ARTIFACT):
    """Load a local, release-validated national artifact without network access."""
    return validate_findex(json.loads(Path(path).read_text(encoding="utf-8")))


def financial_access_gap_pct(country):
    """Calculate the FI-account ownership complement without imputing missing values."""
    value = country.get("fi_account_pct")
    if not _valid_percent(value):
        raise ValueError("Financial institution account ownership must lie between 0 and 100.")
    return None if value is None else 100 - value
