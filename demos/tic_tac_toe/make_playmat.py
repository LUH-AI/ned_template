"""Generate the printable tic-tac-toe playmat (1:1 scale PDF, plus a PNG preview).

    python demos/tic_tac_toe/make_playmat.py              # A4 landscape
    python demos/tic_tac_toe/make_playmat.py --paper A3

Print at 100 % / "actual size" (no "fit to page") on matte paper, and check the
100 mm scale bar with a ruler. The geometry comes from ``config.yaml``.

The mat is deliberately black-on-white only: the chips are the only saturated
colours in view, which keeps colour detection reliable with a weak camera.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from layout import DEFAULT_CONFIG, HERE, Layout, layout_from_config, load_config
from matplotlib.patches import Circle, Rectangle

PAPER_MM = {"A4": (297.0, 210.0), "A3": (420.0, 297.0)}  # landscape
PRINTER_MARGIN_MM = 5.0
MM_PER_INCH = 25.4


def draw_marker(ax, x: float, y: float, r: float, *, first: bool) -> None:
    """Concentric rings as expected by pyniryo's workspace detector.

    Marker 1 has a white centre, the others a solid black one; the demo finds
    marker 1 as the one with the brightest centre.
    """
    ax.add_patch(Circle((x, y), r, color="black", lw=0))
    ax.add_patch(Circle((x, y), 0.72 * r, color="white", lw=0))
    ax.add_patch(Circle((x, y), 0.46 * r, color="black", lw=0))
    if first:
        ax.add_patch(Circle((x, y), 0.28 * r, color="white", lw=0))


def _draw_stock_areas(ax, layout: Layout, page, players, text) -> None:
    """Dashed chip outlines for the robot's (or each robot's) chips."""
    cell = layout.cell_mm
    duel = layout.stock_right_cols > 0
    areas = [(*layout.stock_origin_mm, layout.stock_cols)]
    if duel:
        areas.append((*layout.stock_right_origin_mm, layout.stock_right_cols))
    for k, (sx, sy, cols) in enumerate(areas):
        width = cols * cell
        ax.add_patch(Rectangle(page(sx, sy), width, layout.stock_rows * cell, fill=False,
                               ec="0.35", lw=1.0, ls=(0, (4, 3))))
        label = f"{players[k]['color']} robot's chips" if duel and players else "robot's chips"
        ax.text(*page(sx + width / 2, sy + layout.stock_rows * cell + 3.5), label, fontsize=8,
                ha="center", va="top", **text)
    for i in range(layout.n_stock):
        ax.add_patch(Circle(page(*layout.stock_center_mm(i)), layout.chip_mm / 2, fill=False,
                            ec="0.35", lw=1.0, ls=(0, (2, 2))))


def _draw_edge_labels(ax, layout: Layout, page_size, origin, players, text) -> None:
    """Where the robot(s) sit, plus the title."""
    (page_w, page_h), (ox, oy) = page_size, origin
    r = layout.marker_radius_mm
    if layout.stock_right_cols > 0:
        names = ([f"{p['name']} ({p['color']})" for p in players] if players
                 else ["ROBOT 1", "ROBOT 2"])
        for k, x in enumerate((ox - r - 2, ox + layout.width_mm + r + 2)):
            ax.text(x, page_h / 2, f"{names[k]} SIDE", fontsize=10, weight="bold", ha="center",
                    va="center", rotation=90 if k == 0 else -90, **text)
        title = "Ned2 Tic-Tac-Toe duel"
    else:
        ax.text(page_w / 2, oy - r - 1, "ROBOT SIDE", fontsize=10, weight="bold", ha="center",
                va="bottom", **text)
        title = "Ned2 Tic-Tac-Toe  -  you play red, Ned plays blue"
    ax.text(page_w / 2, oy + layout.height_mm + r + 1, title, fontsize=10, ha="center",
            va="top", **text)


def draw_playmat(layout: Layout, paper: str = "A4", players: list[dict] | None = None):
    """Draw the mat. ``players`` (duel only): left and right robot, with "name" and "color"."""
    page_w, page_h = PAPER_MM[paper]
    r = layout.marker_radius_mm
    need_w, need_h = layout.width_mm + 2 * r, layout.height_mm + 2 * r
    usable_w, usable_h = page_w - 2 * PRINTER_MARGIN_MM, page_h - 2 * PRINTER_MARGIN_MM
    if need_w > usable_w or need_h > usable_h:
        raise SystemExit(
            f"Mat is {need_w:.0f} x {need_h:.0f} mm but {paper} only has "
            f"{usable_w:.0f} x {usable_h:.0f} mm printable; use a larger paper "
            "size or reduce cell_mm in config.yaml."
        )

    fig = plt.figure(figsize=(page_w / MM_PER_INCH, page_h / MM_PER_INCH))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, page_w)
    ax.set_ylim(page_h, 0)  # y down, like the mat frame
    ax.set_aspect("equal")
    ax.axis("off")

    # mat frame (marker 1 centre) -> page coordinates: centre the mat on the page
    ox = (page_w - layout.width_mm) / 2
    oy = (page_h - layout.height_mm) / 2

    def page(x: float, y: float) -> tuple[float, float]:
        return ox + x, oy + y

    text = {"family": "DejaVu Sans", "color": "black"}
    cell = layout.cell_mm

    # board: thick, solid black grid
    bx, by = layout.board_origin_mm
    for i in range(4):
        ax.plot(*zip(page(bx + i * cell, by), page(bx + i * cell, by + 3 * cell), strict=False), color="black", lw=4.5,
                solid_capstyle="projecting")
        ax.plot(*zip(page(bx, by + i * cell), page(bx + 3 * cell, by + i * cell), strict=False), color="black", lw=4.5,
                solid_capstyle="projecting")
    for i in range(9):
        _cx, _cy = layout.cell_center_mm(i)
        row, col = divmod(i, 3)
        ax.text(*page(bx + col * cell + 3, by + row * cell + 3), str(i + 1), fontsize=7, ha="left",
                va="top", color="0.45", family="DejaVu Sans")

    _draw_stock_areas(ax, layout, page, players, text)

    # corner markers + numbers (number order = order to teach them in Niryo Studio)
    for k, (mx, my) in enumerate(layout.marker_centers_mm()):
        draw_marker(ax, *page(mx, my), r, first=(k == 0))
        dx = r + 2 if k in (0, 3) else -(r + 2)
        ax.text(*page(mx + dx, my), str(k + 1), fontsize=11, weight="bold",
                ha="left" if dx > 0 else "right", va="center", **text)

    _draw_edge_labels(ax, layout, (page_w, page_h), (ox, oy), players, text)

    # scale check bar, in the free strip below the board
    bar_x = ox + bx + (layout.board_mm - 100) / 2
    bar_y = oy + by + layout.board_mm + (layout.margin_mm - 4) / 2
    ax.plot([bar_x, bar_x + 100], [bar_y, bar_y], color="black", lw=1.5)
    for t in (0, 50, 100):
        ax.plot([bar_x + t, bar_x + t], [bar_y - 1.5, bar_y], color="black", lw=1.0)
    ax.text(bar_x + 50, bar_y + 1, "must measure 100 mm (print at 100 %)", fontsize=6,
            ha="center", va="top", **text)
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the tic-tac-toe playmat.")
    parser.add_argument("--paper", choices=sorted(PAPER_MM), default="A4")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--out", default=str(HERE / "playmat"),
                        help="output path without extension (writes .pdf and .png)")
    args = parser.parse_args()

    config = load_config(args.config)
    layout = layout_from_config(config)
    fig = draw_playmat(layout, args.paper, config.get("players"))
    out = Path(args.out)
    fig.savefig(out.with_suffix(".pdf"))
    fig.savefig(out.with_suffix(".png"), dpi=150)
    print(f"Wrote {out.with_suffix('.pdf')} and {out.with_suffix('.png')}")
    print(f"Workspace (marker centres): {layout.width_mm:.0f} x {layout.height_mm:.0f} mm, "
          f"ratio {layout.ratio:.3f}")


if __name__ == "__main__":
    main()
