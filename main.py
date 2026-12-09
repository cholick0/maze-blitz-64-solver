import sys
import os

# Translate table: '#' (35) -> '0', every other byte -> '1',
# so a joined grid becomes a binary string for int(..., 2).
TAB = b"1" * 35 + b"0" + b"1" * 220


def bitset_bfs(joined, rows_n, cols_n, s, e, abort=True):
    """Bidirectional bit-parallel BFS over a big-int bitmask of open cells.

    Bit (N-1-k) of the mask is cell k (row-major, 0-based), because
    int(binary_string, 2) puts the first character at the top bit.
    Moving right (+1 cell) is >>1, down (+C cells) is >>C.

    A bit-parallel layer costs the same however wide the frontier is,
    so the two sides simply take turns expanding; the total number of
    layers is the answer either way. With abort=True the search hands
    over (returns -2) when the frontier is still narrow after 8, 20,
    48 or 96 layers: then stepping the few frontier cells one by one
    (cell_bfs) is cheaper than full-width layers. The thresholds are
    set from measured frontier widths: a serpentine corridor has
    width 2 at every checkpoint, a perfect maze stays under 16 even
    at layer 96, while braided mazes, dense random walls, rooms and
    open grids all grow past them.
    """
    n = rows_n * cols_n
    om = int(joined.translate(TAB), 2)
    full = (1 << n) - 1
    # Bits of the last column sit at LSB positions 0, C, 2C, ... :
    # position p is cell N-1-p, and cell N-1 is the bottom-right corner.
    last_col = full // ((1 << cols_n) - 1)
    not_last = full ^ last_col
    not_first = full ^ (last_col << (cols_n - 1))
    fa = 1 << (n - 1 - s)
    fb = 1 << (n - 1 - e)
    va = fa
    vb = fb
    da = 0
    db = 0
    c = cols_n
    while fa and fb:
        if abort:
            layers = da + db
            if layers == 8 or layers == 20 or layers == 48 or layers == 96:
                width = fa.bit_count() + fb.bit_count()
                if width < (4 if layers == 8 else 6 if layers == 20
                            else 10 if layers == 48 else 16):
                    return -2
        na = ((((fa & not_last) >> 1) | ((fa & not_first) << 1)
               | (fa >> c) | (fa << c)) & (om ^ va))
        da += 1
        if na & vb:
            return da + db
        va |= na
        fa = na
        if not fa:
            break
        nb = ((((fb & not_last) >> 1) | ((fb & not_first) << 1)
               | (fb >> c) | (fb << c)) & (om ^ vb))
        db += 1
        if nb & va:
            return da + db
        vb |= nb
        fb = nb
    return -1


def cell_bfs(joined, rows_n, cols_n, s, e, switch=True):
    """Bidirectional BFS over a flat grid padded with a wall border.

    The padded grid is a bytearray; visited marks are written into it
    (1 = from S, 2 = from E), so the wall border removes every bounds
    check and each cell is enqueued at most once per side. Open cells
    hold '.'/'S'/'E' (46/83/69), all above the wall byte 35, so one
    comparison separates unvisited open cells from walls and marks.

    With switch=True the search hands back (returns -2) when a
    frontier grows decisively wide (48 cells on one side, e.g. a
    door opening into an open area): the bit-parallel search then
    finishes the maze faster. The check reuses the frontier lengths
    the side selection already computes, so it costs nothing per
    layer on a narrow frontier.
    """
    w = cols_n + 2
    grid = bytearray(b"#" * (w * (rows_n + 2)))
    pos = w + 1
    for r in range(rows_n):
        grid[pos:pos + cols_n] = joined[r * cols_n:(r + 1) * cols_n]
        pos += w
    sr, sc = divmod(s, cols_n)
    er, ec = divmod(e, cols_n)
    sp = (sr + 1) * w + sc + 1
    ep = (er + 1) * w + ec + 1
    grid[sp] = 1
    grid[ep] = 2
    fa = [sp]
    fb = [ep]
    da = 0
    db = 0
    g = grid
    while fa and fb:
        la = len(fa)
        lb = len(fb)
        if switch and (la >= 48 or lb >= 48):
            return -2
        if la <= lb:
            da += 1
            na = []
            ap = na.append
            for x in fa:
                y = x - 1
                v = g[y]
                if v > 35:
                    g[y] = 1
                    ap(y)
                elif v == 2:
                    return da + db
                y = x + 1
                v = g[y]
                if v > 35:
                    g[y] = 1
                    ap(y)
                elif v == 2:
                    return da + db
                y = x - w
                v = g[y]
                if v > 35:
                    g[y] = 1
                    ap(y)
                elif v == 2:
                    return da + db
                y = x + w
                v = g[y]
                if v > 35:
                    g[y] = 1
                    ap(y)
                elif v == 2:
                    return da + db
            fa = na
        else:
            db += 1
            nb = []
            ap = nb.append
            for x in fb:
                y = x - 1
                v = g[y]
                if v > 35:
                    g[y] = 2
                    ap(y)
                elif v == 1:
                    return da + db
                y = x + 1
                v = g[y]
                if v > 35:
                    g[y] = 2
                    ap(y)
                elif v == 1:
                    return da + db
                y = x - w
                v = g[y]
                if v > 35:
                    g[y] = 2
                    ap(y)
                elif v == 1:
                    return da + db
                y = x + w
                v = g[y]
                if v > 35:
                    g[y] = 2
                    ap(y)
                elif v == 1:
                    return da + db
            fb = nb
    return -1


def solve(data):
    toks = data.split()
    if not toks:
        return b""
    t = int(toks[0])
    i = 1
    out = []
    ap = out.append
    for _ in range(t):
        r = int(toks[i])
        c = int(toks[i + 1])
        i += 2
        joined = b"".join(toks[i:i + r])
        i += r
        s = joined.find(83)
        e = joined.find(69)
        # Tiny mazes go straight to the per-cell search. Larger ones
        # start bit-parallel (wide frontiers: open grids, rooms, light
        # random walls); a frontier that stays narrow (serpentines,
        # perfect mazes) hands over to the per-cell search, and a
        # per-cell frontier that suddenly explodes hands back.
        if r * c <= 120:
            ap(cell_bfs(joined, r, c, s, e, switch=False))
        else:
            ans = bitset_bfs(joined, r, c, s, e)
            if ans == -2:
                ans = cell_bfs(joined, r, c, s, e)
                if ans == -2:
                    ans = bitset_bfs(joined, r, c, s, e, abort=False)
            ap(ans)
    return ("\n".join(map(str, out)) + "\n").encode()


def main():
    argv = sys.argv
    if len(argv) > 2:
        with open(argv[1], "rb") as f:
            data = f.read()
        result = solve(data)
        with open(argv[2], "wb") as f:
            f.write(result)
        return
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    src = None
    for name in names:
        if name.endswith(".in"):
            src = name
            break
    if src is None and names:
        src = names[0]
    if src is not None:
        with open("/input/" + src, "rb") as f:
            data = f.read()
        result = solve(data)
        os.makedirs("/output", exist_ok=True)
        stem = src[:-3] if src.endswith(".in") else src
        with open("/output/" + stem + ".out", "wb") as f:
            f.write(result)
        return
    data = sys.stdin.buffer.read()
    sys.stdout.buffer.write(solve(data))


if __name__ == "__main__":
    main()
