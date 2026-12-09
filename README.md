# 64-Maze Blitz — Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/cholick0/maze-blitz-64-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/cholick0/maze-blitz-64-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the make.fun bounty
[64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142).

`main.py` (Python 3.13, standard library only) reads a batch of up to 64
grid mazes from `/input/<id>.in` and writes one line per maze to
`/output/<id>.out`: the minimum number of 4-directional steps from `S`
to `E`, or `-1` when `E` is unreachable. Run with file arguments
(`python3 main.py in.txt out.txt`) or piped through stdin/stdout, it
solves the same batch format.

## How it works

Two exact bidirectional BFS engines share one fast byte-level parser
(`bytes.split`, no per-cell Python objects while reading):

- **Bit-parallel BFS** — the open cells of a maze become one Python
  big-int bitmask (`bytes.translate` + `int(..., 2)`, both C-speed).
  Each BFS layer is four shifts and a few AND/ORs over the whole grid
  at once, expanding whichever frontier is smaller. This wins when
  the frontier is wide: open grids, rooms, light random walls.
- **Flat-grid BFS** — the maze is copied into a wall-padded
  `bytearray`; visited marks are written into the grid itself, so the
  search needs no bounds checks and no distance array. This wins
  when the path is a long thin corridor (serpentines, perfect
  mazes), where a bit-parallel layer would pay full grid width for
  a one-cell frontier.

The solver starts each maze bit-parallel and watches the frontier
width at layers 8, 20, 48 and 96: a frontier that stays narrow (a
serpentine corridor has width 2 at every checkpoint) hands over to
the per-cell search, and a per-cell frontier that grows decisively
wide (a door opening into an open area) hands back. A mixed batch
therefore gets the fast engine for every maze in it, with at most a
few dozen probe layers wasted on a handoff. Both engines stop the
moment the two searches meet, which also makes unreachable mazes
with a boxed-in `S` or `E` finish almost immediately.

## License

MIT — see [LICENSE](LICENSE).
