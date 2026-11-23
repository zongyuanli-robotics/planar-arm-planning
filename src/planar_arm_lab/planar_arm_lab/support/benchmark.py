"""Search-only timing with the same precomputed safe graph for both algorithms."""

from time import perf_counter
from statistics import median
from ..student.search import search
from .validation import verify_path


def run_search(maze, scene, method, repeats=3):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    timings, counts, steps, paths = [], [], [], []
    for trial in range(repeats + 1):
        maze.resetStatesExplored()
        before = perf_counter()
        path = search(maze, method)
        elapsed = perf_counter() - before
        explored = maze.getStatesExplored()
        if path is None:
            raise ValueError("Search returned None: no path")
        verify_path(path, scene, maze)
        if trial:  # Exclude warm-up; path validation is also outside timing.
            timings.append(elapsed)
            counts.append(explored)
            steps.append(len(path) - 1)
            paths.append(path)
    if len(set(counts)) != 1 or len(set(steps)) != 1:
        raise ValueError("Search statistics are not reproducible across repeated runs")
    return paths[-1], dict(
        scene=scene.scene_id,
        algorithm=method,
        status="success",
        search_seconds_median=median(timings),
        expanded_nodes=counts[-1],
        path_steps=steps[-1],
        repeats=repeats,
        error="",
    )
