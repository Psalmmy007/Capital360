"""Definitions and validation for proposed project-level SDG 12 monitoring."""

from dataclasses import dataclass
from decimal import Decimal
from math import isfinite
from numbers import Real


FRAMEWORK_VERSION = "sdg12-project-monitoring-1.0.0"
REPORTING_PERIODS = ("Monthly", "Quarterly", "Annually")


@dataclass(frozen=True)
class Indicator:
    target: str
    name: str
    definition: str
    unit: str
    verification_evidence: str
    responsible_party: str
    limitations: str


INDICATORS = {
    "water_consumption": Indicator(
        "12.2", "Water consumption", "Metered water used within the named facility and reporting period.",
        "m³", "Dated meter readings, utility invoices and a facility boundary.",
        "Facility operations lead",
        "Use the same meter boundary and track changes in output, rainfall and operating days.",
    ),
    "water_savings": Indicator(
        "12.2", "Water savings", "Comparable baseline water use minus reporting-period water use.",
        "m³", "Baseline and current meter logs with operating days and output records.",
        "Facility operations lead",
        "Document the comparator and any normalization. Lower use during downtime does not establish efficiency.",
    ),
    "energy_consumption": Indicator(
        "12.2", "Energy consumption", "Metered electricity consumed by the defined facility or equipment.",
        "kWh", "Electricity meters, bills and records of the equipment covered.",
        "Facilities or energy manager",
        "Scope this indicator to electricity. Track unmetered fuels separately under a documented method.",
    ),
    "energy_savings": Indicator(
        "12.2", "Energy savings", "Comparable baseline electricity use minus reporting-period electricity use.",
        "kWh", "Baseline and current meter readings, production logs and operating schedules.",
        "Facilities or energy manager",
        "Account for changes in output, weather and operating hours. Energy savings do not quantify emissions.",
    ),
    "material_consumption": Indicator(
        "12.2", "Material consumption", "Mass of defined material inputs consumed within the operating boundary.",
        "kg", "Stock ledger, production logs, purchase records and material specifications.",
        "Production supervisor",
        "Reconcile opening and closing stocks. Purchases alone can misstate materials consumed.",
    ),
    "resource_intensity": Indicator(
        "12.2", "Resource intensity", "Mass of defined material consumed divided by comparable units of output.",
        "kg per unit of output", "Material ledger, output records and the agreed output-unit specification.",
        "Production supervisor",
        "Keep product mix and denominator consistent. An intensity change can coexist with higher total use.",
    ),
    "food_preserved": Indicator(
        "12.3", "Food preserved", "Mass of food meeting quality criteria after the specified storage or processing period.",
        "kg", "Incoming and outgoing weight records, batch logs and quality checks.",
        "Food safety or inventory lead",
        "Record commodity and storage time. Preserved volume alone does not show how much loss was prevented.",
    ),
    "food_loss_prevented": Indicator(
        "12.3", "Food loss prevented", "Comparable baseline food loss minus food loss in the reporting period.",
        "kg", "Batch weights and loss logs, with the comparator's throughput and season documented.",
        "Food safety or inventory lead",
        "Normalize for comparable product mix and volumes. A change against baseline does not establish attribution.",
    ),
    "spoilage_rate": Indicator(
        "12.3", "Spoilage rate", "Mass spoiled divided by mass handled for the specified product and period, multiplied by 100.",
        "%", "Weighed spoilage log, batch intake records and a consistent rejection definition.",
        "Food safety or inventory lead",
        "Use a nonzero denominator and consistent grading. Rate changes are reported in percentage points.",
    ),
    "storage_loss": Indicator(
        "12.3", "Storage loss", "Mass of food written off during the specified storage stage and period.",
        "kg", "Stock reconciliation, weighings and inventory adjustment records.",
        "Warehouse or inventory supervisor",
        "Separate disposal from moisture loss, theft, measurement error and inventory transfers.",
    ),
    "materials_recovered": Indicator(
        "12.5", "Materials recovered", "Mass of defined materials separated and accepted for reuse or recycling.",
        "kg", "Weighbridge tickets, sorting logs and downstream acceptance records.",
        "Waste operations lead",
        "Exclude contamination and rejected loads. Record each batch once at the agreed measurement point.",
    ),
    "waste_diverted": Indicator(
        "12.5", "Waste diverted from disposal", "Mass with documented destinations consistent with the agreed diversion policy.",
        "kg", "Waste manifests, destination receipts and a reconciliation to total waste generated.",
        "Waste operations lead",
        "State the permitted destinations and exclude unverified transfers or overlapping counts.",
    ),
    "products_refurbished": Indicator(
        "12.5", "Products refurbished", "Count of distinct products restored to documented working condition.",
        "products", "Unique item IDs, work orders and independent quality sign-off records.",
        "Refurbishment or quality lead",
        "Exclude rejected items and duplicate jobs. Counts do not estimate extra product life.",
    ),
    "materials_reused": Indicator(
        "12.5", "Materials reused", "Mass of defined materials demonstrably used again within the reporting boundary.",
        "kg", "Stock movement records, issue notes and confirmation of reuse by the receiving operation.",
        "Production or materials supervisor",
        "Distinguish recorded reuse from collection, recycling and unconfirmed dispatches.",
    ),
    "recycling_volumes": Indicator(
        "12.5", "Recycling volume", "Net mass accepted for recycling after rejects under the agreed process boundary.",
        "kg", "Recycling facility receipts, weight records and reconciliation of rejected loads.",
        "Recycling operations lead",
        "Facility acceptance alone does not establish downstream recovery yield or avoided emissions.",
    ),
}


def _number(value, unit):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError("Enter a numeric value or leave the field blank.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ValueError("Enter a finite, nonnegative value.") from exc
    if not isfinite(number) or number < 0:
        raise ValueError("Enter a finite, nonnegative value.")
    if unit == "%" and number > 100:
        raise ValueError("A percentage must be between 0 and 100.")
    if unit == "products" and not number.is_integer():
        raise ValueError("Enter a whole number of products.")
    return 0 if number == 0 else number


def monitoring_plan(indicator_id, baseline=None, proposed_target=None, reporting_period="Quarterly", verification_evidence=None):
    """Build a proposed plan with a signed difference and no default outcomes."""
    if indicator_id not in INDICATORS:
        raise ValueError("Select a defined monitoring indicator.")
    if reporting_period not in REPORTING_PERIODS:
        raise ValueError("Select a supported reporting period.")
    indicator = INDICATORS[indicator_id]
    if verification_evidence is not None and (not isinstance(verification_evidence, str) or len(verification_evidence) > 180):
        raise ValueError("Enter up to 180 characters of proposed verification evidence.")
    baseline = _number(baseline, indicator.unit)
    proposed_target = _number(proposed_target, indicator.unit)
    difference = None
    if baseline is not None and proposed_target is not None:
        difference = float(Decimal(str(proposed_target)) - Decimal(str(baseline)))
    return {
        "indicator_id": indicator_id,
        "target": indicator.target,
        "indicator": indicator.name,
        "definition": indicator.definition,
        "unit": indicator.unit,
        "baseline": baseline,
        "proposed_target": proposed_target,
        "difference": difference,
        "difference_unit": "percentage points" if indicator.unit == "%" else indicator.unit,
        "reporting_period": reporting_period,
        "verification_evidence": (verification_evidence or "").strip() or indicator.verification_evidence,
        "responsible_party": indicator.responsible_party,
        "limitations": indicator.limitations,
        "status": "proposed",
    }
