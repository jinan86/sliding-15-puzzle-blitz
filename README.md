# Sliding 15-Puzzle Blitz: Fastest Solver

[![make.fun](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/c/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/jinan86/sliding-15-puzzle-blitz/rank.svg)](https://make.fun/c/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/jinan86/sliding-15-puzzle-blitz/reward.svg)](https://make.fun/c/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact solver for the [Sliding 15-Puzzle Blitz](https://make.fun/c/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
competition on make.fun. For each 4x4 board in the input file it writes
the minimum number of single-tile slides needed to reach the solved
state, one answer per board.

The search is A* guided by two additive (disjoint) pattern databases.
Each database partitions the 15 tiles into three groups of five; the
precomputed tables in `tables.txt` give, for every placement of a
group's tiles and the blank, the group's optimal abstract cost beyond
its Manhattan sum. Summing a partition's three groups yields an
admissible heuristic, the maximum of the two partitions is used, and
A* therefore proves each answer optimal. Buckets keyed by (f, g)
expand deeper nodes first among equal f, and only the group containing
the moved tile is re-evaluated per partition when a child is generated.
