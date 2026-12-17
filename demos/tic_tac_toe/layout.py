"""Playmat geometry shared by the playmat generator and the vision code.

All lengths are in millimetres in the *mat frame*: the origin is the centre of
marker 1, x points towards marker 2 and y towards marker 4. The workspace that
the robot knows (calibrated in Niryo Studio) is the rectangle spanned by the
four marker centres, so relative workspace coordinates are simply
``(x / width_mm, y / height_mm)``.

Mat (as printed, robot sits at the top edge, the human at the bottom)::

    1 ------------------------------------------- 2
    |   stock  stock  |     0   |    1   |    2   |
    |   stock  stock  |     3   |    4   |    5   |
    |   stock  stock  |     6   |    7   |    8   |
    4 ------------------------------------------- 3

With ``stock_right_cols > 0`` (two-robot duel) a second stock area is added to
the right of the board; the robots then sit at the left and right edges, each
next to its own chips.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

HERE = Path(__file__).parent
DEFAULT_CONFIG = HERE / "config.yaml"


@dataclass(frozen=True)
class Layout:
    cell_mm: float = 44.0  # board cell / stock slot pitch
    chip_mm: float = 39.0  # chip diameter
    chip_height_mm: float = 7.0
    stock_cols: int = 2
    stock_rows: int = 3
    margin_mm: float = 15.0  # marker centre -> playing area
    gap_mm: float = 8.0  # stock area -> board
    marker_radius_mm: float = 11.0
    stock_right_cols: int = 0  # second stock area right of the board (duel mat)

    # -- overall size ---------------------------------------------------------
    @property
    def board_mm(self) -> float:
        return 3 * self.cell_mm

    @property
    def stock_width_mm(self) -> float:
        return self.stock_cols * self.cell_mm

    @property
    def width_mm(self) -> float:
        """Distance between marker 1 and marker 2 centres."""
        right = self.gap_mm + self.stock_right_cols * self.cell_mm if self.stock_right_cols else 0
        return 2 * self.margin_mm + self.stock_width_mm + self.gap_mm + self.board_mm + right

    @property
    def height_mm(self) -> float:
        """Distance between marker 1 and marker 4 centres."""
        return 2 * self.margin_mm + max(self.board_mm, self.stock_rows * self.cell_mm)

    @property
    def ratio(self) -> float:
        """Workspace width / height, as pyniryo's ``workspace_ratio`` expects."""
        return self.width_mm / self.height_mm

    # -- positions -------------------------------------------------------------
    @property
    def board_origin_mm(self) -> tuple[float, float]:
        """Top-left corner of the 3x3 board."""
        return self.margin_mm + self.stock_width_mm + self.gap_mm, self.margin_mm

    @property
    def stock_origin_mm(self) -> tuple[float, float]:
        stock_h = self.stock_rows * self.cell_mm
        return self.margin_mm, self.margin_mm + (self.height_mm - 2 * self.margin_mm - stock_h) / 2

    def cell_center_mm(self, index: int) -> tuple[float, float]:
        row, col = divmod(index, 3)
        x0, y0 = self.board_origin_mm
        return x0 + (col + 0.5) * self.cell_mm, y0 + (row + 0.5) * self.cell_mm

    @property
    def stock_right_origin_mm(self) -> tuple[float, float]:
        bx, _ = self.board_origin_mm
        return bx + self.board_mm + self.gap_mm, self.stock_origin_mm[1]

    @property
    def n_stock(self) -> int:
        return (self.stock_cols + self.stock_right_cols) * self.stock_rows

    def stock_area(self, index: int) -> str:
        """``"left"`` or ``"right"``: which stock area slot ``index`` belongs to."""
        return "left" if index < self.stock_cols * self.stock_rows else "right"

    def stock_center_mm(self, index: int) -> tuple[float, float]:
        n_left = self.stock_cols * self.stock_rows
        if index < n_left:
            row, col = divmod(index, self.stock_cols)
            x0, y0 = self.stock_origin_mm
        else:
            row, col = divmod(index - n_left, self.stock_right_cols)
            x0, y0 = self.stock_right_origin_mm
        return x0 + (col + 0.5) * self.cell_mm, y0 + (row + 0.5) * self.cell_mm

    def marker_centers_mm(self) -> list[tuple[float, float]]:
        """Markers 1-4, clockwise from the top-left."""
        w, h = self.width_mm, self.height_mm
        return [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]

    def to_rel(self, x_mm: float, y_mm: float) -> tuple[float, float]:
        return x_mm / self.width_mm, y_mm / self.height_mm


def load_config(path: str | Path = DEFAULT_CONFIG) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def save_observation_joints(joints: list[float], path: str | Path = DEFAULT_CONFIG,
                            index: int = 0) -> None:
    """Write ``joints`` into the ``index``-th ``observation_joints:`` line of the config.

    Edits that one line in place, so the comments in the file survive.
    """
    path = Path(path)
    lines = path.read_text().splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if re.match(r"\s*(- )?observation_joints:", line)]
    if index >= len(hits):
        raise ValueError(f"No observation_joints entry #{index + 1} in {path}")
    i = hits[index]
    prefix = lines[i][: lines[i].index("observation_joints:")]
    lines[i] = f"{prefix}observation_joints: {[round(float(j), 4) for j in joints]}\n"
    path.write_text("".join(lines))


def layout_from_config(config: dict) -> Layout:
    return Layout(**config.get("playmat", {}))
