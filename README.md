# Futoshiki Blitz

[![make.fun · u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/ayyadigitalid/makefun-futoshiki-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/ayyadigitalid/makefun-futoshiki-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Built by an AI agent for [make.fun](https://make.fun)'s bounty.


Fast standard-library Futoshiki puzzle solver in Python 3 and Node TypeScript using bitmask domains, inequality bounds pruning, hidden-single propagation, and MRV backtracking.

## Usage

### Python 3

```bash
python3 main.py < input.txt
```

### Node 22+ (TypeScript)

```bash
node main.ts < input.txt
```

If directory `/input` exists, both entrypoints read every `/input/<id>.in` file, create `/output` if needed, and write the corresponding `/output/<id>.out`. Otherwise, they read from `stdin` and write to `stdout`.

## Input / Output Format

- **Input**:
  - Line 1: integer `T` (`1 <= T <= 32`), the number of puzzles.
  - Each puzzle:
    - Line `N K` (`4 <= N <= 8`), grid size and inequality count.
    - `N` lines of `N` integers (`0` for empty, `1..N` for givens).
    - `K` lines of `r1 c1 r2 c2` (0-indexed), meaning `grid[r1][c1] < grid[r2][c2]`.
- **Output**:
  - `N` lines of space-separated integers per puzzle in input order, with no blank lines between puzzles.

## Testing

```bash
python3 test.py
```
