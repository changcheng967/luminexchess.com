"""Write the site's game data and its downloadable PGN from the games' own PGN files.

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn GAME.pgn [GAME.pgn ...]

Each SHOWCASE entry names its game by position in the combined list of the GAME.pgn
files. The move comments must start with the mover's own score and depth
("+0.82/15"), as OpenBench and fastchess write them. Captions quote each engine's own
score, the number the viewer's cards show. Needs python-chess.

The first game is also the one the home page's ride starts from and the one the engine
page's network inputs step through.

The current games are two of Luminex's six wins against Stockfish 19 in gauntlet 12 (19
December 2026), in the 800 games of test 576: the 637th game of the bench's PGN archive
576.1669.21, the most level start of the six, and the 20th of 576.1669.341, the only one
with Luminex as Black. The bench counts 6 wins and the archive holds exactly 6, so both are
games it counted. The archives are /opt/openbench/Media/PGNs/<test>.pgn.tar on the bench
server, whose last few games of each file can be ones the bench did not count. Each game was
cut out into its own file:

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn luminex_win_576_637.pgn luminex_win_576_20.pgn

Before them the page showed the only two wins against Stockfish 19 in gauntlet 11 (test 557,
commit ccba9c7), before those two of v6.7.0's wins in gauntlet 8, against Obsidian v16.0 and
PlentyChess b-v8.0.0 (tests 323 and 322, commit 978ca16 and earlier), before those Luminex's
only wins against Obsidian v16.0 and Berserk 14 in gauntlet 3 (tests 116 and 117, commit
ebe5588 and earlier), and before those two wins against Stash 37 (commit 6323ef0 and
earlier).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import select_games  # noqa: E402

# what both games share, in the words the PGN and the pages use
BUILD = "the development build: main of 18 December 2026 at 304be3c with gen768u_01q"
CLOCK = "10+0.1"          # the bench's time control, which a worker scales to its own speed
GAUNTLET = 12

SHOWCASE = [
    {
        "id": 0,
        "opponent": "Stockfish 19",
        "test": 576,
        "games": 800, "wins": 6, "draws": 454, "losses": 340,
        "title": "A queen in the corner, then a rook against two bishops",
        "opening": "a two-move book opening (d4 and h4 against ...Nc6 and ...f5)",
        "story": "One of Luminex's 6 wins in 800 games against Stockfish 19, rated 3792 on CCRL Blitz: "
                 "6 wins, 454 draws, 340 losses. For sixteen moves both engines scored the game within 0.64 of "
                 "level. Then 16.Ng6+ gave the knight for the rook on h8, and after 17.Qxh8 both engines scored "
                 "Black better for a move, Luminex itself at -0.55 and Stockfish 19 itself at +1.04. With 18.Nd2 "
                 "Luminex's score went to +1.97, and Stockfish's next was -1.81. The queens came off at move 37, and "
                 "after 40...Bxg8 a rook and five pawns stood against two bishops and two pawns. For sixty moves "
                 "Luminex scored itself +0.70 to +2.80 while Stockfish's own score sank to -6.21. Then the f-pawn "
                 "and the g-pawn each cost Black a bishop, and mate came on move 118.",
        "moments": {
            28: "17.Qxh8: the queen takes the rook on h8, deep in Black's corner, and Luminex scores itself -0.55.",
            29: "17...Kf7: Stockfish 19 scores itself +1.04.",
            30: "18.Nd2: Luminex's score jumps from -0.55 to +1.97.",
            31: "18...Ne5: Stockfish 19's own score falls from +1.04 to -1.81.",
            36: "21.Qh4: the queen is back out of the corner. Luminex +1.12, Stockfish 19 -1.40.",
            75: "40...Bxg8: a rook and five pawns against two bishops and two pawns. "
                "Luminex +1.82, Stockfish 19 -1.25.",
            190: "98.f6: the f-pawn goes forward to be taken. Luminex +2.80, Stockfish 19 -5.04.",
            194: "100.Rxf6: the rook takes the bishop, a rook and a pawn against a bishop. "
                 "Luminex +2.37, Stockfish 19 -5.83.",
            202: "104.Kxg6: the king takes the last bishop, a rook against a bare king, and Luminex scores "
                 "the ending a known win.",
            230: "118.Rg1#: checkmate.",
        },
    },
    {
        "id": 1,
        "opponent": "Stockfish 19",
        "test": 576,
        "games": 800, "wins": 6, "draws": 454, "losses": 340,
        "title": "A knight on h3, and a queen on f2",
        "opening": "a two-move book opening (e4 and Ke2 against ...a6 and ...g6)",
        "story": "Luminex's only win as Black of the six. The book's two moves had walked White's king to e2, "
                 "and Stockfish 19 scored itself -0.33 at its first move. Luminex took the pawns on d4 and b2, "
                 "and for thirty moves both engines kept Black between 0.61 and 1.96 ahead. Then 43...Nxh3 took "
                 "the pawn on h3, Stockfish's own score fell from -1.27 to -3.74 in four moves, and 54...Nh3+ with "
                 "55...Qxf2+ traded the queens into an ending three pawns up. Mate came on move 79, by a rook and "
                 "a knight.",
        "moments": {
            17: "11...Nxd4: the knight takes the pawn on d4. Luminex +1.30, Stockfish 19 -1.61.",
            23: "14...Rxb2: the rook takes the pawn on b2. Luminex +1.40, Stockfish 19 -1.25.",
            35: "20...Qxc5: a pawn ahead. Luminex +1.96, Stockfish 19 -1.96.",
            81: "43...Nxh3: the knight takes the pawn on h3. Luminex +1.37, Stockfish 19 -1.27.",
            87: "46...e5: Luminex +2.03. Stockfish 19's reply scores -3.74 for itself.",
            105: "55...Qxf2+: the queen takes on f2 with check, and two moves later the queens are off. "
                 "Luminex +3.62, Stockfish 19 -5.98.",
            125: "65...Kg6: Luminex scores the ending a known win.",
            131: "68...Nxe2+: the knight takes White's rook, a rook and a knight against a bare king.",
            153: "79...Rf2#: checkmate.",
        },
    },
]


def main():
    out_json, out_pgn, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
    games = select_games.load(paths)
    out = []
    for spec in SHOWCASE:
        game = games[spec["id"]]
        g = select_games.export(game, spec["id"])
        lum_white = g["white"] == "Luminex"
        assert g["result"] == ("1-0" if lum_white else "0-1"), (spec["id"], g["result"])
        assert spec["wins"] + spec["draws"] + spec["losses"] == spec["games"], spec["id"]
        plies = [{"san": p["san"], "uci": p["uci"], "fen": p["fen"].split(" ")[0],
                  "cp": p["cp"], "mate": p["mate"], "depth": p["depth"], "by": p["by"][0]}
                 for p in g["plies"]]
        start_no = g["startMoveNumber"]
        white_first = " w " in g["startFen"]
        for k, text in spec["moments"].items():
            assert 0 <= k < len(plies), (spec["id"], k)
            # a caption starts with its move, written as the viewer writes it
            white = (k % 2 == 0) == white_first
            label = "%d%s%s" % (start_no + (k + (0 if white_first else 1)) // 2, "." if white else "...", plies[k]["san"])
            assert text.startswith(label + ":"), (spec["id"], k, label, text[:24])
        out.append({
            "title": spec["title"],
            "white": "Luminex" if lum_white else spec["opponent"],
            "black": spec["opponent"] if lum_white else "Luminex",
            "result": g["result"],
            "date": game.headers.get("Date"), "timeControl": CLOCK,
            "opening": spec["opening"], "story": spec["story"],
            "match": {"test": spec["test"], "href": "https://bench.luminexchess.com/test/%d/" % spec["test"],
                      "games": spec["games"], "wins": spec["wins"], "draws": spec["draws"], "losses": spec["losses"]},
            "startFen": g["startFen"].split(" ")[0], "startMove": start_no,
            "whiteFirst": white_first,
            "moments": {str(k): v for k, v in spec["moments"].items()},
            "plies": plies,
        })
        for k, text in spec["moments"].items():
            print(f"  game {spec['id']} ply {k}: {plies[k]['san']:>8}, {text[:60]}")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(out, fh, separators=(",", ":"), ensure_ascii=False)

    # the same games as a downloadable PGN, under the players' plain names
    with open(out_pgn, "w", encoding="utf-8", newline="\n") as fh:
        for spec in SHOWCASE:
            g = games[spec["id"]]
            h = g.headers
            lum_white = h["White"].startswith("Luminex")
            worker_clock = h.get("TimeControl")
            h["Event"] = "Luminex gauntlet %d, test %d: %d games against %s" % (GAUNTLET, spec["test"], spec["games"], spec["opponent"])
            h["Site"] = "https://bench.luminexchess.com/test/%d/" % spec["test"]
            h["White"] = "Luminex" if lum_white else spec["opponent"]
            h["Black"] = spec["opponent"] if lum_white else "Luminex"
            for key in ("ScaleFactor", "GameDuration", "GameStartTime", "GameEndTime", "EngineWhiteAuthor", "EngineBlackAuthor"):
                h.pop(key, None)
            g.comment = (f"{spec['title']}. Luminex ({BUILD}) against {spec['opponent']}, one thread, "
                         f"the bench's {CLOCK} scaled to the worker's speed ({worker_clock}). "
                         f"One of Luminex's {spec['wins']} wins in the {spec['games']} games of test {spec['test']}: "
                         f"{spec['wins']} wins, {spec['draws']} draws, {spec['losses']} losses. "
                         "Each move's comment is the moving engine's own score, from its side's point of view, "
                         "and its search depth.")
            print(g, file=fh, end="\n\n")
    print(f"wrote {len(SHOWCASE)} games to {out_json} and {out_pgn}")


if __name__ == "__main__":
    main()
