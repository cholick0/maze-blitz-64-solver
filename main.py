import sys
import os

# Translate table: '#' (35) -> '0', every other byte -> '1',
# so a joined grid becomes a binary string for int(..., 2).
TAB = b"1" * 35 + b"0" + b"1" * 220


def bitset_bfs(joined, rows_n, cols_n, s, e):
    """Bidirectional bit-parallel BFS over a big-int bitmask of open cells.

    Bit (N-1-k) of the mask is cell k (row-major, 0-based), because
    int(binary_string, 2) puts the first character at the top bit.
    Moving right (+1 cell) is >>1, down (+C cells) is >>C.
    """
    n = rows_n * cols_n
    open_mask = int(joined.translate(TAB), 2)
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
    om = open_mask
    while fa and fb:
        if fa.bit_count() <= fb.bit_count():
            na = ((((fa & not_last) >> 1) | ((fa & not_first) << 1)
                   | (fa >> c) | (fa << c)) & om) & ~va
            da += 1
            if na & vb:
                return da + db
            va |= na
            fa = na
        else:
            nb = ((((fb & not_last) >> 1) | ((fb & not_first) << 1)
                   | (fb >> c) | (fb << c)) & om) & ~vb
            db += 1
            if nb & va:
                return da + db
            vb |= nb
            fb = nb
    return -1


def cell_bfs(joined, rows_n, cols_n, s, e):
    """Bidirectional BFS over a flat grid padded with a wall border.

    The padded grid is a bytearray; visited marks are written into it
    (1 = from S, 2 = from E), so the wall border removes every bounds
    check and each cell is enqueued at most once per side.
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
        if len(fa) <= len(fb):
            da += 1
            na = []
            ap = na.append
            for x in fa:
                y = x - 1
                v = g[y]
                if v == 2:
                    return da + db
                if v != 35 and v != 1:
                    g[y] = 1
                    ap(y)
                y = x + 1
                v = g[y]
                if v == 2:
                    return da + db
                if v != 35 and v != 1:
                    g[y] = 1
                    ap(y)
                y = x - w
                v = g[y]
                if v == 2:
                    return da + db
                if v != 35 and v != 1:
                    g[y] = 1
                    ap(y)
                y = x + w
                v = g[y]
                if v == 2:
                    return da + db
                if v != 35 and v != 1:
                    g[y] = 1
                    ap(y)
            fa = na
        else:
            db += 1
            nb = []
            ap = nb.append
            for x in fb:
                y = x - 1
                v = g[y]
                if v == 1:
                    return da + db
                if v != 35 and v != 2:
                    g[y] = 2
                    ap(y)
                y = x + 1
                v = g[y]
                if v == 1:
                    return da + db
                if v != 35 and v != 2:
                    g[y] = 2
                    ap(y)
                y = x - w
                v = g[y]
                if v == 1:
                    return da + db
                if v != 35 and v != 2:
                    g[y] = 2
                    ap(y)
                y = x + w
                v = g[y]
                if v == 1:
                    return da + db
                if v != 35 and v != 2:
                    g[y] = 2
                    ap(y)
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
        n = r * c
        sr, sc = divmod(s, c)
        er, ec = divmod(e, c)
        man = abs(sr - er) + abs(sc - ec)
        open_cells = n - joined.count(35)
        # Bit-parallel layers win when the frontier is wide (open grids,
        # rooms, light random walls); the per-cell search wins when the
        # path is a long thin corridor (serpentines, perfect mazes),
        # where the bitset would pay a full-width layer per step.
        if n > 600 and open_cells > 14 * man:
            ap(bitset_bfs(joined, r, c, s, e))
        else:
            ap(cell_bfs(joined, r, c, s, e))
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
