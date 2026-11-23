"""Record feedback-derived kinematics, not an independent tip sensor."""

import csv
import math
from pathlib import Path
from .validation import classify, edge_is_free


class ExecutionMonitor:
    def __init__(self, scene):
        self.scene = scene
        self.arm = scene.make_arm()
        self.rows = []
        self.errors = []
        self.previous = None

    def record(self, t, positions):
        if len(positions) != 2 or not all(math.isfinite(v) for v in positions):
            self.errors.append("Non-finite/incomplete joint feedback")
            return
        q = tuple(math.degrees(v) for v in positions)
        state = classify(self.arm, q, self.scene)
        if state == "%":
            self.errors.append("Invalid configuration in feedback")
        if self.previous is not None and not edge_is_free(self.previous, q, self.scene, self.arm):
            self.errors.append("Invalid sampled feedback transition")
        self.arm.setArmAngle(q)
        tip = self.arm.getEnd()
        self.rows.append((t, *positions, *tip, state))
        self.previous = q

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["sim_seconds", "joint1_rad", "joint2_rad", "tip_x_m", "tip_y_m", "classification"]
            )
            writer.writerows(self.rows)
