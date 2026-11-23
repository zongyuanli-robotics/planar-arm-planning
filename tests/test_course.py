from dataclasses import replace
from pathlib import Path
import json
import math
import xml.etree.ElementTree as ET
import pytest
from planar_arm_lab.support.scene import load_scene, scene_ids
from planar_arm_lab.support.validation import prepare_maze, verify_path, classify, edge_is_free
from planar_arm_lab.support.trajectory import time_parameterize, seconds_and_nanoseconds
from planar_arm_lab.support.execution_monitor import ExecutionMonitor
from planar_arm_lab.support.world_generator import render_world_sdf
from planar_arm_lab.student.search import search


@pytest.fixture(scope="module", params=scene_ids())
def prepared(request):
    scene = load_scene(request.param)
    return scene, prepare_maze(scene)


def test_course_solvable_safe_and_deterministic(prepared):
    scene, maze = prepared
    assert classify(scene.make_arm(), scene.start, scene) == " "
    assert len(maze.getObjectives()) > 5
    paths = [search(maze, m) for m in ("bfs", "astar")]
    for path in paths:
        assert verify_path(path, scene, maze)
        assert search(maze, "astar") == paths[1]
    assert len(paths[0]) == len(paths[1])
    assert all(len(q) == 2 for p in paths for q in p)


def test_shared_scenes_and_window():
    scenes = [load_scene(i) for i in scene_ids()]
    assert len(scenes) == 3
    assert len({s.start for s in scenes}) == 1
    assert len({s.links for s in scenes}) == 1
    assert len({s.obstacles for s in scenes}) == 3
    with pytest.raises(ValueError):
        load_scene("case4")
    assert not load_scene(empty=True).obstacles


def test_world_geometry_and_marker():
    scene = load_scene()
    root = ET.fromstring(render_world_sdf(scene))
    assert len(root.findall('.//model[static="true"]')) >= len(scene.obstacles) + 5
    goals = [m for m in root.findall(".//model") if m.get("name", "").startswith("goal_")]
    assert goals and all(m.find(".//collision") is None for m in goals)
    obstacles = [m for m in root.findall(".//model") if m.get("name", "").startswith("obstacle_")]
    assert len(obstacles) == len(scene.obstacles)
    for model, (_, _, radius) in zip(obstacles, scene.obstacles):
        assert float(model.find(".//collision/geometry/cylinder/radius").text) == radius


def test_time_parameterization():
    settings = load_scene().trajectory
    waypoints = time_parameterize([(0, 0), (0.1, 0), (0.1, 0.2)], settings)
    assert all(a.time_from_start < b.time_from_start for a, b in zip(waypoints, waypoints[1:]))
    for a, b in zip(waypoints, waypoints[1:]):
        assert (
            max(abs(x - y) for x, y in zip(a.positions, b.positions))
            / (b.time_from_start - a.time_from_start)
            <= max(settings.max_velocity) + 1e-10
        )
    assert seconds_and_nanoseconds(1.9999999999) == (2, 0)
    with pytest.raises(ValueError):
        time_parameterize([], settings)
    with pytest.raises(ValueError):
        seconds_and_nanoseconds(-1)


def test_monitor_invalid_feedback_and_export(tmp_path):
    scene = load_scene()
    monitor = ExecutionMonitor(scene)
    monitor.record(0, tuple(math.radians(x) for x in scene.start))
    assert len(monitor.rows) == 1 and not monitor.errors
    monitor.record(1, (float("nan"), 0))
    assert monitor.errors
    monitor.save(tmp_path / "feedback.csv")
    assert "joint1_rad" in (tmp_path / "feedback.csv").read_text()


def test_mid_edge_collision_is_detected():
    scene = load_scene()
    # Both endpoints can be clear while their connecting motion crosses an obstacle.
    scene = replace(scene, obstacles=((3.1, 2.1, 0.01),), goals=(), edge_resolution=0.25)
    arm = scene.make_arm()
    a = (-10, 0)
    b = (10, 0)
    assert classify(arm, a, scene) != "%" and classify(arm, b, scene) != "%"
    assert not edge_is_free(a, b, scene)


def test_dense_path_recheck(prepared):
    scene, maze = prepared
    dense_scene = replace(scene, edge_resolution=0.05)
    for method in ("bfs", "astar"):
        assert verify_path(search(maze, method), dense_scene, maze)
