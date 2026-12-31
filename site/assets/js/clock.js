/* luminexchess.com: the clock, as the engine reads it (the engine page).

   The engine's own time manager (search.cpp on main, with a Move Overhead of 30 ms) on a
   clock that shows no lag, run on a game the visitor sets: a time control, a move, how long
   the best move has held and what the score has done since the last move.
   Every number is integer milliseconds computed as the C++ computes it. The game itself
   is a model: each move spends the plan divided by 1.16 (the schedule was solved for a stop
   rule that spends about 0.86 of the plan on average), and the increment comes back. */
(function () {
  "use strict";

  var Lux = window.Lux;
  var root = document.querySelector("[data-clocksim]");
  if (!Lux || !root) return;
  var $ = Lux.$, $$ = Lux.$$;
  var OVERHEAD = 30, MOVES = 120;
  var STAB = [240, 170, 140, 105, 90, 90, 50];          // the soft limit, % of the plan, by iterations held

  /* ---------- the engine's formulas ---------- */
  var AT = [8, 23, 40, 65, 100], BV = [1.25, 1.55, 0.80, 0.60, 0.60];
  function value(k) {
    if (k <= AT[0]) return BV[0];
    for (var i = 1; i < 5; i++) if (k <= AT[i]) return BV[i - 1] + (BV[i] - BV[i - 1]) * (k - AT[i - 1]) / (AT[i] - AT[i - 1]);
    return BV[4];
  }
  function survive(j) { return 1 - 0.032 * Math.min(1, Math.max(0, (j - 20) / 50)); }
  function valueHorizon(m) {                             // to the end of the game (last = 0)
    m = Math.max(1, m);
    var h = 0, s = 1, vm = value(m);
    for (var j = m; j <= m + 400 && s > 1e-4; j++) { h += s * value(j) / vm; s *= survive(j); }
    return Math.max(1, h);
  }
  var t = Math.trunc;
  // what an increment lets the clock keep for a lag nobody could foresee: half a second, one increment or ten overheads,
  // whichever is the most, but at most ten increments
  function reserve(inc) { return Math.min(10 * inc, Math.max(500, inc, 10 * OVERHEAD)); }
  function budget(clock, inc, move) {
    var ideal, max, target;
    var above = clock - OVERHEAD - reserve(inc);         // less than nothing below the reserve, so that the clock climbs back
    if (inc > 0) {                                       // the solved schedule
      var horizon = Math.max(1000, 4200 - 120 * move);
      target = t(above * 100 / horizon) + t(inc * 9 / 10);
      var hard = Math.min(t(above / 2) + t(inc * 9 / 10), clock - OVERHEAD - t(reserve(inc) / 2));
      ideal = Math.min(t(target * 116 / 100), hard);
      max = Math.min(hard, Math.max(ideal * 6, inc + 50));
    } else {                                             // no increment: the value-weighted horizon
      var tail = Math.max(1000, 30 * OVERHEAD);
      var ex = Math.max(0, clock - OVERHEAD - tail);
      target = t(ex / valueHorizon(move));
      var h2 = t(ex / 2);
      ideal = Math.min(t(target * 116 / 100), h2);
      max = Math.min(h2, Math.max(ideal * 6, 50));
    }
    // 10 ms at least, while the clock can pay for it
    ideal = Math.max(Math.min(10, Math.max(1, t(inc * 9 / 10) + t(above / (above > 0 ? 40 : 10)))), ideal);
    max = Math.max(ideal, max);
    var cap = Math.max(1, clock - OVERHEAD);
    return { ideal: Math.min(ideal, cap), max: Math.min(max, cap), target: target };
  }
  // the share of the soft limit, in %, for a printed score that has fallen by this much since the own last move (below 0 it rose)
  function afterFall(fall) {
    return t(Math.min(450, Math.max(30, 75 + 800 * Math.max(0, fall - 0.05) + 200 * Math.min(0, Math.max(-0.225, fall)))));
  }
  function soft(ideal, held, decided, share) {
    var s = t(ideal * STAB[Math.min(held, 6)] / 100);
    if (decided) s = t(s / 2);
    return t(s * share / 100);
  }
  // the model game: the clock before each own move, the plan and the spend
  function game(base, inc) {
    var out = [], clock = base;
    for (var m = 1; m <= MOVES; m++) {
      var b = budget(clock, inc, m), spend = Math.min(b.max, Math.max(Math.min(10, b.ideal), t(b.ideal * 100 / 116)));
      out.push({ move: m, clock: clock, ideal: b.ideal, max: b.max, spend: spend });
      clock = Math.max(0, clock - spend) + inc;
    }
    return out;
  }

  /* ---------- the controls ---------- */
  var baseIn = $('[data-cs="base"]', root), incIn = $('[data-cs="inc"]', root), moveIn = $('[data-cs="move"]', root);
  var fallIn = $('[data-cs="fall"]', root), decidedIn = $('[data-cs="decided"]', root);
  var heldBtns = $$("[data-held]", root), presetBtns = $$("[data-tc]", root);
  var out = {};
  $$("[data-cs-out]", root).forEach(function (el) { out[el.getAttribute("data-cs-out")] = el; });
  var curve = $("[data-cs-curve]", root), bar = $("[data-cs-bar]", root), noteEl = $("[data-cs-note]", root);
  if (!baseIn || !incIn || !moveIn || !fallIn || !decidedIn || !curve || !bar) return;
  var held = 0, shown = null;                            // what is on show: the game, its move, that move's plan and its stop rule
  // the sliders step through clocks people play: 10 s to 90 min, and no increment to 30 s
  var BASES = [10000, 15000, 20000, 30000, 45000, 60000, 90000, 120000, 180000, 300000, 600000, 900000, 1200000, 1800000, 2700000, 3600000, 5400000];
  var INCS = [0, 10, 50, 100, 200, 300, 500, 600, 1000, 2000, 3000, 5000, 10000, 15000, 30000];
  baseIn.max = BASES.length - 1; incIn.max = INCS.length - 1;
  function baseMs() { return BASES[+baseIn.value]; }
  function incMs() { return INCS[+incIn.value]; }
  function setBase(ms) { baseIn.value = Math.max(0, BASES.indexOf(ms)); }
  function setInc(ms) { incIn.value = Math.max(0, INCS.indexOf(ms)); }
  function secs(ms) {
    var s = Math.round(ms / 1000);                       // rounded before it is split, or 119.6 s would read 1 min 60 s
    if (s >= 60) return Math.floor(s / 60) + " min" + (s % 60 ? " " + s % 60 + " s" : "");
    if (ms >= 10000) return s + " s";
    if (ms >= 1000) return (ms / 1000).toFixed(1) + " s";
    return ms + " ms";
  }
  function tcName(base, inc) {
    var b = base >= 60000 && base % 60000 === 0 ? base / 60000 + "" : (base / 1000) + "";
    var unit = base >= 60000 && base % 60000 === 0 ? "min" : "s";
    return b + " " + unit + " + " + (inc / 1000) + " s";
  }

  /* ---------- drawing ---------- */
  var SVGNS = "http://www.w3.org/2000/svg";
  function node(tag, attrs, cls) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (cls) n.setAttribute("class", cls);
    return n;
  }
  function words(svg, x, y, anchor, cls, text) {
    var n = node("text", { x: x, y: y, "text-anchor": anchor }, cls);
    n.textContent = text;
    svg.appendChild(n);
    return n;
  }
  // an empty drawing whose unit is a pixel, so that its words have one size on every screen
  function sheet(svg) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var s = { w: svg.clientWidth || 600, h: svg.clientHeight || 96 };
    svg.setAttribute("viewBox", "0 0 " + s.w + " " + s.h);
    return s;
  }

  // the plan for every move of the model game, with the chosen move lit
  function drawCurve(g, m) {
    var size = sheet(curve), W = size.w, H = size.h, L = 56, R = 12, T = 12, B = 28;
    var top = 0;
    g.forEach(function (p) { top = Math.max(top, p.ideal); });
    top = niceTop(top);
    function x(move) { return L + (move - 1) * (W - L - R) / (MOVES - 1); }
    function y(ms) { return T + (H - T - B) * (1 - ms / top); }
    [0, 0.5, 1].forEach(function (f) {                   // three grid lines, labelled
      var v = top * f;
      curve.appendChild(node("line", { x1: L, x2: W - R, y1: y(v), y2: y(v) }, "cs-gl"));
      words(curve, L - 8, y(v) + 4, "end", "cs-axis", v >= 1000 ? (v / 1000).toFixed(v % 1000 ? 1 : 0) + " s" : Math.round(v) + " ms");
    });
    [1, 20, 40, 60, 80, 100, 120].forEach(function (mv) {
      if (mv === 1) words(curve, x(1) + 4, H - 6, "end", "cs-axis", "move 1");   // its 1 under the first move
      else words(curve, x(mv), H - 6, "middle", "cs-axis", mv);
    });
    var area = "M" + x(1) + " " + y(0), line = "";
    g.forEach(function (p, i) {
      area += "L" + x(p.move).toFixed(1) + " " + y(p.ideal).toFixed(1);
      line += (i ? "L" : "M") + x(p.move).toFixed(1) + " " + y(p.ideal).toFixed(1);
    });
    area += "L" + x(MOVES) + " " + y(0) + "Z";
    curve.appendChild(node("path", { d: area }, "cs-area"));
    curve.appendChild(node("path", { d: line }, "cs-line"));
    var p = g[m - 1];
    curve.appendChild(node("line", { x1: x(m), x2: x(m), y1: T, y2: y(0) }, "cs-now"));
    curve.appendChild(node("circle", { cx: x(m), cy: y(p.ideal), r: 5 }, "cs-dot"));
  }
  function niceTop(v) {
    var steps = [100, 200, 250, 400, 500, 800, 1000, 1500, 2000, 2500, 4000, 5000, 8000, 10000, 15000, 20000, 30000, 40000, 60000, 90000, 120000];
    for (var i = 0; i < steps.length; i++) if (v <= steps[i]) return steps[i];
    return Math.ceil(v / 60000) * 60000;
  }

  // the move's time line: where it stops, by how long the best move has held
  function drawBar(p, stopAt) {
    var W = sheet(bar).w, L = 7, R = 7, mid = 46;
    function x(ms) { return L + (W - L - R) * Math.min(1, ms / p.max); }
    bar.appendChild(node("rect", { x: L, y: mid - 7, width: W - L - R, height: 14, rx: 7 }, "cs-track"));
    bar.appendChild(node("rect", { x: L, y: mid - 7, width: Math.max(14, x(stopAt(held)) - L), height: 14, rx: 7 }, "cs-fill"));
    for (var h = 0; h <= 6; h++)                         // every rung of the stop rule
      bar.appendChild(node("line", { x1: x(stopAt(h)), x2: x(stopAt(h)), y1: mid - 16, y2: mid + 16 }, h === held ? "cs-tick is-on" : "cs-tick"));
    var taken = [];                                      // the chosen rung is named first, and a name that would touch another is left out
    [held, 0, 6, 3].forEach(function (h) {
      var at = x(stopAt(h));
      if (taken.some(function (u) { return Math.abs(u - at) < 22; })) return;
      taken.push(at);
      words(bar, at, mid - 22, "middle", h === held ? "cs-rung is-on" : "cs-rung", h === 6 ? "6+" : h);
    });
    bar.appendChild(node("line", { x1: x(p.ideal), x2: x(p.ideal), y1: mid + 9, y2: mid + 22 }, "cs-planline"));
    var hard = words(bar, W - R, mid + 34, "end", "cs-mark cs-hard", "hard limit " + secs(p.max));
    var plan = words(bar, 0, mid + 34, "middle", "cs-mark", "plan " + secs(p.ideal)), half = plan.getComputedTextLength() / 2;
    // under its line, but never over the edge or on the hard limit's name
    plan.setAttribute("x", Math.max(half, Math.min(x(p.ideal), W - R - hard.getComputedTextLength() - 14 - half)));
  }
  function draw() { drawCurve(shown.game, shown.move); drawBar(shown.plan, shown.stopAt); }

  // what multiplies the plan, in words
  function why(m, fall, share, decided) {
    var list = ["the best move has " + (held === 0 ? "just changed" : "held for " + (held === 6 ? "six iterations or more" : held + (held === 1 ? " iteration" : " iterations"))) + " (x" + STAB[held] / 100 + ")"];
    if (m > 1) list.push("the score " + (fall ? (fall > 0 ? "fell by " : "rose by ") + (Math.abs(fall) / 100).toFixed(2) : "stands still") + " (x" + share / 100 + ")");
    if (decided) list.push("the game is decided (x0.5)");
    var last = list.pop(), text = list.length ? list.join(", ") + " and " + last : last;
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  function update() {
    var base = baseMs(), inc = incMs(), m = +moveIn.value, fall = +fallIn.value, decided = decidedIn.checked;
    var g = game(base, inc), p = g[m - 1];
    var share = m > 1 ? afterFall(fall / 100) : 100;     // the first move has no score before it
    function stopAt(h) { return Math.min(soft(p.ideal, h, decided, share), p.max); }
    var stop = stopAt(held);
    shown = { game: g, move: m, plan: p, stopAt: stopAt };
    if (out.base) out.base.textContent = secs(base);
    if (out.inc) out.inc.textContent = inc ? (inc / 1000).toFixed(inc % 1000 ? (inc % 100 ? 2 : 1) : 0) + " s" : "none";
    if (out.move) out.move.textContent = "move " + m;
    if (out.fall) out.fall.textContent = m === 1 ? "no move before" : fall ? (Math.abs(fall) / 100).toFixed(2) + (fall > 0 ? " lower" : " higher") : "the same";
    fallIn.disabled = m === 1;
    [[baseIn, out.base], [incIn, out.inc], [moveIn, out.move], [fallIn, out.fall]].forEach(function (s) { if (s[1]) s[0].setAttribute("aria-valuetext", s[1].textContent); });
    if (out.clock) out.clock.textContent = secs(p.clock);
    if (out.plan) out.plan.textContent = secs(p.ideal);
    if (out.stop) out.stop.textContent = secs(stop);
    if (out.hard) out.hard.textContent = secs(p.max);
    if (out.rule) out.rule.textContent = inc > 0 ? "the solved schedule: the clock above a reserve of " + secs(reserve(inc)) + ", over a horizon that starts at 42 moves and shrinks by 1.2 with each move, never below 10, plus 0.9 of the increment"
                                                 : "no increment: the clock above a 1 s reserve, over the moves still expected, each weighted by what time is worth there";
    heldBtns.forEach(function (b) { b.setAttribute("aria-pressed", +b.getAttribute("data-held") === held ? "true" : "false"); });
    presetBtns.forEach(function (b) {
      var tc = b.getAttribute("data-tc").split("+");
      b.setAttribute("aria-pressed", +tc[0] * 1000 === base && Math.round(+tc[1] * 1000) === inc ? "true" : "false");
    });
    if (noteEl) noteEl.textContent = "At " + tcName(base, inc) + ", move " + m + " starts with " + secs(p.clock) + " on the clock. The engine plans " + secs(p.ideal) +
      ". " + why(m, fall, share, decided) + ", so the engine " + (stop >= p.max ? "may think up to the hard limit of " + secs(p.max) + "."
      : "starts no iteration after " + secs(stop) + " and never thinks past " + secs(p.max) + ".");
    draw();
  }

  [baseIn, incIn, moveIn, fallIn].forEach(function (el) { el.addEventListener("input", update); });
  decidedIn.addEventListener("change", update);
  heldBtns.forEach(function (b) { b.addEventListener("click", function () { held = +b.getAttribute("data-held"); update(); }); });
  presetBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      var tc = b.getAttribute("data-tc").split("+");
      setBase(+tc[0] * 1000);
      setInc(Math.round(+tc[1] * 1000));
      update();
    });
  });
  setBase(10000);
  setInc(100);
  root.classList.add("is-live");
  update();
  if (window.ResizeObserver) new ResizeObserver(draw).observe(curve);
})();
