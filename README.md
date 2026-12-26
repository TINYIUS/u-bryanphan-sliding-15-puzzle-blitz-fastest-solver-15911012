# Sliding 15-Puzzle Blitz: Fastest Solver

![bounty](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)
![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/TINYIUS/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/TINYIUS/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/reward.svg)

[Bounty page](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Reads one or more 4x4 sliding-puzzle boards from standard input (four
lines of four integers each, 0 is the blank) and prints, one per line,
the minimum number of single-tile slides needed to solve each board.

The solver is A* guided by three additive pattern databases: the tiles
are split into three disjoint groups of five in three different ways,
and a precomputed table per group gives the fewest moves of that
group's tiles needed to bring them home. The tables ship in
`table.txt` (base85 + lzma) and are unpacked at start-up.

Run it with:

```sh
python3 main.py < input.txt
```
