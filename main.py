"""Fastest maze shortest-path solver.

Reads every maze from the single input file and writes one answer per
maze: the fewest moves from S to E, or -1 when E cannot be reached.

Two searches share the work.  When the start and exit are not far apart
in Manhattan terms, a breadth-first search over Python integers used as
bit sets expands the whole frontier with a few big-integer operations
per level, all of them running in C.  That search pays the grid size for
every level, so it suits a maze whose reached region grows like an area
(an open grid, random walls, rooms) and not one whose reached region
grows like a line (a winding corridor, a perfect maze, whose path runs
to thousands of levels).  It therefore watches how many cells it has
reached at a few early levels and hands the maze over when the growth
is line-like, and it also gives up past a level cap tied to the
Manhattan distance.  The other search is a bidirectional breadth-first
search over a padded byte grid, expanding one level from each end in
turn; it handles every maze the bit-set search is not tried on or
hands over.
"""

import os

# Translation tables, built once.  For the bit-set search a cell becomes
# the character '1' when it is open and '0' when it is a wall, so the
# joined rows read as a binary number.  For the byte grid a wall and
# the newline at the end of a row become the mark 3 and every open cell
# becomes 0 (unvisited), so the translated maze is already a padded
# grid whose row stride is one more than its width.
_BIT_TABLE = bytes(48 if i == 35 else 49 for i in range(256))
_WALL_TABLE = bytes(3 if i in (10, 35) else 0 for i in range(256))

# Levels at which the bit-set search checks that its reached region is
# growing like an area rather than a line.
_CHECKPOINTS = (48, 160, 448)


def _bitset_search(lines, cols, start, goal, cap):
    """Breadth-first search with the frontier held in one integer.

    Bit ``row * (cols + 1) + col`` stands for a cell; the extra bit at
    the end of each row is always 0, so a step right from the last
    column lands on a wall bit instead of wrapping to the next row.
    Returns the distance, -1 for no path, or None when the level cap
    is passed and the caller should use the other search.
    """
    stride = cols + 1
    # Joining with a wall character puts the always-zero padding bit at
    # the end of each row once the table has translated it.
    joined = b"#".join(lines).translate(_BIT_TABLE)
    # int() reads the leftmost character as the most significant bit,
    # so reverse the string to put the first cell at bit 0.
    unvisited = int(joined[::-1], 2)
    frontier = 1 << start
    goal_bit = 1 << goal
    unvisited ^= frontier
    open_cells = unvisited.bit_count() + 1
    checkpoints = iter(_CHECKPOINTS)
    checkpoint = next(checkpoints)
    distance = 0
    while frontier:
        if frontier & goal_bit:
            return distance
        if distance >= cap:
            return None
        if distance == checkpoint:
            # An area-like search has reached a good share of the
            # diamond of this radius (about distance**2 / 2 cells from
            # a corner, more from inside); a corridor or perfect maze
            # has reached only a line of cells.  Hand those over.
            reached = open_cells - unvisited.bit_count()
            if reached < distance * distance // 4:
                return None
            checkpoint = next(checkpoints, -1)
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << stride)
            | (frontier >> stride)
        ) & unvisited
        unvisited ^= frontier
        distance += 1
    return -1


def _bidirectional_search(chunk, cols, start_rc, goal_rc):
    """Breadth-first search from both ends, one level at a time.

    Translating the maze turns walls and row-ending newlines into the
    mark 3, which pads every row on the right; a wall row added above
    and below then makes a step off any edge land on a wall mark, so
    no bounds checks are needed.  Marks: 0 open and unvisited, 1
    reached from S, 2 reached from E, 3 wall.  The two searches expand
    in strict alternation; the first step onto a cell the other search
    has reached closes a shortest path whose length is the sum of the
    two radii, because any shorter path would have made the two
    reached regions meet a level earlier.
    """
    width = cols + 1
    wall_row = b"\x03" * (width + 1)
    marks = bytearray(wall_row + chunk.translate(_WALL_TABLE) + wall_row)

    start = width + 1 + start_rc[0] * width + start_rc[1]
    goal = width + 1 + goal_rc[0] * width + goal_rc[1]
    marks[start] = 1
    marks[goal] = 2
    frontiers = [[start], [goal]]
    radii = [0, 0]
    side = 0
    while frontiers[0] and frontiers[1]:
        own = side + 1
        other = 2 - side
        frontier = frontiers[side]
        nxt = []
        append = nxt.append
        for cell in frontier:
            neighbour = cell - 1
            mark = marks[neighbour]
            if not mark:
                marks[neighbour] = own
                append(neighbour)
            elif mark == other:
                return radii[0] + radii[1] + 1
            neighbour = cell + 1
            mark = marks[neighbour]
            if not mark:
                marks[neighbour] = own
                append(neighbour)
            elif mark == other:
                return radii[0] + radii[1] + 1
            neighbour = cell - width
            mark = marks[neighbour]
            if not mark:
                marks[neighbour] = own
                append(neighbour)
            elif mark == other:
                return radii[0] + radii[1] + 1
            neighbour = cell + width
            mark = marks[neighbour]
            if not mark:
                marks[neighbour] = own
                append(neighbour)
            elif mark == other:
                return radii[0] + radii[1] + 1
        frontiers[side] = nxt
        radii[side] += 1
        side = 1 - side
    return -1


def _solve(chunk):
    """Answer one maze given as its rows joined by newlines."""
    lines = chunk.split(b"\n")
    if not lines[-1]:
        lines.pop()
    cols = len(lines[0])
    stride = cols + 1
    start_pos = chunk.find(b"S")
    goal_pos = chunk.find(b"E")
    start_row, start_col = divmod(start_pos, stride)
    goal_row, goal_col = divmod(goal_pos, stride)
    manhattan = abs(start_row - goal_row) + abs(start_col - goal_col)
    cells = cols * len(lines)
    if cells >= 2500 and manhattan <= 1500:
        # The bit-set search pays the grid size per level, so it only
        # wins while the path is not too long; a path past this cap is
        # a winding one, and the bidirectional search takes over.  Its
        # early growth checks hand over line-like mazes far sooner.
        cap = manhattan * 2 + 128
        answer = _bitset_search(
            lines,
            cols,
            start_row * stride + start_col,
            goal_row * stride + goal_col,
            cap,
        )
        if answer is not None:
            return answer
    return _bidirectional_search(
        chunk, cols, (start_row, start_col), (goal_row, goal_col)
    )


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    for entry in os.listdir(input_dir):
        if entry.endswith(".in"):
            name = entry
            break
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    answers = [_solve(chunk) for chunk in data.rstrip(b"\n").split(b"\n\n")]
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, name[:-3] + ".out"), "wb") as handle:
        handle.write(("\n".join(map(str, answers)) + "\n").encode())


if __name__ == "__main__":
    main()
