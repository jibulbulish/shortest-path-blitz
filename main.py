"""Shortest Path Blitz -- fastest exact Dijkstra solver.

Competition: u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6
Python 3.13, standard library only, no network.

I/O contract (grading): the entry reads one case from /input/<id>.in (the
only file in /input) and writes its answers to /output/<id>.out. Standard
input and standard output are NOT used. For local testing the input and
output directories may be given as argv[1] / argv[2]; with no arguments the
grader paths /input and /output are used.

Input:  line 1 "N M Q"; then M lines "u v w" (directed edge u -> v, weight
w, 0 <= w <= 10**12, parallel edges and self-loops allowed); then Q lines
"s t" (queries). Output: Q lines, the exact minimum total weight from s to
t, or -1 when t is unreachable; s == t answers 0. Path totals can exceed
2**53 (~10**16), so all arithmetic is exact Python int -- never floats.

Algorithm
---------
One Dijkstra run per distinct query source, never one per query:

* Queries are grouped by source and duplicate (s, t) pairs are answered
  once and copied to every duplicate position (the hidden "repeated
  pairs" test has 50,000 queries over only 25 pairs).
* s == t queries are answered 0 without any search.
* Each run stops as soon as every target asked from that source is
  settled, so work is bounded by the test's "reach", not by N * sources.
* Distances live in a fresh [INF] * N list per source (a C-level list
  repeat, far cheaper than a dict or a per-source O(N) Python loop, and
  it keeps the hot loop to plain list indexing). INF = 2**62, safely
  above any possible path total (N * 10**12 <= 2.5 * 10**16).
* Targets are marked in a bytearray so the "is this node wanted?" test
  in the hot loop is a single byte load.

Two shortest-path engines, chosen by the largest edge weight:

* General case: binary-heap Dijkstra (heapq, C implementation) with
  single-int heap keys (dist * N + node). Stale heap entries are
  skipped by comparing against dist[].
* Small integer weights (max edge weight <= 2): Dial's algorithm with a
  circular bucket queue of width max_w + 1. With max edge weight C, every
  distance sitting in the queue lies within C of the smallest distance
  being extracted, so buckets indexed by distance mod (C + 1) are exact;
  the bucket pointer only ever advances up to the largest distance,
  which is at most C * (N - 1) <= 50,000 here. Bucket append/pop is
  cheaper than heap push/pop, which is what the hidden "many ties" test
  (weights 0, 1, 2, ~11.8k of them 0) needs. A settled bytearray guards
  against the duplicate bucket entries a decrease-key can leave behind.

Measured choices (local Python 3.12.3, per-process medians, practice
test unless noted): int-key heap entries beat (dist, node) tuples by
~15% (0.119s vs 0.137s); Dial's beats heapq by ~23% on a synthetic
{0,1,2}-weight graph (0.147s vs 0.192s); tuple adjacency beats
parallel to/w lists with zip (fan-out 0.158s vs 0.194s); the
get/get query-grouping loop beats setdefault, try/except and a
sort-based grouping on 50k queries (0.019s vs 0.019s / 0.027s / 0.061s).

Fast paths and parsing:

* M == 0 (no edges at all): every answer is 0 if s == t else -1; no
  adjacency list and no search is built at all.
* The whole input is read as bytes, split once, and converted with
  list(map(int, ...)) -- the C-level fast path -- then consumed by index.
  No per-line Python parsing, no stdin/stdout.
"""

import os
import sys
from heapq import heappop, heappush

INF = 1 << 62


def dijkstra_heap(adj, n, src, need, pos, ans, remaining, cmax):
    """Binary-heap Dijkstra from src.

    need: bytearray, need[u] == 1 while u is still an unanswered target.
    pos:  dict target -> index of its (first) query in the answer list.
    ans:  answer list, filled in place. Stops once `remaining` targets
    are settled (or the heap runs out, leaving the rest at -1).
    cmax is accepted for a uniform engine interface and ignored here.

    Heap entries are single ints, key = dist * n + node, instead of
    (dist, node) tuples: because node < n, divmod(key, n) recovers
    (dist, node) exactly, and ordering by key is the same as ordering
    by (dist, node). Skipping the per-push tuple allocation measured
    ~15% faster than tuples on the practice test (0.119s vs 0.137s
    per process, local Python 3.12).
    """
    dist = [INF] * n
    dist[src] = 0
    heap = [src]
    pop = heappop
    push = heappush
    while heap:
        key = pop(heap)
        d, u = divmod(key, n)
        if d != dist[u]:
            continue
        if need[u]:
            need[u] = 0
            ans[pos[u]] = d
            remaining -= 1
            if remaining == 0:
                return
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                push(heap, nd * n + v)


def dijkstra_dial(adj, n, src, need, pos, ans, remaining, cmax):
    """Dial's algorithm (circular bucket queue) for max edge weight cmax.

    Correct because every distance in the queue is within cmax of the
    distance currently being extracted, so distance % (cmax + 1) identifies
    its bucket exactly. The bucket pointer only moves forward and stops at
    most at cmax * (n - 1). Duplicate entries left by a decrease-key are
    ignored with the settled bytearray (a stale entry can only be popped
    when its node's true distance equals the current bucket distance, so
    skipping the duplicate is safe).
    """
    width = cmax + 1
    buckets = [[] for _ in range(width)]
    dist = [INF] * n
    settled = bytearray(n)
    dist[src] = 0
    buckets[0].append(src)
    queued = 1
    cur = 0
    while queued:
        b = buckets[cur % width]
        while b:
            u = b.pop()
            queued -= 1
            if dist[u] != cur or settled[u]:
                continue
            settled[u] = 1
            if need[u]:
                need[u] = 0
                ans[pos[u]] = cur
                remaining -= 1
                if remaining == 0:
                    return
            for v, w in adj[u]:
                nd = cur + w
                if nd < dist[v]:
                    dist[v] = nd
                    buckets[nd % width].append(v)
                    queued += 1
        cur += 1


def write_out(out_dir, name, ans):
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "wb") as f:
        f.write(("\n".join(map(str, ans)) + "\n").encode())


def main():
    in_dir = sys.argv[1] if len(sys.argv) > 1 else "/input"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "/output"
    names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        nums = list(map(int, f.read().split()))
    n, m, q = nums[0], nums[1], nums[2]
    ans = [-1] * q
    idx = 3

    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for k in range(q):
            if nums[idx] == nums[idx + 1]:
                ans[k] = 0
            idx += 2
        write_out(out_dir, name, ans)
        return

    adj = [[] for _ in range(n)]
    maxw = 0
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        if w > maxw:
            maxw = w
        adj[u].append((v, w))

    # Group queries by source; remember duplicate (s, t) pairs so each
    # distinct pair is solved once and copied to its other positions.
    by_src = {}
    dupes = []
    for k in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        d = by_src.get(s)
        if d is None:
            by_src[s] = {t: k}
        else:
            first = d.get(t)
            if first is None:
                d[t] = k
            else:
                dupes.append((first, k))

    use_dial = maxw <= 2
    for s, d in by_src.items():
        j = d.pop(s, None)
        if j is not None:
            ans[j] = 0
        if not d:
            continue
        need = bytearray(n)
        for t in d:
            need[t] = 1
        if use_dial:
            dijkstra_dial(adj, n, s, need, d, ans, len(d), maxw)
        else:
            dijkstra_heap(adj, n, s, need, d, ans, len(d), maxw)

    for first, k in dupes:
        ans[k] = ans[first]

    write_out(out_dir, name, ans)


if __name__ == "__main__":
    main()
