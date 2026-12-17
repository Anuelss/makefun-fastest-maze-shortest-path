# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun competition](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![make.fun rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Anuelss/makefun-fastest-maze-shortest-path/rank.svg)](https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![make.fun reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Anuelss/makefun-fastest-maze-shortest-path/reward.svg)](https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

An entry for the [make.fun](https://make.fun/c/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
bounty "Fastest Python 3.13 Maze Shortest-Path Solver".

`main.py` reads every maze from the single file in the input directory
and writes one answer per maze to the output directory: the fewest
moves from `S` to `E` through open cells, or `-1` when `E` cannot be
reached. Mazes are separated by one empty line; `#` is a wall and `.`
is an open cell.

Two searches share the work:

- A breadth-first search over Python integers used as bit sets expands
  the whole frontier with a few big-integer operations per level, all
  running in C. It suits mazes whose reached region grows like an
  area, and it watches its early growth and hands line-like mazes
  (winding corridors, perfect mazes) over to the other search.
- A bidirectional breadth-first search over a padded byte grid expands
  one level from each end in turn and handles everything else.

Pure Python standard library only; no dependencies.

## Example

Input:

```text
#####
#S.E#
#####

#####
#S#E#
#####
```

Output:

```text
2
-1
```

## License

MIT, see [LICENSE](LICENSE).
