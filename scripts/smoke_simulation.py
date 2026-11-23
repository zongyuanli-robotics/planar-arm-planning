#!/usr/bin/env python3
"""Run both case1 methods in fresh headless simulators and require fresh success records."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for method in ("bfs", "astar"):
    output = ROOT / "artifacts" / "simulation_check" / method
    output.mkdir(parents=True, exist_ok=True)
    result_file = output / "execution.json"
    result_file.unlink(missing_ok=True)
    with (output / "launch.log").open("w") as log:
        process = subprocess.Popen(
            [
                "ros2",
                "launch",
                "planar_arm_lab",
                "demo.launch.py",
                "gui:=false",
                "auto_exit:=true",
                f"method:={method}",
                f"output:={output}",
            ],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            code = process.wait(timeout=120)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(process.pid, signal.SIGINT)
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=10)
            raise
    if code != 0 or not result_file.exists():
        raise RuntimeError(f"{method}: simulator failed; inspect {output / 'launch.log'}")
    result = json.loads(result_file.read_text())
    if result.get("status") != "success" or result.get("executed") is not True:
        raise RuntimeError(f"{method}: execution failed: {result}")
    print(
        f"PASS {method}: {result['path_steps']} steps, {result['feedback_samples']} feedback samples",
        flush=True,
    )
print("Both case1 algorithms passed actual Gazebo execution.")
