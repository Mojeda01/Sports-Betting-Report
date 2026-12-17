// Flow: a self-running film of the book simulator (booksim.cpp) and the chaos simulator (chaos.cpp).
// Same rules as the C++: 6% proportional margin, GBP 900 of stakes per book, real matches (early consensus p_e) and
// real matchdays (late consensus), one-factor Gaussian copula for the chaos scene. Nothing to click: it loops.
"use strict";
const M = 0.06, S = 900, K = 30000, A_THR = 0.10 * K;
const cv = document.getElementById("c"), g = cv.getContext("2d");
let W, H, DPR;
function resize() {
  DPR = Math.min(2, window.devicePixelRatio || 1);
  W = innerWidth; H = innerHeight; cv.width = W * DPR; cv.height = H * DPR; g.setTransform(DPR, 0, 0, DPR, 0, 0);
  g.fillStyle = "#020309"; g.fillRect(0, 0, W, H);
  if (scene && scene.layout) scene.layout();
}

// ------------------------------------------------------------------ colour sprites (pre-rendered glows)
const COL = { stake: [60, 200, 255], pay: [255, 178, 74], keep: [233, 241, 255], loss: [163, 92, 255], dim: [70, 90, 130] };
const SPR = {};
for (const [k, c] of Object.entries(COL)) {
  const s = document.createElement("canvas"); s.width = s.height = 64; const x = s.getContext("2d");
  const gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, `rgba(255,255,255,1)`); gr.addColorStop(0.12, `rgba(${c},0.95)`);
  gr.addColorStop(0.4, `rgba(${c},0.25)`); gr.addColorStop(1, `rgba(${c},0)`);
  x.fillStyle = gr; x.fillRect(0, 0, 64, 64); SPR[k] = s;
}
const rgba = (k, a) => `rgba(${COL[k]},${a})`;
function glow(k, x, y, r, a = 1) { g.globalAlpha = a; g.drawImage(SPR[k], x - r, y - r, 2 * r, 2 * r); g.globalAlpha = 1; }

// ------------------------------------------------------------------ maths
const rnd = Math.random;
function normal() { let u = 0; while (!u) u = rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd()); }
function Phi(x) {                                   // standard normal cdf (Abramowitz-Stegun 7.1.26 on erf)
  const z = Math.abs(x) / Math.SQRT2, t = 1 / (1 + 0.3275911 * z);
  const e = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-z * z);
  return 0.5 * (1 + (x < 0 ? -e : e));
}
const pick3 = (p, u = rnd()) => (u < p[0] ? 0 : u < p[0] + p[1] ? 1 : 2);
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const fmt = x => (x < 0 ? "−£" : "£") + Math.abs(Math.round(x)).toLocaleString("en-GB");
const pct = x => (100 * x).toFixed(x < 0.1 ? 2 : 1) + "%";

// ------------------------------------------------------------------ particles: curved flights with a trail
const P = [];
function fly(kind, x0, y0, x1, y1, dur, size, cb, bend = 0.35, delay = 0) {
  if (P.length > 9000) return;
  const mx = (x0 + x1) / 2, my = (y0 + y1) / 2, dx = x1 - x0, dy = y1 - y0;
  const b = (rnd() - 0.5) * 2 * bend;
  P.push({ k: kind, x0, y0, x1, y1, cx: mx - dy * b, cy: my + dx * b, t: -delay / dur, d: dur, s: size, cb, px: x0, py: y0 });
}
function stepParticles(dt) {
  g.globalCompositeOperation = "lighter";
  for (let i = P.length - 1; i >= 0; --i) {
    const p = P[i]; p.t += dt / p.d; if (p.t < 0) continue;
    const t = ease(Math.min(1, p.t)), u = 1 - t;
    const x = u * u * p.x0 + 2 * u * t * p.cx + t * t * p.x1, y = u * u * p.y0 + 2 * u * t * p.cy + t * t * p.y1;
    g.strokeStyle = rgba(p.k, 0.35); g.lineWidth = p.s * 0.35;
    g.beginPath(); g.moveTo(p.px, p.py); g.lineTo(x, y); g.stroke();
    glow(p.k, x, y, p.s * 2.4, 0.9);
    p.px = x; p.py = y;
    if (p.t >= 1) { P.splice(i, 1); if (p.cb) p.cb(); }
  }
  g.globalCompositeOperation = "source-over";
}
const edgePoint = () => { const a = rnd() * Math.PI * 2, r = Math.hypot(W, H) * 0.62; return [W / 2 + Math.cos(a) * r, H / 2 + Math.sin(a) * r]; };

// ------------------------------------------------------------------ a book: three arcs (fav, draw, dog) around a vault
const MATCHES = D.matches.slice().sort(() => rnd() - 0.5);
class Book {
  constructor(lam, balanced) { this.lam = lam; this.bal = balanced; this.pnl = 0; this.hist = [0]; this.fill = [0, 0, 0];
    this.flash = [0, 0, 0]; this.dead = false; this.lo = 0; this.shock = 0; }
  load(m) {
    const p = m[0]; this.p = p; this.o = p.map(q => 1 / (q * (1 + M)));
    const k = Math.floor(rnd() * 3);
    this.w = this.bal ? p.slice() : p.map((q, i) => (1 - this.lam) * q + this.lam * (i === k ? 1 : 0));
    this.st = this.w.map(w => S * w); this.res = this.st.map((s, i) => S - s * this.o[i]);
    this.fill = [0, 0, 0];
  }
  settle() {                                           // results follow the early consensus ("the price is right")
    const i = pick3(this.p); this.last = i;
    this.pnl += this.res[i]; this.hist.push(this.pnl); this.lo = Math.min(this.lo, this.pnl);
    if (this.pnl <= -K) this.dead = true;
    this.flash[i] = 1; if (this.res[i] < 0) this.shock = 1;
    return i;
  }
  arc(i) { let a = -Math.PI / 2; for (let j = 0; j < i; ++j) a += this.p[j] * 2 * Math.PI; return [a, a + this.p[i] * 2 * Math.PI]; }
  point(i, R, jit = 0.8) { const [a0, a1] = this.arc(i); const a = a0 + (0.5 + (rnd() - 0.5) * jit) * (a1 - a0);
    return [this.x + Math.cos(a) * R, this.y + Math.sin(a) * R]; }
  draw(R, dt, label) {
    const x = this.x, y = this.y;
    g.globalCompositeOperation = "lighter";
    const life = this.dead ? 0.18 : 1;
    // vault: radius follows capital (K + P&L), loss tint when below start
    const cap = Math.max(0, K + this.pnl) / K, rv = R * 0.42 * Math.sqrt(Math.min(2.2, cap));
    if (!this.dead) {
      glow(this.pnl >= 0 ? "keep" : "loss", x, y, rv * 1.5, 0.35 + 0.12 * Math.sin(perfNow * 2 + x));
      glow("keep", x, y, rv * 0.9, 0.5);
    } else glow("dim", x, y, R * 0.5, 0.5);
    if (this.shock > 0) { g.strokeStyle = rgba("loss", this.shock * 0.8); g.lineWidth = 1.2;
      g.beginPath(); g.arc(x, y, R * (1.05 + (1 - this.shock) * 0.9), 0, 7); g.stroke(); this.shock = Math.max(0, this.shock - dt * 1.4); }
    // three arcs, brightness = stakes taken; flash = result
    for (let i = 0; i < 3 && this.p; ++i) {
      const [a0, a1] = this.arc(i), gap = 0.05;
      const f = Math.min(1, this.fill[i]), fl = this.flash[i];
      g.lineCap = "round";
      g.strokeStyle = this.dead ? rgba("dim", 0.35) : `rgba(${COL.stake},${0.12 + 0.55 * f})`;
      g.lineWidth = Math.max(1, R * (0.05 + 0.10 * f)); g.beginPath(); g.arc(x, y, R, a0 + gap, a1 - gap); g.stroke();
      if (fl > 0) { g.strokeStyle = rgba("pay", fl); g.lineWidth = R * 0.16 * fl;
        g.beginPath(); g.arc(x, y, R, a0 + gap, a1 - gap); g.stroke(); this.flash[i] = Math.max(0, fl - dt * 1.2); }
    }
    g.globalCompositeOperation = "source-over";
    if (label) { g.fillStyle = "rgba(160,190,225,.75)"; g.font = "300 12px Menlo,monospace"; g.textAlign = "center";
      for (let i = 0; i < 3 && this.p; ++i) { const [a0, a1] = this.arc(i), a = (a0 + a1) / 2;
        g.fillText(["FAV", "DRAW", "DOG"][i] + "  " + this.o[i].toFixed(2), x + Math.cos(a) * R * 1.28, y + Math.sin(a) * R * 1.28 + 4); } }
  }
}

// ------------------------------------------------------------------ scene 1: balance
function SceneBalance() {
  const L = new Book(0, true), Rb = new Book(0.75, false);
  let R, t = 0, phase = -1, mi = 0;
  const books = [[L, "BALANCED BOOK", "stakes in proportion to its own prices"], [Rb, "UNBALANCED BOOK", "λ = 0.75: most money on one outcome"]];
  return {
    dur: 40, n: "01 / BALANCE", title: "Where the money goes",
    text: "Each glowing stream is a stake. Each book is one real match, priced with a 6% margin. On the left the stakes follow " +
      "the book's own prices, so every result pays out the same and the margin stays. On the right three quarters of the money " +
      "leans on one side: on average the book earns the same, but each result swings the vault.",
    layout() { R = Math.min(W, H) * 0.15; L.x = W * 0.32; Rb.x = W * 0.68; L.y = Rb.y = H * 0.54; },
    update(dt) {
      t += dt; const cyc = 4.2, k = Math.floor(t / cyc), u = t - k * cyc;
      if (k !== phase) { phase = k; const m = MATCHES[mi++ % MATCHES.length]; for (const [b] of books) b.load(m); this.spawned = 0; this.settled = false; }
      // inflow during the first 2 s: 120 stakes per book, split by the book's stake weights
      const want = Math.min(120, Math.floor(u / 2 * 120));
      while (this.spawned < want) {
        this.spawned++;
        for (const [b] of books) {
          const i = pick3(b.w), [ex, ey] = edgePoint(), [tx, ty] = b.point(i, R);
          fly("stake", ex, ey, tx, ty, 1.1 + rnd() * 0.5, 1.6, () => { b.fill[i] += 1 / (120 * b.w[i]); });
        }
      }
      if (u > 2.8 && !this.settled) {
        this.settled = true;
        for (const [b] of books) {
          const i = b.settle(), payout = b.st[i] * b.o[i];
          const np = Math.round(120 * payout / S);
          for (let j = 0; j < np; ++j) { const [sx, sy] = b.point(i, R, 0.9), [ex, ey] = edgePoint();
            fly("pay", sx, sy, ex, ey, 1.3 + rnd() * 0.6, 1.8, null, 0.35, j * 0.006); }
          for (let s = 0; s < 3; ++s) if (s !== i) {                 // losing stakes fall into the vault
            const nk = Math.round(40 * b.w[s]);
            for (let j = 0; j < nk; ++j) { const [sx, sy] = b.point(s, R); fly("keep", sx, sy, b.x + (rnd() - 0.5) * 8, b.y + (rnd() - 0.5) * 8, 0.9 + rnd() * 0.4, 1.3, null, 0.15); }
          }
          if (payout > S) { const nl = Math.round(30 * (payout - S) / S);   // the vault itself pays the excess
            for (let j = 0; j < nl; ++j) { const [tx, ty] = b.point(i, R); fly("loss", b.x, b.y, tx, ty, 0.8, 1.6, null, 0.1); } }
        }
      }
    },
    draw(dt) {
      for (const [b, a, s] of books) {
        b.draw(R, dt, true);
        g.textAlign = "center"; g.fillStyle = "rgba(220,235,255,.9)"; g.font = "200 15px 'Avenir Next',sans-serif";
        g.fillText(a, b.x, b.y + R * 1.75); g.fillStyle = "rgba(130,155,190,.8)"; g.font = "300 11px Menlo,monospace";
        g.fillText(s, b.x, b.y + R * 1.75 + 20);
        // running P&L trace
        const h = b.hist, w = R * 2.2, x0 = b.x - w / 2, y0 = b.y + R * 2.45, n = Math.max(12, h.length);
        const sc = 1 / Math.max(2000, ...h.map(Math.abs));
        g.strokeStyle = "rgba(120,150,190,.25)"; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + w, y0); g.stroke();
        g.globalCompositeOperation = "lighter"; g.strokeStyle = rgba(b.bal ? "keep" : "stake", 0.8); g.lineWidth = 1.4; g.beginPath();
        h.forEach((v, j) => { const px = x0 + w * j / (n - 1), py = y0 - v * sc * R * 0.55; j ? g.lineTo(px, py) : g.moveTo(px, py); });
        g.stroke(); g.globalCompositeOperation = "source-over";
        g.fillStyle = "rgba(200,220,245,.85)"; g.font = "300 12px Menlo,monospace"; g.fillText("P&L " + fmt(b.pnl), b.x, y0 + 34);
      }
    },
    stats() { return [["balanced book", fmt(L.pnl)], ["unbalanced book", fmt(Rb.pnl)], ["books so far", phase + 1]]; },
  };
}

// ------------------------------------------------------------------ scene 2: the multiverse
function SceneMultiverse() {
  const cols = 12, rows = 8, N = 380, U = cols * rows, B = [];
  for (let i = 0; i < U; ++i) B.push(new Book(0.75, false));
  let r, t = 0, done = 0, carry = 0;
  return {
    dur: 46, n: "02 / MULTIVERSE", title: "The same bookmaker, " + U + " times",
    text: "Every universe runs the same season: 380 unbalanced books (λ = 0.75) on the same real matches. Only the results " +
      "differ. A universe whose running loss reaches its £30,000 capital is ruined and goes dark. The C++ simulator ran a million " +
      "of these seasons.",
    layout() {
      const x0 = W * 0.08, x1 = W * 0.92, y0 = H * 0.40, y1 = H * 0.76, sx = (x1 - x0) / cols, sy = (y1 - y0) / rows;
      r = Math.min(sx, sy) * 0.33;
      B.forEach((b, i) => { b.x = x0 + sx * (i % cols + 0.5) + ((Math.floor(i / cols) % 2) ? sx * 0.25 : -sx * 0.25); b.y = y0 + sy * (Math.floor(i / cols) + 0.5); });
    },
    update(dt) {
      t += dt; if (done >= N) return;
      carry += dt * (1.2 + 0.46 * t); let steps = Math.floor(carry); carry -= steps;
      while (steps-- > 0 && done < N) {
        const m = MATCHES[done % MATCHES.length], show = steps === 0;
        for (const b of B) {
          if (b.dead) continue; b.load(m); const i = b.settle();
          if (show) {
            for (let s = 0; s < 3; ++s) { const n = Math.round(4 * b.w[s]); for (let j = 0; j < n; ++j) {
              const a = rnd() * 7, d = r * 3.2; const [tx, ty] = b.point(s, r);
              fly("stake", b.x + Math.cos(a) * d, b.y + Math.sin(a) * d, tx, ty, 0.5, 1.1); } }
            const np = Math.round(3 * b.st[i] * b.o[i] / S);
            for (let j = 0; j < np; ++j) { const [sx, sy] = b.point(i, r), a = rnd() * 7;
              fly("pay", sx, sy, b.x + Math.cos(a) * r * 3.5, b.y + Math.sin(a) * r * 3.5, 0.7, 1.2); }
            b.fill = b.w.map(w => w * 1.6);
          }
          if (b.dead) for (let j = 0; j < 40; ++j) { const a = rnd() * 7; fly("loss", b.x, b.y, b.x + Math.cos(a) * r * 4, b.y + Math.sin(a) * r * 4, 1.4, 1.6, null, 0.6); }
        }
        done++;
      }
    },
    draw(dt) {
      for (const b of B) { b.draw(r, dt, false); b.fill = b.fill.map(f => f * (1 - dt * 2)); }
      // every universe's path, in one band
      const x0 = W * 0.3, w = W * 0.62, y0 = H * 0.86, hh = H * 0.075;
      g.globalCompositeOperation = "lighter"; g.lineWidth = 1;
      for (const b of B) {
        g.strokeStyle = b.dead ? rgba("loss", 0.5) : rgba("stake", 0.13); g.beginPath();
        b.hist.forEach((v, j) => { const px = x0 + w * j / N, py = y0 - v / 60000 * hh; j ? g.lineTo(px, py) : g.moveTo(px, py); }); g.stroke();
      }
      g.globalCompositeOperation = "source-over";
      g.setLineDash([3, 5]); g.strokeStyle = rgba("loss", 0.7); g.beginPath(); g.moveTo(x0, y0 + K / 60000 * hh); g.lineTo(x0 + w, y0 + K / 60000 * hh); g.stroke(); g.setLineDash([]);
      g.fillStyle = "rgba(170,120,255,.9)"; g.font = "300 10px Menlo,monospace"; g.textAlign = "left"; g.fillText("RUIN  −£30,000", x0 + w + 8, y0 + K / 60000 * hh + 3);
      g.fillStyle = "rgba(130,160,200,.7)"; g.fillText("BOOK " + done + " / " + N, x0 + w + 8, y0 - hh + 4);
    },
    stats() {
      const dead = B.filter(b => b.dead).length, loss = B.filter(b => b.pnl < 0).length;
      return [["ruined here", dead + " of " + U], ["C++, 1,000,160 seasons", pct(D.ref.ruin30k) + " ruined"],
              ["at a loss right now", loss + " of " + U], ["C++, season ends at a loss", pct(D.ref.ploss)]];
    },
  };
}

// ------------------------------------------------------------------ scene 3: chaos
function SceneChaos() {
  const cols = 8, rows = 4, U = cols * rows, T = [];
  const DAYS = D.days.map(d => d.map(p => { const o = p.map(q => 1 / (q * (1 + M))); return { p, cum: [p[0], p[0] + p[1]], res: o.map(x => S - S / 3 * x) }; }));
  for (let i = 0; i < U; ++i) T.push({ day: null, out: [], L: 0, ring: 0, F: 0, aura: 0 });
  let r, t = 0, tick = 0, rho = 0;
  const live = { 0: { n: 0, a: 0, hist: new Float64Array(D.grid.length) }, 0.3: { n: 0, a: 0, hist: new Float64Array(D.grid.length) } };
  function playDay(rh) {
    const d = DAYS[Math.floor(rnd() * DAYS.length)], F = normal(), a = Math.sqrt(rh), b = Math.sqrt(1 - rh);
    const out = d.map(m => { const u = Phi(a * F + b * normal()); return u < m.cum[0] ? 0 : u < m.cum[1] ? 1 : 2; });
    let L = 0; out.forEach((o, j) => { L -= d[j].res[o]; });
    return { d, F, out, L };
  }
  return {
    dur: 56, n: "03 / CHAOS", title: "When upsets arrive together",
    text: "Each ring is a universe playing a real matchday: every match on it is one book, with equal stakes on each outcome. " +
      "First the results are independent and the upsets cancel out. Then one shared shock (ρ = 0.3) ties them together. Each " +
      "match keeps its odds, but the upsets now land on the same day, and whole matchdays blow out at once.",
    layout() {
      const x0 = W * 0.1, x1 = W * 0.9, y0 = H * 0.42, y1 = H * 0.82, sx = (x1 - x0) / cols, sy = (y1 - y0) / rows;
      r = Math.min(sx, sy) * 0.34; T.forEach((u, i) => { u.x = x0 + sx * (i % cols + 0.5); u.y = y0 + sy * (Math.floor(i / cols) + 0.5); });
    },
    update(dt) {
      t += dt; const nr = t < 24 ? 0 : 0.3;
      if (nr !== rho) { rho = nr; tick = 0; this.flip = 1; }
      // background tally: thousands of matchdays a frame, for the live tail
      const lv = live[rho];
      for (let k = 0; k < 1500; ++k) { const { L } = playDay(rho); lv.n++; if (L > A_THR) lv.a++; D.grid.forEach((x, j) => { if (L > x) lv.hist[j]++; }); }
      tick -= dt; if (tick > 0) return; tick = 1.7;
      for (const u of T) {
        const day = playDay(rho); Object.assign(u, day); u.age = 0;
        const n = u.d.length;
        u.d.forEach((m, j) => {
          const a = -Math.PI / 2 + j / n * Math.PI * 2, mx = u.x + Math.cos(a) * r, my = u.y + Math.sin(a) * r;
          for (let s = 0; s < 3; ++s) { const e = rnd() * 7; fly("stake", u.x + Math.cos(e) * r * 2.6, u.y + Math.sin(e) * r * 2.6, mx, my, 0.55, 0.9); }
          const o = u.out[j];
          if (o === 2) for (let q = 0; q < 7; ++q) { const e = a + (rnd() - 0.5) * 1.2; fly("pay", mx, my, mx + Math.cos(e) * r * 1.8, my + Math.sin(e) * r * 1.8, 0.9, 1.3, null, 0.35, 0.6); }
          else fly("keep", mx, my, u.x, u.y, 0.6, 0.9, null, 0.1, 0.6);
        });
        if (u.L > A_THR) { u.ringAt = 0.65; for (let q = 0; q < 60; ++q) { const e = rnd() * 7;
          fly("loss", u.x, u.y, u.x + Math.cos(e) * r * 3.2, u.y + Math.sin(e) * r * 3.2, 1.6, 1.8, null, 0.5, 0.65); } }
      }
    },
    draw(dt) {
      g.globalCompositeOperation = "lighter";
      if (this.flip > 0) { g.fillStyle = rgba("loss", 0.12 * this.flip); g.fillRect(0, 0, W, H); this.flip -= dt * 0.6; }
      for (const u of T) {
        if (!u.d) continue; u.age += dt;
        if (u.ringAt && u.age >= u.ringAt) { u.ring = 1; u.ringAt = 0; }
        if (rho > 0) glow("loss", u.x, u.y, r * (1.6 + 0.9 * Math.max(0, u.F)), 0.10 + 0.35 * Math.max(0, u.F) / 2);   // the shared shock
        const n = u.d.length;
        g.strokeStyle = "rgba(110,140,190,.18)"; g.lineWidth = 1; g.beginPath(); g.arc(u.x, u.y, r, 0, 7); g.stroke();
        u.d.forEach((m, j) => { const a = -Math.PI / 2 + j / n * Math.PI * 2, mx = u.x + Math.cos(a) * r, my = u.y + Math.sin(a) * r;
          const on = u.age > 0.6, o = u.out[j];
          glow(on ? ["keep", "stake", "pay"][o] : "dim", mx, my, on ? [4, 6, 9][o] : 4, on ? 0.9 : 0.6); });
        const lossA = Math.min(1, Math.max(0, u.L) / A_THR);
        if (u.age > 0.6) glow(u.L > 0 ? "loss" : "keep", u.x, u.y, r * (0.3 + 0.5 * lossA), 0.5 + 0.4 * lossA);
        if (u.ring > 0) { g.strokeStyle = rgba("loss", u.ring); g.lineWidth = 2.2; g.beginPath(); g.arc(u.x, u.y, r * (1 + (1 - u.ring) * 1.6), 0, 7); g.stroke(); u.ring -= dt * 0.55; }
      }
      g.globalCompositeOperation = "source-over";
      // the tail: C++ curves (lines) and this run (dots), log scale
      const x0 = W * 0.62, w = W * 0.3, y0 = H * 0.93, h = H * 0.1, lmin = Math.log10(1e-5), lmax = 0;
      const X = x => x0 + w * (x - 1000) / 29000, Y = p => y0 - h * (Math.log10(Math.max(p, 1e-5)) - lmin) / (lmax - lmin);
      g.strokeStyle = "rgba(120,150,190,.25)"; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + w, y0); g.stroke();
      [["equal|base", "stake", 0], ["equal|rho0.30", "loss", 0.3]].forEach(([nm, k, rr]) => {
        const c = D.curves[nm]; g.globalCompositeOperation = "lighter"; g.strokeStyle = rgba(k, rho === rr ? 0.9 : 0.3); g.lineWidth = rho === rr ? 2 : 1;
        g.beginPath(); D.grid.forEach((x, j) => { if (c[j] > 0) { const px = X(x), py = Y(c[j]); j ? g.lineTo(px, py) : g.moveTo(px, py); } }); g.stroke();
        const lv = live[rr]; if (lv.n) D.grid.forEach((x, j) => { if (lv.hist[j]) glow(k, X(x), Y(lv.hist[j] / lv.n), 5, 0.9); });
        g.globalCompositeOperation = "source-over";
      });
      g.fillStyle = "rgba(130,160,200,.75)"; g.font = "300 10px Menlo,monospace"; g.textAlign = "left";
      g.fillText("P(matchday loss > x)   x: £1k … £30k   ·   lines: C++ (50M matchdays)   dots: this run", x0, y0 + 16);
      g.setLineDash([2, 4]); g.strokeStyle = rgba("loss", 0.5); g.beginPath(); g.moveTo(X(A_THR), y0); g.lineTo(X(A_THR), y0 - h); g.stroke(); g.setLineDash([]);
      g.fillText("A", X(A_THR) + 4, y0 - h + 8);
      g.textAlign = "right"; g.fillStyle = rho ? "rgba(200,160,255,.95)" : "rgba(140,215,255,.95)"; g.font = "200 14px 'Avenir Next',sans-serif";
      g.fillText(rho ? "ρ = 0.3   upsets arrive together" : "ρ = 0   independent results", W * 0.9, H * 0.39);
    },
    stats() {
      const a = live[0], b = live[0.3];
      return [["ρ = 0: days losing > £3,000", (a.n ? pct(a.a / a.n) : "–") + "  ·  C++ " + pct(D.ref.pA0)],
              ["ρ = 0.3: days losing > £3,000", (b.n ? pct(b.a / b.n) : "–") + "  ·  C++ " + pct(D.ref.pA3)],
              ["matchdays simulated", (a.n + b.n).toLocaleString("en-GB")]];
    },
  };
}

// ------------------------------------------------------------------ the film
const MAKERS = [SceneBalance, SceneMultiverse, SceneChaos];
let si = -1, scene = null, st = 0, perfNow = 0, last = performance.now(), statT = 0;
const cap = document.getElementById("cap"), stat = document.getElementById("stat");
function next() {
  si = (si + 1) % MAKERS.length; scene = MAKERS[si](); st = 0; P.length = 0;
  cap.classList.remove("on"); stat.classList.remove("on");
  setTimeout(() => {
    document.getElementById("capn").textContent = scene.n; document.getElementById("capt").textContent = scene.title;
    document.getElementById("capp").textContent = scene.text; cap.classList.add("on"); stat.classList.add("on");
  }, 700);
  scene.layout();
  for (let i = 0; i < 3; ++i) document.getElementById("p" + i).style.transform = `scaleX(${i < si ? 1 : 0})`;
}
function frame(now) {
  const dt = Math.min(0.05, (now - last) / 1000); last = now; perfNow = now / 1000; st += dt;
  g.fillStyle = "rgba(2,3,9,0.22)"; g.fillRect(0, 0, W, H);                   // trails
  // faint drifting dust, for depth
  g.globalCompositeOperation = "lighter";
  for (let i = 0; i < 60; ++i) { const a = i * 2.39996, rr = (i * 37 % 100) / 100;
    glow("dim", W / 2 + Math.cos(a + perfNow * 0.02) * W * 0.55 * rr, H / 2 + Math.sin(a * 1.3 + perfNow * 0.015) * H * 0.55 * rr, 2, 0.4); }
  g.globalCompositeOperation = "source-over";
  scene.update(dt); scene.draw(dt); stepParticles(dt);
  document.getElementById("p" + si).style.transform = `scaleX(${Math.min(1, st / scene.dur)})`;
  if ((statT -= dt) < 0) { statT = 0.25; stat.innerHTML = scene.stats().map(([i, b]) => `<div><i>${i}</i><b>${b}</b></div>`).join(""); }
  if (st > scene.dur) next();
  requestAnimationFrame(frame);
}
addEventListener("resize", resize);
resize(); next();
{ const m = location.hash.match(/^#(\d):(\d+)/);              // check hook: #<scene>:<seconds> jumps ahead
  if (m) { while (si !== +m[1]) next(); for (let k = 0; k < +m[2] * 30; ++k) { st += 1 / 30; perfNow += 1 / 30; scene.update(1 / 30); scene.draw(1 / 30); stepParticles(1 / 30); } } }
requestAnimationFrame(frame);
