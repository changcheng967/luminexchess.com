/* luminexchess.com: the chance of a quiet move, to teach by hand (the engine page).

   The engine's own rule, src/search.cpp on main (find_voices, teach_by_search, the pruning of quiet moves), with its
   constants from src/params.h. Eight tables of the move and five of its node hold log odds. Their sum gives the chance
   that the move beats alpha, and after its search each entry moves by its rate times the outcome less that chance. The
   sum also says how much the move may lose by exchange before it is skipped: 110 centipawns for each unit it stands over
   a bar, which falls with the plies left and lies lowest where the node is expected to fail low.

   Here the visitor plays the search: every button is the outcome of one search of the same move, and every bar can be
   dragged, since a table's entry is shared by all the nodes that lead to it and may know the move from there. Units are
   those of the log odds, where the engine keeps 7,040 points a unit in 16-bit entries. */
(function () {
  "use strict";

  var Lux = window.Lux, fig = document.querySelector("[data-odds]");
  if (!Lux || !fig) return;
  var $ = Lux.$, $$ = Lux.$$, motion = Lux.motion, SVGNS = "http://www.w3.org/2000/svg";
  var rows = $$("[data-odds-rows] .odds-row", fig), curve = $("[data-odds-curve]", fig), log = $("[data-odds-log]", fig);
  var out = {}, depthIn = $("[data-odds-depth]", fig), sets = $$("[data-odds-set]", fig), kinds = $$("[data-odds-node]", fig);
  $$("[data-odds-out]", fig).forEach(function (n) { out[n.getAttribute("data-odds-out")] = n; });
  if (rows.length !== 9 || sets.length !== 9 || !curve || !depthIn) return;

  /* ---------- the engine's constants (params.h) ---------- */
  var RATE = [0.025, 0.110, 0.080, 0.080, 0.050, 0.070, 0.070, 0.070];   // LESSON_RATE: how far each table moves for a whole error
  var LIMIT = 4.545;                                                     // ODDS_LIMIT: no entry goes further from 0
  var EARLY = 3.5, EARLY_FADE = 5, LESSONS = 15;                         // LESSON_EARLY, _FADE, and the count an entry keeps
  var PLY = 0.05, PLY_MAX = 40, SUCCESS = 1.2, LEAST = 0.1;              // LESSON_PLY, _MAX, LESSON_SUCCESS, LESSON_LEAST
  var NODE = 0.025, NODE_START = -1.5;                                   // LESSON_NODE a table of the node, NODE_START
  var LOSS = 110, BAR = { low: 4, cut: 1.75 }, BAR_PLY = 0.44;           // QUIET_LOSS, _BAR_ALL, _BAR_CUT and _BAR_PLY
  // the most a piece can lose, PIECE_VALUE of types.h
  var PIECES = [[1000, "even the queen may go"], [500, "a rook may go, the queen may not"],
                [330, "a knight or a bishop may go, a rook may not"], [100, "a pawn may go, a knight may not"], [0, "not even a pawn may go"]];

  function chance(o) { return 1 / (1 + Math.exp(-o)); }
  function early(n) { return 1 + EARLY * (EARLY_FADE / (EARLY_FADE + n) - EARLY_FADE / (EARLY_FADE + LESSONS)); }

  var state;
  function start() { state = { v: [0, 0, 0, 0, 0, 0, 0, 0], n: 0, node: NODE_START, log: [] }; }
  function own() { return state.v.reduce(function (a, b) { return a + b; }, 0); }
  function sum() { return own() + state.node; }

  // one search of the move found `win` or not, with `depth` plies left at its node
  function teach(win, depth) {
    var error = (win ? 1 : 0) - chance(sum()), before = state.v.slice(), moved = false;
    state.node += 5 * NODE * error;                                      // the node's five tables learn from every outcome
    if (Math.abs(error) >= LEAST) {
      var w = (1 + PLY * Math.min(depth - 1, PLY_MAX)) * (win ? SUCCESS : 1) * early(state.n);
      state.v = state.v.map(function (v, i) {
        var step = error * w * RATE[i];
        return v + step - v * Math.abs(step) / LIMIT;                     // a part of the entry is given back, so none runs away
      });
      state.n = Math.min(LESSONS, state.n + 1);
      moved = true;
    }
    state.log.push(win);
    return { error: error, moved: moved, steps: state.v.map(function (v, i) { return v - before[i]; }) };
  }

  /* ---------- drawing ---------- */
  function fmt(v, digits) { return (v >= 0 ? "+" : "-") + Math.abs(v).toFixed(digits === undefined ? 2 : digits); }
  function pct(p) {
    if (p > 0.995) return "over 99%";
    if (p < 0.005) return "under 1%";
    return Math.round(p * 100) + "%";
  }
  function depth() { return +depthIn.value; }
  var kind = "low";                                                      // what the node is expected to do: fail low, or cut
  function bar() { return -(BAR[kind] + BAR_PLY * depth()); }
  function mayLose() {                                                   // centipawns, rounded as the engine's integers do
    var spare = Math.trunc(sum() * 65536) - Math.trunc(bar() * 65536);
    return Math.trunc(LOSS * Math.max(0, Math.trunc(spare / 1024)) / 64);
  }
  var SPAN = 2;                                                          // the bars run this far either way
  var W = 560, H = 210, L = 8, R = 8, T = 16, B = 30, X0 = -7, X1 = 7;
  function frame() {                                                     // a narrow curve on a phone, so its labels keep their size
    var small = curve.clientWidth > 0 && curve.clientWidth < 440;
    W = small ? 330 : 560; H = small ? 180 : 210;
    curve.setAttribute("viewBox", "0 0 " + W + " " + H);
  }
  function X(o) { return L + (W - L - R) * (Math.max(X0, Math.min(X1, o)) - X0) / (X1 - X0); }
  function Y(p) { return H - B - (H - T - B) * p; }
  function node(tag, attrs, cls, text) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (cls) n.setAttribute("class", cls);
    if (text !== undefined) n.textContent = text;
    curve.appendChild(n);
    return n;
  }
  function drawCurve() {
    while (curve.firstChild) curve.removeChild(curve.firstChild);
    var cut = bar(), at = sum(), i, d = "";
    if (cut > X0) node("rect", { x: X(X0), y: T, width: X(cut) - X(X0), height: H - T - B }, "oc-skip");
    [0, 0.5, 1].forEach(function (p) {
      node("line", { x1: L, x2: W - R, y1: Y(p), y2: Y(p) }, "oc-grid");
    });
    for (i = 0; i <= 84; i++) { var o = X0 + (X1 - X0) * i / 84; d += (i ? "L" : "M") + X(o).toFixed(1) + " " + Y(chance(o)).toFixed(1); }
    node("path", { d: d }, "oc-line");
    if (cut > X0) {
      node("line", { x1: X(cut), x2: X(cut), y1: T, y2: H - B }, "oc-cut");
      ["may lose nothing", "left of here"].forEach(function (words, line) { node("text", { x: X(cut) + 8, y: T + 14 + 15 * line }, "oc-lab", words); });
    }
    node("line", { x1: X(at), x2: X(at), y1: Y(chance(at)), y2: H - B }, "oc-drop");
    node("circle", { cx: X(at), cy: Y(chance(at)), r: 7 }, "oc-dot" + (at < cut ? " is-out" : ""));
    [-6, -4, -2, 0, 2, 4, 6].forEach(function (o) { node("text", { x: X(o), y: H - 9, "text-anchor": "middle" }, "oc-axis", o > 0 ? "+" + o : String(o)); });
    node("text", { x: W - R, y: Y(1) - 5, "text-anchor": "end" }, "oc-axis", "certain");
  }
  function show(lesson) {
    var all = state.v.concat([state.node]);
    rows.forEach(function (li, i) {
      var v = all[i], bar = $(".odds-bar", li);
      bar.style.setProperty("--v", Math.max(-1, Math.min(1, v / SPAN)).toFixed(4));
      bar.classList.toggle("is-neg", v < -0.005);
      if (sets[i] !== hand) sets[i].value = v;
      sets[i].setAttribute("aria-valuetext", fmt(v));
      $(".odds-val", li).textContent = Math.abs(v) < 0.005 ? "0.00" : fmt(v);
      if (lesson && motion) {
        li.classList.remove("is-taught");
        void li.offsetWidth;
        if (i === 8 || lesson.moved) li.classList.add("is-taught");
      }
    });
    if (out.chance) out.chance.textContent = pct(chance(sum()));
    if (out.depth) out.depth.textContent = String(depth());
    var most = mayLose();
    fig.classList.toggle("is-tight", most === 0);
    if (out.verdict) out.verdict.textContent = most === 0
      ? "It may lose nothing by exchange. All tables together say " + fmt(sum()) + ", under the bar of " + fmt(bar()) + " for " + depth() + (depth() === 1 ? " ply" : " plies") + " left at this kind of node."
      : "It may lose " + most + " centipawns by exchange before it is skipped: " + PIECES.find(function (p) { return most >= p[0]; })[1] +
        ". That is " + LOSS + " for each unit that all tables together, " + fmt(sum()) + ", stand over a bar of " + fmt(bar()) + ".";
    drawCurve();
  }
  function tell(lesson, win, before) {
    if (!out.note) return;
    if (!lesson) {
      out.note.textContent = "A move no table has met yet. The tables start at 0 and the node at -1.5, so its chance is " + pct(chance(NODE_START)) + ".";
      return;
    }
    var told = Math.abs(lesson.error), big = lesson.steps.reduce(function (m, s, i) { return Math.abs(s) > Math.abs(lesson.steps[m]) ? i : m; }, 0);
    var what = (win ? "It beat the best score" : "It failed") + " at a chance of " + pct(before) + ".";
    if (!lesson.moved) {
      out.note.textContent = what + " The chance had all but told that, and an error under 10 points of 100 teaches the move's tables nothing. Only the node's tables learn, a little.";
      return;
    }
    out.note.textContent = what + " An error of " + Math.round(told * 100) + " points moves every table, " + TOLD[big] +
      " the most, by " + fmt(lesson.steps[big]) + "." + (state.n <= 3 ? " Its first lessons weigh the most." : "");
  }
  var TOLD = ["its own squares", "its answer to the last move", "its answer two plies back", "its answer three plies back",
              "its answer four plies back", "the pawns' table", "the table of its side's pieces", "the table near the root"];
  var SET = ["the table of its squares", "the table of the last move", "the table two plies back", "the table three plies back",
             "the table four plies back", "the pawns' table", "the table of its side's pieces", "the table near the root"];
  var hand = null;                                                       // the bar being dragged, which keeps its own value
  function tellSet(i) {
    if (!out.note) return;
    out.note.textContent = i === 8 ? "Set by hand: the node's five tables now say " + fmt(state.node) + " together."
      : "Set by hand: " + SET[i] + " now says " + fmt(state.v[i]) + ". In the engine it would have learned that from the same move at other nodes.";
  }
  function drawLog() {
    if (!log) return;
    while (log.firstChild) log.removeChild(log.firstChild);
    state.log.slice(-32).forEach(function (win) {
      var li = document.createElement("li");
      li.className = win ? "is-win" : "is-loss";
      log.appendChild(li);
    });
    log.hidden = !state.log.length;
  }

  $$("[data-odds-do]", fig).forEach(function (b) {
    b.addEventListener("click", function () {
      var act = b.getAttribute("data-odds-do");
      fig.classList.remove("is-set");
      if (act === "again") { start(); show(null); tell(null); drawLog(); return; }
      var before = chance(sum()), lesson = teach(act === "win", depth());
      show(lesson);
      tell(lesson, act === "win", before);
      drawLog();
    });
  });
  depthIn.addEventListener("input", function () { show(null); });
  kinds.forEach(function (b) {
    b.addEventListener("click", function () {
      kind = b.getAttribute("data-odds-node");
      kinds.forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
      show(null);
    });
  });
  sets.forEach(function (input, i) {
    input.addEventListener("input", function () {
      if (i === 8) state.node = +input.value; else state.v[i] = +input.value;
      fig.classList.add("is-set");                                       // the bar follows the hand, without a glide
      hand = input; show(null); hand = null;
      tellSet(i);
    });
  });
  start();
  fig.classList.add("is-live");
  frame();
  show(null);
  drawLog();
  var wait = 0;
  window.addEventListener("resize", function () { clearTimeout(wait); wait = setTimeout(function () { frame(); drawCurve(); }, 150); });
})();
