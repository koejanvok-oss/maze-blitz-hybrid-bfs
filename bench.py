"""Benchmark: bitset solver (main.solve_batch) vs a flat-list BFS baseline.

Run: python3 bench.py [input.in] [runs]
"""
import sys
import time

sys.path.insert(0, ".")
from main import solve_batch


def baseline(data):
    """Plain flat-grid BFS: padded bytearray grid, integer queue."""
    toks = data.split()
    t = int(toks[0])
    out = []
    idx = 1
    for _ in range(t):
        r = int(toks[idx])
        c = int(toks[idx + 1])
        idx += 2
        rows = toks[idx:idx + r]
        idx += r
        w = c + 2
        grid = bytearray(b"#" * (w * (r + 2)))
        s = e = -1
        for i, row in enumerate(rows):
            base = (i + 1) * w + 1
            grid[base:base + c] = row
            p = row.find(b"S")
            if p >= 0:
                s = base + p
            p = row.find(b"E")
            if p >= 0:
                e = base + p
        dist = [-1] * len(grid)
        dist[s] = 0
        q = [s]
        head = 0
        ans = -1
        while head < len(q):
            p = q[head]
            head += 1
            if p == e:
                ans = dist[p]
                break
            d = dist[p] + 1
            for nb in (p - 1, p + 1, p - w, p + w):
                if dist[nb] < 0 and grid[nb] != 35:
                    dist[nb] = d
                    q.append(nb)
        out.append(str(ans))
    return "\n".join(out) + "\n"


def serpentine_batch(r=119, c=120, n=12):
    lines = [str(n)]
    for _ in range(n):
        cells = [["#"] * c for _ in range(r)]
        open_rows = list(range(0, r, 2))
        for i in open_rows:
            for j in range(c):
                cells[i][j] = "."
        for k, i in enumerate(open_rows[:-1]):
            cells[i + 1][c - 1 if k % 2 == 0 else 0] = "."
        cells[0][0] = "S"
        last = open_rows[-1]
        cells[last][c - 1 if (len(open_rows) - 1) % 2 == 0 else 0] = "E"
        lines.append(f"{r} {c}")
        lines.extend("".join(row) for row in cells)
    return ("\n".join(lines) + "\n").encode()


def timeit(fn, data, runs):
    fn(data)  # warm-up
    best = None
    total = 0.0
    for _ in range(runs):
        t0 = time.perf_counter()
        fn(data)
        dt = time.perf_counter() - t0
        total += dt
        best = dt if best is None or dt < best else best
    return best, total / runs


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "../maze-kit/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142-kit/examples/input/p1-practice.in"
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    with open(path, "rb") as fh:
        data = fh.read()
    assert solve_batch(data) == baseline(data), "solver/baseline disagree on benchmark input"
    mb, ma = timeit(solve_batch, data, runs)
    bb, ba = timeit(baseline, data, runs)
    print(f"practice input {path.split('/')[-1]} ({len(data)} bytes), {runs} runs, in-process solve time:")
    print(f"  bitset bidirectional : best {mb * 1000:.2f} ms, mean {ma * 1000:.2f} ms")
    print(f"  flat-list BFS baseline: best {bb * 1000:.2f} ms, mean {ba * 1000:.2f} ms")
    print(f"  speedup vs baseline  : {ba / ma:.1f}x (mean)")

    serp = serpentine_batch()
    assert solve_batch(serp) == baseline(serp), "solver/baseline disagree on serpentine batch"
    mb, ma = timeit(solve_batch, serp, runs)
    bb, ba = timeit(baseline, serp, runs)
    print(f"serpentine batch (12 mazes 119x120, answers ~7k):")
    print(f"  bitset bidirectional : best {mb * 1000:.2f} ms, mean {ma * 1000:.2f} ms")
    print(f"  flat-list BFS baseline: best {bb * 1000:.2f} ms, mean {ba * 1000:.2f} ms")
    print(f"  speedup vs baseline  : {ba / ma:.1f}x (mean)")


if __name__ == "__main__":
    main()
