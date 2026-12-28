# Expanded cross-pitcher framework (V2)

**Purpose:** extend the method, not the original five-case conclusions. Twenty purposefully selected MLB pitchers during 2022–2026 regular seasons. This is still not a representative or exhaustive MLB sample.

## Data scope and reproducibility

- Source: [Baseball Savant Statcast CSV](https://baseballsavant.mlb.com/statcast_search), retrieved 2026-12-28 UTC.
- New player identities verified using the official MLB Stats API, including the intended Luis Castillo (MLBAM 622491).
- The original five V1 players retain 2022–23 CSVs and candidate pair selections; the new range query covered 2024–26. The other fifteen players were downloaded over the full 2022–26 range. Successful range exports are validated for player ID, regular-season game type, year bounds and duplicate pitch identifiers; selected-year CSVs were split from those source exports. The results retain source range hashes and split file hashes. The data may be revised later by Savant.
- There are no fabricated zero-samples: a season with no recorded pitching rows in a successful range query is flagged as missing; it is not equivalent to zero performance. All twenty cases have analyzable data; seven of the 100 possible player-seasons do not have observed pitching rows.
- Automatic calls and unclassified pitch types are excluded. Module-specific valid tracking fields are retained, not globally discarded.
- Existing V1 data and tests in `results/` remain frozen. V2 is in `results-v2/`.

## Important 2026 coordinate change

Baseball Savant [CSV documentation](https://baseballsavant.mlb.com/csv-docs) and [2026 strike-zone changelog](https://baseballsavant.mlb.com/changelog/2026-02-19-new-strike-zone-images) specify plate_x and plate_z at the front of the plate through 2025, and at the middle of the plate in 2026 for ABS. Applying the old front-of-plate validation to 2026 erroneously rejects correctly tracked paths.

V2 validates each reconstructed path at the **observed** plate plane: y=17/12 ft in 2022–25, y=17/24 ft in 2026. The radial residual threshold stays 0.25 in. All M05 spatial gap outputs are nevertheless calculated at the same physical front-referenced planes for comparability. This is an internal tracking-data consistency check, not an independent camera validation. Do not compare raw plate_x/plate_z across the regime change as if they used identical planes.

## Analysis

M01–M04 follow [the original generalized method](README.md). M05 freezes V1 target pairs for Cole, Wheeler, Webb, Fried, and Rogers. For added pitchers, choose the most frequent distinct unordered adjacent-pitch pair across the observed seasons, subject to at least 40 pairs in at least two seasons; then calculate both directions by season. If a target has no qualified pair that season, no estimate is displayed. Candidate pairing is based on frequency, not effectiveness or a holdout strategy. 5,000 game-cluster bootstrap draws are used for applicable contrasts and trajectory growth; uncertainty is not multiplicity-adjusted and cannot establish causation.

The index lists each player's observed seasons, case file and sample counts. The website loads only the selected player's data. The five-year window includes differing workload, role, team and repertoire shifts. It is not a holdout test, nor a ranking of the best pitch combinations.

## Run

```bash
python -m pip install -r pitch-framework/requirements.txt
python pitch-framework/download_v2.py
python pitch-framework/analyze_v2.py --retrieved-on YYYY-MM-DD
python -m unittest discover -s pitch-framework -p 'test_*.py' -v
node pitch-framework/test_explorer.js
```

Use the actual date of retrieval. The default downloader performs a full-range request for each configured pitcher and splits by year. If reproducing the exact published snapshot, retain the original V1 season CSVs for its five players and use successfully fetched 2024–26 range exports for them. Historical revisions or a new retrieval may legitimately change counts; the published frozen snapshot is included for regression verification. New pitcher IDs and seasons can be added in `cohort-v2.json`; a successful range download is required before treating an unobserved season as missing.

- [Interactive explorer](https://tong1123-bit.github.io/pitcher-framework.html)
- `results-v2/cohort-index.json` — small cohort overview
- `results-v2/cases/*.json` — full player-season analyses, including source hashes
- `results-v2/qa.csv` — observed and missing player-season coverage, exclusions, tracking reference plane and quality
- `results-v2/m_*.csv` — full combined module tables
