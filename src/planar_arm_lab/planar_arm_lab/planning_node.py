"""Plan, validate, execute and inspect actual joint feedback.
Action dispatch and bounded waits adapted from the previous course prototype.
"""

import json
import math
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from action_msgs.msg import GoalStatus
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from sensor_msgs.msg import JointState
from .support.scene import load_scene
from .support.validation import prepare_maze, verify_path, classify
from .support.trajectory import time_parameterize, seconds_and_nanoseconds
from .support.execution_monitor import ExecutionMonitor
from .support.visualization import render
from .student.search import search


class PlanningNode(Node):
    def __init__(self):
        super().__init__("course_planning")
        for name, value in dict(
            scene="case1",
            method="astar",
            output="artifacts/execution",
            execute=True,
            startup_delay=0.0,
        ).items():
            self.declare_parameter(name, value)
        self.scene = load_scene(self.get_parameter("scene").value)
        self.output = Path(self.get_parameter("output").value).expanduser().resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.latest = None
        self.received = 0.0
        self.recording = False
        self.last_record = -1.0
        self.monitor = ExecutionMonitor(self.scene)
        self.create_subscription(JointState, "/joint_states", self.on_state, 20)
        self.client = ActionClient(
            self, FollowJointTrajectory, "/arm_controller/follow_joint_trajectory"
        )
        self.goal_handle = None
        self.result = {
            "scene": self.scene.scene_id,
            "method": self.get_parameter("method").value,
            "status": "running",
            "executed": False,
        }
        self.write_result()

    def write_result(self):
        temp = self.output / "execution.json.tmp"
        temp.write_text(json.dumps(self.result, indent=2) + "\n")
        temp.replace(self.output / "execution.json")

    def on_state(self, msg):
        if not all(n in msg.name for n in ("joint1", "joint2")):
            return
        try:
            self.latest = tuple(msg.position[msg.name.index(n)] for n in ("joint1", "joint2"))
        except IndexError:
            return
        self.received = time.monotonic()
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        if self.recording and t - self.last_record >= 0.019:
            self.monitor.record(t, self.latest)
            self.last_record = t

    def spin_for(self, seconds):
        deadline = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.03)

    def wait_future(self, future, timeout):
        deadline = time.monotonic() + timeout
        while rclpy.ok() and not future.done() and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.recording and self.monitor.errors:
                raise RuntimeError(self.monitor.errors[0])
            if self.recording and time.monotonic() - self.received > 0.75:
                raise RuntimeError("Joint feedback became stale during execution")
        if not future.done():
            raise TimeoutError("ROS action timeout")
        return future.result()

    def run(self):
        scene = self.scene
        method = self.result["method"]
        self.get_logger().info(
            f"Preparing {scene.scene_id} with {method}; degrees -> radians at execution boundary"
        )
        maze = prepare_maze(scene)
        path = search(maze, method)
        verify_path(path, scene, maze)
        render(scene, maze, self.output / f"05_path_{method}_{scene.scene_id}.png", path, method)
        (self.output / "planned_path.json").write_text(
            json.dumps({"angle_unit": "degrees", "path": path}, indent=2) + "\n"
        )
        self.result["path_steps"] = len(path) - 1
        if not self.get_parameter("execute").value:
            self.result["status"] = "planned_only"
            return
        deadline = time.monotonic() + 20
        while self.latest is None and time.monotonic() < deadline:
            rclpy.spin_once(self, timeout_sec=0.1)
        if self.latest is None:
            raise TimeoutError("No joint state feedback")
        if not self.client.wait_for_server(timeout_sec=20):
            raise TimeoutError("Trajectory controller unavailable")
        self.spin_for(max(0.5, self.get_parameter("startup_delay").value))
        if time.monotonic() - self.received > 0.5:
            raise RuntimeError("Stale initial joint state")
        start = tuple(math.radians(x) for x in scene.start)
        if (
            not all(math.isfinite(v) for v in self.latest)
            or max(abs(a - b) for a, b in zip(start, self.latest)) > 0.02
        ):
            raise RuntimeError(f"Initial state mismatch: actual {self.latest}, expected {start}")
        # Position-only waypoints use piecewise-linear position interpolation.
        radians = [tuple(math.radians(x) for x in q) for q in path]
        timed = time_parameterize(radians, scene.trajectory)
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = ["joint1", "joint2"]
        for waypoint in timed:
            point = JointTrajectoryPoint()
            point.positions = list(waypoint.positions)
            point.time_from_start.sec, point.time_from_start.nanosec = seconds_and_nanoseconds(
                waypoint.time_from_start
            )
            goal.trajectory.points.append(point)
        self.recording = True
        self.result["executed"] = True
        self.goal_handle = self.wait_future(self.client.send_goal_async(goal), 10)
        if not self.goal_handle.accepted:
            raise RuntimeError("Controller rejected trajectory")
        self.get_logger().info(
            f"Executing {len(path)-1} steps over {timed[-1].time_from_start:.2f} simulation seconds"
        )
        outcome = self.wait_future(
            self.goal_handle.get_result_async(), max(30, timed[-1].time_from_start * 4 + 15)
        )
        if (
            outcome.status != GoalStatus.STATUS_SUCCEEDED
            or outcome.result.error_code != FollowJointTrajectory.Result.SUCCESSFUL
        ):
            raise RuntimeError(
                f"Controller failed: {outcome.result.error_code} {outcome.result.error_string}"
            )
        self.spin_for(0.6)
        if time.monotonic() - self.received > 0.5:
            raise RuntimeError("Stale final feedback")
        q = tuple(math.degrees(v) for v in self.latest)
        if classify(self.monitor.arm, q, scene) != ".":
            raise RuntimeError("Feedback-derived tip did not reach legal goal region")
        if self.monitor.errors:
            raise RuntimeError(self.monitor.errors[0])
        if not self.monitor.rows:
            raise RuntimeError("No execution samples recorded")
        self.result.update(
            status="success",
            feedback_samples=len(self.monitor.rows),
            actual_final_degrees=q,
            actual_tip_xy=self.monitor.arm.getEnd(),
            planned_final_degrees=path[-1],
            max_final_joint_error_rad=max(abs(a - b) for a, b in zip(self.latest, radians[-1])),
            goal_distance_m=math.dist(self.monitor.arm.getEnd(), scene.goals[0][:2]),
            goal_radius_m=scene.goals[0][2],
            sampling_note="Feedback-derived FK and finite edge samples; not a continuous collision proof.",
        )
        self.get_logger().info("SUCCESS: actual feedback reached the legal goal region")


def main(args=None):
    rclpy.init(args=args)
    node = None
    code = 0
    try:
        node = PlanningNode()
        node.run()
    except (Exception, KeyboardInterrupt) as exc:
        code = 1
        if node:
            node.recording = False
            node.result.update(status="failed", error=str(exc) or "Interrupted")
            node.get_logger().error(node.result["error"])
            if node.goal_handle and node.goal_handle.accepted:
                try:
                    node.wait_future(node.goal_handle.cancel_goal_async(), 3)
                except Exception:
                    pass
        else:
            print(f"Planning initialization failed: {exc}", flush=True)
    finally:
        if node:
            node.recording = False
            node.monitor.save(node.output / "joint_feedback.csv")
            node.write_result()
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    return code
