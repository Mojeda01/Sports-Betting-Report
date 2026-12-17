// chaos.cpp: how often does a bookmaker have a blowout matchday?
// Build:  clang++ -std=c++17 -O3 -march=native -pthread chaos.cpp -o chaos
// Run:    ./chaos matchdays.csv chaos.csv curves.csv
//
// A matchday is one of the real matchdays (all matches kicking off that UTC day), drawn at random. Each match is a
// book priced at its late consensus p with a 6% proportional margin and GBP 900 of stakes, spread as
// (1-lam) p + lam [favourite]  (lam = 0: balanced, lam = 1: all money on the favourite) or equally (lam = -1).
// Truth: p, optionally shocked (draw +d, favourite -d, or favourite +d for the favourite-heavy book, mass moved proportionally to the others), and correlated within
// a matchday by a one-factor Gaussian copula: Z = sqrt(rho) F + sqrt(1-rho) e, u = Phi(Z), outcome by u against the
// cumulative (favourite, draw, underdog). rho > 0 keeps each match's probabilities but makes upsets arrive together.
// Thresholds: A = 10% of GBP 30k capital; B = 5 x average weekly profit (from the data's calendar).
// Far tail: generalized Pareto (probability-weighted moments) fitted to losses above the 99.9% quantile.
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

static const double MARGIN = 0.06, S = 900.0, CAPITAL = 30000.0;
struct MatchP { std::array<double, 3> p; };              // favourite, draw, underdog
struct Scen { std::string name; double lam, ddraw, dfav, rho; long days; double cap = 0; };   // cap: max payout per bet (0 = none)
struct Res { double ev = 0, pA = 0, pB = 0, q999 = 0, xi = 0, sigma = 0, u = 0, pu = 0; std::vector<double> curve; };
static std::vector<std::vector<MatchP>> MD;
static double A_THR, B_THR;
static const std::vector<double> GRID = {1000, 2000, 3000, 4000, 5000, 6000, 8000, 10000, 12000, 15000, 20000, 25000, 30000};

static double Phi(double x) { return 0.5 * std::erfc(-x / std::sqrt(2.0)); }

static Res run(const Scen& s, uint64_t seed) {
  // per matchday, per match: book result for each outcome, and shocked truth cumulative
  struct Pre { std::array<double, 3> res, cum; };
  std::vector<std::vector<Pre>> P(MD.size());
  double ev = 0;
  for (size_t d = 0; d < MD.size(); ++d)
    for (auto& m : MD[d]) {
      Pre x{};
      std::array<double, 3> t = m.p;
      if (s.ddraw > 0) { double r = 1 - t[1]; t[0] -= s.ddraw * t[0] / r; t[2] -= s.ddraw * t[2] / r; t[1] += s.ddraw; }
      if (s.dfav != 0) { double r = 1 - t[0]; t[1] += s.dfav * t[1] / r; t[2] += s.dfav * t[2] / r; t[0] -= s.dfav; }
      x.cum = {t[0], t[0] + t[1], 1.0};
      std::array<double, 3> st, od;
      double tot = 0;
      for (int i = 0; i < 3; ++i) {
        double w = s.lam < 0 ? 1.0 / 3 : (1 - s.lam) * m.p[i] + s.lam * (i == 0);
        od[i] = 1.0 / (m.p[i] * (1 + MARGIN));
        st[i] = S * w;
        if (s.cap > 0) st[i] = std::min(st[i], s.cap / od[i]);   // stake refused above the payout cap
        tot += st[i];
      }
      for (int i = 0; i < 3; ++i) x.res[i] = tot - st[i] * od[i];
      for (int i = 0; i < 3; ++i) ev += t[i] * x.res[i] / MD.size();
      P[d].push_back(x);
    }
  std::mt19937_64 rng(seed);
  std::uniform_int_distribution<size_t> pick(0, MD.size() - 1);
  std::normal_distribution<double> N01(0, 1);
  const double a = std::sqrt(s.rho), b = std::sqrt(1 - s.rho);
  auto day = [&]() {
    const auto& v = P[pick(rng)];
    double F = N01(rng), x = 0;
    for (const auto& m : v) {
      double u = Phi(a * F + b * N01(rng));
      x += m.res[u < m.cum[0] ? 0 : (u < m.cum[1] ? 1 : 2)];
    }
    return -x;                                                   // loss (positive = book lost money)
  };
  // pilot for the tail threshold
  std::vector<double> pilot(2000000);
  for (auto& x : pilot) x = day();
  std::sort(pilot.begin(), pilot.end());
  Res r; r.ev = ev; r.u = pilot[(size_t)(0.999 * pilot.size())];
  std::vector<long> cnt(GRID.size(), 0);
  long nA = 0, nB = 0, nu = 0;
  std::vector<double> exc;
  for (long i = 0; i < s.days; ++i) {
    double L = day();
    nA += L > A_THR; nB += L > B_THR;
    for (size_t g = 0; g < GRID.size(); ++g) cnt[g] += L > GRID[g];
    if (L > r.u) { ++nu; if (exc.size() < 4000000) exc.push_back(L - r.u); }
  }
  r.pA = (double)nA / s.days; r.pB = (double)nB / s.days; r.pu = (double)nu / s.days;
  for (long c : cnt) r.curve.push_back((double)c / s.days);
  // GPD by probability-weighted moments (Hosking & Wallis 1987)
  if (exc.size() > 100) {
    std::sort(exc.begin(), exc.end());
    double n = exc.size(), b0 = 0, b1 = 0;
    for (size_t j = 0; j < exc.size(); ++j) { b0 += exc[j]; b1 += exc[j] * (n - 1 - j) / (n - 1); }
    b0 /= n; b1 /= n;                                            // b1 = E[X (1-F(X))]
    double k = b0 / (b0 - 2 * b1) - 2;                           // Hosking's k = -xi
    r.xi = -k; r.sigma = 2 * b0 * b1 / (b0 - 2 * b1);
  }
  return r;
}

int main(int argc, char** argv) {
  if (argc < 4) { std::fprintf(stderr, "usage: chaos matchdays.csv chaos.csv curves.csv\n"); return 2; }
  std::ifstream in(argv[1]); std::string line; std::getline(in, line);
  std::map<std::string, std::vector<MatchP>> byday;
  while (std::getline(in, line)) {
    std::stringstream ss(line); std::string f; std::vector<std::string> v;
    while (std::getline(ss, f, ',')) v.push_back(f);
    if (v.size() < 4) continue;
    byday[v[0]].push_back({{std::stod(v[1]), std::stod(v[2]), std::stod(v[3])}});
  }
  for (auto& kv : byday) MD.push_back(kv.second);
  double matches = 0; for (auto& d : MD) matches += d.size();
  // calendar: matchdays over the data window (52 days)
  const double window_days = 52.0, md_per_week = MD.size() / window_days * 7;
  double ev_match = S * MARGIN / (1 + MARGIN);
  A_THR = 0.10 * CAPITAL;
  B_THR = 5 * ev_match * matches / MD.size() * md_per_week;
  const long DAYS = 50000000;
  std::vector<Scen> sc;
  for (double lam : {-1.0, 0.5}) {
    std::string st = lam < 0 ? "equal" : "fan";
    sc.push_back({st + "|base", lam, 0, 0, 0, DAYS});
    for (double d : {0.04, 0.075, 0.12}) sc.push_back({st + "|draw" + std::to_string(d).substr(0, 5), lam, d, 0, 0, DAYS});
    for (double d : {0.04, 0.075, 0.12}) {
      if (lam < 0) sc.push_back({st + "|fav" + std::to_string(d).substr(0, 5), lam, 0, d, 0, DAYS});
      else sc.push_back({st + "|chalk" + std::to_string(d).substr(0, 5), lam, 0, -d, 0, DAYS});
    }
    for (double r : {0.05, 0.1, 0.2, 0.3}) sc.push_back({st + "|rho" + std::to_string(r).substr(0, 4), lam, 0, 0, r, DAYS});
  }
  for (double r : {0.0, 0.05, 0.1, 0.15, 0.2, 0.3})
    for (double lam : {0.0, 0.25, 0.5, 0.75, 1.0})
      sc.push_back({"heat|" + std::to_string(lam).substr(0, 4) + "|" + std::to_string(r).substr(0, 4), lam, 0, 0, r, DAYS / 5});
  for (double lam : {-1.0, 0.5})
    for (double r : {0.0, 0.2})
      for (double cap : {5000.0, 2000.0, 1000.0, 500.0})
        sc.push_back({"cap|" + std::string(lam < 0 ? "equal" : "fan") + "|" + std::to_string(r).substr(0, 3) + "|" +
                      std::to_string((int)cap), lam, 0, 0, r, DAYS / 2, cap});
  std::vector<Res> out(sc.size());
  std::atomic<size_t> next{0};
  std::vector<std::thread> th;
  unsigned nt = std::max(1u, std::thread::hardware_concurrency());
  for (unsigned t = 0; t < nt; ++t)
    th.emplace_back([&] { for (size_t i; (i = next++) < sc.size();) out[i] = run(sc[i], 0xC0FFEEULL * (i + 7)); });
  for (auto& t : th) t.join();
  std::FILE* f = std::fopen(argv[2], "w");
  std::fprintf(f, "name,lam,ddraw,dfav,rho,days,ev_matchday,pA,pB,u999,pu,xi,sigma\n");
  std::FILE* g = std::fopen(argv[3], "w");
  std::fprintf(g, "name"); for (double x : GRID) std::fprintf(g, ",%.0f", x); std::fprintf(g, "\n");
  double total = 0;
  for (size_t i = 0; i < sc.size(); ++i) {
    const auto& s = sc[i]; const auto& r = out[i]; total += s.days;
    std::fprintf(f, "%s,%.2f,%.3f,%.3f,%.2f,%ld,%.3f,%.3e,%.3e,%.2f,%.3e,%.4f,%.2f\n", s.name.c_str(), s.lam, s.ddraw, s.dfav,
                 s.rho, s.days, r.ev, r.pA, r.pB, r.u, r.pu, r.xi, r.sigma);
    std::fprintf(g, "%s", s.name.c_str()); for (double c : r.curve) std::fprintf(g, ",%.3e", c); std::fprintf(g, "\n");
  }
  std::fclose(f); std::fclose(g);
  std::fprintf(stderr, "%zu matchdays (%.0f matches), A=%.0f B=%.0f, %zu scenarios, %.3g simulated matchdays, %u threads\n",
               MD.size(), matches, A_THR, B_THR, sc.size(), total, nt);
}
