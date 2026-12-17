#!/bin/sh
# Re-run the whole investigation from a clean state. About 4-5 minutes on one core. No network.
set -e
cd "$(dirname "$0")/scripts"
export PYTHONHASHSEED=0
rm -rf ../out && mkdir -p ../out
for s in 01_inventory 02_features 03_pairs 04_hypotheses 05_round2 07_round3 08_round4 09_round5 11_round6 12_round7 13_round8 06_verdicts 10_ledger 14_audit; do
  echo "== $s"; python3 -W ignore $s.py > ../out/$s.log
done
tail -3 ../out/14_audit.log
