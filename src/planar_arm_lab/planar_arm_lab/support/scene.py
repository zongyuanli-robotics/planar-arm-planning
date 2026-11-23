"""Shared scene source for geometry, model parameters, plots and simulation."""

from dataclasses import dataclass
from pathlib import Path
import math
import yaml
from ..student.arm import Arm
from ..student.util import angleToIdx


@dataclass(frozen=True)
class TrajectorySettings:
    max_velocity: tuple
    minimum_segment_time: float
    start_delay: float


Configuration = tuple[float, float]


@dataclass(frozen=True)
class Scene:
    scene_id: str
    window: tuple
    base: tuple
    links: tuple
    obstacles: tuple
    goals: tuple
    granularity: float
    edge_resolution: float
    plane_height: float
    link_width: float
    link_height: float
    fence_margin: float
    trajectory: TrajectorySettings

    @property
    def start(self):
        return tuple(link[1] for link in self.links)

    @property
    def limits(self):
        return tuple(link[3] for link in self.links)

    def make_arm(self):
        return Arm(self.base, self.links)


def package_share():
    try:
        from ament_index_python.packages import get_package_share_directory

        return Path(get_package_share_directory("planar_arm_lab"))
    except (ImportError, LookupError):
        return Path(__file__).resolve().parents[2]


def scene_ids(config_dir=None):
    root = Path(config_dir) if config_dir else package_share() / "config"
    data = yaml.safe_load((root / "scene_set.yaml").read_text())
    if data["name"] != "course-three" or list(data["scenes"]) != ["case1", "case2", "case3"]:
        raise ValueError("Expected frozen course-three scenes case1, case2, case3")
    return tuple(data["scenes"])


def load_scene(scene_id=None, config_dir=None, empty=False):
    root = Path(config_dir) if config_dir else package_share() / "config"
    common = yaml.safe_load((root / "scene.yaml").read_text())
    scene_id = scene_id or common["scene_id"]
    if scene_id not in scene_ids(root):
        raise ValueError(f"Unknown scene: {scene_id}")
    layouts = yaml.safe_load((root / "scene_set.yaml").read_text())
    layout = (
        yaml.safe_load((root / "empty_scene.yaml").read_text())
        if empty
        else layouts["scenes"][scene_id]
    )
    links = tuple((float(a), float(b), float(c), tuple(d)) for a, b, c, d in common["arm_links"])
    settings = common["trajectory"]
    scene = Scene(
        scene_id,
        tuple(common["window"]),
        tuple(common["arm_base"]),
        links,
        tuple(tuple(c) for c in layout["obstacles"]),
        tuple(tuple(c) for c in layout["goals"]),
        common["granularity"],
        common["edge_resolution"],
        common["plane_height"],
        common["link_width"],
        common["link_height"],
        common["fence_margin"],
        TrajectorySettings(
            tuple(settings["max_velocity"]),
            settings["minimum_segment_time"],
            settings["start_delay"],
        ),
    )
    if len(links) != 2 or len(scene.window) != 2 or len(scene.base) != 2:
        raise ValueError("Expected 2R scene")
    scalars = (
        list(scene.window)
        + list(scene.base)
        + [
            scene.granularity,
            scene.edge_resolution,
            scene.plane_height,
            scene.link_width,
            scene.link_height,
            scene.fence_margin,
        ]
    )
    scalars += [v for c in scene.obstacles + scene.goals for v in c]
    scalars += [v for link in links for v in (*link[:3], *link[3])]
    scalars += [
        *scene.trajectory.max_velocity,
        scene.trajectory.minimum_segment_time,
        scene.trajectory.start_delay,
    ]
    if not all(math.isfinite(v) for v in scalars):
        raise ValueError("Non-finite scene parameter")
    if min(scene.window) <= 0 or not 0 < scene.edge_resolution <= scene.granularity:
        raise ValueError("Invalid dimensions/resolution")
    if not 0 < scene.link_width < 2 * min(l[2] for l in links):
        raise ValueError("Padding must cover link width with margin")
    if min(scene.plane_height, scene.link_height, scene.fence_margin) <= 0:
        raise ValueError("Invalid physical dimensions")
    if scene.fence_margin <= max(l[2] for l in links):
        raise ValueError("Fence margin too small")
    if any(l[0] <= 0 or not l[3][0] <= l[1] <= l[3][1] or l[3][0] >= l[3][1] for l in links):
        raise ValueError("Invalid arm parameters")
    offsets = tuple(l[3][0] for l in links)
    angleToIdx(scene.start, offsets, scene.granularity)
    angleToIdx(tuple(l[3][1] for l in links), offsets, scene.granularity)
    if not empty and len(scene.goals) != 1:
        raise ValueError("Course scenes need one goal circle")
    if any(
        r <= 0 or not (r <= x <= scene.window[0] - r and r <= y <= scene.window[1] - r)
        for x, y, r in scene.obstacles + scene.goals
    ):
        raise ValueError("Invalid circle")
    if (
        min(scene.trajectory.max_velocity) <= 0
        or scene.trajectory.minimum_segment_time <= 0
        or scene.trajectory.start_delay <= 0
    ):
        raise ValueError("Invalid trajectory settings")
    return scene
