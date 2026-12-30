#!/usr/bin/env python3
"""Bring the site's numbers up to date from OpenBench, CCRL 40/15 and the Computer Chess Index.

    python -I tools/bench_update.py                 read the bench and report, writing nothing
    python -I tools/bench_update.py --write         also write the counters and dates into the pages
    python -I tools/bench_update.py --gauntlet 2    write site/assets/data/gauntlet.json from gauntlet 2's page
    python -I tools/bench_update.py --ccrl          write site/assets/data/ccrl.json from CCRL 40/15's page for Luminex
    python -I tools/bench_update.py --cci           write site/assets/data/cci.json from CCI's page for Luminex
    python -I tools/bench_update.py --from DIR      use saved pages (index1.html ..., users.html) instead of fetching
    python -I tools/bench_update.py --via ""        fetch directly instead of through `ssh -n oracle`

What it reads
    https://bench.luminexchess.com/index/N       every workload: kind, games, Elo, LLR
    https://bench.luminexchess.com/users/        the bench's own count of games played
    https://bench.luminexchess.com/gauntlet/N/   with --gauntlet: the rating and the table of opponents
    CCRL 40/15's page for the release            the list's rating of it, its games and opponents (also read
                                                 for the report, which says when ccrl.json is behind the page)
    CCI's engines/Luminex.json on GitHub         the list's ratings of the release (also read for the
                                                 report, which says when cci.json is behind the page)

What it reports
    - the totals the pages show: SPRTs run, passed, and games (the bench's own count, which
      includes games of workloads that were deleted later, where the list's sum does not)
    - finished SPRTs that are missing from site/assets/data/tests.json, each as an entry ready
      to paste (the title is yours to write: one plain line saying what the change was)
    - rows of tests.json whose games no longer match the bench
    - rows whose Elo, interval or games differ from the test's own page. Every row's page is read
      for this (one remote call), because the site quotes each Elo as its page shows it, with two
      decimals, and the bench's intervals have changed with its code before. --no-pages skips it.

What --write changes
    - the count of games in the home page's ride (its last scale) and the three totals on the home and tests pages
    - the sentence under the tests page's totals (how many of each kind, and the games by kind)
    - the "as of" date in tests.json, on the home page's chart and on the tests page (the UTC
      date, like every other date on the site: GitHub's, the bench's, the development builds')
    - the Elo, interval, games and text of every row that differs from its test page.
    Titles, labels and the notes under the record stay hand-written.

What --gauntlet N changes
    - site/assets/data/gauntlet.json, which tools/stamp.py draws the home page's gauntlet figure
      from, and from which it fills every <!--@g:...--> value in the pages and the footer (the
      rating, the build's date, the count of games). The gauntlet shown until then is kept in
      the file as "previous": the figure compares the two. The chronicle's chart point and its
      entry on the home page are written by hand, and the script lists every line that still
      quotes the gauntlet before.
      Some fields of that file are hand-written and kept (HAND_WRITTEN below), among them "since",
      a sentence the figure shows about what main has become after the gauntlet (a newer network,
      say). Remove it when a new gauntlet makes it untrue.

What --ccrl [VERSION] changes
    - site/assets/data/ccrl.json: what CCRL 40/15, an independent rating list, says about one version
      (default: the release the home page names): the rating with its interval, its place on the main
      list once it stands there (every engine by its best version), the games and their results, how
      many engines it met and their ratings, and the day games were last added. It
      keeps the hand-written field "gauntlet" (our own gauntlet of the same release fitted to this
      list's scale, as {"id", "rating", "error"}) while the version stays the same. tools/stamp.py
      draws CCRL's part of the card "On independent lists" from it. The list adds games now and
      then, so the figure moves: run it again.

What --cci [VERSION] changes
    - site/assets/data/cci.json: what the Computer Chess Index, an independent rating list, says
      about one version (default: the release the home page names): the rating, its range and the
      number of games at each of the list's time controls, on the machine that has played the
      most of them, with the date the list's page was generated. tools/stamp.py draws CCI's part
      of the card "On independent lists" from it, and calls the figures early readings while any range is
      wider than EARLY in tools/stamp.py. The list adds games every day, so the figures move: run it again.

After any of these, run `python -I tools/stamp.py site`.

By default the bench is fetched through `ssh -n oracle curl ...`, because not every network can
reach the domain. Pass --via "" to fetch from this machine.
"""
import argparse
import concurrent.futures
import datetime
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BENCH = "https://bench.luminexchess.com"
# Since 7 December 2026 CCI keeps each engine as JSON (engines/Luminex.json) and shows it at its GitHub Pages site.
# The page it had there first, cci/Luminex.html, still answers but has been an empty table since that day.
CCI_PAGE = "https://computer-chess-index.github.io/cci/EngineDetails.html?engine=Luminex"
CCI_RAW = "https://raw.githubusercontent.com/computer-chess-index/cci/main/engines/Luminex.json"
CCI_LIST = "https://github.com/computer-chess-index/cci/blob/main/lists/CCIRatings.csv"
CCI_LIST_RAW = "https://raw.githubusercontent.com/computer-chess-index/cci/main/lists/CCIRatings.csv"
# CCRL 40/15 keeps a page for each engine it rates, under the name its testers give it ("Luminex 6.7.0 64-bit").
# A new version stands on the complete list first (v6.7.0 with 30 games on 11 December 2026) and reaches the main
# list later (with 270 on 29 December). The site links the main list once the version has its place there.
CCRL_PAGE = "https://computerchess.org.uk/4040/cgi/engine_details.cgi?print=Details&each_game=0&eng=%s"
CCRL_LIST = "https://computerchess.org.uk/4040/rating_list_all.html"      # every version
CCRL_MAIN = "https://computerchess.org.uk/4040/"                          # every engine once, by its best version
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
N = "{:,}".format
KINDS = ("sprt", "fixed", "gauntlet", "tune", "datagen")
# fields of gauntlet.json that are written by hand and kept when the same gauntlet is read again:
#   title    the figure's heading, e.g. "v6.7.0, against eleven engines" (default: "The development build of <day>, against <count> engines")
#   release  the release whose search and network the gauntlet rated, e.g. "v6.7.0": the figure's text says so
#   since    a sentence shown after the figure's text: what the engine has become since the gauntlet
#   noteEnd  a sentence added to the note under the rows
#   main     the commit on main that holds the rated files, when a pull request's head played the games before its merge
HAND_WRITTEN = ("title", "release", "since", "noteEnd", "main")


TRIES = 4      # Oracle's sshd turns away a burst of connections now and then, and a dropped one cuts a page short


def fetch(url, via):
    """A page, or "" when every try failed. Through `via` a try counts only when ssh and curl both end
    with status 0, since a refused connection gives nothing and a dropped one gives part of a page."""
    if via:
        cmd = via.split() + ["curl -sL --max-time 40 '%s'" % url]
        for attempt in range(TRIES):
            done = subprocess.run(cmd, capture_output=True, timeout=90)
            if done.returncode == 0:
                return done.stdout.decode("utf-8", "replace")
            time.sleep(5 * (attempt + 1))
        return ""
    with urllib.request.urlopen(url, timeout=40) as r:
        return r.read().decode("utf-8", "replace")


def text_of(markup):
    markup = re.sub(r"<script\b.*?</script>", " ", markup, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def workloads(pages):
    """Every workload on the index pages, keyed by (kind of page, id): tests, tunes and gauntlets."""
    out = {}
    for page in pages:
        s = re.sub(r"<script\b.*?</script>", " ", page, flags=re.S | re.I)
        section = "?"
        for m in re.finditer(r"(Active|Awaiting|Finished)\b|<a href=\"/(test|tune|datagen|gauntlet)/(\d+)/\"", s):
            if m.group(1):
                section = m.group(1)
                continue
            key = (m.group(2), int(m.group(3)))
            if key in out:
                continue
            nxt = re.search(r"<a href=\"/(?:test|tune|datagen|gauntlet)/\d+/\"", s[m.end():])
            t = text_of(s[m.start(): m.end() + (nxt.start() if nxt else 4000)])
            llr = re.search(r"LLR: (-?[\d.]+) \((-?[\d.]+), (-?[\d.]+)\)", t)
            g = re.search(r"Games: (\d+) W: (\d+) L: (\d+) D: (\d+)", t)
            tune = re.search(r"(\d+)/(\d+) Games Played", t)
            elo = re.search(r"Elo: (-?[\d.]+) \+- ([\d.]+)", t)
            # a data-generation run (its page is /datagen/N/) plays the engine against itself to make
            # positions to train on: games, but no match and no measurement
            kind = ("gauntlet" if key[0] == "gauntlet" else "datagen" if key[0] == "datagen"
                    else ("sprt" if llr else ("tune" if tune else "fixed")))
            w = {"id": key[1], "section": section, "kind": kind,
                 "games": int(g.group(1)) if g else (int(tune.group(1)) if tune else 0),
                 "wld": tuple(int(x) for x in g.groups()[1:]) if g else None,
                 "elo": float(elo.group(1)) if elo else None, "ci": float(elo.group(2)) if elo else None}
            if llr:
                w["llr"], w["lo"], w["hi"] = (float(x) for x in llr.groups())
                w["status"] = "pass" if w["llr"] >= w["hi"] else ("fail" if w["llr"] <= w["lo"] else "stop")
            out[key] = w
    return out


def signed(v, digits=2):
    return ("%+." + str(digits) + "f") % v


def shown(elo, ci):
    """An Elo result as its test page shows it: two decimals, with the 95% interval."""
    return "%s +- %.2f" % (signed(elo), ci)


def page_result(page):
    """(Elo, interval, games) from a test's own page, or None if the page has no result."""
    t = text_of(page)
    e = re.search(r"Elo \| (-?[\d.]+) \+- ([\d.]+)", t)
    g = re.search(r"Games \| N: (\d+)", t)
    return (float(e.group(1)), float(e.group(2)), int(g.group(1))) if e and g else None


STREAMS = 2    # pages read at the same time. The bench runs on a small server, and its workers need it too


def fetch_pages(urls, via):
    """These pages, keyed by address, read in STREAMS streams. Through `via` a stream is one remote call,
    each page followed by its curl's exit status. A page the call did not bring back whole is read again
    on its own (fetch tries a few times), and one that never comes is left out."""
    urls = list(urls)
    if not via:
        return {u: fetch(u, via) for u in urls}

    def stream(part):
        remote = ("for u in %s; do echo \"@@@PAGE $u\"; curl -sL --max-time 40 \"$u\"; rc=$?; echo; echo \"@@@END $u $rc\"; done"
                  % " ".join("'%s'" % u for u in part))
        return subprocess.run(via.split() + [remote], capture_output=True, timeout=900).stdout.decode("utf-8", "replace")

    with concurrent.futures.ThreadPoolExecutor(STREAMS) as pool:
        out = "".join(pool.map(stream, [urls[i::STREAMS] for i in range(STREAMS) if urls[i::STREAMS]]))
    pages = {}
    for chunk in out.split("@@@PAGE ")[1:]:
        head, _, body = chunk.partition("\n")
        body, end, status = body.rpartition("@@@END ")
        if end and status.split()[:2] == [head.strip(), "0"]:
            pages[head.strip()] = body
    for u in urls:
        if u not in pages:
            page = fetch(u, via)
            if page:
                pages[u] = page
    return pages


# ---------------------------------------------------------------- a gauntlet's page

def rows_of(page, anchor):
    """The rows of the table inside the element with this id, each a list of its cells' text."""
    i = page.index('id="%s"' % anchor)
    table = page[i: page.index("</table>", i)]
    return [[text_of(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, flags=re.S)]
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", table, flags=re.S)]


def pm(cell):
    """A rating and its error from a cell of the bench's table, which prints them around a plus-minus sign."""
    a, b = re.match(r"\s*(-?[\d.]+)\s*±\s*([\d.]+)", cell).groups()
    return float(a), float(b)


def whole(v):
    """A number without a needless decimal part, so 10.0 becomes 10 and '0.10' becomes 0.1."""
    v = float(v)
    return int(v) if v == int(v) else v


def read_gauntlet(gid, page, date):
    text = text_of(page)
    sha = re.search(r"Dev Sha ([0-9a-f]{40})", text).group(1)
    net = re.search(r"Dev Network (\S+)", text).group(1)
    tc = re.search(r"Time ([\d.]+)\+([\d.]+)", text)
    each = int(re.search(r"Games Each (\d+)", text).group(1))
    g = re.search(r"Games \| N: (\d+) W: (\d+) L: (\d+) D: (\d+)", text)
    lists = []
    for r in rows_of(page, "ratings")[1:]:
        rating, err, own = float(r[1]), float(r[2].replace("±", "")), float(r[3].replace("±", ""))
        scale, scale_err = pm(r[5])
        lists.append({"list": r[0], "rating": whole(rating), "error": whole(err), "fromGames": whole(own), "spread": whole(float(r[4])),
                      "scale": scale, "scaleError": scale_err, "opponents": int(r[6]), "games": int(r[7])})
    head = rows_of(page, "opponents")[0]
    i = page.index('id="opponents"')
    tests = [int(n) for n in re.findall(r'class="gauntlet-opponent"><a href="/test/(\d+)/"', page[i: page.index("</table>", i)])]
    opponents, lost = [], 0
    for k, r in enumerate(rows_of(page, "opponents")[1:]):
        elo, elo_err = pm(r[8])
        implied, implied_err = pm(r[9])
        lost += int(r[11]) + int(r[12])
        # the bench calls its Stockfish 19 build "ob_19", and the site names the release
        opponents.append({"name": {"Stockfish ob_19": "Stockfish 19"}.get(r[0], r[0]), "test": tests[k] if k < len(tests) else None,
                          "rating": int(r[1]), "games": int(r[2].split("/")[0]), "w": int(r[3]), "l": int(r[4]), "d": int(r[5]),
                          "score": float(r[7].rstrip("%")), "elo": elo, "eloError": elo_err,
                          "implied": whole(implied), "impliedError": whole(implied_err), "expected": float(r[10].rstrip("%"))})
    main = next(x for x in lists if x["list"] == head[1])
    return {
        "note": "The gauntlet on the home page. Written by tools/bench_update.py --gauntlet %d. Run tools/stamp.py site afterwards." % gid,
        "id": gid, "href": "%s/gauntlet/%d/" % (BENCH, gid), "date": date,
        "sha": sha, "network": re.sub(r"^luminex_|_i8\.nnue$", "", net), "tc": "%s+%s" % (whole(tc.group(1)), whole(tc.group(2))),
        "each": each, "games": int(g.group(1)), "w": int(g.group(2)), "l": int(g.group(3)), "d": int(g.group(4)),
        "lostOnTimeOrCrashed": lost,
        "list": main["list"], "rating": main["rating"], "error": main["error"], "fromGames": main["fromGames"],
        "spread": main["spread"], "scale": main["scale"], "scaleError": main["scaleError"],
        "lists": lists, "opponents": opponents,
    }


def still_quoting(previous):
    """Lines of the pages and parts that quote the gauntlet shown before: its rating or its count of games.

    The figure and the footer are left out: tools/stamp.py rewrites both.
    """
    needles = ["%s +- %s" % (previous.get("rating"), previous.get("error")), N(previous.get("games", 0))]
    files = []
    for folder, _, names in os.walk(ROOT):
        files += [os.path.join(folder, n) for n in names if n.endswith(".html")]
    parts = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
    files += [os.path.join(parts, n) for n in sorted(os.listdir(parts)) if n.endswith(".html")]
    found = []
    for path in sorted(files):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for region in ("gauntlet", "footer"):
            text = re.sub(r"<!-- @%s -->.*?<!-- /@%s -->" % (region, region),
                          lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)          # keep the line numbers
        for no, line in enumerate(text.split("\n"), 1):
            for needle in needles:
                at = line.find(needle)
                if at >= 0:
                    plain = re.sub(r"<[^>]+>", "", line[max(0, at - 70): at + len(needle) + 50]).strip()
                    found.append("%s:%d  ...%s..." % (os.path.relpath(path, os.path.dirname(ROOT)).replace(os.sep, "/"), no, plain))
                    break
    return found


# ---------------------------------------------------------------- CCRL 40/15

def ccrl_name(version):
    """The name CCRL's testers give a version of Luminex on one CPU."""
    return "Luminex %s 64-bit" % version


def ccrl_count(s):
    """A count as CCRL writes it (2'511'001, or 30) as a number."""
    return int(s.replace("'", "").replace(",", ""))


def ccrl_place(listing, name, elo):
    """The place on CCRL's main list, which ranks every engine by its best version, and how many engines it ranks.
    Nothing where the version is not on it, or stands there with another rating than on its own page."""
    rows = re.findall(r'<td rowspan=2 class="number">(?:<b>)?(\d+)[^<]*(?:</b>)?</td><td rowspan=2 class="name">(.*?)</td>'
                      r'<td rowspan=2 class="number_left">(?:<b>)?(\d+)', listing, flags=re.S)
    for place, cell, rating in rows:
        if text_of(cell).strip() == name and int(rating) == elo:
            return {"rank": int(place), "of": len(rows)}
    return {}


def read_ccrl(page, version, listing=""):
    """What CCRL 40/15's page for one version says, as ccrl.json keeps it, or None.

    The page (engine_details.cgi, one engine) has the rating and its interval beside the engine's name,
    with a rank between them once the version stands on the main list, a row for each opponent with that
    engine's rating, the games and their results under the table, and the day games were last added to the
    list. None when the page names no such engine (the list has not played that version) or has changed shape.
    listing is the main list, for the place there.
    """
    name = ccrl_name(version)
    text = text_of(page)
    # the page writes the lower bound with U+2212 for its minus
    head = re.search(r"%s (?:#\S+\s+)?\((\d+) \+(\d+) [-%s](\d+) \)" % (re.escape(name), chr(0x2212)), text)
    total = re.search(r"([\d',]+) games: ([\d',]+) wins, ([\d',]+) losses, ([\d',]+) draws \([\d.]+%\), score: ([\d.]+)%", text)
    added = re.search(r"Last games added on (\w+ \d{1,2}, \d{4})", text)
    rated = [int(r) for r in re.findall(r'<tr class="r[eo]">.*?<td class="rating">(?:<[^>]+>)*(\d+)', page, flags=re.S)]
    if not (head and total and added and rated):
        return None
    games, wins, losses, draws = (ccrl_count(total.group(i)) for i in (1, 2, 3, 4))
    place = ccrl_place(listing, name, int(head.group(1)))
    return {
        "note": "What CCRL 40/15 says about the release: its part of the card \"On independent lists\" in \"Where it stands\" "
                "on the home page. Written by tools/bench_update.py --ccrl. Run tools/stamp.py site afterwards.",
        "list": "CCRL 40/15", "engine": name,
        "href": CCRL_PAGE % urllib.parse.quote(name) + "#" + re.sub(r"[ .]", "_", name),
        "listHref": CCRL_MAIN if place else CCRL_LIST,
        "updated": datetime.datetime.strptime(added.group(1), "%B %d, %Y").strftime("%d %B %Y").lstrip("0"),
        "version": version,
        "elo": int(head.group(1)), "plus": int(head.group(2)), "minus": int(head.group(3)), **place,
        "games": games, "wins": wins, "draws": draws, "losses": losses, "score": float(total.group(5)),
        "opponents": len(rated), "lowest": min(rated), "highest": max(rated),
    }


def ccrl_line(c):
    pm = "+- %d" % c["plus"] if c["plus"] == c["minus"] else "+%d -%d" % (c["plus"], c["minus"])
    place = ", place %d of %d" % (c["rank"], c["of"]) if c.get("rank") else ""
    return "CCRL 40/15, games to %s: v%s at %d %s%s from %s games (+%d =%d -%d, %.1f%%) against %d engines rated %d to %d" % (
        c["updated"], c["version"], c["elo"], pm, place, N(c["games"]), c["wins"], c["draws"], c["losses"], c["score"],
        c["opponents"], c["lowest"], c["highest"])


# ---------------------------------------------------------------- the Computer Chess Index

def long_date(iso):
    """'2026-11-15' as the site writes a date: '15 November 2026'."""
    return datetime.date.fromisoformat(iso).strftime("%d %B %Y").lstrip("0")


def cci_clock(text):
    """A time control as the site writes one, so '8.0+0.08s' becomes '8+0.08' and '2m24s+1.12s' becomes '144+1.12'."""
    base, inc = text.strip().split("+")
    m = re.fullmatch(r"(?:(\d+)m)?(?:([\d.]+)s?)?", base)
    return "%s+%s" % (whole(int(m.group(1) or 0) * 60 + float(m.group(2) or 0)), whole(inc.rstrip("s")))


def release_version():
    """The release the home page names (softwareVersion in its JSON-LD)."""
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as fh:
        return re.search(r'"softwareVersion":\s*"([\d.]+)"', fh.read()).group(1)


def cci_list_places(listing, version, cells):
    """Where the version stands on CCI's complete list (one row an engine, its newest version, rated on the
    machine the list is kept on): its place at each time control among the engines rated there, by the list's
    own rating. The list is written once a day and the engine's page every few hours, so the two can be a point
    apart. Only when the list's row is this version and its ratings lie inside the cells' intervals: on another
    machine the same version stands about a hundred points away."""
    import csv
    import io as _io
    try:
        rows = list(csv.DictReader(_io.StringIO(listing)))
    except csv.Error:
        return {}
    mine = next((r for r in rows if r.get("Engine") == "Luminex" and r.get("Version") == version), None)
    if not mine:
        return {}
    out = {}
    for x in cells:
        v = (mine.get(x["tc"]) or "").strip()
        if not v.lstrip("-").isdigit() or abs(int(v) - x["elo"]) > x["range"]:
            return {}
        rated = [int(r[x["tc"]]) for r in rows if (r.get(x["tc"]) or "").strip().lstrip("-").isdigit()]
        out[x["tc"]] = (1 + sum(1 for e in rated if e > int(v)), len(rated))
    return out


def read_cci(page, version, listing=""):
    """What CCI's file for Luminex says about one version, as cci.json keeps it.

    engines/Luminex.json (a Markdown page until 7 December 2026) has a row in DetailedEvaluationResults
    for every version, time control and machine: the rating, its range and the number of games. Of the
    machines that have played the version, the one with the most time controls is taken (the first in
    Ratings, if several have as many). Each figure's change over the version before is that machine's
    table of versions (Ratings, newest first) read one row down.
    """
    data = json.loads(page)
    generated = data["Engine"]["Generated"][:10]
    machines = {m: r.get("CPU") for m, r in data.get("Ratings", {}).items()}
    listed = list(machines)
    order, by = [], {}
    for r in data["DetailedEvaluationResults"]:
        if r["Version"] not in order:
            order.append(r["Version"])
        if r["Version"] != version:
            continue
        name, clock = re.match(r"(\w+)\s*<sub>\((.*?)\)</sub>", r["TimeControl"]).groups()
        by.setdefault(r["Variant"], []).append({"machine": r["Variant"], "tc": name, "clock": cci_clock(clock),
                                                "elo": int(r["Elo"]), "range": int(r["Range"]), "games": int(r["Matches"])})
    machine = max(by, key=lambda k: (len(by[k]), -listed.index(k) if k in listed else -len(listed))) if by else None
    cells = sorted(by.get(machine, []), key=lambda r: float(r["clock"].split("+")[0]))
    entries = data["Ratings"].get(machine, {}).get("Entries", []) if machine else []
    published = {e["Version"]: e.get("Published") for e in entries if e.get("Published")}
    deltas, previous = {}, None
    for i, e in enumerate(entries):
        if e["Version"] == version and i + 1 < len(entries):
            before = entries[i + 1]
            for r in cells:
                if isinstance(e.get(r["tc"]), int) and isinstance(before.get(r["tc"]), int):
                    deltas[r["tc"]] = e[r["tc"]] - before[r["tc"]]
            previous = before["Version"] if deltas else None
    places = cci_list_places(listing, version, cells) if listing else {}
    for r in cells:
        if r["tc"] in deltas and previous:
            r["delta"] = deltas[r["tc"]]
        if r["tc"] in places:
            r["rank"], r["of"] = places[r["tc"]]
    return {
        "note": "What the Computer Chess Index says about the release: its figure in \"Where it stands\" on the home page. "
                "Written by tools/bench_update.py --cci. Run tools/stamp.py site afterwards.",
        "href": CCI_PAGE, "generated": long_date(generated), "version": version,
        "published": long_date(published[version]) if version in published else None,
        "newest": order[0] if order else None,              # the newest version the list has played
        "machine": machine, "machineName": machines.get(machine),
        "previous": previous if deltas else None, "listHref": CCI_LIST if listing else None,
        "cells": [{k: r[k] for k in ("tc", "clock", "elo", "range", "games", "delta", "rank", "of") if k in r} for r in cells],
    }


def cci_line(c):
    if not c["cells"]:
        return "CCI, page of %s: v%s is not on it (the newest it has played: %s)" % (c["generated"], c["version"], c["newest"] or "none")
    return "CCI, page of %s: v%s on %s (%s): %s" % (
        c["generated"], c["version"], c["machine"], c["machineName"],
        ", ".join("%s %s %d +- %d from %s game%s" % (x["tc"], x["clock"], x["elo"], x["range"], N(x["games"]), "" if x["games"] == 1 else "s")
                  for x in c["cells"]))


# ---------------------------------------------------------------- main

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")          # a console that cannot show a character prints "?" for it
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true", help="write the counters and dates into the pages")
    ap.add_argument("--gauntlet", type=int, default=0, help="write gauntlet.json from this gauntlet's page")
    ap.add_argument("--ccrl", nargs="?", const="", default=None, metavar="VERSION",
                    help="write ccrl.json from CCRL 40/15's page for Luminex (default version: the release the home page names)")
    ap.add_argument("--cci", nargs="?", const="", default=None, metavar="VERSION",
                    help="write cci.json from CCI's page for Luminex (default version: the release the home page names)")
    ap.add_argument("--from", dest="src", default="",
                    help="a folder of saved pages: index1.html ..., users.html, gauntletN.html, ccrl.html, cci.json, cci.csv")
    ap.add_argument("--via", default="ssh -n oracle", help='command that runs curl elsewhere ("" = fetch from here)')
    ap.add_argument("--date", default="", help='the date to write, e.g. "12 November 2026" (default: today, in UTC)')
    ap.add_argument("--no-pages", action="store_true", help="do not read every row's test page (faster; Elo figures are then not checked)")
    a = ap.parse_args()
    # UTC, like the bench's and GitHub's own dates and the names of the development builds
    today = a.date or datetime.datetime.now(datetime.timezone.utc).strftime("%d %B %Y").lstrip("0")

    def cci_now(version):
        """CCI's page as cci.json would keep it, or None if the page did not come back."""
        page = (open(os.path.join(a.src, "cci.json"), encoding="utf-8", errors="replace").read() if a.src and os.path.exists(os.path.join(a.src, "cci.json"))
                else ("" if a.src else fetch(CCI_RAW, a.via)))
        try:
            parsed = json.loads(page)
        except ValueError:
            return None
        if not isinstance(parsed, dict) or "DetailedEvaluationResults" not in parsed or "Generated" not in parsed.get("Engine", {}):
            return None
        listing = (open(os.path.join(a.src, "cci.csv"), encoding="utf-8", errors="replace").read() if a.src and os.path.exists(os.path.join(a.src, "cci.csv"))
                   else ("" if a.src else fetch(CCI_LIST_RAW, a.via)))
        return read_cci(page, version, listing)

    def ccrl_now(version):
        """CCRL 40/15's page as ccrl.json would keep it, or None if the page did not come back or names no such engine."""
        def got(saved, url):
            path = os.path.join(a.src, saved) if a.src else ""
            if path and os.path.exists(path):
                return open(path, encoding="utf-8", errors="replace").read()
            return "" if a.src else fetch(url, a.via)
        page = got("ccrl.html", CCRL_PAGE % urllib.parse.quote(ccrl_name(version)))
        return read_ccrl(page, version, got("ccrl_main.html", CCRL_MAIN)) if page else None

    ccrl_path = os.path.join(ROOT, "assets", "data", "ccrl.json")
    if a.ccrl is not None:
        version = a.ccrl or release_version()
        data = ccrl_now(version)
        if not data:
            sys.exit("CCRL 40/15's page did not come back, names no %s yet, or changed shape. Nothing was written." % ccrl_name(version))
        if os.path.exists(ccrl_path):
            with open(ccrl_path, encoding="utf-8") as fh:
                old = json.load(fh)
            if old.get("version") == version and old.get("gauntlet"):
                data["gauntlet"] = old["gauntlet"]          # written by hand, and true only of this version
        with open(ccrl_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(ccrl_line(data))
        if not data.get("gauntlet"):
            print('No "gauntlet" field: add our own gauntlet of this version, fitted to the list, by hand if one exists.')
        print("written to assets/data/ccrl.json. Now run: python -I tools/stamp.py site")
        return

    cci_path = os.path.join(ROOT, "assets", "data", "cci.json")
    if a.cci is not None:
        data = cci_now(a.cci or release_version())
        if not data:
            sys.exit("CCI's page for Luminex did not come back, or it changed shape.")
        with open(cci_path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print(cci_line(data))
        print("written to assets/data/cci.json. Now run: python -I tools/stamp.py site")
        return

    if a.gauntlet:
        page = (open(os.path.join(a.src, "gauntlet%d.html" % a.gauntlet), encoding="utf-8", errors="replace").read() if a.src
                else fetch("%s/gauntlet/%d/" % (BENCH, a.gauntlet), a.via))
        if 'id="opponents"' not in page:
            sys.exit("Gauntlet %d's page did not come back, or it changed shape." % a.gauntlet)
        path = os.path.join(ROOT, "assets", "data", "gauntlet.json")
        date, kept, previous = today, {}, None
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                old = json.load(fh)
            if old.get("id") == a.gauntlet:
                kept = {k: old[k] for k in HAND_WRITTEN if old.get(k)}      # what was written by hand stays,
                previous = old.get("previous")            # and so does the gauntlet it is compared with
                if not a.date:                            # and the same gauntlet keeps the date it was first read
                    date = old.get("date", today)
            elif old.get("id"):
                # a new gauntlet: the one shown until now becomes the one the figure compares it with
                previous = {k: old[k] for k in ("id", "href", "date", "sha", "network", "tc", "each", "games",
                                                "list", "rating", "error", "fromGames") if k in old}
                previous["opponents"] = sorted(o["name"] for o in old.get("opponents", []))
        data = read_gauntlet(a.gauntlet, page, date)
        data.update(kept)
        if previous:
            data["previous"] = previous
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        print("gauntlet %d: %s +- %s on %s, %s games against %d opponents (%s, %s), written to assets/data/gauntlet.json"
              % (a.gauntlet, data["rating"], data["error"], data["list"], N(data["games"]), len(data["opponents"]), data["sha"][:8], data["network"]))
        print("tools/stamp.py redraws the figure and fills every <!--@g:...--> value in the pages and the footer.")
        print("By hand on the home page: the chronicle chart's last point (data-points, its headline and its hidden")
        print("table) and a chronicle entry. Then: python -I tools/stamp.py site")
        if previous:
            quoting = still_quoting(previous)
            if quoting:
                print("\nlines that still quote gauntlet %s (%s +- %s, %s games). History may stay, but anything else is stale:"
                      % (previous.get("id"), previous.get("rating"), previous.get("error"), N(previous.get("games", 0))))
                for line in quoting:
                    print("  " + line)
        return

    # ---- read the bench
    pages = []
    if a.src:
        i = 1
        while os.path.exists(os.path.join(a.src, "index%d.html" % i)):
            pages.append(open(os.path.join(a.src, "index%d.html" % i), encoding="utf-8", errors="replace").read())
            i += 1
        users = open(os.path.join(a.src, "users.html"), encoding="utf-8", errors="replace").read()
    else:
        users = fetch(BENCH + "/users/", a.via)
        first = fetch(BENCH + "/index/1/", a.via)
        last = max((int(n) for n in re.findall(r'href="/index/(\d+)"', first)), default=1)      # its pager names the last page
        later = ["%s/index/%d/" % (BENCH, i) for i in range(2, last + 1)]
        got = fetch_pages(later, a.via)
        if len(got) < len(later):
            sys.exit("A page of the bench's list did not come back: run it again.")
        pages = [first] + [got[u] for u in later]
        users_after = fetch(BENCH + "/users/", a.via)
    ws = workloads(pages)
    if not ws:
        sys.exit("No workloads found: the bench did not answer, or its pages changed shape.")
    m = re.search(r"Username\s+Games\s+Tests.*?([\d,]{5,})\s+\d+", text_of(users))
    if not m:
        sys.exit("The users page did not give a count of games.")
    played = int(m.group(1).replace(",", ""))
    if not a.src:
        m2 = re.search(r"Username\s+Games\s+Tests.*?([\d,]{5,})\s+\d+", text_of(users_after))
        if m2 and int(m2.group(1).replace(",", "")) != played:
            print("note: games were being played while the pages were read, so run again for a still count")

    kinds = {k: [] for k in KINDS}
    for w in ws.values():
        kinds[w["kind"]].append(w)
    games = {k: sum(w["games"] for w in v) for k, v in kinds.items()}
    listed = sum(games.values())
    gone = played - listed
    done = [w for w in kinds["sprt"] if w["section"] == "Finished"]
    passed = [w for w in done if w["status"] == "pass"]
    running = [w for w in ws.values() if w["section"] != "Finished"]

    print("workloads on the list: %d  (%d SPRTs, %d fixed-length matches, %d gauntlets, %d tuning runs, %d data-generation runs, %d not finished)"
          % (len(ws), len(kinds["sprt"]), len(kinds["fixed"]), len(kinds["gauntlet"]), len(kinds["tune"]), len(kinds["datagen"]), len(running)))
    print("SPRTs finished: %d  (passed %d, failed %d, stopped %d)"
          % (len(done), len(passed), sum(w["status"] == "fail" for w in done), sum(w["status"] == "stop" for w in done)))
    print("games: %s by the bench's own count, %s on the list (SPRTs %s, tunes %s, matches %s, gauntlets %s, data generation %s) and %s in runs since deleted"
          % (N(played), N(listed), N(games["sprt"]), N(games["tune"]), N(games["fixed"]), N(games["gauntlet"]), N(games["datagen"]), N(gone)))
    if gone < 0:
        sys.exit("The list holds more games than the bench has counted: read the pages again.")

    # ---- compare with the record
    path = os.path.join(ROOT, "assets", "data", "tests.json")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    have = {t["test"]: t for t in data["tests"]}
    left_off = set(data.get("leftOff", []))
    missing = [w for w in done if w["id"] not in have and w["id"] not in left_off]
    # the list shows an SPRT's LLR but not its Elo: that is on the test's own page
    wanted = [w["id"] for w in missing if w["elo"] is None] + ([] if a.no_pages else [t["test"] for t in data["tests"]])
    test_pages = {} if a.src else fetch_pages([BENCH + "/test/%d/" % i for i in wanted], a.via)
    if missing:
        print("\nfinished SPRTs not in tests.json (write a title, check the label, then paste):")
        for w in sorted(missing, key=lambda w: -w["id"]):
            got = page_result(test_pages.get(BENCH + "/test/%d/" % w["id"], ""))
            if w["elo"] is None and got:
                w["elo"], w["ci"] = got[:2]
            label = {"pass": "Passed", "fail": "Failed", "stop": "Stopped, unresolved"}[w["status"]]
            text = shown(w["elo"], w["ci"]) if w["elo"] is not None else "TODO: Elo +- interval from the test's page"
            print(json.dumps({"test": w["id"], "title": "TODO: what the change was, in one plain line", "href": BENCH + "/test/%d/" % w["id"],
                              "ref": "TODO", "games": w["games"], "elo": w["elo"], "ci": w["ci"],
                              "text": text, "status": w["status"], "label": label}, ensure_ascii=False) + ",")
    tests_on_bench = {w["id"]: w for w in ws.values() if w["kind"] in ("sprt", "fixed")}
    stale = []
    for t in data["tests"]:
        w = tests_on_bench.get(t["test"])
        if w and w["games"] != t["games"]:
            stale.append("  test %d: tests.json has %s games; the bench has %s" % (t["test"], N(t["games"]), N(w["games"])))
    if stale:
        print("\nrows of tests.json that no longer match the bench:")
        print("\n".join(stale))
    unlisted = [t["test"] for t in data["tests"] if t["test"] not in tests_on_bench]
    if unlisted:
        print("\nin tests.json but no longer on the bench's list: %s" % ", ".join(str(n) for n in unlisted))
    # Every Elo the record shows is its test page's: the page is read for each row. (The list gives
    # an SPRT's LLR, not its Elo, and the bench's intervals have changed with its code before.)
    off = []
    if not a.src and not a.no_pages:
        for t in data["tests"]:
            got = page_result(test_pages.get(BENCH + "/test/%d/" % t["test"], ""))
            if not got:
                off.append((t, None))
            elif abs(got[0] - t["elo"]) > 0.004 or abs(got[1] - t["ci"]) > 0.004 or got[2] != t["games"] or t.get("text") != shown(got[0], got[1]):
                off.append((t, got))
        if off:
            print("\nrows of tests.json that differ from their test page%s:" % (" (corrected below)" if a.write else ", and --write corrects them"))
            for t, got in off:
                print("  test %d: tests.json %s, %s games; the page %s" % (
                    t["test"], t.get("text"), N(t["games"]), "has no result" if not got else "%s, %s games" % (shown(got[0], got[1]), N(got[2]))))
    if not (missing or stale or unlisted or off):
        print("\ntests.json matches the bench%s." % ("" if a.src or a.no_pages else ", and every row its test page"))
    if kinds["gauntlet"]:
        gpath = os.path.join(ROOT, "assets", "data", "gauntlet.json")
        on_site = json.load(open(gpath, encoding="utf-8")).get("id") if os.path.exists(gpath) else None
        newest = max(w["id"] for w in kinds["gauntlet"] if w["section"] == "Finished") if any(w["section"] == "Finished" for w in kinds["gauntlet"]) else None
        if newest and newest != on_site:
            print("\nthe newest finished gauntlet is %d, and the site shows %s (python -I tools/bench_update.py --gauntlet %d)" % (newest, on_site or "none", newest))
    # CCRL 40/15 adds games now and then: say when its page has moved on from ccrl.json
    if os.path.exists(ccrl_path):
        with open(ccrl_path, encoding="utf-8") as fh:
            kept = json.load(fh)
        version = release_version()
        now = ccrl_now(version)
        if not now:
            print("\nCCRL 40/15's page did not come back, or names no %s yet: ccrl.json (v%s) was not checked."
                  % (ccrl_name(version), kept.get("version")))
        elif any(now.get(k) != kept.get(k) for k in ("version", "updated", "elo", "plus", "minus", "games")):
            print("\nCCRL 40/15's page has moved on from ccrl.json (python -I tools/bench_update.py --ccrl):")
            print("  the site:  " + ccrl_line(kept))
            print("  the list:  " + ccrl_line(now))
    # the Computer Chess Index adds games every day: say when its page has moved on from cci.json
    if os.path.exists(cci_path):
        with open(cci_path, encoding="utf-8") as fh:
            kept = json.load(fh)
        now = cci_now(release_version())
        if not now:
            print("\nCCI's page for Luminex did not come back, or it changed shape: cci.json was not checked.")
        elif any(now.get(k) != kept.get(k) for k in ("version", "generated", "machine", "cells", "newest")):
            print("\nCCI's page has moved on from cci.json (python -I tools/bench_update.py --cci):")
            print("  the site:  " + cci_line(kept))
            print("  the list:  " + cci_line(now))

    if not a.write:
        print("\nnothing written (pass --write to update the counters and dates)")
        return

    # ---- write the counters
    def sub(s, pattern, repl, count, where):
        out, n = re.subn(pattern, repl, s)
        if n != count:
            sys.exit("%s: expected %d place(s) for %s, found %d; nothing was written" % (where, count, pattern[:50], n))
        return out

    odo = r'(<dt>%s</dt><dd class="num[^"]*"><span data-odo>)[^<]+(</span>)'
    home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    home = sub(home, r'(data-wall-games>)[\d,]+(<)', r"\g<1>%s\g<2>" % N(played), 2, "home")     # the ride's last scale and its step (tools/wall.py writes it too)
    home = sub(home, odo % "SPRTs run", r"\g<1>%d\g<2>" % len(done), 1, "home")
    home = sub(home, odo % "Passed", r"\g<1>%d\g<2>" % len(passed), 1, "home")
    home = sub(home, odo % "OpenBench games", r"\g<1>%s\g<2>" % N(played), 1, "home")
    home = sub(home, r"(oldest on the left, as of )\d{1,2} \w+ \d{4}(\.)", r"\g<1>%s\g<2>" % today, 1, "home")

    tests = open(os.path.join(ROOT, "tests", "index.html"), encoding="utf-8").read()
    tests = sub(tests, odo % "SPRTs run", r"\g<1>%d\g<2>" % len(done), 1, "tests")
    tests = sub(tests, odo % "Passed", r"\g<1>%d\g<2>" % len(passed), 1, "tests")
    tests = sub(tests, odo % "OpenBench games", r"\g<1>%s\g<2>" % N(played), 1, "tests")
    tests = sub(tests, r"(newest first, as of )\d{1,2} \w+ \d{4}(\.?)", r"\g<1>%s\g<2>" % today, 1, "tests")

    def count(n, one, many):
        return "%d %s" % (n, one if n == 1 else many)

    parts = [count(len(kinds["sprt"]), "SPRT", "SPRTs"), count(len(kinds["fixed"]), "fixed-length match", "fixed-length matches")]
    played_by = ["The SPRTs played %s of the games" % N(games["sprt"]), "the tuning runs %s" % N(games["tune"]), "the matches %s" % N(games["fixed"])]
    if kinds["gauntlet"]:
        parts.append(count(len(kinds["gauntlet"]), "gauntlet", "gauntlets"))
        played_by.append("the gauntlets %s" % N(games["gauntlet"]))
    parts.append(count(len(kinds["tune"]), "SPSA tuning run", "SPSA tuning runs"))
    if kinds["datagen"]:
        parts.append(count(len(kinds["datagen"]), "run that plays the engine against itself for training data",
                           "runs that play the engine against itself for training data"))
        played_by.append("the training-data runs %s" % N(games["datagen"]))
    still = "" if not running else (", one of them not finished" if len(running) == 1 else ", %d of them not finished" % len(running))
    rest = "" if not gone else ". Another %s were played in runs since deleted from the list" % N(gone)
    line = ("OpenBench's list holds %d runs%s: %s and %s. %s and %s%s."
            % (len(ws), still, ", ".join(parts[:-1]), parts[-1], ", ".join(played_by[:-1]), played_by[-1], rest))
    tests = sub(tests, r'(<p class="statline"[^>]*>)[^<]*(</p>)', lambda mo: mo.group(1) + line + mo.group(2), 1, "tests")
    data["asOf"] = today
    for t, got in off:                                    # the rows take their page's figures
        if got:
            t["elo"], t["ci"], t["games"], t["text"] = got[0], got[1], got[2], shown(got[0], got[1])

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(home)
    with open(os.path.join(ROOT, "tests", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tests)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("\nwritten: %d SPRTs, %d passed, %s games, as of %s. Now run: python -I tools/stamp.py site" % (len(done), len(passed), N(played), today))


if __name__ == "__main__":
    main()
