"""Shortest Path Blitz — fastest exact single-source shortest path solver.

Contract (make.fun program/v1): main.py at the repo root, Python 3.13 stdlib
only. The grader runs it once per test case: it reads the case from the
single file in /input (<id>.in) and the program writes its answers to
/output/<id>.out. Input: N M Q, then M lines "u v w" (directed edge u->v,
weight w >= 0), then Q lines "s t". Output: one line per query, the exact
minimum total weight from s to t, or -1 if unreachable. s == t answers 0.

Speed design (least CPU time over repeated runs wins):
- One fast parse: bytes.split + map(int, ...).
- Queries grouped by distinct source; one Dijkstra per source, stopping as
  soon as every distinct target of that source is settled.
- Adjacency as per-node lists of (v, w) tuples; the heap holds one int per
  entry, (distance << 15) | node, so heapq compares plain ints (N <= 25000
  < 2**15, distances are exact Python ints, no float anywhere). A target is
  settled with a single dict pop, which both fetches its query list and
  removes it, so a settled target is never looked up again.
- The distance array is allocated once and reset only over nodes actually
  touched, via a touched list (avoids an O(N) clear per source, which
  matters on the many-sources test with ~300-460 sources).
- When the largest edge weight is small (<= 64) Dial's bucket Dijkstra
  replaces the heap: bucket pops are O(1) list pops and every queued
  distance lies within [d_cur, d_cur + cmax], so a circular bucket array of
  size cmax+1 is exact. A bitmask over the buckets (a bit is set exactly
  while its bucket holds nodes) finds the next non-empty bucket with bit
  ops instead of a linear scan over empty buckets. Guarded by
  cmax*(N-1) <= 1_000_000 so the bucket scan can never run away. Falls
  back to the heap otherwise.
- Pure stdlib; no third-party imports.
"""
import os
import sys
from heapq import heappush, heappop

INF = 1 << 62
DIAL_MAX_C = 64
DIAL_MAX_SPAN = 1000000


def _dijkstra_heap(adj, s, tgts, ans, dist, touched):
    # Classic lazy-deletion Dijkstra on int-encoded heap keys. A popped key
    # is stale exactly when its distance exceeds the node's current best
    # (dist only ever decreases, so a stale key is always larger, never
    # smaller). Targets are settled with tgts.pop(u, None): one dict op
    # fetches the query list and drops the target, so a settled target is
    # never tested again. Stops as soon as every distinct target is settled.
    push, pop = heappush, heappop
    dist[s] = 0
    touched.append(s)
    need = len(tgts)
    heap = [s]
    adj_l = adj
    dist_l = dist
    while heap:
        key = pop(heap)
        u = key & 32767
        d = key >> 15
        if d > dist_l[u]:
            continue
        lst = tgts.pop(u, None)
        if lst is not None:
            for qi in lst:
                ans[qi] = d
            need -= 1
            if need == 0:
                return
        for v, w in adj_l[u]:
            nd = d + w
            if nd < dist_l[v]:
                if dist_l[v] == INF:
                    touched.append(v)
                dist_l[v] = nd
                push(heap, (nd << 15) | v)


def _dijkstra_dial(adj, s, tgts, ans, dist, touched, cmax):
    # Circular buckets of size cmax+1, tracked by a bitmask: bit b of mask
    # is set exactly while buckets[b] holds nodes. Exact because every
    # distance ever queued lies in [d_cur, d_cur + cmax]: a relaxation from
    # a node at distance d adds at most cmax, and d_cur never decreases,
    # so distance d always lands in bucket d % (cmax+1). The next bucket
    # is found with bit ops on the mask -- the lowest set bit at or after
    # cur, wrapping to the lowest set bit overall -- instead of scanning
    # empty buckets one by one. Stops when every distinct target is
    # settled, or when the mask empties (remaining targets unreachable).
    nb = cmax + 1
    buckets = [[] for _ in range(nb)]
    dist[s] = 0
    touched.append(s)
    buckets[0].append(s)
    mask = 1
    need = len(tgts)
    cur = 0
    dcur = 0
    adj_l = adj
    dist_l = dist
    while need and mask:
        bucket = buckets[cur]
        if not bucket:
            # Jump (cur, dcur) to the next non-empty bucket: the lowest
            # set bit at or after cur, wrapping to the lowest set bit
            # overall when none is ahead. Bit ops, no scan over empties.
            m = mask >> cur
            if m:
                step = (m & -m).bit_length() - 1
                cur += step
                dcur += step
            else:
                step = (mask & -mask).bit_length() - 1
                dcur += nb - cur + step
                cur = step
            bucket = buckets[cur]
        u = bucket.pop()
        if not bucket:
            mask &= ~(1 << cur)
        if dist_l[u] != dcur:
            continue
        lst = tgts.pop(u, None)
        if lst is not None:
            for qi in lst:
                ans[qi] = dcur
            need -= 1
            if need == 0:
                return
        for v, w in adj_l[u]:
            nd = dcur + w
            if nd < dist_l[v]:
                if dist_l[v] == INF:
                    touched.append(v)
                dist_l[v] = nd
                b = nd % nb
                bl = buckets[b]
                if not bl:
                    mask |= 1 << b
                bl.append(v)


def solve(data):
    nums = list(map(int, data.split()))
    n, m, q = nums[0], nums[1], nums[2]
    adj = [[] for _ in range(n)]
    cmax = 0
    idx = 3
    for _ in range(m):
        u, v, w = nums[idx], nums[idx + 1], nums[idx + 2]
        adj[u].append((v, w))
        if w > cmax:
            cmax = w
        idx += 3
    ans = [-1] * q
    by_src = {}
    base = 3 + 3 * m
    for qi in range(q):
        s = nums[base + 2 * qi]
        t = nums[base + 2 * qi + 1]
        if s == t:
            ans[qi] = 0
        else:
            d = by_src.get(s)
            if d is None:
                by_src[s] = {t: [qi]}
            else:
                lst = d.get(t)
                if lst is None:
                    d[t] = [qi]
                else:
                    lst.append(qi)
    dist = [INF] * n
    touched = []
    use_dial = cmax <= DIAL_MAX_C and cmax * (n - 1) <= DIAL_MAX_SPAN
    for s, tgts in by_src.items():
        if use_dial:
            _dijkstra_dial(adj, s, tgts, ans, dist, touched, cmax)
        else:
            _dijkstra_heap(adj, s, tgts, ans, dist, touched)
        for v in touched:
            dist[v] = INF
        touched.clear()
    return ('\n'.join(map(str, ans)) + '\n').encode()


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    in_path = None
    if os.path.isdir(in_dir):
        for name in os.listdir(in_dir):
            if name.endswith('.in'):
                in_path = os.path.join(in_dir, name)
                break
    if in_path is None:
        data = sys.stdin.buffer.read()
        sys.stdout.buffer.write(solve(data))
        return
    with open(in_path, 'rb') as f:
        data = f.read()
    out = solve(data)
    os.makedirs(out_dir, exist_ok=True)
    cid = os.path.basename(in_path)[:-3]
    with open(os.path.join(out_dir, cid + '.out'), 'wb') as f:
        f.write(out)


if __name__ == '__main__':
    main()
