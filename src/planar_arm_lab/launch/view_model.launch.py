"""BME-style model inspection: RSP + joint state publisher + RViz; course 2R adaptation."""

import math
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from planar_arm_lab.support.scene import load_scene, package_share
from planar_arm_lab.support.model import robot_description


def setup(context):
    starter = LaunchConfiguration("starter").perform(context) == "true"
    gui = LaunchConfiguration("gui").perform(context) == "true"
    scene = load_scene()
    xml = robot_description(scene, starter=starter)
    return [
        Node(
            package="robot_state_publisher",
            executable="robot_state_publisher",
            parameters=[{"robot_description": xml}],
        ),
        Node(
            package="joint_state_publisher_gui" if gui and not starter else "joint_state_publisher",
            executable=(
                "joint_state_publisher_gui" if gui and not starter else "joint_state_publisher"
            ),
            parameters=[
                {
                    "zeros.joint1": math.radians(scene.start[0]),
                    "zeros.joint2": math.radians(scene.start[1]),
                }
            ],
        ),
        Node(
            package="rviz2",
            executable="rviz2",
            arguments=["-d", str(package_share() / "rviz/arm.rviz")],
        ),
    ]


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("starter", default_value="false", choices=["true", "false"]),
            DeclareLaunchArgument("gui", default_value="true", choices=["true", "false"]),
            OpaqueFunction(function=setup),
        ]
    )
