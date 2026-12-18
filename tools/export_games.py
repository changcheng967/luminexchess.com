"""Write the site's game data and its downloadable PGN from the games' own PGN files.

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn GAME.pgn [GAME.pgn ...]

Each SHOWCASE entry names its game by position in the combined list of the GAME.pgn
files. The move comments must start with the mover's own score and depth
("+0.82/15"), as OpenBench and fastchess write them. Captions quote each engine's own
score, the number the viewer's cards show. Needs python-chess.

The first game is also the one the home page's ride starts from and the one the engine
page's network inputs step through.

The current games are Luminex's two wins against Stockfish 19 in gauntlet 11 (17 December
2026), the only two of the 812 games of test 557: the 441st and the 4th game of the bench's
PGN archive 557.1606.1, both inside the part the bench counted (it counts 2 wins, and the
archive holds no other). The archives are /opt/openbench/Media/PGNs/<test>.pgn.tar on the
bench server, whose last few games of each file can be ones the bench did not count. Each
game was cut out into its own file:

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn luminex_win_557_441.pgn luminex_win_557_4.pgn

Before them the page showed two of v6.7.0's wins in gauntlet 8, against Obsidian v16.0 and
PlentyChess b-v8.0.0 (tests 323 and 322, whose data and captions are in commit 978ca16 and
earlier), before those Luminex's only wins against Obsidian v16.0 and Berserk 14 in
gauntlet 3 (tests 116 and 117, commit ebe5588 and earlier), and before those two wins
against Stash 37 (commit 6323ef0 and earlier).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import select_games  # noqa: E402

# what both games share, in the words the PGN and the pages use
BUILD = "the development build: main of 16 December 2026 at c8b4ef5 with gen768u_01q"
CLOCK = "10+0.1"          # the bench's time control, which a worker scales to its own speed
GAUNTLET = 11

SHOWCASE = [
    {
        "id": 0,
        "opponent": "Stockfish 19",
        "test": 557,
        "games": 812, "wins": 2, "draws": 450, "losses": 360,
        "title": "A knight on d5, and the long diagonal",
        "opening": "a two-move book opening (d4 and f3 against ...d6 and ...e6)",
        "story": "One of Luminex's 2 wins in 812 games against Stockfish 19, rated 3792 on CCRL Blitz: "
                 "2 wins, 450 draws, 360 losses. For twenty moves both engines scored the game within 0.61 of level. "
                 "Then 21.Nxd5 took a pawn and left the knight to be taken, and Luminex's score jumped from -0.01 "
                 "to +5.77. Stockfish 19 took the knight and scored itself +0.88, and one move later -2.01. "
                 "With its queen behind the bishop on the long diagonal, Luminex took the pawn on g7 and the rook "
                 "on f8. Later it gave its rook on e6 for a pawn and the bishop on f6, and its b-pawn queened on "
                 "move 51. Mate came on move 63.",
        "moments": {
            36: "21.Nxd5: the knight takes the pawn on d5, where it can be taken. "
                "Luminex's score jumps from -0.01 to +5.77.",
            37: "21...Nxd5: Stockfish 19 takes the knight and scores itself +0.88.",
            39: "22...Qxd5: Black is a piece up for a pawn, and Stockfish 19 now scores itself -2.01.",
            40: "23.Qc3: the queen comes behind the bishop on the long diagonal, aimed at g7 and the king "
                "on h8. Luminex +4.60.",
            45: "25...Qxf8: the bishop has taken the pawn on g7 and the rook on f8, so Luminex has a rook "
                "and two pawns for two bishops. Luminex +5.71, Stockfish 19 -2.13.",
            60: "33.Rxe6: the rook takes the pawn on e6 and is lost, but the queen's checks that follow "
                "take the bishop on f6. Luminex +7.66.",
            69: "37...Kxg8: the queens are off, and five pawns face a bishop and a pawn. "
                "Luminex +10.81, Stockfish 19 -5.67.",
            96: "51.b8=Q: a new queen. Luminex +15.53, Stockfish 19 -7.53.",
            106: "56.Qg7+: the check wins the bishop on g4, and Luminex scores the ending a known win.",
            120: "63.Qe7#: checkmate.",
        },
    },
    {
        "id": 1,
        "opponent": "Stockfish 19",
        "test": 557,
        "games": 812, "wins": 2, "draws": 450, "losses": 360,
        "title": "Two passed pawns against a bishop",
        "opening": "a two-move book opening (b3 and f3 against ...b5 and ...Nh6)",
        "story": "Luminex's other win of the 812 games against Stockfish 19. Luminex scored itself ahead from "
                 "its first move to its last, and Stockfish 19 scored itself behind at every move, at best -0.32. "
                 "With the material level and the queens off, Luminex scored itself +3.47 and Stockfish 19 -1.19. "
                 "Then 36.c4 broke through. Luminex's score went from +4.29 to +8.74, the rooks came off, and the "
                 "c- and d-pawns ran on to c6 and d6. The knight took on a6 with check, the d-pawn queened, and "
                 "mate came on move 53.",
        "moments": {
            24: "15.exd5: Luminex has taken the pawns on c4 and d5. Luminex +1.10, Stockfish 19 -0.97.",
            43: "24...Qxc4: the material is level. Luminex scores itself +2.98, Stockfish 19 -1.03.",
            51: "28...Bxh2: the queens are off and the material is level again. "
                "Luminex +3.47, Stockfish 19 -1.19.",
            66: "36.c4: the pawn break. Luminex's score goes from +4.29 to +8.74. "
                "Stockfish 19's reply scores -1.88 for itself.",
            71: "38...Kxc8: the rooks are off. Luminex +12.50, Stockfish 19 -5.57.",
            74: "40.d6: two passed pawns, on c6 and d6, against the bishop. Luminex +13.40.",
            86: "46.Nc5: Luminex scores the ending a known win.",
            88: "47.Nxa6+: Luminex announces mate in seven.",
            94: "50.d8=Q: the d-pawn queens. Mate in four.",
            100: "53.Qa6#: checkmate.",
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
