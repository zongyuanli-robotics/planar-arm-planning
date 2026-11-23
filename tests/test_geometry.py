import math
import pytest
from planar_arm_lab.student.geometry import (
    computeCoordinate,
    doesArmTipTouchGoals,
    doesArmTouchObjects,
    isArmWithinWindow,
)
from planar_arm_lab.student.arm import Arm


@pytest.mark.parametrize(
    "start,length,angle,expected",
    [
        ((0, 0), 1, 0, (1, 0)),
        ((0, 0), 1, 90, (0, 1)),
        ((2, 3), 2, -90, (2, 1)),
        ((0, 0), 1, 180, (-1, 0)),
        ((0, 0), 1, 450, (0, 1)),
        ((1, 2), 0, 10, (1, 2)),
        ((0, 0), 2, 45, (math.sqrt(2), math.sqrt(2))),
    ],
)
def test_coordinate(start, length, angle, expected):
    assert computeCoordinate(start, length, angle) == pytest.approx(expected)


@pytest.mark.parametrize(
    "tip,goals,expected",
    [
        ((0, 0), [], False),
        ((0, 0), [(0, 0, 1)], True),
        ((1, 0), [(0, 0, 1)], True),
        ((1.01, 0), [(0, 0, 1)], False),
        ((2, 3), [(0, 0, 1), (2, 3, 0.1)], True),
    ],
)
def test_goals(tip, goals, expected):
    assert doesArmTipTouchGoals(tip, goals) is expected


@pytest.mark.parametrize(
    "segment,circle,padding,is_goal,expected",
    [
        (((0, 0), (2, 0)), (1, 0.5, 0.4), 0.1, False, True),
        (((0, 0), (2, 0)), (1, 0.5, 0.4), 0.1, True, False),
        (((0, 0), (2, 0)), (1, 0.4, 0.4), 0, True, True),
        (((0, 0), (2, 0)), (3, 0, 0.5), 0.1, False, False),
        (((0, 0), (2, 0)), (2.5, 0, 0.5), 0, False, True),
        (((0, 0), (0, 0)), (0, 0.2, 0.1), 0.1, False, True),
        (((0, 0), (0, 0)), (1, 1, 0.1), 0, False, False),
        (((0, 0), (2, 2)), (1, 1, 0.1), 0, False, True),
    ],
)
def test_segments(segment, circle, padding, is_goal, expected):
    assert doesArmTouchObjects([(*segment, padding)], [circle], is_goal) is expected


@pytest.mark.parametrize(
    "segments,expected",
    [
        ([((0, 0), (2, 2))], True),
        ([((0, 0), (2.1, 2))], False),
        ([((-0.01, 0), (1, 1))], False),
        ([((0, 0), (1, 1)), ((1, 1), (1, 2))], True),
    ],
)
def test_window(segments, expected):
    assert isArmWithinWindow(segments, (2, 2)) is expected


def test_relative_angle_and_no_mutation():
    arm = Arm((0, 0), [(1, 90, 0.05, [-180, 180]), (0.8, -90, 0.05, [-150, 150])])
    assert arm.getEnd() == pytest.approx((0.8, 1))
    assert arm.setArmAngle((181, 0)) is False
    assert arm.getArmAngle() == (90, -90)
    with pytest.raises(ValueError):
        arm.setArmAngle((0,))


def test_arm_rejects_nonfinite_angles():
    arm = Arm((0, 0), [(1, 0, 0.05, [-180, 180]), (0.8, 0, 0.05, [-150, 150])])
    assert arm.setArmAngle((float("nan"), 0)) is False
    assert arm.getArmAngle() == (0, 0)
