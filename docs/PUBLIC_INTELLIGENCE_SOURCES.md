# Public intelligence sources and release decisions

Reviewed on November 30, 2026. This audit records the source decisions for the Milestone 4 intelligence snapshot. The Milestone 3 synthetic fallback and the approved private release retain their separate artifact boundaries. Publication of either snapshot remains subject to owner approval.

## World Bank country estimates

The independently sourced [country JSON](../public_intelligence/findex_countries.json) uses the official standalone **Global Findex Database 2025 country CSV**. It contains only the **2024 survey wave** for **141** surveyed economies and the national `all`/`all` group. The survey population is civilian, noninstitutionalized adults aged **15 and above**. The World Bank and Gallup World Poll are credited in the artifact. Economy selection is independent of Kiva coverage. Names and codes follow the World Bank. World, regional and income-group records lack economy classification metadata and are excluded. [Official downloads](https://www.worldbank.org/en/publication/globalfindex/download-data) · [Survey methodology](https://www.worldbank.org/en/publication/globalfindex/methodology)

| Indicator | Published glossary identity and display treatment |
| --- | --- |
| Financial institution account | `fiaccount.t.d` (`fiaccount_t_d` in the CSV). Share reporting an account, individually or jointly, at a bank or similar financial institution. |
| Mobile money account | `mobileaccount.t.d` (`mobileaccount_t_d` in the CSV). Share reporting personal use of a mobile money service in the preceding year. |
| Financial access gap | Capital360 calculation of 100 minus financial institution account ownership. The resulting share can include mobile money users. |

The JSON preserves the original glossary labels and definitions. Source proportions are expressed as percentages, with **60 unavailable mobile money estimates** represented as JSON `null`. The two survey measures can overlap. Adding them would double-count some adults. These estimates provide national context. They do not measure a borrower’s financial access or current financing demand. [Official glossary](https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/GlobalFindex2025-glossary.xlsx)

The World Bank identifies the country-level 2025 **Data** sheet under **CC BY 4.0**, with the same designation for the Stata country release. Its terms permit sharing and require source attribution, including credit to identified providers, subject to third-party exceptions and dataset terms. Capital360 credits the World Bank and survey provider, links the dataset and licence, records the file checksum and describes the extraction and scaling. The eligible extract contains the two national estimates and economy identifiers. [Country release licence evidence](https://reproducibility.worldbank.org/catalog/693/study-description) · [Stata release licence evidence](https://reproducibility.worldbank.org/catalog/668) · [World Bank dataset terms](https://www.worldbank.org/ext/en/legal/terms-conditions/datasets) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Individual-level research data has separate terms. Respondent records, fitted inclusion models, existing Kiva-selected Findex tables and joined coverage files remain outside the public snapshot. [Microdata Library terms](https://microdata.worldbank.org/terms-of-use)

## Kiva historical evidence

Kaggle’s official API now establishes the exact dataset licence. The view endpoint returns owner `kiva`, current version **5**, version date **March 2, 2018**, and licence name **CC0: Public Domain**. The official dataset metadata endpoint supplies the licence identifier **CC0-1.0**. The version-pinned `kiva_loans.csv` download contains **671,205** records. Re-running the original analysis on this file and the official country Findex CSV reproduced the historical Kiva summary, portfolio and category outputs at the parsed-value and text-line levels, including the 2014–2016 matched analysis. A separate compiler reproduced only the broad historical figures from the verified loan CSV. [Kaggle dataset card](https://www.kaggle.com/datasets/kiva/data-science-for-good-kiva-crowdfunding) · [First-party version and licence metadata](https://api.kaggle.com/v1/datasets/view/kiva/data-science-for-good-kiva-crowdfunding) · [First-party licence identifier](https://api.kaggle.com/v1/datasets/metadata/kiva/data-science-for-good-kiva-crowdfunding)

CC0 allows reuse of the copyright and related rights the affirmer can waive. Privacy, publicity, trademarks and other third-party rights still apply. The separate Kiva Developer Terms govern the API. The public portfolio uses the exact Kaggle v5 loan file, carries Kiva attribution and identifies Capital360 as the producer of the aggregates. [CC0 legal code](https://creativecommons.org/publicdomain/zero/1.0/legalcode) · [Kiva Developer Terms](https://www.kiva.org/build/terms-of-service) · [Kiva borrower privacy](https://www.kiva.org/blog/kivas-approach-to-borrower-privacy)

| Artifact class | Decision and conditions |
| --- | --- |
| Historical portfolio totals | Eligible for the public snapshot only as the fixed, non-identifiable dataset-wide figures in the [Kiva portfolio artifact](../public_intelligence/kiva_portfolio.json). The posting period is 2014 through July 2017. |
| Category evidence | Eligible as two pooled, mutually exclusive candidate groups with posting counts and funded amounts only. Category shortfalls are withheld, including in downloads, because the other group has only 13 positive-shortfall contributors. |
| Descriptive comparisons | Eligible as pooled 2014–2016 matched rates and sample coverage. The release specifies candidate-weighted stratum rates and a descriptive interpretation. Individual strata and filterable local cells remain outside the snapshot. |
| Financial analysis source code | First-party scripts contain methods and no borrower rows. Source publication requires the owner’s code licence and approval of the snapshot scope. The development workspace contains the reproduction scripts. |
| Other research outputs | Clearance covers the fixed portfolio artifact described here. Geographic breakdowns, private historical exports, join files, small cohort tables and sparse exact-gap bins remain local. |
| Fitted sustainability model | Excluded. The input licence alone cannot establish the provenance, privacy or publication clearance of the fitted vocabulary and weights. The frozen public rules use human-review routing without the fitted model. |
| Loan rows, text and identifiers | Excluded. The original archive, exact-gap rows and individual descriptions stay outside the public artifact boundary. |

The pooled shortfall sums positive differences between recorded loan and funded amounts. It cannot identify a current funding opportunity or denied credit. The historical lexical flags are exploratory stated-purpose indicators. Findex and Kiva serve separate purposes in the public workflow, and fictional screening cases and allocations have their own explicit labels. [Historical screen and matching implementation](../analysis/analyze.py) · [Broad-only compiler](../analysis/prepare_public_kiva.py)

## Reproduce the artifacts

The project-authored Capital360 mark was drawn for the final release with SVG paths and rectangles, using the supplied open arc and three ascending bars as design requirements. It uses no external art, images, fonts or icon files. The earlier logo remains excluded. The included application screenshots show only the public edition with its cleared portfolio aggregates or attributed national survey estimates.

The source files remain in a Git-ignored directory. The prepared JSON and source code are release candidates. These are the verified source byte digests.

| Source | SHA-256 |
| --- | --- |
| World Bank `GlobalFindexDatabase2025.csv` | `dce89f60a9aceaf60a7be62b56b6a52e4d47405ee48fe2e2227da60f2a9d51cd` |
| Official `GlobalFindex2025-glossary.xlsx` | `8eb99754e6e18d6831c133cc743d8207cc657baedc3447588a574fd3d935f923` |
| Kaggle v5 `kiva_loans.csv`, extracted ZIP member | `b20efc20de600b27608d69fe07e728b00a075c3db29849e146b717098f778d92` |

Run from the V2 root with the existing research dependencies. Use a fresh ignored input directory. The Kaggle endpoint returns a ZIP with the requested loan file.

```powershell
$inputs = 'private_data\public_source_reproduction'
New-Item -ItemType Directory -Path $inputs | Out-Null
$findex = 'https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/GlobalFindexDatabase2025.csv'
$kiva = 'https://api.kaggle.com/v1/datasets/download/kiva/data-science-for-good-kiva-crowdfunding/kiva_loans.csv?datasetVersionNumber=5'
curl.exe --fail --location --output "$inputs/GlobalFindexDatabase2025.csv" $findex
curl.exe --fail --location --output "$inputs/kiva_v5.zip" $kiva
Expand-Archive -LiteralPath "$inputs/kiva_v5.zip" -DestinationPath "$inputs/kiva_v5"
python -B -m analysis.prepare_public_findex --source "$inputs/GlobalFindexDatabase2025.csv" --output "$inputs/findex_countries.json"
python -B -m analysis.prepare_public_kiva --source "$inputs/kiva_v5/kiva_loans.csv" --output "$inputs/kiva_portfolio.json"
Get-FileHash -Algorithm SHA256 "$inputs/findex_countries.json","$inputs/kiva_portfolio.json"
```
