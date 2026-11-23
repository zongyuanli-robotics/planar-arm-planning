"""Teacher-provided runtime checks, using the student's geometric predicates.
Finite sampling is a diagnostic safeguard, not a proof of continuous safety.
"""

import math
from ..student.geometry import doesArmTouchObjects, doesArmTipTouchGoals, isArmWithinWindow
from ..student.transform import transformToMaze
from ..student.util import idxToAngle


def classify(arm, q, scene):
    if len(q) != 2 or not all(math.isfinite(v) for v in q) or not arm.setArmAngle(q):
        return "%"
    segments = arm.getArmPosDist()
    if doesArmTouchObjects(segments, scene.obstacles) or not isArmWithinWindow(
        arm.getArmPos(), scene.window
    ):
        return "%"
    if doesArmTipTouchGoals(arm.getEnd(), scene.goals):
        return "."
    if doesArmTouchObjects(segments, scene.goals, isGoal=True):
        return "%"
    return " "


def edge_is_free(a, b, scene, arm=None):
    arm = arm or scene.make_arm()
    steps = max(1, math.ceil(max(abs(x - y) for x, y in zip(a, b)) / scene.edge_resolution))
    return all(
        classify(arm, tuple(x + (y - x) * i / steps for x, y in zip(a, b)), scene) != "%"
        for i in range(steps + 1)
    )


def prepare_maze(scene, maze=None):
    maze = (
        maze
        if maze is not None
        else transformToMaze(
            scene.make_arm(), scene.goals, scene.obstacles, scene.window, scene.granularity
        )
    )
    arm, edges = scene.make_arm(), set()
    for i in range(maze.getDimensions()[0]):
        for j in range(maze.getDimensions()[1]):
            a = idxToAngle((i, j), maze.offsets, maze.granularity)
            for b in maze.candidateNeighbors(*a):
                if a < b and edge_is_free(a, b, scene, arm):
                    edges.add((a, b))
    maze.setSafeEdges(edges)
    maze.resetStatesExplored()
    return maze


def verify_path(path, scene, maze):
    reason = maze.isValidPath(path)
    if reason != "Valid":
        raise ValueError(reason)
    arm = scene.make_arm()
    if any(classify(arm, q, scene) == "%" for q in path):
        raise ValueError("Path contains invalid configuration")
    if any(not edge_is_free(a, b, scene, arm) for a, b in zip(path, path[1:])):
        raise ValueError("Unsafe connecting edge")
    if classify(arm, path[-1], scene) != ".":
        raise ValueError("Actual FK endpoint is not in goal region")
    return True
