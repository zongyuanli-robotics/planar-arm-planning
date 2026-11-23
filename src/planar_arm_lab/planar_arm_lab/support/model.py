"""Expand and validate the course model against the shared configuration."""

import math
import xml.etree.ElementTree as ET
import xacro
import numpy as np
from .scene import package_share


def robot_description(scene, starter=False, sim=False):
    root = package_share()
    values = dict(
        base_x=scene.base[0],
        base_y=scene.base[1],
        plane_height=scene.plane_height,
        length1=scene.links[0][0],
        length2=scene.links[1][0],
        link_width=scene.link_width,
        link_height=scene.link_height,
        sim=str(sim).lower(),
        controllers_file=root / "config/controllers.yaml",
    )
    for i in range(2):
        values[f"initial_theta{i+1}"] = math.radians(scene.start[i])
        values[f"joint{i+1}_lower"] = math.radians(scene.limits[i][0])
        values[f"joint{i+1}_upper"] = math.radians(scene.limits[i][1])
    filename = root / "urdf" / ("starter.urdf.xacro" if starter else "two_r_arm.urdf.xacro")
    xml = xacro.process_file(str(filename), mappings={k: str(v) for k, v in values.items()}).toxml()
    validate_model(xml, scene, starter)
    return xml


def validate_model(xml, scene, starter=False):
    root = ET.fromstring(xml)
    joints = {j.attrib["name"]: j for j in root.findall("joint")}
    links = {j.attrib["name"]: j for j in root.findall("link")}

    def close(actual, expected):
        if len(actual) != len(expected) or any(
            not math.isfinite(a) or abs(a - b) > 1e-7 for a, b in zip(actual, expected)
        ):
            raise ValueError(f"Model parameter mismatch: {actual} != {expected}")

    def xyz(node, default="0 0 0"):
        return [
            float(x)
            for x in (node.attrib.get("xyz", default) if node is not None else default).split()
        ]

    base = joints["world_to_base"]
    if (
        base.get("type") != "fixed"
        or base.find("parent").get("link") != "world"
        or base.find("child").get("link") != "base_link"
    ):
        raise ValueError("Fixed world -> base_link required")
    close(xyz(base.find("origin")), [*scene.base, scene.plane_height])
    close([float(v) for v in base.find("origin").get("rpy", "0 0 0").split()], [0, 0, 0])
    if starter:
        return True
    if {n for n, j in joints.items() if j.get("type") != "fixed"} != {"joint1", "joint2"}:
        raise ValueError("Exactly joint1 and joint2 may move")
    for i in range(2):
        j = joints[f"joint{i+1}"]
        length = scene.links[i][0]
        if (
            j.get("type") != "revolute"
            or j.find("parent").get("link") != ("base_link" if i == 0 else "link1")
            or j.find("child").get("link") != f"link{i+1}"
        ):
            raise ValueError("Wrong joint tree/type")
        close(xyz(j.find("axis")), [0, 0, 1])
        close(xyz(j.find("origin")), [0 if i == 0 else scene.links[0][0], 0, 0])
        if j.find("origin") is not None:
            close([float(v) for v in j.find("origin").get("rpy", "0 0 0").split()], [0, 0, 0])
        limit = j.find("limit")
        close(
            [float(limit.get("lower")), float(limit.get("upper"))],
            [math.radians(v) for v in scene.limits[i]],
        )
        link = links[f"link{i+1}"]
        for kind in ("visual", "collision"):
            item = link.find(kind)
            close(xyz(item.find("origin")), [length / 2, 0, 0])
            close([float(v) for v in item.find("origin").get("rpy", "0 0 0").split()], [0, 0, 0])
            close(
                [float(v) for v in item.find("geometry/box").get("size").split()],
                [length, scene.link_width, scene.link_height],
            )
        mass = float(link.find("inertial/mass").get("value"))
        if not math.isfinite(mass) or mass <= 0:
            raise ValueError("Mass must be finite and positive")
        inertia = link.find("inertial/inertia")
        values = [float(inertia.get(k)) for k in ("ixx", "iyy", "izz", "ixy", "ixz", "iyz")]

        xx, yy, zz, xy, xz, yz = values
        tensor = np.array([[xx, xy, xz], [xy, yy, yz], [xz, yz, zz]])
        if not np.all(np.isfinite(tensor)) or min(np.linalg.eigvalsh(tensor)) <= 0:
            raise ValueError("Inertia must be finite and positive definite")
    tool = [j for j in joints.values() if j.find("child").get("link") == "tool0"]
    if (
        len(tool) != 1
        or tool[0].get("type") != "fixed"
        or tool[0].find("parent").get("link") != "link2"
    ):
        raise ValueError("tool0 must be fixed to link2")
    close(xyz(tool[0].find("origin")), [scene.links[1][0], 0, 0])
    return True
