"""Prepare the public country-only artifact from the official World Bank CSV."""

import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

from public_intelligence.findex import (
    DEFAULT_ARTIFACT, INDICATORS, SOURCE_SHA256, SURVEY_YEAR, artifact_metadata, validate_findex,
)


MISSING = {"", "na", "n/a", "..", "."}
NATIONAL_INCOME_GROUPS = {"High income", "Upper middle income", "Lower middle income", "Low income"}
REQUIRED_FIELDS = {
    "codewb", "countrynewwb", "year", "group", "group2", "incomegroupwb24", "regionwb24_hi",
    *(indicator["source_field"] for indicator in INDICATORS.values()),
}


def public_percent(value):
    value = value.strip()
    if value.lower() in MISSING:
        return None
    try:
        proportion = Decimal(value)
    except InvalidOperation:
        raise ValueError("Invalid Global Findex source proportion.") from None
    if not proportion.is_finite() or not 0 <= proportion <= 1:
        raise ValueError("Global Findex source proportions must lie between 0 and 1.")
    return float(proportion * 100)


def extract_country_rows(source):
    reader = csv.DictReader(source)
    if not REQUIRED_FIELDS <= set(reader.fieldnames or ()) or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("Unexpected Global Findex CSV columns.")
    countries = []
    for row in reader:
        if None in row or any(row[field] is None for field in REQUIRED_FIELDS):
            raise ValueError("Malformed Global Findex CSV row.")
        if (
            row["year"] != str(SURVEY_YEAR) or row["group"] != "all" or row["group2"] != "all"
            or row["incomegroupwb24"] not in NATIONAL_INCOME_GROUPS
            or row["regionwb24_hi"].strip().lower() in MISSING
        ):
            continue
        countries.append({
            "code": row["codewb"],
            "country": row["countrynewwb"],
            **{key: public_percent(row[indicator["source_field"]]) for key, indicator in INDICATORS.items()},
        })
    return sorted(countries, key=lambda row: row["code"])


def prepare_findex(source_path, output_path):
    raw = source_path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source does not match the pinned World Bank country-level release.")
    countries = extract_country_rows(StringIO(raw.decode("utf-8-sig"), newline=""))
    artifact = validate_findex({"schema_version": 1, "metadata": artifact_metadata(), "countries": countries})
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    return artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT_ARTIFACT)
    args = parser.parse_args()
    try:
        data = prepare_findex(args.source, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Prepared {len(data['countries'])} country-level economies for the {SURVEY_YEAR} survey wave.")


if __name__ == "__main__":
    main()
