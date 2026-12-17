import * as fs from "node:fs";
import * as path from "node:path";

// Precomputed 8-bit bitmask lookup tables (N <= 8 => masks fit in 0..255).
const POPCOUNT = new Uint8Array(256);
const BIT_VAL = new Uint8Array(256);
const LOW_BIT = new Uint8Array(256);
const HIGH_BIT = new Uint8Array(256);
const LT_MASK = new Uint8Array(256);
const GT_MASK = new Uint8Array(256);

for (let i = 1; i < 256; i++) {
  let c = 0;
  let tmp = i;
  while (tmp) {
    tmp &= tmp - 1;
    c++;
  }
  POPCOUNT[i] = c;

  let lb = 0;
  while (((i >> lb) & 1) === 0) lb++;
  LOW_BIT[i] = lb;

  let hb = 7;
  while (((i >> hb) & 1) === 0) hb--;
  HIGH_BIT[i] = hb;

  if ((i & (i - 1)) === 0) {
    BIT_VAL[i] = lb + 1;
  }

  LT_MASK[i] = (1 << hb) - 1;
  GT_MASK[i] = 255 & ~((1 << (lb + 1)) - 1);
}

interface Geometry {
  lines: Int32Array[];
  peers: Int32Array[];
}

function buildGeometry(n: number): Geometry {
  const size = n * n;
  const rows: Int32Array[] = [];
  const cols: Int32Array[] = [];
  for (let r = 0; r < n; r++) {
    const row = new Int32Array(n);
    for (let c = 0; c < n; c++) row[c] = r * n + c;
    rows.push(row);
  }
  for (let c = 0; c < n; c++) {
    const col = new Int32Array(n);
    for (let r = 0; r < n; r++) col[r] = r * n + c;
    cols.push(col);
  }
  const lines = rows.concat(cols);
  const peers: Int32Array[] = [];
  for (let idx = 0; idx < size; idx++) {
    const r = (idx / n) | 0;
    const c = idx % n;
    const p = new Int32Array(2 * (n - 1));
    let k = 0;
    for (let i = 0; i < n; i++) {
      const rc = rows[r][i];
      if (rc !== idx) p[k++] = rc;
    }
    for (let i = 0; i < n; i++) {
      const cc = cols[c][i];
      if (cc !== idx) p[k++] = cc;
    }
    peers.push(p);
  }
  return { lines, peers };
}

const GEOM: Geometry[] = [];
for (let n = 4; n <= 8; n++) {
  GEOM[n] = buildGeometry(n);
}

function solvePuzzle(
  n: number,
  grid: Int32Array,
  ltU: Int32Array,
  ltV: Int32Array,
  kCount: number
): Uint8Array {
  const size = n * n;
  const fullMask = (1 << n) - 1;
  const { lines, peers } = GEOM[n];

  const ltLists: number[][] = Array.from({ length: size }, () => []);
  const gtLists: number[][] = Array.from({ length: size }, () => []);
  const seen = new Set<number>();
  for (let i = 0; i < kCount; i++) {
    const u = ltU[i];
    const v = ltV[i];
    const key = u * size + v;
    if (!seen.has(key)) {
      seen.add(key);
      ltLists[u].push(v);
      gtLists[v].push(u);
    }
  }

  const ltAdj = ltLists.map((arr) => Int32Array.from(arr));
  const gtAdj = gtLists.map((arr) => Int32Array.from(arr));
  const hasIneq = new Uint8Array(size);
  const deg = new Int32Array(size);
  for (let i = 0; i < size; i++) {
    const d = ltAdj[i].length + gtAdj[i].length;
    deg[i] = d;
    if (d > 0) hasIneq[i] = 1;
  }

  const dom = new Uint8Array(size);
  dom.fill(fullMask);
  const seed: number[] = [];
  for (let i = 0; i < size; i++) {
    const val = grid[i];
    if (val !== 0) {
      dom[i] = 1 << (val - 1);
      seed.push(i);
    } else if (hasIneq[i] !== 0) {
      seed.push(i);
    }
  }

  function propagate(
    dArr: Uint8Array,
    elim: Uint8Array,
    elimCount: number,
    q: number[]
  ): number {
    const inq = new Uint8Array(size);
    for (let i = 0; i < q.length; i++) inq[q[i]] = 1;
    let qi = 0;

    while (true) {
      while (qi < q.length) {
        const u = q[qi++];
        inq[u] = 0;
        const d = dArr[u];
        if (d === 0) return -1;

        if ((d & (d - 1)) === 0 && elim[u] === 0) {
          elim[u] = 1;
          elimCount++;
          const invD = fullMask ^ d;
          const pu = peers[u];
          for (let i = 0; i < pu.length; i++) {
            const v = pu[i];
            const dv = dArr[v];
            if ((dv & d) !== 0) {
              const nd = dv & invD;
              if (nd === 0) return -1;
              dArr[v] = nd;
              if (((nd & (nd - 1)) === 0 || hasIneq[v] !== 0) && inq[v] === 0) {
                inq[v] = 1;
                q.push(v);
              }
            }
          }
        }

        if (hasIneq[u] !== 0) {
          const gm = GT_MASK[d];
          const ltu = ltAdj[u];
          for (let i = 0; i < ltu.length; i++) {
            const v = ltu[i];
            const dv = dArr[v];
            const nd = dv & gm;
            if (nd !== dv) {
              if (nd === 0) return -1;
              dArr[v] = nd;
              if (((nd & (nd - 1)) === 0 || hasIneq[v] !== 0) && inq[v] === 0) {
                inq[v] = 1;
                q.push(v);
              }
            }
          }

          const lm = LT_MASK[d];
          const gtu = gtAdj[u];
          for (let i = 0; i < gtu.length; i++) {
            const v = gtu[i];
            const dv = dArr[v];
            const nd = dv & lm;
            if (nd !== dv) {
              if (nd === 0) return -1;
              dArr[v] = nd;
              if (((nd & (nd - 1)) === 0 || hasIneq[v] !== 0) && inq[v] === 0) {
                inq[v] = 1;
                q.push(v);
              }
            }
          }
        }
      }

      let added = false;
      for (let li = 0; li < lines.length; li++) {
        const line = lines[li];
        let once = 0;
        let twice = 0;
        let fixedVals = 0;
        for (let i = 0; i < n; i++) {
          const d = dArr[line[i]];
          twice |= once & d;
          once |= d;
          if ((d & (d - 1)) === 0) fixedVals |= d;
        }
        if (once !== fullMask) return -1;
        const uniques = once & ~twice & ~fixedVals;
        if (uniques !== 0) {
          for (let i = 0; i < n; i++) {
            const idx = line[i];
            const m = dArr[idx] & uniques;
            if (m !== 0) {
              if ((m & (m - 1)) !== 0) return -1;
              dArr[idx] = m;
              if (inq[idx] === 0) {
                inq[idx] = 1;
                q.push(idx);
              }
              added = true;
            }
          }
        }
      }

      if (!added) return elimCount;
    }
  }

  function dfs(
    dArr: Uint8Array,
    elim: Uint8Array,
    elimCount: number
  ): Uint8Array | null {
    if (elimCount === size) return dArr;

    let best = -1;
    let bestScore = 4096;
    for (let u = 0; u < size; u++) {
      if (elim[u] !== 0) continue;
      const c = POPCOUNT[dArr[u]];
      const score = (c << 8) - deg[u];
      if (score < bestScore) {
        bestScore = score;
        best = u;
        if (c === 2 && deg[u] >= 2) break;
      }
    }

    let cand = dArr[best];
    while (cand !== 0) {
      const bit = cand & -cand;
      cand ^= bit;
      const nd = dArr.slice();
      nd[best] = bit;
      const ne = elim.slice();
      const newCount = propagate(nd, ne, elimCount, [best]);
      if (newCount !== -1) {
        const res = dfs(nd, ne, newCount);
        if (res !== null) return res;
      }
    }
    return null;
  }

  const elim = new Uint8Array(size);
  const initCount = propagate(dom, elim, 0, seed);
  if (initCount === -1) {
    throw new Error("Unsolvable puzzle");
  }
  const solved = dfs(dom, elim, initCount);
  if (solved === null) {
    throw new Error("No solution found");
  }
  const out = new Uint8Array(size);
  for (let i = 0; i < size; i++) {
    out[i] = BIT_VAL[solved[i]];
  }
  return out;
}

function solveBuffer(buf: Uint8Array): string {
  const len = buf.length;
  let pos = 0;

  function nextInt(): number {
    while (pos < len && buf[pos] <= 32) pos++;
    if (pos >= len) return -1;
    let val = 0;
    while (pos < len && buf[pos] > 32) {
      val = val * 10 + (buf[pos] - 48);
      pos++;
    }
    return val;
  }

  const t = nextInt();
  if (t < 0) return "";
  const outLines: string[] = [];

  for (let p = 0; p < t; p++) {
    const n = nextInt();
    const k = nextInt();
    const size = n * n;
    const grid = new Int32Array(size);
    for (let i = 0; i < size; i++) {
      grid[i] = nextInt();
    }
    const ltU = new Int32Array(k);
    const ltV = new Int32Array(k);
    for (let i = 0; i < k; i++) {
      const r1 = nextInt();
      const c1 = nextInt();
      const r2 = nextInt();
      const c2 = nextInt();
      ltU[i] = r1 * n + c1;
      ltV[i] = r2 * n + c2;
    }

    const sol = solvePuzzle(n, grid, ltU, ltV, k);
    for (let r = 0; r < n; r++) {
      const rowStr: number[] = [];
      const base = r * n;
      for (let c = 0; c < n; c++) {
        rowStr.push(sol[base + c]);
      }
      outLines.push(rowStr.join(" "));
    }
  }

  return outLines.join("\n") + "\n";
}

function main(): void {
  const inputDir = "/input";
  const outputDir = "/output";
  if (fs.existsSync(inputDir) && fs.statSync(inputDir).isDirectory()) {
    fs.mkdirSync(outputDir, { recursive: true });
    const entries = fs.readdirSync(inputDir).sort();
    for (const name of entries) {
      if (!name.endsWith(".in")) continue;
      const inPath = path.join(inputDir, name);
      if (!fs.statSync(inPath).isFile()) continue;
      const stem = name.slice(0, -3);
      const outPath = path.join(outputDir, `${stem}.out`);
      const data = fs.readFileSync(inPath);
      fs.writeFileSync(outPath, solveBuffer(data), "utf8");
    }
  } else {
    const data = fs.readFileSync(0);
    const result = solveBuffer(data);
    if (result.length > 0) {
      process.stdout.write(result);
    }
  }
}

main();
