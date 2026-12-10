#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- fast exact solver.

Entry for the make.fun bounty "0/1 Knapsack Blitz: Fastest Solver Wins".
Python 3.13, standard library only, no network access.

Input (stdin):
    T                  number of test cases
    N W                items and capacity, per case
    w1 v1
    ...
    wN vN

Output (stdout): one line per case, the maximum total value achievable
with total weight <= W. Every answer is the exact optimal integer value.

Method, per case (after cheap exact reductions):
  * zero/negative-weight items with positive value are always taken;
    non-positive-value items are never taken;
  * if all remaining items fit, the answer is their total value;
  * otherwise the algorithm is picked by estimated cost:
      - n <= 34            -> meet-in-the-middle (Pareto-pruned halves)
      - small n*W          -> DP by weight (slice-comprehension update)
      - small n*total_value-> DP by value (min weight per value)
      - otherwise          -> Pareto-frontier DP (merge + prune per item)
"""

import sys
from bisect import bisect_right

# Cost ceilings (element visits) for the dense DPs. Above them the
# Pareto-frontier DP is used, which stays small on typical data.
_DENSE_LIMIT = 5_000_000
# Frontier size at which we fall back to a dense DP when one fits.
_FRONTIER_CAP = 200_000


def _dp_weight(W, items):
    """Max value for each capacity 0..W. items: list of (w, v), w <= W."""
    dp = [0] * (W + 1)
    for wi, vi in items:
        # RHS slices are copies, so this is the classic 0/1 update
        # using only the previous row's values.
        dp[wi:] = [a if a >= b + vi else b + vi
                   for a, b in zip(dp[wi:], dp[:W + 1 - wi])]
    return dp[W]


def _dp_value(W, items, total_v):
    """Min weight for each value 0..total_v; answer is the largest value
    whose min weight fits in W."""
    INF = 1 << 62
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for wi, vi in items:
        dp[vi:] = [a if a <= b + wi else b + wi
                   for a, b in zip(dp[vi:], dp[:total_v + 1 - vi])]
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _pareto_subsets(part, W):
    """All Pareto-optimal (weight, value) subset sums of `part`."""
    res = [(0, 0)]
    for w, v in part:
        res += [(sw + w, sv + v) for sw, sv in res if sw + w <= W]
    res.sort(key=lambda t: (t[0], -t[1]))
    pruned = []
    best = -1
    for w, v in res:
        if v > best:
            best = v
            pruned.append((w, v))
    return pruned


def _mitm(W, items):
    """Meet-in-the-middle for small n (exact)."""
    half = len(items) // 2
    left = _pareto_subsets(items[:half], W)
    right = _pareto_subsets(items[half:], W)
    rw = [w for w, _ in right]
    rv = [v for _, v in right]
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0 and v + rv[i] > ans:
            ans = v + rv[i]
    return ans


def _frontier(W, items, cap=_FRONTIER_CAP):
    """Pareto-frontier DP. Returns the optimum, or None if the frontier
    grows past `cap` (caller then falls back to a dense DP)."""
    fw = [0]
    fv = [0]
    for wi, vi in items:
        cw = []
        cv = []
        for w, v in zip(fw, fv):
            nw = w + wi
            if nw <= W:
                cw.append(nw)
                cv.append(v + vi)
        nfw = []
        nfv = []
        i = j = 0
        len_f = len(fw)
        len_c = len(cw)
        best = -1
        while i < len_f or j < len_c:
            if j >= len_c or (i < len_f and (fw[i] < cw[j] or
                                             (fw[i] == cw[j] and
                                              fv[i] >= cv[j]))):
                w, v = fw[i], fv[i]
                i += 1
            else:
                w, v = cw[j], cv[j]
                j += 1
            if v > best:
                best = v
                nfw.append(w)
                nfv.append(v)
        fw, fv = nfw, nfv
        if len(fw) > cap:
            return None
    return fv[-1]


def solve_one(n, W, items):
    """Exact optimum for one case. `items` is a list of (weight, value)."""
    base = 0
    kept = []
    for w, v in items:
        if w <= 0:
            if v > 0:
                base += v  # free value: always take
        elif v > 0:
            kept.append((w, v))
    items = kept
    if not items or W <= 0:
        return base
    items = [(w, v) for w, v in items if w <= W]
    if not items:
        return base
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return base + total_v

    # NOTE: no "dominance" pruning of items here. Dropping an item just
    # because another item is lighter and at least as valuable is WRONG
    # for 0/1 knapsack: an optimal solution can contain both items (the
    # dominating item can be used only once). Only subset/state level
    # Pareto pruning (in _pareto_subsets / _frontier) is safe.
    n = len(items)
    total_v = 0
    for _, v in items:
        total_v += v

    if n <= 34:
        return base + _mitm(W, items)
    if n * (W + 1) <= _DENSE_LIMIT:
        return base + _dp_weight(W, items)
    if n * (total_v + 1) <= _DENSE_LIMIT:
        return base + _dp_value(W, items, total_v)
    ans = _frontier(W, items,
                    cap=max(4096, W // 3) if W <= 300_000 else _FRONTIER_CAP)
    if ans is not None:
        return base + ans
    # Frontier blew up: fall back to whichever dense DP fits.
    if W <= 1_000_000:
        return base + _dp_weight(W, items)
    if total_v <= 1_000_000:
        return base + _dp_value(W, items, total_v)
    return base + _frontier(W, items, cap=1 << 62)


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    it = iter(data)
    t = next(it, 0)
    out = []
    for _ in range(t):
        try:
            n = next(it)
            W = next(it)
        except StopIteration:
            break
        items = []
        for _ in range(n):
            try:
                w = next(it)
                v = next(it)
            except StopIteration:
                break
            items.append((w, v))
        out.append(str(solve_one(n, W, items)))
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
