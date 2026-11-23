"""World generation adapted from the existing course prototype."""

from xml.sax.saxutils import escape
from .scene import Scene


def _material(red: float, green: float, blue: float) -> str:
    rgba = f"{red:.3f} {green:.3f} {blue:.3f} 1"
    return f"<material><ambient>{rgba}</ambient><diffuse>{rgba}</diffuse></material>"


def _box_model(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    color: tuple[float, float, float],
) -> str:
    pose = " ".join(f"{value:.6f}" for value in (*center, 0.0, 0.0, 0.0))
    dimensions = " ".join(f"{value:.6f}" for value in size)
    material = _material(*color)
    safe_name = escape(name)
    return f"""
    <model name="{safe_name}">
      <static>true</static>
      <pose>{pose}</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{dimensions}</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>{dimensions}</size></box></geometry>{material}</visual>
      </link>
    </model>"""


def _cylinder_model(
    name: str,
    center: tuple[float, float],
    radius: float,
    height: float,
) -> str:
    safe_name = escape(name)
    material = _material(0.90, 0.16, 0.16)
    return f"""
    <model name="{safe_name}">
      <static>true</static>
      <pose>{center[0]:.6f} {center[1]:.6f} {height / 2.0:.6f} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><cylinder><radius>{radius:.6f}</radius><length>{height:.6f}</length></cylinder></geometry></collision>
        <visual name="visual"><geometry><cylinder><radius>{radius:.6f}</radius><length>{height:.6f}</length></cylinder></geometry>{material}</visual>
      </link>
    </model>"""


def render_world_sdf(scene):
    width, height = scene.window
    margin = scene.fence_margin
    t = 0.08
    z = 0.3
    wall_models = [
        _box_model(
            "fence_left",
            (-margin - t / 2, height / 2, z),
            (t, height + 2 * margin + 2 * t, 2 * z),
            (0.2, 0.28, 0.4),
        ),
        _box_model(
            "fence_right",
            (width + margin + t / 2, height / 2, z),
            (t, height + 2 * margin + 2 * t, 2 * z),
            (0.2, 0.28, 0.4),
        ),
        _box_model(
            "fence_bottom",
            (width / 2, -margin - t / 2, z),
            (width + 2 * margin, t, 2 * z),
            (0.2, 0.28, 0.4),
        ),
        _box_model(
            "fence_top",
            (width / 2, height + margin + t / 2, z),
            (width + 2 * margin, t, 2 * z),
            (0.2, 0.28, 0.4),
        ),
    ]
    obstacles = [
        _cylinder_model(f"obstacle_{i}", (x, y), r, 0.65)
        for i, (x, y, r) in enumerate(scene.obstacles)
    ]
    goals = []
    for i, (x, y, r) in enumerate(scene.goals):
        goals.append(
            f'<model name="goal_{i}"><static>true</static><pose>{x} {y} {scene.plane_height-.04} 0 0 0</pose><link name="marker"><visual name="goal"><geometry><cylinder><radius>{r}</radius><length>0.012</length></cylinder></geometry>{_material(.1,.8,.35)}</visual></link></model>'
        )
    models = "".join(wall_models + obstacles + goals)
    return f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="course_world">
    <physics name="4ms" type="ignored">
      <max_step_size>0.004</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>

    <light type="directional" name="sun">
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.85 0.85 0.85 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.5 0.1 -0.9</direction>
    </light>

    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision"><geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry></collision>
        <visual name="visual"><geometry><plane><normal>0 0 1</normal><size>20 20</size></plane></geometry>{_material(0.82, 0.84, 0.86)}</visual>
      </link>
    </model>
{models}
  </world>
</sdf>
"""
