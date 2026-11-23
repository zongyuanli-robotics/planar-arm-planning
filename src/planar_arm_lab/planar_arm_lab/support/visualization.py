"""Per-scene figures; workspace and C-space are two views of the same result."""

from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Circle, Patch


def render(scene, maze, filename, path=None, method=None, error=None):
    fig, (ax, cs) = plt.subplots(1, 2, figsize=(12, 5.2), constrained_layout=True)
    ax.set(
        xlim=(0, scene.window[0]),
        ylim=(0, scene.window[1]),
        aspect="equal",
        xlabel="X (m)",
        ylabel="Y (m)",
        title="Workspace",
    )
    ax.grid(alpha=0.18)
    for x, y, r in scene.obstacles:
        ax.add_patch(Circle((x, y), r, color="#cf5252"))
    for x, y, r in scene.goals:
        ax.add_patch(Circle((x, y), r, color="#44b47c", alpha=0.7))
    arm = scene.make_arm()
    if path:
        tips = []
        stride = max(1, len(path) // 10)
        poses = path[::stride] + [path[-1]]
        for q in path:
            arm.setArmAngle(q)
            tips.append(arm.getEnd())
        ax.plot(*zip(*tips), color="#186bd0", linewidth=1.5, label="Planned tip path")
        for q in poses:
            arm.setArmAngle(q)
            for a, b in arm.getArmPos():
                ax.plot(*zip(a, b), color="#3165a8", alpha=0.16, lw=3)
    arm.setArmAngle(scene.start)
    for a, b in arm.getArmPos():
        ax.plot(*zip(a, b), color="#374151", lw=3)
    ax.plot(*scene.base, "ko", ms=7)
    ax.plot(*arm.getEnd(), "o", color="#f0b000", ms=8, label="Start tip")
    if path:
        arm.setArmAngle(path[-1])
        for a, b in arm.getArmPos():
            ax.plot(*zip(a, b), color="#186bd0", lw=3)
    ax.legend(loc="upper left", fontsize=8)
    if maze is not None:
        grid = np.array(
            [[{"%": 0, " ": 1, ".": 2, "P": 3}[c] for c in row] for row in maze.get_map()]
        )
        g = maze.granularity
        a, b = maze.offsets
        n, m = maze.getDimensions()
        cs.imshow(
            grid.T,
            origin="lower",
            extent=(a - g / 2, a + (n - 0.5) * g, b - g / 2, b + (m - 0.5) * g),
            cmap=ListedColormap(["#374151", "#f1f5f9", "#44b47c", "#f0b000"]),
            norm=BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5], 4),
            aspect="auto",
            interpolation="nearest",
        )
        if path:
            cs.plot(*zip(*path), color="#186bd0", lw=1.6)
        cs.scatter(*maze.getStart(), c="#f0b000", edgecolors="black", s=35, zorder=5)
    cs.set(
        xlabel="Joint 1 (degrees)",
        ylabel="Joint 2 relative angle (degrees)",
        title="Configuration space",
    )
    cs.legend(
        handles=[
            Patch(color=c, label=l)
            for c, l in [
                ("#374151", "Blocked"),
                ("#f1f5f9", "Free"),
                ("#44b47c", "Goal"),
                ("#f0b000", "Start"),
            ]
        ],
        fontsize=8,
        loc="upper right",
    )
    fig.suptitle(
        f"{scene.scene_id} | "
        + (method.upper() if method else "C-space")
        + (f" | {len(path)-1} steps" if path else ""),
        fontsize=15,
        fontweight="bold",
    )
    if error:
        fig.text(0.5, 0.02, "FAILED: " + str(error)[:150], ha="center", color="red", fontsize=9)
    out = Path(filename)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
