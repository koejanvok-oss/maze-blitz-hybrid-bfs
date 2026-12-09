# 64-Maze Blitz — Fastest Python Solver

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/koejanvok-oss/maze-blitz-hybrid-bfs/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/koejanvok-oss/maze-blitz-hybrid-bfs/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty "64-Maze Blitz: Fastest Python Solver Wins":
for each maze in a batch, find the fewest 4-directional steps from `S` to
`E`, or `-1` if `E` cannot be reached.

## How it works

`main.py` (Python 3.13, standard library only) reads the batch from the
only `.in` file in `/input` and writes answers to `/output/<id>.out`.
Each maze is solved with a hybrid bidirectional BFS:

- **Bit-parallel BFS** over Python big ints (one bit per cell, guard column
  per row) for open and branching mazes — one layer is a handful of
  C-speed shifts/ANDs, expanding whichever frontier is smaller.
- **Flat per-cell BFS with corridor fast-forward** for narrow-corridor
  mazes (serpentine, perfect), selected by a frontier-size probe.

See `STRATEGY.md` for the design rationale, correctness evidence, and
benchmarks. `fuzz_test.py` checks the solver against a naive reference BFS;
`bench.py` times it against a flat-list BFS baseline.

## Run

```sh
python3 main.py            # grading mode: /input/<id>.in -> /output/<id>.out
python3 main.py in.txt     # local mode: answers to stdout
python3 main.py in.txt out.txt
```

With no `/input` file present it falls back to reading stdin and writing
stdout (the listing's sample check).

## License

MIT — see `LICENSE`.
