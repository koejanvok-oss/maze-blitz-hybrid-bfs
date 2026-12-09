"""Fuzz correctness: compare main.solve_batch against a naive deque BFS.

Run: python3 fuzz_test.py [seed] [count]
"""
import random
import sys
from collections import deque

sys.path.insert(0, ".")
from main import solve_batch


def reference(mazes):
    answers = []
    for grid in mazes:
        r = len(grid)
        c = len(grid[0])
        s = e = None
        for i in range(r):
            for j in range(c):
                if grid[i][j] == "S":
                    s = (i, j)
                elif grid[i][j] == "E":
                    e = (i, j)
        dist = {s: 0}
        q = deque([s])
        found = -1
        while q:
            x, y = q.popleft()
            d = dist[(x, y)]
            if (x, y) == e:
                found = d
                break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < r and 0 <= ny < c and grid[nx][ny] != "#" and (nx, ny) not in dist:
                    dist[(nx, ny)] = d + 1
                    q.append((nx, ny))
        answers.append(found)
    return answers


def make_maze(rng, r, c, density):
    cells = [["#" if rng.random() < density else "." for _ in range(c)] for _ in range(r)]
    spots = [(i, j) for i in range(r) for j in range(c)]
    s, e = rng.sample(spots, 2)
    cells[s[0]][s[1]] = "S"
    cells[e[0]][e[1]] = "E"
    return ["".join(row) for row in cells]


def boxed_maze(rng, r, c):
    # S walled into a corner pocket; E somewhere open.
    cells = [["." for _ in range(c)] for _ in range(r)]
    cells[0][0] = "S"
    cells[0][1] = "#"
    cells[1][0] = "#"
    cells[r - 1][c - 1] = "E"
    return ["".join(row) for row in cells]


def serpentine(rng, r, c):
    # Horizontal corridors joined at alternating ends; long answers.
    cells = [["#" for _ in range(c)] for _ in range(r)]
    open_rows = list(range(0, r, 2))
    for i in open_rows:
        for j in range(c):
            cells[i][j] = "."
    for k, i in enumerate(open_rows[:-1]):
        j = c - 1 if k % 2 == 0 else 0
        cells[i + 1][j] = "."
    cells[0][0] = "S"
    last = open_rows[-1]
    cells[last][c - 1 if (len(open_rows) - 1) % 2 == 0 else 0] = "E"
    return ["".join(row) for row in cells]


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 20261209
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    rng = random.Random(seed)
    mazes = []
    for _ in range(count):
        kind = rng.random()
        if kind < 0.55:
            r = rng.randint(2, 120)
            c = rng.randint(2, 120)
            mazes.append(make_maze(rng, r, c, rng.uniform(0.0, 0.45)))
        elif kind < 0.65:
            mazes.append(make_maze(rng, 2, 120, rng.uniform(0.0, 0.3)))
        elif kind < 0.75:
            mazes.append(make_maze(rng, 120, 2, rng.uniform(0.0, 0.3)))
        elif kind < 0.82:
            mazes.append(boxed_maze(rng, rng.randint(2, 40), rng.randint(2, 40)))
        elif kind < 0.90:
            mazes.append(serpentine(rng, rng.randint(5, 119) | 1, rng.randint(5, 120)))
        else:
            mazes.append(make_maze(rng, rng.randint(2, 8), rng.randint(2, 8), rng.uniform(0.0, 0.45)))
    # Deterministic edge cases on top.
    mazes += [
        ["SE", ".."],
        ["S#", "#E"],
        ["S.", ".E"],
        ["ES"],
        ["S", "E"],
        ["S#E", "###", "..."],
        ["S" + "." * 118 + "E", "#" * 120],
        ["S#"] + [".#"] * 118 + ["E#"],
    ]

    expected = reference(mazes)
    lines = [str(len(mazes))]
    for grid in mazes:
        lines.append(f"{len(grid)} {len(grid[0])}")
        lines.extend(grid)
    data = ("\n".join(lines) + "\n").encode()
    got = [int(x) for x in solve_batch(data).split()]
    assert len(got) == len(expected), (len(got), len(expected))
    bad = [(i, expected[i], got[i]) for i in range(len(expected)) if got[i] != expected[i]]
    if bad:
        for i, exp, g in bad[:5]:
            print(f"MISMATCH maze {i}: expected {exp}, got {g}")
            print("\n".join(mazes[i]))
        sys.exit(1)
    print(f"FUZZ OK: {len(mazes)} mazes, seed={seed}, all match reference BFS")
    print(f"  reachable: {sum(1 for a in expected if a >= 0)}, unreachable: {sum(1 for a in expected if a < 0)}, max answer: {max(expected)}")


if __name__ == "__main__":
    main()
