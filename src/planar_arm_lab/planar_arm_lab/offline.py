"""Offline CLI: no ROS runtime or display required."""

import argparse
import csv
import json
from pathlib import Path
from .support.scene import load_scene, scene_ids
from .support.validation import prepare_maze
from .support.visualization import render
from .support.benchmark import run_search
from .student.transform import transformToMaze


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=["cspace", "plan", "compare"], required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--scene", choices=scene_ids())
    group.add_argument("--scene-set", choices=["course-three"])
    parser.add_argument("--method", choices=["bfs", "astar"], default="astar")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("artifacts"))
    args = parser.parse_args(argv)
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    failed = False
    for scene_id in scene_ids() if args.scene_set else [args.scene or "case1"]:
        scene = load_scene(scene_id)
        maze = None
        try:
            maze = transformToMaze(
                scene.make_arm(), scene.goals, scene.obstacles, scene.window, scene.granularity
            )
            render(scene, maze, args.output / f"04_cspace_{scene_id}.png")
            if args.task == "cspace":
                continue
            prepare_maze(scene, maze)
        except Exception as exc:
            failed = True
            print(f"{scene_id}: FAILED: {exc}", flush=True)
            render(scene, maze, args.output / f"04_cspace_{scene_id}.png", error=exc)
            methods = ["bfs", "astar"] if args.task == "compare" else [args.method]
            for method in methods if args.task != "cspace" else ["cspace"]:
                rows.append(
                    dict(
                        scene=scene_id,
                        algorithm=method,
                        status="failed",
                        search_seconds_median="",
                        expanded_nodes="",
                        path_steps="",
                        repeats=args.repeats,
                        error=str(exc),
                    )
                )
                if method != "cspace":
                    (args.output / f"path_{method}_{scene_id}.json").unlink(missing_ok=True)
                    render(
                        scene,
                        maze,
                        args.output / f"05_path_{method}_{scene_id}.png",
                        method=method,
                        error=exc,
                    )
            continue
        for method in ["bfs", "astar"] if args.task == "compare" else [args.method]:
            target = args.output / f"05_path_{method}_{scene_id}.png"
            pathfile = args.output / f"path_{method}_{scene_id}.json"
            try:
                path, row = run_search(maze, scene, method, args.repeats)
                render(scene, maze, target, path, method)
                pathfile.write_text(
                    json.dumps(
                        dict(scene=scene_id, algorithm=method, angle_unit="degrees", path=path),
                        indent=2,
                    )
                    + "\n"
                )
            except Exception as exc:
                failed = True
                pathfile.unlink(missing_ok=True)  # Do not leave an old successful path behind.
                row = dict(
                    scene=scene_id,
                    algorithm=method,
                    status="failed",
                    search_seconds_median="",
                    expanded_nodes="",
                    path_steps="",
                    repeats=args.repeats,
                    error=str(exc),
                )
                render(scene, maze, target, method=method, error=exc)
            rows.append(row)
            print(row, flush=True)
    if rows:
        stem = "comparison" if args.task == "compare" else args.task + "_results"
        with (args.output / (stem + ".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (args.output / (stem + ".json")).write_text(json.dumps(rows, indent=2) + "\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
