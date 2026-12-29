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

The current games are five of Luminex's 25 wins against Stockfish 19 in gauntlet 15 (28
December 2026), in the 818 games of test 1251: games 400, 389, 151 and 53 of the bench's PGN
archive 1251.3489.1 and game 22 of 1251.3497.321, counted from 0. The bench counts 25
wins and the archive holds exactly 25, so all five are games it counted. The archives are
/opt/openbench/Media/PGNs/<test>.pgn.tar on the bench server, whose last few games of each
file can be ones the bench did not count. Each game was cut out into its own file:

    python -X utf8 -I tools/export_games.py site/assets/data/games.json \
        site/assets/data/luminex-gauntlet-wins.pgn 3489_400.pgn 3497_22.pgn \
        3489_389.pgn 3489_151.pgn 3489_53.pgn

Before them the page showed five of the 25 wins against Stockfish 19 in gauntlet 14 (test 944,
commit 20dbd76), before those two of the six in gauntlet 12 (test 576, commit ea4273e), before
those the only two in gauntlet 11 (test 557, commit ccba9c7), before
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
BUILD = "the development build: main of 28 December 2026 at acb0bda with gen1024w_04q"
CLOCK = "10+0.1"          # the bench's time control, which a worker scales to its own speed
GAUNTLET = 15
MATCH = {"opponent": "Stockfish 19", "test": 1251, "games": 818, "wins": 25, "draws": 672, "losses": 121}

SHOWCASE = [
    {
        "id": 0, **MATCH,
        "title": "The bishop on b1",
        "opening": "a two-move book opening (d4 and f3 against ...a6 and ...d6)",
        "story": "One of Luminex's {wins} wins in {games} games against Stockfish 19, rated 3792 on CCRL Blitz: "
                 "{wins} wins, {draws} draws, {losses} losses. A bishop went to b1 on move 9 and stood there for "
                 "thirty-five moves. From move 20 to move 34 Stockfish 19 scored the game within 0.15 of level. Then "
                 "Luminex gave a rook for the knight on h7 and stepped aside with its king, so that the queen could "
                 "reach h1. Stockfish took a pawn, still at 0.00, and after 35.Qh1+ its own score was -5.28. Its queen "
                 "fell two moves later. The bishop left b1 on move 44, came straight back to take a new queen there, "
                 "and from a2 it guards the square on which Luminex's queen gives mate.",
        "moments": {
            12: "9.Bb1: the bishop goes to b1, where it stays for thirty-five moves. Luminex +0.30.",
            34: "20.h5: Luminex's lowest score of the game, -0.04.",
            60: "33.Rxh7: a rook for the knight on h7. Luminex +0.11.",
            62: "34.Kg2: the king leaves h1 to the queen.",
            63: "34...Bxg4: Stockfish 19 takes a pawn and scores the game level, 0.00.",
            64: "35.Qh1+: Luminex +2.97, and Stockfish 19's next score is -5.28.",
            66: "36.Nc3: the knight attacks the queen and opens the bishop's diagonal towards the king. Luminex +3.06.",
            69: "37...Rxb5: a queen, two bishops and two pawns against a rook, two bishops and four pawns. "
                "Luminex +3.19, Stockfish 19 -6.09.",
            82: "44.Bxg6: after thirty-five moves the bishop leaves b1. Luminex +2.98.",
            83: "44...b1=Q+: a new queen, on the square the bishop has just left. Stockfish 19 -8.68.",
            84: "45.Bxb1: the bishop comes back and takes it. Luminex scores the game a known win.",
            86: "46.Ba2: the bishop takes the long diagonal to g8.",
            98: "52.Qg8#: checkmate. The bishop on a2 guards the queen along the whole diagonal, and the one on e3 "
                "keeps the king from h6.",
        },
    },
    {
        "id": 1, **MATCH,
        "title": "The rook that went to a7",
        "opening": "a two-move book opening (a4 and c3 against ...d6 and ...Nd7)",
        "story": "A win as Black from a level start. Until move 23 neither engine scored the game further than 0.22 "
                 "from even. On move 22 Stockfish 19's rook went to a7, and five moves later it was gone, for a bishop "
                 "and a pawn one step from queening. Luminex took a knight on b2, and on move 37 that pawn. After "
                 "40...Ne5 Stockfish's own score fell from -2.15 to -5.85. The queens came off, the e-pawn became a "
                 "queen on move 54, and mate came on move 61.",
        "moments": {
            38: "22.Ra7: the rook goes to a7. Stockfish 19 -0.09.",
            43: "24...c5: Luminex's score jumps from +0.22 to +0.73.",
            47: "26...Bb8: the bishop steps back and attacks the rook. Luminex +0.83, Stockfish 19 -0.90.",
            49: "27...Bxa7: the rook falls, and the pawn that takes back will stand one step from queening. Luminex +1.42.",
            59: "32...Qxb2: the queen takes the knight on b2. Luminex +1.18, Stockfish 19 -1.38.",
            69: "37...Rxa7: the pawn on a7 is gone. Luminex +1.16, Stockfish 19 -1.10.",
            75: "40...Ne5: the knight heads for f3. Luminex +2.59, and Stockfish 19's next score is -5.85.",
            79: "42...Nf3+: the knight arrives beside the king. Luminex +4.12, Stockfish 19 -6.20.",
            85: "45...Nxe1+: the queens are off, a rook, a knight and three pawns against a bishop and five pawns. "
                "Luminex +3.64.",
            99: "52...Rxg2: the rook takes the bishop to let the e-pawn through. Luminex +3.75.",
            103: "54...e1=Q: the pawn becomes a queen.",
            117: "61...Qh2#: checkmate.",
        },
    },
    {
        "id": 2, **MATCH,
        "title": "A queen for two rooks",
        "opening": "a two-move book opening (a4 and Na3 against ...b6 and ...h5)",
        "story": "The book left Luminex, as Black, about half a pawn behind, and at move 26 Stockfish 19 scored itself "
                 "+0.99. It pushed its pawns on the king's side, doubled its rooks on the h-file and walked its king "
                 "from f2 to d1 and back to e1. Then 35.Qc2 allowed 35...Nxb4, and Luminex's score went from +0.08 to "
                 "+2.69 in one move. By move 40 it had taken a bishop, both rooks and two pawns for a knight and its "
                 "queen. On move 53 one of its rooks pinned the queen to the king, and while the queen took it, the "
                 "d-pawn became a queen. Mate came on move 71.",
        "moments": {
            46: "26.hxg4: Stockfish 19 scores itself +0.99, its best of the game.",
            55: "30...Rdd8: Luminex -0.68, as low as at any point of the game.",
            64: "35.Qc2: the queen leaves d2. Stockfish 19 +0.08.",
            65: "35...Nxb4: Luminex's score jumps from +0.08 to +2.69, and Stockfish 19's next score is -2.74.",
            67: "36...Nxd3+: the bishop falls with check. Luminex +2.97.",
            73: "39...Qxh1+: the queen goes for both rooks. Luminex +2.92, Stockfish 19 -3.88.",
            75: "40...Rxh1+: two rooks, a knight and six pawns against a queen, a knight and four pawns. Luminex +2.84.",
            85: "45...d3+: the d-pawn begins to run. Luminex +2.93.",
            101: "53...Rh3: the rook pins the queen to the king. Luminex +3.50, and Stockfish 19's next score is -10.07.",
            103: "54...d1=Q: the queen has taken the rook, and the pawn becomes a queen. Luminex +3.23.",
            113: "59...Re5: Luminex scores the game a known win.",
            137: "71...Ra1#: checkmate.",
        },
    },
    {
        "id": 3, **MATCH,
        "title": "Caught on h4",
        "opening": "a two-move book opening (d3 and h4 against ...Nf6 and ...g6)",
        "story": "At move 38 Luminex was behind by two pawns and a rook for a knight, and Stockfish 19 had scored itself "
                 "+1.07 at its best. A knight on e6 won a rook back, and a pawn went to f7, one step from queening, "
                 "while two black pawns ran on the queen's side. On move 50 Stockfish's queen took the pawn on h4, and "
                 "51.Rh5 caught it: it took the rook and was taken. Luminex's queen went back to h1, held both pawns "
                 "one step from queening and took them on moves 57 and 58. Mate came on move 80, against a bare king.",
        "moments": {
            63: "34...Qc3: Stockfish 19 scores itself +1.07, its best of the game.",
            70: "38.Ng4: Luminex's lowest score of the game, -0.90.",
            76: "41.Nxf8: a knight for a rook. Luminex -0.41.",
            80: "43.f7: a pawn one step from queening. Luminex -0.42, Stockfish 19 +0.90.",
            94: "50.Bg4: Luminex scores the game level, 0.00.",
            95: "50...Qxh4: the queen takes the pawn on h4. Stockfish 19 +0.37.",
            96: "51.Rh5: the rook attacks the queen, and Stockfish 19's next score is -1.45.",
            98: "52.Qxh5: a queen for a rook, with black pawns on a3 and c3. Luminex +1.62.",
            101: "53...a2: both pawns stand one step from queening, and the queen on h1 holds them. "
                 "Luminex +2.06, Stockfish 19 -2.47.",
            108: "57.Qxc2: the first of the two falls. Luminex +2.85.",
            110: "58.Qxa2: and the second. Luminex +2.76, Stockfish 19 -5.29.",
            132: "69.Qxe7: the last bishop falls. Luminex +2.34, Stockfish 19 -5.33.",
            136: "71.Qxa6+: the rook falls too. Luminex scores the game a known win.",
            154: "80.Qd2#: checkmate.",
        },
    },
    {
        "id": 4, **MATCH,
        "title": "An attack that ran out",
        "opening": "a two-move book opening (c3 and f4 against ...a6 and ...Nc6)",
        "story": "Stockfish 19 attacked first. With Luminex's king still on e8 it brought its queen to h5, gave a knight "
                 "for two pawns and scored the game level all the while. Then 16...Be6 covered f7, and in five moves "
                 "Stockfish's own score went from 0.00 to -2.29. The queens came off on move 26, and by move 33 it was "
                 "a knight and a bishop against a rook with three pawns each. The knight took the last three white "
                 "pawns, the h-pawn became a queen on move 78, and mate came on move 85.",
        "moments": {
            22: "14.Qh5: the queen joins the attack. Stockfish 19 scores the game level, 0.00.",
            24: "15.Nxf7: a knight for the pawn on f7. Stockfish 19 +0.02.",
            27: "16...Be6: the bishop covers f7. Luminex +0.54, and Stockfish 19's next score is -0.92.",
            35: "20...Nd7: the knight goes for the pawn on e5. Luminex +1.80, and Stockfish 19's next score is -2.29.",
            39: "22...Ndxf7: the attack is over, and Luminex has two knights for a rook. Luminex +1.85.",
            47: "26...Kxd7: the queens are off. Luminex +1.81, Stockfish 19 -2.52.",
            61: "33...Bxa2: a knight and a bishop against a rook, three pawns each. Luminex +1.99.",
            113: "59...Nxc4+: the knight takes the first of the last three pawns. Luminex +2.66.",
            131: "68...Nxh4: and the last of them. Luminex +2.33.",
            147: "76...h3: Luminex scores the game a known win.",
            151: "78...h1=Q: the h-pawn becomes a queen.",
            165: "85...Qb3#: checkmate.",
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
