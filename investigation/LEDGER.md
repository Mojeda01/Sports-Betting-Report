# LEDGER: hidden-connections investigation (chapter 12)

Resume rule: read this file first; continue from the first unchecked item in "Status".
Data: `reports/odds/data/` (odds_all.json = S1 fixtures, S2 odds, S3 credits; E0.csv = S4 results).
Scripts: `investigation/scripts/` (run `./run_all.sh`); outputs in `investigation/out/`.

## Status
- [x] Phase 1 inventory (01_inventory.py): 100% of fields in S1-S4 described; join keys measured
- [x] Pair search (02_features.py, 03_pairs.py): 1,035 bookmaker pairs, partial-residual correlation, sign-flip null, holdout halves, confounder-adjusted version
- [x] Rounds 1-8 (04, 05, 07, 08, 09, 11, 12, 13): 120 hypotheses, every one Confirmed or Rejected
- [x] Phase 3 falsification (06_verdicts.py): BH-FDR over 1,155 tests; gates in order leakage -> null+FDR -> direction -> holdout -> confounder -> Simpson
- [x] Stopping criteria (see the auto section below): coverage matrix full, >= 30 hypotheses, rounds 7 and 8 without new survivors, every Confirmed finding with effect, null, q, holdout and mechanism
- [x] Self-audit: `./run_all.sh` from a clean `out/` (5 min 20 s, one core) reproduces all 120 verdicts and effects: "audit: PASS"
- [x] Chapter 12 written from this ledger (sections/sec_hidden.tex)

## Rules and definitions used
- Holdout: events split by md5(event_id) parity; discovery = half 0, confirmation = half 1. Round-2 links were selected on half 0 only.
- "New surviving candidate" = Confirmed and not a refinement of an earlier Confirmed connection. Refinements were labelled before they were run (H64, H65, H74, H81, H119; see mechanisms.py).
- Reversed directions were not tested: a direction chosen after seeing both halves cannot be held out (see open questions).

## Corrections made during the run (kept for the record)
1. Pair and group confounder p first reused the main p; replaced by tests on residuals also cleaned of each book's margin and time to kick-off (r_adj, p_adj).
2. Direction and Simpson checks first compared with zero; now relative to the null mean, and stratum effects are centred on their own null.
3. H22 first version was a tautology (normalised probabilities share the margin proportionally by construction); rebuilt against the Betfair Exchange price.
4. H66 and H92 first had weak confounder gates; replaced by a coverage-matched null (H66) and a within-week permutation (H92).
5. H112 first used a 60-minute staleness cut; staleness never exceeds 15 minutes, so the split is at each book's median.

## Open questions (not resolvable from the data)
- `last_update` is the provider's fetch time (staleness 0-15 min), not the bookmaker's change time: true bookmaker update times are not in the data.
- 0.3% of rows carry a `last_update` later than our `taken_at` (H18): clock skew at the provider is the likely cause; unverifiable here.
- Post-hoc reversals seen but not testable: lopsided matches carry LOWER margins (H21, H113 effects negative); Champions League fixtures are discovered EARLIER (H28 effect −8 days).
- football-data's `BW` prefix (bwin?) is not in our feed; its meaning is unverified. Our last pre-kick-off snapshot is not the closing price, so H32/H102 cannot confirm column identity.
- Mechanisms of the unexpected links (PMU-Kambi cluster, Marathonbet-1xBet, 1xBet-evoke, Codere-MyBookie, BetAnySports-BetOnline) are not in our sources; web or register checks would be needed.

<!-- AUTO:INVENTORY -->
## Inventory (auto, from out/inventory.json)

### S1 fixtures

| field | type | rows | missing % | cardinality | range / top | shape |
|---|---|---|---|---|---|---|
| away | text | 152 | 0.0 | 51 | Manchester United (6), Arsenal (6), Aston Villa (6), Liverpool (6), Manchester City (6) | – |
| commence_time | timestamp | 152 | 0.0 | 64 | 2026-10-31T12:30:00Z … 2027-01-20T20:00:00Z | – |
| event_id | text | 152 | 0.0 | 152 | 6601f69175a02f03fb7065aacb538e01 (1), a6c06eabdf4e6710354b6098d39449e7 (1), b9254b648ca25c | – |
| home | text | 152 | 0.0 | 51 | Manchester City (6), Aston Villa (6), Liverpool (6), Manchester United (6), Arsenal (6) | – |
| seen_at | timestamp | 152 | 0.0 | 29 | 2026-10-30T06:20:05Z … 2026-12-11T12:36:12Z | – |
| sport | text | 152 | 0.0 | 2 | soccer_epl (80), soccer_uefa_champs_league (72) | – |

### S2 odds

| field | type | rows | missing % | cardinality | range / top | shape |
|---|---|---|---|---|---|---|
| bookmaker | text | 342519 | 0.0 | 43 | smarkets (25047), betfair_ex_uk (24495), matchbook (22842), sport888 (14925), williamhill  | – |
| last_update | timestamp | 342519 | 0.0 | 4105 | 2026-10-27T17:18:55Z … 2026-12-11T12:36:11Z | – |
| market | text | 342519 | 0.0 | 2 | h2h (303129), h2h_lay (39390) | – |
| outcome | text | 342519 | 0.0 | 52 | Draw (114173), Liverpool (10065), Manchester United (9910), Arsenal (9734), Manchester Cit | – |
| price | numeric | 342519 | 0.0 | 974 | 1.0 … 10000.0 | right-skewed |
| region | text | 342519 | 0.0 | 2 | uk (265635), eu (76884) | – |
| taken_at | timestamp | 342519 | 0.0 | 279 | 2026-10-27T17:22:26Z … 2026-12-11T12:36:12Z | – |
| (event key) | – | 152 | – | – | dict key = event_id | – |

### S3 credits

| field | type | rows | missing % | cardinality | range / top | shape |
|---|---|---|---|---|---|---|
| cost | numeric | 474 | 0.0 | 2 | 0.0 … 1.0 | roughly symmetric |
| day | text | 474 | 0.0 | 37 | 2026-12-03 (22), 2026-12-02 (22), 2026-11-25 (22), 2026-12-08 (21), 2026-11-20 (21) | – |
| endpoint | text | 474 | 0.0 | 7 | odds:soccer_epl:uk (153), events:soccer_uefa_champs_league (91), events:soccer_epl (91), o | – |
| remaining | numeric | 474 | 0.63 | 173 | 328.0 … 500.0 | roughly symmetric |
| ts | timestamp | 474 | 0.0 | 405 | 2026-10-26T20:31:39Z … 2026-12-11T12:36:12Z | – |
| (meta) | – | 474 | – | – | ['events_at:soccer_epl', 'events_at:soccer_uefa_champs_league', 'quota_seen_at', 'remaining', 'snap_at:soccer_epl', 'snap_at:soccer_uefa_champs_league'] | – |

### S4 E0

| field | type | rows | missing % | cardinality | range / top | shape |
|---|---|---|---|---|---|---|
| Div | text | 140 | 0.0 | 1 | E0 (140) | – |
| Date | date dd/mm/yyyy | 140 | 0.0 | 43 | 31/10/2026 (8), 02/12/2026 (8), 05/09/2026 (7), 12/09/2026 (7), 21/11/2026 (7) | – |
| Time | text | 140 | 0.0 | 11 | 15:00 (44), 14:00 (26), 20:00 (19), 17:30 (13), 16:30 (13) | – |
| HomeTeam | text | 140 | 0.0 | 20 | Brentford (8), Newcastle (8), Bournemouth (8), Tottenham (8), Chelsea (8) | – |
| AwayTeam | text | 140 | 0.0 | 20 | Crystal Palace (8), Sunderland (8), Brighton (8), Fulham (8), Ipswich (8) | – |
| FTHG | numeric | 140 | 0.0 | 6 | 0.0 … 5.0 | roughly symmetric |
| FTAG | numeric | 140 | 0.0 | 6 | 0.0 … 5.0 | roughly symmetric |
| FTR | text | 140 | 0.0 | 3 | H (59), D (42), A (39) | – |
| HTHG | numeric | 140 | 0.0 | 5 | 0.0 … 4.0 | right-skewed |
| HTAG | numeric | 140 | 0.0 | 4 | 0.0 … 3.0 | right-skewed |
| HTR | text | 140 | 0.0 | 3 | D (57), H (49), A (34) | – |
| Referee | text | 140 | 0.0 | 22 | M Oliver (11), S Barrott (10), C Kavanagh (10), J Gillett (9), J Brooks (9) | – |
| HxG | numeric | 140 | 0.0 | 108 | 0.32 … 4.56 | right-skewed |
| AxG | numeric | 140 | 0.0 | 107 | 0.07 … 3.57 | roughly symmetric |
| HS | numeric | 140 | 0.0 | 26 | 6.0 … 34.0 | roughly symmetric |
| AS | numeric | 140 | 0.0 | 24 | 2.0 … 29.0 | roughly symmetric |
| HST | numeric | 140 | 0.0 | 12 | 0.0 … 11.0 | roughly symmetric |
| AST | numeric | 140 | 0.0 | 10 | 0.0 … 9.0 | roughly symmetric |
| HF | numeric | 140 | 0.0 | 20 | 3.0 … 22.0 | roughly symmetric |
| AF | numeric | 140 | 0.0 | 18 | 4.0 … 24.0 | roughly symmetric |
| HC | numeric | 140 | 0.0 | 17 | 0.0 … 19.0 | right-skewed |
| AC | numeric | 140 | 0.0 | 13 | 0.0 … 13.0 | roughly symmetric |
| HY | numeric | 140 | 0.0 | 7 | 0.0 … 6.0 | roughly symmetric |
| AY | numeric | 140 | 0.0 | 7 | 0.0 … 6.0 | roughly symmetric |
| HR | numeric | 140 | 0.0 | 3 | 0.0 … 2.0 | right-skewed |
| AR | numeric | 140 | 0.0 | 2 | 0.0 … 1.0 | right-skewed |
| B365H | numeric | 140 | 0.0 | 67 | 1.17 … 8.5 | right-skewed |
| B365D | numeric | 140 | 0.0 | 24 | 3.2 … 8.0 | right-skewed |
| B365A | numeric | 140 | 0.0 | 61 | 1.36 … 15.0 | right-skewed |
| BFDH | numeric | 140 | 1.43 | 52 | 1.17 … 8.5 | right-skewed |
| BFDD | numeric | 140 | 1.43 | 17 | 3.3 … 7.5 | right-skewed |
| BFDA | numeric | 140 | 1.43 | 52 | 1.36 … 17.0 | right-skewed |
| BVH | numeric | 140 | 0.0 | 67 | 1.13 … 9.0 | right-skewed |
| BVD | numeric | 140 | 0.0 | 25 | 3.25 … 8.0 | right-skewed |
| BVA | numeric | 140 | 0.0 | 66 | 1.33 … 17.0 | right-skewed |
| BWH | numeric | 140 | 0.0 | 76 | 1.18 … 7.5 | right-skewed |
| BWD | numeric | 140 | 0.0 | 26 | 3.25 … 7.75 | right-skewed |
| BWA | numeric | 140 | 0.0 | 71 | 1.38 … 15.0 | right-skewed |
| PPH | numeric | 140 | 0.0 | 55 | 1.14 … 8.5 | right-skewed |
| PPD | numeric | 140 | 0.0 | 21 | 3.1 … 8.0 | right-skewed |
| PPA | numeric | 140 | 0.0 | 55 | 1.33 … 16.0 | right-skewed |
| SKBH | numeric | 140 | 0.0 | 56 | 1.14 … 8.0 | right-skewed |
| SKBD | numeric | 140 | 0.0 | 21 | 3.1 … 7.5 | right-skewed |
| SKBA | numeric | 140 | 0.0 | 61 | 1.36 … 15.0 | right-skewed |
| MaxH | numeric | 140 | 0.0 | 81 | 1.18 … 9.0 | right-skewed |
| MaxD | numeric | 140 | 0.0 | 33 | 3.3 … 8.5 | right-skewed |
| MaxA | numeric | 140 | 0.0 | 82 | 1.39 … 21.0 | right-skewed |
| AvgH | numeric | 140 | 0.0 | 109 | 1.15 … 8.37 | right-skewed |
| AvgD | numeric | 140 | 0.0 | 88 | 3.21 … 7.64 | right-skewed |
| AvgA | numeric | 140 | 0.0 | 121 | 1.36 … 16.19 | right-skewed |
| BFEH | numeric | 140 | 0.0 | 92 | 1.18 … 9.6 | right-skewed |
| BFED | numeric | 140 | 0.0 | 33 | 3.3 … 8.8 | right-skewed |
| BFEA | numeric | 140 | 0.0 | 90 | 1.4 … 23.0 | right-skewed |
| B365>2.5 | numeric | 140 | 0.0 | 20 | 1.36 … 2.1 | roughly symmetric |
| B365<2.5 | numeric | 140 | 0.0 | 20 | 1.73 … 3.2 | roughly symmetric |
| Max>2.5 | numeric | 140 | 0.0 | 32 | 1.36 … 2.5 | right-skewed |
| Max<2.5 | numeric | 140 | 0.0 | 33 | 1.73 … 3.25 | roughly symmetric |
| Avg>2.5 | numeric | 140 | 0.0 | 56 | 1.34 … 2.07 | roughly symmetric |
| Avg<2.5 | numeric | 140 | 0.0 | 77 | 1.7 … 3.17 | roughly symmetric |
| BFE>2.5 | numeric | 140 | 0.0 | 57 | 1.38 … 2.24 | roughly symmetric |
| BFE<2.5 | numeric | 140 | 0.0 | 59 | 1.79 … 3.5 | roughly symmetric |
| AHh | numeric | 140 | 0.0 | 16 | -2.25 … 1.5 | roughly symmetric |
| B365AHH | numeric | 140 | 0.0 | 14 | 1.73 … 2.05 | roughly symmetric |
| B365AHA | numeric | 140 | 0.0 | 14 | 1.75 … 2.08 | roughly symmetric |
| MaxAHH | numeric | 140 | 0.0 | 16 | 1.75 … 2.15 | roughly symmetric |
| MaxAHA | numeric | 140 | 0.0 | 17 | 1.78 … 2.1 | roughly symmetric |
| AvgAHH | numeric | 140 | 0.0 | 33 | 1.71 … 2.09 | roughly symmetric |
| AvgAHA | numeric | 140 | 0.0 | 30 | 1.69 … 2.03 | roughly symmetric |
| BFEAHH | numeric | 140 | 0.0 | 35 | 1.83 … 2.19 | roughly symmetric |
| BFEAHA | numeric | 140 | 0.0 | 35 | 1.83 … 2.18 | roughly symmetric |
| B365CH | numeric | 140 | 0.0 | 67 | 1.14 … 9.0 | right-skewed |
| B365CD | numeric | 140 | 0.0 | 25 | 3.1 … 8.0 | right-skewed |
| B365CA | numeric | 140 | 0.0 | 65 | 1.33 … 19.0 | right-skewed |
| BFDCH | numeric | 140 | 2.14 | 52 | 1.17 … 9.0 | right-skewed |
| BFDCD | numeric | 140 | 2.14 | 18 | 3.2 … 7.5 | right-skewed |
| BFDCA | numeric | 140 | 2.14 | 50 | 1.3 … 17.0 | right-skewed |
| BVCH | numeric | 140 | 2.14 | 66 | 1.13 … 9.0 | right-skewed |
| BVCD | numeric | 140 | 2.14 | 25 | 3.1 … 7.5 | right-skewed |
| BVCA | numeric | 140 | 2.14 | 62 | 1.33 … 17.0 | right-skewed |
| BWCH | numeric | 140 | 2.86 | 78 | 1.17 … 7.25 | right-skewed |
| BWCD | numeric | 140 | 2.86 | 28 | 3.1 … 8.0 | right-skewed |
| BWCA | numeric | 140 | 2.86 | 70 | 1.36 … 15.5 | right-skewed |
| PPCH | numeric | 140 | 0.0 | 60 | 1.1 … 8.5 | right-skewed |
| PPCD | numeric | 140 | 0.0 | 20 | 3.1 … 9.0 | right-skewed |
| PPCA | numeric | 140 | 0.0 | 58 | 1.33 … 21.0 | right-skewed |
| SKBCH | numeric | 140 | 0.0 | 58 | 1.11 … 8.5 | right-skewed |
| SKBCD | numeric | 140 | 0.0 | 20 | 3.2 … 9.5 | right-skewed |
| SKBCA | numeric | 140 | 0.0 | 57 | 1.33 … 21.0 | right-skewed |
| MaxCH | numeric | 140 | 0.0 | 96 | 1.17 … 9.0 | right-skewed |
| MaxCD | numeric | 140 | 0.0 | 37 | 3.2 … 9.5 | right-skewed |
| MaxCA | numeric | 140 | 0.0 | 95 | 1.37 … 21.0 | right-skewed |
| AvgCH | numeric | 140 | 0.0 | 110 | 1.14 … 8.49 | right-skewed |
| AvgCD | numeric | 140 | 0.0 | 93 | 3.12 … 8.0 | right-skewed |
| AvgCA | numeric | 140 | 0.0 | 120 | 1.34 … 17.72 | right-skewed |
| BFECH | numeric | 140 | 0.0 | 103 | 1.16 … 9.6 | right-skewed |
| BFECD | numeric | 140 | 0.0 | 37 | 3.25 … 9.8 | right-skewed |
| BFECA | numeric | 140 | 0.0 | 92 | 1.39 … 26.0 | right-skewed |
| B365C>2.5 | numeric | 140 | 0.0 | 23 | 1.33 … 2.38 | roughly symmetric |
| B365C<2.5 | numeric | 140 | 0.0 | 23 | 1.57 … 3.4 | roughly symmetric |
| MaxC>2.5 | numeric | 140 | 0.0 | 40 | 1.34 … 2.5 | roughly symmetric |
| MaxC<2.5 | numeric | 140 | 0.0 | 40 | 1.7 … 3.5 | roughly symmetric |
| AvgC>2.5 | numeric | 140 | 0.0 | 61 | 1.31 … 2.27 | roughly symmetric |
| AvgC<2.5 | numeric | 140 | 0.0 | 84 | 1.59 … 3.3 | roughly symmetric |
| BFEC>2.5 | numeric | 140 | 0.0 | 63 | 1.37 … 2.5 | roughly symmetric |
| BFEC<2.5 | numeric | 140 | 0.0 | 63 | 1.65 … 3.6 | roughly symmetric |
| AHCh | numeric | 140 | 0.0 | 16 | -2.25 … 1.5 | roughly symmetric |
| B365CAHH | numeric | 140 | 0.0 | 18 | 1.68 … 2.1 | roughly symmetric |
| B365CAHA | numeric | 140 | 0.0 | 18 | 1.7 … 2.15 | roughly symmetric |
| MaxCAHH | numeric | 140 | 0.0 | 19 | 1.73 … 2.1 | roughly symmetric |
| MaxCAHA | numeric | 140 | 0.0 | 21 | 1.73 … 2.25 | roughly symmetric |
| AvgCAHH | numeric | 140 | 0.0 | 35 | 1.71 … 2.07 | roughly symmetric |
| AvgCAHA | numeric | 140 | 0.0 | 36 | 1.7 … 2.06 | roughly symmetric |
| BFECAHH | numeric | 140 | 0.0 | 34 | 1.83 … 2.19 | roughly symmetric |
| BFECAHA | numeric | 140 | 0.0 | 34 | 1.83 … 2.18 | roughly symmetric |

### Join keys (measured)

- **S1.event_id = S2 key**: {'S1': 152, 'S2': 152, 'both': 152}
- **S1 (EPL, date+teams) = S4 (Date+HomeTeam+AwayTeam)**: {'S1 EPL fixtures': 80, 'matched': 60, 'team names S1 mapped not in S4': [], 'note': 'name map typed from inspection, 10 renames; every S1 EPL team name maps onto an S4 name', 'S1 EPL fixtures before E0 end (2026-12-06)': 60, 'matched among those': 60}
- **S2.taken_at = S3.ts (odds endpoints)**: {'distinct taken_at': 279, 'odds credit rows': 287, 'exact': 80, 'within 120 s': 279}
- **S2.bookmaker ~ S4 column prefix**: {'B365': 'bet365 (not in S2)', 'BFD': 'betfred_uk', 'BV': 'betvictor', 'BW': 'bwin? (unverified; not in S2)', 'PP': 'paddypower', 'SKB': 'skybet', 'BFE': 'betfair_ex_uk', 'Max/Avg': 'market max / average', 'note': 'prefix meanings are football-data.co.uk conventions; only checked by price agreement in H32'}
- **S2.last_update vs S2.taken_at**: {'last_update <= taken_at share': 0.99695}
<!-- /AUTO:INVENTORY -->
<!-- AUTO:COVERAGE -->
## Coverage matrix (auto)

Cell = hypothesis ids testing that lens on that source pair, or N/A with the reason.

| lens | S1 | S2 | S3 | S4 | S1×S2 | S1×S3 | S1×S4 | S2×S3 | S2×S4 | S3×S4 |
|---|---|---|---|---|---|---|---|---|---|---|
| A linear/rank | H85 | H21, H96 | N/A: remaining credits vs time is a monotone counter by construction; cost is fixed per endpoint | H36, H80, H105 | H83 | H30 | H87 | H62 | H33, H34, H41 | H90 |
| B mutual info | H86 | H61, H84 | N/A: S3 has one numeric field family (cost, remaining) fixed by the API price list and a counter: no non-linear relation to probe | N/A: covered by rank tests H36/H80; MI on 140 rows adds no power | H91 | N/A: only daily counts available (n=45 days) | N/A: 60 matched matches and 2 S1 fields; MI on 60 points is not estimable with bins | N/A: one usable S3 variable per snapshot (remaining) | H99 | N/A: 45 days only |
| C conditional | N/A: S1 has 3 usable fields (sport, commence_time, seen_at): conditioning leaves one variable | H17, H63, H64, H65, H71, H112, H119 | N/A: no third S3 variable to condition on | H100 | H42, H56, H106 | N/A: only daily counts | H88 | N/A: one usable S3 variable | H35, H78, H103 | N/A: 45 days only |
| D lead-lag/lagged | H101, H117 | H15, H16, H26, H31, H50, H51, H67, H68, H95, H104 | H89 | N/A: no time series in S4 (one row per match) | H19 | H30 | N/A: S1 times precede results by construction | H62, H120 | H35, H78 | N/A: 45 days only; spend is scheduled before matches by design (see H30) |
| E co-occurrence/set overlap | N/A: co-occurrence of sport x time is H28/H85/H86 | H02, H03, H04, H08, H10, H44, H46, H47, H48, H57, H58, H59, H94, H109 | H29 | H39 | H92 | N/A: only daily counts | N/A: the join itself (60/60) | N/A: one usable S3 variable | N/A: the join and column identity (H32) | N/A: 45 days only |
| F distribution/regime/anomaly | H28 | H14, H18, H22, H23, H25, H27, H60, H69, H74, H75, H76, H77, H82, H97, H98, H113, H114 | N/A: remaining credits is a monotone counter within a month; cost is fixed per endpoint (H29) | H37, H38, H55, H79, H93, H116 | H20, H24, H70, H83, H110, H111, H115 | N/A: only daily counts | N/A: S1 has no distribution beyond sport (EPL only in S4) | N/A: covered by H62 regime-free test; remaining is monotone | N/A: 60 matches; regime splits leave ~10 per cell | N/A: 45 days only |
| G graph | N/A: fixtures have two team entities per row; team graph has one edge per match with no weights to test | H01, H05, H06, H07, H09, H11, H43, H45, H49, H53, H54, H66, H72, H81, H107, H108 | N/A: no entities in S3 | N/A: referee-team graph: each referee sees few teams (140 matches); covered by H37/H55/H79 as group tests | N/A: team-book bipartite graph is complete within coverage (every book quotes every team it covers); team shading is H42/H56 | N/A: no entities shared | N/A: same entities as S1 (teams); no weights | N/A: no entities in S3 | N/A: S4 has no entity beyond teams/books; book identity tested in H32/H40 | N/A: no entities shared |
| H duplicates/artifacts | N/A: event ids are API hashes, one row per event (checked: 152 unique) | H12, H13, H52, H73 | N/A: one row per API call; duplicates would be the collector's retries, not data | H40, H118 | N/A: S1 has no price-like generated fields | N/A: no shared generated fields | N/A: S1 has no S4-like generated fields | N/A: S3 ts vs S2 taken_at overlap is the join itself (inventory: 279/279 within 120 s) | H32, H102 | N/A: no shared generated fields |

- [x] Coverage matrix has no empty cells

Empty cells: 0
<!-- /AUTO:COVERAGE -->
<!-- AUTO:HYPOTHESES -->
## Hypotheses (auto)

Family for BH-FDR: 1155 tests (120 hypotheses + 1035 pair tests).

### Round 1

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H01 | Public ownership/platform links explain shared price deviations | S2 | graph / co-occurrence | 0.3196 Δ mean r | -0.0006388 | 0.001 | 0.01203 | 0.3343, 0.001 | 0.001 | **Confirmed** |
| H02 | Coral and Ladbrokes deviate together (Entain) | S2 | co-occurrence | 0.9014 r | 0 | 0.002 | 0.01203 | 0.826, 0.002 | 0.002 | **Confirmed** |
| H03 | LiveScore Bet and Virgin Bet deviate together | S2 | co-occurrence | 0.9829 r | 0 | 0.002 | 0.01203 | 0.9728, 0.002 | 0.002 | **Confirmed** |
| H04 | Betano and BetVictor deviate together (white label) | S2 | co-occurrence | 0.9585 r | 0 | 0.002 | 0.01203 | 0.9652, 0.002 | 0.002 | **Confirmed** |
| H05 | Kambi-platform books form a cluster | S2 | graph | 0.1467 Δ mean r | -0.00124 | 0.007 | 0.03515 | 0.1573, 0.008 | 0.007 | **Confirmed** |
| H06 | Flutter sportsbooks form a cluster | S2 | graph | 0.3195 Δ mean r | 0.00293 | 0.021 | 0.09118 | 0.3767, 0.006 | 0.009 | **Rejected** |
| H07 | evoke books (William Hill, 888) form a cluster | S2 | graph | 0.8951 Δ mean r | -0.006225 | 0.026 | 0.1088 | 0.9107, 0.024 | 0.031 | **Rejected** |
| H08 | The same brand in the UK and EU feeds deviates together | S2 | co-occurrence | 0.7683 Δ mean r | -0.002504 | 0.001 | 0.01203 | 0.7803, 0.001 | 0.001 | **Confirmed** |
| H09 | US-facing offshore books share a feed | S2 | graph | 0.04343 Δ mean r | 0.002673 | 0.231 | 0.6584 | 0.02144, 0.32 | 0.269 | **Rejected** |
| H10 | Betsson and NordicBet deviate together | S2 | co-occurrence | 0.9696 r | 0 | 0.002 | 0.01203 | 0.962, 0.002 | 0.002 | **Confirmed** |
| H11 | Exchanges form a cluster | S2 | graph | 0.4962 Δ mean r | 0.002759 | 0.001 | 0.01203 | 0.4681, 0.001 | 0.003 | **Confirmed** |
| H12 | Linked pairs share last_update timestamps more often | S2 | duplicates / shared artifacts | 0.03925 Δ share | -0.0003242 | 0.003 | 0.01768 | 0.0397, 0.004 | 0.003 | **Confirmed** |
| H13 | Linked pairs use the same price ladder (rounding grid) | S2 | duplicates / shared artifacts | 0.2423 Δ Jaccard | -0.0001961 | 0.001 | 0.01203 | 0.2523, 0.001 | 0.001 | **Confirmed** |
| H14 | Linked pairs charge the same margin | S2 | distributional | 0.01676 −Δ |overround gap| | -6.131e-05 | 0.009 | 0.04349 | 0.01718, 0.008 | 0.009 | **Confirmed** |
| H15 | Exchanges lead bookmakers' price moves | S2 | lead-lag | 4.341 asymmetry ×1e4 | -0.1554 | 0.066 | 0.2405 | 7.194, 0.106 | 0.067 | **Rejected** |
| H16 | Pinnacle leads the EU books | S2 | lead-lag | 0.8913 asymmetry ×1e4 | -0.01191 | 0.002 | 0.01203 | 0.9797, 0.002 | 0.001 | **Confirmed** |
| H17 | Stale quotes sit further from the market | S2 | conditional dependence | 0.002479 mean within-book Spearman | -3.197e-05 | 0.281 | 0.753 | 0.0008282, 0.444 | 0.245 | **Rejected** |
| H18 | Timestamps from the future (last_update > taken_at) cluster in some books | S2 | anomalies that co-locate | 628.3 chi-square | 42.65 | 0.003333 | 0.01944 | 383.5, 0.003333 | 0.003333 | **Confirmed** |
| H19 | Margins fall as kick-off approaches | S1,S2 | lagged / time | 0.2532 mean Spearman(ttk, overround) | -0.0005041 | 0.001 | 0.01203 | 0.2272, 0.001 | 0.001 | **Confirmed** |
| H20 | Margins are higher on Champions League than Premier League matches (same book) | S1,S2 | distributional shift | -0.005127 Δ overround | 3.739e-05 | 0.96 | 1 | -0.003584, 0.913 | 0.937 | **Rejected** |
| H21 | Margins are higher on lopsided matches | S2 | rank association | -0.05021 mean within-book Spearman | 0.0001052 | 0.968 | 1 | -0.05245, 0.948 | 0.977 | **Rejected** |
| H22 | Longshots carry more than their proportional share of the margin (vs exchange prices) | S2 | distributional | 0.157 excess margin share on the underdog | 0.0001065 | 0.001 | 0.01203 | 0.1354, 0.001 | 0.001 | **Confirmed** |
| H23 | UK books price the draw shorter than EU books on the same match | S2 | distributional shift | 0.0008595 Δ draw probability | -6.865e-07 | 0.001 | 0.01203 | 0.0007316, 0.003 | 0.001 | **Confirmed** |
| H24 | Weekend Premier League matches carry a different margin than weekday ones | S1,S2 | distributional shift | -0.001028 Δ overround | 9.669e-05 | 0.8 | 1 | -0.002611, 0.928 | 0.575 | **Rejected** |
| H25 | Margins shifted after the 3-13 November data gap (regime change) | S2 | regime change | 0.00342 Δ overround | -0.0001309 | 0.142 | 0.4518 | 0.003082, 0.096 | 0.159 | **Rejected** |
| H26 | Exchange back-lay spreads narrow towards kick-off | S2 | lagged / time | 0.633 mean Spearman(ttk, spread) | -0.001027 | 0.001 | 0.01203 | 0.6058, 0.001 | 0.001 | **Confirmed** |
| H27 | Exchange spreads are wider on Champions League matches | S2 | distributional shift | -2.624 Δ relative spread | -0.05795 | 0.955 | 1 | -1.201, 0.799 | 0.957 | **Rejected** |
| H28 | Premier League fixtures are discovered earlier than Champions League ones | S1 | distributional | -8.254 Δ days | -0.1448 | 1 | 1 | -7.747, 1 | 0.001 | **Rejected** |
| H29 | Credit cost depends on the endpoint | S3 | co-occurrence | 4  | – | – | 1 | –, – | – | **Rejected** |
| H30 | Credit spending follows the fixture calendar | S1,S3 | lagged | 0.4922  | -0.0004334 | 0.004 | 0.02129 | –, – | – | **Rejected** |
| H31 | More bookmakers quote as kick-off approaches | S2 | lagged / missingness | 0.7347 −mean Spearman(ttk, books) | -0.002173 | 0.001 | 0.01203 | 0.7009, 0.001 | 0.001 | **Confirmed** |
| H32 | football-data's closing columns PP/SKB/BFD/BV are the same books as ours | S2,S4 | join-key verification | 0.1023  | 0.02588 | 0.04167 | 0.1637 | –, – | – | **Rejected** |
| H33 | The late consensus predicts results better than chance | S2,S4 | association | -0.5622 −Brier | -0.7702 | 0.001 | 0.01203 | -0.5978, 0.008 | 0.001 | **Confirmed** |
| H34 | Expected goals (xG) line up with the pre-match consensus | S2,S4 | rank association | 0.5781 Spearman | 0.001434 | 0.001 | 0.01203 | 0.5519, 0.001 | 0.001 | **Confirmed** |
| H35 | Late price moves predict the result beyond the early price | S2,S4 | conditional dependence | 0.3138 Pearson | -0.02891 | 0.001 | 0.01203 | 0.3145, 0.026 | 0.013 | **Rejected** |
| H36 | Shots on target line up with the closing odds | S4 | rank association | 0.4312 Spearman | 0.1836 | 0.001 | 0.01203 | 0.5215, 0.001 | 0.001 | **Rejected** |
| H37 | Referees differ in how many cards they show | S4 | distributional / group | 0.2239 η² (between-referee share) | 0.1268 | 0.019 | 0.08408 | 0.201, 0.543 | 0.02 | **Rejected** |
| H38 | Referees differ in home-win rates | S4 | distributional / group | 0.0842 η² | 0.131 | 0.882 | 1 | 0.1979, 0.592 | 0.854 | **Rejected** |
| H39 | The half-time leader wins | S4 | association | 0.7229  | 0.3629 | 0.001 | 0.01203 | 0.6977, 0.001 | 0.001 | **Rejected** |
| H40 | Paddy Power and Sky Bet (both Flutter) post identical closing odds in football-data's file | S4 | duplicates | 0.06429  | 0.02296 | 0.06667 | 0.2414 | 0.08333, 0.1333 | – | **Rejected** |
| H41 | Our late consensus equals football-data's closing average | S2,S4 | association | 0.7469  | 0.001121 | 0.001 | 0.01203 | 0.7352, 0.001 | 0.001 | **Rejected** |
| H42 | Bookmakers shade popular (big-six) teams relative to the exchange | S1,S2 | conditional / subgroup | 0.004076 Δ probability vs Betfair Exchange | 4.162e-05 | 0.01 | 0.04734 | 0.003801, 0.005 | 0.001 | **Confirmed** |

### Round 2

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H43 | PMU (France) prices with the Kambi cluster | S2 | graph / bridge | 0.9996 Δ mean r | -0.1956 | 0.002994 | 0.01768 | 1.003, 0.002994 | 0.002994 | **Confirmed** |
| H44 | Marathonbet and 1xBet share a price source | S2 | co-occurrence | 0.9449 r | 0 | 0.002 | 0.01203 | 0.9498, 0.002 | 0.002 | **Confirmed** |
| H45 | Marathonbet and 1xBet track evoke's (William Hill, 888) deviations | S2 | graph / bridge | 0.623 Δ mean r | -0.09873 | 0.002994 | 0.01768 | 0.6607, 0.002994 | 0.002994 | **Confirmed** |
| H46 | Codere (Italy) and MyBookie share a price source | S2 | co-occurrence | 0.6861 r | 0 | 0.002 | 0.01203 | 0.6389, 0.002 | 0.002 | **Confirmed** |
| H47 | Everygame copies Pinnacle | S2 | co-occurrence | 0.6545 r | 0 | 0.002 | 0.01203 | 0.6381, 0.002 | 0.002 | **Confirmed** |
| H48 | BetAnySports and BetOnline share a feed | S2 | co-occurrence | 0.6164 r | 0 | 0.002 | 0.01203 | 0.6085, 0.002 | 0.002 | **Confirmed** |
| H49 | Unibet (NL, SE) and LeoVegas Sweden belong to the UK Kambi cluster | S2 | graph (cross-region) | 0.8714 Δ mean r | -0.1216 | 0.002994 | 0.01768 | 0.8634, 0.002994 | 0.002994 | **Confirmed** |
| H50 | Pinnacle's moves lead Everygame's | S2 | lead-lag | 0.2359 asymmetry ×1e4 | 0.00515 | 0.194 | 0.5805 | 0.5856, 0.072 | 0.19 | **Rejected** |
| H51 | Exchanges lead bookmakers (direction of moves only; H15 transformed) | S2 | lead-lag (rank) | 0.3894 sign asymmetry | -0.001714 | 0.001 | 0.01203 | 0.3373, 0.005 | 0.001 | **Confirmed** |
| H52 | Flutter sportsbooks post identical prices (H06 retested on exact duplicates) | S2 | duplicates | 0.1753 Δ identical share | -0.001895 | 0.038 | 0.1503 | 0.1557, 0.046 | 0.016 | **Rejected** |
| H53 | evoke's books cluster across both regions (H07 at finer granularity) | S2 | graph (cross-region) | 0.8161 Δ mean r | 0.004076 | 0.001 | 0.01203 | 0.8426, 0.001 | 0.001 | **Confirmed** |
| H54 | US-facing offshore books cluster around Pinnacle (H09 revisited) | S2 | graph | 0.1414 Δ mean r | 0.004011 | 0.03 | 0.1242 | 0.08629, 0.094 | 0.024 | **Rejected** |
| H55 | Referees differ in cards shown (rank test; H37 transformed) | S4 | distributional (rank) | 24.49 Kruskal H | 16.73 | 0.074 | 0.2614 | 8.701, 0.764 | 0.079 | **Rejected** |
| H56 | Bookmakers shade big-six teams relative to the exchanges' median (H42 revisited) | S1,S2 | conditional / subgroup | 0.0002215 Δ probability | -2.039e-05 | 0.411 | 0.9869 | 0.0005273, 0.26 | 0.402 | **Rejected** |
| H57 | Flutter's exchange and Flutter's sportsbook share deviations (same owner) | S2 | inversion | 0.1672 r | 0 | 0.002 | 0.01203 | 0.2487, 0.002 | 0.002 | **Confirmed** |
| H58 | Betclic and Tipico (both Banijay since 2026) share deviations | S2 | inversion | 0.1361 r | 0 | 0.016 | 0.07163 | 0.1171, 0.084 | 0.064 | **Rejected** |
| H59 | Winamax's German and French books share deviations | S2 | inversion | 0.6673 r | 0 | 0.002 | 0.01203 | 0.7202, 0.002 | 0.002 | **Confirmed** |
| H60 | Linked books move closer together near kick-off | S2 | granularity (time) | -0.1186 Δ r (late − early) | -0.002222 | 1 | 1 | –, – | – | **Rejected** |

### Round 3

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H61 | A book's margin and the size of its deviation from the market are dependent (mutual information) | S2 | mutual information | 0.05302 MI excess (nats) | -5.067e-06 | 0.001 | 0.01203 | 0.04501, 0.001 | 0.001 | **Confirmed** |
| H62 | Fewer remaining API credits go with fewer bookmakers per snapshot | S2,S3 | lagged (S3->S2) | -0.2343 mean Spearman | 0.001681 | 0.826 | 1 | -0.2089, 0.748 | 0.821 | **Rejected** |
| H63 | Marathonbet is linked to William Hill directly, not only through 1xBet | S2 | conditional dependence (bridge) | -0.03206 partial r | 0 | 0.706 | 1 | -0.03422, 0.636 | 0.507 | **Rejected** |
| H64 | PMU shares deviations with LeoVegas Sweden beyond what Unibet Sweden explains | S2 | conditional dependence (bridge) | 0.5004 partial r | 0 | 0.001 | 0.01203 | 0.5433, 0.001 | 0.001 | **Confirmed** |
| H65 | Codere and MyBookie are linked beyond Pinnacle (common copying of the sharp book) | S2 | conditional dependence | 0.6821 partial r | 0 | 0.001 | 0.01203 | 0.6338, 0.001 | 0.001 | **Confirmed** |
| H66 | Publicly linked books go missing from the same snapshots | S2 | missingness co-location | 0.2255 Δ phi | 0.0003782 | 0.001 | 0.01203 | 0.1558, 0.012 | 0.001 | **Confirmed** |
| H67 | Exchanges lead bookmakers at a two-snapshot lag (H15 at coarser granularity) | S2 | lead-lag | 1.361 asymmetry ×1e4 | 0.02775 | 0.031 | 0.1279 | 2.23, 0.057 | 0.034 | **Rejected** |
| H68 | evoke's EU books lead 1xBet and Marathonbet | S2 | lead-lag | -0.03902 asymmetry ×1e4 | -0.001753 | 0.553 | 1 | -0.05108, 0.584 | 0.635 | **Rejected** |
| H69 | The Kambi cluster's coupling changed across the November data gap | S2 | regime change | -0.0662 Δ mean product | -0.0003471 | 0.154 | 0.482 | –, – | – | **Rejected** |
| H70 | Weekend margins differ from weekday margins (rank test; H24 transformed) | S1,S2 | distributional (rank) | -0.001472 AUC − 0.5 | 0.000102 | 0.872 | 1 | -0.01259, 0.835 | 0.526 | **Rejected** |
| H71 | Stale quotes deviate more, on a log scale (H17 transformed) | S2 | conditional (log) | 0.002979 mean Spearman | -0.0005138 | 0.249 | 0.6947 | -6.008e-06, 0.499 | 0.215 | **Rejected** |
| H72 | UK bookmakers share Pinnacle's deviations (inversion: sharp vs soft) | S2 | inversion | -0.00045 mean r | -0.0001352 | 0.512 | 1 | -0.02653, 0.677 | 0.483 | **Rejected** |
| H73 | Pairs with identical prices also share last_update stamps | S2 | shared artifacts | 0.2077 Spearman across pairs | -0.001807 | 0.001 | 0.01203 | 0.2245, 0.001 | 0.005 | **Confirmed** |
| H74 | The Marathonbet-1xBet link holds on the draw price alone (granularity) | S2 | granularity | 0.9473 r (draw) | 0 | 0.001 | 0.01203 | 0.9521, 0.001 | 0.001 | **Confirmed** |

### Round 4

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H75 | Future timestamps cluster in particular events | S2 | anomalies that co-locate | 313.5 chi-square | 135.6 | 0.005 | 0.02649 | 176.8, 0.005 | 0.005 | **Rejected** |
| H76 | Quotes taken at night (00-07 UTC) deviate more from the market | S2 | regime (time of day) | 0.03691 Δ |z| | -7.949e-05 | 0.13 | 0.423 | 0.04974, 0.118 | 0.165 | **Rejected** |
| H77 | UK books price the home side shorter than EU books on the same match | S2 | distributional shift | -0.0006048 Δ home probability | 6.735e-06 | 0.912 | 1 | -0.0002795, 0.682 | 0.959 | **Rejected** |
| H78 | Late price moves line up with expected goals beyond the early price | S2,S4 | lagged / conditional | 0.3373 Pearson | 0.00246 | 0.009 | 0.04349 | 0.3376, 0.031 | 0.037 | **Confirmed** |
| H79 | Referees differ in fouls given | S4 | distributional / group | 0.1493 η² | 0.1283 | 0.274 | 0.7394 | 0.2173, 0.484 | 0.279 | **Rejected** |
| H80 | Corner counts line up with the closing odds | S4 | rank association | 0.4111 Spearman | 0.1742 | 0.001 | 0.01203 | 0.4068, 0.012 | 0.001 | **Confirmed** |
| H81 | Communities in the strong-link graph coincide with public groups | S2 | graph communities | 0.431 share of within-community pairs publicly linked | 0.09396 | 0.001 | 0.01203 | 0.4262, 0.001 | 0.001 | **Confirmed** |
| H82 | Clone books differ more far from kick-off than close to it | S2 | granularity (time) | -0.2124 Δ share of differing quotes | -0.006961 | 1 | 1 | -0.1704, 1 | 1 | **Rejected** |
| H83 | Evening kick-offs carry lower margins | S1,S2 | rank association | -0.0002052 −mean Spearman(hour, overround) | -0.0001855 | 0.505 | 1 | 0.001628, 0.469 | 0.529 | **Rejected** |
| H84 | Books lean on favourites non-linearly (mutual information beyond the linear lean) | S2 | mutual information | 0.1048 MI excess (nats) | -0.000492 | 0.001 | 0.01203 | 0.09437, 0.001 | 0.001 | **Confirmed** |

### Round 5

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H85 | Fixtures kicking off later in the week are discovered with a longer lead | S1 | linear & rank association | -0.03064 Spearman | -0.0009645 | 0.623 | 1 | -0.03915, 0.66 | 0.098 | **Rejected** |
| H86 | Kick-off hour and discovery lead are dependent (mutual information) | S1 | mutual information | 0.1118 MI (nats) | 0.03247 | 0.002 | 0.01203 | 0.1149, 0.007 | 0.001 | **Rejected** |
| H87 | Later kick-off hours produce more goals | S1,S4 | linear & rank association | 0.07106 Spearman | -0.005186 | 0.292 | 0.7735 | -0.01885, 0.53 | 0.182 | **Rejected** |
| H88 | Matches discovered earlier end in more home wins | S1,S4 | conditional dependence | 0.1458 Spearman | -0.004003 | 0.133 | 0.4303 | 0.08192, 0.316 | 0.19 | **Rejected** |
| H89 | Event-list calls one day are followed by more odds calls the next day | S3 | lead-lag | 0.2273 Spearman | -0.00469 | 0.085 | 0.2957 | 0.121, 0.306 | 0.312 | **Rejected** |
| H90 | Credit spending per day tracks the goals scored that day | S3,S4 | linear & rank association | 0.2271 Spearman | 0.008375 | 0.248 | 0.6936 | –, – | 0.226 | **Rejected** |
| H91 | Kick-off hour and margin are dependent (mutual information) | S1,S2 | mutual information | 0.03748 MI excess | -0.0003082 | 0.001 | 0.01203 | 0.03504, 0.001 | 0.001 | **Confirmed** |
| H92 | Which bookmakers quote a match depends on the competition | S1,S2 | co-occurrence / set overlap | 0.2748 mean |coverage EPL − UCL| | 0.04832 | 0.003333 | 0.01944 | 0.2716, 0.003333 | 0.003333 | **Confirmed** |
| H93 | Referees differ in home goal difference (H38 transformed to a continuous outcome) | S4 | distributional | 0.09953 η² | 0.1271 | 0.73 | 1 | 0.2142, 0.473 | 0.738 | **Rejected** |
| H94 | Betclic and Tipico share deviations in the last 24 h before kick-off (H58 at finer granularity) | S2 | granularity | 0.1379  | 0 | – | 1 | –, – | – | **Rejected** |
| H95 | Exchanges lead bookmakers on big moves only (> 1 percentage point; H15 derived) | S2 | lead-lag | 4.226 asymmetry ×1e4 | -0.06732 | 0.067 | 0.2418 | 7.092, 0.113 | 0.086 | **Rejected** |
| H96 | US-facing offshore books share deviations on ranks (H09 transformed) | S2 | rank association | 0.01957 mean Spearman within group | -0.01318 | 0.26 | 0.7167 | 0.01818, 0.38 | – | **Rejected** |
| H97 | Margins shifted across the November gap (rank test; H25 transformed) | S2 | regime (rank) | 0.03708 AUC − 0.5 | 0.0002736 | 0.16 | 0.4954 | 0.04095, 0.067 | 0.156 | **Rejected** |
| H98 | Night quotes deviate more, on a log scale (H76 transformed) | S2 | regime (log) | 0.01613 Δ log(1+|z|) | -3.05e-05 | 0.121 | 0.3959 | 0.02332, 0.109 | 0.154 | **Rejected** |

### Round 6

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H99 | The late consensus and the goal difference are dependent beyond a straight line (mutual information) | S2,S4 | mutual information | 0.04507 MI (nats) | 0.03443 | 0.265 | 0.7246 | 0.04944, 0.529 | 0.42 | **Rejected** |
| H100 | Referees differ in cards per foul (strictness beyond the number of fouls) | S4 | conditional dependence | 0.1567 η² | 0.1297 | 0.231 | 0.6584 | 0.2166, 0.465 | 0.241 | **Rejected** |
| H101 | Discovery lead time drifts through the season | S1 | lead-lag / trend | 0.3005 Spearman | 0.002061 | 0.002 | 0.01203 | 0.09618, 0.199 | 0.001 | **Rejected** |
| H102 | football-data's closing columns match the same book's last quote within a tolerance (H32 transformed) | S2,S4 | duplicates / join check | -1.838 −mean relative price gap | -1.842 | 0.3333 | 0.8556 | -1.883, 0.2917 | – | **Rejected** |
| H103 | Late price moves predict the result beyond the early price, on ranks (H35 transformed) | S2,S4 | conditional (rank) | 0.1213 Spearman | -0.08644 | 0.038 | 0.1503 | 0.07468, 0.184 | 0.109 | **Rejected** |
| H104 | Pinnacle leads Everygame at a two-snapshot lag (H50 at coarser granularity) | S2 | lead-lag | -0.2911 asymmetry ×1e4 | 0.006948 | 0.929 | 1 | -0.403, 0.931 | 0.935 | **Rejected** |
| H105 | Total shots line up with the closing odds (H36 with a different field family) | S4 | rank association | 0.5248 Spearman | 0.291 | 0.001 | 0.01203 | 0.505, 0.013 | 0.001 | **Confirmed** |
| H106 | Big-six shading in the last 24 h before kick-off (H42 at finer granularity) | S1,S2 | conditional / subgroup | -0.008958 Δ probability | -2.007e-05 | 1 | 1 | -0.005204, 1 | 1 | **Rejected** |

### Round 7

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H107 | Flutter sportsbooks cluster in the last 24 h before kick-off (H06 at finer granularity) | S2 | graph | 0.002754 Δ mean r (late window) | 0.002812 | 0.403 | 0.9758 | 0.3767, 0.011 | 0.024 | **Rejected** |
| H108 | US-facing offshore books cluster in the last 24 h (H09 at finer granularity) | S2 | graph | 0.05271 Δ mean r (late window) | -0.00553 | 0.215 | 0.6239 | 0.02144, 0.323 | 0.27 | **Rejected** |
| H109 | Betclic and Tipico share deviations on the draw price (H58 at finer granularity) | S2 | granularity | 0.07625 r (draw) | 0 | 0.209 | 0.6096 | 0.04227, 0.421 | 0.561 | **Rejected** |
| H110 | Champions League margins are higher, on ranks (H20 transformed) | S1,S2 | distributional (rank) | -0.007705 AUC − 0.5 | -0.0001861 | 0.575 | 1 | 0.003566, 0.477 | 0.429 | **Rejected** |
| H111 | Exchange spreads are wider on Champions League matches, on ranks (H27 transformed) | S1,S2 | distributional (rank) | -0.004241 AUC − 0.5 | -0.0001496 | 0.564 | 1 | -0.02304, 0.88 | 0.572 | **Rejected** |
| H112 | Quotes staler than the book's median sit further from the market (H17 with a derived binary feature) | S2 | conditional (derived) | 0.003789 Δ |z| | 0.0001334 | 0.314 | 0.8187 | 0.0002092, 0.473 | 0.23 | **Rejected** |
| H113 | Margins are higher on lopsided matches, on the log-odds gap (H21 transformed) | S2 | rank association (log-odds) | -0.05105 mean Spearman | -0.001154 | 0.965 | 1 | -0.05414, 0.927 | 0.987 | **Rejected** |

### Round 8

| id | hypothesis | sources | lens | effect | null mean | p | q (BH) | holdout (conf, p) | adj p | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| H114 | UK books price the home side shorter than EU books in the last 24 h (H77 at finer granularity) | S2 | distributional shift | 0.02987 Δ home probability | 0.0003007 | 0.055 | 0.2069 | 0.03107, 0.191 | 0.066 | **Rejected** |
| H115 | Evening kick-offs (18:00 UTC or later) carry lower margins (H83 with a derived binary) | S1,S2 | distributional (derived) | -0.0003305 Δ overround (day − evening) | 4.107e-06 | 0.626 | 1 | -0.000581, 0.699 | 0.591 | **Rejected** |
| H116 | Referees differ in fouls given, on ranks (H79 transformed) | S4 | distributional (rank) | 21.52 Kruskal H | 17.25 | 0.199 | 0.5893 | 13.86, 0.369 | 0.207 | **Rejected** |
| H117 | Discovery lead time drifts through the season within each competition (H101 stratified) | S1 | lead-lag / trend | 0.3143 mean Spearman | 0.009334 | 0.28 | 0.7521 | –, – | – | **Rejected** |
| H118 | Paddy Power and Sky Bet closing odds agree within 3% (H40 with a tolerance) | S4 | duplicates (tolerance) | 0.5214 share within 3% | 0.2786 | 0.06667 | 0.2414 | 0.5278, 0.06667 | – | **Rejected** |
| H119 | 1xBet is linked to William Hill beyond what Marathonbet explains (bridge test, H63 restated) | S2 | conditional dependence (bridge) | 0.2673 partial r | 0 | 0.001 | 0.01203 | 0.2853, 0.001 | 0.001 | **Confirmed** |
| H120 | Remaining credits predict the change in bookmakers at the next snapshot (H62 lagged) | S2,S3 | lagged (S3->S2) | 0.001375 mean Spearman | -0.003388 | 0.475 | 1 | -0.01299, 0.572 | 0.504 | **Rejected** |

## Rejected (auto; never deleted)

| id | failing test |
|---|---|
| H06 | permutation null + FDR (q = 0.091) |
| H07 | permutation null + FDR (q = 0.109) |
| H09 | permutation null + FDR (q = 0.658) |
| H15 | permutation null + FDR (q = 0.240) |
| H17 | permutation null + FDR (q = 0.753) |
| H20 | permutation null + FDR (q = 1.000) |
| H21 | permutation null + FDR (q = 1.000) |
| H24 | permutation null + FDR (q = 1.000) |
| H25 | permutation null + FDR (q = 0.452) |
| H27 | permutation null + FDR (q = 1.000) |
| H28 | permutation null + FDR (q = 1.000) |
| H29 | leakage/tautology: cost is set by the API's price list per call type: fixed by design, not a data relationship |
| H30 | leakage/tautology: the collector's own rule spends credits before kick-offs (pre-kick-off windows): the relationship is the design |
| H32 | permutation null + FDR (q = 0.164) |
| H35 | Simpson (opposite sign in strength tercile 0) |
| H36 | Simpson (opposite sign in month 09) |
| H37 | permutation null + FDR (q = 0.084) |
| H38 | permutation null + FDR (q = 1.000) |
| H39 | leakage/tautology: full-time goals include the half-time goals: the result is partly the half-time score itself |
| H40 | permutation null + FDR (q = 0.241) |
| H41 | leakage/tautology: both are the same market's price for the same match, minutes apart: a measurement of one quantity twice |
| H50 | permutation null + FDR (q = 0.580) |
| H52 | permutation null + FDR (q = 0.150) |
| H54 | permutation null + FDR (q = 0.124) |
| H55 | permutation null + FDR (q = 0.261) |
| H56 | permutation null + FDR (q = 0.987) |
| H58 | permutation null + FDR (q = 0.072) |
| H60 | permutation null + FDR (q = 1.000) |
| H62 | permutation null + FDR (q = 1.000) |
| H63 | permutation null + FDR (q = 1.000) |
| H67 | permutation null + FDR (q = 0.128) |
| H68 | permutation null + FDR (q = 1.000) |
| H69 | permutation null + FDR (q = 0.482) |
| H70 | permutation null + FDR (q = 1.000) |
| H71 | permutation null + FDR (q = 0.695) |
| H72 | permutation null + FDR (q = 1.000) |
| H75 | Simpson (opposite sign in eu) |
| H76 | permutation null + FDR (q = 0.423) |
| H77 | permutation null + FDR (q = 1.000) |
| H79 | permutation null + FDR (q = 0.739) |
| H82 | permutation null + FDR (q = 1.000) |
| H83 | permutation null + FDR (q = 1.000) |
| H85 | permutation null + FDR (q = 1.000) |
| H86 | Simpson (opposite sign in soccer_uefa_champs_league) |
| H87 | permutation null + FDR (q = 0.774) |
| H88 | permutation null + FDR (q = 0.430) |
| H89 | leakage/tautology: both call types are scheduled by the same collector loop; any dependence is the collector's design |
| H90 | permutation null + FDR (q = 0.694) |
| H93 | permutation null + FDR (q = 1.000) |
| H94 | no permutation test possible |
| H95 | permutation null + FDR (q = 0.242) |
| H96 | permutation null + FDR (q = 0.717) |
| H97 | permutation null + FDR (q = 0.495) |
| H98 | permutation null + FDR (q = 0.396) |
| H99 | permutation null + FDR (q = 0.725) |
| H100 | permutation null + FDR (q = 0.658) |
| H101 | holdout (confirmation effect 0.09617596057314959, p = 0.199) |
| H102 | permutation null + FDR (q = 0.856) |
| H103 | permutation null + FDR (q = 0.150) |
| H104 | permutation null + FDR (q = 1.000) |
| H106 | permutation null + FDR (q = 1.000) |
| H107 | permutation null + FDR (q = 0.976) |
| H108 | permutation null + FDR (q = 0.624) |
| H109 | permutation null + FDR (q = 0.610) |
| H110 | permutation null + FDR (q = 1.000) |
| H111 | permutation null + FDR (q = 1.000) |
| H112 | permutation null + FDR (q = 0.819) |
| H113 | permutation null + FDR (q = 1.000) |
| H114 | permutation null + FDR (q = 0.207) |
| H115 | permutation null + FDR (q = 1.000) |
| H116 | permutation null + FDR (q = 0.589) |
| H117 | permutation null + FDR (q = 0.752) |
| H118 | permutation null + FDR (q = 0.241) |
| H120 | permutation null + FDR (q = 1.000) |

## Confirmed findings: mechanism and novelty

- **H01** (new; effect 0.3196 Δ mean r, null mean -0.0006388, q = 0.01203, holdout 0.3343 (p = 0.001)): Books under one owner or on one platform share a trading team or pricing engine, so when they move away from the market they do it together. Mechanism: shared pricing.
- **H02** (new; effect 0.9014 r, null mean 0, q = 0.01203, holdout 0.826 (p = 0.002)): Coral and Ladbrokes are both Entain brands priced on one trading platform; they post identical prices in 45% of snapshots and the rest differ by brand-level tweaks.
- **H03** (new; effect 0.9829 r, null mean 0, q = 0.01203, holdout 0.9728 (p = 0.002)): LiveScore Bet and Virgin Bet belong to LiveScore Group and run on Kambi; 90% of their snapshots are identical.
- **H04** (new; effect 0.9585 r, null mean 0, q = 0.01203, holdout 0.9652 (p = 0.002)): Betano's UK site is a white label on BV Gaming's licence with BVGroup technology (chapter 11); 95% of snapshots identical.
- **H05** (new; effect 0.1467 Δ mean r, null mean -0.00124, q = 0.03515, holdout 0.1573 (p = 0.008)): Kambi supplies the odds of these six books; each operator applies its own margin and limits, so the shared deviation is moderate rather than total.
- **H08** (new; effect 0.7683 Δ mean r, null mean -0.002504, q = 0.01203, holdout 0.7803 (p = 0.001)): The same brand appears in both the UK and EU feeds of the data provider; it is one trading desk, so its deviations persist across feeds (the two feeds are polled at different times).
- **H10** (new; effect 0.9696 r, null mean 0, q = 0.01203, holdout 0.962 (p = 0.002)): Betsson and NordicBet are both Betsson AB brands on the group's in-house sportsbook.
- **H11** (new; effect 0.4962 Δ mean r, null mean 0.002759, q = 0.01203, holdout 0.4681 (p = 0.001)): Exchange prices are set by bettors trading with each other, without a bookmaker margin; arbitrage keeps Betfair, Smarkets and Matchbook aligned, so they share their distance from the bookmaker consensus.
- **H12** (new; effect 0.03925 Δ share, null mean -0.0003242, q = 0.01768, holdout 0.0397 (p = 0.004)): last_update is the data provider's fetch time, not the bookmaker's change time (staleness never exceeds 15 minutes). Linked books are more often fetched in the same second, which points to the provider pulling them from one upstream source (inference from the data, not documented).
- **H13** (new; effect 0.2423 Δ Jaccard, null mean -0.0001961, q = 0.01203, holdout 0.2523 (p = 0.001)): Books on one platform use the same table of allowed prices (the odds ladder), so their price vocabularies overlap far more than other pairs'.
- **H14** (new; effect 0.01676 −Δ |overround gap|, null mean -6.131e-05, q = 0.04349, holdout 0.01718 (p = 0.008)): A group sets one margin policy for its brands, so linked books charge similar overrounds.
- **H16** (new; effect 0.8913 asymmetry ×1e4, null mean -0.01191, q = 0.01203, holdout 0.9797 (p = 0.002)): Pinnacle is the low-margin, high-limit reference book; other EU-feed books follow its moves in the next snapshot. Standard 'sharp book' behaviour.
- **H18** (new; effect 628.3 chi-square, null mean 42.65, q = 0.01944, holdout 383.5 (p = 0.003333)): Timestamps later than our own collection time: concentrated in Kambi books and the exchanges, which suggests clock differences between upstream sources at the provider. Mechanism unknown beyond that.
- **H19** (new; effect 0.2532 mean Spearman(ttk, overround), null mean -0.0005041, q = 0.01203, holdout 0.2272 (p = 0.001)): Margins fall as kick-off nears: more information, more competition and more bettors in the final hours. Standard industry behaviour.
- **H22** (new; effect 0.157 excess margin share on the underdog, null mean 0.0001065, q = 0.01203, holdout 0.1354 (p = 0.001)): Against the exchange's fair price, bookmakers place 16% more of their margin on the underdog than a proportional split would: the favourite-longshot bias, where recreational bettors overpay for longshots.
- **H23** (new; effect 0.0008595 Δ draw probability, null mean -6.865e-07, q = 0.01203, holdout 0.0007316 (p = 0.003)): UK books price the draw 0.09 percentage points shorter than EU books on the same match. Statistically robust but tiny; mechanism unknown (different bettor mixes are a candidate).
- **H26** (new; effect 0.633 mean Spearman(ttk, spread), null mean -0.001027, q = 0.01203, holdout 0.6058 (p = 0.001)): Exchange liquidity grows towards kick-off, so the gap between the best back and lay price narrows.
- **H31** (new; effect 0.7347 −mean Spearman(ttk, books), null mean -0.002173, q = 0.01203, holdout 0.7009 (p = 0.001)): Many books publish a match only in the last days before kick-off, so the number of quoting books rises as kick-off nears.
- **H33** (new; effect -0.5622 −Brier, null mean -0.7702, q = 0.01203, holdout -0.5978 (p = 0.008)): Prices carry information: on the 60 Premier League matches with results, the late consensus beats shuffled outcomes, and does so within each band of favourite strength.
- **H34** (new; effect 0.5781 Spearman, null mean 0.001434, q = 0.01203, holdout 0.5519 (p = 0.001)): Expected goals measure the chance quality each side creates; the market already knew which team was stronger.
- **H42** (new; effect 0.004076 Δ probability vs Betfair Exchange, null mean 4.162e-05, q = 0.04734, holdout 0.003801 (p = 0.005)): Bookmakers price big-six teams about 0.4 percentage points shorter than the Betfair Exchange, relative to other teams, which would protect them against one-sided recreational money. Fragile: q = 0.047, and two retests (H56 against the exchanges' median, H106 in the last 24 h) were rejected.
- **H43** (new; effect 0.9996 Δ mean r, null mean -0.1956, q = 0.01768, holdout 1.003 (p = 0.002994)): PMU's deviations move with the Kambi cluster (UK Kambi books, Unibet NL/SE, LeoVegas Sweden) far more than with any other book. No public link between PMU and Kambi is in our sources: mechanism unknown, consistent with a shared odds supplier.
- **H44** (new; effect 0.9449 r, null mean 0, q = 0.01203, holdout 0.9498 (p = 0.002)): Marathonbet and 1xBet never post the same prices, yet their deviations correlate at 0.94: the same underlying probabilities with different margins and ladders. Mechanism unknown: a shared odds source, or one copying the other.
- **H45** (new; effect 0.623 Δ mean r, null mean -0.09873, q = 0.01768, holdout 0.6607 (p = 0.002994)): 1xBet's deviations follow William Hill's and 888's (evoke) in both feeds; H63 and H119 show the tie runs through 1xBet, and Marathonbet reaches evoke only via 1xBet. Mechanism unknown.
- **H46** (new; effect 0.6861 r, null mean 0, q = 0.01203, holdout 0.6389 (p = 0.002)): Codere (Italy) and MyBookie share deviations, and the link survives removing Pinnacle (H65), so it is not just two books copying the sharp book. Mechanism unknown, consistent with a common B2B supplier.
- **H47** (new; effect 0.6545 r, null mean 0, q = 0.01203, holdout 0.6381 (p = 0.002)): Everygame's deviations follow Pinnacle's (r = 0.65); no lead was detected at one or two snapshots (H50, H104 rejected), so any copying happens within one polling interval.
- **H48** (new; effect 0.6164 r, null mean 0, q = 0.01203, holdout 0.6085 (p = 0.002)): BetAnySports and BetOnline post identical prices in 71% of snapshots: a shared feed. Ownership not checked in our sources.
- **H49** (new; effect 0.8714 Δ mean r, null mean -0.1216, q = 0.01768, holdout 0.8634 (p = 0.002994)): Unibet Netherlands/Sweden and LeoVegas Sweden belong to the same cluster as the UK Kambi books, consistent with Kambi supplying Kindred and LeoVegas outside the UK too (chapter 11 lists only the UK links).
- **H51** (new; effect 0.3894 sign asymmetry, null mean -0.001714, q = 0.01203, holdout 0.3373 (p = 0.005)): Bookmakers tend to move in the direction the exchanges moved in the previous snapshot; the size of moves (H15) was too noisy to show it, the direction is not.
- **H53** (new; effect 0.8161 Δ mean r, null mean 0.004076, q = 0.01203, holdout 0.8426 (p = 0.001)): William Hill and 888 share deviations across both feeds: evoke's books are priced by one group.
- **H57** (new; effect 0.1672 r, null mean 0, q = 0.01203, holdout 0.2487 (p = 0.002)): Flutter's sportsbook follows its own exchange only weakly (r = 0.17), consistent with the exchange being one input among several for the sportsbook's traders.
- **H59** (new; effect 0.6673 r, null mean 0, q = 0.01203, holdout 0.7202 (p = 0.002)): Winamax's German and French books are one company and share deviations.
- **H61** (new; effect 0.05302 MI excess (nats), null mean -5.067e-06, q = 0.01203, holdout 0.04501 (p = 0.001)): Within each book, quotes with higher margins sit further from the market. Likely mechanism: coarser rounding at higher margins (inference, not tested).
- **H64** (refinement of H43; effect 0.5004 partial r, null mean 0, q = 0.01203, holdout 0.5433 (p = 0.001)): Refines H43: PMU's link to LeoVegas Sweden survives removing Unibet Sweden, so PMU is tied to the cluster as a whole, not to one Unibet feed.
- **H65** (refinement of H46; effect 0.6821 partial r, null mean 0, q = 0.01203, holdout 0.6338 (p = 0.001)): Refines H46: the Codere-MyBookie link survives removing Pinnacle, so it is not two books copying the same sharp book.
- **H66** (new; effect 0.2255 Δ phi, null mean 0.0003782, q = 0.01203, holdout 0.1558 (p = 0.012)): Publicly linked books drop out of the same snapshots, even against books of similar coverage: they share publishing schedules or upstream outages.
- **H73** (new; effect 0.2077 Spearman across pairs, null mean -0.001807, q = 0.01203, holdout 0.2245 (p = 0.001)): Across all pairs, the more often two books post identical prices, the more often they are fetched in the same second: identical prices come from one upstream source.
- **H74** (refinement of H44; effect 0.9473 r (draw), null mean 0, q = 0.01203, holdout 0.9521 (p = 0.001)): Refines H44: the Marathonbet-1xBet link holds on the draw price alone (r = 0.95), the price books usually set with the most discretion.
- **H78** (new; effect 0.3373 Pearson, null mean 0.00246, q = 0.04349, holdout 0.3376 (p = 0.031)): On the 60 matched matches, late price moves line up with the expected-goals difference beyond the early price: the market learns team news (line-ups, injuries) that also shapes the match.
- **H80** (new; effect 0.4111 Spearman, null mean 0.1742, q = 0.01203, holdout 0.4068 (p = 0.012)): Stronger teams win more corners; the closing odds encode team strength.
- **H81** (refinement of H01; effect 0.431 share of within-community pairs publicly linked, null mean 0.09396, q = 0.01203, holdout 0.4262 (p = 0.001)): Refines H01: communities found in the strong-link graph coincide with public groups four times more often than with shuffled labels.
- **H84** (new; effect 0.1048 MI excess (nats), null mean -0.000492, q = 0.01203, holdout 0.09437 (p = 0.001)): Books lean on favourites non-linearly: after removing each book's straight-line lean, its deviation still depends on the consensus probability, strongest at the extremes (the curvature of the favourite-longshot bias).
- **H91** (new; effect 0.03748 MI excess, null mean -0.0003082, q = 0.01203, holdout 0.03504 (p = 0.001)): Within each book and competition, the margin depends on the kick-off hour in a non-linear way (no straight-line trend, H83 and H115 rejected). Mechanism unknown; TV slots and liquidity are candidates.
- **H92** (new; effect 0.2748 mean |coverage EPL − UCL|, null mean 0.04832, q = 0.01944, holdout 0.2716 (p = 0.003333)): Which bookmakers quote a match depends on the competition, even within weeks that have both: some books carry only Premier League or only Champions League markets.
- **H105** (new; effect 0.5248 Spearman, null mean 0.291, q = 0.01203, holdout 0.505 (p = 0.013)): Stronger teams take more shots; the closing odds encode team strength (the shots-on-target version, H36, failed the September stratum).
- **H119** (refinement of H45; effect 0.2673 partial r, null mean 0, q = 0.01203, holdout 0.2853 (p = 0.001)): Refines H45: 1xBet's tie to William Hill survives removing Marathonbet (partial r = 0.27), while Marathonbet's tie to William Hill vanishes once 1xBet is removed (H63): 1xBet is the bridge.

## Stopping criteria (auto)

- Round 1: 42 hypotheses, new surviving candidates: 21 ['H01', 'H02', 'H03', 'H04', 'H05', 'H08', 'H10', 'H11', 'H12', 'H13', 'H14', 'H16', 'H18', 'H19', 'H22', 'H23', 'H26', 'H31', 'H33', 'H34', 'H42']
- Round 2: 18 hypotheses, new surviving candidates: 11 ['H43', 'H44', 'H45', 'H46', 'H47', 'H48', 'H49', 'H51', 'H53', 'H57', 'H59']
- Round 3: 14 hypotheses, new surviving candidates: 3 ['H61', 'H66', 'H73']
- Round 4: 10 hypotheses, new surviving candidates: 3 ['H78', 'H80', 'H84']
- Round 5: 14 hypotheses, new surviving candidates: 2 ['H91', 'H92']
- Round 6: 8 hypotheses, new surviving candidates: 1 ['H105']
- Round 7: 7 hypotheses, new surviving candidates: 0 
- Round 8: 7 hypotheses, new surviving candidates: 0 
- [x] Two consecutive rounds (7, 8) with zero new surviving candidates
- [x] 120 hypotheses, all resolved
- [x] Every Confirmed finding has effect, null, q, holdout and a mechanism paragraph
<!-- /AUTO:HYPOTHESES -->
