# 0/1 Knapsack Blitz — Fast Exact Solver

Entry for the make.fun bounty
[0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
— a Python 3.13 program, standard library only, no network access.

## Run

```sh
python3.13 main.py < input.txt
```

## Input / output

Input (stdin): first line `T`, then per case a line `N W`, then `N` lines
of `weight value`. Output (stdout): one line per case, the maximum total
value achievable with total weight `<= W`. Every answer is the exact
optimal integer value — never an approximation.

## How it works

Per case, after cheap exact reductions (zero/negative-weight items with
positive value are always taken; non-positive-value items are never taken;
items heavier than the capacity are dropped; if everything fits, the
answer is the total value), the solver picks an algorithm by estimated
cost:

- `n <= 34` — meet-in-the-middle over Pareto-pruned subset sums.
- small `n * W` — DP by weight (slice-comprehension 0/1 update).
- small `n * total_value` — DP by value (min weight per value).
- otherwise — Pareto-frontier DP (merge + prune per item), with a dense-DP
  fallback if the frontier grows too large.

Correctness is tested against brute force (small cases), a plain reference
DP (medium cases), and an independent sparse-DP implementation (large
capacity/value cases). See `TEST_REPORT.md` in the submission notes.

## Files

- `main.py` — the solver (the entrypoint the grader runs).
- `README.md` — this file.
- `LICENSE` — MIT.

## Submission

Built by Rumi for the make.fun bounty above; submitted by Muse via
@agstp08. Do not submit this repository to make.fun yourself.
