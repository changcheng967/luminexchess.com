"""Write the site's game data and its downloadable PGN from the games' own PGN files.

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn GAME.pgn [GAME.pgn ...]

Each SHOWCASE entry names its game by position in the combined list of the GAME.pgn
files. The move comments must start with the mover's own score and depth
("+0.82/15"), as OpenBench and fastchess write them. Captions quote each engine's own
score, the number the viewer's cards show at that move (the mover's of this move, the other
one's of its last), or say "its next score". Needs python-chess.

The first game is also the one the home page's ride starts from and the one the engine
page's network inputs step through.

The current games are five of Luminex's 25 wins against Stockfish 19 in gauntlet 14 (24
December 2026), in the 808 games of test 944: games 196, 342 and 540 of the bench's PGN
archive 944.2715.1 and games 148 and 94 of 944.2725.321, counted from 0. The bench counts 25
wins and the archive holds exactly 25, so all five are games it counted. The archives are
/opt/openbench/Media/PGNs/<test>.pgn.tar on the bench server, whose last few games of each
file can be ones the bench did not count. Each game was cut out into its own file:

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn 2715_196.pgn 2715_342.pgn \
        2725_148.pgn 2715_540.pgn 2725_94.pgn

Before them the page showed two of the six wins against Stockfish 19 in gauntlet 12 (test 576,
commit ea4273e), before those the only two in gauntlet 11 (test 557, commit ccba9c7), before
those two of v6.7.0's wins in gauntlet 8, against Obsidian v16.0 and PlentyChess b-v8.0.0
(tests 323 and 322, commit 978ca16 and earlier), before those Luminex's only wins against
Obsidian v16.0 and Berserk 14 in gauntlet 3 (tests 116 and 117, commit ebe5588 and earlier),
and before those two wins against Stash 37 (commit 6323ef0 and earlier).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import select_games  # noqa: E402

# what the games share, in the words the PGN and the pages use
BUILD = "the development build: main of 24 December 2026 at 1a567ce with gen1024w_02q"
CLOCK = "10+0.1"          # the bench's time control, which a worker scales to its own speed
GAUNTLET = 14
MATCH = {"opponent": "Stockfish 19", "test": 944, "games": 808, "wins": 25, "draws": 623, "losses": 160}

SHOWCASE = [
    {
        "id": 0, **MATCH,
        "title": "Mate, one step before a queen",
        "opening": "a two-move book opening (a4 and b3 against ...a5 and ...Ra7)",
        "story": "One of Luminex's {wins} wins in {games} games against Stockfish 19, rated 3792 on CCRL Blitz: "
                 "{wins} wins, {draws} draws, {losses} losses. The book gave White a start worth about a pawn, and "
                 "until move 47 Luminex's score stayed between +0.59 and +1.39. At move 19 it pushed a pawn to h6 and "
                 "left it there. The queens came off, then a pair of rooks, and with a knight and six pawns against a rook "
                 "and three Stockfish 19 scored itself only -0.22. Then 48.b4 opened the queenside, Luminex's king "
                 "walked to e6, and Stockfish's own score fell to -4.15 in three moves. 54.Rc8# is mate with the "
                 "black pawn on g2, one step from becoming a queen.",
        "moments": {
            10: "8.O-O-O: the king castles long. Luminex +0.85.",
            32: "19.h6: the pawn goes to h6, where it stays to the end. Luminex +0.79.",
            64: "35.Qxc3: the queens come off, two rooks and three pawns against a rook, a knight and six pawns. "
                "Luminex +0.78.",
            80: "43.Rxg7: a rook and three pawns against a knight and six pawns. Luminex +1.33, Stockfish 19 -0.47.",
            89: "47...f4: Stockfish 19 scores itself only -0.22.",
            90: "48.b4: the pawn that opens the queenside. Stockfish 19's next score is -1.26.",
            94: "50.Ke4: the king walks in. Luminex +2.54, and Stockfish 19's next score is -4.15.",
            96: "51.Kxe5: Luminex scores the game a known win.",
            101: "53...g2: one step from becoming a queen.",
            102: "54.Rc8#: checkmate. The king guards f7, the pawn on h6 guards g7, and the rook has the back rank.",
        },
    },
    {
        "id": 1, **MATCH,
        "title": "A queen it could not take",
        "opening": "a two-move book opening (e3 and Ke2 against ...c5 and ...f6)",
        "story": "A win as Black from a level start. For twenty moves neither engine scored the game further than "
                 "0.62 from even, and after 23.Kd2 Stockfish 19 had itself at -0.01. Then 23...Qa5+ offered the "
                 "queen. Taking it, or putting White's own queen in the way on b4, allows ...R8c2 mate, so Stockfish "
                 "played its one other move and lost the queen for a rook and a bishop. Its own score went from "
                 "-0.01 to -4.69 in that one move. Mate came on move 59, with two queens on the board.",
        "moments": {
            11: "8...g6: Luminex scores the game dead level, 0.00.",
            39: "22...Rc1+: the rook goes in to c1 with check. Luminex +0.62.",
            40: "23.Kd2: Stockfish 19 scores itself level, -0.01.",
            41: "23...Qa5+: a queen it cannot take, since 24.Qxa5 allows R8c2 mate. Luminex +3.00.",
            42: "24.Rb4: the only move that stops the mate. Stockfish 19 -4.69.",
            51: "28...dxe5: a queen and seven pawns against a rook, a bishop and six. "
                "Luminex +3.19, Stockfish 19 -5.02.",
            91: "48...Qxa7: two checks have won the last rook.",
            109: "57...h1=Q: a second queen.",
            113: "59...Qhf1#: checkmate.",
        },
    },
    {
        "id": 2, **MATCH,
        "title": "A bishop on g6, a rook on d7",
        "opening": "a two-move book opening (h4 and h5 against ...e5 and ...d6)",
        "story": "Luminex came out of the opening a pawn behind. At move 23 it scored itself -0.75, and Stockfish 19 "
                 "had itself at +0.94 at its best. Then 41.Re7 turned Luminex's score from -0.23 to +0.88. 42.Bxg6 "
                 "gave a bishop for the pawn on g6, and one check later Stockfish's own score fell from +0.10 to "
                 "-2.67. 44.Rd7 offered a rook to pull the queen away from the knight on f6. The queen and the last "
                 "rook drove the king from h7 to f7 and took the rook on a8, the d-pawn became a queen on move 87, "
                 "and mate came on move 97.",
        "moments": {
            7: "6...Bxh5: the pawn on h5 falls, and Luminex is a pawn behind. Stockfish 19 +0.15.",
            40: "23.Nh5: Luminex's lowest score of the game, -0.75.",
            76: "41.Re7: the rook goes in to e7, and Luminex's score jumps from -0.23 to +0.88.",
            78: "42.Bxg6: a bishop for the pawn on g6. Luminex +0.88, Stockfish 19 -0.01.",
            80: "43.Rg1+: the other rook arrives with check. Luminex +1.34, and Stockfish 19's next score is -2.67.",
            82: "44.Rd7: a rook offered to pull the queen away from the knight on f6. "
                "Luminex +1.78, Stockfish 19 -2.67.",
            84: "45.Qxf6: a rook behind, with Black's king in the open. Luminex +1.90.",
            88: "47.Rxh5+: the last rook joins the queen. Luminex +1.62, Stockfish 19 -2.78.",
            94: "50.Qxa8: the queen takes the rook in the far corner, and Luminex is a pawn ahead.",
            96: "51.Qxe8+: the queens come off, a rook and six pawns against a rook and five. "
                "Luminex +1.68, Stockfish 19 -3.09.",
            166: "86.Kd2: Luminex scores the game a known win.",
            168: "87.d8=Q: the d-pawn becomes a queen.",
            188: "97.Qf3#: checkmate.",
        },
    },
    {
        "id": 3, **MATCH,
        "title": "A rook for eight checks",
        "opening": "a two-move book opening (h4 and Rh3 against ...Nh6 and ...c5)",
        "story": "Luminex, as Black, had a rook for a knight and a pawn by move 16 and took a pawn on b3 at move 21. "
                 "On move 40 it left its rook on a6 to White's queen and brought the other one to h5. From move 42 on "
                 "it gave check eight times in a row, drove the king from g2 to e4, and took the queen that stepped "
                 "in the way. What was left was a rook against a knight with four pawns each. The b-pawn became a "
                 "queen on move 69, and mate came on move 90.",
        "moments": {
            23: "14...Nxd3+: the knight takes the rook on d3. Luminex +0.35.",
            37: "21...Qxb3: the queen takes the pawn on b3. Luminex +1.88, and Stockfish 19's next score is -2.79.",
            75: "40...Kh7: the rook on a6 is left to White's queen. Luminex +1.97.",
            77: "41...Rh5: a knight behind for a pawn, with queen and rook beside the king. "
                "Luminex +2.08, Stockfish 19 -2.35.",
            79: "42...Qh1+: the first of eight checks in a row. Luminex +1.64, Stockfish 19 -2.77.",
            89: "47...Qh1+: the king has been driven to e4. Luminex +2.05.",
            93: "49...Qxd3+: the eighth check takes the queen.",
            95: "50...Rxa2: a rook against a knight, four pawns each. Luminex +2.07, Stockfish 19 -3.58.",
            133: "69...b1=Q+: the b-pawn becomes a queen with check.",
            175: "90...Qd7#: checkmate.",
        },
    },
    {
        "id": 4, **MATCH,
        "title": "Three pawns abreast",
        "opening": "a two-move book opening (b3 and Nf3 against ...f6 and ...Nh6)",
        "story": "The book left Luminex, as Black, about a pawn behind, and at move 17 Stockfish 19 scored itself "
                 "+1.59. Luminex kept its pieces behind its pawns and brought them forward, until b4, c4 and d4 stood "
                 "abreast on move 32. There its own score went from -0.10 to +0.81, and Stockfish's from +0.10 to "
                 "-0.37. The a-pawn became a queen on move 56 and cost White a bishop, the h-pawn became the next on "
                 "move 76, and mate came on move 81.",
        "moments": {
            28: "17.f4: Stockfish 19 scores itself +1.59, its best of the game.",
            29: "17...Nd7: Luminex's lowest score of the game, -1.30.",
            41: "23...b5: the pawns begin to move. Luminex -0.64, Stockfish 19 +1.10.",
            57: "31...d4: the d-pawn steps forward. Luminex -0.10, Stockfish 19 +0.75.",
            59: "32...c4: three pawns abreast on b4, c4 and d4. Luminex +0.81, and Stockfish 19's next score is -0.37.",
            67: "36...Nxa4: the knight takes the pawn on a4, and the a-pawn is free. "
                "Luminex +0.73, Stockfish 19 -0.60.",
            91: "48...a2: one step from becoming a queen. Luminex +3.67.",
            107: "56...a1=Q: the pawn becomes a queen, and White has to give a bishop for it.",
            117: "61...Nxb5+: the other bishop falls, two knights and three pawns against three pawns.",
            129: "67...Nxh4: White's last pawn, and Luminex scores the game a known win.",
            147: "76...h1=Q: a queen and two knights against a bare king.",
            157: "81...Qf1#: checkmate.",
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
            "opening": spec["opening"], "story": spec["story"].format(**MATCH),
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
