# Shortest Path Blitz

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/jibulbulish/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/jibulbulish/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Fastest exact single-source shortest path solver for the
[Shortest Path Blitz](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
bounty on make.fun. Python 3.13, standard library only, no network.

## Task

Given a directed graph with non-negative integer edge weights (up to
10^12, parallel edges and self-loops allowed) and a list of queries,
answer the exact minimum total weight from `s` to `t` for every query,
or `-1` when `t` is unreachable. `s == t` answers `0`. Path totals can
exceed 2^53 (~10^16), so all arithmetic is exact integer — never floats.

## I/O contract

The entry reads one case from `/input/<id>.in` (the only file in
`/input`) and writes its answers to `/output/<id>.out`. Standard input
and standard output are not used in grading. Input format: line 1
`N M Q`, then `M` lines `u v w`, then `Q` lines `s t`. Output: `Q`
lines, one exact integer per query, in input order.

## Approach (`main.py`)

One Dijkstra run per **distinct query source**, never one per query:

- Queries are grouped by source; duplicate `(s, t)` pairs are solved
  once and copied to every duplicate position (the hidden repeated-pairs
  test has 50,000 queries over only 25 pairs).
- `s == t` queries are answered `0` without any search.
- Each run stops as soon as every target asked from that source is
  settled, so work is bounded by the test's reach, not by `N * sources`.
- Distances live in a fresh `[INF] * N` list per source (a C-level list
  repeat) with `INF = 2**62`, safely above any possible path total
  (`N * 10**12 <= 2.5 * 10**16`). Targets are marked in a bytearray so
  the hot-loop membership test is a single byte load.

Two engines, chosen by the largest edge weight:

- **General case:** binary-heap Dijkstra (`heapq`) with single-int heap
  keys, `key = dist * N + node`. Because `node < N`, `divmod(key, N)`
  recovers `(dist, node)` exactly, and ordering by key is the same as
  ordering by `(dist, node)` — while skipping the per-push tuple
  allocation (~15% faster than tuples on the practice test).
- **Small integer weights (max edge weight ≤ 2):** Dial's algorithm with
  a circular bucket queue of width `max_w + 1`. Every distance in the
  queue lies within `max_w` of the distance being extracted, so buckets
  indexed by `distance mod (max_w + 1)` are exact, and the bucket
  pointer advances at most `max_w * (N - 1)`. ~23% faster than heapq on
  a synthetic `{0, 1, 2}`-weight graph — the hidden "many ties" test
  (weights 0, 1, 2, ~11.8k of them 0). A settled bytearray guards
  against duplicate bucket entries left by decrease-key.

Fast paths and parsing:

- `M == 0` (no edges at all): every answer is `0` if `s == t` else
  `-1`; no adjacency list and no search is built.
- The whole input is read as bytes, split once, and converted with
  `list(map(int, ...))` — the C-level fast path — then consumed by
  index. No per-line Python parsing, no stdin/stdout.

## Verification

- All 4 public examples (`ex1-brief`, `ex2-edges`, `ex3-single`,
  `p1-practice`) reproduce the reference outputs byte-for-byte.
- 604 randomized differential cases against an independent naive
  per-query Dijkstra reference: 0 failures. The random graphs cover
  parallel edges, self-loops, zero weights, zero-weight cycles,
  unreachable nodes, `s == t`, repeated pairs, weights above 2^53
  (up to `2 * 10^13` per edge, path totals past `10^16`), and `M == 0`.

## Benchmarks (local Python 3.12.3, per-process median incl. startup)

| Case | N / M / Q | Time |
| --- | --- | --- |
| p1-practice (shipped) | 13,003 / 27,207 / 10,000 | ~0.12 s |
| long chain, huge weights | 20,000 / 20,029 / 10,001 | ~0.09 s |
| wide fan-out hub | 21,003 / 36,002 / 10,001 | ~0.14 s |
| many sources (291) | 17,474 / 27,016 / 1,054 | ~0.07 s |
| repeated pairs | 7,500 / 17,500 / 50,000 | ~0.18 s |
| no edges | 1,000 / 0 / 603 | ~0.03 s |
| many ties, weights 0/1/2 | 12,345 / 54,420 / 10,000 | ~0.13 s |
| road grid | 12,000 / 30,616 / 10,000 | ~0.10 s |

For comparison, a plain reference-style implementation (heapq Dijkstra
per source, no dedupe, no Dial's, no `M == 0` path) took 0.867 s on the
practice test on the same machine — about 6–7x slower than this entry
(0.12–0.14 s). All cases sit far inside the bounty time caps (1.65 s
heavy tests, 1.2 s edge graphs, 0.6 s no-edges).

## Local run

```sh
python3 main.py /path/to/input-dir /path/to/output-dir
```

With no arguments the entry uses the grading paths `/input` and
`/output`.

## License

MIT — see [LICENSE](LICENSE).
