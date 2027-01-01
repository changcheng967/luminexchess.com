# luminexchess.com

The website of [Luminex](https://github.com/changcheng967/Luminex), an open-source UCI chess engine.

`site/` is the whole website: plain HTML, CSS and JavaScript with no build step and no
third-party requests, apart from one call a page to the GitHub API for the latest release
and, on the download page, the current development build (the pages carry the current
release's links as a fallback), and Lichess's public API while the home page's Lichess card
is on screen (the card carries a copy of everything it shows, taken at the last build).

## Pages

| Address | File | What it holds |
|---|---|---|
| `/` | `site/index.html` | The ride (a real position pulled back to every game the bench has played), the strength (the newest gauntlet, the release against the one before it, the independent lists CCRL 40/15 and the Computer Chess Index, and the bot luminexbot live on Lichess), the method, three scenes from inside the engine, the chronicle with the rating chart, downloads |
| `/games/` | `site/games/index.html` | The game viewer: five of Luminex's wins against Stockfish 19 in gauntlet 15, with both engines' scores |
| `/tests/` | `site/tests/index.html` | The record of every SPRT, and what is not in it |
| `/engine/` | `site/engine/index.html` | A search growing in light behind the title, real searches replayed live, the six parts (each a moving glyph), the search explained step by step, the chance of a quiet move to teach by hand, speed, the clock with a simulator of the engine's own time manager, the network with its inputs, its relations and the rows of its own design lit on a board whose pawns can be moved, one of its numbers added up in one byte, its generations, and training, its runs drawn as a lineage |
| `/download/` | `site/download/index.html` | Every build of the release, the development build with a link to each of its files, how to run and build it, questions |
| `/2026/` | `site/2026/index.html` | The engine's first year: every release and every passed test as a firework over the year's commits, the days, the climb on CCRL's list, and a thank you in 64 bits |
| any missing page | `site/404.html` | A lone knight |

Addresses from the time the site was one page still work: `/#strength`, `/#testing`,
`/#engine`, `/#history` and `/#download` are sections of the home page, and `/#games`,
`/#network` and `/#faq` are sent on to their new pages by `home.js`.

## How it is put together

- `site/assets/css/site.css` is shared by every page, `home.css` and `pages.css` add the
  home page and the other pages, and `year.css` the year 2026. The colours are the logo's: deep navy, cool ink, and one
  light, cyan running into violet, that means Luminex or a win. Amber is the opponent. By
  day the same site is printed on cool paper and the light becomes a deep teal ink.
- `site/assets/js/theme.js` runs in `<head>`: it marks the document `js` and, unless the
  visitor prefers reduced motion or has used the footer's "Reduce motion" switch, `motion`.
  Every scroll scene is keyed on `html.motion`, so without scripts or with reduced motion
  each page is complete and still.
- `site.js` holds what every page shares: scroll scenes (`Lux.scene`), the header, the
  rail, the pointer, the release lookup, things coming into the light once (`data-rise`),
  and the rolling number a page script may ask for. `board.js` draws a board from a FEN.
  `cells.js` holds the cells (one game a cell: the seeded scatter of a run's results, the
  colours, the wall of every run in boards of 64) and the chess the figures need
  (`Lux.chess`: a FEN's squares, what a piece attacks). `ride.js` is the home page's ride,
  `knight.js` the living logo, `wallview.js` the tests page's wall, `inputs.js` the engine
  page's network inputs, their relations and the board whose pawns can be moved, `rows.js` the
  network's rows for touching pawns, pawn shapes, the balance and passed pawns, worked out as the
  engine does it, `sum.js` the dial that adds up one of the network's numbers in one byte, piece
  by piece, `odds.js` the chance of a quiet move, the search's own learning rule with its constants,
  `think.js` the replayed searches, `tree.js` the search growing behind the title, `clock.js`
  the clock simulator, `term.js` the download page's terminal
  (a recorded session replayed at the engine's pace). `home.js` (the ride's sections: the ladder
  drawn from the gauntlet's rows, the four steps running the strip's newest tests, the chronicle),
  `viewer.js` (with the games page's field of every game), `tests.js` (with the river of every
  test), `engine.js`, `year.js` and `notfound.js` belong to one page each. `lichess.js` is the home
  page's Lichess card: while it is on screen it reads the bot account from Lichess's public
  API (ratings, the games since the copy, and the game in progress, streamed move by move)
  over the copy the page carries, one request at a time, and reads nothing when the card is
  off screen or the tab hidden.
- Animations move `transform` and `opacity` only. The Content Security Policy allows no
  inline styles, so scripts place things by setting CSS custom properties
  (`element.style.setProperty`).
- On a window 900 px or wider the home page's opening lies over the ride's first scale.
  `ride.js` (`layout()`) lets the drawing begin at `max(47vw, min(50vw, 700px))`, and
  `home.css` stops the opening's words 40 px short of that line and sizes its title to the
  column that leaves (`cqi`), so the words never run under the board: change both together.
- A link from another page to an anchor (`/#gauntlet`) arrives while the page is still
  taking its size: the home page's opening gets its scroll track, thousands of pixels, only
  when its game file is here. `site.js` therefore keeps the target in place until the page
  has settled or the visitor does something, and only then marks the document `is-settled`,
  which switches on smooth scrolling between anchors. A scene that changes the page's height
  after its data arrives asks for that wait with `Lux.wait()` and calls what it gets back
  when it is done. An anchor's target stops 96 px from the top (`scroll-padding-top` on the
  page plus `scroll-margin-top` on `[id]`).

## Design

Redesigned on 18 November 2026 from one idea, at the owner's wish to think again from
scratch. The rules of the unslop audit of 17 November no longer bind the site, but its facts
discipline does.

### One square of light is one game

The logo is a knight whose mane breaks into squares of light, and the site takes those
squares as its unit. A lit cell is a win, a dim one a draw, a dark one a loss, and cells are
laid out in boards of 64. The home page opens on a real position and pulls back, as the page
scrolls, to the game it is a frame of, the match that game is one cell of, the gauntlet of
twelve matches, and the wall of every game the bench has played (`ride.js`). The same cells
draw the match beside each game, the wall on the tests page and the network's inputs on the
engine page.

### The logo

The logo is the owner's (`luminex.jpg` in the engine repository), used as drawn: a rounded
tile in the header, footer and icons, and alive at the end of the home page and above the
phone hero, rebuilt from its own light one square per few pixels (`knight.js`).

### Light

Glow is kept for what is lit: a win, Luminex's figures, the word "measured", the thing under
the pointer. Pieces light the squares they attack, as 64-bit masks the engine would hold.

### Type

Schibsted Grotesk sets the words, heavy (800) and tight for words read once (headings, big
figures, the lit word in the logo's light) and plain for words read through. Fragment Mono
sets anything measured. The link-preview card is set the same way (`tools/logo_assets.py`).
Bodoni Moda, the face of the first redesign, went with the modern face of 25 November 2026.

### Motion

Motion comes from scrolling and from the pointer: the camera pulls back, figures roll into
place, the knight's squares scatter and settle. Nothing loops. Every scene has a still form
without motion, and the custom pointer stays on the owner's wish.

### Facts

Every Elo is written exactly as its test page shows it. A thing on a page gets one number, and
an older state's number never stands beside the current one.

### Writing

Every text the site shows, the data it reads and the code's comments are written in plain
sentences. There are no em or en dashes, semicolons, arrows, math signs, middle dots, curly
quotes, ellipsis characters or bold labels at the start of a line. A rating reads "3695 +- 7",
a range "2 to 4" and a negative number "-1.4".

## Tools

- `tools/think_record.py ENGINE tools/think_positions.json raw.json` records the engine
  thinking on the replay positions (`go movetime 10000`, one thread, Hash 64, every line kept),
  and `tools/think_json.py tools/think_positions.json raw.json GAMES.json
  site/assets/data/think.json` turns that into the engine page's replays: the engine's own lines,
  each line's time as nodes / nps (the lines carry none), the moves in notation by python-chess,
  and the search's real end. The stories under each replay are in `think_json.py` and are checked
  against the recording by hand. Record with the release's own binary (its network inside), on
  the test box rather than this laptop, and name the machine in `about` and in the engine page's
  lede. The replays since 28 November 2026 are v6.7.0's Linux build on one thread of an Intel
  Xeon Platinum 8269CY. The positions come from v6.7.0's two wins in gauntlet 8 that the games page
  showed until 18 December 2026, so `GAMES.json` is the `games.json` of that time
  (`git show 978ca16:site/assets/data/games.json`), and the board turns to
  the side the engine is thinking for. The opening's tree (`tree.js`) reads the first search, and the download
  page's terminal (`term.js`) replays each search as a session, from the `position` command the
  recording sent to the `bestmove` (with its `ponder`) the engine answered.
- `tools/stamp.py site` keeps the repeated parts in step and checks the pages. A page marks
  a region with `<!-- @name -->` and `<!-- /@name -->`, and the tool rewrites what is between
  them: the icon sprite, header and footer from `tools/parts/`, the starting position's
  pieces, the test charts and rows from `site/assets/data/tests.json` (the home page's
  strip is drawn at its own scale, a 24 px column a test, 250 px high, and scrolls
  sideways in a narrower frame), the gauntlet
  figure from `site/assets/data/gauntlet.json`, the card of independent lists (CCRL 40/15
  and the Computer Chess Index) from `site/assets/data/ccrl.json` and
  `site/assets/data/cci.json`, and the Lichess card's still form from
  `site/assets/data/lichess.json`. Inside a sentence, a value between
  `<!--@g:key-->` and `<!--/@g:key-->` is filled from `gauntlet.json` too (keys: `rating`,
  `n`, `e`, `games`, `day`, `count`, `tc`, `list`, `network`), so the pages and the
  footer quote the newest gauntlet without an edit. It then reports anything the Content
  Security Policy would block and any local link that leads nowhere, and dates the pages in
  `sitemap.xml` (today for a page with uncommitted changes, otherwise its last commit).
  Run it after editing a part, a page or a data file. Dates the tools write are UTC,
  like GitHub's, the bench's and the names of the development builds.
- `tools/bench_update.py` reads OpenBench and reports what the site should say: the totals
  (SPRTs run, passed, games), any finished SPRT that `tests.json` does not have yet (as an
  entry ready to paste, with the title left for you), any row that no longer matches the
  list or its own test page (every row's page is read, and `--no-pages` skips that), and
  a finished gauntlet newer than the one shown. With `--write` it also writes the totals,
  the sentence under them on the tests page, the "as of" date, and the Elo, interval and
  games of every row that differs from its test page. With `--gauntlet N` it
  writes `gauntlet.json` from that gauntlet's page, keeps the gauntlet shown until then in
  it as `previous`, and lists the lines that still quote that one. With `--ccrl` it writes
  `ccrl.json` from CCRL 40/15's page for Luminex, and with `--cci` it writes `cci.json`
  from the Computer Chess Index's page for Luminex. For each, the plain report says when
  the list's page has moved on from the file. It fetches through `ssh -n oracle` by
  default (`--via ""` fetches from this machine). The count of games is the bench's own
  (its Users page), which includes games of workloads deleted later, where the sum over the
  listed workloads does not.
  The home page's ride does not read `gauntlet.json`: it zooms out from a game of gauntlet 15 to
  that gauntlet's twelve matches, so it draws `site/assets/data/gauntlet-15.json`, a copy kept as
  it was. A new gauntlet changes the strength figure, the footnote and every `@g` value, not the
  ride. New showcase games change the ride too (its first game, `data-ply`, `data-test`, the
  copy of their gauntlet and the five scales' words), and the games page's hero holds the
  place of their fields in `pages.css` (`.gf-hold`). After writing a new gauntlet, drop `previous`
  from the file if the figure should not set the older rating beside the new one (it does not
  since 19 November). When a pull request's head played the games before its merge, write the
  commit on main that holds the same files into the field `main`, and the figure names that one.
- `tools/serve.py site 8137` serves the site locally with the headers from `site/_headers`.
- `tools/logo_assets.py ../Luminex/luminex.jpg site` draws the marks, icons, favicon, the
  light-only knight that `knight.js` builds the living logo from, and the link-preview card,
  all from the logo at the top of the engine repository (needs Pillow, and Playwright with a
  local Chrome for the card).
- `tools/wall.py` writes `site/assets/data/wall.json`: every run on the bench with its wins,
  draws and losses, read-only from the bench server's database through `ssh oracle`, for the
  wall of games (the home page's ride and the tests page). Run it after `bench_update.py --write`:
  it puts its own count of games, and the parts of that count in the sentence under the totals,
  into the pages, so that all of them come from the moment of the wall's cells and add up.
- `tools/lichess.py` takes the copy of the bot account luminexbot that the home page's Lichess
  card carries, `site/assets/data/lichess.json`: its ratings with their histories (worked out from
  the games, since Lichess's own rating history has been empty for the account since 18 December
  2026), every game
  it has played against another account (as Lichess counts them on its profile, so games
  against Lichess's own computer are left out) and the last game's final position. `--check`
  says how far the copy is behind Lichess. It reads Lichess from this machine, one request at
  a time. Then run `tools/stamp.py`.
- `tools/rows.py NETWORK.nnue` writes `site/assets/data/rows.json`, the pawn shapes and balances
  that have a row of their own in main's network, read from the network file and packed (38 KB
  to download). `rows.js` was compared with an independent reading of the same file in plain
  Python on 6,000 positions, and every row was the same. It also writes `sums.json`, the weights
  of six of the network's numbers for the first game of `games.json`, which `sum.js` adds up, so
  run it again when that game changes. It counts how many of White's 1,024 sums leave their
  window on the way in the game's first position, which the text beside the dial says.
- `tools/select_games.py` and `tools/export_games.py` choose and write the games in
  `site/assets/data/` (`games.json` and the PGN), and their docstrings name the archive the
  current games come from. Since 28 December 2026 they are five of Luminex's 25 wins against
  Stockfish 19 in gauntlet 15 (test 1251), two as White and three as Black. The viewer takes any
  number of games, and `cells.js` (`shownWin`) says which of a match's lit cells stands for
  which. The first game is also the home page's ride and the engine page's network inputs. The
  replays search positions of v6.7.0's wins in gauntlet 8, the games the page showed until
  18 December 2026.

## Hosting

A Cloudflare Worker named `luminexchess-com` serves `site/` as static assets at
https://luminexchess.com, and there is no Worker script. Cloudflare's Workers Builds is connected
to this repository:

- every push to `main` runs `wrangler deploy` and is live in about 40 seconds
- every push to another branch runs `wrangler preview` and publishes a preview of that branch

`wrangler.jsonc` holds what both need: the Worker's name, `site/` as the assets directory,
`not_found_handling: "404-page"` (an address that matches no file gets `site/404.html` with
status 404) and the `previews` block that `wrangler preview` refuses to run without.

`site/_headers` sets the security headers (including a strict Content Security Policy) and
the cache lifetimes. The OpenBench instance at https://bench.luminexchess.com runs
elsewhere, behind a Cloudflare Tunnel, and is not part of this repository.

The policy admits one script from outside: Cloudflare's Web Analytics beacon
(`https://static.cloudflareinsights.com`). Cloudflare adds its `<script>` tag to every page
at its edge, for browsers only, so it is in no file of this repository and `curl` does not
see it. The beacon reports to the site's own `/cdn-cgi/rum`, which `connect-src 'self'`
covers. Without the entry the policy blocks the script, every page logs an error in the
console, and Cloudflare counts no page views. To stop counting instead, turn Web Analytics
off for the site in the Cloudflare dashboard and take the host out of `script-src`.

A check of the live site needs a real browser for that reason: file hashes compared from
another machine miss what Cloudflare adds. From a network that cannot reach the domain,
open `ssh -N -D 1085 <server>` and point the browser at `socks5://127.0.0.1:1085`.

## Preview locally

```bash
python -I tools/serve.py site 8137
```

Then open http://127.0.0.1:8137. The server applies `site/_headers`, including the Content
Security Policy, so anything the policy would block in production shows up in the browser
console.

## Updating

### A new release

Release names, dates, links and sizes update themselves from GitHub in the visitor's browser,
and the download page's Network card finds the release's `.nnue` file by its ending, so a
renamed network is followed. The pages' own text is the fallback and has to be brought along
by hand: the tag, date, links and sizes in `site/index.html` and `site/download/index.html`
(search for the old tag), and `softwareVersion` in the home page's JSON-LD. The source for the
words is the release's notes on GitHub. Then, page by page:

- `/download/`: the four cards, the table of every build (file, processor, what it needs: the
  notes' Downloads table), the network card's file name, the questions. A network is always
  written by its real file name (`luminex_gen768u_01q_i8.nnue`), never by an older network's
  name or a neutral one. The build commands are main's (its network comes from
  `bash .github/scripts/ci.sh fetch-net`, which every release from v6.7.0 has too). Since
  v6.7.0 there is one binary a platform, and the site-tools fixtures (the recorded GitHub
  answers) are refreshed at every release.
- `/`: the opening's pill and numbers, "Where it stands" (the gauntlet's `title` and `since`
  in `gauntlet.json`, the release against the one before it as one result row, and the card
  of independent lists from `tools/bench_update.py --ccrl` and `--cci` once `softwareVersion`
  names the release, with `gauntlet` in `ccrl.json` written by hand for the new version), the
  chart's point for the release (`data-points`, the headline, the hidden table), a chronicle
  entry and the "Next" entry, the download section.
- `/engine/`: the generation cards, the training counters, the table of phases and the table
  of networks under it.
- `/tests/`: the notes under the record.
- `tools/parts/footer.html`: the footnote.

### Say a thing once

The home page states where the release stands, the chronicle keeps the history (a line an
event), and the engine page has the tables. A block that repeats another, or shows an older
state beside the current one (the Stash ladder that placed v6.5, a match of an earlier build),
goes when the release moves on. Git keeps it.

### Elo figures

Every Elo on the site is its OpenBench test page's figure: two decimals, with the 95% interval
(+246.55 +- 13.37). `tools/bench_update.py` reads every row's page and corrects the record, and
figures in sentences are checked by hand against the page they link. The bench's intervals
have changed with its code before, so an old figure in a commit message or a note is not a
source.

### A finished test

Run `tools/bench_update.py`: it prints an entry for every finished SPRT that
`site/assets/data/tests.json` lacks. Give it a title and a label, paste it in, run
`tools/bench_update.py --write` for the totals and the date, then `tools/stamp.py`, which
redraws the chart on the home page and the rows on `/tests/`. The notes under the record on
`/tests/` are written by hand.

### A new gauntlet

Run `tools/bench_update.py --gauntlet N --date "13 November 2026"` (the date of the build that
was rated), then `tools/stamp.py`. That redraws the figure on the home page from
`gauntlet.json`: the rating, its text, every opponent's row, and a sentence comparing it with
the gauntlet shown before, which the file keeps as `previous` (delete that field to leave the
comparison out). It also fills every value the pages quote between `<!--@g:rating-->` and
`<!--/@g:rating-->` markers: the opening's pill and "Development build" number, the sentences
on the tests and download pages, the footnote. Written by hand, in `site/index.html`: the
chronicle chart's last point (`data-points`, the headline under the chart's title and the
hidden table) and a chronicle entry. The script then lists every line that still quotes the
gauntlet before. History may stay (the chronicle, the block of the network that was rated),
but anything else is stale. Four fields of `gauntlet.json` are written by hand and kept when
the same gauntlet is read again: `title` (the figure's heading, by default "The development
build of <day>, against <count> engines"), `release` (the release whose search and network the
gauntlet played, such as "v6.7.0", which the figure's text then names), `since` (a sentence
after the figure's text saying what the engine has become since) and `noteEnd` (a sentence
added to the note under the rows). A new gauntlet starts without them. A gauntlet of a release
also takes the chronicle's waiting entries in: they lose `is-next` and point at the release's
point on the chart.

### A new network on main

In `site/assets/data/tests.json`, label its test "Passed, and on main" and the one before it
"Passed, later replaced by" the new network (a released network keeps "Passed, and released
in" its release). On `/engine/`: a row in the table of networks and the note under it. On the
home page: the chronicle's "Next" entry. On `/download/`: the network the development build
carries, with its test. Since 22 November 2026, at the owner's wish, the training section on
`/engine/` follows main's network, not the release: its three counters, the table of its runs
(a step is 131,072 positions) and the text under it, with v6.6.0's network kept as one line of
history. So do the sentence about positions shown on the home page and the `since` sentence in
`gauntlet.json`.

A network of V9's design brings its own vocabulary and weights, so run `tools/rows.py` on its
file. If the numbers of rows change, they stand in `rows.js`, `inputs.js` and the engine page. A
new design also changes the six layers, the parts list, the generation cards and the inputs
figure.

The tables of runs feed the chart above them (`engine.js`). Each table is a line of runs that
counts its steps from 0. The line that main's network comes from stands first, the one before it
under it, folded, and the chart draws them from left to right, the older one first. Rows with the
same `data-group` are the parts of one run, `data-elo` names its network in the table of networks,
and `data-beside` a network finished beside it, with the steps behind that one in `data-beside-at`
where they are not the end of the run's first part. A pass is one reading of a run's files. The trainer keeps a
little more than a third of the games' positions since gen1024w_04, so its passes are the
positions read, which its feeder's log gives ("of N stay"), over those in the files, and no longer
the positions shown over them. How many positions Leela's older files hold (122 billion in thirty
files) is worked out from the same logs, by the positions that each reading of a chunk gave.

### A change to the search

The section on quiet moves works with the constants of `src/params.h` (`LESSON_RATE` and what
follows it, `QUIET_LOSS` and its bars, `NODE_START`), copied into `odds.js`. When a tune moves
them on main, copy them again, and read `teach_by_search` and the use of `QUIET_LOSS` in
`src/search.cpp` for a change of the rules. The clock's simulator (`clock.js`) is that file's
`set_time_budget`, `time_after_fall` and stop rule once more, so a change of the clock goes into
`budget`, `reserve`, `afterFall` and `soft` there and into the clock section's steps and text.
Compare it with a second transcription on a few thousand clocks.

### CCRL 40/15

CCRL 40/15 is the first of the two lists in the card "On independent lists" in "Where it
stands". It first rated a release, v6.7.0, on its list of 11 December 2026, and adds games now
and then. `tools/bench_update.py` says when its page has moved on, and `tools/bench_update.py
--ccrl`, then `tools/stamp.py`, bring the card along. The card quotes the list's own numbers for
the release from its page for "Luminex 6.7.0 64-bit": the rating and its interval, the games
and their results, how many engines it met and their ratings, and the day games were last
added. While the interval is wider than 60 it calls the figure an early reading. One field of
`ccrl.json` is written by hand and kept while the version stays the same: `gauntlet`, the
gauntlet of ours that rated the same release fitted to this list's scale (for v6.7.0 gauntlet
8, 3544 +- 11), which the card names beside the list's figure. Since the list of 29 December 2026
v6.7.0 stands on the main list too, which ranks every engine by its best version, so the card
names its place there and links that list. Before, it linked the complete list of all versions.
Besides the page of the year 2026, which keeps the list of 1 January 2027, it is the one place the
site quotes CCRL's own rating of a release (the gauntlets are fitted to CCRL's ratings of their
opponents).

### CCI

The Computer Chess Index, an independent list, adds games every day, so its figures for a new
release move for weeks. `tools/bench_update.py` says when its page has moved on, and
`tools/bench_update.py --cci`, then `tools/stamp.py`, bring its part of the card "On
independent lists" in "Where it stands" along. The figure quotes the list's own numbers for the
release, on the machine that has played
the most: at each time control the rating, its range, the games, the change over the version
the list rated before (from the page's own table), and the place on its complete list
(`lists/CCIRatings.csv`, one row an engine) among the engines rated there. That list is written
once a day and the page every few hours, so the place is by the list's own rating and given only
when that rating lies inside the page's range. While any range is wider than 60 it calls them early
readings (`EARLY` in `tools/stamp.py`). Before the list has played the release it is a sentence
that says so. It is the one place the site quotes CCI.

### Lichess

The card reads Lichess live, so only its copy goes stale: run `tools/lichess.py`, then
`tools/stamp.py`, with every update of the site. Its ratings are Lichess's own, against other
bots, and the card says they do not compare with CCRL's. The card watches and never plays.
Nothing on the site plays against the engine. Lichess answers a HeadlessChrome agent's game
list with 404, so automated page checks answer lichess.org from the copy, and a live game is
checked with an ordinary agent.

### The year 2026

`/2026/` looks back on a year that is over, so nothing on it is updated. Its data,
`site/assets/data/2026.json`, was written once on 1 January 2027: every release (GitHub's
list), every SPRT that ended in 2026 with the day of its last result (the bench's database) and
the figures of the record, the commits on the engine's main by the author's own day, and the
ratings of the home page's chart with the first one of April 2026 before them (v4.5.0's README).
The page keeps CCRL's list of 1 January 2027 as it was. Across the sky `year.js` gives each month
the room that its shots need (`ROOM`), and the show its seconds (`SECONDS`). The link preview,
`og-2026.png`, is a picture of the page itself a moment after midnight. In January 2027 the home
page greets with the year in the release's place: `theme.js` names the season by the visitor's
date, so in February the release is back without an update.

### Where things are

The release's match against the one before it and the rating chart's points (`data-points`)
are in `site/index.html`, the gauntlet figure comes from `gauntlet.json`, and the footnote is
in `tools/parts/footer.html`. Speed figures, the clock section, the network's layers and
generations and the training text are in `site/engine/index.html`, and the chronicle is in
`site/index.html`.

After editing CSS or JavaScript, raise the `?v=` number on its `<link>` or `<script>` tag in
every page so browsers fetch the new file.
