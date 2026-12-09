# Shortest Path Blitz Solver

[![Shortest Path Blitz](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![Rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/amjoice/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![Reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/amjoice/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest path solver for the [Shortest Path Blitz](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
bounty on make.fun. Fastest total CPU time wins.

## Contract

The grader runs `main.py` once per test case. It reads the case from the
single file in `/input` (`<id>.in`) and writes one answer per query to
`/output/<id>.out`. Input format: line 1 is `N M Q`; then `M` lines
`u v w` (directed edge u→v, weight w ≥ 0); then `Q` lines `s t` (query).
Output: the exact minimum total weight from `s` to `t`, or `-1` if
unreachable; `s == t` answers `0`. Answers are exact integers (some pass
2^53), never floats.

## How it is fast

- **One Dijkstra per distinct source**, never per query, stopping as soon
  as every distinct target of that source is settled.
- **Fast parse**: `bytes.split` + `map(int, ...)`.
- **Int-encoded heap**: each heap entry is a single int,
  `(distance << 15) | node`, so `heapq` compares plain ints instead of
  tuples (N ≤ 25,000 < 2^15).
- **Touched-list distance reset**: the distance array is allocated once and
  reset only over nodes actually reached, so the many-sources test (~300–460
  sources) pays no O(N) clear per source.
- **Dial's bucket Dijkstra** when the largest edge weight is small
  (≤ 64): bucket pops are O(1) list pops, exact because every queued
  distance lies in `[d_cur, d_cur + cmax]`; guarded so the bucket scan can
  never run away. Falls back to the heap otherwise.
- Pure standard library only; no third-party packages.

## Local check

```sh
python3 main.py < case.in > case.out   # stdin/stdout fallback for dev
# grading path:
MAKEFUN_INPUT_DIR=/path/to/input MAKEFUN_OUTPUT_DIR=/path/to/output python3 main.py
```

Dev grade via the kit (4/4 public examples, 100/100 points):

```sh
node cli/makefun.mjs grade-local --kit <kit-dir> --bot . --driver process
```
