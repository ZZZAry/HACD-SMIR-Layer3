# Research data and reproduction guide

This directory supplements the [Layer 3 database and map](../README.md) with structured case records, case–comment links, legal and STM coding, institutional indexes and analysis tools. All CSV files use UTF-8 with a header row. Unless specified, a blank means the corresponding information was unavailable.

## Start with the public data

Download the **current repository**, keeping its directory structure. From the repository root, run the following in a terminal with Python 3.9 or later. The first two commands use only the standard library. No social text, account, internet connection or model download is needed.

```sh
python3 research/analyze.py
python3 research/comparisons.py
```

The programs check the joins and denominators and write tables under `results/`. Run without Python's optimization flag so the data checks remain enabled. The Layer 3 database is decompressed to a temporary directory for read-only access. If needed, run `python3 build_database.py` to reconstruct it from the four public JavaScript data files. For the optional charts, use a separate Python 3.12 environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r research/requirements.txt
.venv/bin/python research/figures.py results
```

The figures use simplified layouts. They cover both concentric diagrams, the case-level 8 × 8 cross-tabulation, the six platform compositions, the group indices, legal cues and scored stance shares. The [precomputed tables](summary_tables.zip) can be explored without installing anything.

## What a row means

| File | Unit and join | Interpretation |
|---|---|---|
| [cases.csv](cases.csv) | 1,297 unique `case_key` values | One source record. Multiple records can describe one proceeding. The two collections are HACD (1,195) and China (102 additional Chinese-language records). |
| [classification.csv](classification.csv) | 16 codes | Bilingual labels for legal categories L1–L8 and event topics T1–T8. The numbering is independent across schemes. |
| [stm_weights.csv](stm_weights.csv) | One vector per case | The eight fractions sum to 1 within rounding. The largest weight supplies the leading topic. |
| [stm_counts.csv](stm_counts.csv) | Each observed case–token pair | Unordered term frequencies for the Chinese case summaries. Tokens use opaque keys shared within this matrix. |
| [stm_model_comparison.csv](stm_model_comparison.csv) | One fit for each candidate K | Archived model diagnostics including the final bound, coherence, exclusivity and standardized scores. |
| [case_comment_links.csv](case_comment_links.csv) | 1,809 unique `link_key` values | Each row joins one case and one pseudonymous social record. It inherits the case's primary legal and event codes. |
| [case_discussion_points.csv](case_discussion_points.csv) | 2,481 annotations on those links | An individual link can have several points. Join on `link_key`. Count distinct link keys for link totals. |
| [platform_bases.csv](platform_bases.csv) | Six platforms | Source denominators, distinct candidates, event-topic associations and broader legal-category associations. |
| [monthly_source_counts.csv](monthly_source_counts.csv) | One platform and observed source month | Counts for the platform source inventory. Missing periods are not filled with zeros. |
| [legal_by_platform.csv](legal_by_platform.csv) | 48 category–platform cells | Broader legal links used in the legal outer ring. Matches can overlap. |
| [legal_cues_snapshot.csv](legal_cues_snapshot.csv) | 64 topic–legal cue cells | Explicit cue counts from the separate earlier retrieval used in Figure 6. |
| [policy_index.csv](policy_index.csv) | 21 instruments | Source ID, region, type, available title and official URL. |
| [governance_index.csv](governance_index.csv) | 553 curated references | Publication metadata, source URL and topic tags. Dates reflect the supplied index. |

### Case coding

The release groups years into pre-2020, 2020–2022, 2023, 2024, 2025, 2026 onward and unknown. `technology_family`, `claimant_group` and `respondent_group` coarsen source descriptions for this release. They are descriptive aids. The original coding determines the eight legal and eight event labels. Outcomes refer to the recorded status at collection. A pending entry can subsequently change.

A legal expert coded the principal issue. Civil coding draws on the Supreme People's Court's *Provisions on the Causes of Action for Civil Cases* and the distinctions among legal relationships in China's Civil Code. The study distinguishes five civil areas plus administrative, criminal and judicial-procedure disputes. Cross-jurisdictional coding considers the function of the original claim. A separate secondary issue appears in 40 rows. An empty secondary field means no secondary code was recorded. Only the primary code enters the legal case ring.

The case topic model uses Chinese summaries, jieba segmentation, stop-word removal and document frequencies from four documents through 80% of the corpus. There are 1,388 retained terms. The original R stm 1.3.8 runs used spectral initialization, a period prevalence covariate with 2023 as the reference, seed 20260819 + K and at most 100 EM iterations. K=8 gave the highest mean coherence. K=15 had the highest sum of standardized coherence and exclusivity (1.1547 versus 1.1396). The study uses K=8 for the cross-layer comparison. The full profiles support analysis beyond the leading topic.

```sh
Rscript research/fit_stm.R research results/stm
```

The optional refit needs R and the stm package. Word order, vocabulary labels, original row order and identity mappings are withheld. A refit may differ numerically and permute topics. The script writes correlations with the original profiles to help match refitted topics. Use the archived weights for exact reported assignments.

### Case–comment matching

Layer 2 contains 1,719 distinct platform-scoped comment keys linked to 101 case records. The other 1,196 cases have no captured links. Reddit, YouTube, Hacker News and Weibo are represented in this layer. No additional matches are imputed. Review status applies to the association, independently of the accuracy of any stance label.

| Tier | Links | Meaning |
|---|---:|---|
| `manual_review` | 297 | The final screening tier records prior review or subsequent confirmation. |
| `thread_candidate` | 1,332 | A recognized case thread plus wording in a comment. |
| `broad_candidate` | 180 | Broader retrieval candidates awaiting review. |

All tiers enter the middle rings. For a stricter subset, filter on `review_tier` **before** grouping. `tone` records passage polarity and `stance` records orientation to a point-specific proposition. Mixed, unresolved and unavailable are separate outcomes. The two fields should not be pooled. Context labels flag contextual discussion. Three branded labels were generalized. The Layer 2 point taxonomy differs from the 135 Layer 3 points. Comment keys are local to Layer 2 and cannot be matched to Layer 3 by row position.

### Denominators

* Figures 1 and 2 count 1,297 case records, 1,809 case links and either 1,642,171 broader legal associations or 345,373 topic links. Each ring has its own denominator. The legal associations come from broad topic mappings and screening rules. Their totals can exceed the number of records.
* Figure 4 divides each platform's topic links by all topic links for that platform. Table 1 divides by its source base. Figure 5 uses 701,459 as a common reference for both groups. The output also provides each group's own-base percentage.
* Figure 6 uses 271,474 earlier retrieval rows. Each cell divides the number matching a legal cue by the number tagged for that topic. For example, T7 has 108,785 rows in this snapshot and 74,488 links in the final map. Never combine the numerator from one retrieval with the denominator from the other.
* Discussion-point shares use all links to the topic in the selected scope, including residuals. Attitude percentages use only scored links. The output `stance.csv` uses point ID 0 for the topic subtotal. Exclude those rows before summing across points. Group counts pool records across platforms.
* The 2,094,788 source rows include 10,326 conventional Bilibili comments and 514,616 retained timed comments out of 980,849. Playback times give no publication month. Some Zhihu discussion candidates come from featured fields in an earlier export. The platform source counts are comparison bases, not a single row-by-row funnel. No raw platform text is distributed.

### Time and semantic analyses

The three `reported_*.csv` files transcribe **rounded chart labels** for Figures 7–9 and 11. Figure 7 displays eleven columns. These labels and the eight STM topics represent separate analyses. `comparisons.py` reports the values displayed in Figure 8 alongside Jensen–Shannon divergence in bits and its square root from rounded inputs. The rounded inputs alone cannot establish the original unrounded estimates, logarithm base or rounding order. The separately generated `exploratory_stm8_js.csv` uses the six platforms and eight STM topics.

`monthly_source_counts.csv` is a fresh aggregation of source timestamps. Unix timestamps use UTC. Calendar strings retain the displayed month. Missing or non-calendar information is grouped separately. The original Section 5 modeling panel, fine-grained assignment table and 47,701-row balanced embedding sample are unavailable in this release. Do not substitute source totals for modeled discussion volume. The following tools implement comparison and sensitivity methods with user-supplied local inputs. They do not certify a reproduction of the original Section 5 estimates.

| Command or input | Format |
|---|---|
| `python research/comparisons.py --counts counts.csv` | Long-form `platform,topic,count`. Computes JS divergence, distance and pooled Chinese-world / English-world topic share ratios. |
| `python research/comparisons.py --panel panel.csv --events events.csv` | Panel columns `platform,month,volume` plus optional `news`. Events use `event,platform,month`. Months use YYYY-MM. A complete ±12 month window is required by default. |
| `python research/semantic_maps.py cases input.npz out.npz` | Normalized multilingual vectors and aligned numeric `topic` and `legal` arrays. Returns t-SNE coordinates and a smoothed 20-neighbor region grid. |
| `python research/semantic_maps.py joint input.npz out.npz` | Pooled multilingual vectors, `group` and integer `macro` labels. Zero marks unlabeled rows. Uses 10D and 2D UMAP, HDBSCAN, 15-neighbor label transfer and per-topic Gaussian KDE. |
| `python research/semantic_maps.py interpolate input.npz out.npz` | E5 vectors, Boolean `reference` mask and `reference_xy` in mask order. Demonstrates eight-neighbor interpolation. The public SQLite records table already contains the actual map coordinates. |

All NPZ inputs use the array name `vectors` and numeric arrays only. These are reference implementations. Smoothing, interpolation and time-series options are explicit implementation choices. The sensitivity model uses log(1 + volume), a level and slope break at the event, and HAC standard errors with three lags. Its auxiliary outputs include residuals, trend departures and optional news lead correlations. The `star_in_figure` column in the reported ITS table simply preserves the original chart marks.

## Historical methods and privacy

[Historical source code](source_methods.zip) contains the case preparation and STM scripts, matching engine source, platform filters, source checks and thread builder. These scripts require local source data and intermediate files. Their output can contain raw text. Keep all such runs in a restricted working folder. The [screening patterns](screening_rules.json) supply the initial term and legal-cue dictionaries. `legal_snapshot.py INPUT.csv OUTPUT_DIRECTORY` recalculates the heatmap from a restricted snapshot with `topics` (pipe-separated T codes), `body` and `context`, or the original Chinese headers. `monthly_bases.py INPUT_DIRECTORY OUTPUT.csv` counts a source CSV per platform. The archived files do not contain the complete original passage-scoring or manual adjudication environment.

Opaque keys support joins within this release. The public files exclude original case and comment IDs, case names, narratives, parties, dockets, usernames, comment text, parent titles, personal contacts, source post URLs and exact post times. References to institutional documents are retained. Rare attributes, term patterns and published summaries can still be distinctive. Please avoid re-identification and use aggregate reporting. See the [data license](../DATA-LICENSE.md) for third-party rights.

