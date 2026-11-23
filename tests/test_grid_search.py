import pytest
from planar_arm_lab.student.maze import Maze
from planar_arm_lab.student.util import angleToIdx, idxToAngle
from planar_arm_lab.student.transform import transformToMaze
from planar_arm_lab.student.search import search
from planar_arm_lab.student.arm import Arm


@pytest.mark.parametrize("method", ["bfs", "astar"])
def test_simple_path_and_counter(method):
    maze = Maze(["P  ", "% %", "  ."], (-2, -2), 2)
    path = search(maze, method)
    assert maze.isValidPath(path) == "Valid"
    assert len(path) - 1 == 4
    assert maze.getStatesExplored() > 0
    maze.resetStatesExplored()
    assert maze.getStatesExplored() == 0


@pytest.mark.parametrize("method", ["bfs", "astar"])
def test_no_goal_and_unreachable(method):
    assert search(Maze(["P "], (0, 0), 2), method) is None
    assert search(Maze(["P%", ". "], (0, 0), 2), method) is not None
    assert search(Maze(["P%", "%."], (0, 0), 2), method) is None


@pytest.mark.parametrize("method", ["bfs", "astar"])
def test_start_goal_and_safe_edges(method):
    maze = Maze(["P ."], (0, 0), 2)
    maze.setObjectives([(0, 0), (0, 4)])
    assert search(maze, method) == [(0, 0)]
    maze.setObjectives([(0, 4)])
    maze.setSafeEdges(set())
    assert search(maze, method) is None


@pytest.mark.parametrize("q", [(-160, -150), (-90, 0), (160, 150), (0, 0)])
def test_grid_roundtrip(q):
    assert idxToAngle(angleToIdx(q, (-160, -150), 2), (-160, -150), 2) == q


@pytest.mark.parametrize("q", [(1, 0), (-0.1, 0), (float("nan"), 0), (float("inf"), 0)])
def test_off_grid_rejected(q):
    with pytest.raises(ValueError):
        angleToIdx(q, (0, 0), 2)


def test_maze_boundaries_and_path_checks():
    maze = Maze(["P ."], (0, 0), 2)
    assert not maze.isValidMove(-0.1, 0)
    assert not maze.isValidMove(-2, 0)
    assert maze.isValidPath([]) != "Valid"
    assert maze.isValidPath([(0, 2), (0, 4)]) == "Wrong start"
    assert maze.isValidPath([(0, 0), (0, 4)]) == "Invalid edge"
    assert maze.isValidPath([(0, 0), (0, 2)]) == "Not a goal"
    with pytest.raises(ValueError):
        search(maze, "rrt")


def small_arm():
    return Arm((1, 1), [(0.5, 0, 0.05, [-2, 2]), (0.5, 0, 0.05, [-2, 2])])


def test_transform_restores_arm_and_goal_overlap():
    arm = small_arm()
    before = arm.getArmAngle()
    maze = transformToMaze(arm, [(2, 1, 0.1)], [], (3, 3), 2)
    assert arm.getArmAngle() == before
    assert maze.isObjective(*before)
    assert maze.getChar(*before) == "P"
    assert maze.getDimensions() == (3, 3)


def test_obstacle_overrides_goal_and_restore_after_error():
    arm = small_arm()
    with pytest.raises(ValueError, match="Start"):
        transformToMaze(arm, [(2, 1, 0.1)], [(1.5, 1, 0.1)], (3, 3), 2)
    assert arm.getArmAngle() == (0, 0)


def test_body_goal_is_invalid():
    with pytest.raises(ValueError, match="Start"):
        transformToMaze(small_arm(), [(1.3, 1, 0.1)], [], (3, 3), 2)


def test_empty_goal_does_not_exit_process():
    maze = transformToMaze(small_arm(), [], [], (3, 3), 2)
    assert maze.getObjectives() == []
