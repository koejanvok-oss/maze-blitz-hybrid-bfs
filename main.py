import os
import sys
from heapq import heappop, heappush

# Translation table for a whole maze blob: '#' and '\n' -> '0', else '1',
# so int(blob.translate(_TABG), 2) is the open-cell bitmask with one guard
# bit (the newline) per row.
_TABG = bytes(48 if i in (35, 10) else 49 for i in range(256))
# Per-row variant: '#' -> '0', everything else -> '1'.
_TABR = bytes(48 if i == 35 else 49 for i in range(256))
# '#' -> 0, everything else -> 1 (byte-per-cell open flags).
_T01 = bytes(0 if i == 35 else 1 for i in range(256))
# Neighbour-mask byte -> 1 when it has 3+ bits set (a junction cell).
_TPOP3 = bytes(1 if bin(i).count('1') >= 3 else 0 for i in range(256))
# Neighbour-mask byte -> 0 for straight horizontal corridor cells (mask 3).
_TNSH = bytes(0 if i == 3 else 1 for i in range(256))
# Neighbour-mask byte -> 0 for straight vertical corridor cells (mask 12).
_TNSV = bytes(0 if i == 12 else 1 for i in range(256))

# Direction bits in a neighbour mask: 1 east, 2 west, 4 north, 8 south.
_OPP = [0] * 16
_OPP[1] = 2
_OPP[2] = 1
_OPP[4] = 8
_OPP[8] = 4


def _bitset_bfs(open_bits, s_pos, e_pos, stride):
    # Bidirectional bitset BFS: strict level alternation, so the first time
    # the two frontiers share a cell their level sum is the shortest path.
    fa = 1 << s_pos
    fb = 1 << e_pos
    avail_a = open_bits ^ fa  # open cells not yet visited from S
    avail_b = open_bits ^ fb  # open cells not yet visited from E
    da = 0
    db = 0
    st = stride
    while True:
        fa = ((fa << 1) | (fa >> 1) | (fa << st) | (fa >> st)) & avail_a
        if not fa:
            return -1
        da += 1
        if fa & fb:
            return da + db
        avail_a ^= fa
        fb = ((fb << 1) | (fb >> 1) | (fb << st) | (fb >> st)) & avail_b
        if not fb:
            return -1
        db += 1
        if fb & fa:
            return da + db
        avail_b ^= fb
        fa = ((fa << 1) | (fa >> 1) | (fa << st) | (fa >> st)) & avail_a
        if not fa:
            return -1
        da += 1
        if fa & fb:
            return da + db
        avail_a ^= fa
        fb = ((fb << 1) | (fb >> 1) | (fb << st) | (fb >> st)) & avail_b
        if not fb:
            return -1
        db += 1
        if fb & fa:
            return da + db
        avail_b ^= fb


def _segment_dijkstra(o, R, C, stride, sr, sc, er, ec):
    # Nodes are maximal horizontal open segments. A state is (segment, column
    # where the segment was entered); crossing to a vertically overlapping
    # segment costs the horizontal walk to the overlap plus one step down/up.
    c0s = []
    c1s = []
    row_segs = []
    s_seg = -1
    e_seg = -1
    c0a = c0s.append
    c1a = c1s.append
    rowmask = (1 << C) - 1
    for r in range(R):
        rb = (o >> ((R - 1 - r) * stride)) & rowmask
        idxs = []
        ia = idxs.append
        while rb:
            lsb = rb & -rb
            start = lsb.bit_length() - 1
            x = rb >> start
            run = ((x + 1) ^ x).bit_length() - 1
            c1 = C - 1 - start
            c0 = c1 - run + 1
            idx = len(c0s)
            c0a(c0)
            c1a(c1)
            ia(idx)
            if r == sr and c0 <= sc <= c1:
                s_seg = idx
            if r == er and c0 <= ec <= c1:
                e_seg = idx
            rb &= ~(((1 << run) - 1) << start)
        idxs.reverse()
        row_segs.append(idxs)
    if s_seg == e_seg:
        return sc - ec if sc >= ec else ec - sc
    n = len(c0s)
    adj = [[] for _ in range(n)]
    for r in range(R - 1):
        a_list = row_segs[r]
        b_list = row_segs[r + 1]
        i = 0
        j = 0
        la = len(a_list)
        lb = len(b_list)
        while i < la and j < lb:
            a = a_list[i]
            b = b_list[j]
            lo = c0s[a] if c0s[a] > c0s[b] else c0s[b]
            hi = c1s[a] if c1s[a] < c1s[b] else c1s[b]
            if lo <= hi:
                adj[a].append((b, lo, hi))
                adj[b].append((a, lo, hi))
            if c1s[a] < c1s[b]:
                i += 1
            else:
                j += 1
    dist = {s_seg * 128 + sc: 0}
    dist_get = dist.get
    heap = [(0, s_seg, sc)]
    best = -1
    while heap:
        d, seg, col = heappop(heap)
        if best >= 0 and d >= best:
            break
        if dist_get(seg * 128 + col) != d:
            continue
        if seg == e_seg:
            tot = d + (col - ec if col >= ec else ec - col)
            if best < 0 or tot < best:
                best = tot
            continue
        for b, lo, hi in adj[seg]:
            if col < lo:
                bc = lo
                nd = d + (lo - col) + 1
            elif col > hi:
                bc = hi
                nd = d + (col - hi) + 1
            else:
                bc = col
                nd = d + 1
            key = b * 128 + bc
            if nd < dist_get(key, 1 << 30):
                dist[key] = nd
                heappush(heap, (nd, b, bc))
    return best


def _junction_dijkstra(rows, R, C, sr, sc, er, ec):
    # Dijkstra over junction cells (3+ open neighbours) plus S and E.
    # Corridors between junctions are walked once; straight horizontal runs
    # are jumped over with bytes.find, which scans in C.
    stride = C + 2
    o01rows = [row.translate(_T01) for row in rows]
    masks = bytearray(stride * (R + 2))
    zeros = b'\x00' * C
    for r in range(R):
        o01 = o01rows[r]
        north = o01rows[r - 1] if r > 0 else zeros
        south = o01rows[r + 1] if r < R - 1 else zeros
        mi = (int.from_bytes(o01[1:] + b'\x00', 'little')
              + (int.from_bytes(b'\x00' + o01[:-1], 'little') << 1)
              + (int.from_bytes(north, 'little') << 2)
              + (int.from_bytes(south, 'little') << 3))
        base = (r + 1) * stride + 1
        masks[base:base + C] = mi.to_bytes(C, 'little')
    spos = (sr + 1) * stride + sc + 1
    epos = (er + 1) * stride + ec + 1
    node_of = {}
    node_pos = []
    ind3 = bytes(masks).translate(_TPOP3)
    i = ind3.find(b'\x01')
    while i >= 0:
        node_of[i] = len(node_pos)
        node_pos.append(i)
        i = ind3.find(b'\x01', i + 1)
    if spos not in node_of:
        node_of[spos] = len(node_pos)
        node_pos.append(spos)
    if epos not in node_of:
        node_of[epos] = len(node_pos)
        node_pos.append(epos)
    snode = node_of[spos]
    enode = node_of[epos]
    ind_h = bytes(masks).translate(_TNSH)
    ind_v = bytes(masks).translate(_TNSV)
    col_cache = {}
    off = [0] * 16
    off[1] = 1
    off[2] = -1
    off[4] = -stride
    off[8] = stride
    opp = _OPP
    edge_cache = [[None, None, None, None] for _ in range(len(node_pos))]
    dist = [1 << 30] * len(node_pos)
    dist[snode] = 0
    heap = [(0, snode)]
    while heap:
        d, node = heappop(heap)
        if d != dist[node]:
            continue
        if node == enode:
            return d
        pos = node_pos[node]
        m = masks[pos]
        while m:
            bit = m & -m
            m ^= bit
            cached = edge_cache[node][bit.bit_length() - 1]
            if cached is not None:
                v, length = cached
            else:
                cur = pos + off[bit]
                back = opp[bit]
                length = 1
                last = bit
                v = -1
                while True:
                    if cur == epos:
                        v = enode
                        break
                    if cur == spos:
                        v = snode
                        break
                    mm = masks[cur] & ~back
                    if mm == 0:
                        break
                    if mm & (mm - 1):
                        v = node_of[cur]
                        break
                    if mm == 1:
                        nxt = ind_h.find(b'\x01', cur + 1)
                        if cur < epos < nxt and epos // stride == cur // stride:
                            length += epos - cur
                            v = enode
                            last = 1
                            break
                        if cur < spos < nxt and spos // stride == cur // stride:
                            length += spos - cur
                            v = snode
                            last = 1
                            break
                        length += nxt - cur
                        cur = nxt
                        back = 2
                        last = 1
                        continue
                    if mm == 2:
                        nxt = ind_h.rfind(b'\x01', cur - (cur % stride), cur)
                        if nxt < epos < cur and epos // stride == cur // stride:
                            length += cur - epos
                            v = enode
                            last = 2
                            break
                        if nxt < spos < cur and spos // stride == cur // stride:
                            length += cur - spos
                            v = snode
                            last = 2
                            break
                        length += cur - nxt
                        cur = nxt
                        back = 1
                        last = 2
                        continue
                    if mm == 8:
                        row = cur // stride
                        col = cur - row * stride
                        ci = col_cache.get(col)
                        if ci is None:
                            ci = ind_v[col::stride]
                            col_cache[col] = ci
                        nxt_row = ci.find(b'\x01', row + 1)
                        erow = epos // stride
                        if epos - erow * stride == col and row < erow < nxt_row:
                            length += erow - row
                            v = enode
                            last = 8
                            break
                        srow = spos // stride
                        if spos - srow * stride == col and row < srow < nxt_row:
                            length += srow - row
                            v = snode
                            last = 8
                            break
                        length += nxt_row - row
                        cur += (nxt_row - row) * stride
                        back = 4
                        last = 8
                        continue
                    if mm == 4:
                        row = cur // stride
                        col = cur - row * stride
                        ci = col_cache.get(col)
                        if ci is None:
                            ci = ind_v[col::stride]
                            col_cache[col] = ci
                        nxt_row = ci.rfind(b'\x01', 0, row)
                        erow = epos // stride
                        if epos - erow * stride == col and nxt_row < erow < row:
                            length += row - erow
                            v = enode
                            last = 4
                            break
                        srow = spos // stride
                        if spos - srow * stride == col and nxt_row < srow < row:
                            length += row - srow
                            v = snode
                            last = 4
                            break
                        length += row - nxt_row
                        cur -= (row - nxt_row) * stride
                        back = 8
                        last = 4
                        continue
                    cur += off[mm]
                    back = opp[mm]
                    last = mm
                    length += 1
                edge_cache[node][bit.bit_length() - 1] = (v, length)
                if v >= 0:
                    edge_cache[v][opp[last].bit_length() - 1] = (node, length)
            if v >= 0 and v != node:
                nd = d + length
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd, v))
    return -1


def _solve_maze(rows, R, C):
    stride = C + 1  # one guard bit per row chunk kills left/right wrap
    blob = b'\n'.join(rows)
    sidx = blob.find(b'S')
    eidx = blob.find(b'E')
    sr = sidx // stride
    sc = sidx % stride
    er = eidx // stride
    ec = eidx % stride
    o = int(blob.translate(_TABG), 2)
    open_bits = o
    # Corridor-dominated mazes (few cells with 3+ open neighbours) have very
    # long BFS level counts, which is where bitset BFS is slow; the segment
    # graph collapses each corridor run into one node, so use it there.
    o = open_bits
    st = stride
    n1 = (o << 1) & o
    n2 = (o >> 1) & o
    n3 = (o << st) & o
    n4 = (o >> st) & o
    junctions = ((n1 & n2 & n3) | (n1 & n2 & n4) |
                 (n1 & n3 & n4) | (n2 & n3 & n4)).bit_count()
    open_count = o.bit_count()
    if junctions * 30 < open_count:
        # Pure corridors: the segment graph wins when corridors run
        # horizontally; vertical corridors suit the junction walk instead.
        hseg = (o & ~(o >> 1)).bit_count()
        vseg = (o & ~(o >> st)).bit_count()
        if vseg * 2 < hseg:
            return _junction_dijkstra(rows, R, C, sr, sc, er, ec)
        return _segment_dijkstra(o, R, C, stride, sr, sc, er, ec)  # horizontal corridors
    if junctions * 8 < open_count and R * C >= 5000:
        # Long horizontal segments favour the segment graph; short ones
        # (perfect mazes) favour the junction walk.
        hseg = (o & ~(o >> 1)).bit_count()
        if hseg * 8 < open_count:
            return _segment_dijkstra(o, R, C, stride, sr, sc, er, ec)  # long segments
        return _junction_dijkstra(rows, R, C, sr, sc, er, ec)
    # Orient the bit layout so S sits near the low end: frontier ints then
    # start small and grow, which makes the big-int shifts cheaper. The
    # flipped layout is plain row-major (bit = r * stride + c).
    if sr * 2 < R - 1 and R * C >= 2000:
        o = int(bin(o)[2:].zfill(R * stride - 1)[::-1], 2)
        return _bitset_bfs(o, sr * stride + sc, er * stride + ec, stride)
    s_pos = (R - 1 - sr) * stride + (C - 1 - sc)
    e_pos = (R - 1 - er) * stride + (C - 1 - ec)
    return _bitset_bfs(open_bits, s_pos, e_pos, stride)


def solve(data):
    tokens = data.split()
    if not tokens:
        return b''
    t = int(tokens[0])
    idx = 1
    out = []
    append = out.append
    for _ in range(t):
        R = int(tokens[idx])
        C = int(tokens[idx + 1])
        idx += 2
        rows = tokens[idx:idx + R]
        idx += R
        append(str(_solve_maze(rows, R, C)))
    return ('\n'.join(out) + '\n').encode()


def main():
    try:
        names = os.listdir('/input')
    except OSError:
        names = []
    name = None
    for n in names:
        if n.endswith('.in'):
            name = n
            break
    if name is None and names:
        name = names[0]
    if name is None:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve(data))
        return
    with open('/input/' + name, 'rb') as f:
        data = f.read()
    result = solve(data)
    os.makedirs('/output', exist_ok=True)
    out_name = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    with open('/output/' + out_name, 'wb') as f:
        f.write(result)


if __name__ == '__main__':
    main()
