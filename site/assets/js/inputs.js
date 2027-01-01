/* luminexchess.com: the network's inputs, lit by the pieces, and the attacks between them (the engine page).

   White's half of the first layer, indexed as the engine indexes it (nnue.cpp,
   halfka_idx): the board is mirrored so White's king stands on the e to h files,
   the king's square picks one of 32 blocks of 768 inputs, and in the block each
   piece lights one input: its plane (own or the opponent's pawn, knight, bishop,
   rook, queen, king) times 64, plus its square. Stepping through a real game shows
   how few inputs a move changes, and that a king move into another block changes
   them all. The network's rows of its own design (rows.js) stand below, those for
   touching pawns on the board too, and with "Move the pawns" on, a pawn can be
   picked up and put on another square, or taken off. */
(function () {
  "use strict";

  var Lux = window.Lux, C = Lux && Lux.cells, CH = Lux && Lux.chess;
  var fig = document.querySelector("[data-inputs]");
  if (!C || !CH || !fig || !window.fetch || !Lux.Board) return;
  var canvas = fig.querySelector(".inputs-canvas"), boardEl = fig.querySelector(".board");
  var readEl = fig.querySelector("[data-in-read]"), posEl = fig.querySelector("[data-in-pos]");
  var playBtn = fig.querySelector('[data-in="play"]');
  if (!canvas || !canvas.getContext || !boardEl || !readEl) return;
  var ctx = canvas.getContext("2d");
  var motion = Lux.motion;

  // the engine's table: oriented king square (a1 = 0) to its block
  var BUCKET = [
    -1, -1, -1, -1, 31, 30, 29, 28, -1, -1, -1, -1, 27, 26, 25, 24,
    -1, -1, -1, -1, 23, 22, 21, 20, -1, -1, -1, -1, 19, 18, 17, 16,
    -1, -1, -1, -1, 15, 14, 13, 12, -1, -1, -1, -1, 11, 10, 9, 8,
    -1, -1, -1, -1, 7, 6, 5, 4, -1, -1, -1, -1, 3, 2, 1, 0];
  var TYPES = "PNBRQK", PLANE = ["pawn", "knight", "bishop", "rook", "queen", "king"];
  // the drawing: blocks laid out like the e to h half of the board, planes six by two in a block
  var PW = 8, GAP = 1, BW = 6 * PW + 5 * GAP, BH = 2 * PW + GAP, BG = 3, FW = 4 * BW + 3 * BG, FH = 8 * BH + 7 * BG;

  // a state is a position and all it lights: states[0] the book position, states[k + 1] the game after its move k
  var game = null, ply = -1, states = [], now = null, edited = false, timer = 0, playing = false;
  var relOn = true, statsEl = fig.querySelector("[data-in-stats]");
  var own = { el: fig.querySelector("[data-own]"), shapes: fig.querySelector("[data-own-shapes]"),
              touch: fig.querySelector("[data-own-touch]"), balance: fig.querySelector("[data-own-balance]"), passed: fig.querySelector("[data-own-passed]"),
              read: fig.querySelector("[data-own-read]"), edit: fig.querySelector('[data-in="edit"]'), cards: [], pinned: -1,
              rows: null, cursor: 52, held: -1, drag: null };           // cursor: e2, the keyboard's first square
  var tailEls = Lux.$$("[data-tails] li", fig);
  var view = { w: 0, h: 0, cs: 1, x: 0, y: 0 }, pal = null, ink = {}, base = null;
  var flash = null, hoverIdx = -1;

  // a1 = 0 square of a square counted from a8 (as parseFen gives them), and back
  function a1(sq) { return (sq & 7) + 8 * (7 - (sq >> 3)); }
  // White's inputs in a position: the block, whether the board is mirrored, and every lit input
  function features(pos) {
    var ksq = -1, i;
    for (i = 0; i < 64; i++) if (pos[i] === "wK") ksq = a1(i);
    var flip = (ksq & 7) < 4 ? 7 : 0, bucket = BUCKET[ksq ^ flip], list = [];
    for (i = 0; i < 64; i++) {
      var code = pos[i];
      if (!code) continue;
      var p = TYPES.indexOf(code.charAt(1)) * 2 + (code.charAt(0) === "w" ? 0 : 1);
      list.push({ idx: (a1(i) ^ flip) + p * 64 + bucket * 768, sq: i, code: code });
    }
    return { bucket: bucket, flip: flip, ksq: ksq, list: list, set: list.reduce(function (o, f) { o[f.idx] = f; return o; }, {}) };
  }
  // the attacks in White's half (docs/NNUE.md, V9-GEN1024Y, group 2): a piece attacking a piece of either
  // colour, rays stopping at the first piece. Never a king as the one attacked, never White's own king as
  // the attacker, never a pawn on a pawn, which the tiles of rows.js have. A mutual attack is one input
  function attacks(pos) {
    var seen = {}, list = [];
    for (var s = 0; s < 64; s++) {
      var p = pos[s];
      if (!p || p === "wK") continue;
      CH.attacks(pos, s).forEach(function (t) {
        var q = pos[t];
        if (!q || q.charAt(1) === "K" || (p.charAt(1) === "P" && q.charAt(1) === "P")) return;
        var key = "a" + Math.min(s, t) + "-" + Math.max(s, t);
        if (seen[key]) { seen[key].mutual = true; if (p.charAt(0) === "w") seen[key].by = "w"; return; }
        seen[key] = { a: s, b: t, key: key, by: p.charAt(0), mutual: false };
        list.push(seen[key]);
      });
    }
    return list;
  }
  // the tail the position uses: `(men - 1) * 8 / 32`, men counted with the kings
  function tailOf(pos) {
    var men = pos.filter(Boolean).length;
    return { men: men, b: ((men - 1) * 8 / 32) | 0 };
  }
  function stateOf(fen) {
    var pos = CH.parseFen(fen);
    return { fen: fen, pos: pos, f: features(pos), rels: attacks(pos), tiles: Lux.rows ? Lux.rows.tiles(pos) : [], tail: tailOf(pos), rows: own.rows ? own.rows.of(pos) : null };
  }
  function placement(pos) {
    var out = [];
    for (var r = 0; r < 8; r++) {
      var row = "", gap = 0;
      for (var f = 0; f < 8; f++) {
        var c = pos[r * 8 + f];
        if (!c) { gap++; continue; }
        row += (gap || "") + (c.charAt(0) === "w" ? c.charAt(1) : c.charAt(1).toLowerCase());
        gap = 0;
      }
      out.push(row + (gap || ""));
    }
    return out.join("/");                                               // the pieces alone, which is all that is read of a FEN here
  }
  // where an input sits in the drawing, in cells
  function cellOf(idx) {
    var b = (idx / 768) | 0, rest = idx - b * 768, p = (rest / 64) | 0, sq = rest & 63;
    var bx = (31 - b) % 4, by = 7 - (((31 - b) / 4) | 0);
    var px = p >> 1, py = p & 1;
    return { x: bx * (BW + BG) + px * (PW + GAP) + (sq & 7), y: by * (BH + BG) + py * (PW + GAP) + (7 - (sq >> 3)), b: b, p: p, sq: sq };
  }
  function blockBox(b) {
    var bx = (31 - b) % 4, by = 7 - (((31 - b) / 4) | 0);
    return { x: bx * (BW + BG), y: by * (BH + BG), w: BW, h: BH };
  }

  /* ---------- drawing ---------- */
  function colours() {
    pal = C.palette(fig);
    ink = { lumen: pal.v("--lumen", "#ffc24b"), ink: pal.v("--ink", "#f4f0e7"), faint: pal.v("--faint", "#77736c"),
            a: pal.v("--in-a", "#101a2d"), b: pal.v("--in-b", "#18243b"), on: pal.v("--in-on", "#1c2b47") };
  }
  // every input, unlit: drawn once a size
  function paintBase() {
    base = base || document.createElement("canvas");
    base.width = canvas.width; base.height = canvas.height;
    var c = base.getContext("2d"), dpr = canvas.width / view.w, cs = view.cs;
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.clearRect(0, 0, view.w, view.h);
    for (var b = 0; b < 32; b++) {
      for (var p = 0; p < 12; p++) {
        for (var sq = 0; sq < 64; sq++) {
          var at = cellOf(b * 768 + p * 64 + sq);
          c.fillStyle = ((sq & 7) + (sq >> 3)) & 1 ? ink.a : ink.b;
          c.fillRect(view.x + at.x * cs, view.y + at.y * cs, cs, cs);
        }
      }
    }
  }
  function draw(t0) {
    var cs = view.cs, f = now && now.f;
    ctx.clearRect(0, 0, view.w, view.h);
    ctx.drawImage(base, 0, 0, view.w, view.h);
    if (!f) return;
    // the block in use
    var bb = blockBox(f.bucket);
    ctx.fillStyle = ink.on;
    ctx.globalAlpha = 0.55;
    ctx.fillRect(view.x + bb.x * cs - 2, view.y + bb.y * cs - 2, bb.w * cs + 4, bb.h * cs + 4);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = ink.lumen; ctx.lineWidth = 1;
    ctx.strokeRect(view.x + bb.x * cs - 2.5, view.y + bb.y * cs - 2.5, bb.w * cs + 5, bb.h * cs + 5);
    var t = flash ? Math.min(1, (t0 - flash.t0) / 700) : 1;
    // inputs that went dark with the last move: a trace that fades
    if (flash && t < 1) {
      ctx.strokeStyle = ink.faint; ctx.lineWidth = 1;
      flash.off.forEach(function (idx) {
        var at = cellOf(idx);
        ctx.globalAlpha = 1 - t;
        ctx.strokeRect(view.x + at.x * cs - 1.5, view.y + at.y * cs - 1.5, cs + 3, cs + 3);
      });
      ctx.globalAlpha = 1;
    }
    f.list.forEach(function (it) {
      var at = cellOf(it.idx), x = view.x + at.x * cs, y = view.y + at.y * cs;
      var fresh = flash && t < 1 && flash.on[it.idx];
      ctx.fillStyle = "rgba(" + pal.rgb[C.WIN].slice(0, 3).join(",") + "," + (fresh ? 0.45 * (1 - t) + 0.2 : 0.2) + ")";
      var g = cs * (fresh ? 2.6 - 1.4 * t : 1.2);
      ctx.fillRect(x - g, y - g, cs + 2 * g, cs + 2 * g);
      ctx.fillStyle = ink.lumen;
      ctx.fillRect(x, y, cs, cs);
    });
    if (hoverIdx >= 0) {
      var h = cellOf(hoverIdx);
      ctx.strokeStyle = ink.ink; ctx.lineWidth = 1.5;
      ctx.strokeRect(view.x + h.x * cs - 3, view.y + h.y * cs - 3, cs + 6, cs + 6);
    }
    if (flash && t < 1) requestAnimationFrame(draw);
  }
  function size() {
    var w = canvas.clientWidth, dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (!w) return;
    var cs = Math.max(1, Math.floor(((w - 6) / FW) * 4) / 4), h = Math.ceil(FH * cs) + 6;   // room for the frame of the block in use
    canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    canvas.style.setProperty("--h", h + "px");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    view.w = w; view.h = h; view.cs = cs; view.x = Math.floor((w - FW * cs) / 2); view.y = 3;
    paintBase();
    draw(performance.now());
  }

  /* ---------- words ---------- */
  function moveLabel(k) {
    var white = game.whiteFirst ? k % 2 === 0 : k % 2 === 1;
    return (game.startMove + Math.floor((k + (game.whiteFirst ? 0 : 1)) / 2)) + (white ? "." : "...") + game.plies[k].san;
  }
  function N(v) { return v.toLocaleString("en-US"); }
  function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }
  function listed(parts) { return parts.length < 2 ? parts.join("") : parts.slice(0, -1).join(", ") + " and " + parts[parts.length - 1]; }
  function kingName(f) { return CH.FILES.charAt(f.ksq & 7) + ((f.ksq >> 3) + 1); }
  function changed(prev, cur) {                               // piece-square inputs lit and gone
    return { on: cur.f.list.filter(function (it) { return !prev.f.set[it.idx]; }).length,
             off: prev.f.list.filter(function (it) { return !cur.f.set[it.idx]; }).length };
  }
  function describe(k) {
    var cur = states[k + 1], prev = states[k];
    if (k < 0) return "The book position: " + cur.f.list.length + " pieces light " + cur.f.list.length + " piece-squares of 24,576, all in the block of the king on " + kingName(cur.f) + ".";
    if (cur.f.bucket !== prev.f.bucket || cur.f.flip !== prev.f.flip) {
      return moveLabel(k) + ": White's king moves to another block. Every piece-square changes, so White's half of the first layer is computed again from all " + cur.f.list.length + " pieces.";
    }
    var c = changed(prev, cur);
    return moveLabel(k) + ": " + (c.on + c.off) + " piece-squares change (" + c.on + " on, " + c.off + " off). The first layer adds " + c.on + (c.on === 1 ? " row" : " rows") + " of weights and subtracts " + c.off + ".";
  }
  // what a step did to the attacks
  function relNote(prev, cur) {
    if (!prev) return " " + cur.rels.length + " attacks are lit on the board.";
    var was = {}, is = {};
    prev.rels.forEach(function (r) { was[r.key] = true; });
    cur.rels.forEach(function (r) { is[r.key] = true; });
    var plus = cur.rels.filter(function (r) { return !was[r.key]; }).length, minus = prev.rels.filter(function (r) { return !is[r.key]; }).length;
    return " Attacks: " + cur.rels.length + " lit, " + plus + " new and " + minus + " gone.";
  }
  // which of the network's own rows changed. A row is the same wherever it stands, so what counts is whether it was lit before
  function ownDiff(prev, cur) {
    if (!prev || !prev.rows || !cur.rows) return null;
    var a = prev.rows, b = cur.rows;
    function fresh(now, was) { return now.filter(function (r) { return was.indexOf(r) < 0; }).length; }
    var sa = a.shapes.map(function (s) { return s.row; }), sb = b.shapes.map(function (s) { return s.row; });
    var pa = a.passed.map(function (p) { return p.row; }), pb = b.passed.map(function (p) { return p.row; });
    var ta = prev.tiles.map(function (t) { return t.row; }), tb = cur.tiles.map(function (t) { return t.row; });
    return { touch: fresh(tb, ta) + fresh(ta, tb), shapes: fresh(sb, sa), balance: a.balance.row !== b.balance.row, passed: fresh(pb, pa) + fresh(pa, pb) };
  }
  function ownNote(prev, cur) {
    var d = ownDiff(prev, cur), parts = [];
    if (!d) return "";
    if (d.touch) parts.push(plural(d.touch, "row") + " of touching pawns");
    if (d.shapes) parts.push(d.shapes + " of the 6 pawn shapes");
    if (d.balance) parts.push("the balance");
    if (d.passed) parts.push(plural(d.passed, "row") + " of passed pawns");
    return parts.length ? " Of its own rows " + listed(parts) + (parts.length > 1 || d.touch > 1 || d.shapes > 1 || d.passed > 1 ? " change." : " changes.") : " Its own rows stay as they are.";
  }
  function readout() {
    if (edited) return own.said;
    return describe(ply) + relNote(ply < 0 ? null : states[ply], now) + (ply < 0 ? "" : ownNote(states[ply], now));
  }

  /* ---------- the board, the tail and the own rows ---------- */
  function top8(q) { return (q & 7) + 8 * (7 - (q >> 3)); }
  function showBoard() {
    var items = relOn ? now.tiles.map(function (t) {
      return { a: t.low, b: t.high, kind: "tile", key: "t" + t.row, cls: "rel-tile" };
    }).concat(now.rels.map(function (r) {
      return { a: r.a, b: r.b, key: r.key, cls: "rel " + (r.by === "w" ? "rel-w" : "rel-b") + (r.mutual ? " rel-mut" : "") };
    })) : [];
    if (now.rows) now.rows.passed.forEach(function (p) {
      items.push({ a: top8(p.sq), b: top8(p.last), kind: "arrow", w: 0.12, key: "x" + p.sq, cls: "rel-pass " + (p.white ? "is-w" : "is-b") });
    });
    board.light(items);
  }
  function showStats() {
    tailEls.forEach(function (li, i) { li.classList.toggle("is-on", i === now.tail.b); });
    if (statsEl) statsEl.textContent = N(now.f.list.length) + " of 24,576 piece-squares, " + N(now.rels.length) + " of 54,472 attacks, " +
      (now.tiles.length || "none") + " of 1,575 rows for touching pawns, " +
      (now.rows ? "6 of 39,117 pawn shapes, 1 of 16,279 balances, " + (now.rows.passed.length || "none") + " of 10,368 passed pawns, " : "") +
      "tail " + (now.tail.b + 1) + " of 8 for " + now.tail.men + " men";
  }
  var ON = Lux.rows ? Lux.rows.ON_FILE : [];
  function filesName(s) { return CH.FILES.charAt(s.files[0]) + " to " + CH.FILES.charAt(s.files[2]); }
  function pawnsOf(s, side) {
    var out = [];
    s.files.forEach(function (f, x) { for (var r = 0; r < 6; r++) if ((side ? s.enemy : s.own)[x] >> r & 1) out.push(CH.FILES.charAt(f) + (r + 2)); });
    return out;
  }
  function explainShape(s) {
    var w = pawnsOf(s, false), b = pawnsOf(s, true);
    var pawns = !w.length && !b.length ? "no pawns" : [w.length ? "White's on " + listed(w) : "", b.length ? "Black's on " + listed(b) : ""].filter(Boolean).join(", ");
    var head = "Files " + filesName(s) + ": " + pawns + ". ";
    if (s.known) return head + "Training met this shape often, so it has a row of its own, " + N(s.row) + " of 39,117.";
    // what the shared row knows of each file, files that look alike named together
    var kinds = [];
    s.files.forEach(function (f, i) {
      var was = kinds.filter(function (k) { return k.on === s.on[i]; })[0];
      if (was) was.files.push(CH.FILES.charAt(f)); else kinds.push({ on: s.on[i], files: [CH.FILES.charAt(f)] });
    });
    return head + "Training met this shape too seldom for a row of its own. It shares row " + N(s.row) + " with every shape that has " +
      listed(kinds.map(function (k) { return ON[k.on] + " on " + (k.files.length === 3 ? "each file" : listed(k.files)); })) + ".";
  }
  function buildCards() {
    for (var i = 0; i < 6; i++) {
      var li = document.createElement("li"), btn = document.createElement("button"), grid = document.createElement("span");
      btn.type = "button"; btn.className = "shape-btn";
      grid.className = "shape-grid"; grid.setAttribute("aria-hidden", "true");
      for (var c = 0; c < 18; c++) grid.appendChild(document.createElement("i"));
      btn.appendChild(grid);
      ["shape-files", "shape-row", "shape-kind"].forEach(function (cls) { var s = document.createElement("span"); s.className = cls; btn.appendChild(s); });
      li.appendChild(btn); own.shapes.appendChild(li);
      own.cards.push({ li: li, btn: btn, cells: grid.children, parts: btn.children });
      (function (k) {
        btn.addEventListener("pointerenter", function () { choose(k); });
        btn.addEventListener("focus", function () { choose(k); });
        btn.addEventListener("pointerleave", function () { choose(own.pinned); });
        btn.addEventListener("blur", function () { choose(own.pinned); });
        btn.addEventListener("click", function () { pin(own.pinned === k ? -1 : k); choose(own.pinned); });
      })(i);
    }
    own.hint = own.read ? own.read.textContent : "";
  }
  function pin(k) {
    own.pinned = k;
    own.cards.forEach(function (c, i) { c.btn.setAttribute("aria-pressed", i === k ? "true" : "false"); });
  }
  // the shape spoken of: its three files lit on the board, and its row explained under the cards
  function choose(k) {
    var s = k >= 0 && now && now.rows ? cardShape(k) : null;
    boardEl.classList.toggle("is-files", !!s);
    if (s) boardEl.style.setProperty("--wf", s.files[0]);
    if (own.read) own.read.textContent = s ? explainShape(s) : own.hint;
  }
  // the cards in the board's order, a to c first, whichever way White's view runs
  function cardShape(i) { return now.rows.shapes.slice().sort(function (a, b) { return a.files[0] - b.files[0]; })[i]; }
  function touchText() {
    if (!now.tiles.length) return "No pawn protects or attacks another, so none of these rows is lit.";
    return "Pawns touch in " + plural(now.tiles.length, "place") + ": the two by two square" + (now.tiles.length > 1 ? "s " : " ") + listed(now.tiles.map(function (t) {
      return CH.squareName(t.low) + " to " + CH.squareName(t.high) + " (row " + N(t.row) + ")";
    })) + ".";
  }
  function restart(el, on) { el.classList.remove("is-new"); if (on && motion) { void el.offsetWidth; el.classList.add("is-new"); } }
  function sidePieces(side) {
    var c = now.rows.balance.count, words = ["no", "a", "two", "three", "four", "five", "six", "seven", "eight", "nine"];
    var parts = [["Q", "queen"], ["R", "rook"], ["B", "bishop"], ["N", "knight"]].filter(function (p) { return c[side + p[0]]; })
      .map(function (p) { var n = c[side + p[0]]; return (words[n] || n) + " " + p[1] + (n > 1 ? "s" : ""); });
    var pawns = [0, 0], all = now.pos;
    for (var i = 0; i < 64; i++) if (all[i] === side + "P") pawns[(i & 7) > 3 ? 1 : 0]++;
    var name = side === "w" ? "White" : "Black";
    return name + " has " + (parts.length ? listed(parts) : "a king alone") + ", and " + (pawns[0] + pawns[1] ? plural(pawns[0] + pawns[1], "pawn") + ", " + pawns[0] +
      " on the a to d files and " + pawns[1] + " on the e to h files" : "no pawns");
  }
  function balanceText() {
    var b = now.rows.balance, p = b.passed, free = [];
    if (p.w) free.push(plural(p.w, "passed white pawn"));
    if (p.b) free.push(plural(p.b, "passed black pawn"));
    return sidePieces("w") + ". " + sidePieces("b") + "." + (free.length ? " There " + (p.w + p.b === 1 ? "is " : "are ") + listed(free) + "." : "") +
      (b.opposite ? " The single bishops run on opposite colours." : "") + " " +
      (b.kind === "exact" ? "Training met this balance often, so it has a row of its own, " + N(b.row) + " of 16,279."
       : b.kind === "numbers" ? "It shares row " + N(b.row) + " with every balance of these pieces and pawn counts."
       : "Training met it too seldom, so it shares the last row, " + N(b.row) + ".");
  }
  var STOP = ["the next square free", "the next square free but attacked", "the next square held by a piece of its own", "the next square held by an enemy piece"];
  var FORCE = ["pawns alone", "a minor piece", "a rook or queen"];
  function passedText() {
    if (!now.rows.passed.length) return "None on its fifth rank or further, so none has a row yet.";
    return now.rows.passed.map(function (p) {
      var us = p.white ? "White" : "Black", them = p.white ? "Black" : "White";
      return us + "'s on " + CH.squareName(top8(p.sq)) + ", " + STOP[p.state] + ", " + CH.squareName(top8(p.last)) + (p.held ? " attacked, " : " not attacked, ") +
        them + "'s king " + (p.theirs < 5 ? p.theirs + 1 : "6 or more") + (p.theirs ? " steps" : " step") + " from it, " + us + "'s king " + (p.ours < 2 ? p.ours + 1 : "3 or more") +
        (p.ours ? " steps" : " step") + " from " + CH.squareName(top8(p.stop)) + ", against " + FORCE[p.force] + ". Row " + N(p.row) + " of 10,368.";
    }).join(" ");
  }
  function showOwn(prev) {
    if (!own.el || !own.cards.length || !now.rows) return;
    var was = prev && prev.rows ? prev.rows.shapes.map(function (s) { return s.row; }) : null, d = ownDiff(prev, now);
    own.cards.forEach(function (c, i) {
      var s = cardShape(i), k;
      for (k = 0; k < 18; k++) {
        var x = k % 3, r = 5 - Math.floor(k / 3);                // rank 7 on top
        c.cells[k].className = s.own[x] >> r & 1 ? "is-w" : s.enemy[x] >> r & 1 ? "is-b" : "";
      }
      c.parts[1].textContent = filesName(s);
      c.parts[2].textContent = "row " + N(s.row);
      c.parts[3].textContent = s.known ? "a row of its own" : "a shared row";
      c.btn.setAttribute("aria-label", explainShape(s));
      c.li.className = "shape" + (s.known ? " is-known" : "");
      restart(c.li, !!was && was.indexOf(s.row) < 0);
    });
    if (own.touch) { own.touch.textContent = touchText(); restart(own.touch, !!d && !!d.touch); }
    if (own.balance) { own.balance.textContent = balanceText(); restart(own.balance, !!d && d.balance); }
    if (own.passed) { own.passed.textContent = passedText(); restart(own.passed, !!d && !!d.passed); }
    if (own.pinned >= 0) choose(own.pinned);
  }

  /* ---------- stepping through the game, and moving pawns ---------- */
  var board = new Lux.Board(boardEl, { coords: true });
  // shows `now`, after `prev` where the two belong together
  function show(prev, animate) {
    var on = {}, off = [];
    if (prev) {
      now.f.list.forEach(function (it) { if (!prev.f.set[it.idx]) on[it.idx] = true; });
      prev.f.list.forEach(function (it) { if (!now.f.set[it.idx]) off.push(it.idx); });
    }
    flash = motion && prev ? { t0: performance.now(), on: on, off: off } : null;
    readEl.textContent = readout();                                    // what this move changed
    hoverIdx = -1;
    showBoard();
    showStats();
    showOwn(prev);
    fig.dispatchEvent(new CustomEvent("lux:board", { detail: { state: now, label: posEl ? posEl.textContent : "" } }));   // for sum.js
    requestAnimationFrame(draw);
  }
  function go(k, animate) {
    k = Math.max(-1, Math.min(game.plies.length - 1, k));
    var step = !edited && Math.abs(k - ply) === 1, prev = step ? now : null;
    if (edited || own.on) setEdit(false);
    ply = k; now = states[k + 1];
    if (animate && step) board.set(now.fen, true); else board.instant(function () { board.set(now.fen, false); });
    if (k < 0) board.mark(null);
    else board.mark(game.plies[k].uci, /[+#]$/.test(game.plies[k].san), game.whiteFirst ? k % 2 === 0 : k % 2 === 1);
    if (posEl) posEl.textContent = k < 0 ? "Book position" : moveLabel(k);
    show(prev, animate);
  }
  function setEdit(on) {
    own.on = on;
    edited = false;
    hold(-1);
    if (own.edit) { own.edit.setAttribute("aria-pressed", on ? "true" : "false"); own.edit.textContent = on ? "Back to the game" : "Move the pawns"; }
    boardEl.classList.toggle("is-edit", on);
    if (on) {
      boardEl.tabIndex = 0;
      boardEl.setAttribute("role", "group");
      boardEl.setAttribute("aria-label", "The board, its pawns yours to move. Arrow keys choose a square, Enter picks a pawn up and puts it down, Delete takes it off");
    } else {
      boardEl.removeAttribute("tabindex");
      boardEl.setAttribute("role", "img");
      boardEl.setAttribute("aria-label", own.label);
      aim(-1);
    }
  }
  function pawnOn(sq) { return !!now.pos[sq] && now.pos[sq].charAt(1) === "P"; }
  function pawnName(sq) { return (now.pos[sq].charAt(0) === "w" ? "White's" : "Black's") + " pawn on " + CH.squareName(sq); }
  function canHold(sq) { var r = sq >> 3; return r > 0 && r < 7 && (!now.pos[sq] || pawnOn(sq)); }
  function aim(sq) {
    if (sq < 0 || !canHold(sq)) { boardEl.style.setProperty("--ey", -2); return; }
    boardEl.style.setProperty("--ex", sq & 7); boardEl.style.setProperty("--ey", sq >> 3);
  }
  // the pawn picked up, by the square it stands on, or -1
  function hold(sq) {
    own.held = sq;
    boardEl.classList.toggle("is-held", sq >= 0);
    boardEl.style.setProperty("--hx", sq & 7); boardEl.style.setProperty("--hy", sq >> 3);
  }
  // takes the held pawn off its square, and puts it on `to` where that is a square
  function put(to) {
    var from = own.held, pos = now.pos.slice(), prev = now, name = pawnName(from);
    pos[from] = undefined;
    if (to >= 0) pos[to] = now.pos[from];
    hold(-1);
    now = stateOf(placement(pos)); edited = true;
    var c = changed(prev, now);
    own.said = name + (to >= 0 ? " goes to " + CH.squareName(to) : " leaves the board") + ". " + plural(c.on + c.off, "piece-square") + " " + (c.on + c.off === 1 ? "changes" : "change") + "." +
      relNote(prev, now) + ownNote(prev, now);
    board.set(now.fen, true);
    board.mark(null);
    if (posEl) posEl.textContent = "Your pawns";
    show(prev, true);
    aim(to);
  }
  // one press on a square: pick a pawn up, put it down, or on its own square take it off the board
  function touch(sq) {
    if (own.held < 0) {
      if (pawnOn(sq)) { hold(sq); readEl.textContent = pawnName(sq) + " is picked up. Choose a free square of ranks 2 to 7 for it, or its own square again to take it off."; }
      else readEl.textContent = "Choose a pawn first" + (now.pos[sq] ? ". The pieces stay where they are." : ", then a square for it.");
      return;
    }
    if (sq === own.held) { put(-1); return; }
    if (pawnOn(sq)) { hold(sq); readEl.textContent = pawnName(sq) + " is picked up instead."; return; }
    if (!canHold(sq)) {
      readEl.textContent = (sq >> 3) % 7 ? CH.squareName(sq) + " holds a " + CH.NAMES[now.pos[sq].charAt(1)] + ". Choose a free square for " + pawnName(own.held) + "." : "No pawn stands on the first or the last rank.";
      return;
    }
    put(sq);
  }
  function stop() {
    playing = false; clearTimeout(timer);
    if (playBtn) { playBtn.setAttribute("aria-label", "Play"); playBtn.querySelector("use").setAttribute("href", "#i-play"); }
  }
  function play() {
    if (ply >= game.plies.length - 1) go(-1, false);
    playing = true;
    if (playBtn) { playBtn.setAttribute("aria-label", "Pause"); playBtn.querySelector("use").setAttribute("href", "#i-pause"); }
    (function tick() {
      if (!playing) return;
      if (ply >= game.plies.length - 1) { stop(); return; }
      go(ply + 1, true);
      timer = setTimeout(tick, 900);
    })();
  }

  /* ---------- the pointer: a piece on the board points at its input, an input at its piece ---------- */
  function squareUnder(e) {
    var r = boardEl.getBoundingClientRect(), f = Math.floor((e.clientX - r.left) / r.width * 8), k = Math.floor((e.clientY - r.top) / r.height * 8);
    if (f < 0 || f > 7 || k < 0 || k > 7) return -1;
    return board.flipped ? (7 - k) * 8 + (7 - f) : k * 8 + f;
  }
  function explain(it) {
    var at = cellOf(it.idx), side = it.code.charAt(0) === "w" ? "White" : "Black";
    return side + " " + CH.NAMES[it.code.charAt(1)] + " on " + CH.squareName(it.sq) + ": input " + N(it.idx) + " of 24,576, plane " +
      (at.p & 1 ? "the opponent's " : "own ") + PLANE[at.p >> 1] + ", square " + (at.sq) + ", block " + at.b + " (king on " + kingName(now.f) + ")";
  }
  // a mouse or a pen can carry a pawn too, and one let go off the board leaves it
  function pieceOn(sq) { return board.live.filter(function (it) { return it.f === (sq & 7) && it.r === (sq >> 3); })[0]; }
  function carry(e) {
    var d = own.drag, r = boardEl.getBoundingClientRect();
    if (!d.moved && Math.abs(e.clientX - d.x) + Math.abs(e.clientY - d.y) < 5) return;
    if (!d.moved) { d.moved = true; hold(d.sq); d.piece.el.classList.add("is-carried"); }
    d.piece.el.style.setProperty("--x", (e.clientX - r.left) / r.width * 8 - 0.5);
    d.piece.el.style.setProperty("--y", (e.clientY - r.top) / r.height * 8 - 0.5);
  }
  function letGo() {                                                    // the pawn back in its own square, or on its way to a new one
    var d = own.drag;
    own.drag = null;
    if (!d || !d.moved) return false;
    void d.piece.el.getBoundingClientRect();
    d.piece.el.classList.remove("is-carried");
    board.place(d.piece.el, d.piece.f, d.piece.r);
    return true;
  }
  boardEl.addEventListener("pointerdown", function (e) {
    if (!own.on || e.button || e.pointerType === "touch") return;
    var sq = squareUnder(e);
    if (sq < 0 || !pawnOn(sq)) return;
    own.drag = { sq: sq, x: e.clientX, y: e.clientY, piece: pieceOn(sq), moved: false };
    boardEl.setPointerCapture(e.pointerId);
  });
  boardEl.addEventListener("pointerup", function (e) {
    var from = own.drag && own.drag.sq, sq = squareUnder(e);
    if (!letGo()) return;                                                 // no drag: the click that follows does the work
    own.skip = true;                                                      // and after a drag that click means nothing
    setTimeout(function () { own.skip = false; }, 0);
    if (sq === from) { hold(-1); readEl.textContent = readout(); }
    else if (sq < 0) put(-1);
    else if (pawnOn(sq) || !canHold(sq)) { hold(-1); readEl.textContent = "That square is no place for a pawn: " + (now.pos[sq] ? "it is taken." : "none stands on the first or the last rank."); }
    else { own.cursor = sq; put(sq); }
  });
  boardEl.addEventListener("pointercancel", function () { if (letGo()) hold(-1); });
  boardEl.addEventListener("pointermove", function (e) {
    var sq = squareUnder(e), it = null;
    if (own.drag) carry(e);
    if (own.on) aim(sq);
    if (now && sq >= 0) now.f.list.forEach(function (x) { if (x.sq === sq) it = x; });
    var idx = it ? it.idx : -1;
    if (idx === hoverIdx) return;
    hoverIdx = idx;
    if (!own.on) readEl.textContent = it ? explain(it) : readout();
    requestAnimationFrame(draw);
  });
  boardEl.addEventListener("pointerleave", function () {
    if (own.on) aim(-1);
    if (hoverIdx < 0) return;
    hoverIdx = -1; if (!own.on) readEl.textContent = readout();
    requestAnimationFrame(draw);
  });
  boardEl.addEventListener("click", function (e) {
    if (!own.on || own.skip) return;
    var sq = squareUnder(e);
    if (sq >= 0) { own.cursor = sq; touch(sq); }
  });
  boardEl.addEventListener("keydown", function (e) {
    if (!own.on) return;
    var move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -8, ArrowDown: 8 }[e.key];
    if (move) {
      var to = own.cursor + move;
      if (to < 0 || to > 63 || (Math.abs(move) === 1 && (to >> 3) !== (own.cursor >> 3))) return;
      e.preventDefault(); own.cursor = to; aim(to);
      readEl.textContent = CH.squareName(to) + (now.pos[to] ? ": a " + (now.pos[to].charAt(0) === "w" ? "white " : "black ") + CH.NAMES[now.pos[to].charAt(1)] : ", an empty square") + ".";
    } else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); touch(own.cursor); }
    else if ((e.key === "Delete" || e.key === "Backspace") && (own.held >= 0 || pawnOn(own.cursor))) { e.preventDefault(); if (own.held < 0) hold(own.cursor); put(-1); }
    else if (e.key === "Escape" && own.held >= 0) { hold(-1); readEl.textContent = readout(); }
  });
  canvas.addEventListener("pointermove", function (e) {
    var r = canvas.getBoundingClientRect(), x = (e.clientX - r.left - view.x) / view.cs, y = (e.clientY - r.top - view.y) / view.cs, it = null;
    if (now) now.f.list.forEach(function (c) { var at = cellOf(c.idx); if (Math.abs(at.x + 0.5 - x) < 2.5 && Math.abs(at.y + 0.5 - y) < 2.5) it = c; });
    var idx = it ? it.idx : -1;
    if (idx === hoverIdx) return;
    hoverIdx = idx;
    readEl.textContent = it ? explain(it) : readout();
    requestAnimationFrame(draw);
  });

  fetch(fig.getAttribute("data-src"), { credentials: "same-origin" })
    .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
    .then(function (games) {
      game = games[0];
      states = [game.startFen].concat(game.plies.map(function (p) { return p.fen; })).map(stateOf);
      now = states[0];
      own.label = boardEl.getAttribute("aria-label");
      colours();
      fig.classList.add("is-live");
      size();
      go(-1, false);
      Lux.$$("[data-in]", fig).forEach(function (b) {
        b.addEventListener("click", function () {
          var act = b.getAttribute("data-in");
          if (act === "play") { if (playing) stop(); else play(); return; }
          if (act === "rel") {
            relOn = !relOn;
            b.setAttribute("aria-pressed", relOn ? "true" : "false");
            showBoard();
            return;
          }
          stop();
          if (act === "edit") { if (own.on) go(ply, false); else { setEdit(true); aim(own.cursor); own.said = readEl.textContent = "Pick a pawn up and put it on another square of ranks 2 to 7. The rows that change light up below."; } return; }
          if (act === "prev") go(ply - 1, true);
          else if (act === "next") go(ply + 1, true);
          else if (act === "first") go(-1, false);
          else if (act === "castle") go(20, false);
        });
      });
      // the network's own rows need its vocabulary, 38 KB fetched once the figure comes on screen. The cards stand
      // there from the start, dark, so nothing below them moves when it arrives
      if (own.el && own.shapes && Lux.rows && fig.getAttribute("data-rows")) {
        buildCards();
        pin(-1);
        Lux.onVisible(fig, function () {
          Lux.rows.load(fig.getAttribute("data-rows")).then(function (v) {
            own.rows = v;
            states.forEach(function (s) { s.rows = v.of(s.pos); });
            if (edited) now.rows = v.of(now.pos);
            showBoard(); showStats(); showOwn(null);
          }).catch(function () { own.el.hidden = true; });
        }, 0);
      } else if (own.el) own.el.hidden = true;
      var t = 0;
      window.addEventListener("resize", function () { clearTimeout(t); t = setTimeout(size, 150); });
      new MutationObserver(function () { colours(); size(); })
        .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    })
    .catch(function () { fig.hidden = true; })
    .then(Lux.wait());                                 // the figure takes its height only now, above a linked section
})();
