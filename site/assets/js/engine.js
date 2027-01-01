/* luminexchess.com: the engine page.
   - the search, one idea at a time: the tree stays in place while the six
     steps scroll past, and it shows what has been explained so far.
   - the network: one detail panel for the selected layer.
   - the speed bars grow when they come on screen.
   - the network's generations: what each adds arrives card by card.
   Without scripts the tree is complete and every text is in the page. */
(function () {
  "use strict";

  var Lux = window.Lux;
  if (!Lux) return;
  var $ = Lux.$, $$ = Lux.$$, motion = Lux.motion;

  (function scrolly() {
    var root = $("[data-scrolly]");
    if (!root || !motion) return;
    var fig = $("[data-fig]", root), steps = $$(".step", root), dots = $$(".step-dots a", root);
    var current = 0;
    function set(n) {
      if (n === current) return;
      current = n;
      for (var i = 1; i <= steps.length; i++) {      // s1..sN are the ideas shown so far, now-N the one in focus
        fig.classList.toggle("s" + i, i <= n);
        fig.classList.toggle("now-" + i, i === n);
      }
      steps.forEach(function (li, k) { li.classList.toggle("is-active", k + 1 === n); });
      dots.forEach(function (a, k) {
        if (k + 1 === n) a.setAttribute("aria-current", "step"); else a.removeAttribute("aria-current");
      });
    }
    function focus() {
      var mid = window.innerHeight * 0.52, best = 1, dist = 1e9;
      steps.forEach(function (li, k) {
        var r = li.getBoundingClientRect(), d = Math.abs((r.top + r.bottom) / 2 - mid);
        if (d < dist) { dist = d; best = k + 1; }
      });
      set(best);
    }
    root.classList.add("is-live");
    Lux.scene(root, { mode: "view", onUpdate: focus });
    window.addEventListener("resize", focus);
    focus();
  })();

  (function network() {
    var list = $("[data-net]"), panel = $("#net-detail");
    if (!list || !panel) return;
    var layers = $$(".net-layer", list);
    function select(li, quiet) {
      layers.forEach(function (l) { $(".net-btn", l).setAttribute("aria-pressed", l === li ? "true" : "false"); });
      var strong = document.createElement("strong");
      strong.textContent = $(".net-name", li).textContent + " (" + $(".net-size", li).textContent + "). ";
      panel.textContent = "";
      panel.appendChild(strong);
      panel.appendChild(document.createTextNode($(".net-text", li).textContent));
      if (motion && !quiet) {
        panel.classList.remove("is-swap");
        void panel.offsetWidth;
        panel.classList.add("is-swap");
      }
    }
    layers.forEach(function (li) {
      $(".net-btn", li).addEventListener("click", function () { select(li); });
    });
    list.classList.add("is-live");
    select(layers[1], true);
  })();

  // the speed, felt: what the card's own figure of nodes a second adds up to while the page is open
  (function live() {
    var wrap = $("[data-live]"), out = wrap && $("[data-live-nodes]", wrap), fig = $(".speed-fig");
    if (!wrap || !out || !motion) return;
    var rate = (fig ? parseFloat(fig.textContent) : 1) * 1e6, start = performance.now(), raf = 0, on = false;
    function tick(now) {
      raf = 0;
      if (!on) return;
      out.textContent = Math.floor((now - start) / 1000 * rate).toLocaleString("en-US");
      raf = requestAnimationFrame(tick);
    }
    wrap.hidden = false;
    Lux.whileVisible(wrap, function (vis) { on = vis; if (on && !raf) raf = requestAnimationFrame(tick); }, 0);
  })();

  // the runs behind main's network, drawn from the page's own tables: each run a band along the
  // steps, a seam of light where each pass over its data ends, and the SPRT gains as a staircase above.
  // A table is a line of runs that counts from 0. The newest stands first on the page and is drawn last, after a gap
  (function lineage() {
    var fig = $("[data-lineage]"), svg = fig && $("svg", fig), read = fig && $("[data-lineage-read]", fig);
    if (!fig || !svg) return;
    var SVGNS = "http://www.w3.org/2000/svg";
    function num(s) { return +String(s).replace(/[^0-9.]/g, ""); }
    function N(v) { return v.toLocaleString("en-US"); }
    var elo = {};
    $$("#next-network tbody tr").forEach(function (tr) {
      var th = $("th", tr), td = $("td[data-th=Elo]", tr);
      if (th && td) elo[th.textContent.trim()] = td.textContent.trim();
    });
    // rows of one data-group are the parts of one run: data-elo names its network where that is not its first part's, and
    // data-beside the one finished beside it, which the line climbs by first, at the end of the first part or at the
    // steps in data-beside-at
    var runs = [], lines = [], end = 0, PARTS = ["", "one part", "two parts", "three parts", "four parts", "five parts"];
    $$(".phases:not(.steps) .phases-table").reverse().forEach(function (table, k) {
      var line = { k: k, from: end, steps: 0 };                             // from: the steps of the lines before it
      $$("tbody tr", table).forEach(function (tr) {
        var name = $("th", tr).textContent.trim(), steps = $("td[data-th=Steps]", tr).textContent.split(" to ");
        if (/quantization|rounding/.test(name) || steps.length < 2) return;
        var id = name.split(",")[0], group = tr.getAttribute("data-group"), last = runs[runs.length - 1];
        var shown = $("td[data-th='Positions shown']", tr).textContent.trim(), passes = $("td[data-th=Passes]", tr).textContent.trim();
        var part = { a: num(steps[0]), b: num(steps[1]), shown: num(shown), passes: num(passes) };
        line.steps = part.b;
        if (group && last && last.group === group) { last.b = part.b; last.parts.push(part); last.rows.push(tr); return; }
        runs.push({ name: group || id, group: group, line: line, a: part.a, b: part.b, parts: [part], rows: [tr], shown: shown,
                    from: $("td[data-th='Drawn from']", tr).textContent.trim(),
                    passesText: passes,                                    // "9.0", or "about 14" where the data is counted from samples
                    elo: elo[tr.getAttribute("data-elo") || id + "q"] || "", beside: elo[tr.getAttribute("data-beside")] || "",
                    besideAt: num(tr.getAttribute("data-beside-at")) || part.b });
      });
      end += line.steps;
      lines.push(line);
    });
    if (!runs.length) return;
    var W = 1000, H = 256, L = 18, R = 18, gap = 26, base = 170, band = 34, small = false, lit = runs.length - 1;
    function x(line, steps) { return L + line.k * gap + (W - L - R - gap * (lines.length - 1)) * (line.from + steps) / end; }
    function make(tag, attrs, cls, parent) {
      var n = document.createElementNS(SVGNS, tag);
      for (var k in attrs) n.setAttribute(k, attrs[k]);
      if (cls) n.setAttribute("class", cls);
      (parent || svg).appendChild(n);
      return n;
    }
    // the staircase: each network's SPRT against the one before, added up from gen768s_03q
    var total = 0, count = 0;
    runs.forEach(function (r) {
      r.climbs = [];
      if (r.beside) r.climbs.push({ at: r.besideAt, elo: r.beside, first: true });
      if (r.elo) r.climbs.push({ at: r.b, elo: r.elo });
      r.climbs.forEach(function (c) { c.gain = parseFloat(c.elo) || 0; total += c.gain; c.sum = total; c.k = count++; });
    });
    function y(e) { return base - 22 - (base - 56) * e / total; }
    // drawn to the width it gets, so that its words keep their size on a phone, with shorter ones there and more
    // height, since the runs are narrow and the gains need room on both sides of the line
    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var wide = svg.clientWidth || 1000;
      small = wide < 640;
      W = Math.max(300, Math.min(1000, Math.round(wide))); L = R = small ? 4 : 18; gap = small ? 10 : 26;
      base = small ? 184 : 170; H = base + 86;
      svg.setAttribute("viewBox", "0 0 " + W + " " + H);
      var stair = "M" + x(lines[0], 0) + " " + y(0);
      runs.forEach(function (r) {
        r.climbs.forEach(function (c) {
          var at = x(r.line, c.at).toFixed(1);
          stair += "L" + at + " " + y(c.sum - c.gain).toFixed(1) + "L" + at + " " + y(c.sum).toFixed(1);
        });
      });
      make("path", { d: stair }, "lg-stair");
      runs.forEach(function (r, i) {
        var g = make("g", { "data-run": i }, "lg-run"), x0 = x(r.line, r.a), x1 = x(r.line, r.b);
        g.style.setProperty("--i", i);
        make("rect", { x: x0 + 1, y: base, width: Math.max(2, x1 - x0 - 2), height: band, rx: small ? 2 : 4 }, "lg-band", g);
        r.parts.forEach(function (part) {
          var pass = (x(r.line, part.b) - x(r.line, part.a)) / part.passes;
          for (var p = 1; p < part.passes; p++) {
            var sx = x(r.line, part.a) + pass * p;
            if (sx > x1 - 2) break;                                         // a pass that ends with the run ends at its edge
            make("line", { x1: sx, x2: sx, y1: base + 6, y2: base + band - 6 }, "lg-seam", g).style.strokeWidth = Math.min(1.5, pass * 0.45);
          }
        });
        var edge = small && !i;                                             // the first run's name begins at the edge there, clear of the second's
        make("text", { x: edge ? 0 : (x0 + x1) / 2, y: base + band + 22, "text-anchor": edge ? "start" : "middle" }, "lg-name", g).textContent =
          r.name.replace("gen768t_0", i || W < 900 ? "" : "run ").replace("gen768u_01", "V6");
        r.climbs.forEach(function (c) {
          // left of its step and above the line, or from the edge where there is no room. On a phone every second one goes
          // under the line, and the last ends at the edge
          var at = x(r.line, c.at), to = small && c.k === count - 1 ? [at + R, -9, "end"] : small && c.k % 2 === 0 ? [at + 5, 13, "start"] : c.first ? [at + 6, -5, "start"] : at > 60 ? [at - 4, -9, "end"] : [0, -9, "start"];
          make("text", { x: to[0], y: y(c.sum) + to[1], "text-anchor": to[2] }, "lg-gain", g).textContent = c.elo.split(" ")[0];
        });
        make("rect", { x: x0, y: 0, width: x1 - x0, height: H }, "lg-hit", g);
      });
      var every = small ? 4e6 : 2e6;                                        // a mark every so many steps, as far as each line goes
      lines.forEach(function (line) {
        for (var s = 0; s <= line.steps; s += every) {
          make("text", { x: x(line, s), y: H - 2, "text-anchor": s ? "middle" : "start" }, "lg-axis").textContent =
            !s ? (W < 800 || line.k ? "0" : "step 0") : s / 1e6 + "M" + (small || line.k || s + every <= line.steps ? "" : " steps");
        }
      });
      $$(".lg-run", svg).forEach(function (g, i) {
        g.addEventListener("pointerenter", function () { say(i); });
        g.addEventListener("click", function () { say(i); });
      });
      say(lit);
    }
    function say(i) {
      var r = runs[i];
      lit = i;
      $$(".lg-run", svg).forEach(function (g, k) { g.classList.toggle("is-on", k === i); });
      runs.forEach(function (o, k) { o.rows.forEach(function (row) { row.classList.toggle("is-lit", k === i); }); });
      var many = r.parts.length > 1, shown = r.parts.reduce(function (t, p) { return t + p.shown; }, 0);
      if (read) read.textContent = r.name + ": steps " + N(r.a) + " to " + N(r.b) + (many ? " in " + PARTS[r.parts.length] + ", " + shown.toFixed(2) + " billion" : ", " + r.shown) + " positions shown" +
        (many ? "" : ", " + r.passesText + " passes over " + r.from.replace(/^.*: /, "").replace(/ positions$/, "") + " positions") +
        (r.elo ? ", and its network scored " + r.elo + " Elo against the one before" : "") + ".";
    }
    fig.classList.add("is-live");
    draw();
    var wait = 0, was = svg.clientWidth;
    window.addEventListener("resize", function () {
      clearTimeout(wait);
      wait = setTimeout(function () { if (svg.clientWidth !== was) { was = svg.clientWidth; draw(); } }, 150);
    });
    if (motion) Lux.onVisible(fig, function () { fig.classList.add("is-drawn"); }, 0.3);
    else fig.classList.add("is-drawn");
  })();
})();
