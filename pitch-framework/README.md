> **V2 update:** [Expanded cohort, 20 pitchers / 2022–2026](README-v2.md). This document preserves the V1 five-pitcher snapshot.

# Cross-Pitcher Pitch Analysis Framework — 跨投手球種分析框架

**Scope:** 2022–2023 MLB regular season; five purposefully contrasting pitcher cases. This generalizes the *methods* developed in the Gerrit Cole W01–W05 portfolio, not Cole's findings.

## Snapshot (2026-12-28)

| Pitcher | MLBAM | Valid 2022 | Valid 2023 | Target pair | Qualified pairs (both seasons) |
|---|---:|---:|---:|---|---:|
| Gerrit Cole | 543037 | 3,274 | 3,281 | FF/KC | 596 |
| Zack Wheeler | 554430 | 2,358 | 3,155 | FC/FF | 837 |
| Logan Webb | 657277 | 3,006 | 3,182 | CH/SI | 950 |
| Max Fried | 608331 | 2,818 | 1,243 | CU/FF | 318 |
| Tyler Rogers | 643511 | 1,166 | 1,124 | SI/SL | 782 |
| **Total** | | **12,622** | **11,985** | | **3,483** |

Source: [Baseball Savant Statcast Search](https://baseballsavant.mlb.com/statcast_search), [CSV documentation](https://baseballsavant.mlb.com/csv-docs). Player IDs are verified on their respective Baseball Savant player pages. Raw CSVs were downloaded 2026-12-28 UTC, from the detailed pitcher query restricted to regular season (R). Wheeler 2022 was queried 2022-04-01 to 2022-11-06; all others used the full calendar year. The included QA table records original SHA-256 hashes; Savant may revise historical tracking data, so later retrievals can differ.

**Filtering:** exclude automatic calls and unclassified pitch types; no duplicate or incomplete pitch keys accepted. The Fried 2023 export contains one non-automatic called strike without a classified pitch type, also excluded. This is not a statement about missing or unreported pitches elsewhere in the database. Module-specific field completeness is preserved rather than dropping all partially missing tracking records across every module.

## Workflows and definitions

- **M01 — Pitch profiling:** exact count and usage denominators; median release speed (mph), arm-side horizontal movement, vertical movement and release position (inches). For RHP, multiply catcher-view x by -1; LHP retains catcher-view x, making arm-side positive. Vertical movement is the Statcast movement field, not total gravitational drop.
- **M02 — Adjacent pairs:** same pitcher, game, plate appearance and consecutive pitch numbers; automatic calls are excluded and never bridged. Report ordered-pair count, median absolute velocity/vertical-movement differences and release-point Euclidean distance. For distinct pitches, overlap = normalized intersection of 2-inch fixed-grid release X/Z histograms per common game, requiring at least 5 valid release points of each type; report median and eligible game count. This grid/minimum specification is the generalized variant, not an asserted exact reproduction of the historical W02 overlap procedure.
- **M03 — Selection:** pre-pitch count and batter stance; usage denominator is all valid pitches in the stratum. Zero observed pitch counts are retained within observed strata. Missing strata are not converted to zero usage.
- **M04 — Cross-season usage:** within each season, compare two strikes vs first pitch; 3–2 vs 1–2; opposite vs same handedness at first pitch and at two strikes. These are predefined generalized contrasts and intentionally differ from some Cole-specific W04 strata. Minimum denominator 30 per side; 5,000 game-cluster bootstrap draws with fixed seed. Intervals are descriptive, without multiple-comparison adjustment. Do not interpret them as causal effects or optimized strategies.
- **M05 — Flight paths:** target pair for Cole is pre-specified FF/KC. For each other pitcher, select the most frequent unordered adjacent pair across both seasons among distinct-type pairs with at least 40 observations in *each* season; selection does not depend on gap or whiff outcomes. Reconstruct the constant-acceleration spatial path using release position and velocity/acceleration defined at y=50 ft; solve flight time for each common plane relative to the plate front (17/12 ft from back point). Both pitches must have finite paths at each plane and plate radial residual no greater than 0.25 in. Report ordered groups, eligible vs qualified n, medians/quartiles, median of each pair's 0-ft minus 25-ft gap, and 95% game-cluster bootstrap interval (5,000 draws, fixed seed). The residual is an internal tracking-data check, **not independent-camera verification**.

## Reproduction and validation

At repo root (Python 3.10+):

```sh
python -m pip install -r pitch-framework/requirements.txt
python pitch-framework/download.py
python pitch-framework/analyze.py --retrieved-on YYYY-MM-DD
python -m unittest discover -s pitch-framework -p 'test_*.py' -v
```

Replace YYYY-MM-DD with the UTC download date. The downloader caches CSVs in `pitch-framework/raw/` (ignored). Use a separate directory or remove only your own cache when intentionally retrieving a new snapshot. The tested environment used Python, NumPy 2.3.5 and pandas 2.2.3. Without real CSV input, the analyzer fails rather than generating placeholder findings. Add a pitcher using verified MLBAM ID, unique key, name/hand/role and season list in cohort.json; obtain data before running analysis. The analysis accepts an alternate config via --config, input directory via --data, and output via --out; the website is built for the five-pitcher snapshot.

Regression tests validate pair boundaries, candidate minimum-support rule, time/position equation and frozen snapshot reconciliation. Cole baseline independently matches the published 3,274 and 3,281 valid pitches, 2,456 adjacent pairs in 2023, 596 target pairs, 415 positive final-25-ft growth pairs, and all four W05 50/25/0-ft median-gap rows within 0.01 in. The new sampling order may produce slightly different bootstrap quantiles; not every original Cole-specific module is identical.

## Files

- `results/cohort-results.json` full case data.
- `results/qa.csv` raw/valid counts, exclusions, games, adjacency, tracking qualifications, median residual and SHA-256.
- `results/m_profile.csv`, `m_pairs.csv`, `m_counts.csv`, `m_contrasts.csv`, `m_trajectory.csv`: all results as tables.
- `../pitcher-framework.html`: interactive snapshot explorer.
- `cohort.json`: cohort, thresholds and settings.

## Limits and next step

Five cases establish that the **same computational method runs on contrasting pitcher histories**; they do not establish external validity for all MLB pitchers. All periods are historical. Fried's 2023 sample has only 14 games, while Rogers' workload and pitch mechanics differ from the starters'. Candidate pairs use observed frequency, not "best" pitch combinations. The paths are geometries, not synchronized arrival times, actual batter recognition, causal whiff effects, optimized sequencing or injury diagnosis.

Next: verify prospective holdout seasons and additional pitchers; report uncertainty across player-season strata, choose matched control pitch pairs independent of outcomes, then test whiff associations with count, hitter and pitch context. Do not call the current cross-pitcher results an effectiveness ranking.
