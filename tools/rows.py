"""The network's vocabulary of its own rows, for the engine page's board (assets/js/rows.js).

    python -I tools/rows.py NETWORK.nnue

An LNT8 network of layout 2 (docs/NNUE.md in the engine repository, V8-GEN1024W) names the pawn shapes and the
balances that have a row of their own, in ascending order of their keys. This reads both lists from the file, checks
the header against the specification and writes assets/data/rows.json: the 142 ways a file of pawns can stand in those
shapes, then each list as the gaps between packed keys in a variable number of bytes, base64 text. rows.js packs a
position the same way and finds its row's number by the order of the keys.
"""
import base64
import io
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "site", "assets", "data", "rows.json")


def read(path):
    """The keys of the pawn shapes and of the balances, as the file has them."""
    with open(path, "rb") as f:
        if f.read(4) != b"LNT8":
            sys.exit("%s is not an LNT8 network" % path)
        l1, l2, l3, ni, nb = struct.unpack("<5i", f.read(20))
        t, nr, fs, rs, ppm, layout = struct.unpack("<6i", f.read(24))
        if layout != 2:
            sys.exit("layout %d has no rows of these kinds" % layout)
        for count, size in ((ni * l1, 2), (l1, 4), (nr * t, 1)):     # piece-squares, bias, the relation table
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
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("%d shapes in %d ways a file can stand, %d balances (%d exact), %d bytes written to %s"
          % (len(shapes), len(states), len(balances), len(exact), len(text), os.path.normpath(OUT)))


if __name__ == "__main__":
    main()
