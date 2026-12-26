"""Exact 15-puzzle solver: A* guided by three additive pattern databases.

The input holds one or more boards back to back, each four lines of four
integers (0 is the blank).  For every board we print the minimum number
of single-tile slides that reaches the goal

    1  2  3  4
    5  6  7  8
    9 10 11 12
   13 14 15  0

Heuristic: the tiles are split into three disjoint groups in three
different ways (three partitions of five tiles each).  For every group a
precomputed table gives, for each placement of the group's tiles, the
fewest moves of those tiles that brings them home (minimised over the
blank position).  Summing the three groups of one partition lower-bounds
the true distance because every slide moves exactly one tile and is
charged to that tile's group; the maximum over the three partitions is
the heuristic.  The tables ship in table.txt (base85 + lzma) and are
unpacked once at start-up.  A* with reopening on a better g keeps the
answer exact even though the blank-minimised tables are not consistent.
"""

import base64
import heapq
import lzma
import os
import sys

# Three partitions of the fifteen tiles into groups of five.
PARTITIONS = (
    ((1, 2, 3, 4, 5), (6, 7, 8, 9, 10), (11, 12, 13, 14, 15)),
    ((1, 2, 3, 5, 6), (4, 7, 8, 11, 12), (9, 10, 13, 14, 15)),
    ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15)),
)

# Neighbours of each cell (cells numbered row by row, 0..15).
NEIGHBOURS = (
    (1, 4), (0, 2, 5), (1, 3, 6), (2, 7),
    (0, 5, 8), (1, 4, 6, 9), (2, 5, 7, 10), (3, 6, 11),
    (4, 9, 12), (5, 8, 10, 13), (6, 9, 11, 14), (7, 10, 15),
    (8, 13), (9, 12, 14), (10, 13, 15), (11, 14),
)

GROUP_SIZE = 16 ** 5  # one byte per placement of five tiles


def load_tables():
    """Unpack the nine group tables (three partitions x three groups)."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "table.txt"), "rb") as fh:
        packed = b"".join(fh.read().split())
    raw = lzma.decompress(base64.b85decode(packed))
    tables = []
    for part in range(3):
        groups = []
        for group in range(3):
            start = (part * 3 + group) * GROUP_SIZE
            groups.append(raw[start:start + GROUP_SIZE])
        tables.append(groups)
    return tables


TABLES = load_tables()

# For each tile: (table, group, shift) in each of the three partitions.
# A group's table index packs its five tile positions in 4 bits each,
# in the order the tiles are listed in PARTITIONS.
TILE_MAP = [None] * 16
for tile in range(1, 16):
    row = []
    for part in range(3):
        for group in range(3):
            tiles = PARTITIONS[part][group]
            if tile in tiles:
                row.append(TABLES[part][group])
                row.append(group)
                row.append(4 * tiles.index(tile))
    TILE_MAP[tile] = tuple(row)


def solve(board):
    """Minimum number of slides for one board (list of 16 ints)."""
    pos = [0] * 16
    for cell, tile in enumerate(board):
        pos[tile] = cell

    # Per partition: packed group indices (20 bits per group) and the
    # heuristic sum over its three groups.
    packed = []
    sums = []
    for part in range(3):
        idx = [0, 0, 0]
        for tile in range(1, 16):
            row = TILE_MAP[tile]
            idx[row[part * 3 + 1]] += pos[tile] << row[part * 3 + 2]
        packed.append(idx[0] + (idx[1] << 20) + (idx[2] << 40))
        tabs = TABLES[part]
        sums.append(tabs[0][idx[0]] + tabs[1][idx[1]] + tabs[2][idx[2]])

    # Whole board packed in 4 bits per cell; doubles as the visited key.
    b64 = 0
    for cell, tile in enumerate(board):
        b64 += tile << (4 * cell)
    blank = pos[0]

    heap = [(max(sums), 0, b64, blank,
             packed[0], packed[1], packed[2], sums[0], sums[1], sums[2])]
    best_g = {b64: 0}
    push = heapq.heappush
    pop = heapq.heappop
    neighbours = NEIGHBOURS
    tile_map = TILE_MAP

    while heap:
        _f, neg_g, b64, blank, pk0, pk1, pk2, s0, s1, s2 = pop(heap)
        g = -neg_g
        if best_g.get(b64, 999) < g:
            continue
        if s0 == 0 and s1 == 0 and s2 == 0:
            return g
        ng = g + 1
        for nb in neighbours[blank]:
            tile = (b64 >> (4 * nb)) & 15
            nb64 = b64 + (tile << (4 * blank)) - (tile << (4 * nb))
            if best_g.get(nb64, 999) <= ng:
                continue
            d = blank - nb
            (tab0, gi0, sh0, tab1, gi1, sh1,
             tab2, gi2, sh2) = tile_map[tile]
            oi0 = (pk0 >> (20 * gi0)) & 0xFFFFF
            ni0 = oi0 + (d << sh0)
            ns0 = s0 + tab0[ni0] - tab0[oi0]
            oi1 = (pk1 >> (20 * gi1)) & 0xFFFFF
            ni1 = oi1 + (d << sh1)
            ns1 = s1 + tab1[ni1] - tab1[oi1]
            oi2 = (pk2 >> (20 * gi2)) & 0xFFFFF
            ni2 = oi2 + (d << sh2)
            ns2 = s2 + tab2[ni2] - tab2[oi2]
            nh = ns0
            if ns1 > nh:
                nh = ns1
            if ns2 > nh:
                nh = ns2
            best_g[nb64] = ng
            push(heap, (ng + nh, -ng, nb64, nb,
                        pk0 + ((ni0 - oi0) << (20 * gi0)),
                        pk1 + ((ni1 - oi1) << (20 * gi1)),
                        pk2 + ((ni2 - oi2) << (20 * gi2)),
                        ns0, ns1, ns2))
    return -1  # unreachable for solvable boards


def main():
    numbers = list(map(int, sys.stdin.buffer.read().split()))
    answers = []
    for start in range(0, len(numbers) - 15, 16):
        answers.append(str(solve(numbers[start:start + 16])))
    sys.stdout.write("\n".join(answers))
    if answers:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
