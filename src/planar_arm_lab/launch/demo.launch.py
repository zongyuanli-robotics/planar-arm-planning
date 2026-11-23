"""Course case1 demonstration: same simulator with planning explicitly enabled."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from planar_arm_lab.support.scene import package_share


def generate_launch_description():
    defaults = {
        "method": "astar",
        "gui": "true",
        "execute": "true",
        "auto_exit": "false",
        "startup_delay": "0",
        "output": "artifacts/execution",
    }
    arguments = {k: LaunchConfiguration(k) for k in defaults}
    arguments.update(scene="case1", empty="false", run_planner="true")
    return LaunchDescription(
        [DeclareLaunchArgument(k, default_value=v) for k, v in defaults.items()]
        + [
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(str(package_share() / "launch/simulation.launch.py")),
                launch_arguments=arguments.items(),
            )
        ]
    )
