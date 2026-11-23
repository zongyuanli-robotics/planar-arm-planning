import math
import xml.etree.ElementTree as ET
import pytest

xacro = pytest.importorskip("xacro")
from planar_arm_lab.support.model import robot_description, validate_model
from planar_arm_lab.support.scene import load_scene


@pytest.mark.parametrize("starter,sim", [(True, False), (False, False), (False, True)])
def test_model_modes(starter, sim):
    scene = load_scene()
    xml = robot_description(scene, starter=starter, sim=sim)
    root = ET.fromstring(xml)
    assert validate_model(xml, scene, starter)
    assert (root.find("ros2_control") is not None) == (sim and not starter)
    if starter:
        assert len(root.findall("joint")) == 1


def test_model_rejects_wrong_axis():
    scene = load_scene()
    xml = robot_description(scene).replace('xyz="0 0 1"', 'xyz="0 1 0"')
    with pytest.raises(ValueError):
        validate_model(xml, scene)


@pytest.mark.parametrize("q", [(0, 0), (-90, 0), (90, -90), (30, 60), (-140, 120)])
def test_urdf_chain_agrees_with_analytic_fk(q):
    import numpy as np

    scene = load_scene()
    root = ET.fromstring(robot_description(scene))
    children = {j.find("child").get("link"): j for j in root.findall("joint")}
    chain = []
    link = "tool0"
    while link != "world":
        j = children[link]
        chain.append(j)
        link = j.find("parent").get("link")
    transform = np.eye(4)
    for j in reversed(chain):
        origin = j.find("origin")
        xyz = [float(v) for v in origin.get("xyz", "0 0 0").split()]
        translation = np.eye(4)
        translation[:3, 3] = xyz
        transform = transform @ translation
        if j.get("type") == "revolute":
            theta = math.radians(q[int(j.get("name")[-1]) - 1])
            c, s = math.cos(theta), math.sin(theta)
            transform = transform @ np.array(
                [[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
            )
    a, b = map(math.radians, q)
    expected = (
        scene.base[0] + math.cos(a) + 0.8 * math.cos(a + b),
        scene.base[1] + math.sin(a) + 0.8 * math.sin(a + b),
        scene.plane_height,
    )
    assert tuple(transform[:3, 3]) == pytest.approx(expected)


@pytest.mark.parametrize(
    "old,new", [('xyz="0 0 1"', 'xyz="nan 0 1"'), ('size="1.0 0.06 0.06"', 'size="1.0 nan 0.06"')]
)
def test_model_rejects_nonfinite_values(old, new):
    scene = load_scene()
    xml = robot_description(scene)
    assert old in xml
    with pytest.raises(ValueError):
        validate_model(xml.replace(old, new), scene)


def test_model_preview_uses_no_algorithm(monkeypatch):
    from planar_arm_lab.student import geometry, transform, search

    def unfinished(*args, **kwargs):
        raise NotImplementedError("student task not completed")

    for name in (
        "computeCoordinate",
        "doesArmTouchObjects",
        "doesArmTipTouchGoals",
        "isArmWithinWindow",
    ):
        monkeypatch.setattr(geometry, name, unfinished)
    monkeypatch.setattr(transform, "transformToMaze", unfinished)
    monkeypatch.setattr(search, "search", unfinished)
    scene = load_scene()
    assert "<robot" in robot_description(scene, starter=True)
    assert "<robot" in robot_description(scene, starter=False)
