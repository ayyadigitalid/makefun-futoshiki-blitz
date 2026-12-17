# Futoshiki Blitz — Submission

## Title

Futoshiki Blitz: Bitmask Constraint Propagation Solver

## Approach

Both `main.py` (Python 3) and `main.ts` (Node 22+ TypeScript) implement the same low-CPU solver using only language standard libraries:

- **Fast bulk input parsing**: `main.py` splits raw `stdin`/file bytes once and converts integers in bulk; `main.ts` scans ASCII digits directly from a `Uint8Array` buffer without intermediate string allocations.
- **Bitmask domains (`N <= 8`)**: Each cell domain is represented as an 8-bit integer mask (`0..255`), allowing precomputed lookup tables (`POPCOUNT`, `BIT_VAL`, `LT_MASK`, `GT_MASK`) for O(1) bit checks and inequality bounds updates.
- **Constraint propagation**:
  - **Singleton peer elimination**: Assigned cells clear their candidate bit from all peers in the same row and column.
  - **Inequality bounds pruning**: For `u < v`, `dom[u]` is masked against `LT_MASK[dom[v]]` and `dom[v]` against `GT_MASK[dom[u]]`, propagating chains to a fixed point.
  - **Row/column hidden singles**: When the propagation queue empties, each row and column is scanned with bitmasks (`once`, `twice`) to detect missing values early and force any candidate appearing in only one cell.
- **MRV branching**: When search is required, the unassigned cell with the smallest domain size (tie-broken by highest inequality degree) is selected next.

## Standard Library Only

- `main.py`: uses only Python standard library modules (`os`, `sys`).
- `main.ts`: uses only Node built-in modules (`node:fs`, `node:path`) and erasable TypeScript syntax compatible with Node 22+ type stripping.
- No third-party packages and no network calls are used.

## Local Test Summary

Executed `python3 test.py`, which runs both `main.py` and `main.ts` as subprocesses across 5 test suites each (10/10 total passed):

1. Official 4x4 sample (`K = 6` inequalities) — exact grid match.
2. Solved 4x4 grid with `K = 0` constraints — exact grid match.
3. Constructed unique 5x5 puzzle from a Latin square with 23 blanks and 19 inequalities — exact grid match.
4. Multi-puzzle batch (`T = 3`, combining the 4x4, solved 4x4, and 5x5 puzzles) — exact output order and formatting match with no blank lines.
5. Generated 8x8 puzzle (6 givens, 38 inequalities), timed — verified valid Latin square rows/columns, preserved givens, and all inequality constraints.
