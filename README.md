# <img src="assets/capital360-mark.svg" width="34" alt=""> Capital360 public intelligence

**Smarter Capital. Sustainable Impact.** Financial institutions need to connect market access evidence, a proposed use of proceeds and a defensible verification plan before discussing financing. Those inputs often come from different sources and describe different populations or periods. Capital360 gives strategy teams, sustainable finance officers, portfolio managers and compliance teams one workflow to compare evidence and document the next due-diligence step.

## What the platform supports

- Compare national financial access indicators and review historical crowdfunding patterns.
- Assess fictional stated uses of proceeds and surface the excerpts and records an officer should verify.
- Compare two allocation strategies with the same hypothetical USD budget and review utilisation and concentration.
- Plan project-level monitoring for SDG 12.2 (resource efficiency), 12.3 (food loss) and 12.5 (waste reduction, reuse and recycling).
- Download a printable Institutional Decision Brief with a summary, source periods, limitations and proposed next actions.

## Public application preview

![Executive Intelligence with historical Kiva headline figures and funding by screened category](assets/screenshots/executive.jpg)

![Market Intelligence with Nigeria's national account indicators and a survey comparison](assets/screenshots/market.jpg)

## Evidence boundaries

- **National survey estimates.** The World Bank Global Findex Database 2025 release supplies 2024 figures for surveyed adults aged 15 and above under CC BY 4.0. The bank or similar institution account indicator and the mobile money indicator can overlap. Financial access gap here is 100 minus the financial institution account estimate. An unavailable estimate remains unavailable.
- **Historical portfolio aggregates.** Fixed, independently reproduced Kiva v5 figures describe older crowdfunding records and stated purposes. This portfolio context is independent of the selected surveyed economy. The release includes no country-level Kiva outputs or individual records.
- **Fictional screening and synthetic allocation.** The sample financing purposes and simulation gaps were authored for demonstration. The fitted model is absent. The frozen rules provide preliminary evidence for human review. Independent human validation remains pending.
- **Proposed monitoring.** Targets and baseline inputs in the brief are for planning. Record comparable project boundaries and verify activity records before making environmental outcome claims.

[Source licence and reproducibility record](docs/PUBLIC_INTELLIGENCE_SOURCES.md) · [Proposed institutional integration](docs/INSTITUTIONAL_INTEGRATION.md)

## Demonstration

**Discover → Assess → Screen → Allocate → Verify → Report**

1. In **Executive Intelligence**, choose a **Research objective** and review the evidence sources.
2. In **Market Intelligence**, choose a **Surveyed economy** and review its bank and mobile money indicators with their definitions.
3. In **Sustainable Finance**, choose a **Fictional financing purpose** and click **Screen fictional example**. Compare the explicit and contradictory samples. Both require review.
4. In **Capital Allocation**, choose a **Fictional scenario market**, set **Hypothetical budget (USD)** and choose **Strategy to include in the brief**.
5. In **Model Governance**, select a monitoring indicator and **Save monitoring indicator**. Click **Download Institutional Decision Brief**. Open the self-contained HTML locally and use Print to save a PDF.

Changing the selected surveyed economy clears the attached case, scenario and monitoring plan. The independent historical portfolio context stays in its own section.

## Research methodology and safeguards

The public Findex extract contains national estimates only. The historical Kiva analysis applies a narrow stated-purpose screen. It sums positive gaps between recorded requested and funded amounts and reports a descriptive 2014–2016 comparison weighted by screened candidates within comparable strata. The comparison describes historical crowdfunding activity and cannot establish credit performance, causality or current demand.

The private research edition also contains restricted-to-local research tables and a provisional TF-IDF logistic-regression classifier used with the rules. Its archived development comparison used AI-assisted draft labels with grouped cross-validation and measures agreement with those labels. Independent human evaluation remains pending. The public app excludes the fitted model, microdata, loan descriptions and private market evidence. Public rule results route fictional cases to human review. Neither edition offers credit approval, investment advice or sustainability certification.

Allocation covers complete gaps. Smallest-first prioritises the count of complete gaps. Largest feasible first takes the largest remaining gap that fits. Equal gaps are processed alphabetically by market and category. Allocation has no transaction effect. The monitoring planner records baseline, proposed target, unit, period, verification evidence, responsible party and limitations. It reports proposed changes in the original unit and makes no measured environmental claim.

## Architecture and reproduction

Streamlit provides the interface and session state. Versioned JSON artifacts provide national estimates and fixed portfolio context. Python modules isolate the frozen rule logic, deterministic allocation, monitoring validation and the self-contained report renderer. The [institutional integration blueprint](docs/INSTITUTIONAL_INTEGRATION.md) describes proposed connections to loan origination, core banking and microfinance systems. The current app uses packaged inputs.

Follow the [source and reproduction record](docs/PUBLIC_INTELLIGENCE_SOURCES.md) to reproduce the public artifacts from pinned official inputs. Use the country CSV only for Findex. Install `pycountry==26.2.16` separately to run the offline Kiva analytical script. The hosted app does not need it. Keep source downloads outside the public repository.

## Local run and hosting

Use Python 3.12. Run these commands in the staged directory.

```powershell
py -3.12 -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
& '.\.venv\Scripts\python.exe' -m pip check
& '.\.venv\Scripts\python.exe' -B -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
```

On Linux, use a Python 3.12 virtual environment and `.venv/bin/python`. Following project source licence and owner publication approval, put only the verified staged files in a fresh GitHub repository. Choose the repository, branch, `app.py` and Python 3.12 in Streamlit Community Cloud. The app runs on packaged artifacts and requires no credentials. [Community Cloud deployment](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Automated checks

After installation, run `python -B -m unittest discover -s tests -v`. The public smoke test exercises the five workspaces and the fictional decision workflow. Software verification and independent model evaluation are separate evidence.

## Licence and attribution

The project software licence is subject to owner approval. The World Bank Global Findex extract retains CC BY 4.0 attribution. The Kiva source was released under CC0 1.0 and the public package credits Kiva. The Capital360 mark uses project-authored SVG geometry based on the supplied arc-and-bars concept. The prior asset is excluded. [Data terms and credits](docs/PUBLIC_INTELLIGENCE_SOURCES.md)
