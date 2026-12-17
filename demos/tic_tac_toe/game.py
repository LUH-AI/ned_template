"""Tic-tac-toe rules and a beatable minimax opponent (no robot code in here).

The board is a list of 9 cells, indexed row by row::

    0 | 1 | 2
    3 | 4 | 5
    6 | 7 | 8

Each cell is ``None`` (empty) or a player name (we use ``"red"`` and ``"blue"``).
"""

from __future__ import annotations

import random
from functools import cache

Board = list  # list[str | None] of length 9

LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),  # rows
    (0, 3, 6), (1, 4, 7), (2, 5, 8),  # columns
    (0, 4, 8), (2, 4, 6),  # diagonals
)


def empty_board() -> Board:
    return [None] * 9


def winner(board: Board) -> str | None:
    """Return the player with three in a row, or ``None``."""
    for a, b, c in LINES:
        if board[a] is not None and board[a] == board[b] == board[c]:
            return board[a]
    return None


def legal_moves(board: Board) -> list[int]:
    return [i for i, cell in enumerate(board) if cell is None]


def is_over(board: Board) -> bool:
    return winner(board) is not None or not legal_moves(board)


@cache
def _score(cells: tuple, to_move: str, me: str, opponent: str) -> int:
    """Minimax value of a position from ``me``'s point of view.

    Wins are worth more the sooner they happen (and losses hurt less the later
    they happen), so the robot finishes games quickly instead of dawdling.
    """
    board = list(cells)
    win = winner(board)
    if win is not None:
        empties = len(legal_moves(board))
        return (1 + empties) if win == me else -(1 + empties)
    moves = legal_moves(board)
    if not moves:
        return 0
    nxt = opponent if to_move == me else me
    scores = []
    for m in moves:
        board[m] = to_move
        scores.append(_score(tuple(board), nxt, me, opponent))
        board[m] = None
    return max(scores) if to_move == me else min(scores)


def best_moves(board: Board, me: str, opponent: str) -> list[int]:
    """All moves that are optimal for ``me`` (perfect play)."""
    moves = legal_moves(board)
    if not moves:
        return []
    scored = {}
    for m in moves:
        board[m] = me
        scored[m] = _score(tuple(board), opponent, me, opponent)
        board[m] = None
    top = max(scored.values())
    return [m for m, s in scored.items() if s == top]


def choose_move(
    board: Board,
    me: str,
    opponent: str,
    best_prob: float = 0.8,
    rng: random.Random | None = None,
) -> tuple[int, bool]:
    """Pick the robot's move.

    With probability ``best_prob`` play an optimal move (ties broken at random,
    so games don't all look the same); otherwise play a uniformly random legal
    move, which gives human players a real chance to win.

    Returns:
        ``(cell index, played_best)``.
    """
    rng = rng or random.Random()
    moves = legal_moves(board)
    if not moves:
        raise ValueError("No legal moves left")
    if rng.random() < best_prob:
        return rng.choice(best_moves(board, me, opponent)), True
    return rng.choice(moves), False


def render(board: Board, symbols: dict[str, str] | None = None) -> str:
    """ASCII picture of the board, e.g. for the terminal."""
    symbols = symbols or {}
    rows = []
    for r in range(3):
        cells = []
        for c in range(3):
            v = board[3 * r + c]
            cells.append(symbols.get(v, v[0].upper()) if v else str(3 * r + c + 1))
        rows.append(" " + " | ".join(cells))
    return "\n---+---+---\n".join(rows)
