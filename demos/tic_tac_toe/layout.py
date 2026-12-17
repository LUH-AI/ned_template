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
"""

from __future__ import annotations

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
        return 2 * self.margin_mm + self.stock_width_mm + self.gap_mm + self.board_mm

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
    def n_stock(self) -> int:
        return self.stock_cols * self.stock_rows

    def stock_center_mm(self, index: int) -> tuple[float, float]:
        row, col = divmod(index, self.stock_cols)
        x0, y0 = self.stock_origin_mm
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


def save_config(config: dict, path: str | Path = DEFAULT_CONFIG) -> None:
    with open(path, "w") as f:
        yaml.safe_dump(config, f, sort_keys=False)


def layout_from_config(config: dict) -> Layout:
    return Layout(**config.get("playmat", {}))
