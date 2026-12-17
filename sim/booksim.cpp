// booksim.cpp: battle-testing a portfolio of 1X2 books that mixes balanced and unbalanced books.
// Build:  clang++ -std=c++17 -O3 -march=native -pthread booksim.cpp -o booksim
// Run:    ./booksim matches.csv results.csv
//
// Every book is one real match (resampled from matches.csv), priced at the EARLY consensus p_e with a
// proportional margin m: o_i = 1 / (p_e,i (1+m)). Each book takes handle S.
//   balanced book   : stakes S * p_e,i                     -> payout S/(1+m) whatever happens (riskless)
//   unbalanced book : stakes S * ((1-lam) p_e,i + lam [i==k])
//       regime 0 "random"   : k uniform over the 3 outcomes, results drawn from p_e (the price is right)
//       regime 1 "informed" : k = outcome whose probability rose most by the late snapshot,
//                             results drawn from the LATE consensus p_l (the money knew something)
// A season is N books in sequence; a share beta of them is balanced. Ruin at capital K = running P&L <= -K.
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

struct Match { std::array<double, 3> pe, pl; };
static const double M = 0.06, S = 900.0;
static const std::vector<double> CAPS = {10e3, 30e3, 100e3, 300e3, 1e6};

struct Cell { int regime; double lam, beta; long N, seasons; };
struct Out {
  double ev_book = 0, mean = 0, ploss = 0, p01 = 0, p05 = 0;
  std::vector<double> ruin;
};

// precomputed per match: result of the book for each outcome, and cumulative truth probabilities
struct Pre { std::array<double, 3> cum; std::array<std::array<double, 3>, 4> res; int nvar; double ev; };

static std::vector<Pre> precompute(const std::vector<Match>& ms, int regime, double lam, bool balanced) {
  std::vector<Pre> P(ms.size());
  for (size_t j = 0; j < ms.size(); ++j) {
    const auto& m = ms[j];
    const auto& truth = regime == 0 ? m.pe : m.pl;
    Pre p{};
    p.cum = {truth[0], truth[0] + truth[1], 1.0};
    std::array<double, 3> o;
    for (int i = 0; i < 3; ++i) o[i] = 1.0 / (m.pe[i] * (1 + M));
    std::vector<int> ks;
    if (balanced) ks = {-1};
    else if (regime == 0) ks = {0, 1, 2};
    else {
      int k = 0; double best = -9;
      for (int i = 0; i < 3; ++i) if (m.pl[i] - m.pe[i] > best) { best = m.pl[i] - m.pe[i]; k = i; }
      ks = {k};
    }
    p.nvar = (int)ks.size(); p.ev = 0;
    for (int v = 0; v < p.nvar; ++v) {
      for (int i = 0; i < 3; ++i) {
        double w = balanced ? m.pe[i] : (1 - lam) * m.pe[i] + lam * (i == ks[v] ? 1.0 : 0.0);
        p.res[v][i] = S - S * w * o[i];                      // book's result if outcome i happens
      }
      for (int i = 0; i < 3; ++i) p.ev += truth[i] * p.res[v][i] / p.nvar;
    }
    P[j] = p;
  }
  return P;
}

static Out run(const std::vector<Match>& ms, const Cell& c, uint64_t seed) {
  auto B = precompute(ms, c.regime, c.lam, true), U = precompute(ms, c.regime, c.lam, false);
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> u(0.0, 1.0);
  std::uniform_int_distribution<size_t> pick(0, ms.size() - 1);
  std::vector<double> tot(c.seasons);
  std::vector<long> ruined(CAPS.size(), 0);
  double evsum = 0;
  for (size_t j = 0; j < ms.size(); ++j) evsum += c.beta * B[j].ev + (1 - c.beta) * U[j].ev;
  for (long s = 0; s < c.seasons; ++s) {
    double x = 0, lo = 0;
    for (long n = 0; n < c.N; ++n) {
      const Pre& p = (u(rng) < c.beta ? B : U)[pick(rng)];
      int v = p.nvar == 1 ? 0 : (int)(u(rng) * p.nvar);
      double r = u(rng);
      int i = r < p.cum[0] ? 0 : (r < p.cum[1] ? 1 : 2);
      x += p.res[v][i];
      if (x < lo) lo = x;
    }
    tot[s] = x;
    for (size_t k = 0; k < CAPS.size(); ++k) if (lo <= -CAPS[k]) ++ruined[k];
  }
  Out o;
  o.ev_book = evsum / ms.size();
  std::sort(tot.begin(), tot.end());
  double sum = 0; long neg = 0;
  for (double t : tot) { sum += t; neg += t < 0; }
  o.mean = sum / c.seasons; o.ploss = (double)neg / c.seasons;
  o.p01 = tot[(size_t)(0.01 * c.seasons)]; o.p05 = tot[(size_t)(0.05 * c.seasons)];
  for (long r : ruined) o.ruin.push_back((double)r / c.seasons);
  return o;
}

int main(int argc, char** argv) {
  if (argc < 3) { std::fprintf(stderr, "usage: booksim matches.csv results.csv\n"); return 2; }
  std::vector<Match> ms;
  std::ifstream in(argv[1]); std::string line; std::getline(in, line);
  while (std::getline(in, line)) {
    std::stringstream ss(line); std::string f; std::vector<std::string> v;
    while (std::getline(ss, f, ',')) v.push_back(f);
    if (v.size() < 7) continue;
    Match m;
    for (int i = 0; i < 3; ++i) { m.pe[i] = std::stod(v[1 + i]); m.pl[i] = std::stod(v[4 + i]); }
    ms.push_back(m);
  }
  std::vector<Cell> cells;
  for (int regime : {0, 1})
    for (double lam : {0.25, 0.5, 0.75, 1.0})
      for (int b = 0; b <= 10; ++b)
        for (long N : {380L, 3800L, 38000L})
          cells.push_back({regime, lam, b / 10.0, N, std::max(2000L, 1000000L / N + 1)});
  std::vector<Out> outs(cells.size());
  std::atomic<size_t> next{0};
  unsigned nt = std::max(1u, std::thread::hardware_concurrency());
  std::vector<std::thread> th;
  for (unsigned t = 0; t < nt; ++t)
    th.emplace_back([&] {
      for (size_t i; (i = next++) < cells.size();) outs[i] = run(ms, cells[i], 0x9E3779B97F4A7C15ULL * (i + 1));
    });
  for (auto& t : th) t.join();
  std::FILE* f = std::fopen(argv[2], "w");
  std::fprintf(f, "regime,lam,beta,N,seasons,books,ev_book,mean,ploss,p01,p05");
  for (double k : CAPS) std::fprintf(f, ",ruin_%.0f", k);
  std::fprintf(f, "\n");
  double books = 0;
  for (size_t i = 0; i < cells.size(); ++i) {
    const auto& c = cells[i]; const auto& o = outs[i];
    books += (double)c.N * c.seasons;
    std::fprintf(f, "%s,%.2f,%.1f,%ld,%ld,%ld,%.4f,%.2f,%.5f,%.2f,%.2f", c.regime ? "informed" : "random", c.lam, c.beta,
                 c.N, c.seasons, c.N * c.seasons, o.ev_book, o.mean, o.ploss, o.p01, o.p05);
    for (double r : o.ruin) std::fprintf(f, ",%.5f", r);
    std::fprintf(f, "\n");
  }
  std::fclose(f);
  std::fprintf(stderr, "%zu cells, %.3g books simulated, %u threads, %zu matches\n", cells.size(), books, nt, ms.size());
}
