# Aaron Tong | Baseball Analytics Portfolio

童羿綸｜棒球數據分析作品集

[🌐 Visit My Portfolio](https://tong1123-bit.github.io/)

**獨立學習工具：** [⚡ 上榜計畫｜高普考電力工程](https://tong1123-bit.github.io/exam-prep/)

## About Me

- M.S. in Data Science, Taipei Medical University (2026)
- B.S. in Electrical Engineering, National Taipei University of Technology (2024)

Research interests: Baseball Analytics, Pitch Design, Player Evaluation, Scouting, and Defensive Strategy.

## Research Projects

### ⚾ MLB Pitch Design & Pitcher Evaluation

- Pitch profiling and pitch design
- Pitch sequencing and usage strategy
- Cross-season validation and flight-path reconstruction
- Reference case: **Gerrit Cole (2022–2023), W01–W05**; method-transfer case **Yoshinobu Yamamoto (2025), W06**; multi-pitcher framework M01–M05

[View Research](https://tong1123-bit.github.io/mlb.html) · [Read Cole case study](https://tong1123-bit.github.io/gerrit-cole.html)

**Cole reference — W05 (2026-12-21):** Reconstructed four-seam/knuckle-curve flight separation for 596 consecutive FF↔KC pairs across 66 games. 415 pairs (69.6%) showed increasing geometric separation over the final 25 ft; group median plate-front gaps were 18–20 inches. This is a descriptive geometric analysis, not proof of hitter recognition, whiff effects or optimal sequencing.

[W05 results and limitations](https://tong1123-bit.github.io/gerrit-cole.html#w05) · [Reproducible W05 research package](cole-w05-research.zip)

**Latest deep-dive — W06 (2026-12-28): Yoshinobu Yamamoto, 2025 Dodgers regular season.** Transferred the validated Cole trajectory method to FF↔FS; 2,789 valid pitches over 30 games, 395 qualified target pairs (209 FF→FS, 186 FS→FF). 378/395 (95.7%) showed increased geometric separation at the plate front relative to 25 ft. All 395 target pairs pass the 0.25-inch radial plate-error gate. Geometric separation is not evidence of hitter recognition, whiff effects, or sequencing superiority.

[Read W06 case study](https://tong1123-bit.github.io/yamamoto.html) · [Original W06 research package (Python, raw snapshots, READMEs, plots and outputs)](yamamoto-w06-research.zip) · [Flight profiles](w06/separation_profiles.csv) · [Data audit](w06/transfer_audit.json) · [Video review queue](w06/video_review_queue.csv)


**New cross-pitcher framework — 2026-12-28:** Generalized W01–W05 into M01–M05 and applied them to five pitchers across 2022–2023 (24,607 valid pitches, 3,483 qualified candidate pairs). The Cole FF↔KC baseline reproduces all 596 W05 pairs. Additional cases: Zack Wheeler, Logan Webb, Max Fried and Tyler Rogers. The selected pairs are frequency-based candidates, not a performance ranking.

[Interactive cross-pitcher explorer](https://tong1123-bit.github.io/pitcher-framework.html) · [Python, methods, tests and outputs](pitch-framework/)

**Expanded cohort V2 — 2026-12-28:** 20 pitchers, 2022–2026, 93 observed pitcher-seasons, 193,935 valid pitches and 31,636 qualified candidate pairs. The 2026 ABS-related plate-observation definition change is handled by validating at the plate midpoint while retaining front-referenced comparison planes.

[Expanded framework V2 methodology](pitch-framework/README-v2.md) · [Live explorer](https://tong1123-bit.github.io/pitcher-framework.html)

### 📊 CPBL Whiff Analysis

- Master's thesis
- 147,686 pitch observations across 510 games
- Statistical analysis and logistic regression

[View Research](https://tong1123-bit.github.io/cpbl-whiff.html)

### 🏆 CPBL Defensive Positioning

- 2025 competition finalist
- Machine learning and defensive strategy

[View Project](https://tong1123-bit.github.io/defensive-positioning.html)

## Technical Skills

Python · Pandas · NumPy · SciPy · Machine Learning · Statistical Modeling · Statcast · Data Visualization · Sabermetrics

## Languages

English | Traditional Chinese

## Research Updates

This portfolio is continuously updated with new baseball analytics research and pitcher case studies. The MLB framework is not limited to Cole.

