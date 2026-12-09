# Strategy — entry 2 vs entry 1

Entry 1 (from its build report) is a hybrid: bit-parallel bidirectional
BFS over big ints, plus a corridor probe — if the smaller frontier stays
≤8 for 60 expansions on a maze ≥2,500 cells, it restarts that maze with
flat per-cell bidirectional BFS + corridor fast-forward. Its weaknesses:
probe-restart waste, and a single bitset engine carrying mazes whose
paths are long (bitset cost grows with layers × maze words, so corridor
mazes with answers in the thousands are its worst case).

Entry 2 chooses the engine **upfront**, from exact statistics computed
with a few big-int ops during parsing (open-cell count, horizontal /
vertical adjacency pairs, run count, vertical-overlap count, and for
large mazes the corridor fraction — share of open cells with exactly 2
neighbours, via parallel bit ops). No probe layers are spent and no
maze is ever restarted. Three engines:

1. **Segment Dijkstra** (pure corridors: corridor fraction ≥85%,
   overlaps and runs sparse). Vertices are run-endpoint cells: endpoints
   of vertical overlap intervals between consecutive rows, plus the S/E
   columns propagated vertically. Horizontal edges join consecutive
   vertices in one maximal open run (weight = column gap); vertical
   edges join same-column vertices in adjacent rows (weight 1). An
   optimal path's vertical crossings can be slid to such columns, so
   the graph preserves the true distance with ~100× fewer vertices than
   cells on serpentines. Runs are built with `bytes.split(b"#")`
   (C-speed), adjacency is precomputed once, Dijkstra exits when E pops.
2. **Flat bidirectional BFS** (large corridor-heavy mazes: corridor
   fraction ≥42% over 6,000 cells, or average degree <2.2). Visited
   cells are marked in place in a bytearray grid (open bytes are all
   >35, marks are 1/2), so each neighbour test is one byte lookup;
   layer counters replace per-cell distance lookups. The smaller
   frontier expands one full layer at a time.
3. **Bitset bidirectional BFS** (everything else: open grids, random
   walls, rooms, caves — short paths, wide frontiers). The open mask is
   built in one C-speed pass: guard-joined grid (`b"#".join(rows)`),
   one `bytes.translate`, one `int(..., 2)` parse. Each layer is four
   shifts + ORs masked by the unvisited set; the smaller frontier (by
   `bit_count`) expands, and the first layer touching the other side's
   visited set gives the answer. Tiny mazes (≤300 cells) go straight
   to the flat engine.

## Benchmarks (in-process, 5 runs each, median reported)

Suites: practice = kit `p1-practice` (40 mazes, ~212k cells);
serpentine = 12 synthetic 119×120 serpentines (answers ≈7,140);
perfect = 8 synthetic 119×119 perfect mazes (fixed seeds).

| suite      | entry 2 v1 | entry 2 final | entry 1 recorded | plain flat baseline (e1 report) |
|------------|-----------:|--------------:|-----------------:|--------------------------------:|
| practice   |     62.72  |          7.97 |       9.9–10.2   |                             ~46 |
| serpentine |     10.70  |         10.88 |      31.9–32.1   |                             ~40 |
| perfect    |     71.46  |         18.77 |             21.0 |                             ~21 |
| **aggregate** | **144.88** | **37.62** | **≈63.0** | **≈107** |

v1 routed too many mazes to an unoptimised segment engine and let the
bitset engine carry long-path mazes (perfect 71 ms). v2 precomputed
segment adjacency, added the bytearray-marking flat engine, and routed
by degree; v3 (final) routed by corridor fraction and simplified the
flat neighbour test to a single `v > 35` compare.

## Gate verdict

Gate: beat entry 1's aggregate by ≥10%.
Entry 1 aggregate ≈ 10.05 + 32.0 + 21.0 = 63.05 ms (midpoints of its
recorded ranges). Entry 2 final aggregate = 7.97 + 10.88 + 18.77 =
37.62 ms. Improvement = (63.05 − 37.62) / 63.05 ≈ **40.3% ≥ 10% —
gate PASSES** (40.1% even against entry 1's fastest recorded ends,
62.8 ms). Per-suite: practice −21%, serpentine −66%, perfect −11%.

## Correctness

- Kit examples ex1-brief, ex2-edges, p1-practice: byte-for-byte equal
  to `examples/reference/*.out`, in both staged `/input`→`/output` mode
  and stdin mode.
- Fuzz vs a naive deque-BFS reference: 604 mazes (random 2×2..120×120
  at densities 0..0.45, 2×120 / 120×2 corridors, serpentines, perfect
  mazes, boxed-S, diagonal-only E, adjacent S-E): 0 mismatches.
