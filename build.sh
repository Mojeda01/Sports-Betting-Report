#!/bin/sh
# Rebuild the odds report from data/ (no network). Usage: ./build.sh [--no-sim] [--pdf-only]
#   --no-sim    skip the two C++ simulators (keeps the existing sim/*.csv results; saves about 3 minutes)
#   --pdf-only  only compile the LaTeX
# Fetching fresh data is separate:  RESONANCE_KEY=$(head -1 ../../key.md | tr -d '\r\n ') python3 scripts/fetch_all.py
set -e
cd "$(dirname "$0")"
PY=python3
SIM=1; ANALYSIS=1
for a in "$@"; do
  case "$a" in --no-sim) SIM=0 ;; --pdf-only) ANALYSIS=0; SIM=0 ;; *) echo "unknown option $a"; exit 2 ;; esac
done
if [ $ANALYSIS = 1 ]; then
  echo "== analysis (Python, stdlib only)"
  $PY scripts/analyse.py          # results/stats.json, gen/fig_rel.dat, gen/fig_clv.dat
  $PY scripts/make_tables.py      # gen/tab_t1..t5.tex, gen/fig_or.dat
  $PY scripts/engines.py          # results/engines.json, gen/fig_heat*.dat
  $PY scripts/make_engines_tex.py # gen/fig_heat_uk/eu.tex, fig_dendro_uk.tex, fig_scatter*, fig_hours.dat
  $PY scripts/direction.py        # results/direction.json
  $PY scripts/make_direction_tex.py
  $PY scripts/records.py          # results/records.json, gen/fig_records_*
  $PY scripts/make_cover.py       # gen/fig_cover.tex
  $PY scripts/bettors.py          # results/bettors.json, gen/fig_b_*.dat
  $PY scripts/bookmaking.py       # results/bookmaking.json, gen/fig_k_*.dat
  $PY scripts/chaos_pricing.py    # results/chaos_pricing.json
  $PY scripts/corporate.py       # results/corporate.json, gen/fig_corp_* (reads corporate/raw, no network)
  $PY scripts/corp_ownership.py  # results/corp_ownership.json, gen/fig_corp_{listing,layers,signals,visibility}
  $PY scripts/hidden_tex.py      # gen/fig_hidden_*, tab_hidden_* from investigation/out (run investigation/run_all.sh first, ~5 min, 1 core)
  $PY scripts/slowcost.py         # results/slowcost.json, gen/fig_slow.dat
  $PY sim/prep_sim.py             # sim/matches.csv
  $PY sim/prep_chaos.py           # sim/matchdays.csv
fi
if [ $SIM = 1 ]; then
  echo "== C++ simulators"
  ( cd sim
    clang++ -std=c++17 -O3 -march=native -pthread booksim.cpp -o booksim
    clang++ -std=c++17 -O3 -march=native -pthread chaos.cpp -o chaos
    ./booksim matches.csv results.csv
    ./chaos matchdays.csv chaos.csv curves.csv
    rm -f booksim chaos )
fi
if [ $ANALYSIS = 1 ]; then
  $PY sim/summarise.py >/dev/null       # gen/tab_sim_thresh.tex, gen/fig_sim_*, results/sim.json
  $PY sim/chaos_summary.py >/dev/null   # gen/fig_chaos_*, results/chaos_sim.json
fi
echo "== LaTeX"
PATH=/Library/TeX/texbin:$PATH
for i in 1 2 3; do pdflatex -interaction=nonstopmode -halt-on-error odds_report.tex >/dev/null || { tail -30 odds_report.log; exit 1; }; done
grep -E "Overfull|Output written" odds_report.log || true
rm -f odds_report.aux odds_report.log odds_report.out odds_report.toc
