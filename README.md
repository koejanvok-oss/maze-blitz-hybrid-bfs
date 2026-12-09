# 64-Maze Blitz — Fastest Python Solver

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/koejanvok-oss/maze-blitz-hybrid-bfs/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/koejanvok-oss/maze-blitz-hybrid-bfs/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

A Python 3.13 (standard library only) solver for the make.fun bounty
"64-Maze Blitz: Fastest Python Solver Wins". For each maze in a batch it
prints the minimum number of 4-directional steps from `S` to `E`, or
`-1` if `E` is unreachable.

## How it works

The solver picks one of three engines per maze, upfront, from exact
statistics computed with a few big-int operations while parsing (open
cells, adjacency pairs, run and overlap counts, corridor fraction):

- **Segment Dijkstra** for pure corridor mazes (serpentines, spirals):
  Dijkstra over run-endpoint vertices instead of cells.
- **Flat bidirectional BFS** for large corridor-heavy mazes (perfect
  and braided mazes), with visited cells marked in place in a
  bytearray grid.
- **Bit-parallel bidirectional BFS** over Python big ints for open,
  random-wall, room and cave mazes, where paths are short and
  frontiers are wide.

See `STRATEGY.md` for the design rationale and benchmarks.

## How to run

Grading mode (files): the program reads the only `.in` file in
`/input` and writes answers to `/output/<id>.out`:

    python3 main.py

Local mode (stdin/stdout fallback when `/input` has no `.in` file):

    python3 main.py < sample.in

Input: first line `T`, then per maze a line `R C` followed by `R`
lines of `C` characters (`.` open, `#` wall, `S` start, `E` exit).
Output: `T` lines, one answer per maze.

## License

MIT — see `LICENSE`.
