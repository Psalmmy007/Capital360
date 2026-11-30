# Capital360 institutional integration blueprint

**Proposed architecture for an institutional pilot.** The current Streamlit application runs against local release artifacts and in-session inputs. This blueprint describes a possible future implementation. It introduces no production API, live institution connections, uploads, credit decisions or transactions.

## What the integration supports

An institutional analyst could prepare an evidence-backed case for financing committee discussion, preserve the distinction between country context and the institution's own financing records, and trace a monitoring proposal back to the activity and evidence reviewed. The originating institution would retain its lending criteria, approval authority and system of record.

| Institutional system | Proposed contribution | Use in the decision journey |
| --- | --- | --- |
| Loan origination system | Pseudonymous application reference, proposed activity, amount and initial evidence status | Identify what should be screened or clarified. |
| Core banking system | Approved financing reference, final amount, currency, status and authorized dates | Reconcile an approved hypothetical case against institution-owned records in a later phase. |
| Microfinance platform | Local financing-purpose categories and documentation readiness | Map categories and flag incomplete or nonstandard records for review. |
| Institutional financing records | Internal history, portfolio snapshots and evidence references | Provide institution-specific historical context within approved access boundaries. |
| Market research datasets | Named source, economy code, population, observation period and missingness | Inform market research without inferring individual eligibility or linking survey respondents. |
| Sustainable finance reporting | Project baselines, proposed targets, actual measurements and verification evidence | Track proposed indicators separately from observed and reviewed results. |

## Proposed data flow

```mermaid
flowchart LR
    sources[Institutional data sources] --> ingestion[Validated ingestion]
    ingestion --> screening[Analytics and screening]
    screening --> review[Human review]
    review --> scenarios[Scenario analysis]
    scenarios --> reporting[Decision reporting]
    reporting --> monitoring[Impact monitoring]
```

| Stage | Proposed controls and outputs |
| --- | --- |
| Validated ingestion | Accept versioned extracts from approved systems. Validate required fields, reference uniqueness, date and currency formats, evidence enums and the institution's market mapping. Return invalid rows to the source owner. Preserve the input batch and source identifiers in the institution's audit boundary. |
| Analytics and screening | Keep institution records and market survey indicators at their own grains. Preserve missing values. Evaluate only the approved purpose text with a version recorded for each screening case. Store evidence references and the screening status separately from credit classifications. |
| Human review | Check the documented financed activity, attribution, classification uncertainty and evidence sufficiency. Require a named role for approval and preserve the review trail in the institutional system. Escalate ambiguous claims or incomplete records. |
| Scenario analysis | Compare complete-gap coverage under explicit budget and currency assumptions. Record the strategy, version, filters and unspent budget. Scenario output informs review and does not initiate any transaction. |
| Decision reporting | Generate a versioned brief carrying the market source, periods, limitations, user-proposed assumptions and verification requirements. Store the retained copy according to the institution's access and retention rules. |
| Impact monitoring | Record actual observations in a separate series. Assign the evidence owner, reconcile measurement boundaries and compare matched periods before reporting progress. Record missing, disputed or unverified evidence explicitly. |

## Proposed ingestion contract

This is a design example for a future validated connector, with fictional values only. Monetary inputs retain their original currency. Evidence states describe documentation and verification workflow. They never replace screening findings or human authorization.

| Field | Type and requirement | Proposed validation |
| --- | --- | --- |
| `application_reference` | Required opaque string | Unique per originating system. Use a pseudonymous reference and keep the institutional identity mapping out of the analytics extract. |
| `market_code` | Required string | Validate against the institution's market master. Map to a published economy code for market research only where an approved mapping exists. |
| `financing_purpose` | Required text | Limit length and remove sensitive personal information before screening. Preserve the original approved text or an internal reference in the institution's access boundary. |
| `financing_amount` | Required decimal amount | Positive finite decimal in the stated currency. Retain precision and reconcile units when ingesting from systems that use minor currency units. |
| `currency` | Required string | Validate against the institution's approved three-letter currency list. Aggregate monetary amounts only after the currency basis has been established. |
| `application_date` | Required date | Calendar date in ISO 8601 format. Capture source-system timezone separately if ingesting timestamps. |
| `financing_category` | Required controlled string | Map originating categories into an explicitly versioned taxonomy and review unmapped values. |
| `environmental_evidence_status` | Required enum | `absent`, `submitted`, or `insufficient`. Route missing or inconclusive evidence to review. |
| `verification_status` | Required enum | `pending`, `under_review`, `verified`, or `rejected`. The institution controls changes. A `verified` status must include scope, date, reviewer role and evidence reference in its system. |
| `source_system`, `schema_version` | Required metadata strings | Identify the source and contract version and enable feed reconciliation. |

```json
{
  "schema_version": "0.1",
  "source_system": "fictional-lending-pilot",
  "application_reference": "DEMO-APP-014",
  "market_code": "DEMO-MARKET-A",
  "financing_purpose": "Purchase and install a scale and sorting equipment for a fictional materials recovery workshop.",
  "financing_amount": "12500.00",
  "currency": "USD",
  "application_date": "2027-01-15",
  "financing_category": "materials_recovery",
  "environmental_evidence_status": "submitted",
  "verification_status": "pending"
}
```

## Monitoring and verification

Use a defined operating boundary, traceable source, matched baseline and reporting period, documented denominator and named evidence owner. The lender's sustainability reviewer checks the evidence against the institution's policy. Record the calendar dates and scope of measurements, including sites, products and activities covered. Preserve separate fields for baseline, proposed target, observed value and verification state.

| SDG target | Proposed project-level measurements | Typical evidence |
| --- | --- | --- |
| 12.2 · Efficient resource use | Water consumption and savings in m³, electricity consumption and savings in kWh, material consumption in kg, or material intensity in kg per defined unit of output. | Meter readings, purchase and stock records, output logs and records establishing comparable operating conditions. |
| 12.3 · Food loss reduction | Food preserved, food loss prevented and storage losses in kg, or the share spoiled among food handled in percent. | Batch weights, inventory reconciliation, quality records and matched commodity and seasonal context. |
| 12.5 · Waste prevention, recycling and reuse | Materials recovered, diverted, reused or accepted for recycling in kg, or distinct products refurbished as a count. | Weighbridge tickets, destination receipts, reuse logs, repair records and quality sign-off. |

The application calculates **proposed target minus baseline** in the original unit. For a rate it uses percentage points. Missing inputs leave the difference unavailable. These measures are proposed project indicators informed by the UN targets. They do not replace the official global indicators. Use comparable activity and evidence before interpreting any observed change. Clean energy alone primarily relates to SDG 7. Any SDG 12 relevance would need a separate resource or waste basis. [UN Goal 12 targets](https://sdgs.un.org/goals/goal12) · [UN global indicator metadata](https://unstats.un.org/sdgs/metadata/) · [UN Goal 7 targets](https://sdgs.un.org/goals/goal7)
