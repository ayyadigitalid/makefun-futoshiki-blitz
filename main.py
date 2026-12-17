import os
import sys

# Precomputed 8-bit bitmask lookup tables (N <= 8 => masks fit in 0..255).
_POPCOUNT = tuple(i.bit_count() for i in range(256))
_BIT_VAL = tuple(
    (i.bit_length() if i and (i & (i - 1)) == 0 else 0) for i in range(256)
)
_LOW_BIT = tuple(((i & -i).bit_length() - 1) if i else 0 for i in range(256))
_HIGH_BIT = tuple((i.bit_length() - 1) if i else 0 for i in range(256))
_LT_MASK = tuple(((1 << _HIGH_BIT[i]) - 1) if i else 0 for i in range(256))
_GT_MASK = tuple((255 & ~((1 << (_LOW_BIT[i] + 1)) - 1)) if i else 0 for i in range(256))


def _build_geometry(n: int) -> tuple:
    """Precompute row/column lines and peer tuples for grid size n."""
    size = n * n
    rows = tuple(tuple(r * n + c for c in range(n)) for r in range(n))
    cols = tuple(tuple(r * n + c for r in range(n)) for c in range(n))
    lines = rows + cols
    peers = []
    for idx in range(size):
        r, c = divmod(idx, n)
        p = [x for x in rows[r] if x != idx]
        p.extend(x for x in cols[c] if x != idx)
        peers.append(tuple(p))
    return lines, tuple(peers)


_GEOM = {n: _build_geometry(n) for n in range(4, 9)}


def solve_puzzle(
    n: int, grid: list[int], lt_pairs: list[tuple[int, int]]
) -> list[int]:
    """Solve a single N x N Futoshiki puzzle and return the flat solved grid."""
    size = n * n
    full_mask = (1 << n) - 1
    all_cells_mask = (1 << size) - 1
    lines, peers = _GEOM[n]

    lt_adj: list[list[int]] = [[] for _ in range(size)]
    gt_adj: list[list[int]] = [[] for _ in range(size)]
    seen_edges: set[tuple[int, int]] = set()
    for u, v in lt_pairs:
        if (u, v) not in seen_edges:
            seen_edges.add((u, v))
            lt_adj[u].append(v)
            gt_adj[v].append(u)

    lt_t = tuple(tuple(x) for x in lt_adj)
    gt_t = tuple(tuple(x) for x in gt_adj)
    has_ineq = tuple(bool(lt_t[i] or gt_t[i]) for i in range(size))
    deg = tuple(len(lt_t[i]) + len(gt_t[i]) for i in range(size))

    dom = [full_mask] * size
    seed: list[int] = []
    for i in range(size):
        val = grid[i]
        if val:
            dom[i] = 1 << (val - 1)
            seed.append(i)
        elif has_ineq[i]:
            seed.append(i)

    popcount = _POPCOUNT
    lt_mask = _LT_MASK
    gt_mask = _GT_MASK

    def propagate(d_arr: list[int], elim: int, q: list[int]) -> int:
        inq = 0
        for idx in q:
            inq |= 1 << idx
        qi = 0

        while True:
            while qi < len(q):
                u = q[qi]
                qi += 1
                inq &= ~(1 << u)
                d = d_arr[u]
                if d == 0:
                    return -1

                if (d & (d - 1)) == 0 and not ((elim >> u) & 1):
                    elim |= 1 << u
                    inv_d = full_mask ^ d
                    for v in peers[u]:
                        dv = d_arr[v]
                        if dv & d:
                            nd = dv & inv_d
                            if nd == 0:
                                return -1
                            d_arr[v] = nd
                            if ((nd & (nd - 1)) == 0 or has_ineq[v]) and not (
                                (inq >> v) & 1
                            ):
                                inq |= 1 << v
                                q.append(v)

                if has_ineq[u]:
                    gm = gt_mask[d]
                    for v in lt_t[u]:
                        dv = d_arr[v]
                        nd = dv & gm
                        if nd != dv:
                            if nd == 0:
                                return -1
                            d_arr[v] = nd
                            if ((nd & (nd - 1)) == 0 or has_ineq[v]) and not (
                                (inq >> v) & 1
                            ):
                                inq |= 1 << v
                                q.append(v)

                    lm = lt_mask[d]
                    for v in gt_t[u]:
                        dv = d_arr[v]
                        nd = dv & lm
                        if nd != dv:
                            if nd == 0:
                                return -1
                            d_arr[v] = nd
                            if ((nd & (nd - 1)) == 0 or has_ineq[v]) and not (
                                (inq >> v) & 1
                            ):
                                inq |= 1 << v
                                q.append(v)

            added = False
            for line in lines:
                once = 0
                twice = 0
                fixed_vals = 0
                for idx in line:
                    d = d_arr[idx]
                    twice |= once & d
                    once |= d
                    if (d & (d - 1)) == 0:
                        fixed_vals |= d
                if once != full_mask:
                    return -1
                uniques = once & ~twice & ~fixed_vals
                if uniques:
                    for idx in line:
                        m = d_arr[idx] & uniques
                        if m:
                            if m & (m - 1):
                                return -1
                            d_arr[idx] = m
                            if not ((inq >> idx) & 1):
                                inq |= 1 << idx
                                q.append(idx)
                            added = True

            if not added:
                return elim

    def dfs(d_arr: list[int], elim: int) -> list[int] | None:
        if elim == all_cells_mask:
            return d_arr

        best = -1
        best_score = 4096
        for u in range(size):
            if (elim >> u) & 1:
                continue
            c = popcount[d_arr[u]]
            score = (c << 8) - deg[u]
            if score < best_score:
                best_score = score
                best = u
                if c == 2 and deg[u] >= 2:
                    break

        cand = d_arr[best]
        while cand:
            bit = cand & -cand
            cand ^= bit
            nd = d_arr.copy()
            nd[best] = bit
            new_elim = propagate(nd, elim, [best])
            if new_elim != -1:
                res = dfs(nd, new_elim)
                if res is not None:
                    return res
        return None

    init_elim = propagate(dom, 0, seed)
    if init_elim == -1:
        raise ValueError("Unsolvable puzzle")
    solved = dfs(dom, init_elim)
    if solved is None:
        raise ValueError("No solution found")
    bit_val = _BIT_VAL
    return [bit_val[m] for m in solved]


def solve_text(raw: bytes) -> str:
    """Parse all integers from raw bytes and return formatted solutions."""
    tokens = raw.split()
    if not tokens:
        return ""
    ints = [int(t) for t in tokens]
    t = ints[0]
    pos = 1
    out_lines: list[str] = []
    for _ in range(t):
        n = ints[pos]
        k = ints[pos + 1]
        pos += 2
        size = n * n
        grid = ints[pos : pos + size]
        pos += size
        lt_pairs: list[tuple[int, int]] = []
        for _ in range(k):
            r1 = ints[pos]
            c1 = ints[pos + 1]
            r2 = ints[pos + 2]
            c2 = ints[pos + 3]
            pos += 4
            lt_pairs.append((r1 * n + c1, r2 * n + c2))
        sol = solve_puzzle(n, grid, lt_pairs)
        for r in range(n):
            start = r * n
            out_lines.append(" ".join(str(sol[start + c]) for c in range(n)))
    return "\n".join(out_lines) + "\n"


def main() -> None:
    if os.path.isdir("/input"):
        os.makedirs("/output", exist_ok=True)
        for name in sorted(os.listdir("/input")):
            if not name.endswith(".in"):
                continue
            in_path = os.path.join("/input", name)
            if not os.path.isfile(in_path):
                continue
            stem = name[:-3]
            out_path = os.path.join("/output", f"{stem}.out")
            with open(in_path, "rb") as f:
                result = solve_text(f.read())
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(result)
    else:
        raw = sys.stdin.buffer.read()
        result = solve_text(raw)
        if result:
            sys.stdout.write(result)


if __name__ == "__main__":
    main()
