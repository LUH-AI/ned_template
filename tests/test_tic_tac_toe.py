"""Offline tests for the tic-tac-toe demo: game logic and vision (no robot needed).

The vision tests render the real playmat, put chips on it, project it into a
640x480 "camera" image at an angle and degrade it (blur, noise, dim light,
colour cast, washed-out colours, JPEG) before running the detector.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

DEMO = Path(__file__).resolve().parents[1] / "demos" / "tic_tac_toe"
sys.path.insert(0, str(DEMO))

import game  # noqa: E402
from layout import Layout, layout_from_config, load_config  # noqa: E402

R, B = "red", "blue"


# -- game logic ----------------------------------------------------------------
def test_winner_lines():
    for line in game.LINES:
        board = game.empty_board()
        for i in line:
            board[i] = R
        assert game.winner(board) == R
    assert game.winner(game.empty_board()) is None


def test_takes_win_and_blocks():
    board = [B, B, None, R, R, None, None, None, None]
    assert game.best_moves(board, B, R) == [2]  # win now rather than block
    board = [R, R, None, None, B, None, None, None, None]
    assert game.best_moves(board, B, R) == [2]  # must block


def _worst_outcome_for_robot(board, to_move):
    """Exhaustively let the human play every possible line against a perfect robot."""
    win = game.winner(board)
    if win or not game.legal_moves(board):
        return win
    if to_move == B:
        results = []
        for m in game.best_moves(board, B, R):
            board[m] = B
            results.append(_worst_outcome_for_robot(board, R))
            board[m] = None
        moves = results
    else:
        moves = []
        for m in game.legal_moves(board):
            board[m] = R
            moves.append(_worst_outcome_for_robot(board, B))
            board[m] = None
    return R if R in moves else (None if None in moves else B)


@pytest.mark.parametrize("robot_starts", [True, False])
def test_perfect_play_never_loses(robot_starts):
    assert _worst_outcome_for_robot(game.empty_board(), B if robot_starts else R) != R


def test_best_move_probability():
    rng = random.Random(0)
    # a position with exactly one good move (block) among 6 legal moves
    board = [R, R, None, None, B, None, None, None, None]
    n = 4000
    best = sum(game.choose_move(board, B, R, 0.8, rng)[0] == 2 for _ in range(n))
    # 80 % best + 20 % * 1/6 random hits on the same cell
    assert abs(best / n - (0.8 + 0.2 / 6)) < 0.03
    flags = [game.choose_move(board, B, R, 0.8, rng)[1] for _ in range(n)]
    assert abs(sum(flags) / n - 0.8) < 0.03


def test_beatable_at_80_percent():
    """With some randomness the human should sometimes win (that's the point)."""
    rng = random.Random(1)
    human_wins = 0
    for _ in range(300):
        board, turn = game.empty_board(), R
        while not game.is_over(board):
            if turn == R:  # a decent human: plays perfectly
                board[rng.choice(game.best_moves(board, R, B))] = R
            else:
                board[game.choose_move(board, B, R, 0.8, rng)[0]] = B
            turn = B if turn == R else R
        human_wins += game.winner(board) == R
    assert human_wins > 10


# -- vision ----------------------------------------------------------------------
PX_PER_MM = 4.0
CHIP_BGR = {R: (40, 35, 190), B: (170, 90, 25)}
_MAT_CACHE: dict = {}


def mat_background(layout: Layout):
    """Top-down image of the printed playmat (rendered once) + page->mat offset."""
    if layout not in _MAT_CACHE:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from make_playmat import PAPER_MM, draw_playmat

        fig = draw_playmat(layout, "A4")
        fig.set_dpi(PX_PER_MM * 25.4)
        fig.canvas.draw()
        img = cv2.cvtColor(np.asarray(fig.canvas.buffer_rgba())[:, :, :3], cv2.COLOR_RGB2BGR)
        plt.close(fig)
        page_w, page_h = PAPER_MM["A4"]
        offset = ((page_w - layout.width_mm) / 2, (page_h - layout.height_mm) / 2)
        _MAT_CACHE[layout] = (img, offset)
    img, offset = _MAT_CACHE[layout]
    return img.copy(), offset


def draw_chips(img, offset, layout: Layout, chips):
    """Draw chips given as (x_mm, y_mm, color) in the mat frame."""
    ox, oy = offset
    r = layout.chip_mm / 2 * PX_PER_MM
    for x_mm, y_mm, color in chips:
        cx, cy = (ox + x_mm) * PX_PER_MM, (oy + y_mm) * PX_PER_MM
        c = (int(cx), int(cy))
        cv2.circle(img, (c[0] + 6, c[1] + 6), int(r), (150, 150, 150), -1)  # shadow
        cv2.circle(img, c, int(r), CHIP_BGR[color], -1)
        cv2.circle(img, c, int(r * 0.95), tuple(int(v * 0.8) for v in CHIP_BGR[color]), 3)
        for k in range(6):  # white edge spots like on poker chips
            a = k * np.pi / 3
            p = (int(cx + 0.85 * r * np.cos(a)), int(cy + 0.85 * r * np.sin(a)))
            cv2.circle(img, p, int(r * 0.1), (235, 235, 235), -1)
    return img


def render_mat_with_chips(layout: Layout, board, stock, px_per_mm=PX_PER_MM, rng=None):
    """Top-down image with chips on the given cells/slots (placed with ~2 mm jitter)."""
    assert px_per_mm == PX_PER_MM
    rng = rng or np.random.default_rng(0)
    chips = []
    for i, v in enumerate(board):
        if v:
            x, y = layout.cell_center_mm(i)
            chips.append((x + rng.normal(0, 2.0), y + rng.normal(0, 2.0), v))
    for i, v in enumerate(stock):
        if v:
            x, y = layout.stock_center_mm(i)
            chips.append((x + rng.normal(0, 2.0), y + rng.normal(0, 2.0), v))
    img, offset = mat_background(layout)
    return draw_chips(img, offset, layout, chips), offset


def fake_camera(top_img, px_per_mm, page_offset, layout, mat_px_wide, tilt, rng, degrade):
    """Project the top-down image into a 640x480 camera frame and degrade it."""
    ox, oy = page_offset
    w_mm, h_mm = layout.width_mm, layout.height_mm
    margin = 30  # mm around the workspace that should be visible too
    src = np.float32([
        [(ox - margin) * px_per_mm, (oy - margin) * px_per_mm],
        [(ox + w_mm + margin) * px_per_mm, (oy - margin) * px_per_mm],
        [(ox + w_mm + margin) * px_per_mm, (oy + h_mm + margin) * px_per_mm],
        [(ox - margin) * px_per_mm, (oy + h_mm + margin) * px_per_mm],
    ])
    s = mat_px_wide / (w_mm + 2 * margin)
    W, H = (w_mm + 2 * margin) * s, (h_mm + 2 * margin) * s
    cx, cy = 320, 240
    # trapezoid = camera looking at the mat at an angle, plus a small rotation
    dst = np.float32([
        [cx - W / 2 + tilt, cy - H / 2], [cx + W / 2 - tilt, cy - H / 2],
        [cx + W / 2 + tilt / 2, cy + H / 2], [cx - W / 2 - tilt / 2, cy + H / 2],
    ])
    rot = cv2.getRotationMatrix2D((cx, cy), rng.uniform(-6, 6), 1.0)
    dst = cv2.transform(dst[None], rot)[0].astype(np.float32)
    m = cv2.getPerspectiveTransform(src, dst)
    cam = cv2.warpPerspective(top_img, m, (640, 480), borderValue=(70, 95, 120))  # wooden table
    cam = cam.astype(np.float32)
    if degrade:
        cam *= 0.55  # dim room
        cam *= np.array([0.8, 0.95, 1.15])  # warm colour cast (BGR)
        gray = cam.mean(axis=2, keepdims=True)
        cam = gray + 0.6 * (cam - gray)  # washed-out colours
        _yy, xx = np.mgrid[0:480, 0:640]
        cam *= (0.75 + 0.25 * (xx / 640))[..., None]  # uneven lighting
        cam += rng.normal(0, 6, cam.shape)  # sensor noise
    cam = np.clip(cam, 0, 255).astype(np.uint8)
    if degrade:
        cam = cv2.GaussianBlur(cam, (5, 5), 1.2)
        _ok, buf = cv2.imencode(".jpg", cam, [cv2.IMWRITE_JPEG_QUALITY, 60])
        cam = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    return cam


@pytest.fixture(scope="module")
def setup():
    from vision import ChipDetector

    config = load_config(DEMO / "config.yaml")
    layout = layout_from_config(config)
    return layout, ChipDetector(layout, config)


def random_position(rng):
    board = [None] * 9
    cells = rng.permutation(9)[: rng.integers(0, 8)]
    for k, i in enumerate(cells):
        board[i] = R if k % 2 == 0 else B
    n_blue_left = 5 - board.count(B)
    stock = [B] * n_blue_left + [None] * (6 - n_blue_left)
    rng.shuffle(stock)
    return board, stock


@pytest.mark.parametrize("degrade", [False, True], ids=["clean", "poor-camera"])
@pytest.mark.parametrize("mat_px_wide", [330, 450, 560])
def test_reads_board_from_camera(setup, degrade, mat_px_wide):
    layout, detector = setup
    rng = np.random.default_rng(mat_px_wide + degrade)
    for trial in range(4):
        board, stock = random_position(rng)
        top, offset = render_mat_with_chips(layout, board, stock, rng=rng)
        cam = fake_camera(top, 4.0, offset, layout, mat_px_wide, tilt=rng.uniform(0, 40),
                          rng=rng, degrade=degrade)
        view = detector.read_camera_image(cam)
        assert view is not None, f"markers not found (trial {trial})"
        assert view.board == board, f"trial {trial}: saw {view.board}, expected {board}"
        assert [s.color for s in view.stock_sites] == stock
        # picking position must be close to the real chip centre (< 5 mm)
        for i, s in enumerate(view.stock_sites):
            if s.color:
                ex, ey = layout.to_rel(*layout.stock_center_mm(i))
                err_mm = np.hypot((s.center_rel[0] - ex) * layout.width_mm,
                                  (s.center_rel[1] - ey) * layout.height_mm)
                assert err_mm < 5.0 + 6.0  # placement jitter (~2 mm sd) + detection error


def test_marker_1_is_identified(setup):
    """Even when the camera sees the mat rotated by 180 degrees."""
    layout, detector = setup
    rng = np.random.default_rng(5)
    board = [R, None, None, None, B, None, None, None, None]
    top, offset = render_mat_with_chips(layout, board, [None] * 6, rng=rng)
    cam = fake_camera(top, 4.0, offset, layout, 450, tilt=20, rng=rng, degrade=False)
    view = detector.read_camera_image(cv2.rotate(cam, cv2.ROTATE_180))
    assert view is not None
    assert view.board == board


# -- end-to-end with a simulated robot ----------------------------------------------
class FakeNed:
    """Just enough of pyniryo's NiryoRobot to run play.py against a simulated mat.

    Chips live in mat coordinates (mm). Camera frames are rendered from them and
    degraded like a poor camera. The simulated human plays when the LED turns
    green (= "your turn") and clears their chips when asked (LED orange).
    """

    def __init__(self, layout: Layout, seed=0):
        from pyniryo import ToolID

        self.layout = layout
        self.rng = np.random.default_rng(seed)
        self.tool = ToolID.VACUUM_PUMP_1
        self.chips = [(*layout.stock_center_mm(i), B) for i in range(5)]
        self.holding = None
        self.human_pending = False
        self.picks = []

    # robot information / settings
    def get_workspace_list(self):
        return ["tictactoe"]

    def get_workspace_ratio(self, name):
        return self.layout.ratio

    def get_current_tool_id(self):
        return self.tool

    def set_brightness(self, v): ...
    def set_contrast(self, v): ...
    def set_saturation(self, v): ...
    def led_ring_rainbow(self, **kw): ...
    def led_ring_flashing(self, *a, **kw): ...

    def led_ring_solid(self, color):
        import play

        if color == play.LED["human"]:
            self.human_pending = True
        elif color == play.LED["problem"]:  # human tidies up their chips
            self.chips = [c for c in self.chips if c[2] != R]

    def move(self, position): ...

    def get_joints(self):
        return [0.0, 0.3, -1.3, 0.0, -1.2, 0.0]

    # camera
    def get_camera_intrinsics(self):
        mtx = np.array([[500.0, 0, 320], [0, 500.0, 240], [0, 0, 1]])
        return mtx, np.zeros((1, 5))

    def board(self):
        board = [None] * 9
        for x, y, color in self.chips:
            for i in range(9):
                cx, cy = self.layout.cell_center_mm(i)
                if abs(x - cx) < self.layout.cell_mm / 2 and abs(y - cy) < self.layout.cell_mm / 2:
                    board[i] = color
        return board

    def get_img_compressed(self):
        if self.human_pending:  # a so-so human: random free cell
            self.human_pending = False
            free = [i for i, v in enumerate(self.board()) if v is None]
            if free and not game.is_over(self.board()):
                x, y = self.layout.cell_center_mm(int(self.rng.choice(free)))
                self.chips.append((x + self.rng.normal(0, 3), y + self.rng.normal(0, 3), R))
        img, offset = mat_background(self.layout)
        draw_chips(img, offset, self.layout, self.chips)
        cam = fake_camera(img, PX_PER_MM, offset, self.layout, 470, tilt=25, rng=self.rng,
                          degrade=True)
        # what the robot sends: JPEG bytes (pyniryo's compress_image breaks on NumPy 2)
        return cv2.imencode(".jpg", cam, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()

    # motion
    def get_target_pose_from_rel(self, ws, height, x_rel, y_rel, yaw):
        from types import SimpleNamespace

        return SimpleNamespace(x_mm=x_rel * self.layout.width_mm,
                               y_mm=y_rel * self.layout.height_mm, height=height)

    def pick(self, pose):
        dists = [np.hypot(x - pose.x_mm, y - pose.y_mm) for x, y, _ in self.chips]
        k = int(np.argmin(dists))
        assert dists[k] < 8, f"picked {dists[k]:.1f} mm away from the nearest chip"
        self.holding = self.chips.pop(k)
        assert self.holding[2] == B, "Ned picked up a human chip!"
        self.picks.append(dists[k])

    def place(self, pose):
        assert self.holding is not None
        self.chips.append((pose.x_mm + self.rng.normal(0, 0.5),
                           pose.y_mm + self.rng.normal(0, 0.5), self.holding[2]))
        self.holding = None


def test_full_games_with_simulated_robot(monkeypatch, capsys):
    import play

    monkeypatch.setattr(play.time, "sleep", lambda _s: None)
    config = load_config(DEMO / "config.yaml")
    config["observation_joints"] = [0.0, 0.3, -1.3, 0.0, -1.2, 0.0]
    layout = layout_from_config(config)
    ned = FakeNed(layout, seed=3)
    ttt = play.TicTacToeRobot(ned, config, rng=random.Random(3))

    results = []
    for g in range(6):
        result = ttt.play_game(robot_starts=bool(g % 2))
        final = ned.board()
        assert game.is_over(final), f"game {g} stopped early:\n{game.render(final)}"
        assert game.winner(final) == result
        n_red, n_blue = final.count(R), final.count(B)
        starter, second = (n_blue, n_red) if g % 2 else (n_red, n_blue)
        assert starter - second in (0, 1), f"game {g}: {n_red} red vs {n_blue} blue"

        results.append(result)

    ttt.tidy_up()  # all of Ned's chips back in the stock area, board empty
    assert ned.board() == [None] * 9
    assert sum(c[2] == B for c in ned.chips) == 5
    assert max(ned.picks) < 5, "picks should be within a few mm of the chip centre"
    out = capsys.readouterr().out
    assert "doesn't look as expected" not in out, out
    assert "doesn't look like one new red chip" not in out, out
