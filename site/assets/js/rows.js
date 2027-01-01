/* luminexchess.com: the network's rows of its own design, worked out from a board exactly as the engine does
   (nnue.cpp's touch_row, shape_row, balance_row and passed_rows, docs/NNUE.md in the engine repository, V9-GEN1024Y,
   groups 3 to 6). Everything is White's view: the board is mirrored when White's king stands on the a to d files.

     tiles     a row for each two by two squares of ranks 2 to 7 on which a pawn defends or attacks another: the
               exact pawns on the four squares
     shapes   six rows, one for every three neighbouring files: the exact pawns of both sides on them where the
               network knows that shape, else a coarse row by what stands on each file
     balance   one row: both sides' pieces, their pawns on each half of the board and their passed pawns where the
               network knows that balance, else by the pieces and the numbers of pawns, else the last row
     passed    a row for each passed pawn from its fifth rank on, by what decides whether it queens

   assets/data/rows.json holds the shapes and balances the network knows (tools/rows.py), packed. */
(function () {
  "use strict";

  var Lux = window.Lux, CH = Lux && Lux.chess;
  if (!Lux || !CH) return;

  var P18 = 262144, P36 = P18 * P18, P40 = P36 * 16;
  var COARSE = 1296, PASSED = 10368;
  // what a coarse row reads on a file, in the engine's order
  var ON_FILE = ["no pawn", "White's pawns alone", "Black's pawns alone", "a pair locked head on", "pawns still to meet", "pawns all past each other"];

  /* ---------- the tiles on which pawns touch ---------- */
  // what stands on four squares counts in digits of 3, from the lower left one to the right and then up: 0 no pawn,
  // 1 White's, 2 Black's. Two pawns touch on a diagonal unless they have passed each other, Black's below White's.
  // KIND numbers the 45 contents in which two do
  var KIND = [];
  function touch(low, high) { return !!low && !!high && !(low === 2 && high === 1); }
  for (var c = 0, kinds = 0; c < 81; c++) {
    var lowLeft = c % 3, lowRight = Math.floor(c / 3) % 3, upLeft = Math.floor(c / 9) % 3, upRight = Math.floor(c / 27);
    KIND[c] = touch(lowLeft, upRight) || touch(lowRight, upLeft) ? kinds++ : -1;
  }
  function tiles(pos) {
    var flip = 0, out = [];
    for (var i = 0; i < 64; i++) if (pos[i] === "wK" && (i & 7) < 4) flip = 7;
    function man(f, r) {                                     // on the view's file f and rank r + 1, squares counted from a8 = 0
      var p = pos[(f ^ flip) + 8 * (7 - r)];
      return p === "wP" ? 1 : p === "bP" ? 2 : 0;
    }
    for (var r = 1; r < 6; r++) {
      for (var f = 0; f < 7; f++) {
        var kind = KIND[man(f, r) + 3 * man(f + 1, r) + 9 * man(f, r + 1) + 27 * man(f + 1, r + 1)];
        if (kind < 0) continue;
        var left = Math.min(f ^ flip, (f + 1) ^ flip);
        out.push({ row: 45 * (7 * (r - 1) + f) + kind, low: left + 8 * (7 - r), high: left + 1 + 8 * (6 - r) });   // its corners, lower left and upper right
      }
    }
    return out;
  }

  /* ---------- the network's vocabulary ---------- */
  function values(b64) {                                     // gaps of seven bits a byte, the lowest first, added up
    var s = window.atob(b64), out = [], v = 0, g = 0, mul = 1;
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      g += (c & 127) * mul; mul *= 128;
      if (c < 128) { v += g; out.push(v); g = 0; mul = 1; }
    }
    return out;
  }
  // three files, each side's pawns on ranks 2 to 7, as the network keys them: White's 18 places, rank by rank, then Black's
  function shapeKey(w, files) {
    var own = 0, enemy = 0;
    for (var f = 0; f < 3; f++) {
      for (var r = 0; r < 6; r++) {
        own |= (files[f][0] >> r & 1) << (3 * r + f);
        enemy |= (files[f][1] >> r & 1) << (3 * r + f);
      }
    }
    return w * P36 + own * P18 + enemy;
  }
  function unpackPieces(v) {
    var bits = (v % 2) << 14;
    v = Math.floor(v / 2);
    [7, 0].forEach(function (s) {
      bits |= (v % 2) << (s + 6); v = Math.floor(v / 2);
      bits |= (v % 3) << (s + 4); v = Math.floor(v / 3);
      bits |= (v % 3) << (s + 2); v = Math.floor(v / 3);
      bits |= (v % 3) << s; v = Math.floor(v / 3);
    });
    return bits;
  }
  function Vocabulary(d) {
    var S = d.states, n = S.length, map = this.shapes = new Map(), bal = this.balances = new Map();
    this.nShapes = d.shapes; this.nBalances = d.balances;
    var keys = values(d.s).map(function (v) {
      var c = v % n; v = Math.floor(v / n);
      var b = v % n; v = Math.floor(v / n);
      return shapeKey(Math.floor(v / n), [S[v % n], S[b], S[c]]);
    }).sort(function (a, b) { return a - b; });
    keys.forEach(function (k, row) { map.set(k, row); });
    var exact = values(d.x).map(function (v) {
      var w = 0;
      [13, 10, 7, 4].forEach(function (s) { w |= (v % 5) << s; v = Math.floor(v / 5); });
      w |= (v % 3) << 2; v = Math.floor(v / 3);
      w |= v % 3; v = Math.floor(v / 3);
      return unpackPieces(v) * 65536 + w;
    });
    var counts = values(d.y).map(function (v) {
      var k = v % 2; v = Math.floor(v / 2);
      k |= (v % 9) << 1; v = Math.floor(v / 9);
      k |= (v % 9) << 5; v = Math.floor(v / 9);
      return P40 + unpackPieces(v) * 512 + k;
    });
    exact.concat(counts).sort(function (a, b) { return a - b; }).forEach(function (k, row) { bal.set(k, row); });
  }

  /* ---------- a position's rows, White's view ---------- */
  function near(a, b) { return Math.max(Math.abs((a & 7) - (b & 7)), Math.abs((a >> 3) - (b >> 3))); }
  Vocabulary.prototype.of = function (pos) {
    var i, q, code, f, r, own = [0, 0, 0, 0, 0, 0, 0, 0], enemy = own.slice(), pawns = [], all = [];
    var count = { wN: 0, wB: 0, wR: 0, wQ: 0, bN: 0, bB: 0, bR: 0, bQ: 0 }, king = { w: -1, b: -1 }, bishops = [];
    for (i = 0; i < 64; i++) {
      code = pos[i];
      if (!code) continue;
      q = (i & 7) + 8 * (7 - (i >> 3));                      // a1 = 0
      all[q] = code;
      if (code.charAt(1) === "K") king[code.charAt(0)] = q;
      else if (code.charAt(1) === "P") pawns.push(q);
      else count[code]++;
      if (code.charAt(1) === "B") bishops.push(q);
    }
    var flip = king.w >= 0 && (king.w & 7) < 4 ? 7 : 0;
    pawns.forEach(function (p) {
      f = (p & 7) ^ flip; r = p >> 3;
      if (r < 1 || r > 6) return;
      if (all[p] === "wP") own[f] |= 1 << (r - 1); else enemy[f] |= 1 << (r - 1);
    });

    // the shapes
    var shapes = [];
    for (var w = 0; w < 6; w++) {
      var fs = [[own[w], enemy[w]], [own[w + 1], enemy[w + 1]], [own[w + 2], enemy[w + 2]]];
      var row = this.shapes.get(shapeKey(w, fs)), known = row !== undefined, on = fs.map(function (x) {
        var o = x[0], e = x[1];
        return !o ? (e ? 2 : 0) : !e ? 1 : (o << 1 & e) ? 3 : e > (o & -o) ? 4 : 5;
      });
      if (!known) row = this.nShapes + ((w * 6 + on[0]) * 6 + on[1]) * 6 + on[2];
      var files = [w, w + 1, w + 2].map(function (x) { return x ^ flip; }).sort(function (a, b) { return a - b; });
      shapes.push({ w: w, row: row, known: known, files: files,                         // files as the board has them, a to h
                    on: files.map(function (x) { return on[(x ^ flip) - w]; }),
                    own: files.map(function (x) { return own[x ^ flip]; }), enemy: files.map(function (x) { return enemy[x ^ flip]; }) });
    }

    // the balance
    function passed(side) {                                  // pawns with no enemy pawn before them on their file or beside it
      var up = side === "w";
      return pawns.filter(function (p) {
        return all[p] === side + "P" && !pawns.some(function (o) {
          return all[o] !== all[p] && Math.abs((o & 7) - (p & 7)) <= 1 && (up ? (o >> 3) > (p >> 3) : (o >> 3) < (p >> 3));
        });
      });
    }
    function some(n, most) { return Math.min(n, most); }
    function half(set, high) {                               // of the view, a to d or e to h, up to four
      return some(set.reduce(function (n, m, x) { return n + (x > 3 === high ? bits(m) : 0); }, 0), 4);
    }
    function bits(m) { var n = 0; for (; m; m &= m - 1) n++; return n; }
    function side(s) { return some(count[s + "N"], 2) | some(count[s + "B"], 2) << 2 | some(count[s + "R"], 2) << 4 | some(count[s + "Q"], 1) << 6; }
    var opposite = count.wB === 1 && count.bB === 1 && ((bishops[0] & 7) + (bishops[0] >> 3) + (bishops[1] & 7) + (bishops[1] >> 3)) % 2 === 1;
    var pieces = side("w") | side("b") << 7 | (opposite ? 1 << 14 : 0);
    var free = { w: passed("w"), b: passed("b") };
    var halves = { w: [half(own, false), half(own, true)], b: [half(enemy, false), half(enemy, true)] };
    var numbers = { w: pawns.filter(function (p) { return all[p] === "wP"; }).length, b: pawns.filter(function (p) { return all[p] === "bP"; }).length };
    var exact = pieces * 65536 + (some(free.w.length, 2) | some(free.b.length, 2) << 2 | halves.w[0] << 4 | halves.w[1] << 7
                                  | halves.b[0] << 10 | halves.b[1] << 13);
    var bare = !(halves.w[0] + halves.b[0]) || !(halves.w[1] + halves.b[1]);
    var counts = P40 + pieces * 512 + (some(numbers.w, 8) << 5 | some(numbers.b, 8) << 1 | (bare ? 1 : 0));
    var balance = { kind: "exact", row: this.balances.get(exact) };
    if (balance.row === undefined) { balance.kind = "numbers"; balance.row = this.balances.get(counts); }
    if (balance.row === undefined) { balance.kind = "last"; balance.row = this.nBalances; }
    balance.count = count; balance.opposite = opposite; balance.pawns = numbers; balance.passed = { w: free.w.length, b: free.b.length };
    // the pawns on each half of the board as White sees it, a to d first
    balance.halves = { w: flip ? halves.w.slice().reverse() : halves.w, b: flip ? halves.b.slice().reverse() : halves.b };

    // the passed pawns from their fifth rank on
    function hits(by, sq) {                                  // whether side `by` attacks a square, on the board as it stands
      return CH.attacksOn(pos, (sq & 7) + 8 * (7 - (sq >> 3)), by);
    }
    var rows = [];
    ["w", "b"].forEach(function (us) {
      var them = us === "w" ? "b" : "w", force = count[them + "R"] + count[them + "Q"] ? 2 : count[them + "N"] + count[them + "B"] ? 1 : 0;
      free[us].forEach(function (s) {
        var file = s & 7, rank = us === "w" ? s >> 3 : 7 - (s >> 3);
        if (rank < 4) return;
        var stop = us === "w" ? s + 8 : s - 8, last = us === "w" ? 56 + file : file;
        var held = hits(them, last) ? 1 : 0;
        var state = all[stop] ? (all[stop].charAt(0) === them ? 3 : 2) : stop === last ? held : hits(them, stop) ? 1 : 0;
        var theirs = Math.max(0, Math.min(5, near(king[them], last) - 1)), ours = Math.max(0, Math.min(2, near(king[us], stop) - 1));
        var part = ((((((rank - 4) * 4 + Math.min(file, 7 - file)) * 4 + state) * 2 + held) * 6 + theirs) * 3 + ours) * 3 + force;
        rows.push({ sq: s, white: us === "w", row: (us === "w" ? 0 : PASSED / 2) + part, stop: stop, last: last,
                    state: state, held: !!held, theirs: theirs, ours: ours, force: force });
      });
    });
    return { flip: flip, shapes: shapes, balance: balance, passed: rows };
  };

  // whether side `by` ("w" or "b") attacks a square, squares counted from a8 = 0 as parseFen gives them
  CH.attacksOn = function (pos, sq, by) {
    for (var i = 0; i < 64; i++) if (pos[i] && pos[i].charAt(0) === by && CH.attacks(pos, i).indexOf(sq) >= 0) return true;
    return false;
  };

  Lux.rows = {
    ON_FILE: ON_FILE, SHAPES: 37821 + COARSE, BALANCES: 16279, PASSED: PASSED, tiles: tiles, values: values,
    load: function (url) {
      return fetch(url, { credentials: "same-origin" })
        .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
        .then(function (d) { return new Vocabulary(d); });
    }
  };
})();
