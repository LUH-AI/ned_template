"""Play tic-tac-toe against Ned2 with real chips on the printed playmat.

First time (and whenever the robot or mat moved)::

    python demos/tic_tac_toe/play.py --setup     # record where the camera looks from

Then::

    python demos/tic_tac_toe/play.py              # human starts, then alternate
    python demos/tic_tac_toe/play.py --show       # with a live debug view

You play red, Ned plays blue (see config.yaml). Ned picks its chips from the
"robot's chips" area of the mat. After each game it puts its chips back and
waits until you have removed yours. Stop with Ctrl+C.
"""

from __future__ import annotations

import argparse
import contextlib
import random
import time

import cv2
import game
import numpy as np
from layout import (
    DEFAULT_CONFIG,
    layout_from_config,
    load_config,
    save_observation_joints,
)
from pyniryo import JointsPosition, NiryoRobotException, ToolID
from pyniryo.vision.image_functions import uncompress_image, undistort_image
from robot_init import connect, default_ip
from vision import ChipDetector, MatView, find_marker_corners

LED = {"human": [0, 200, 0], "robot": [0, 80, 255], "problem": [255, 120, 0]}
VACUUM = {ToolID.VACUUM_PUMP_1, ToolID.VACUUM_PUMP_2}
GRIPPERS = {ToolID.GRIPPER_1, ToolID.GRIPPER_2, ToolID.GRIPPER_3}
MIN_PX_PER_MM = 1.4  # below this the markers get unreliable on a poor camera


class TicTacToeRobot:
    def __init__(self, robot, config: dict, *, show: bool = False, rng=None):
        self.robot = robot
        self.config = config
        self.layout = layout_from_config(config)
        self.detector = ChipDetector(self.layout, config)
        self.show = show
        self.rng = rng or random.Random()
        self.me = config["robot_color"]
        self.human = config["human_color"]
        self.workspace = config["workspace_name"]
        self.name = config.get("name", "Ned")
        self.stock_area = config.get("stock_area")  # duel: only use our side's chip area
        self._intrinsics = None
        self._at_observation = False
        self._check_workspace()
        self._set_heights()
        self._tune_camera()

    # -- setup -----------------------------------------------------------------
    def _check_workspace(self) -> None:
        names = self.robot.get_workspace_list()
        if self.workspace not in names:
            raise SystemExit(
                f"Workspace '{self.workspace}' not found on the robot (have: {names}). "
                "Create it in Niryo Studio from the 4 playmat markers, in their printed "
                "order 1-4, or set workspace_name in config.yaml."
            )
        ratio = self.robot.get_workspace_ratio(self.workspace)
        if abs(ratio / self.layout.ratio - 1) > 0.05:
            print(f"WARNING: workspace ratio on the robot is {ratio:.3f}, the playmat's is "
                  f"{self.layout.ratio:.3f}. Was the workspace taught on this mat, in order?")

    def _set_heights(self) -> None:
        tool = self.robot.get_current_tool_id()
        chip_h = self.layout.chip_height_mm / 1000
        if tool in VACUUM:
            auto_pick = chip_h - 0.001  # suction cup on top of the chip
        elif tool in GRIPPERS:
            auto_pick = 0.002  # fingers around the chip, just above the mat
        else:
            raise SystemExit(f"Mounted tool {tool.name} can't pick chips; "
                             "use the vacuum pump or a gripper.")
        expected = self.config.get("expected_tool")  # duel: "vacuum" or "gripper"
        kind = "vacuum" if tool in VACUUM else "gripper"
        if expected and expected != kind:
            raise SystemExit(f"{self.name} should have a {expected} but has {tool.name} mounted.")
        pick = self.config.get("pick_height_offset", "auto")
        place = self.config.get("place_height_offset", "auto")
        self.pick_h = auto_pick if pick == "auto" else float(pick)
        self.place_h = self.pick_h + 0.002 if place == "auto" else float(place)
        print(f"Tool {tool.name}: pick at +{self.pick_h * 1000:.1f} mm, "
              f"place at +{self.place_h * 1000:.1f} mm")

    def _tune_camera(self) -> None:
        cam = self.config.get("camera", {})
        try:
            self.robot.set_brightness(cam.get("brightness", 1.0))
            self.robot.set_contrast(cam.get("contrast", 1.0))
            self.robot.set_saturation(cam.get("saturation", 1.0))
        except NiryoRobotException as e:  # older robot software
            print(f"(camera settings not applied: {e})")

    def led(self, state: str) -> None:
        with contextlib.suppress(NiryoRobotException):  # Ned1 has no LED ring
            self.robot.led_ring_solid(LED[state])

    # -- seeing ----------------------------------------------------------------
    def go_observe(self) -> None:
        if not self._at_observation:
            self.robot.move(JointsPosition(*self.config["observation_joints"]))
            self._at_observation = True

    def capture(self):
        if self._intrinsics is None:
            self._intrinsics = self.robot.get_camera_intrinsics()
        img = uncompress_image(self.robot.get_img_compressed())
        return undistort_image(img, *self._intrinsics)

    def look(self) -> MatView:
        """One reading of the mat; keeps trying until the markers are visible."""
        self.go_observe()
        warned = False
        while True:
            view = self.detector.read_camera_image(self.capture())
            if self.show:
                if view is not None:
                    cv2.imshow("tic-tac-toe: what Ned sees", self.detector.annotate(view))
                cv2.waitKey(1)
            if view is not None:
                return view
            if not warned:
                print("Can't see all 4 markers - is something covering them? (retrying)")
                warned = True
            time.sleep(0.5)

    def look_stable(self, pause: float = 0.8) -> MatView:
        """Two identical readings in a row, so a hand in the picture doesn't count."""
        last = self.look()
        while True:
            time.sleep(pause)
            view = self.look()
            same_stock = [s.color for s in view.stock_sites] == [s.color for s in last.stock_sites]
            if view.board == last.board and same_stock:
                return view
            last = view

    # -- acting ----------------------------------------------------------------
    def _pose(self, rel: tuple[float, float], height: float):
        return self.robot.get_target_pose_from_rel(self.workspace, height, rel[0], rel[1], 0.0)

    def move_chip(self, from_rel, to_rel) -> None:
        self._at_observation = False
        self.robot.pick(self._pose(from_rel, self.pick_h))
        self.robot.place(self._pose(to_rel, self.place_h))

    def play_cell(self, cell: int) -> None:
        """Take one of our chips from the stock area and put it on ``cell``."""
        while True:
            chips = self.look_stable().stock_chips(self.me, self.stock_area)
            if chips:
                break
            self.led("problem")
            print(f"{self.name} has no {self.me} chips left - please put some in its chip area.")
            time.sleep(2)
        chip = min(chips, key=lambda s: s.center_rel[1])  # any will do
        target = self.layout.to_rel(*self.layout.cell_center_mm(cell))
        self.move_chip(chip.center_rel, target)

    # -- game flow -------------------------------------------------------------
    def wait_for_human_move(self, board: list) -> list:
        print("\nYour turn (red).")
        self.led("human")
        complaint = None
        while True:
            seen = self.look_stable().board
            changed = [i for i in range(9) if seen[i] != board[i]]
            if not changed:
                continue
            if len(changed) == 1 and board[changed[0]] is None and seen[changed[0]] == self.human:
                return seen
            msg = ("That doesn't look like one new red chip. I see:\n"
                   + game.render(seen) + "\nPlease fix the board.")
            if msg != complaint:  # don't repeat ourselves every second
                self.led("problem")
                print(msg)
                complaint = msg

    def robot_turn(self, board: list) -> list:
        self.led("robot")
        best_p = self.config.get("best_move_probability", 0.8)
        cell, was_best = game.choose_move(board, self.me, self.human, best_p, self.rng)
        print(f"{self.name} plays {cell + 1}" + ("" if was_best else "  (feeling generous)"))
        self.play_cell(cell)
        board = board.copy()
        board[cell] = self.me
        seen = self.look_stable().board
        if seen != board:
            print("Hmm, the board doesn't look as expected after my move:\n" + game.render(seen))
        return board

    def gesture(self, outcome: str) -> None:
        """Body language from where the arm is now: "win", "lose" or "draw"."""
        j = list(self.robot.get_joints())
        try:
            if outcome == "win":
                self.robot.led_ring_rainbow(period=2, iterations=2)
                for d in (0.4, -0.4, 0.4, 0.0):  # nod
                    self.robot.move(JointsPosition(*j[:4], j[4] + d, j[5]))
            elif outcome == "lose":
                self.robot.led_ring_flashing([255, 0, 0], period=0.5, iterations=4)
                for d in (0.25, -0.25, 0.25, 0.0):  # shake head
                    self.robot.move(JointsPosition(j[0] + d, *j[1:]))
            else:
                for d in (1.0, -1.0, 0.0):  # shrug with the wrist
                    self.robot.move(JointsPosition(*j[:5], j[5] + d))
        except NiryoRobotException as e:
            print(f"(skipped gesture: {e})")
        self._at_observation = False

    def celebrate(self, result: str | None) -> None:
        if result == self.me:
            print(f"{self.name} wins!")
            self.gesture("win")
        elif result == self.human:
            print("You win - well played!")
            self.gesture("lose")
        else:
            print("A draw.")
            self.gesture("draw")

    def go_rest(self) -> None:
        """Park the arm out of the other player's way (duel), if configured."""
        rest = self.config.get("rest_joints")
        if rest:
            self.robot.move(JointsPosition(*rest))
            self._at_observation = False

    def tidy_up(self, *, wait_for_clear_board: bool = True) -> None:
        """Put our chips back into our stock area, then wait for an empty board."""
        view = self.look_stable()
        for cell in [i for i, c in enumerate(view.board) if c == self.me]:
            free = view.free_stock_slots(self.stock_area)
            if not free:
                print(f"No free slot in {self.name}'s chip area - leaving a chip on the board.")
                break
            target = self.layout.to_rel(*self.layout.stock_center_mm(free[0]))
            self.move_chip(view.board_sites[cell].center_rel, target)
            view = self.look_stable()
        if wait_for_clear_board and any(view.board):
            print("Please take your red chips off the board.")
            self.led("problem")
            while any(self.look_stable().board):
                time.sleep(0.5)

    def play_game(self, *, robot_starts: bool) -> str | None:
        self.tidy_up()
        board = game.empty_board()
        turn = self.me if robot_starts else self.human
        print("\n=== New game:", "Ned" if robot_starts else "you", "start(s) ===")
        while not game.is_over(board):
            if turn == self.human:
                board = self.wait_for_human_move(board)
            else:
                board = self.robot_turn(board)
            print(game.render(board, {self.me: "B", self.human: "R"}))
            turn = self.human if turn == self.me else self.me
        result = game.winner(board)
        self.celebrate(result)
        return result


def setup_mode(robot, config: dict) -> list[float] | None:
    """Move the arm by hand until the camera sees the whole mat.

    Returns the arm's joints when the user presses 's', or None on 'q'.
    """
    joints = None
    layout = layout_from_config(config)
    detector = ChipDetector(layout, config)
    robot.set_learning_mode(True)
    print("Learning mode on: move the arm by hand so the camera sees the whole mat.\n"
          "In the window: 's' saves this position, 'q' quits without saving.")
    intr = robot.get_camera_intrinsics()
    while True:
        img = undistort_image(uncompress_image(robot.get_img_compressed()), *intr)
        shown = img.copy()
        corners = find_marker_corners(img, layout.ratio)
        if corners is None:
            status, colour = "markers: not all 4 found", (0, 0, 255)
        else:
            width = (np.linalg.norm(corners[1] - corners[0])
                     + np.linalg.norm(corners[2] - corners[3])) / 2
            px_mm = width / layout.width_mm
            ok = px_mm >= MIN_PX_PER_MM
            status = (f"{px_mm:.2f} px/mm ({'good' if ok else 'too far: move closer'}"
                      f", need {MIN_PX_PER_MM})")
            colour = (0, 180, 0) if ok else (0, 140, 255)
            for k, (x, y) in enumerate(corners):
                cv2.circle(shown, (int(x), int(y)), 12, colour, 2)
                cv2.putText(shown, str(k + 1), (int(x) + 14, int(y)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, colour, 2)
            view = detector.read_camera_image(img)
            if view is not None:
                cv2.imshow("rectified mat + colour masks", detector.annotate(view))
        cv2.putText(shown, status, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, colour, 2)
        cv2.imshow("camera (s = save, q = quit)", shown)
        key = cv2.waitKey(200) & 0xFF
        if key == ord("q"):
            break
        if key == ord("s"):
            if corners is None:
                print("Not saving: the camera doesn't see all 4 markers.")
                continue
            joints = [round(float(v), 4) for v in robot.get_joints()]
            break
    cv2.destroyAllWindows()
    robot.set_learning_mode(False)
    return joints


def main() -> None:
    parser = argparse.ArgumentParser(description="Tic-tac-toe against Ned2.")
    parser.add_argument("--ip", default=default_ip(), help="robot IP (default: $NED2_IP)")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--setup", action="store_true", help="teach the camera position")
    parser.add_argument("--show", action="store_true", help="show what the camera sees")
    parser.add_argument("--robot-starts", action="store_true", help="Ned starts the first game")
    parser.add_argument("--games", type=int, default=0, help="stop after N games (0: forever)")
    parser.add_argument("--seed", type=int, default=None, help="random seed for Ned's moves")
    args = parser.parse_args()

    config = load_config(args.config)
    with connect(args.ip, max_velocity=config.get("max_velocity", 60)) as robot:
        if args.setup:
            joints = setup_mode(robot, config)
            if joints:
                save_observation_joints(joints, args.config)
                print(f"Saved observation_joints {joints} to {args.config}")
            return
        if not config.get("observation_joints"):
            raise SystemExit("No camera position yet - run with --setup first.")
        ttt = TicTacToeRobot(robot, config, show=args.show, rng=random.Random(args.seed))
        robot_starts, played, score = args.robot_starts, 0, {"Ned": 0, "you": 0, "draw": 0}
        try:
            while not args.games or played < args.games:
                result = ttt.play_game(robot_starts=robot_starts)
                key = "Ned" if result == ttt.me else "you" if result == ttt.human else "draw"
                score[key] += 1
                played += 1
                print(f"Score - Ned {score['Ned']} : {score['you']} you ({score['draw']} draws)")
                robot_starts = not robot_starts
                time.sleep(2)
        except KeyboardInterrupt:
            print("\nStopping - bye!")
        finally:
            ttt.led("robot")
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
