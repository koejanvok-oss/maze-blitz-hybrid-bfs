import os
import sys

# Byte translation table: '#' (35) -> '0', everything else -> '1'.
# Applied to a maze row it yields that row's open-cell bits as ASCII.
_TAB = bytes(48 if i == 35 else 49 for i in range(256))


def _expand_flat(front, d_self, d_other, grid, w, nd):
    """One BFS layer on flat arrays. Returns (next_frontier, best_meeting)."""
    nxt = []
    append = nxt.append
    best = -1
    for p in front:
        nb = p - 1
        if d_self[nb] < 0:
            ob = d_other[nb]
            if ob >= 0:
                cand = nd + ob
                if best < 0 or cand < best:
                    best = cand
            elif grid[nb] != 35:
                d_self[nb] = nd
                append(nb)
        nb = p + 1
        if d_self[nb] < 0:
            ob = d_other[nb]
            if ob >= 0:
                cand = nd + ob
                if best < 0 or cand < best:
                    best = cand
            elif grid[nb] != 35:
                d_self[nb] = nd
                append(nb)
        nb = p - w
        if d_self[nb] < 0:
            ob = d_other[nb]
            if ob >= 0:
                cand = nd + ob
                if best < 0 or cand < best:
                    best = cand
            elif grid[nb] != 35:
                d_self[nb] = nd
                append(nb)
        nb = p + w
        if d_self[nb] < 0:
            ob = d_other[nb]
            if ob >= 0:
                cand = nd + ob
                if best < 0 or cand < best:
                    best = cand
            elif grid[nb] != 35:
                d_self[nb] = nd
                append(nb)
    return nxt, best


def _walk_flat(p, d, d_self, d_other, grid, w):
    """Fast-forward a one-cell frontier along a corridor.

    Returns (code, p, d): code >= 0 is a meeting answer; code == -2 means
    this side's component is exhausted; code == -1 means the corridor
    branched, resume layered expansion from frontier [p] at depth d.
    """
    while True:
        nd = d + 1
        cand = -1
        cnt = 0
        best = -1
        nb = p - 1
        if d_self[nb] < 0 and grid[nb] != 35:
            ob = d_other[nb]
            if ob >= 0:
                best = nd + ob
            else:
                cnt = 1
                cand = nb
        nb = p + 1
        if d_self[nb] < 0 and grid[nb] != 35:
            ob = d_other[nb]
            if ob >= 0:
                v = nd + ob
                if best < 0 or v < best:
                    best = v
            else:
                cnt += 1
                cand = nb
        nb = p - w
        if d_self[nb] < 0 and grid[nb] != 35:
            ob = d_other[nb]
            if ob >= 0:
                v = nd + ob
                if best < 0 or v < best:
                    best = v
            else:
                cnt += 1
                cand = nb
        nb = p + w
        if d_self[nb] < 0 and grid[nb] != 35:
            ob = d_other[nb]
            if ob >= 0:
                v = nd + ob
                if best < 0 or v < best:
                    best = v
            else:
                cnt += 1
                cand = nb
        if best >= 0:
            return best, p, d
        if cnt == 0:
            return -2, p, d
        if cnt > 1:
            return -1, p, d
        d_self[cand] = nd
        p = cand
        d = nd


def _solve_flat(rows, r, c, sp, ep):
    """Bidirectional BFS on a padded flat grid; best on corridor mazes."""
    w = c + 1
    n = (r + 2) * w  # guard rows above and below, guard column per row
    grid = bytearray(b"#" * n)
    for i, row in enumerate(rows):
        base = (i + 1) * w
        grid[base:base + c] = row
    s = (sp // c + 1) * w + sp % c
    e = (ep // c + 1) * w + ep % c
    d_f = [-1] * n
    d_b = [-1] * n
    d_f[s] = 0
    d_b[e] = 0
    front_f = [s]
    front_b = [e]
    df = 0
    db = 0
    while front_f and front_b:
        if len(front_f) <= len(front_b):
            if len(front_f) == 1:
                code, p, df = _walk_flat(front_f[0], df, d_f, d_b, grid, w)
                if code >= 0:
                    return code
                if code == -2:
                    return -1
                front_f = [p]
            front_f, best = _expand_flat(front_f, d_f, d_b, grid, w, df + 1)
            if best >= 0:
                return best
            df += 1
        else:
            if len(front_b) == 1:
                code, p, db = _walk_flat(front_b[0], db, d_b, d_f, grid, w)
                if code >= 0:
                    return code
                if code == -2:
                    return -1
                front_b = [p]
            front_b, best = _expand_flat(front_b, d_b, d_f, grid, w, db + 1)
            if best >= 0:
                return best
            db += 1
    return -1


def solve_batch(data):
    """data: raw input bytes. Returns the answer text (T lines)."""
    toks = data.split()
    if not toks:
        return ""
    t = int(toks[0])
    tab = _TAB
    out = []
    idx = 1
    for _ in range(t):
        r = int(toks[idx])
        c = int(toks[idx + 1])
        idx += 2
        rows = toks[idx:idx + r]
        idx += r
        w = c + 1  # padded width: one guard column of walls per row

        joined = b"".join(rows)
        sp = joined.find(b"S")
        ep = joined.find(b"E")
        sr, sc = divmod(sp, c)
        er, ec = divmod(ep, c)
        s_bit = 1 << (sr * w + sc)
        e_bit = 1 << (er * w + ec)

        # Open-cell mask: row bits joined by a guard '0', reversed so that
        # cell (0,0) is the least significant bit, parsed in base 2.
        bits = b"0".join(row.translate(tab) for row in rows)
        open_mask = int(bits[::-1], 2)

        # Bidirectional bit-parallel BFS. Each side keeps a frontier of
        # cells at one exact depth; avail_* is open cells not yet visited
        # by that side. Expand whichever frontier is smaller.
        ff = s_bit
        fb = e_bit
        avail_f = open_mask ^ s_bit
        avail_b = open_mask ^ e_bit
        df = 0
        db = 0
        cf = 1
        cb = 1
        ans = -1
        # Probe: bit-parallel layers cost the same however narrow the
        # frontier is, so on corridor mazes (serpentine, perfect) a flat
        # per-cell search is faster. If the smaller frontier stays tiny
        # for many layers on a large maze, restart this maze flat.
        big = r * c >= 2500
        narrow = 0
        committed = False
        while True:
            if big and not committed:
                m = cf if cf < cb else cb
                if m > 24:
                    committed = True
                elif m <= 8:
                    narrow += 1
                    if narrow >= 60:
                        ans = _solve_flat(rows, r, c, sp, ep)
                        break
            if cf <= cb:
                nf = ((ff << 1) | (ff >> 1) | (ff << w) | (ff >> w)) & avail_f
                if nf & fb:
                    ans = df + 1 + db
                    break
                if not nf:
                    break
                avail_f ^= nf
                ff = nf
                df += 1
                cf = nf.bit_count()
            else:
                nb = ((fb << 1) | (fb >> 1) | (fb << w) | (fb >> w)) & avail_b
                if nb & ff:
                    ans = db + 1 + df
                    break
                if not nb:
                    break
                avail_b ^= nb
                fb = nb
                db += 1
                cb = nb.bit_count()
        out.append(str(ans))
    return "\n".join(out) + "\n"


def main():
    argv = sys.argv
    if len(argv) >= 2:
        with open(argv[1], "rb") as fh:
            data = fh.read()
        text = solve_batch(data)
        if len(argv) >= 3:
            with open(argv[2], "w") as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)
        return

    in_dir = os.environ.get("MAZE_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAZE_OUTPUT_DIR", "/output")
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is None:
        # No staged input file (e.g. the listing's sample check): stdin.
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_batch(data))
        return

    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    text = solve_batch(data)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
