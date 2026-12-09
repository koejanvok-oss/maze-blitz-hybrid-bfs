# Strategy — 64-Maze Blitz: Fastest Python Solver Wins

## Leaderboard lessons (entry 1 analysis, top 10 of 93 ranked / 624 listed)

The top ranks are dominated by bitset / bit-parallel BFS solvers
("Maze Blitz bitset BFS" #1, "Bitset bidirectional BFS" #2, "Bitset BFS" #3,
"Bit-parallel BFS" #5/#11). Plain per-cell BFS with (row, col) tuples, dicts
or sets is too slow to contend. The house reference (flat-grid layer BFS)
runs 0.09–0.21 s per hidden test on the graders. The hidden tests mix very
different maze shapes: open grids, dense random walls, rooms with doors,
serpentine/spiral corridors with answers up to 4,039, perfect/braided mazes,
and unreachable pockets — so one search shape does not fit all of them.

## Algorithm choice

Hybrid bidirectional BFS, chosen per maze by a cheap probe:

1. **Parse**: read the input file as bytes, tokenize with `bytes.split()`
   (rows contain no spaces). Locate S/E with `bytes.find` on the joined grid.
2. **Bit-parallel BFS (default)**: one bit per cell in a Python big int,
   padded width `C+1` with a guard column of walls so left/right shifts
   cannot bleed between rows. One layer expansion is
   `((f<<1)|(f>>1)|(f<<W)|(f>>W)) & avail` — all C-speed big-int ops.
   The open mask is built by translating each row (`#`→`0`, else `1`),
   joining with guard `0`s, reversing, and parsing with `int(..., 2)`.
   Bidirectional: each side keeps a frontier at one exact depth and an
   `avail` mask (open & ~visited, maintained by XOR); expand whichever
   frontier has the smaller `bit_count()`. Expanding the smaller frontier
   is what makes the "E shut in a small pocket" tests cheap: the pocket
   side exhausts immediately instead of searching the whole open maze.
3. **Corridor probe + flat fallback**: a bit-parallel layer costs the same
   however narrow the frontier is (~3.3 µs/layer at 120×120), so on
   serpentine/perfect mazes (frontier of 1–3 cells for thousands of layers)
   per-cell search wins. If the smaller frontier stays ≤ 8 for 60 expansions
   on a maze of ≥ 2,500 cells (and never exceeded 24, which would commit to
   bit-parallel), the maze restarts with a flat bidirectional BFS on a
   padded bytearray grid with exact per-cell distance arrays. Inside the
   flat search, a one-cell frontier fast-forwards along corridors
   cell-by-cell (walk mode) until it branches, meets, or dies.

### Bidirectional meeting correctness

Each side's frontier is exactly the cells at one depth `d`, and `avail`
holds open cells that side has not visited. After expanding side A to depth
`dA+1`, if the new frontier intersects B's frontier, the answer is
`dA+1+dB`. This is exact: a new A-cell at B-depth `k < dB` would put its
A-predecessor in B's visited set, contradicting the invariant that A's
frontier never intersects B's visited set (maintained by checking after
every expansion); hence any meeting cell is at B-depth exactly `dB`. If a
frontier becomes empty, that side's component is exhausted without meeting,
so the answer is `-1`. The flat search stores exact per-cell depths, so a
meeting neighbour gives `nd + dist_other[nb]` directly; the minimum over
the layer is taken.

## Correctness evidence

- Public examples `ex1-brief`, `ex2-edges`, `p1-practice`: byte-for-byte
  match with the reference outputs (argv mode, stdin mode, and staged
  `/input`→`/output` mode all verified).
- Fuzz vs a naive deque BFS reference (`fuzz_test.py`): 1,990 mazes across
  five seeds (408 + 358 + 408 + 408 + 408), sizes 2×2–120×120, wall
  densities 0–0.45, 2×120 / 120×2 corridors, boxed-S pockets, serpentines;
  every answer matched. Longest answer seen: 6,606 steps.
- The flat path was also tested directly (`_solve_flat` vs reference):
  200 mazes, 0 mismatches.
- Edge cases covered: 2×2 variants, adjacent S–E (answer 1), diagonal-only
  E (`-1`), boxed S (`-1`), no edge wrap, no row bleed (guard column).

## Benchmarks (this machine, in-process solve time, 5 runs)

Practice test `p1-practice.in` (40 mazes, ~212k cells):

| version | best | mean | vs flat baseline |
|---|---|---|---|
| flat-list BFS baseline | 45.2 ms | 45.6–53.0 ms | 1.0× |
| v1 bit-parallel only | 8.3 ms | 8.6 ms | 6.1× |
| v3 hybrid (final) | 9.9–10.1 ms | 9.9–10.2 ms | 4.5× |

Synthetic serpentine batch (12 mazes 119×120, answers ≈7,140 — harder than
the hidden serpentine test's 4,039 cap):

| version | mean | vs flat baseline |
|---|---|---|
| flat-list BFS baseline | 39.5–44.3 ms | 1.0× |
| v1 bit-parallel only | 284.1 ms | 0.1× (7× slower — motivated the revision) |
| v2 hybrid, layered flat | 61.5 ms | 0.7× |
| v3 hybrid + corridor walk (final) | 31.9–32.1 ms | 1.2–1.4× |

Synthetic perfect mazes (8 × 119×119, answers 820–3,460): bit-parallel only
63.4 ms/run; final hybrid 21.0 ms/run ≈ flat baseline 20.9 ms/run.

Whole-process wall time (Python startup included, cap 750 ms per case):
`ex1-brief` 28.5 ms, `ex2-edges` 28.8 ms, `p1-practice` 39.3 ms (best of 5).

The hybrid trades ~1 ms on the mixed practice test for a ~9× improvement
on corridor mazes, which is where a pure bit-parallel entry risks the
0.75 s cap on the graders. Mask-building variants were measured
(per-row translate 52 µs per 120×120 maze beat joined-translate 57 µs and
per-row int shift-or 135 µs); the fastest is used.
