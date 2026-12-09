import os
import sys
from heapq import heappush, heappop

# Translation table: '#' (35) -> '0' (48), everything else -> '1' (49).
_TBL = bytes(48 if i == 35 else 49 for i in range(256))
_WALL = 35
_OPEN = 46  # '.'
_S = 83
_E = 69


def solve_flat(rows, R, C, s_pos, e_pos):
    """Bidirectional BFS on a wall-padded flat grid.

    Visited cells are marked in place in a bytearray grid (1 = seen from
    S, 2 = seen from E), so each neighbour test is a single byte lookup.
    The smaller frontier expands one full layer at a time; layer distance
    counters replace per-cell distance lookups.
    """
    W = C + 2
    border = b"#" * W
    grid = bytearray(border + b"".join(b"#" + r + b"#" for r in rows) + border)
    sr, sc = divmod(s_pos, C)
    er, ec = divmod(e_pos, C)
    s = (sr + 1) * W + sc + 1
    e = (er + 1) * W + ec + 1
    N = len(grid)
    ds = [-1] * N
    de = [-1] * N
    ds[s] = 0
    de[e] = 0
    grid[s] = 1
    grid[e] = 2
    fs = [s]
    fe = [e]
    g = grid
    d_s = 0
    d_e = 0
    while fs and fe:
        if len(fs) <= len(fe):
            d_s += 1
            nf = []
            app = nf.append
            for cur in fs:
                n = cur - 1
                v = g[n]
                if v > 35:
                    g[n] = 1
                    ds[n] = d_s
                    app(n)
                elif v == 2:
                    return d_s + de[n]
                n = cur + 1
                v = g[n]
                if v > 35:
                    g[n] = 1
                    ds[n] = d_s
                    app(n)
                elif v == 2:
                    return d_s + de[n]
                n = cur - W
                v = g[n]
                if v > 35:
                    g[n] = 1
                    ds[n] = d_s
                    app(n)
                elif v == 2:
                    return d_s + de[n]
                n = cur + W
                v = g[n]
                if v > 35:
                    g[n] = 1
                    ds[n] = d_s
                    app(n)
                elif v == 2:
                    return d_s + de[n]
            fs = nf
        else:
            d_e += 1
            nf = []
            app = nf.append
            for cur in fe:
                n = cur - 1
                v = g[n]
                if v > 35:
                    g[n] = 2
                    de[n] = d_e
                    app(n)
                elif v == 1:
                    return d_e + ds[n]
                n = cur + 1
                v = g[n]
                if v > 35:
                    g[n] = 2
                    de[n] = d_e
                    app(n)
                elif v == 1:
                    return d_e + ds[n]
                n = cur - W
                v = g[n]
                if v > 35:
                    g[n] = 2
                    de[n] = d_e
                    app(n)
                elif v == 1:
                    return d_e + ds[n]
                n = cur + W
                v = g[n]
                if v > 35:
                    g[n] = 2
                    de[n] = d_e
                    app(n)
                elif v == 1:
                    return d_e + ds[n]
            fe = nf
    return -1


def solve_bitset(open_mask, W, s_bit, e_bit):
    """Bidirectional bit-parallel BFS over big ints. Width W includes one
    guard column of wall bits so horizontal shifts never wrap rows.
    The smaller frontier (by popcount) expands each layer; the first
    layer that touches the other side's visited set gives the answer.
    """
    vis_s = 1 << s_bit
    vis_e = 1 << e_bit
    unvis_s = open_mask ^ vis_s
    unvis_e = open_mask ^ vis_e
    fs = vis_s
    fe = vis_e
    cs = 1
    ce = 1
    ds = 0
    de = 0
    while True:
        if cs <= ce:
            nf = ((fs << 1) | (fs >> 1) | (fs << W) | (fs >> W)) & unvis_s
            if not nf:
                return -1
            ds += 1
            if nf & vis_e:
                return ds + de
            vis_s |= nf
            unvis_s ^= nf
            fs = nf
            cs = nf.bit_count()
        else:
            nf = ((fe << 1) | (fe >> 1) | (fe << W) | (fe >> W)) & unvis_e
            if not nf:
                return -1
            de += 1
            if nf & vis_s:
                return ds + de
            vis_e |= nf
            unvis_e ^= nf
            fe = nf
            ce = nf.bit_count()


def solve_segment(rows, R, C, s_pos, e_pos):
    """Dijkstra over run-endpoint vertices.

    Vertices are cells (r, x) where x is an endpoint of a vertical overlap
    interval of row r, or the S/E column (propagated vertically through
    open cells). Horizontal edges join consecutive vertices inside one
    maximal open run (weight = column gap); vertical edges join vertices
    in adjacent rows at the same column (weight 1). An optimal path's
    vertical crossings can be slid to such columns, so this graph
    preserves the true distance while having far fewer vertices than
    cells on corridor mazes.
    """
    sr, sc = divmod(s_pos, C)
    er, ec = divmod(e_pos, C)
    all_runs = []
    for row in rows:
        runs = []
        pos = 0
        for part in row.split(b"#"):
            ln = len(part)
            if ln:
                runs.append((pos, pos + ln - 1))
            pos += ln + 1
        all_runs.append(runs)
    cols = [set() for _ in range(R)]
    for r in range(R - 1):
        a_runs = all_runs[r]
        b_runs = all_runs[r + 1]
        i = 0
        j = 0
        while i < len(a_runs) and j < len(b_runs):
            a0, a1 = a_runs[i]
            b0, b1 = b_runs[j]
            lo = a0 if a0 > b0 else b0
            hi = a1 if a1 < b1 else b1
            if lo <= hi:
                cols[r].add(lo)
                cols[r].add(hi)
                cols[r + 1].add(lo)
                cols[r + 1].add(hi)
            if a1 < b1:
                i += 1
            else:
                j += 1
    for r in range(R):
        row = rows[r]
        if row[sc] != _WALL:
            cols[r].add(sc)
        if row[ec] != _WALL:
            cols[r].add(ec)
    for r in range(R - 1):
        below = rows[r + 1]
        for x in cols[r]:
            if below[x] != _WALL:
                cols[r + 1].add(x)
    for r in range(R - 1, 0, -1):
        above = rows[r - 1]
        for x in cols[r]:
            if above[x] != _WALL:
                cols[r - 1].add(x)
    # node ids: offset[r] + column index within row r
    offset = []
    row_cols = []
    n_nodes = 0
    for r in range(R):
        cs_sorted = sorted(cols[r])
        row_cols.append(cs_sorted)
        offset.append(n_nodes)
        n_nodes += len(cs_sorted)
    adj = [[] for _ in range(n_nodes)]
    for r in range(R):
        cs_sorted = row_cols[r]
        base = offset[r]
        runs = all_runs[r]
        ri = 0
        prev_x = -1
        prev_run = -1
        for ci, x in enumerate(cs_sorted):
            while ri < len(runs) and runs[ri][1] < x:
                ri += 1
            if ci and ri == prev_run:
                w = x - prev_x
                adj[base + ci - 1].append((base + ci, w))
                adj[base + ci].append((base + ci - 1, w))
            prev_x = x
            prev_run = ri
    for r in range(R - 1):
        nxt = {x: ci for ci, x in enumerate(row_cols[r + 1])}
        base = offset[r]
        nbase = offset[r + 1]
        for ci, x in enumerate(row_cols[r]):
            ci2 = nxt.get(x)
            if ci2 is not None:
                adj[base + ci].append((nbase + ci2, 1))
                adj[nbase + ci2].append((base + ci, 1))
    s_node = offset[sr] + row_cols[sr].index(sc)
    e_node = offset[er] + row_cols[er].index(ec)
    dist = [-1] * n_nodes
    dist[s_node] = 0
    heap = [(0, s_node)]
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        if u == e_node:
            return d
        for v, w in adj[u]:
            nd = d + w
            if dist[v] < 0 or nd < dist[v]:
                dist[v] = nd
                heappush(heap, (nd, v))
    return -1


def solve_one(rows, R, C):
    cells = R * C
    if cells <= 300:
        joined = b"".join(rows)
        return solve_flat(rows, R, C, joined.find(b"S"), joined.find(b"E"))
    # one C-speed pass: guard-joined grid, one translate, one int parse
    grid = b"#".join(rows) + b"#"
    W = C + 1
    open_mask = int(grid.translate(_TBL), 2)
    N = len(grid)
    s_bit = N - 1 - grid.find(b"S")
    e_bit = N - 1 - grid.find(b"E")
    # cheap exact statistics from a few big-int ops
    open_cnt = open_mask.bit_count()
    h_pairs = (open_mask & (open_mask << 1)).bit_count()
    vp = open_mask & (open_mask << W)
    v_pairs = vp.bit_count()
    overlaps = v_pairs - (vp & (vp << 1)).bit_count()
    runs = open_cnt - h_pairs
    deg2 = 2 * (h_pairs + v_pairs)  # avg degree = deg2 / open_cnt
    # upfront engine choice (no probe-and-restart). For large mazes the
    # corridor fraction (share of open cells with exactly 2 neighbours,
    # from a few parallel bit ops) predicts long winding paths: pure
    # corridors go to the segment graph, corridor-heavy mazes to flat
    # BFS, everything else to bitset BFS (short paths, wide frontiers).
    if cells > 3500:
        a = open_mask << 1
        b = open_mask >> 1
        c = open_mask << W
        d = open_mask >> W
        at2 = (a & b) | (a & c) | (a & d) | (b & c) | (b & d) | (c & d)
        at3 = (a & b & c) | (a & b & d) | (a & c & d) | (b & c & d)
        corr = (at2 & ~at3 & open_mask).bit_count()
        if corr * 100 >= 85 * open_cnt and overlaps * 10 < cells and runs * 8 < cells:
            joined = b"".join(rows)
            return solve_segment(rows, R, C, joined.find(b"S"), joined.find(b"E"))
        if cells > 6000 and corr * 100 >= 42 * open_cnt:
            joined = b"".join(rows)
            return solve_flat(rows, R, C, joined.find(b"S"), joined.find(b"E"))
        if deg2 < 2.2 * open_cnt:
            joined = b"".join(rows)
            return solve_flat(rows, R, C, joined.find(b"S"), joined.find(b"E"))
    return solve_bitset(open_mask, W, s_bit, e_bit)


def solve(data):
    toks = data.split()
    if not toks:
        return b""
    t = int(toks[0])
    out = []
    i = 1
    for _ in range(t):
        R = int(toks[i])
        C = int(toks[i + 1])
        i += 2
        rows = toks[i:i + R]
        i += R
        out.append(str(solve_one(rows, R, C)))
    return ("\n".join(out) + "\n").encode()


def main():
    in_dir = "/input"
    name = None
    try:
        for fn in os.listdir(in_dir):
            if fn.endswith(".in"):
                name = fn
                break
    except OSError:
        name = None
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve(data)
        os.makedirs("/output", exist_ok=True)
        out_path = os.path.join("/output", name[:-3] + ".out")
        with open(out_path, "wb") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve(data))


if __name__ == "__main__":
    main()
