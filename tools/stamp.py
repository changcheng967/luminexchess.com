"""Stamp the shared parts into every page of the site, and check the pages.

    python -I tools/stamp.py site

The site has no build step: every file under site/ is served as it is. This tool
only keeps the parts that repeat in step. A page marks a region with a pair of
comments and the tool rewrites what is between them:

    <!-- @header -->  ...  <!-- /@header -->

Regions:
    sprite, header, footer   from tools/parts/*.html (the header marks the
                             current page's link with aria-current)
    pieces                   the 32 pieces of the starting position
    tests-strip              the small "every test" chart on the home page
    tests-filters            the filter buttons on the tests page, with counts
    tests-rows               the full test record on the tests page
    gauntlet                 the gauntlet figure on the home page: the rating, how
                             it was measured, and a row for every opponent
    lists                    the card "On independent lists" in "Where it stands": what
                             CCRL 40/15 and the Computer Chess Index say about the release
    lichess                  the card "In public, on Lichess" in "Where it stands": the
                             bot account's last game, ratings and record, as read last
The three tests-* regions are drawn from site/assets/data/tests.json, the gauntlet
from site/assets/data/gauntlet.json (written by tools/bench_update.py --gauntlet N),
the lists card from site/assets/data/ccrl.json and cci.json (tools/bench_update.py
--ccrl and --cci), the Lichess card from site/assets/data/lichess.json (tools/lichess.py).

Values: inside a sentence, <!--@g:rating-->3471 +- 16<!--/@g:rating--> is filled from
gauntlet.json as well, so the pages and the footer quote the newest gauntlet without
an edit. Keys: rating, n, e, games, day, count, tc, list, network.

After stamping it checks every page for what the Content Security Policy would
block (inline styles, inline scripts) and for local links that lead nowhere, and
exits with status 1 if it finds any. It also keeps sitemap.xml's dates in step:
a page that differs from the last commit is dated today, any other page by the
commit that last touched it.
"""
import datetime
import html
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = os.path.join(HERE, "parts")
BENCH = "https://bench.luminexchess.com/test/%d/"

STATUS = {                      # each status with its icon and the word the filter uses
    "pass": ("i-check", "Passed"),
    "fail": ("i-cross", "Failed"),
    "merged": ("i-merge", "Merged anyway"),
    "stop": ("i-stop", "Stopped"),
}


def esc(s):
    return html.escape(str(s), quote=True)


def num(v):
    """A coordinate without trailing zeros."""
    return ("%.2f" % v).rstrip("0").rstrip(".")


# ---------------------------------------------------------------- regions

def region_part(name):
    with open(os.path.join(PARTS, name + ".html"), encoding="utf-8") as fh:
        return fh.read().rstrip("\n")


def region_header(page_url):
    text = region_part("header")
    # the link to the page being stamped is the current one
    text = text.replace('<a href="%s">' % page_url, '<a href="%s" aria-current="page">' % page_url)
    return text.replace('hdr-get" href="%s">' % page_url, 'hdr-get" href="%s" aria-current="page">' % page_url)


def region_pieces(indent):
    back = "RNBQKBNR"
    rows = []
    for x, p in enumerate(back):
        rows.append(("b", p, x, 0))
    for x in range(8):
        rows.append(("b", "P", x, 1))
    for x in range(8):
        rows.append(("w", "P", x, 6))
    for x, p in enumerate(back):
        rows.append(("w", p, x, 7))
    out = []
    for colour, p, x, y in rows:
        sq = "abcdefgh"[x] + str(8 - y)
        out.append('%s<svg class="pc %s x%d y%d" data-p="%s%s" data-sq="%s" viewBox="0 0 45 45" aria-hidden="true" focusable="false"><use href="#p-%s"/></svg>'
                   % (indent, colour, x, y, colour, p, sq, p))
    return "\n".join(out)


def bar_path(x, w, y0, y1, r=4.0):
    """A bar from the baseline y0 to the value y1: round at the value, square at the baseline."""
    r = min(r, abs(y1 - y0), w / 2)
    s = 1 if y1 < y0 else -1          # +1: the bar rises
    return "M%s %sV%sQ%s %s %s %sH%sQ%s %s %s %sV%sZ" % (
        num(x), num(y0), num(y1 + s * r), num(x), num(y1), num(x + r), num(y1),
        num(x + w - r), num(x + w), num(y1), num(x + w), num(y1 + s * r), num(y0))


def region_tests_strip(data, indent):
    tests = sorted(data["tests"], key=lambda t: t["test"])
    lo, hi = data["axis"]["min"], data["axis"]["max"]
    # A bar a 24px column, so a finger can pick one: the drawing is as wide as its bars need and
    # home.css gives it that width in pixels (L + R + 24 a bar), so it is drawn at its own scale,
    # 250px high, and scrolls sideways in a frame narrower than that.
    slot, L, R, T, B, H = 24, 44, 8, 14, 34, 250
    W = L + R + slot * len(tests)
    ph = H - T - B
    bw = min(13.0, slot - 8)

    def y(v):
        return T + (hi - max(lo, min(hi, v))) * ph / (hi - lo)

    o = []
    a = o.append
    a('<div class="strip-scroll">')
    a('  <svg class="strip-svg" viewBox="0 0 %d %d" role="group" aria-label="Every SPRT, oldest first. Each bar links to its row in the full record.">' % (W, H))
    a('    <g class="strip-grid" aria-hidden="true">')
    for v in range(lo, hi + 1, 40):
        cls = ' class="is-zero"' if v == 0 else ""
        a('      <line%s x1="%d" x2="%d" y1="%s" y2="%s"/>' % (cls, L, W - R, num(y(v)), num(y(v))))
        label = "0" if v == 0 else ("+%d" % v if v > 0 else "-%d" % -v)
        a('      <text x="%d" y="%s" text-anchor="end">%s</text>' % (L - 10, num(y(v) + 4), label))
    # the labels of the two ends: home.js hides the one whose end is scrolled out of the frame
    a('      <text class="strip-end is-first" x="%d" y="%d">Test %d</text>' % (L, H - 8, tests[0]["test"]))
    a('      <text class="strip-end is-last" x="%d" y="%d" text-anchor="end">Test %d</text>' % (W - R, H - 8, tests[-1]["test"]))
    a("    </g>")
    for i, t in enumerate(tests):
        cx = L + slot * (i + 0.5)
        x0 = cx - bw / 2
        top, bot = t["elo"] + t["ci"], t["elo"] - t["ci"]
        label = "Test %d, %s: %s Elo over %s games. %s." % (
            t["test"], t["title"], t["text"], "{:,}".format(t["games"]), t["label"])
        a('    <a class="sbar is-%s%s" href="/tests/#t%d" aria-label="%s" data-test="%d" data-title="%s" data-text="%s" data-games="%s" data-label="%s">'
          % (t["status"], " is-neg" if t["elo"] < 0 else "", t["test"], esc(label), t["test"], esc(t["title"]), esc(t["text"]), "{:,}".format(t["games"]), esc(t["label"])))
        a('      <rect class="sbar-hit" x="%s" y="%d" width="%s" height="%d"/>' % (num(cx - slot / 2), T, num(slot), ph))
        a('      <line class="sbar-ci" x1="%s" x2="%s" y1="%s" y2="%s"/>' % (num(cx), num(cx), num(y(top)), num(y(bot))))
        if top > hi:      # the interval runs off the chart
            a('      <path class="sbar-off" d="M%s %sL%s %sL%s %s"/>' % (num(cx - 4), num(T + 6), num(cx), num(T), num(cx + 4), num(T + 6)))
        a('      <path class="sbar-fill" d="%s"/>' % bar_path(x0, bw, y(0), y(t["elo"])))
        a("    </a>")
    a("  </svg>")
    a("</div>")
    a('<p class="strip-legend"><span><i class="k-pass"></i>Passed</span><span><i class="k-rest"></i>Failed, stopped, or merged anyway</span><span><i class="k-ci"></i>95% confidence interval</span></p>')
    return "\n".join(indent + line for line in o)


def region_tests_filters(data, indent):
    tests = data["tests"]
    o = ['<button type="button" class="chip" data-filter="all" aria-pressed="true">All <span class="num">%d</span></button>' % len(tests)]
    for key in ("pass", "fail", "merged", "stop"):
        n = sum(1 for t in tests if t["status"] == key)
        if n:
            o.append('<button type="button" class="chip" data-filter="%s" aria-pressed="false">%s <span class="num">%d</span></button>'
                     % (key, STATUS[key][1], n))
    return "\n".join(indent + line for line in o)


def region_tests_rows(data, indent):
    tests = sorted(data["tests"], key=lambda t: -t["test"])
    lo, hi = data["axis"]["min"], data["axis"]["max"]
    W, H = 340, 28

    def x(v):
        return (max(lo, min(hi, v)) - lo) * W / (hi - lo)

    o = []
    a = o.append
    for t in tests:
        icon = STATUS[t["status"]][0]
        top, bot = t["elo"] + t["ci"], t["elo"] - t["ci"]
        cls = "trow is-%s" % t["status"]
        if top > hi:
            cls += " is-clip"
        a('<li class="%s" id="t%d" data-status="%s">' % (cls, t["test"], t["status"]))
        a('  <div class="trow-label">')
        a('    <a class="trow-title" href="%s">%s</a>' % (esc(t["href"]), esc(t["title"])))
        a('    <p class="trow-meta"><a href="%s">Test %d</a>, %s, %s games</p>' % (BENCH % t["test"], t["test"], esc(t["ref"]), "{:,}".format(t["games"])))
        a("  </div>")
        a('  <svg class="trow-plot" viewBox="0 0 %d %d" preserveAspectRatio="none" aria-hidden="true" focusable="false">' % (W, H))
        for v in range(lo, hi + 1, 40):
            a('    <line class="tp-grid%s" x1="%s" x2="%s" y1="0" y2="%d"/>' % (" is-zero" if v == 0 else "", num(x(v)), num(x(v)), H))
        a('    <g class="tp-mark">')
        a('      <line class="tp-ci" x1="%s" x2="%s" y1="%d" y2="%d"/>' % (num(x(bot)), num(x(top)), H // 2, H // 2))
        if t["elo"] <= hi:
            a('      <path class="tp-dot" d="M%s %dh.01"/>' % (num(x(t["elo"])), H // 2))
        if top > hi:
            a('      <path class="tp-off" d="M%d %dL%d %dL%d %d"/>' % (W - 7, H // 2 - 5, W - 1, H // 2, W - 7, H // 2 + 5))
        a("    </g>")
        a("  </svg>")
        a('  <p class="trow-value num">%s</p>' % esc(t["text"]))
        a('  <p class="trow-status st-%s"><svg class="icon" aria-hidden="true"><use href="#%s"/></svg><span>%s</span></p>' % (t["status"], icon, esc(t["label"])))
        a("</li>")
    return "\n".join(indent + line for line in o)


WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
         "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]


def region_gauntlet(g, indent):
    """The gauntlet figure: the rating, how it was measured, and one row an opponent.

    Each row ends in a small plot on one shared scale: the rating that this opponent's
    games alone imply, with its interval, over the band of the fitted rating. Luminex's
    own row stands where its rating puts it among the opponents.
    """
    ops = sorted(g["opponents"], key=lambda o: -o["rating"])
    n = len(ops)
    count = WORDS[n] if n < len(WORDS) else str(n)
    lo = min([o["implied"] - o["impliedError"] for o in ops] + [g["rating"] - g["error"]])
    hi = max([o["implied"] + o["impliedError"] for o in ops] + [g["rating"] + g["error"]])
    lo, hi = math.floor((lo - 6) / 10) * 10, math.ceil((hi + 6) / 10) * 10
    W, H = 200, 20

    def x(v):
        return (v - lo) / (hi - lo) * W

    band = ('<rect class="gf-band" x="%s" width="%s" height="%d"/><line class="gf-fit" x1="%s" x2="%s" y2="%d"/>'
            % (num(x(g["rating"] - g["error"])), num(x(g["rating"] + g["error"]) - x(g["rating"] - g["error"])), H,
               num(x(g["rating"])), num(x(g["rating"])), H))

    def forest(value, err, pooled=False):
        mark = ('<path class="gf-pool" d="M%s %dL%s %dL%s %dL%s %dZ"/>' % (num(x(value) - 5.5), H // 2, num(x(value)), H // 2 - 6,
                                                                               num(x(value) + 5.5), H // 2, num(x(value)), H // 2 + 6)
                if pooled else '<circle class="gf-dot" cx="%s" cy="%d" r="4.5"/>' % (num(x(value)), H // 2))
        return ('<svg class="gnt-forest" viewBox="0 0 %d %d" aria-hidden="true" focusable="false">%s'
                '<line class="gf-whisk" x1="%s" x2="%s" y1="%d" y2="%d"/>%s</svg>'
                % (W, H, band, num(x(value - err)), num(x(value + err)), H // 2, H // 2, mark))

    def wdl(o):
        return ('<svg class="wdl" viewBox="0 0 %d 10" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
                '<rect class="wdl-w" x="0" width="%d" height="10"/><rect class="wdl-d" x="%d" width="%d" height="10"/>'
                '<rect class="wdl-l" x="%d" width="%d" height="10"/></svg>' % (o["games"], o["w"], o["w"], o["d"], o["w"] + o["d"], o["l"]))

    def pct(v):
        return ("%.1f" % v).rstrip("0").rstrip(".") + "%"

    ticks = "".join('<text x="%s" y="10" text-anchor="middle">%d</text>' % (num(x(v)), v)
                    for v in range(int(math.ceil(lo / 50.0)) * 50, hi + 1, 50))
    rows, placed = [], False
    for o in ops:
        if not placed and o["rating"] < g["rating"]:
            placed = True
            rows.append(
                '  <li class="gnt-row is-lum">\n'
                '    <span class="gnt-name">Luminex <span class="gnt-rating num">%d +- %d</span></span>\n'
                '    <span class="gnt-result"><span class="gnt-games">The rating that fits all %s</span></span>\n'
                '    <span class="gnt-score"></span>\n'
                '    %s\n'
                '    <span class="gnt-implied num">%d <span class="gnt-err">+- %d</span></span>\n'
                '  </li>' % (g["rating"], g["error"], count, forest(g["rating"], g["error"], True), g["rating"], g["error"]))
            under = " is-under"
        else:
            under = ""
        # each opponent's name leads to its match on the bench
        name = ('<a href="%s">%s</a>' % (BENCH % o["test"], esc(o["name"]))) if o.get("test") else esc(o["name"])
        rows.append(
            '  <li class="gnt-row%s">\n'
            '    <span class="gnt-name">%s <span class="gnt-rating num">%d</span></span>\n'
            '    <span class="gnt-result">\n'
            '      %s\n'
            '      <span class="gnt-games">+%d =%d -%d<span class="gnt-n"> in %d games</span></span>\n'
            '    </span>\n'
            '    <span class="gnt-score num">%s</span>\n'
            '    %s\n'
            '    <span class="gnt-implied num"><span class="gnt-says">implies </span>%d <span class="gnt-err">+- %d</span></span>\n'
            '  </li>' % (under, name, o["rating"], wdl(o), o["w"], o["d"], o["l"], o["games"], pct(o["score"]),
                         forest(o["implied"], o["impliedError"]), o["implied"], o["impliedError"]))
    implied = [o["implied"] for o in ops]
    other = next((l for l in g["lists"] if l["list"] != g["list"] and l["list"].startswith("CCRL")), None)
    clean = ", none lost on time and no crash" if not g.get("lostOnTimeOrCrashed") else ""
    day = re.sub(r" \d{4}$", "", g["date"])
    # the gauntlet before: with the same opponents and clock, the two ratings compare far more closely
    # than either is known, because what each opponent implies is in both
    prev, before = g.get("previous"), ""
    if prev and prev.get("rating"):
        diff = g["rating"] - prev["rating"]
        gap = "the same rating" if not diff else "%d points %s" % (abs(diff), "less" if diff > 0 else "more")
        link = '<a href="%s">The gauntlet before it</a>' % esc(prev["href"])
        when = re.sub(r" \d{4}$", "", prev["date"])
        if prev.get("opponents") == sorted(o["name"] for o in ops) and prev.get("tc") == g["tc"]:
            before = ("%s, on main of %s with the %s network, gave %d +- %d against the same %s engines: %s. "
                      "The opponents' disagreement is in both ratings and largely cancels between them, so the difference "
                      "is surer than either rating. The games alone leave it about +- %d."
                      % (link, when, esc(prev["network"]), prev["rating"], prev["error"], count, gap,
                         int(round(math.hypot(g["fromGames"], prev.get("fromGames", 0))))))
        else:
            before = ("%s, on main of %s with the %s network, gave %d +- %d, against a different set of engines or "
                      "at another time control, so the two do not compare directly."
                      % (link, when, esc(prev["network"]), prev["rating"], prev["error"]))
    out = [
        '<figcaption class="gnt-head">',
        '  <div class="gnt-score-box">',
        # the heading is the data file's ("title") when it has one: a release is not "the development build".
        # It names the day of the rated build, since main goes on changing after a gauntlet.
        '    <p class="fact-label" id="gauntlet-title">%s</p>' % esc(g.get("title") or "The development build of %s, against %s engines"
                                                                   % (re.sub(r" \d{4}$", "", g["date"]), count)),
        '    <p class="gnt-num num"><span data-odo>%d</span><span class="gnt-pm">+- %d</span></p>' % (g["rating"], g["error"]),
        '    <p class="gnt-on">on the %s scale</p>' % esc(g["list"]),
    ] + ([
        '    <p class="gnt-also"><span class="num">%d +- %d</span> on the %s scale, %s</p>' % (
            other["rating"], other["error"], esc(other["list"]),
            "from the same games" if other.get("games") == g["games"] else
            "from the %s games against the %s opponents that list rates" % ("{:,}".format(other["games"]), WORDS[other["opponents"]] if other["opponents"] < len(WORDS) else other["opponents"])),
    ] if other else []) + [
        '  </div>',
        '  <div class="gnt-text">',
        # the commit too: main moves on the same day, and the rating belongs to this one build. When a pull request's
        # head played, "main" in the data file is the commit that brought the same files to main. A gauntlet of a
        # release's search and network ("release" in the data file) says so
        '    <p>Main of %s at %s, with the %s network%s, played %d games against each of %s engines that CCRL rates, at %s on one thread: '
        '%s games%s. The rating is the one at which the points expected against all %s equal the points scored.</p>'
        % (day, esc((g.get("main") or g["sha"])[:7]), esc(g["network"]), (", the search and network %s was released with" % esc(g["release"])) if g.get("release") else "",
           g["each"], count, esc(g["tc"]), "{:,}".format(g["games"]), clean, count),
        '    <p>The interval is mostly the opponents disagreeing. Taken alone, each implies a rating between %d and %d, '
        'where the games by themselves would leave +- %d. More opponents near Luminex would narrow it, but more games would not.</p>'
        % (min(implied), max(implied), g["fromGames"]),
        # the gauntlet shown before this one, if the data file has it ("previous")
        *(['    <p class="gnt-before">%s</p>' % before] if before else []),
        # what has changed on main since the gauntlet was played, if the data file says so ("since")
        *(['    <p class="gnt-since">%s</p>' % esc(g["since"])] if g.get("since") else []),
        '    <a class="link" href="%s"><span>Gauntlet %d on OpenBench</span><svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg></a>'
        % (esc(g["href"]), g["id"]),
        '  </div>',
        '</figcaption>',
        '<p class="legend gnt-legend"><span><i class="k-w"></i>Luminex wins</span><span><i class="k-d"></i>Draws</span>'
        # the last two explain the small plots, which narrow screens do not draw (of-plot hides them there)
        '<span><i class="k-l"></i>Opponent wins</span><span class="of-plot"><i class="k-dot"></i>The rating one opponent\'s games imply, with its 95% interval</span>'
        '<span class="of-plot"><i class="k-band"></i>The fitted rating and its interval</span></p>',
        '<div class="gnt-cols" aria-hidden="true"><span>Opponent (%s)</span><span>Results for Luminex</span><span>Score</span>'
        '<svg class="gnt-axis" viewBox="0 0 %d 14" focusable="false">%s</svg><span>Implies</span></div>' % (esc(g["list"]), W, ticks),
        '<ol class="gnt-rows" aria-label="Results against %s rated engines, strongest first, with Luminex where its rating puts it">' % count,
    ] + rows + [
        '</ol>',
        '<p class="note gnt-note">Opponent ratings are %s values for one CPU. The gaps in these games are wider than the list\'s: '
        'one Elo point here is worth %s points of the list, which the fit measures from the same games.%s</p>'
        % (esc(g["list"]), ("%.2f" % g["scale"]).rstrip("0").rstrip("."), (" " + esc(g["noteEnd"])) if g.get("noteEnd") else ""),
    ]
    return "\n".join(indent + "  " + line for chunk in out for line in chunk.split("\n"))


def and_list(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


EARLY = 60      # a list's figure with a range wider than this (under about a hundred games) is an early reading, not yet a rating


def list_link(href, text):
    return '<a class="link" href="%s"><span>%s</span><svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg></a>' % (esc(href), text)


def part_ccrl(r):
    """CCRL 40/15's part of the card "On independent lists": what that list says about the release.

    Every figure is the list's own, from its page for the version: the rating and its interval, its place
    on the main list (every engine by its best version) once it has one, the games and their results, how
    many engines it met and their ratings, and the day games were last added. Our
    own gauntlet of the same version, fitted to this list's scale (the hand-written field "gauntlet"), is
    named beside it. While the interval is wider than EARLY the text says the reading is early.
    """
    pm = "+- %d" % r["plus"] if r["plus"] == r["minus"] else "+%d -%d" % (r["plus"], r["minus"])
    early = max(r["plus"], r["minus"]) > EARLY

    def count(n, one, many):
        return "no %s" % many if n == 0 else "%s %s" % ("{:,}".format(n), one if n == 1 else many)

    results = "%s, %s and %s" % (count(r["wins"], "win", "wins"), count(r["draws"], "draw", "draws"), count(r["losses"], "loss", "losses"))
    met = WORDS[r["opponents"]] if r["opponents"] < len(WORDS) else "{:,}".format(r["opponents"])
    games = "%s games%s, against %s engines rated %d to %d" % ("{:,}".format(r["games"]), " so far" if early else "", met, r["lowest"], r["highest"])
    lead, more = results[0].upper() + results[1:], games
    if r.get("rank"):
        lead, more = "#%d of %s engines on the list" % (r["rank"], "{:,}".format(r["of"])), "%s: %s" % (games, results)
    sub = ("Its testers' games against other engines on one thread, the clock scaled on each tester's machine to match an "
           "Intel i7-4770K. Its list of %s%s." % (re.sub(r" \d{4}$", "", r["updated"]), " ranks every engine by its best version" if r.get("rank") else ""))
    g = r.get("gauntlet")
    if g:
        sub += " Gauntlet %d put the same release at %d +- %d on this list's scale." % (g["id"], g["rating"], g["error"])
    if early:
        sub += " The range is still wide, an early reading that will move as the list plays on."
    name = esc(r["list"])
    return ['<div class="cci-part" data-list="ccrl">',
            '  <div class="cci-head">',
            '    <h3 class="h-m">%s rates v%s</h3>' % (name, esc(r["version"])),
            '    <p class="cci-sub">%s</p>' % sub,
            '  </div>',
            '  <ol class="cci-cells">',
            '    <li class="cci-cell">',
            '      <p class="cci-tc mono">40 moves in 15 minutes</p>',
            '      <p class="cci-num num"><span class="cci-elo">%d</span><span class="cci-pm">%s</span></p>' % (r["elo"], pm),
            '      <p class="cci-rank mono">%s</p>' % lead,
            '      <p class="cci-more mono">%s</p>' % more,
            '    </li>',
            '  </ol>',
            '  <p class="cci-foot">%s %s</p>' % (list_link(r["href"], "Luminex on " + name), list_link(r["listHref"], "The whole %s list" % name)),
            '</div>']


def part_cci(c):
    """The Computer Chess Index's part of the card "On independent lists": what that list says about the release.

    Every figure is the list's own: at each of its time controls the rating, its range and the number of
    games, the change over the version it rated before (from the page's own table), and the place on its
    complete list among the engines rated there, with the date its page was generated. While any range is
    wider than EARLY the text says that these are early readings. Before the list has played the
    release, a sentence says so and names the newest version it has.
    """
    cells = c.get("cells") or []
    day = re.sub(r" \d{4}$", "", c["generated"])
    foot = [list_link(c["href"], "Luminex on the CCI")]
    if c.get("listHref"):
        foot.append(list_link(c["listHref"], "The whole CCI list"))
    if not cells:
        # dated, like the figure: the list adds games every day, and a new release reaches it later
        text = ("It has rated Luminex up to v%s, and v%s is not on its page of %s yet." % (esc(c["newest"]), esc(c["version"]), day) if c.get("newest")
                else "It has not played Luminex yet (its page of %s)." % day)
        return ['<div class="cci-part" data-list="cci">',
                '  <div class="cci-head">',
                '    <h3 class="h-m">The Computer Chess Index</h3>',
                '    <p class="cci-sub">An independent list with a scale of its own. %s</p>' % text,
                '  </div>',
                '  <p class="cci-foot">%s</p>' % " ".join(foot),
                '</div>']
    core = re.search(r"^(.*?) \(.*\) - (\w)-Core$", c.get("machineName") or "")
    where = ("the %s-cores of an Intel Core %s" % (core.group(2), esc(core.group(1))) if core
             else "its %s machine" % esc(c.get("machineName") or c.get("machine")))
    names = {"STC": "Short", "LTC": "Long", "VLTC": "Very long"}
    rows = []
    for x in cells:
        place = ('\n      <p class="cci-rank mono">#%d of %d engines on the list</p>' % (x["rank"], x["of"])) if x.get("rank") else ""
        more = "%s games" % "{:,}".format(x["games"])
        if x.get("delta") is not None and c.get("previous"):
            more += ", %s%d over v%s" % ("+" if x["delta"] >= 0 else "-", abs(x["delta"]), esc(c["previous"]))
        rows.append(
            '    <li class="cci-cell">\n'
            '      <p class="cci-tc mono">%s, %s</p>\n'
            '      <p class="cci-num num"><span class="cci-elo">%d</span><span class="cci-pm">+- %d</span></p>%s\n'
            '      <p class="cci-more mono">%s</p>\n'
            '    </li>' % (names.get(x["tc"], esc(x["tc"])), esc(x["clock"]), x["elo"], x["range"], place, more))
    sub = ("Its own games against other engines, on %s, at three time controls, on a scale of its own: these figures "
           "compare with the other engines on its list, not with CCRL's. Its page of %s." % (where, day))
    if max(x["range"] for x in cells) > EARLY:
        sub += " The ranges are still wide: early readings that will move as it plays on."
    return (['<div class="cci-part" data-list="cci">',
             '  <div class="cci-head">',
             '    <h3 class="h-m">The Computer Chess Index rates v%s</h3>' % esc(c["version"]),
             '    <p class="cci-sub">%s</p>' % sub,
             '  </div>',
             '  <ol class="cci-cells">'] + rows + [
             '  </ol>',
             '  <p class="cci-foot">%s</p>' % " ".join(foot),
             '</div>'])


def region_lists(ccrl, cci, indent):
    """The card "On independent lists" in "Where it stands": what CCRL 40/15, then the Computer Chess Index, say.

    CCRL, the long-standing list, comes first. Each list keeps its own heading, conditions, date and links,
    since their scales differ. A list whose data file is missing is left out.
    """
    parts = (part_ccrl(ccrl) if ccrl else []) + (part_cci(cci) if cci else [])
    label = "On independent lists" if ccrl and cci else "On an independent list"
    out = (['<figure class="card cci" aria-labelledby="lists-title">',
            '  <figcaption class="cci-top"><p class="fact-label" id="lists-title">%s</p></figcaption>' % label]
           + ["  " + line for chunk in parts for line in chunk.split("\n")] + ['</figure>'])
    return "\n".join(indent + line for line in out)


LICHESS_SPEEDS = {"ultraBullet": "UltraBullet", "bullet": "Bullet", "blitz": "Blitz", "rapid": "Rapid",
                  "classical": "Classical", "correspondence": "Correspondence"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December")


def lichess_outcome(status, winner, me, opponent):
    """How a game on Lichess ended, said from Luminex's side (assets/js/lichess.js says it the same way)."""
    if not winner:
        return "A draw by stalemate" if status == "stalemate" else "A draw"
    won = winner[0] == me
    if status == "mate":
        return "Luminex won by checkmate" if won else "Luminex was checkmated"
    if status == "resign":
        return ("Luminex won: %s resigned" % opponent) if won else "Luminex resigned"
    if status == "outoftime":
        return "Luminex won on time" if won else "Luminex lost on time"
    if status == "timeout":
        return ("Luminex won: %s left the game" % opponent) if won else "Luminex lost: it left the game"
    return "Luminex won" if won else "Luminex lost"


def lichess_board(fen, flipped, indent):
    """The pieces of a position as the board's markup carries them, seen from the side at the bottom."""
    out = []
    for r, row in enumerate(fen.split(" ")[0].split("/")):
        f = 0
        for ch in row:
            if ch.isdigit():
                f += int(ch)
                continue
            colour, p = ("w", ch) if ch.isupper() else ("b", ch.upper())
            x, y = (7 - f, 7 - r) if flipped else (f, r)
            out.append('%s<svg class="pc %s x%d y%d" data-p="%s%s" data-sq="%s%d" viewBox="0 0 45 45" aria-hidden="true" focusable="false"><use href="#p-%s"/></svg>'
                       % (indent, colour, x, y, colour, p, "abcdefgh"[f], 8 - r, p))
            f += 1
    return "\n".join(out)


def region_lichess(l, indent):
    """The card "In public, on Lichess" in "Where it stands": Luminex's bot account, as tools/lichess.py read it.

    This is the card's still form: the last game's final position with its two players, the rating Lichess
    gives the account at each time control it has played, its record, and when the copy was read.
    assets/js/lichess.js reads Lichess live over all of it while the card is on screen, and adds what needs
    a script: the game in progress, each rating's last thirty days and a square for every game.
    """
    last, c = l.get("last"), l["count"]
    arrow = '<svg class="icon" aria-hidden="true"><use href="#i-arrow"/></svg>'

    def link(href, text, hook=""):
        return '<a class="link"%s href="%s"><span>%s</span>%s</a>' % (' data-l="%s"' % hook if hook else "", esc(href), esc(text), arrow)

    def who(p, hook, bot=False):
        rating = "" if p.get("rating") is None else '<span class="lch-rating num">%d</span>' % p["rating"]
        if p.get("diff"):
            d = p["diff"]
            rating += '<span class="lch-diff num%s">%s%d</span>' % (" is-down" if d < 0 else "", "+" if d > 0 else "-", abs(d))
        title = '<span class="lch-title">%s</span>' % esc(p["title"]) if p.get("title") else ""
        return ('<p class="lch-player%s" data-l="%s"><a class="lch-name" href="https://lichess.org/@/%s">%s</a>%s%s'
                '<span class="lch-clock num" data-l="%s-clock"></span></p>'
                % (" is-bot" if bot else "", hook, esc(p["name"]), esc(p["name"]), title, rating, hook))

    game = []
    if last:
        me = last["side"]
        us, them = (last["white"], last["black"]) if me == "w" else (last["black"], last["white"])
        when = datetime.datetime.fromtimestamp(last["end"], datetime.timezone.utc)
        about = "%s %s, %s" % (LICHESS_SPEEDS.get(last["speed"], last["speed"]), esc(last["clock"]), "rated" if last["rated"] else "casual")
        if last.get("opening"):
            about += ", " + esc(last["opening"])
        game = [
            '<div class="lch-game">',
            '  <p class="lch-state" data-l="state"><span class="lch-dot" aria-hidden="true"></span>'
            '<span data-l="state-text">Its last game, %d %s at %s UTC</span></p>' % (when.day, MONTHS[when.month - 1], when.strftime("%H:%M")),
            '  ' + who(them, "top"),
            '  <div class="lch-frame">',
            '    <div class="board" data-l="board" role="img" aria-label="The last position of luminexbot against %s">' % esc(them["name"]),
            *lichess_board(last["fen"], me == "b", "      ").split("\n"),
            '    </div>',
            '  </div>',
            '  ' + who(us, "bottom", bot=True),
            '  <p class="lch-about" data-l="about">%s</p>' % about,
            '  <p class="lch-end" data-l="end">%s</p>' % esc(lichess_outcome(last["status"], last["winner"], me, them["name"])),
            '  ' + link("https://lichess.org/" + last["id"], "This game on Lichess", "watch"),
            '</div>',
        ]
    perfs = []
    for p in l["perfs"]:
        perfs += ['<li class="lch-perf" data-perf="%s">' % esc(p["key"]),
                  '  <p class="lch-tc mono">%s</p>' % esc(p["name"]),
                  '  <p class="lch-num num"><span class="lch-elo" data-l="rating">%d%s</span></p>' % (p["rating"], "?" if p["prov"] else ""),
                  '  <p class="lch-more mono"><span data-l="games">%s</span> games</p>' % "{:,}".format(p["games"]),
                  '</li>']
    n = max(c["all"], 1)
    wdl = ('<svg class="wdl lch-wdl" viewBox="0 0 %d 10" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
           '<rect class="wdl-w" x="0" width="%d" height="10"/><rect class="wdl-d" x="%d" width="%d" height="10"/>'
           '<rect class="wdl-l" x="%d" width="%d" height="10"/></svg>'
           % (n, c["win"], c["win"], c["draw"], c["win"] + c["draw"], c["loss"]))
    counts = tuple("{:,}".format(c[k]) for k in ("all", "win", "draw", "loss"))
    out = ['<figure class="card lch" id="lichess" data-lichess aria-labelledby="lichess-title">',
           '  <figcaption class="lch-head">',
           '    <p class="fact-label" id="lichess-title">In public, on Lichess</p>',
           '    <h3 class="h-m">luminexbot plays other bots there</h3>',
           '    <p class="lch-sub">A development build of main, on 16 threads of an AMD EPYC 7702. Its ratings are Lichess&#x27;s own, '
           'from games against other bots: they compare with ratings on Lichess, not with CCRL&#x27;s.</p>',
           '  </figcaption>',
           '  <div class="lch-grid">'] + ["    " + g for g in game] + [
           '    <div class="lch-side">',
           '      <ol class="lch-perfs">'] + ["        " + p for p in perfs] + [
           '      </ol>',
           '      <div class="lch-record">',
           '        <p class="lch-rec"><b><span data-l="all">%s</span> games</b> against other accounts: '
           '<span data-l="win">%s</span> wins, <span data-l="draw">%s</span> draws, <span data-l="loss">%s</span> losses</p>' % counts,
           '        ' + wdl,
           '        <div class="lch-field" data-l="field" hidden></div>',
           '      </div>',
           '      <p class="lch-foot">%s %s</p>' % (link(l["href"], "luminexbot on Lichess"), link(l["href"] + "/all", "Every game it has played")),
           '      <p class="lch-read mono" data-l="read">Read from Lichess on %s</p>' % esc(l["readText"]),
           '    </div>',
           '  </div>',
           '</figure>']
    return "\n".join(indent + line for chunk in out for line in chunk.split("\n"))


# ---------------------------------------------------------------- stamping

REGION = re.compile(r"(?P<indent>[ \t]*)<!-- @(?P<name>[\w-]+) -->.*?<!-- /@(?P=name) -->", re.S)
# a value inside a sentence: <!--@g:rating-->3471 +- 16<!--/@g:rating-->, filled from gauntlet.json
VALUE = re.compile(r"<!--@g:(?P<key>[a-z]+)-->.*?<!--/@g:(?P=key)-->", re.S)


def gauntlet_values(g):
    """What <!--@g:key--> may ask for: the newest gauntlet's figures, as the pages quote them."""
    n = len(g["opponents"])
    return {
        "rating": "%d +- %d" % (g["rating"], g["error"]),     # 3471 +- 16
        "n": "%d" % g["rating"],                               # 3471
        "e": "%d" % g["error"],                                # 16
        "games": "{:,}".format(g["games"]),                    # 9,602
        "day": re.sub(r" \d{4}$", "", g["date"]),              # 13 November: the day of the build that was rated
        "count": WORDS[n] if n < len(WORDS) else str(n),       # twelve
        "tc": g["tc"],                                         # 10+0.1
        "list": g["list"],                                     # CCRL Blitz
        "network": g["network"],                               # gen768r_05q
    }


def stamp(text, page_url, data, gauntlet=None, cci=None, lichess=None, ccrl=None):
    def fill(m):
        name, indent = m.group("name"), m.group("indent")
        if name in ("sprite", "footer"):
            body = region_part(name)
        elif name == "header":
            body = region_header(page_url)
        elif name == "pieces":
            body = region_pieces(indent)
        elif name == "tests-strip":
            body = region_tests_strip(data, indent)
        elif name == "tests-filters":
            body = region_tests_filters(data, indent)
        elif name == "tests-rows":
            body = region_tests_rows(data, indent)
        elif name == "gauntlet":
            if gauntlet is None:
                raise SystemExit("@gauntlet in %s, but assets/data/gauntlet.json is missing" % page_url)
            body = region_gauntlet(gauntlet, indent)
        elif name == "lists":
            if ccrl is None and cci is None:
                raise SystemExit("@lists in %s, but assets/data/ccrl.json and cci.json are both missing" % page_url)
            body = region_lists(ccrl, cci, indent)
        elif name == "lichess":
            if lichess is None:
                raise SystemExit("@lichess in %s, but assets/data/lichess.json is missing" % page_url)
            body = region_lichess(lichess, indent)
        else:
            raise SystemExit("unknown region @%s in %s" % (name, page_url))
        return "%s<!-- @%s -->\n%s\n%s<!-- /@%s -->" % (indent, name, body, indent, name)

    def value(m):
        key = m.group("key")
        if gauntlet is None:
            raise SystemExit("<!--@g:%s--> in %s, but assets/data/gauntlet.json is missing" % (key, page_url))
        values = gauntlet_values(gauntlet)
        if key not in values:
            raise SystemExit("unknown value <!--@g:%s--> in %s (known: %s)" % (key, page_url, ", ".join(sorted(values))))
        return "<!--@g:%s-->%s<!--/@g:%s-->" % (key, esc(values[key]), key)
    # the parts first (the footer brings values of its own), then the values everywhere
    return VALUE.sub(value, REGION.sub(fill, text))


# ---------------------------------------------------------------- checks

def check(root, rel, text):
    problems = []
    if re.search(r"<style[\s>]", text):
        problems.append("a <style> element (the CSP blocks inline styles)")
    for m in re.finditer(r"<[a-zA-Z][^>]*\sstyle\s*=", text):
        problems.append("a style= attribute near: " + m.group(0)[:70])
    for m in re.finditer(r"<script\b([^>]*)>", text):
        attrs = m.group(1)
        if "src=" not in attrs and "application/ld+json" not in attrs:
            problems.append("an inline <script> (the CSP blocks it)")
    for m in re.finditer(r"\son[a-z]+\s*=\s*[\"']", text):
        problems.append("an inline event handler: " + m.group(0).strip())
    for m in re.finditer(r'(?:href|src)="(/[^"#?]*)(?:[?#][^"]*)?"', text):
        target = m.group(1)
        path = os.path.join(root, target.lstrip("/").replace("/", os.sep))
        if target.endswith("/"):
            path = os.path.join(path, "index.html")
        if not os.path.exists(path):
            problems.append("a link to a missing file: " + target)
    ids = re.findall(r'\sid="([^"]+)"', text)
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append('id="%s" is used more than once' % dup)
    for m in re.finditer(r'href="#([^"]+)"', text):
        if m.group(1) not in ids:
            problems.append("a link to #%s, which is not on the page" % m.group(1))
    for m in re.finditer(r'href="(/[^"#?]*)#([^"]+)"', text):          # anchors on other pages
        target = os.path.join(root, m.group(1).lstrip("/").replace("/", os.sep))
        if m.group(1).endswith("/"):
            target = os.path.join(target, "index.html")
        if os.path.exists(target):
            with open(target, encoding="utf-8") as fh:
                other = fh.read()
            if not re.search(r'\sid="%s"' % re.escape(m.group(2)), other) and not m.group(2).startswith("t"):
                problems.append("a link to %s#%s, which is not on that page" % (m.group(1), m.group(2)))
    seen, unique = set(), []
    for p in problems:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique


def sitemap_dates(root):
    """Set each page's <lastmod> in sitemap.xml: today if the page differs from the last commit, else that commit's date.

    Dates are UTC, like the other dates on the site. Needs git, and without it (or outside a checkout) the
    sitemap is left alone. Returns a word for the report.
    """
    path = os.path.join(root, "sitemap.xml")
    if not os.path.exists(path):
        return None

    def git(*args):
        try:
            done = subprocess.run(["git", "-C", root] + list(args), capture_output=True, text=True, timeout=30,
                                  env=dict(os.environ, TZ="UTC"))
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    if git("rev-parse", "--is-inside-work-tree") != "true":
        return None
    with open(path, encoding="utf-8") as fh:
        before = fh.read()

    def date(m):
        rel = m.group(1).split("/", 3)[3] if m.group(1).count("/") >= 3 else ""      # the path after https://host/
        rel = rel + "index.html" if rel == "" or rel.endswith("/") else rel
        today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
        day = today if git("status", "--porcelain", "--", rel) else git("log", "-1", "--date=format-local:%Y-%m-%d", "--format=%cd", "--", rel)
        return m.group(0) if not day else "<loc>%s</loc>%s<lastmod>%s</lastmod>" % (m.group(1), m.group(2), day)

    after = re.sub(r"<loc>([^<]+)</loc>(\s*)<lastmod>[^<]*</lastmod>", date, before)
    if after != before:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(after)
    return "stamped" if after != before else "unchanged"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "site"
    with open(os.path.join(root, "assets", "data", "tests.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    gauntlet = None
    if os.path.exists(os.path.join(root, "assets", "data", "gauntlet.json")):
        with open(os.path.join(root, "assets", "data", "gauntlet.json"), encoding="utf-8") as fh:
            gauntlet = json.load(fh)
    ccrl = None
    if os.path.exists(os.path.join(root, "assets", "data", "ccrl.json")):
        with open(os.path.join(root, "assets", "data", "ccrl.json"), encoding="utf-8") as fh:
            ccrl = json.load(fh)
    cci = None
    if os.path.exists(os.path.join(root, "assets", "data", "cci.json")):
        with open(os.path.join(root, "assets", "data", "cci.json"), encoding="utf-8") as fh:
            cci = json.load(fh)
    lichess = None
    if os.path.exists(os.path.join(root, "assets", "data", "lichess.json")):
        with open(os.path.join(root, "assets", "data", "lichess.json"), encoding="utf-8") as fh:
            lichess = json.load(fh)
    bad = 0
    for folder, _, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith(".html"):
                continue
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            url = "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
            with open(path, encoding="utf-8") as fh:
                before = fh.read()
            after = stamp(before, url, data, gauntlet, cci, lichess, ccrl)
            if after != before:
                with open(path, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(after)
            problems = check(root, rel, after)
            print("%-22s %s%s" % (rel, "stamped" if after != before else "unchanged",
                                  "" if not problems else "  (%d problems)" % len(problems)))
            for p in problems:
                print("    - " + p)
            bad += len(problems)
    dates = sitemap_dates(root)
    if dates:
        print("%-22s %s" % ("sitemap.xml", dates))
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
