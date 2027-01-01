/* luminexchess.com: the year 2026 (/2026/).

   The sky draws the year's shots (2026.json) in their order. A release and an SPRT that passed go up as
   fireworks, an SPRT that did not pass goes up and stays dark. Each firework leaves a light where it burst.
   Across, a month takes the room its shots need, and a day inside it is as wide as what it brought. Up, a
   light stands about as high as the engine was rated on its day, and before the first rating in April near
   the ground. The houses are the commits, ten to a square.

   A burst opens the way its chess piece moves, on the squares of one large board. The piece is the gain:
   a pawn under 3 Elo, a knight to 8, a bishop to 15, a rook to 30, a queen from there on. A release is a king.

   Below the sky are the days of the year, the engines of CCRL's list and the board that spells THANKYOU. */
(function () {
  "use strict";

  var Lux = window.Lux;
  if (!Lux) return;
  var $ = Lux.$, $$ = Lux.$$, el = Lux.el, clamp = Lux.clamp, motion = Lux.motion;

  var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var LENGTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

  function rng(seed) {                                   // mulberry32: the same sky every visit
    return function () {
      seed |= 0; seed = seed + 0x6D2B79F5 | 0;
      var t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  // a day is written "MM-DD"
  function dayOf(month, date) { return ("0" + (month + 1)).slice(-2) + "-" + ("0" + date).slice(-2); }
  function monthOf(day) { return +day.slice(0, 2) - 1; }
  function dateOf(day) { return +day.slice(3) + " " + MONTHS[monthOf(day)]; }
  function yearDay(day) {                                // 0 on 1 January
    var n = +day.slice(3) - 1;
    for (var m = 0; m < monthOf(day); m++) n += LENGTH[m];
    return n;
  }
  function signed(v) { return (v < 0 ? "-" : "+") + Math.abs(v).toFixed(2); }

  /* ---------- the sky ---------- */
  var STRAIGHT = [[0, 1], [1, 0], [0, -1], [-1, 0]], ASLANT = [[1, 1], [1, -1], [-1, -1], [-1, 1]];
  // the directions of each piece (up is +1), how many steps a burst takes in them, and how slowly it fades
  var MOVES = {
    pawn: { ways: [[0, 1], [-1, 1], [1, 1]], reach: [2, 1, 1], fade: 0.4 },
    knight: { ways: [[1, 2], [2, 1], [2, -1], [1, -2], [-1, -2], [-2, -1], [-2, 1], [-1, 2]], reach: 3, fade: 0.5 },
    bishop: { ways: ASLANT, reach: 6, fade: 0.5 },
    rook: { ways: STRAIGHT, reach: 8, fade: 0.62 },
    queen: { ways: STRAIGHT.concat(ASLANT), reach: 10, fade: 0.8 },
    king: { ways: STRAIGHT.concat(ASLANT), reach: 1, fade: 0.3 }
  };
  var PIECES = Object.keys(MOVES);
  function pieceOf(shot) {
    if (shot[1] === "r") return "king";
    var elo = shot[3];
    return elo < 3 ? "pawn" : elo < 8 ? "knight" : elo < 15 ? "bishop" : elo < 30 ? "rook" : "queen";
  }

  // the room each month takes across the sky, and the seconds the show gives it: a minute for the year
  var ROOM = [5.5, 3.4, 2.2, 6.5, 2.6, 2.2, 3.4, 3.6, 3.4, 3.4, 16, 18];
  var SECONDS = [4.6, 2.6, 1.7, 5, 2, 1.7, 2.6, 2.8, 2.6, 2.6, 14.8, 17];

  function sky(root) {
    var stage = $("[data-sky]", root), canvas = $("canvas", stage), axis = $("[data-axis]", stage);
    var range = $("input", axis), marks = $("ol", axis), copy = $(".yr-copy", root), bit = $("[data-new-bit]", root);
    var go = $("[data-go]", root), button = $("[data-play]", go), say = $("[data-play-say]", go), icon = $("use", button), long = $("[data-long]", go);
    var key = $("[data-key]", root), box = $("[data-read]", root), readK = $("[data-read-k]", box), readT = $("[data-read-t]", box);
    var readN = $("[data-read-n]", box), readU = $("[data-read-u]", box), readA = $("[data-read-a]", box);
    var rest = [readK.textContent, readT.textContent, readN.textContent, readU.textContent, readA.textContent.trim(), readA.getAttribute("href")];

    var ctx = canvas.getContext("2d"), still = document.createElement("canvas"), pen = still.getContext("2d");
    var shots = [], lights = [], months = [], houses = [], rated = [], end = 0, eve = null;   // eve: the light of the new year
    var W = 0, H = 0, dpr = 1, cell = 10, ground = 0, x0 = 0, xw = 0, rows = 0, wide = false, stop = 0, words = [];
    var col = {}, night = true;
    var head = 0, next = 0, playing = false, eager = false, ran = false, woken = !motion, wokenAt = 0;    // head: where in the year the sky stands
    var live = [], picked = null, only = null, toy = 0, dirty = true, raf = 0, last = 0, visible = true, shown = -1, held = 0;

    /* ---------- the year, laid out across ---------- */
    function rating(day) {                               // between two ratings a straight line, nothing before the first
      var d = yearDay(day), a = null;
      for (var i = 0; i < rated.length; i++) {
        var b = rated[i], bd = yearDay(b[0]);
        if (d < bd) return a ? a[1] + (b[1] - a[1]) * (d - yearDay(a[0])) / (bd - yearDay(a[0])) : null;
        a = b;
      }
      return a[1];
    }
    function plan(data) {
      var from = 0;
      rated = data.rated;
      months = ROOM.map(function (r, i) { var m = { from: from, len: r, pace: r / SECONDS[i], shots: [] }; from += r; return m; });
      end = from;
      data.shots.forEach(function (s) { months[monthOf(s[0])].shots.push(s); });
      months.forEach(function (m, i) {
        // a month with few shots keeps its days evenly wide, a busy one gives its room to the shots
        var days = LENGTH[i], all = m.shots.length, even = clamp(1 - all / 60, 0.35), done = 0;
        function at(d, k) { return m.from + m.len * (even * d / days + (all ? (1 - even) * k / all : 0)); }
        for (var d = 1; d <= days; d++) {
          var day = dayOf(i, d), today = m.shots.filter(function (s) { return s[0] === day; });
          var a = at(d - 1, done), b = at(d, done + today.length);
          today.forEach(function (s, k) {
            var shot = { at: a + (b - a) * (k + 0.5) / today.length, day: day, data: s, dark: s[1] === "f" };
            if (!shot.dark) { shot.piece = pieceOf(s); shot.net = !!s[6]; lights.push(shot); }
            shots.push(shot);
          });
          done += today.length;
          if (data.commits[day]) houses.push({ a: a, b: b, pace: m.pace, n: Math.ceil(data.commits[day] / 10), squares: [] });
        }
      });
      lights.push(eve = { at: end, day: "12-31", piece: "queen", wait: motion });
    }

    /* ---------- where everything stands, for the size the sky has ---------- */
    function colours() {
      var cs = getComputedStyle(document.documentElement);
      function v(n) { return cs.getPropertyValue(n).trim(); }
      night = document.documentElement.getAttribute("data-theme") !== "day";
      col = { lumen: "rgb(" + v("--lumen-rgb") + ")", violet: "rgb(" + v("--violet-rgb") + ")", ink: v("--ink"), muted: v("--muted"), line: v("--line-2"), house: v("--dim"), mono: v("--mono") };
      dirty = true;
    }
    function colourOf(light) { return light.piece === "king" || light === eve ? col.ink : light.net ? col.violet : col.lumen; }
    function colAt(t) { return Math.round((x0 + xw * t / end) / cell); }
    function rowAt(elo) { return Math.round(rows * (0.11 + 0.83 * (elo - 1800) / 2064)); }

    function size() {
      var s = stage.getBoundingClientRect(), a = axis.getBoundingClientRect(), b = box.getBoundingClientRect();
      if (s.width < 40 || s.height < 40) return false;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = s.width; H = s.height;
      [canvas, still].forEach(function (c) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); });
      ground = Math.round(a.top - s.top); x0 = a.left - s.left; xw = a.width;
      cell = Math.round(clamp(Math.min(xw / 122, ground / 62), 5, 12));
      // on a wide window the sky begins under the header and the words stand in it
      wide = b.top < s.bottom;
      rows = Math.floor((ground - (wide ? 84 : 10)) / cell);
      stop = wide ? b.left - s.left - 24 : x0 + xw;
      words = !wide ? [] : $$("h1, p", copy).map(function (n) {
        var r = n.getBoundingClientRect();
        return [(r.left - s.left) / cell - 2, (r.right - s.left) / cell + 2, (ground - r.bottom + s.top) / cell - 2, (ground - r.top + s.top) / cell + 2];
      });
      place();
      dirty = true;
      return true;
    }
    // each light takes the square that lies farthest from the lights before it, close to its own height and off the words
    function place() {
      var rand = rng(2026), done = [], high = {};
      lights.forEach(function (l) {
        var elo = rating(l.day), c = colAt(l.at), best = -2;
        if (l === eve) { l.col = colAt(end) + (wide ? 2 : -1); l.row = Math.round(rows * 0.99) - (wide ? 0 : 3); return; }
        for (var k = 0; k < 18; k++) {
          var r = Math.round(elo === null ? rows * (0.05 + 0.17 * rand()) : rowAt(elo) + (rand() - 0.5) * rows * 0.14);
          var tc = c + Math.round((rand() - 0.5) * 4), near = 99;
          for (var i = done.length - 1; i >= 0 && i > done.length - 60; i--) near = Math.min(near, Math.hypot(done[i].col - tc, done[i].row - r));
          if (words.some(function (w) { return tc > w[0] && tc < w[1] && r > w[2] && r < w[3]; })) near = -1;
          if (near > best) { best = near; l.col = tc; l.row = Math.max(3, r); }
        }
        done.push(l);
      });
      houses.forEach(function (h) {                      // a day's commits are built up where the houses are lowest
        var a = colAt(h.a), b = Math.max(a, colAt(h.b) - 1);
        h.squares = [];
        for (var k = 0; k < h.n; k++) {
          var at = a, lean = Math.floor((high[a] || 0) / 5);
          for (var c = a - lean; c <= b + lean; c++) if ((high[c] || 0) + rand() * 1.6 < (high[at] || 0)) at = c;
          high[at] = (high[at] || 0) + 1;
          h.squares.push([at, high[at] - 1, rand()]);
        }
      });
    }

    /* ---------- drawing ---------- */
    function square(g, c, r, alpha) {
      if (alpha <= 0.01) return;
      var gap = cell > 7 ? 1 : 0.5;
      g.globalAlpha = Math.min(1, alpha);
      g.fillRect(c * cell + gap, ground - (r + 1) * cell + gap, cell - 2 * gap, cell - 2 * gap);
    }
    function reachOf(piece, i) {
      var r = MOVES[piece].reach;
      if (r.length) return r[i];
      return r > 3 ? Math.max(3, Math.round(r * clamp(rows / 62, 0.55, 1))) : r;
    }
    function eachSquare(piece, fn) {                     // fn(columns, rows, step, steps)
      fn(0, 0, 0, 1);
      MOVES[piece].ways.forEach(function (w, i) {
        for (var k = 1, n = reachOf(piece, i); k <= n; k++) fn(w[0] * k, w[1] * k, k, n);
      });
    }
    // what stands still: the lines of the ratings, the houses, the light that each firework left
    function drawStill(upTo) {
      pen.setTransform(dpr, 0, 0, dpr, 0, 0);
      pen.clearRect(0, 0, W, H);
      pen.font = "11px " + col.mono;
      pen.textAlign = "right";
      [2000, 2500, 3000, 3500].forEach(function (elo) {  // a line begins where the year crossed it
        var i = 1;
        while (rated[i][1] < elo) i++;
        var a = rated[i - 1], b = rated[i], d = yearDay(a[0]) + (elo - a[1]) / (b[1] - a[1]) * (yearDay(b[0]) - yearDay(a[0])), m = 0;
        while (d >= LENGTH[m]) d -= LENGTH[m++];
        var x = x0 + xw * (months[m].from + months[m].len * d / LENGTH[m]) / end, y = ground - rowAt(elo) * cell + 0.5;
        var to = elo < 3000 ? stop : x0 + xw;            // the lower ones end before the words on the right
        if (x > x0 + xw * upTo / end) return;
        pen.globalAlpha = 1; pen.strokeStyle = col.line; pen.lineWidth = 1;
        pen.setLineDash([1, 5]);
        pen.beginPath(); pen.moveTo(x, y); pen.lineTo(to, y); pen.stroke();
        pen.setLineDash([]);
        pen.globalAlpha = 0.8; pen.fillStyle = col.muted;
        pen.fillText(String(elo), to, y - 5);
      });
      houses.forEach(function (h) {
        if (h.a > upTo) return;
        h.squares.forEach(function (q) {
          var lit = q[2] > 0.7;
          pen.fillStyle = lit ? col.lumen : col.house;
          square(pen, q[0], q[1], lit ? 0.55 : 0.34 + q[2] * 0.3);
        });
      });
      lights.forEach(function (l) {
        if (l.at > upTo || l.wait) return;
        var full = only && l.piece !== only ? 0.14 : 1, arms = l === eve ? 4 : { rook: 1, queen: 2 }[l.piece] || 0;
        pen.fillStyle = colourOf(l);
        eachSquare(l.piece, function (c, r, k) { if (k <= arms) square(pen, l.col + c, l.row + r, (k ? 0.42 / k : 0.95) * full); });
      });
    }

    // one firework at `t` seconds: it climbs, bursts along its piece's moves, and its squares fall. false when it is over
    function drawLive(f, t) {
      var k, c, r;
      if (t < f.climb) {
        var p = t / f.climb, q = 1 - (1 - p) * (1 - p);
        ctx.fillStyle = f.dark ? col.muted : col.ink;
        for (k = 0; k < 9 && q - k * 0.028 > 0; k++) {
          var s = f.path(q - k * 0.028);
          square(ctx, s[0], s[1], (f.dark ? 0.5 : 0.95) * Math.pow(0.7, k));
        }
        return true;
      }
      t -= f.climb;
      if (f.dark) {                                      // it did not light: it goes out on the way down
        ctx.fillStyle = col.muted;
        square(ctx, f.col, f.row - Math.floor(16 * t * t), 0.45 * (1 - t / 0.7));
        return t < 0.7;
      }
      if (f.light && f.light.wait) { f.light.wait = false; dirty = true; }
      var far = reachOf(f.piece, 0), around = far + 5, small = far < 3, flash = Math.exp(-t / (small ? 0.14 : 0.24));
      if (night) ctx.globalCompositeOperation = "lighter";
      if (flash > 0.02) {                                // the flash lights the air, by night, and the board behind it
        if (night) {
          var x = (f.col + 0.5) * cell, y = ground - (f.row + 0.5) * cell, glow = around * 1.5 * cell, air = ctx.createRadialGradient(x, y, 0, x, y, glow);
          air.addColorStop(0, f.colour); air.addColorStop(1, "transparent");
          ctx.globalAlpha = (small ? 0.1 : 0.24) * flash;
          ctx.fillStyle = air;
          ctx.fillRect(x - glow, y - glow, 2 * glow, glow + Math.min(glow, ground - y));
        }
        ctx.fillStyle = f.colour;
        for (c = -around; c <= around; c++) for (r = Math.max(-around, -f.row); r <= around; r++) {
          if ((c + r + f.col + f.row) % 2 === 0) square(ctx, f.col + c, f.row + r, 0.32 * flash * (1 - Math.hypot(c, r) / around));
        }
      }
      var fade = MOVES[f.piece].fade, tick = Math.floor(t * 22), ring = f.piece === "king" ? 0.4 : 1;    // January's releases go up as a crowd
      eachSquare(f.piece, function (dc, dr, step, steps) {
        var age = t - 0.4 * (1 - Math.pow(1 - step / (steps + 0.4), 0.55));
        if (age < 0) return;
        if (age > fade && (dc * 31 + dr * 17 + tick * 7 & 3) === 0) return;    // it glitters as it goes out
        var fall = Math.floor(8 * Math.pow(Math.max(0, age - 0.34), 2));
        ctx.fillStyle = f.colour;
        square(ctx, f.col + dc, Math.max(0, f.row + dr - fall), (step ? ring : 1) * (age < 0.1 ? 1 : Math.exp(-(age - 0.1) / fade)));
        if (!night) return;
        ctx.fillStyle = col.ink;
        if (age < 0.22) square(ctx, f.col + dc, f.row + dr - fall, (step ? ring : 1) * 0.85 * (1 - age / 0.22));
        if (step === steps && far > 5 && age > 0.12 && age < 0.5) {             // the far ends of a large one crackle
          ASLANT.forEach(function (w, i) { if ((tick + i) % 2) square(ctx, f.col + dc + w[0], f.row + dr + w[1], 0.7 * (1 - age / 0.5)); });
        }
      });
      ctx.globalCompositeOperation = "source-over";
      return t < 1.2 + 1.6 * fade;
    }

    function launch(f) {                                 // light, dark, piece, colour, col, row, from, later
      if (!motion) return;
      var from = f.from, c = f.col, r = f.row, top = from && Math.max(r, from[1]) + rows * 0.2;
      f.born = performance.now() + (f.later || 0);
      f.climb = from ? 1.1 : 0.42 + 0.5 * r / rows;
      f.path = from ? function (q) {                     // in an arc
        var a = (1 - q) * (1 - q), b = 2 * q * (1 - q);
        return [Math.round(a * from[0] + b * (from[0] * 0.45 + c * 0.55) + q * q * c), Math.round(a * from[1] + b * top + q * q * r)];
      } : function (q) { return [c, Math.round(q * r)]; };
      live.push(f);
      ask();
    }
    function send(l) { launch({ light: l, piece: l.piece, colour: colourOf(l), col: l.col, row: l.row }); }

    function drawPicked() {
      var l = picked, x = (l.col + 0.5) * cell;
      ctx.globalAlpha = 1; ctx.strokeStyle = col.line; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, ground - l.row * cell); ctx.lineTo(x, ground); ctx.stroke();
      ctx.fillStyle = colourOf(l);
      eachSquare(l.piece, function (c, r, k, n) { square(ctx, l.col + c, l.row + r, k ? 0.85 - 0.6 * k / n : 1); });
      ctx.fillStyle = col.ink;
      square(ctx, l.col, l.row, 1);
    }

    function frame(ms) {
      raf = 0;
      if (!visible || !W) return;
      // a frame's time is that of its beginning, so right after a click it can lie before the click
      var dt = clamp((ms - last) / 1000, 0, 0.06), upTo;
      last = ms;
      if (playing) advance(dt, ms);
      upTo = head;
      if (!woken) {                                      // on arrival the year's lights come up from January on
        wokenAt = wokenAt || ms;
        var p = (ms - wokenAt) / 1500;
        woken = p >= 1;
        if (!woken) upTo = end * p * p * (3 - 2 * p);
        dirty = true;
      }
      if (dirty) { drawStill(upTo); dirty = false; }
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = 1;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(still, 0, 0);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (playing) houses.forEach(function (h) {         // work throws sparks
        var age = (head - h.a) / h.pace;
        if (age < 0 || age > 0.5) return;
        ctx.fillStyle = col.ink;
        h.squares.forEach(function (q) { square(ctx, q[0], q[1] + Math.floor(age * 8 * q[2]), 0.9 * (1 - age / 0.5)); });
      });
      live = live.filter(function (f) { var t = (ms - f.born) / 1000; return t < 0 || drawLive(f, t); });
      if (picked) drawPicked();
      if (playing || live.length || !woken) ask();
    }
    function ask() { if (!raf) raf = requestAnimationFrame(frame); }

    /* ---------- what is read beside it ---------- */
    function read(k, t, n, u, a, href) {
      readK.textContent = k; readT.textContent = t; readN.textContent = n; readU.textContent = u;
      readA.hidden = !a;
      if (a) { $("span", readA).textContent = a; readA.href = href; }
    }
    function readRest() { read.apply(null, rest); }
    function readLight(l) {
      var s = l.data;
      if (l === eve) read("1 January 2027", "The one more square of light", "2027", "Happy new year!");
      else if (s[1] === "r") read(dateOf(l.day) + ", a release", "Version", s[2].slice(1), "a king", "On GitHub", "https://github.com/changcheng967/Luminex/releases/tag/" + s[2]);
      else read(dateOf(l.day) + (s[6] ? ", a network" : ", a test that passed"), s[5], signed(s[3]), "+- " + s[4].toFixed(2) + " Elo, a " + l.piece, "Test " + s[2], "https://bench.luminexchess.com/test/" + s[2] + "/");
    }
    function readMonth(m, day) {                         // the month's own heading, and the newest rating of that day: from the start on the month's first, which the heading may be about
      var r = null;
      rated.forEach(function (x) { if (x[0] <= day || monthOf(x[0]) === m && (!r || monthOf(r[0]) < m)) r = x; });
      read(MONTHS[m], $('[data-month="' + (m + 1) + '"] h3 span').textContent, r ? (r[2] ? "" : "about ") + r[1] : "not rated yet",
           r ? (r[2] ? "+- " + r[2] + ", " : "") + "rated on " + dateOf(r[0]) : "");
    }

    /* ---------- the show ---------- */
    function monthAt(t) { var m = 11; while (months[m].from > t) m--; return m; }
    function mark() {                                    // the slider, and the month that is on
      var m = head < end ? monthAt(head) : -1;
      range.value = Math.round(head * 100);
      if (m === shown) return;
      if (shown >= 0) marks.children[shown].classList.remove("is-now");
      if (m >= 0) marks.children[m].classList.add("is-now");
      shown = m;
      held = 0;
    }
    function advance(dt, ms) {
      head = Math.min(end, head + dt * months[monthAt(head)].pace);
      mark();
      while (next < shots.length && shots[next].at <= head) {
        var s = shots[next++];
        if (s.dark) { launch({ dark: true, col: colAt(s.at), row: Math.round(rowAt(rating(s.day)) * (0.5 + 0.35 * (s.at * 97 % 1))) }); continue; }
        s.wait = true;
        send(s);
        if (ms > held && (s.piece === "queen" || s.piece === "rook")) { readLight(s); held = ms + 1600; }    // the large ones are named, each for a moment
      }
      dirty = true;
      if (head >= end) { midnight(); return; }
      var m = shown, seen = next && monthOf(shots[next - 1].day) === m;
      if (ms > held) readMonth(m, seen ? shots[next - 1].day : dayOf(m, 0));
      var left = (months[m].from + months[m].len - head) / months[m].pace;
      for (var i = m + 1; i < 12; i++) left += SECONDS[i];
      left = Math.ceil(left);
      long.textContent = left + (left === 1 ? " second" : " seconds") + " to midnight";
    }
    function midnight() {                                // the year turns: one queen for each lit square of 2027
      playing = false;
      copy.classList.remove("is-2026");
      for (var i = 0; i < 9; i++) {
        launch({ piece: "queen", colour: [col.lumen, col.violet, col.ink][i % 3], later: 500 + i * 170,
                 col: Math.round((0.1 + 0.8 * (i * 4 % 9) / 8) * W / cell), row: Math.round(rows * (0.5 + 0.3 * (i * 5 % 9) / 8)) });
      }
      mark(); readRest(); label();
      long.textContent = "Happy new year!";
    }
    function label() {
      say.textContent = playing ? "Pause" : head < end ? "Go on" : ran ? "Launch it again" : "Launch the year";
      icon.setAttribute("href", playing ? "#i-pause" : "#i-play");
    }
    function play() {
      if (!end) { eager = !eager; return; }              // pressed before the year's data is here: it starts with them
      playing = !playing;
      if (playing) {
        if (head >= end) { head = 0; next = 0; live = []; }
        picked = null; woken = true; ran = true; held = 0;
        eve.wait = true;
        copy.classList.add("is-2026", "is-midnight");
        var foot = wide ? axis : box;                    // the whole sky in view, with the words that stand under it on a phone
        if (foot.getBoundingClientRect().bottom > window.innerHeight) foot.scrollIntoView({ block: "end" });
        last = performance.now();
        ask();
      }
      label();
    }

    /* ---------- by hand ---------- */
    function pick(l) {
      if (picked === l) return;
      picked = l;
      if (l) readLight(l); else readRest();
      if (l) canvas.setAttribute("data-press", ""); else canvas.removeAttribute("data-press");    // the pointer grows over what can be pressed
      ask();
    }
    function nearest(e, within) {
      var r = canvas.getBoundingClientRect(), x = (e.clientX - r.left) / cell - 0.5, y = (ground - e.clientY + r.top) / cell - 0.5, best = null, d = within / cell;
      lights.forEach(function (l) {
        var n = Math.hypot(l.col - x, l.row - y);
        if (n < d && l.at <= head && !l.wait && (!only || l.piece === only)) { d = n; best = l; }
      });
      return best;
    }
    function jump(t, light) {                            // the year as it stood then: its newest light, or the month when that had none yet
      var l = light;
      playing = false; woken = true; live = []; picked = null;
      head = clamp(t, 0, end);
      next = 0;
      while (next < shots.length && shots[next].at <= head) next++;
      lights.forEach(function (o) { o.wait = false; if (!light && o.at <= head) l = o; });
      copy.classList.add("is-midnight");
      copy.classList.toggle("is-2026", head < end);
      mark(); label();
      if (head >= end) readRest();
      else if (l && monthOf(l.day) === shown) { pick(l); send(l); }
      else readMonth(shown, dayOf(shown, 0));
      range.setAttribute("aria-valuetext", head < end ? [readK.textContent, readT.textContent, readN.textContent, readU.textContent].filter(Boolean).join(", ") : "the whole year");
      dirty = true;
      ask();
    }
    function onKey(e) {
      var by = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key], page = { PageUp: 1, PageDown: -1 }[e.key], l = null;
      if (!by && !page) return;
      e.preventDefault();
      if (page) { var m = months[clamp((shown < 0 ? 12 : shown) + page, 0, 11)]; jump(m.from + m.len * 0.999); return; }
      lights.forEach(function (o) {
        if (by > 0 ? !l && o.at > head + 0.001 : o.at < head - 0.001) l = o;
      });
      if (l) jump(l.at, l);
    }

    function start(data) {
      plan(data);
      colours();
      head = end; next = shots.length;
      range.max = Math.round(end * 100);                 // the largest value first, or the value stops at the old one
      range.value = range.max;
      range.setAttribute("aria-valuetext", "the whole year");
      months.forEach(function (m, i) {
        var li = el("li", null, MONTHS[i].charAt(0));
        li.appendChild(el("span", null, MONTHS[i].slice(1, 3)));
        li.style.setProperty("--x", (m.from / end).toFixed(4));
        marks.appendChild(li);
      });
      function fit() { if (size()) ask(); }
      if ("ResizeObserver" in window) new ResizeObserver(fit).observe(stage); else window.addEventListener("resize", fit);
      fit();
      if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
      Lux.whileVisible(stage, function (on) { visible = on; last = performance.now(); ask(); });
      new MutationObserver(function () { colours(); ask(); }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

      canvas.addEventListener("pointermove", function (e) { if (e.pointerType === "mouse" && !playing) pick(nearest(e, 26)); });
      canvas.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse" && !playing) pick(null); });
      canvas.addEventListener("click", function (e) {
        var l = nearest(e, 30), r = canvas.getBoundingClientRect(), row = Math.floor((ground - e.clientY + r.top) / cell);
        if (!playing) pick(l);
        if (l) send(l);                                  // and on an empty place a firework of the visitor's own
        else if (row > 2) launch({ piece: PIECES[toy++ % 6], colour: col.ink, col: Math.floor((e.clientX - r.left) / cell), row: row });
      });
      range.addEventListener("input", function () { jump(range.value / 100); });
      range.addEventListener("keydown", onKey);
      key.addEventListener("click", function (e) {
        var b = e.target.closest("button");
        if (!b) return;
        only = only === b.dataset.kind ? null : b.dataset.kind;
        $$("button", key).forEach(function (o) { o.setAttribute("aria-pressed", String(o.dataset.kind === only)); });
        var all = only && !playing ? lights.filter(function (l) { return l.piece === only && l.at <= head; }) : [];
        all.forEach(function (l, i) { if (i % Math.ceil(all.length / 12) === 0) send(l); });
        dirty = true;
        ask();
      });
      // the year's last bit has just come on: it goes up and stands at the top of the year
      bit.addEventListener("animationstart", function (e) {
        if (e.animationName !== "yr-lit" || !W) return;
        var s = canvas.getBoundingClientRect(), b = bit.getBoundingClientRect();
        var c = Math.floor((b.left + b.width / 2 - s.left) / cell), r = Math.floor((ground - b.top - b.height / 2 + s.top) / cell);
        launch({ light: eve, piece: "queen", colour: col.lumen, col: eve.col, row: eve.row, from: r > 0 && r < rows ? [c, r] : [colAt(end / 2), 0] });
      });
      if (eager) play();
    }
    button.addEventListener("click", play);
    return start;
  }

  /* ---------- the days: as bright as the commits they brought ---------- */
  function days(box) {
    var line = $("[data-days-read]"), said = line.textContent, cells = {}, at = null;
    $$("[data-month]", box).forEach(function (mo) {
      var m = +mo.getAttribute("data-month") - 1, grid = $(".mo-days", mo);
      var first = (new Date(Date.UTC(2026, m, 1)).getUTCDay() + 6) % 7;         // weeks begin on Monday
      for (var i = 0; i < first; i++) grid.appendChild(el("i", "is-pad"));
      for (var d = 1; d <= LENGTH[m]; d++) {
        var c = el("i", dayOf(m, d) < "01-27" ? "is-before" : null);
        c._day = dayOf(m, d);
        c.style.setProperty("--i", first + d);
        cells[c._day] = c;
        grid.appendChild(c);
      }
      Lux.onVisible(mo, function () { mo.classList.add("is-in"); }, 0.2);
    });
    return function (data) {
      Object.keys(data.commits).forEach(function (day) {
        var n = data.commits[day];
        cells[day].classList.add(n < 5 ? "c1" : n < 15 ? "c2" : n < 35 ? "c3" : "c4");
      });
      function point(e) {
        var c = e.target._day ? e.target : null, n = c && data.commits[c._day];
        if (c === at) return;
        if (at) at.classList.remove("is-at");
        if (c) c.classList.add("is-at");
        at = c;
        line.textContent = !c ? said : dateOf(c._day) + ": " + (n ? n + (n === 1 ? " commit" : " commits") : c._day < "01-27" ? "before the first commit" : "no commit");
      }
      box.addEventListener("pointerover", point);
      box.addEventListener("click", point);
    };
  }

  /* ---------- the climb: CCRL's list, the strongest engine first ---------- */
  function climb(box) {
    var list = $(".cl-list", box), THEN = 500, NOW = 63;
    for (var n = 1; n <= 760; n++) {
      var c = el("i", n === NOW ? "is-now" : n === THEN ? "is-then" : n > NOW && n < THEN ? "is-between" : null);
      if (n <= THEN) c.style.setProperty("--i", THEN - n);                      // the light climbs from the August version's place
      list.appendChild(c);
    }
    Lux.onVisible(list, function () { box.classList.add("is-in"); }, 0.35);
  }

  /* ---------- the thank you: eight letters of eight bits, and every bit can be turned ---------- */
  function thanks(box) {
    var board = $("[data-ty-board]", box), lines = $$(".ty-list li", box), hex = $("[data-ty-hex]", box), said = $("[data-ty-say]", box);
    var letters = lines.map(function (li) { return $(".ty-l", li); }), cells = [], at = -1;
    var word = letters.map(function (l) { return l.textContent.charCodeAt(0); });
    for (var i = 0; i < 64; i++) {
      cells.push(el("i", (i >> 3) + i & 1 ? "is-dark" : null));
      cells[i].style.setProperty("--i", i);
      board.appendChild(cells[i]);
    }
    function paint() {
      cells.forEach(function (c, i) { c.classList.toggle("on", !!(word[i >> 3] >> 7 - i % 8 & 1)); });
      hex.textContent = "0x" + word.map(function (w) { return (w < 16 ? "0" : "") + w.toString(16).toUpperCase(); }).join("");
      letters.forEach(function (l, r) { l.textContent = word[r] > 32 && word[r] < 127 ? String.fromCharCode(word[r]) : "?"; });
    }
    function point(i) {
      at = i;
      cells.forEach(function (c, k) { c.classList.toggle("is-at", k === i); c.classList.toggle("is-row", i >= 0 && k >> 3 === i >> 3); });
      lines.forEach(function (li, r) { li.classList.toggle("is-row", i >= 0 && r === i >> 3); });
    }
    function flip(i) {
      board.classList.add("is-live");
      word[i >> 3] ^= 1 << 7 - i % 8;
      paint();
      said.textContent = "Row " + ((i >> 3) + 1) + " reads " + letters[i >> 3].textContent + " now";
    }
    paint();
    said.textContent = "The board as one number. Press a square to turn its bit.";
    said.setAttribute("aria-live", "polite");
    board.removeAttribute("aria-hidden");
    board.tabIndex = 0;
    board.setAttribute("role", "application");
    board.setAttribute("aria-label", "A board of 64 bits that spells THANKYOU. Arrow keys move, Enter turns a bit.");
    board.addEventListener("pointerover", function (e) { var i = cells.indexOf(e.target); if (i >= 0 && i !== at) point(i); });
    board.addEventListener("pointerleave", function () { point(-1); });
    board.addEventListener("blur", function () { point(-1); });
    board.addEventListener("click", function (e) { var i = cells.indexOf(e.target); if (i >= 0) { point(i); flip(i); } });
    board.addEventListener("keydown", function (e) {
      var by = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: 8, ArrowUp: -8 }[e.key];
      if (by) { e.preventDefault(); point(at < 0 ? 0 : clamp(at + by, 0, 63)); }
      else if ((e.key === "Enter" || e.key === " ") && at >= 0) { e.preventDefault(); flip(at); }
    });
    Lux.onVisible(board, function () { box.classList.add("is-in"); }, 0.3);
  }

  var year = $("[data-year]"), drawSky = sky(year), lightDays = days($("[data-days]"));
  climb($("[data-climb]"));
  thanks($("[data-thanks]"));
  fetch(year.getAttribute("data-src"), { credentials: "same-origin" })
    .then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); })
    .then(function (data) { lightDays(data); drawSky(data); },
          function () { document.body.classList.add("is-plain"); });            // without its data the page is its words
})();
