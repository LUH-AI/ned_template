"""Find the playmat in a camera image and read which cells hold which chips."""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

import cv2
import numpy as np
from pyniryo.vision.image_functions import threshold_hsv
from pyniryo.vision.markers_detection import find_markers_from_img_thresh

if TYPE_CHECKING:
    from layout import Layout

PX_PER_MM = 2.0  # resolution of the rectified mat image


@dataclass
class Site:
    """A board cell or stock slot and what was seen there."""

    color: str | None
    fraction: dict[str, float]  # coloured area / chip area, per colour
    center_rel: tuple[float, float]  # where the chip is (or the site centre)
    area: str = "board"  # "board", or the stock area: "left" / "right"


@dataclass
class MatView:
    board: list[str | None]
    board_sites: list[Site]
    stock_sites: list[Site]
    image: np.ndarray  # rectified mat image (white-balanced)
    masks: dict[str, np.ndarray] = field(repr=False, default_factory=dict)

    def stock_chips(self, color: str, area: str | None = None) -> list[Site]:
        return [s for s in self.stock_sites
                if s.color == color and (area is None or s.area == area)]

    def free_stock_slots(self, area: str | None = None) -> list[int]:
        return [i for i, s in enumerate(self.stock_sites)
                if s.color is None and (area is None or s.area == area)]


def _marker_candidates(gray: np.ndarray) -> list[tuple[float, float, float]]:
    """Concentric-ring markers as (x, y, radius) in pixels.

    Uses pyniryo's ring finder, retrying with an upscaled image and a lower
    threshold, which rescues small or blurry markers on a poor camera.
    """
    best: list[tuple[float, float, float]] = []
    for scale in (1, 2):
        img = gray if scale == 1 else cv2.resize(gray, None, fx=2, fy=2,
                                                 interpolation=cv2.INTER_CUBIC)
        for c in (25, 15):
            thresh = cv2.adaptiveThreshold(img, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                                           cv2.THRESH_BINARY, blockSize=15, C=c)
            found = [(m.cx / scale, m.cy / scale, m.radius / scale)
                     for m in find_markers_from_img_thresh(thresh)]
            if len(found) == 4:
                return found
            if 4 < len(found) <= 8 and not best:
                best = found
    return best


def _clockwise(pts: np.ndarray) -> np.ndarray:
    """Order points clockwise on screen (image y axis points down)."""
    center = pts.mean(axis=0)
    angles = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0])
    return np.argsort(angles)


def _pick_four(cands: list[tuple[float, float, float]], ratio: float) -> list:
    """With spurious candidates, keep the 4 whose quadrilateral best matches the mat."""
    best, best_cost = None, np.inf
    for combo in itertools.combinations(cands, 4):
        pts = np.array([c[:2] for c in combo])[_clockwise(np.array([c[:2] for c in combo]))]
        sides = np.linalg.norm(pts - np.roll(pts, -1, axis=0), axis=1)
        if sides.min() < 1:
            continue
        # opposite sides should match; long/short side ratio should match the mat
        cost = abs(np.log(sides[0] / sides[2])) + abs(np.log(sides[1] / sides[3]))
        aspect = (sides[0] + sides[2]) / (sides[1] + sides[3])
        cost += min(abs(np.log(aspect / ratio)), abs(np.log(aspect * ratio)))
        if cost < best_cost:
            best, best_cost = list(combo), cost
    return best or []


def find_marker_corners(img: np.ndarray, ratio: float) -> np.ndarray | None:
    """Pixel centres of markers 1-4, clockwise starting at marker 1.

    Marker 1 is the one with a white centre (the others' centres are black).
    Comparing the four centres with each other, rather than with a fixed
    threshold, keeps this working at any distance and in any lighting.
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    cands = _marker_candidates(gray)
    if len(cands) < 4:
        return None
    if len(cands) > 4:
        cands = _pick_four(cands, ratio)
        if not cands:
            return None
    pts = np.array([c[:2] for c in cands], dtype=np.float32)
    radii = np.array([c[2] for c in cands])
    order = _clockwise(pts)
    pts, radii = pts[order], radii[order]

    smooth = cv2.GaussianBlur(gray, (3, 3), 0)
    centre_brightness = []
    for (x, y), r in zip(pts, radii, strict=False):
        rr = max(1, round(0.12 * r))
        xi, yi = round(x), round(y)
        centre_brightness.append(smooth[yi - rr:yi + rr + 1, xi - rr:xi + rr + 1].mean())
    b = np.sort(centre_brightness)
    if b[-1] - b[-2] < 0.25 * (b[-1] - b[0] + 1e-6) or b[-1] - b[-2] < 15:
        return None  # no marker clearly brighter than the others: ambiguous
    first = int(np.argmax(centre_brightness))
    return np.roll(pts, -first, axis=0)


def rectify(img: np.ndarray, corners: np.ndarray, layout: Layout) -> np.ndarray:
    """Warp the camera image so the mat is seen straight from above, PX_PER_MM."""
    w = round(layout.width_mm * PX_PER_MM)
    h = round(layout.height_mm * PX_PER_MM)
    target = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    matrix = cv2.getPerspectiveTransform(corners, target)
    return cv2.warpPerspective(img, matrix, (w, h))


def white_balance(img: np.ndarray) -> np.ndarray:
    """Make the (mostly white) paper neutral and bright: removes colour casts
    and compensates for dim light, which keeps the HSV thresholds valid.
    """
    out = img.astype(np.float32)
    for c in range(3):
        ref = np.percentile(out[:, :, c], 90)
        out[:, :, c] *= 235.0 / max(ref, 1.0)
    return np.clip(out, 0, 255).astype(np.uint8)


class ChipDetector:
    def __init__(self, layout: Layout, config: dict):
        self.layout = layout
        self.colors = config["colors"]
        self.min_fraction = config.get("min_chip_fraction", 0.45)

    # -- masks ---------------------------------------------------------------
    def color_masks(self, mat_img: np.ndarray) -> dict[str, np.ndarray]:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        masks = {}
        for name, spec in self.colors.items():
            mask = threshold_hsv(
                mat_img, spec["hsv_min"], spec["hsv_max"], reverse_hue=spec["invert_hue"]
            )
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)  # drop speckle noise
            masks[name] = mask
        return masks

    # -- sites ---------------------------------------------------------------
    def _read_site(self, masks: dict[str, np.ndarray], center_mm: tuple[float, float],
                   area: str = "board") -> Site:
        lay = self.layout
        chip_area_px = np.pi * (lay.chip_mm / 2 * PX_PER_MM) ** 2
        half = lay.cell_mm / 2 * PX_PER_MM * 0.95
        cx, cy = center_mm[0] * PX_PER_MM, center_mm[1] * PX_PER_MM
        x0, x1 = round(cx - half), round(cx + half)
        y0, y1 = round(cy - half), round(cy + half)

        fractions, centers = {}, {}
        for name, mask in masks.items():
            roi = mask[max(y0, 0) : y1, max(x0, 0) : x1]
            n = int(np.count_nonzero(roi))
            fractions[name] = n / chip_area_px
            if n:
                ys, xs = np.nonzero(roi)
                centers[name] = (
                    (xs.mean() + max(x0, 0)) / PX_PER_MM,
                    (ys.mean() + max(y0, 0)) / PX_PER_MM,
                )
        best = max(fractions, key=fractions.get)
        color = best if fractions[best] >= self.min_fraction else None
        center = centers[best] if color else center_mm
        return Site(color, fractions, lay.to_rel(*center), area)

    def read(self, mat_img: np.ndarray) -> MatView:
        """Classify every board cell and stock slot in a rectified mat image."""
        mat_img = white_balance(mat_img)
        masks = self.color_masks(mat_img)
        board_sites = [self._read_site(masks, self.layout.cell_center_mm(i)) for i in range(9)]
        stock_sites = [
            self._read_site(masks, self.layout.stock_center_mm(i), self.layout.stock_area(i))
            for i in range(self.layout.n_stock)
        ]
        return MatView([s.color for s in board_sites], board_sites, stock_sites, mat_img, masks)

    def read_camera_image(self, img: np.ndarray) -> MatView | None:
        """Full pipeline on a raw (undistorted) camera image; None if markers not found."""
        corners = find_marker_corners(img, self.layout.ratio)
        if corners is None:
            return None
        return self.read(rectify(img, corners, self.layout))

    # -- debugging -------------------------------------------------------------
    def annotate(self, view: MatView) -> np.ndarray:
        """Rectified image with sites and detections drawn on it, plus the masks."""
        img = view.image.copy()
        draw = {"red": (0, 0, 255), "blue": (255, 0, 0)}
        r = int(self.layout.chip_mm / 2 * PX_PER_MM)
        sites = [(self.layout.cell_center_mm(i), s) for i, s in enumerate(view.board_sites)]
        sites += [(self.layout.stock_center_mm(i), s) for i, s in enumerate(view.stock_sites)]
        for (cx, cy), site in sites:
            p = (int(cx * PX_PER_MM), int(cy * PX_PER_MM))
            if site.color:
                q = (
                    int(site.center_rel[0] * self.layout.width_mm * PX_PER_MM),
                    int(site.center_rel[1] * self.layout.height_mm * PX_PER_MM),
                )
                cv2.circle(img, q, r, draw.get(site.color, (0, 255, 0)), 3)
            else:
                cv2.circle(img, p, 4, (0, 200, 0), -1)
            label = " ".join(f"{k[0]}{v:.1f}" for k, v in site.fraction.items())
            cv2.putText(img, label, (p[0] - r, p[1] + r + 12), cv2.FONT_HERSHEY_SIMPLEX,
                        0.35, (0, 0, 0), 1)
        tiles = [img] + [cv2.cvtColor(m, cv2.COLOR_GRAY2BGR) for m in view.masks.values()]
        return np.vstack(tiles)
