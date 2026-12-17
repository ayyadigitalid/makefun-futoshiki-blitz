import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

OFFICIAL_INPUT = """1
4 6
0 0 0 0
3 0 0 0
4 0 0 0
0 0 0 0
0 0 0 1
0 1 0 2
0 2 0 3
1 2 1 3
2 3 2 2
3 1 3 0
"""

OFFICIAL_EXPECTED = [
    [1, 2, 3, 4],
    [3, 4, 1, 2],
    [4, 3, 2, 1],
    [2, 1, 4, 3],
]

SOLVED_4X4_GRID = [
    [2, 4, 1, 3],
    [1, 3, 2, 4],
    [4, 1, 3, 2],
    [3, 2, 4, 1],
]

PUZZLE_5X5_SOL = [
    [1, 2, 3, 4, 5],
    [2, 3, 4, 5, 1],
    [3, 4, 5, 1, 2],
    [4, 5, 1, 2, 3],
    [5, 1, 2, 3, 4],
]

PUZZLE_5X5_GRID = [
    [0, 0, 0, 0, 0],
    [0, 0, 0, 0, 1],
    [0, 0, 0, 0, 0],
    [0, 0, 1, 0, 0],
    [0, 0, 0, 0, 0],
]

PUZZLE_5X5_INEQS = [
    (0, 0, 0, 1),
    (0, 1, 0, 2),
    (0, 2, 0, 3),
    (0, 3, 0, 4),
    (0, 0, 1, 0),
    (1, 0, 2, 0),
    (2, 0, 3, 0),
    (3, 0, 4, 0),
    (1, 1, 1, 2),
    (1, 2, 1, 3),
    (1, 4, 1, 3),
    (2, 0, 2, 1),
    (2, 1, 2, 2),
    (2, 3, 2, 4),
    (3, 2, 3, 3),
    (3, 3, 3, 4),
    (4, 1, 4, 2),
    (4, 2, 4, 3),
    (4, 3, 4, 4),
]


def format_puzzle_body(
    n: int, grid: list[list[int]], ineqs: list[tuple[int, int, int, int]]
) -> str:
    lines = [f"{n} {len(ineqs)}"]
    for row in grid:
        lines.append(" ".join(str(x) for x in row))
    for r1, c1, r2, c2 in ineqs:
        lines.append(f"{r1} {c1} {r2} {c2}")
    return "\n".join(lines)


def format_grids_expected(grids: list[list[list[int]]]) -> str:
    lines: list[str] = []
    for grid in grids:
        for row in grid:
            lines.append(" ".join(str(x) for x in row))
    return "\n".join(lines)


def parse_grid_output(stdout: str, n: int) -> list[list[int]]:
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip() != ""]
    assert len(lines) == n, f"Expected {n} lines, got {len(lines)}: {stdout!r}"
    # Ensure no blank lines anywhere in output
    raw_lines = stdout.rstrip("\n").split("\n")
    assert len(raw_lines) == n, f"Unexpected blank lines in output: {stdout!r}"
    grid: list[list[int]] = []
    for ln in raw_lines:
        vals = [int(x) for x in ln.split()]
        assert len(vals) == n, f"Expected {n} ints per row, got {vals}"
        grid.append(vals)
    return grid


def validate_futoshiki_solution(
    n: int,
    givens: list[list[int]],
    ineqs: list[tuple[int, int, int, int]],
    sol: list[list[int]],
) -> None:
    expected_set = set(range(1, n + 1))
    for r in range(n):
        assert set(sol[r]) == expected_set, f"Row {r} invalid: {sol[r]}"
    for c in range(n):
        col = [sol[r][c] for r in range(n)]
        assert set(col) == expected_set, f"Col {c} invalid: {col}"
    for r in range(n):
        for c in range(n):
            if givens[r][c] != 0:
                assert (
                    sol[r][c] == givens[r][c]
                ), f"Given mismatch at ({r},{c}): {sol[r][c]} != {givens[r][c]}"
    for r1, c1, r2, c2 in ineqs:
        assert (
            sol[r1][c1] < sol[r2][c2]
        ), f"Constraint ({r1},{c1}) < ({r2},{c2}) violated: {sol[r1][c1]} vs {sol[r2][c2]}"


def generate_8x8_puzzle(
    seed: int = 20261217, num_givens: int = 6, num_ineqs: int = 38
) -> tuple[list[list[int]], list[tuple[int, int, int, int]]]:
    rng = random.Random(seed)
    n = 8
    rows = list(range(n))
    cols = list(range(n))
    vals = list(range(1, n + 1))
    rng.shuffle(rows)
    rng.shuffle(cols)
    rng.shuffle(vals)
    sol = [[vals[(rows[r] + cols[c]) % n] for c in range(n)] for r in range(n)]

    all_cells = [(r, c) for r in range(n) for c in range(n)]
    rng.shuffle(all_cells)
    given_cells = set(all_cells[:num_givens])
    grid = [
        [sol[r][c] if (r, c) in given_cells else 0 for c in range(n)]
        for r in range(n)
    ]

    adj_pairs: list[tuple[int, int, int, int]] = []
    for r in range(n):
        for c in range(n):
            if c + 1 < n:
                if sol[r][c] < sol[r][c + 1]:
                    adj_pairs.append((r, c, r, c + 1))
                else:
                    adj_pairs.append((r, c + 1, r, c))
            if r + 1 < n:
                if sol[r][c] < sol[r + 1][c]:
                    adj_pairs.append((r, c, r + 1, c))
                else:
                    adj_pairs.append((r + 1, c, r, c))
    rng.shuffle(adj_pairs)
    ineqs = adj_pairs[:num_ineqs]
    return grid, ineqs


def run_solver(cmd: list[str], stdin_text: str) -> tuple[str, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        input=stdin_text,
        text=True,
        capture_output=True,
        cwd=ROOT,
        timeout=30,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command {cmd} failed with code {proc.returncode}:\n{proc.stderr}"
        )
    return proc.stdout, elapsed_ms


def run_suite_for_target(name: str, cmd: list[str]) -> tuple[int, int, list[tuple[str, float]]]:
    passed = 0
    total = 5
    timings: list[tuple[str, float]] = []

    # 1. Official sample
    out, ms = run_solver(cmd, OFFICIAL_INPUT)
    assert out.strip() == format_grids_expected([OFFICIAL_EXPECTED]), (
        f"[{name}] Official sample mismatch:\n{out}"
    )
    passed += 1
    timings.append(("official_4x4", ms))

    # 2. Solved 4x4 with no constraints
    solved_4x4_in = "1\n" + format_puzzle_body(4, SOLVED_4X4_GRID, []) + "\n"
    out, ms = run_solver(cmd, solved_4x4_in)
    assert out.strip() == format_grids_expected([SOLVED_4X4_GRID]), (
        f"[{name}] Solved 4x4 mismatch:\n{out}"
    )
    passed += 1
    timings.append(("solved_4x4", ms))

    # 3. Constructed 5x5 unique puzzle
    p5_in = "1\n" + format_puzzle_body(5, PUZZLE_5X5_GRID, PUZZLE_5X5_INEQS) + "\n"
    out, ms = run_solver(cmd, p5_in)
    assert out.strip() == format_grids_expected([PUZZLE_5X5_SOL]), (
        f"[{name}] 5x5 unique mismatch:\n{out}"
    )
    passed += 1
    timings.append(("unique_5x5", ms))

    # 4. Batch of T=3 puzzles
    batch_in = "\n".join(
        [
            "3",
            OFFICIAL_INPUT.split("\n", 1)[1].strip(),
            format_puzzle_body(4, SOLVED_4X4_GRID, []),
            format_puzzle_body(5, PUZZLE_5X5_GRID, PUZZLE_5X5_INEQS),
        ]
    ) + "\n"
    batch_expected = format_grids_expected(
        [OFFICIAL_EXPECTED, SOLVED_4X4_GRID, PUZZLE_5X5_SOL]
    )
    out, ms = run_solver(cmd, batch_in)
    assert out.rstrip("\n") == batch_expected, (
        f"[{name}] Batch T=3 mismatch:\n{out}\nExpected:\n{batch_expected}"
    )
    passed += 1
    timings.append(("batch_T3", ms))

    # 5. Generated hard-ish 8x8 with many blanks and constraints, timed
    g8, ineq8 = generate_8x8_puzzle(seed=20261217, num_givens=6, num_ineqs=38)
    p8_in = "1\n" + format_puzzle_body(8, g8, ineq8) + "\n"
    out, ms = run_solver(cmd, p8_in)
    sol8 = parse_grid_output(out, 8)
    validate_futoshiki_solution(8, g8, ineq8, sol8)
    passed += 1
    timings.append(("hard_8x8", ms))

    return passed, total, timings


def main() -> int:
    targets: list[tuple[str, list[str]]] = [
        ("main.py", [sys.executable, str(ROOT / "main.py")]),
    ]
    node_bin = shutil.which("node")
    if node_bin is not None:
        targets.append(("main.ts", [node_bin, str(ROOT / "main.ts")]))
    else:
        print("NOTE: node not found; skipping main.ts tests.")

    all_passed = 0
    all_total = 0
    failures = 0

    for name, cmd in targets:
        try:
            passed, total, timings = run_suite_for_target(name, cmd)
            all_passed += passed
            all_total += total
            timing_str = ", ".join(f"{label}={ms:.2f}ms" for label, ms in timings)
            print(f"PASS {name}: {passed}/{total} ({timing_str})")
        except Exception as exc:
            failures += 1
            print(f"FAIL {name}: {exc}", file=sys.stderr)

    print(f"TOTAL: {all_passed}/{all_total} passed")
    return 1 if failures > 0 or all_passed != all_total else 0


if __name__ == "__main__":
    sys.exit(main())
