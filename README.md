# Who Really Sets the Odds?

### A data-driven investigation into football betting markets

![LaTeX](https://img.shields.io/badge/LaTeX-pdflatex-008080?style=for-the-badge&logo=latex&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white)
![C++17](https://img.shields.io/badge/C%2B%2B-17-00599C?style=for-the-badge&logo=cplusplus&logoColor=white)
![Shell](https://img.shields.io/badge/Build-sh-4EAA25?style=for-the-badge&logo=gnubash&logoColor=white)

![Pages](https://img.shields.io/badge/pages-~59-9c1a2e?style=flat-square)
![Dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-success?style=flat-square)
![Reproducible](https://img.shields.io/badge/build-seeded%20%26%20reproducible-blue?style=flat-square)
![Network](https://img.shields.io/badge/build-offline-lightgrey?style=flat-square)

</div>

---

A 59-page research report built from real bookmaker odds collected through the Resonance Data API. It looks at how football odds are really made: bookmaker margins, calibration against results, price discovery, closing-line value, expected value and arbitrage, evidence of shared pricing engines between bookmakers, and the public corporate records behind them. It then follows three bettor personas, builds a 1X2 book from scratch, and runs C++ portfolio and chaos simulations to measure what slowness costs. The whole pipeline (Python analysis, C++ simulators and the LaTeX document) is seeded and rebuilds offline with one command.

---

## Build

```sh
./build.sh             # full pipeline: analysis, simulators, PDF (~4 min, uses all cores)
./build.sh --no-sim    # skip the C++ simulators (~1 min)
./build.sh --pdf-only  # compile the LaTeX only
```

**Requirements:** `pdflatex` (TeX Live / MacTeX), Python 3 (standard library only), a C++17 compiler (`clang++` or `g++`).

> The raw odds dataset (`data/odds_all.json`, ~60 MB) and the corporate filings are not in this repository because of their size. With the files already committed (`results/`, `gen/`), `./build.sh --pdf-only` produces the full report.

## Layout

| Path | Contents |
|---|---|
| `odds_report.tex` | Main document: preamble, macros, cover and core sections |
| `sections/` | Chapters: pricing engines, bettors, bookmaking, chaos, corporate records, sources |
| `scripts/` | Python analysis, one script per topic |
| `sim/` | C++ simulators (`booksim.cpp`, `chaos.cpp`) with their inputs and outputs |
| `results/` | Analysis outputs (JSON); every number quoted in the text comes from here |
| `gen/` | Generated figures and tables (never edited by hand) |
| `investigation/` | Audit ledger and scripts behind the "hidden" findings |
| `build.sh` | The whole pipeline, in dependency order |

## Report

**[Read the report (PDF)](odds_report.pdf)**

</div>

Two things to check before you use it:

- Stray tag at the end: I left a stray </div> at the very bottom. Delete that last line.
- The build note: a full ./build.sh won't run from a clone of this repo, because data/odds_all.json and corporate/raw aren't in it. The note in the README already says so, and --pdf-only works.
