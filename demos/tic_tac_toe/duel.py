"""Two Ned2s play tic-tac-toe against each other: one with the vacuum pump, one with a gripper.

The robots sit at the left and right edges of the A3 duel mat (``playmat_duel.pdf``),
each next to its own chip area. They take turns, and only one arm is ever over the mat:
the robot that isn't playing waits at its ``rest_joints`` (turned away from the mat).

First time, for each robot (and whenever a robot or the mat moved)::

    python demos/tic_tac_toe/duel.py --setup 1 --ip1 <left robot IP>
    python demos/tic_tac_toe/duel.py --setup 2 --ip2 <right robot IP>

Then::

    python demos/tic_tac_toe/duel.py --ip1 <left IP> --ip2 <right IP>

(or put the IPs into ``config_duel.yaml``). Stop with Ctrl+C.
"""

from __future__ import annotations

import argparse
import contextlib
import random
import time

import cv2
import game
from layout import HERE, load_config, save_observation_joints
from play import TicTacToeRobot, setup_mode
from robot_init import connect

DEFAULT_DUEL_CONFIG = HERE / "config_duel.yaml"


def player_config(config: dict, k: int) -> dict:
    """Flatten the shared settings and player ``k``'s settings into one config."""
    shared = {key: value for key, value in config.items() if key != "players"}
    me, other = config["players"][k], config["players"][1 - k]
    merged = {**shared, **me}
    merged["robot_color"] = me["color"]
    merged["human_color"] = other["color"]  # play.py calls the opponent "human"
    return merged


class Duel:
    def __init__(self, players: list[TicTacToeRobot], pause: float = 1.5):
        if players[0].me == players[1].me:
            raise SystemExit("Both robots have the same colour - check config_duel.yaml.")
        self.players = players
        self.pause = pause
        for p in players:  # one after the other: nobody over the mat to start with
            p.go_rest()

    def by_color(self, color: str | None) -> TicTacToeRobot | None:
        return next((p for p in self.players if p.me == color), None)

    def reset_board(self) -> None:
        """Each robot in turn puts its chips back; then the board must be empty."""
        for p in self.players:
            p.tidy_up(wait_for_clear_board=False)
            p.go_rest()
        checker = self.players[0]
        complained = False
        while any(checker.look_stable().board):
            if not complained:
                print("The board isn't empty - please remove the leftover chips.")
                checker.led("problem")
                complained = True
            time.sleep(1)
        checker.go_rest()

    def play_game(self, first: int) -> str | None:
        self.reset_board()
        board = game.empty_board()
        k = first
        print(f"\n=== New game: {self.players[k].name} ({self.players[k].me}) starts ===")
        while not game.is_over(board):
            player = self.players[k]
            player.led("robot")
            board = player.robot_turn(board)
            player.go_rest()
            print(game.render(board, {p.me: p.me[0].upper() for p in self.players}))
            time.sleep(self.pause)
            k = 1 - k
        result = game.winner(board)
        winner = self.by_color(result)
        if winner is None:
            print("A draw!")
            for p in self.players:
                p.gesture("draw")
        else:
            print(f"{winner.name} ({winner.me}) wins!")
            for p in self.players:
                p.gesture("win" if p is winner else "lose")
        for p in self.players:
            p.go_rest()
        return result


def ip_of(config: dict, k: int) -> str:
    ip = config["players"][k].get("ip")
    if not ip:
        raise SystemExit(f"No IP for robot {k + 1}: pass --ip{k + 1} or set it in the config.")
    return ip


def run_setup(config: dict, k: int, config_path: str, velocity: int) -> None:
    print(f"Setting up robot {k + 1} ({config['players'][k]['name']}). Make sure the "
          "other robot is switched off or parked away from the mat.")
    with connect(ip_of(config, k), max_velocity=velocity) as robot:
        joints = setup_mode(robot, player_config(config, k))
    if joints:
        save_observation_joints(joints, config_path, index=k)
        print(f"Saved robot {k + 1}'s observation_joints {joints} to {config_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Two Ned2s play tic-tac-toe.")
    parser.add_argument("--config", default=str(DEFAULT_DUEL_CONFIG))
    parser.add_argument("--ip1", help="IP of robot 1 (left edge, overrides config)")
    parser.add_argument("--ip2", help="IP of robot 2 (right edge, overrides config)")
    parser.add_argument("--setup", type=int, choices=(1, 2),
                        help="teach robot 1 or 2 where to look at the mat from")
    parser.add_argument("--show", action="store_true", help="show what the cameras see")
    parser.add_argument("--games", type=int, default=0, help="stop after N games (0: forever)")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    for k, ip in enumerate((args.ip1, args.ip2)):
        if ip:
            config["players"][k]["ip"] = ip
    velocity = config.get("max_velocity", 50)

    if args.setup:
        run_setup(config, args.setup - 1, args.config, velocity)
        return

    for k, p in enumerate(config["players"]):
        if not p.get("observation_joints"):
            raise SystemExit(f"Robot {k + 1} has no camera position yet - run with --setup {k + 1}.")

    rng = random.Random(args.seed)
    with contextlib.ExitStack() as stack:
        players = []
        for k in range(2):
            robot = stack.enter_context(connect(ip_of(config, k), max_velocity=velocity))
            players.append(TicTacToeRobot(robot, player_config(config, k), show=args.show,
                                          rng=random.Random(rng.random())))
            players[-1].go_rest()  # park right away, before the other robot moves
        duel = Duel(players, pause=config.get("pause_between_moves", 1.5))
        score = {p.name: 0 for p in players} | {"draw": 0}
        first, played = 0, 0
        try:
            while not args.games or played < args.games:
                result = duel.play_game(first)
                winner = duel.by_color(result)
                score[winner.name if winner else "draw"] += 1
                played += 1
                print("Score: " + ", ".join(f"{name} {n}" for name, n in score.items()))
                first = 1 - first
                time.sleep(2)
        except KeyboardInterrupt:
            print("\nStopping - bye!")
        finally:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
