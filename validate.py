#!/usr/bin/env python3
"""Validate the format of 15-puzzle board files and report solvability.

Usage:
    python3 validate.py <board-file>

The file contains one or more 4x4 boards in sequence. Each board is
16 whitespace-separated integers, the values 0-15 each exactly once
(0 is the blank). One line is printed per board:

    board N: ok solvable
    board N: ok unsolvable

On any format error, a message is printed to stderr and the exit
status is 1.
"""

import sys


def validate_board(board):
    """Check that board is a complete permutation of 0..15.

    board is a sequence of 16 integers in row-major order.
    Returns True when valid; raises ValueError otherwise.
    """
    if len(board) != 16:
        raise ValueError(
            "board must contain exactly 16 integers, got %d" % len(board)
        )
    for value in board:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("board values must be integers, got %r" % (value,))
        if value < 0 or value > 15:
            raise ValueError("board values must be in 0..15, got %d" % value)
    if sorted(board) != list(range(16)):
        raise ValueError(
            "board must contain each value 0..15 exactly once, got %r"
            % (list(board),)
        )
    return True


def is_solvable(board):
    """Return True when a valid 4x4 board can reach the goal.

    Solvability for a 4-wide board: count inversions among the
    non-blank tiles and add the blank's row counted from the bottom
    (1-indexed). The goal board (1..15, 0) has 0 inversions and the
    blank on the bottom row, total 1, and it is solvable, so a board
    is solvable exactly when the total is odd. A single slide from
    the goal (blank swapped with the 15) has 0 inversions and the
    blank still on the bottom row, so it stays solvable, as it must.
    """
    tiles = [value for value in board if value != 0]
    inversions = sum(
        1
        for i in range(len(tiles))
        for j in range(i + 1, len(tiles))
        if tiles[i] > tiles[j]
    )
    blank_row_from_bottom = 4 - (board.index(0) // 4)
    return (inversions + blank_row_from_bottom) % 2 == 1


def main(argv):
    if len(argv) != 2:
        print("usage: python3 validate.py <board-file>", file=sys.stderr)
        return 1

    path = argv[1]
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError as exc:
        print("error: cannot read %s: %s" % (path, exc), file=sys.stderr)
        return 1

    tokens = text.split()
    if not tokens:
        print("error: %s contains no board data" % path, file=sys.stderr)
        return 1

    values = []
    for token in tokens:
        try:
            values.append(int(token))
        except ValueError:
            print(
                "error: %r is not an integer" % token, file=sys.stderr
            )
            return 1

    if len(values) % 16 != 0:
        print(
            "error: expected a multiple of 16 integers, got %d"
            % len(values),
            file=sys.stderr,
        )
        return 1

    boards = [values[i:i + 16] for i in range(0, len(values), 16)]

    for index, board in enumerate(boards, start=1):
        try:
            validate_board(board)
        except ValueError as exc:
            print("error: board %d: %s" % (index, exc), file=sys.stderr)
            return 1

        print(
            "board %d: ok %s"
            % (index, "solvable" if is_solvable(board) else "unsolvable")
        )

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
