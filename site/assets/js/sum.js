/* luminexchess.com: one number of the network's first layer, added up in one byte (the engine page).

   Every piece on the board adds a weight to each of the 1,024 numbers of a side. The engine keeps the sum in 8 bits,
   so it comes round after 256 steps, and reads it in a window of 256 steps, where each byte stands for one sum alone
   (docs/NNUE.md in the engine repository, V9-GEN1024Y, part 3). The pieces come in the order in which the engine adds
   them when it builds a side anew, and the weights are the network's own, assets/data/sums.json (tools/rows.py).

   It follows the board of the figure it stands in: inputs.js tells every position by the event "lux:board". */
(function () {
  "use strict";

  var Lux = window.Lux, root = document.querySelector("[data-sum]"), fig = root && root.closest("[data-inputs]");
  if (!Lux || !Lux.rows || !fig || !window.fetch) return;
  var $ = Lux.$, $$ = Lux.$$, motion = Lux.motion, SVGNS = "http://www.w3.org/2000/svg";
  var KINDS = "PNBRQK", NAMES = ["pawn", "knight", "bishop", "rook", "queen", "king"];
  var dial = $("[data-sum-dial]", root), menEl = $("[data-sum-men]", root), pickEl = $("[data-sum-pick]", root);
  var playBtn = $("[data-sum-play]", root), scrub = $("[data-sum-scrub]", root), say = $("[data-sum-say]", root), atEl = $("[data-sum-at]", root);
  var out = {};
  $$("[data-sum-out]", root).forEach(function (n) { out[n.getAttribute("data-sum-out")] = n; });
  if (!dial || !menEl || !pickEl || !playBtn || !scrub || !say) return;

  var net = null, board = null, label = "", lane = 0, men = [], parts = [0], shown = 0, timer = 0;

  /* ---------- the dial: 0 on top, 256 steps round ---------- */
  var C = 140, R = 108, hand = null, readText = null;
  function make(tag, attrs, cls, parent) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (cls) n.setAttribute("class", cls);
    (parent || dial).appendChild(n);
    return n;
  }
  function at(v, r) { var a = v * Math.PI / 128; return [(C + r * Math.sin(a)).toFixed(2), (C - r * Math.cos(a)).toFixed(2)]; }
  function arc(from, to, cls) {
    make("path", { d: "M" + at(from, R).join(" ") + "A" + R + " " + R + " 0 " + (to - from > 128 ? 1 : 0) + " 1 " + at(to, R).join(" ") }, cls);
  }
  function tick(v, r0, r1, cls) {
    var a = at(v, r0), b = at(v, r1);
    make("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1] }, cls);
  }
  function number(v, r, n) {                                            // n beside the place of v
    var p = at(v, r);
    make("text", { x: p[0], y: +p[1] + 4, "text-anchor": "middle" }, "sd-num").textContent = n;
  }
  function drawDial(one, top) {
    arc(top - 256, 0, "sd-silent");
    arc(0, one, "sd-heard");
    arc(one, top - 1, "sd-full");
    for (var v = -135; v < top; v += 9) tick(v, R - 11, R - (v % 45 ? 15 : 19), "sd-tick");
    [-90, -45, 0, 45, 90].forEach(function (n) { number(n, R - 30, n); });
    tick(top - 0.5, R - 16, R + 12, "sd-seam");
    number(top - 8, R + 21, top - 1);
    number(top - 256 + 9, R + 21, top - 256);
    hand = make("g", {}, "sd-hand");
    make("line", { x1: C, y1: C - 48, x2: C, y2: C - R + 8 }, null, hand);
    make("circle", { cx: C, cy: C - R, r: 7 }, null, hand);
    readText = make("text", { x: C, y: C + 9, "text-anchor": "middle" }, "sd-read");
    make("text", { x: C, y: C + 28, "text-anchor": "middle" }, "sd-num").textContent = "is read";
  }

  /* ---------- the pieces and what each adds ---------- */
  function cell(i) {
    var li = document.createElement("li"), svg = document.createElementNS(SVGNS, "svg"), use = document.createElementNS(SVGNS, "use");
    svg.setAttribute("viewBox", "0 0 45 45"); svg.setAttribute("aria-hidden", "true");
    svg.appendChild(use); li.appendChild(svg);
    var n = document.createElement("span");
    li.appendChild(n); menEl.appendChild(li);
    li.className = i < 16 ? "is-w" : "is-b";
    return { li: li, use: use, n: n };
  }
  var cells = [];
  for (var c = 0; c < 32; c++) cells.push(cell(c));                    // White's sixteen, then Black's
  function signed(v) { return (v > 0 ? "+" : "") + v; }

  // the position's men in the engine's order, each with the weight it adds to the number chosen
  function build() {
    var list = board.f.list, block = (list.length >= 26 ? 0 : list.length >= 13 ? 1 : 2) * 24576, number = net.numbers[lane];
    men = list.map(function (m) {
      var at = net.place[block + m.idx];
      return { black: m.code.charAt(0) === "b" ? 1 : 0, kind: KINDS.indexOf(m.code.charAt(1)), sq: (m.sq & 7) + 8 * (7 - (m.sq >> 3)), w: number.w.charCodeAt(at) << 24 >> 24 };
    }).sort(function (a, b) { return a.black - b.black || a.kind - b.kind || a.sq - b.sq; });
    parts = [number.b];
    men.forEach(function (m) { parts.push(parts[parts.length - 1] + m.w); });
    var used = [0, 0];
    men.forEach(function (m) { m.cell = cells[16 * m.black + used[m.black]++]; });
    cells.forEach(function (x) { x.li.classList.add("is-empty"); });
    men.forEach(function (m) {
      m.cell.li.classList.remove("is-empty");
      m.cell.use.setAttribute("href", "#p-" + KINDS.charAt(m.kind));
      m.cell.n.textContent = signed(m.w);
    });
    scrub.max = men.length;
  }
  function outside(s) { return s < net.top - 256 || s >= net.top; }
  function read(s) { return ((s - net.top) % 256 + 256) % 256 + net.top - 256; }

  function show(k) {
    var s = parts[k], r = read(s), c = Math.max(0, Math.min(net.one, r));
    shown = k;
    men.forEach(function (m, i) { m.cell.li.classList.toggle("is-in", i < k); m.cell.li.classList.toggle("is-last", i === k - 1 && k < men.length); });
    hand.style.setProperty("--turn", s * 360 / 256 + "deg");
    readText.textContent = r;
    root.classList.toggle("is-out", outside(s));
    out.sum.textContent = s;
    out.byte.textContent = r - net.top + 256;
    out.heard.textContent = k < men.length ? "not yet" : (c * c / (net.one * net.one)).toFixed(2);
    scrub.value = k;
    scrub.setAttribute("aria-valuetext", k + " of " + men.length + " pieces added, the sum is " + s);
  }

  /* ---------- words ---------- */
  function where() { return label === "Book position" ? "In the book position" : label === "Your pawns" ? "With your pawns" : "After " + label; }
  function verdict() {
    var end = parts[men.length], low = Math.min.apply(null, parts), high = Math.max.apply(null, parts), n = net.numbers[lane].n, text;
    text = where() + " number " + n + " ends at " + end + ". ";
    if (outside(low)) text += "On the way its sum fell to " + low + ", below the window, and the byte came round. ";
    else if (outside(high)) text += "On the way its sum rose to " + high + ", above the window, and the byte came round. ";
    else text += "Its sum stayed in the window all the way. ";
    if (outside(low) || outside(high)) text += "No harm is done, since it is read only after the last piece. ";
    return text + (end <= 0 ? "At 0 and below the next layer hears nothing." :
      end >= net.one ? "From " + net.one + " on the next layer hears it in full." :
      "The next layer hears " + end + "/" + net.one + " squared, " + (end * end / (net.one * net.one)).toFixed(2) + ".");
  }
  function midway(k) {
    if (!k) return "The sum starts at " + parts[0] + ", which the network adds for every position.";
    var m = men[k - 1], s = parts[k];
    return (m.black ? "Black's " : "White's ") + NAMES[m.kind] + " on " + "abcdefgh".charAt(m.sq & 7) + ((m.sq >> 3) + 1) + " adds " + m.w + ". The sum is " + s +
      (outside(s) ? ", outside the window, and its byte would be read as " + read(s) + "." : ".");
  }
  function tell() { say.textContent = shown === men.length ? verdict() : midway(shown); }

  /* ---------- adding up ---------- */
  function face(on) {
    $("use", playBtn).setAttribute("href", on ? "#i-pause" : "#i-play");
    playBtn.setAttribute("aria-label", on ? "Pause" : "Add the pieces up");
    root.classList.toggle("is-adding", on);
    say.setAttribute("aria-live", on ? "off" : "polite");              // piece by piece would be read over itself
  }
  function stop() { clearTimeout(timer); timer = 0; face(false); }
  function play() {
    if (!net || !board) return;
    if (!motion) { stop(); show(men.length); tell(); return; }
    face(true);
    show(shown === men.length ? 0 : shown); tell();
    (function next() {
      timer = setTimeout(function () {
        show(shown + 1);
        if (shown === men.length) stop();
        tell();
        if (timer) next();
      }, shown ? 150 : 500);
    })();
  }
  // the number chosen in the position on the board, added up
  function follow() {
    if (!net || !board) return;
    stop(); build(); show(men.length); tell();
    atEl.textContent = label;
  }
  function choose(i) {
    lane = i;
    $$("button", pickEl).forEach(function (b, k) { b.setAttribute("aria-pressed", k === i ? "true" : "false"); });
    follow();
  }

  fig.addEventListener("lux:board", function (e) { board = e.detail.state; label = e.detail.label; follow(); });
  playBtn.addEventListener("click", function () { if (timer) { stop(); tell(); } else play(); });
  scrub.addEventListener("input", function () { if (net && board) { stop(); show(+scrub.value); tell(); } });

  Lux.onVisible(fig, function () {
    fetch(root.getAttribute("data-src"), { credentials: "same-origin" })
      .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
      .then(function (d) {
        d.place = {};
        Lux.rows.values(d.rows).forEach(function (row, i) { d.place[row] = i; });
        d.numbers.forEach(function (n, i) {
          n.w = window.atob(n.w);
          var b = document.createElement("button");
          b.type = "button"; b.textContent = n.n; b.setAttribute("aria-label", "Number " + n.n);
          b.addEventListener("click", function () { choose(i); play(); });
          pickEl.appendChild(b);
        });
        net = d;
        drawDial(d.one, d.top);
        choose(0);
        if (motion) Lux.onVisible(dial, play, 0.5);
      })
      .catch(function () { root.hidden = true; });
  }, 0);
})();
