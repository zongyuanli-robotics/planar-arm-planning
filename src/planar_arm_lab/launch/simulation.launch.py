"""Standalone model simulation or demo backend; no hidden auto-planning."""

from pathlib import Path
import tempfile
import os
import json
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    OpaqueFunction,
    ExecuteProcess,
    RegisterEventHandler,
    EmitEvent,
    LogInfo,
)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from planar_arm_lab.support.scene import load_scene, package_share
from planar_arm_lab.support.model import robot_description
from planar_arm_lab.support.world_generator import render_world_sdf


def setup(context):
    get = lambda name: LaunchConfiguration(name).perform(context)
    flag = lambda name: get(name) == "true"
    scene = load_scene(get("scene"), empty=flag("empty"))
    if flag("run_planner") and flag("empty"):
        raise ValueError("Cannot plan in empty model-only scene")
    if flag("auto_exit") and not flag("run_planner"):
        raise ValueError("auto_exit requires run_planner")
    output = Path(get("output")).expanduser().resolve()
    if flag("run_planner"):
        output.mkdir(parents=True, exist_ok=True)
        (output / "execution.json").write_text(
            json.dumps(
                {
                    "status": "initializing",
                    "executed": False,
                    "scene": get("scene"),
                    "method": get("method"),
                },
                indent=2,
            )
            + "\n"
        )
    share = package_share()
    xml = robot_description(scene, sim=True)
    generated = Path(tempfile.mkdtemp(prefix="planar_arm_lab_"))
    world = generated / "world.sdf"
    world.write_text(render_world_sdf(scene))
    # No user-global Gazebo config is modified.
    args = ["gz", "sim", "-r", "-v", "2", str(world), "--force-version", "8"]
    if not flag("gui"):
        args.insert(2, "-s")
    else:
        args.extend(["--gui-config", str(share / "config/gazebo_gui.config")])
    # Run without the shell wrapper, so launch owns the actual simulator process.
    gazebo = ExecuteProcess(
        cmd=args,
        name="gazebo",
        output="screen",
        shell=False,
        additional_env={
            "GZ_SIM_SYSTEM_PLUGIN_PATH": os.pathsep.join(
                [
                    os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH", ""),
                    os.environ.get("LD_LIBRARY_PATH", ""),
                ]
            )
        },
        sigterm_timeout="10",
        sigkill_timeout="5",
        on_exit=[EmitEvent(event=Shutdown(reason="Gazebo exited"))],
    )
    rsp = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{"robot_description": xml, "use_sim_time": True}],
    )
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-topic",
            "robot_description",
            "-name",
            "planar_arm",
            "-allow_renaming",
            "false",
        ],
        output="screen",
    )
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        parameters=[{"config_file": str(share / "config/gz_bridge.yaml")}],
    )
    states = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_state_broadcaster", "--controller-manager-timeout", "40"],
        output="screen",
    )
    control = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "arm_controller",
            "--controller-manager-timeout",
            "40",
            "--param-file",
            str(share / "config/controllers.yaml"),
        ],
        output="screen",
    )
    planner = Node(
        package="planar_arm_lab",
        executable="planning_node",
        output="screen",
        parameters=[
            {
                "use_sim_time": True,
                "scene": get("scene"),
                "method": get("method"),
                "output": str(Path(get("output")).expanduser().resolve()),
                "execute": flag("execute"),
                "startup_delay": float(get("startup_delay")),
            }
        ],
    )

    def after(next_actions):
        def callback(event, context):
            if event.returncode != 0:
                if flag("run_planner"):
                    (output / "execution.json").write_text(
                        json.dumps(
                            {
                                "status": "failed",
                                "executed": False,
                                "error": f"Startup prerequisite exited with code {event.returncode}",
                            },
                            indent=2,
                        )
                        + "\n"
                    )
                return [
                    LogInfo(msg=f"Prerequisite process failed: {event.returncode}"),
                    EmitEvent(event=Shutdown(reason="Prerequisite failed")),
                ]
            return next_actions

        return callback

    actions = [
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=after([states]))),
        RegisterEventHandler(OnProcessExit(target_action=states, on_exit=after([control]))),
    ]
    if flag("run_planner"):
        actions.append(
            RegisterEventHandler(OnProcessExit(target_action=control, on_exit=after([planner])))
        )
        if flag("auto_exit"):
            actions.append(
                RegisterEventHandler(
                    OnProcessExit(
                        target_action=planner,
                        on_exit=[
                            EmitEvent(
                                event=Shutdown(
                                    reason="Planning node finished; inspect execution.json"
                                )
                            )
                        ],
                    )
                )
            )
    return actions + [gazebo, rsp, bridge, spawn]


def generate_launch_description():
    defaults = {
        "scene": "case1",
        "empty": "true",
        "gui": "true",
        "run_planner": "false",
        "method": "astar",
        "execute": "true",
        "auto_exit": "false",
        "startup_delay": "0",
        "output": "artifacts/execution",
    }
    return LaunchDescription(
        [DeclareLaunchArgument(k, default_value=v) for k, v in defaults.items()]
        + [OpaqueFunction(function=setup)]
    )
