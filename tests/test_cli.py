import csv
import json
from planar_arm_lab import offline


def test_failure_exports_all_scenes(tmp_path, monkeypatch):
    def fail(*args):
        raise NotImplementedError("not implemented")

    (tmp_path / "path_bfs_case1.json").write_text("old successful result")
    monkeypatch.setattr(offline, "transformToMaze", fail)
    assert (
        offline.main(
            ["--task", "compare", "--scene-set", "course-three", "--output", str(tmp_path)]
        )
        == 1
    )
    assert len(list(tmp_path.glob("04_*.png"))) == 3
    assert len(list(tmp_path.glob("05_*.png"))) == 6
    rows = list(csv.DictReader((tmp_path / "comparison.csv").open()))
    assert len(rows) == 6 and all(r["status"] == "failed" for r in rows)
    assert not (tmp_path / "path_bfs_case1.json").exists()


def test_cspace_cli(tmp_path):
    assert offline.main(["--task", "cspace", "--scene", "case1", "--output", str(tmp_path)]) == 0
    assert (tmp_path / "04_cspace_case1.png").exists()
