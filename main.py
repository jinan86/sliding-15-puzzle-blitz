"""Exact 15-puzzle solver: A* guided by two additive pattern databases.

Each partition splits the 15 tiles into three disjoint groups of five.
For a group, tables.txt holds a precomputed pattern database: for every
placement of the group's five tiles and the blank, half the excess of
the group's optimal abstract cost over its Manhattan sum.  The abstract
cost counts only moves of group tiles (the blank moves freely through
other tiles), so the three group costs of a partition add up to an
admissible heuristic, and the maximum over the two partitions is used.
A* with this consistent heuristic proves the optimum; buckets keyed by
(f, g) expand deeper nodes first among equal f.
"""

import base64
import itertools
import lzma
import os
import sys

PARTITIONS = (
    ((1, 2, 5, 6, 9), (3, 4, 7, 8, 12), (10, 11, 13, 14, 15)),
    ((1, 2, 3, 5, 6), (9, 10, 13, 14, 15), (4, 7, 8, 11, 12)),
)
GROUPS = [group for partition in PARTITIONS for group in partition]


def load_tables():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables.txt")
    with open(path, "rb") as handle:
        lines = handle.read().split()
    # Each line is base85 of lzma-compressed nibble-packed delta values,
    # indexed by the rank of (tile positions..., blank) among distinct
    # cells.  Nibbles are looked up in place; nothing is expanded.
    return [lzma.decompress(base64.b85decode(line)) for line in lines]


TAB = load_tables()

ADJ = []
for cell in range(16):
    row, col = divmod(cell, 4)
    neighbours = []
    for drow, dcol in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nrow, ncol = row + drow, col + dcol
        if 0 <= nrow < 4 and 0 <= ncol < 4:
            neighbours.append((nrow * 4 + ncol, (nrow * 4 + ncol) << 2))
    ADJ.append(tuple(neighbours))

MANH = [
    [abs(cell // 4 - (tile - 1) // 4) + abs(cell % 4 - (tile - 1) % 4)
     for cell in range(16)]
    for tile in range(16)
]

# Partial rank of the first three group-tile positions, packed with the
# bitmask of those positions: LUT[(p0 << 8) | (p1 << 4) | p2].
LUT = [0] * 4096
for p0 in range(16):
    for p1 in range(16):
        if p1 == p0:
            continue
        for p2 in range(16):
            if p2 == p0 or p2 == p1:
                continue
            partial = (p0 * 360360 + (p1 - (p0 < p1)) * 24024
                       + (p2 - (p0 < p2) - (p1 < p2)) * 1716)
            LUT[(p0 << 8) | (p1 << 4) | p2] = (
                (partial << 16) | (1 << p0) | (1 << p1) | (1 << p2))

# PC[mask][x] = number of mask cells below x, for 3-cell masks.
PC = {}
for cells in itertools.combinations(range(16), 3):
    mask = (1 << cells[0]) | (1 << cells[1]) | (1 << cells[2])
    PC[mask] = bytes(bin(mask & ((1 << x) - 1)).count("1") for x in range(16))

# Per (blank, neighbour, tile): everything a move update needs.
TILE_GROUP = [[None] * 16 for _ in PARTITIONS]
for part_index, partition in enumerate(PARTITIONS):
    for group_index, group in enumerate(partition):
        for slot, tile in enumerate(group):
            TILE_GROUP[part_index][tile] = (part_index * 3 + group_index, slot)

INFO = [None] * 4096
for blank in range(16):
    for neighbour, _shift in ADJ[blank]:
        for tile in range(1, 16):
            group0, slot0 = TILE_GROUP[0][tile]
            group1, slot1 = TILE_GROUP[1][tile]
            INFO[(blank << 8) | (neighbour << 4) | tile] = (
                MANH[tile][blank] - MANH[tile][neighbour],
                (tile << (neighbour << 2)) | (tile << (blank << 2)),
                (neighbour ^ blank) << (20 * group0 + 4 * (4 - slot0)),
                (neighbour ^ blank) << (20 * group1 + 4 * (4 - slot1)),
                20 * group0, 20 * group1, 3 * group0, 3 * group1,
                TAB[group0], TAB[group1],
            )

BUCKETS = [[] for _ in range(16384)]


def group_delta(pack, blank, table):
    value = LUT[pack >> 8]
    pc = PC[value & 65535]
    p3 = (pack >> 4) & 15
    p4 = pack & 15
    rank = ((value >> 16) + (p3 - pc[p3]) * 132
            + (p4 - pc[p4] - (p3 < p4)) * 11
            + (blank - pc[blank] - (p3 < blank) - (p4 < blank)))
    return (table[rank >> 1] >> ((rank & 1) << 2)) & 15


def solve(board):
    state = 0
    pos = [0] * 16
    for cell, tile in enumerate(board):
        state |= tile << (4 * cell)
        pos[tile] = cell
    blank = pos[0]
    manh = sum(MANH[tile][pos[tile]] for tile in range(1, 16))
    allpacks = 0
    deltas = 0
    psum = [0, 0]
    for group_index, group in enumerate(GROUPS):
        pack = (pos[group[0]] << 16 | pos[group[1]] << 12
                | pos[group[2]] << 8 | pos[group[3]] << 4 | pos[group[4]])
        allpacks |= pack << (20 * group_index)
        delta = group_delta(pack, blank, TAB[group_index])
        deltas |= delta << (3 * group_index)
        psum[group_index // 3] += delta
    ps0, ps1 = psum
    heuristic = manh + 2 * (ps0 if ps0 > ps1 else ps1)

    buckets = BUCKETS
    lut = LUT
    pc_table = PC
    info_table = INFO
    adjacency = ADJ
    buckets[heuristic << 7].append(
        (state, allpacks, deltas, blank, manh, 0, ps0, ps1))
    closed = {state: 0}
    f = heuristic
    maxg = 0
    while True:
        while not buckets[(f << 7) | maxg]:
            maxg -= 1
            if maxg < 0:
                f += 2
                maxg = 80
        state, allpacks, deltas, blank, manh, g, ps0, ps1 = (
            buckets[(f << 7) | maxg].pop())
        if closed.get(state) != g:
            continue
        if manh == 0:
            for bucket in buckets:
                if bucket:
                    bucket.clear()
            return g
        ng = g + 1
        for neighbour, nshift in adjacency[blank]:
            tile = (state >> nshift) & 15
            (mdelta, state_xor, xor0, xor1, gshift0, gshift1,
             dshift0, dshift1, table0, table1) = (
                info_table[(blank << 8) | (neighbour << 4) | tile])
            nstate = state ^ state_xor
            old = closed.get(nstate)
            if old is not None and old <= ng:
                continue
            closed[nstate] = ng
            nmanh = manh + mdelta
            nallpacks = allpacks ^ xor0 ^ xor1

            pack = (nallpacks >> gshift0) & 1048575
            value = lut[pack >> 8]
            pc = pc_table[value & 65535]
            p3 = (pack >> 4) & 15
            p4 = pack & 15
            rank = ((value >> 16) + (p3 - pc[p3]) * 132
                    + (p4 - pc[p4] - (p3 < p4)) * 11
                    + (neighbour - pc[neighbour]
                       - (p3 < neighbour) - (p4 < neighbour)))
            nd0 = (table0[rank >> 1] >> ((rank & 1) << 2)) & 15

            pack = (nallpacks >> gshift1) & 1048575
            value = lut[pack >> 8]
            pc = pc_table[value & 65535]
            p3 = (pack >> 4) & 15
            p4 = pack & 15
            rank = ((value >> 16) + (p3 - pc[p3]) * 132
                    + (p4 - pc[p4] - (p3 < p4)) * 11
                    + (neighbour - pc[neighbour]
                       - (p3 < neighbour) - (p4 < neighbour)))
            nd1 = (table1[rank >> 1] >> ((rank & 1) << 2)) & 15

            od0 = (deltas >> dshift0) & 7
            od1 = (deltas >> dshift1) & 7
            nps0 = ps0 + nd0 - od0
            nps1 = ps1 + nd1 - od1
            ndeltas = deltas ^ ((nd0 ^ od0) << dshift0) ^ ((nd1 ^ od1) << dshift1)
            nheur = nmanh + 2 * (nps0 if nps0 > nps1 else nps1)
            nf = ng + nheur
            buckets[(nf << 7) | ng].append(
                (nstate, nallpacks, ndeltas, neighbour, nmanh, ng, nps0, nps1))
            if nf == f:
                maxg = ng


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if os.path.isdir(input_dir):
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    if names:
        name = sorted(names)[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            data = handle.read()
    else:
        name = None
        data = sys.stdin.buffer.read()
    numbers = list(map(int, data.split()))
    answers = []
    for start in range(0, len(numbers) - 15, 16):
        answers.append(str(solve(numbers[start:start + 16])))
    text = "\n".join(answers) + ("\n" if answers else "")
    if name is not None:
        os.makedirs(output_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, out_name), "w") as handle:
            handle.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
