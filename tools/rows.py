"""What the engine page's network figure needs of the network itself (assets/js/rows.js and sum.js).

    python -I tools/rows.py NETWORK.nnue

An LNY8 network of layout 2 (docs/NNUE.md in the engine repository, V9-GEN1024Y) names the pawn shapes and the
balances that have a row of their own, in ascending order of their keys. This reads both lists from the file, checks
the header against the specification and writes assets/data/rows.json: the 142 ways a file of pawns can stand in those
shapes, then each list as the gaps between packed keys in a variable number of bytes, base64 text. rows.js packs a
position the same way and finds its row's number by the order of the keys.

Then it writes assets/data/sums.json: of a few of the first layer's 1,024 numbers the bias and the weight of every
piece-square that White's half can light in the figure's game, the first of games.json, or with its pawns moved. So
run it again when that game changes. It stops when a sum of any number ends outside its window in that game.
"""
import base64
import io
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "site", "assets", "data")
OUT = os.path.join(DATA, "rows.json")
# the numbers that the page adds up, chosen because their sums go round often in that game. None of the first 256,
# which have a second sum for the rows beside the piece-squares
NUMBERS = (607, 765, 376, 922, 310, 960)
# the engine's table: the king's square, turned onto the e to h files (a1 = 0), to its block
BUCKET = [-1, -1, -1, -1, 31, 30, 29, 28, -1, -1, -1, -1, 27, 26, 25, 24,
          -1, -1, -1, -1, 23, 22, 21, 20, -1, -1, -1, -1, 19, 18, 17, 16,
          -1, -1, -1, -1, 15, 14, 13, 12, -1, -1, -1, -1, 11, 10, 9, 8,
          -1, -1, -1, -1, 7, 6, 5, 4, -1, -1, -1, -1, 3, 2, 1, 0]


def read(path):
    """The keys of the pawn shapes and of the balances, as the file has them."""
    with open(path, "rb") as f:
        if f.read(4) != b"LNY8":
            sys.exit("%s is not an LNY8 network" % path)
        l1, l2, l3, ni, nb, t, nr, one, top, rtop, layout = struct.unpack("<11i", f.read(44))
        if layout != 2:
            sys.exit("layout %d has no rows of these kinds" % layout)
        for count, size in ((ni * l1, 1), (l1, 4), (nr * t, 1)):     # piece-squares, bias, the relation table
            n, = struct.unpack("<i", f.read(4))
            if n != count:
                sys.exit("a table of %d where %d were expected" % (n, count))
            f.seek(n * size, 1)
        families, = struct.unpack("<i", f.read(4))
        keys = {}
        for _ in range(families):
            tag = f.read(4).decode("ascii")
            rows, n = struct.unpack("<2i", f.read(8))
            keys[tag] = struct.unpack("<%dq" % n, f.read(8 * n))
            print("%s: %d rows, %d of them by a key" % (tag, rows, n))
    print("network: %d lanes a side, then %d, %d and 1, %d output buckets, %d rows beside the piece-squares"
          % (l1, l2, l3, nb, nr))
    for tag in ("PAWN", "BALN"):
        if tag not in keys or list(keys[tag]) != sorted(keys[tag]):
            sys.exit("no %s keys, or not in order" % tag)
    return keys["PAWN"], keys["BALN"]


def shape_files(key):
    """A shape's window and, for each of its three files, both sides' pawns on ranks 2 to 7 (bit 0 is rank 2)."""
    own, enemy = key >> 18 & 0x3FFFF, key & 0x3FFFF
    return key >> 36, [(sum((own >> 3 * r + f & 1) << r for r in range(6)),
                        sum((enemy >> 3 * r + f & 1) << r for r in range(6))) for f in range(3)]


def pack_pieces(p):
    """Each side's knights, bishops and rooks (up to 2) and queen (none or some), then the bishops' colours."""
    v = 0
    for s in (0, 7):
        q = p >> s
        v = (((v * 3 + (q & 3)) * 3 + (q >> 2 & 3)) * 3 + (q >> 4 & 3)) * 2 + (q >> 6 & 1)
    return v * 2 + (p >> 14 & 1)


def pack_exact(k):
    p, w = k >> 16, k & 0xFFFF
    v = (pack_pieces(p) * 3 + (w & 3)) * 3 + (w >> 2 & 3)
    for s in (4, 7, 10, 13):
        v = v * 5 + (w >> s & 7)
    return v


def pack_counts(k):
    p, n = (k & (1 << 40) - 1) >> 9, k & 511
    return ((pack_pieces(p) * 9 + (n >> 5 & 15)) * 9 + (n >> 1 & 15)) * 2 + (n & 1)


def gaps(values):
    """The sorted values as gaps, seven bits a byte, the lowest first."""
    out, last = bytearray(), 0
    for v in sorted(values):
        g, last = v - last, v
        while g > 127:
            out.append(g & 127 | 128)
            g >>= 7
        out.append(g)
    return base64.b64encode(bytes(out)).decode("ascii")


def write(path, data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return "%d bytes written to %s" % (len(text), os.path.normpath(path))


def men(fen):
    """The men of a position with their squares (a1 = 0), in the order in which the engine adds their rows when it
    builds a side anew: White's pawns, knights, bishops, rooks, queens and king, each kind from a1 on, then Black's."""
    out = []
    for r, row in enumerate(fen.split()[0].split("/")):
        f = 0
        for c in row:
            if c.isdigit():
                f += int(c)
            else:
                out.append((c.islower(), "PNBRQK".index(c.upper()), (7 - r) * 8 + f))
                f += 1
    return sorted(out)


def table(n):
    """The piece-square table that a position with n men reads."""
    return 0 if n >= 26 else 1 if n >= 13 else 2


def sums(path):
    """The numbers' weights for the figure's game, as sums.json has them."""
    with open(os.path.join(DATA, "games.json"), encoding="utf-8") as f:
        game = json.load(f)[0]
    boards = [men(fen) for fen in [game["startFen"]] + [p["fen"] for p in game["plies"]]]
    lit, can = [], set()                                              # each position's rows, and all that the page may need
    for b in boards:
        king = next(sq for black, kind, sq in b if kind == 5 and not black)
        turn = 7 if king & 7 < 4 else 0
        rest = [m for m in b if m[1]]
        for t in {table(n) for n in range(len(rest), len(b) + 1)}:   # pawns can be taken off, so other tables too
            first = t * 24576 + BUCKET[king ^ turn] * 768
            can |= {first + (kind * 2 + black) * 64 + (sq ^ turn) for black, kind, sq in rest}
            can |= {first + black * 64 + sq for black in (0, 1) for sq in range(8, 56)}
        first = table(len(b)) * 24576 + BUCKET[king ^ turn] * 768
        lit.append([first + (kind * 2 + black) * 64 + (sq ^ turn) for black, kind, sq in b])
    can = sorted(can)
    with open(path, "rb") as f:
        l1, _, _, ni, _, _, _, one, top = struct.unpack("<4x9i8x", f.read(48))
        at = f.seek(4, 1)
        rows = {}
        for i in can:
            f.seek(at + i * l1)
            rows[i] = struct.unpack("<%db" % l1, f.read(l1))
        f.seek(at + ni * l1 + 4)
        bias = struct.unpack("<%di" % l1, f.read(4 * l1))
    away = []                                                        # a position's sums that leave the window before their end
    for b in lit:
        part, out = list(bias), set()
        for i in b:
            part = [p + w for p, w in zip(part, rows[i])]
            out |= {n for n, p in enumerate(part) if not top - 256 <= p < top}
        ends = [n for n, p in enumerate(part) if not top - 256 <= p < top]
        if ends:
            sys.exit("sums that end outside their window: %s" % ends)
        away.append(len(out))
    print("%d positions, %d rows, sums of White's %s that leave the window on their way: %d in the first position, %.0f in the mean"
          % (len(boards), len(can), format(l1, ","), away[0], sum(away) / len(away)))
    return {
        "note": "%d of the first layer's %s numbers in the network %s, written by tools/rows.py for the first game of"
                " games.json: the steps to 1.0, the first step above the window, the piece-square rows that game can light,"
                " and of each number its bias and its weight in each of those rows. assets/js/sum.js adds them up."
                % (len(NUMBERS), format(l1, ","), os.path.basename(path)),
        "network": os.path.basename(path), "one": one, "top": top, "away": away[0], "rows": gaps(can),
        "numbers": [{"n": n, "b": bias[n], "w": base64.b64encode(struct.pack("<%db" % len(can), *(rows[i][n] for i in can))).decode("ascii")}
                    for n in NUMBERS],
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    shapes, balances = read(sys.argv[1])
    files = [shape_files(k) for k in shapes]
    states = sorted({s for _, fs in files for s in fs})
    place = {s: i for i, s in enumerate(states)}
    dense = []
    for w, fs in files:
        v = w
        for s in fs:
            v = v * len(states) + place[s]
        dense.append(v)
    exact = [k for k in balances if k >> 40 == 0]
    counts = [k for k in balances if k >> 40 == 1]
    if len(exact) + len(counts) != len(balances) or len(set(dense)) != len(shapes):
        sys.exit("keys this tool does not know")
    data = {
        "note": "The rows of the network's own design that have a key: every pawn shape and every balance the network"
                " %s knows by itself, written by tools/rows.py. assets/js/rows.js reads it for the engine page's board."
                % os.path.basename(sys.argv[1]),
        "network": os.path.basename(sys.argv[1]),
        "shapes": len(shapes), "balances": len(balances), "exact": len(exact),
        "states": [list(s) for s in states],
        "s": gaps(dense), "x": gaps([pack_exact(k) for k in exact]), "y": gaps([pack_counts(k) for k in counts]),
    }
    print("%d shapes in %d ways a file can stand, %d balances (%d exact), %s"
          % (len(shapes), len(states), len(balances), len(exact), write(OUT, data)))
    print(write(os.path.join(DATA, "sums.json"), sums(sys.argv[1])))


if __name__ == "__main__":
    main()
