"""Offline tests for the Ned2 connection helper (no robot needed)."""
from __future__ import annotations

from unittest import mock

import pytest

from ned_template import robot as robot_mod


@pytest.fixture
def fake_robot():
    with mock.patch.object(robot_mod, "NiryoRobot") as cls:
        yield cls


def test_default_ip_uses_env(monkeypatch):
    monkeypatch.delenv(robot_mod.IP_ENV_VAR, raising=False)
    assert robot_mod.default_ip() == robot_mod.HOTSPOT_IP
    monkeypatch.setenv(robot_mod.IP_ENV_VAR, "192.168.1.42")
    assert robot_mod.default_ip() == "192.168.1.42"


def test_connect_sets_up_and_cleans_up(fake_robot):
    with robot_mod.connect("1.2.3.4") as r:
        assert r is fake_robot.return_value
    fake_robot.assert_called_once_with("1.2.3.4")
    r.calibrate_auto.assert_called_once()
    r.update_tool.assert_called_once()
    r.set_arm_max_velocity.assert_called_once_with(50)
    r.go_to_sleep.assert_called_once()
    r.close_connection.assert_called_once()


@pytest.mark.usefixtures("fake_robot")
def test_connect_closes_without_moving_on_error():
    with pytest.raises(RuntimeError), robot_mod.connect("1.2.3.4") as r:
        raise RuntimeError
    r.go_to_sleep.assert_not_called()
    r.close_connection.assert_called_once()
