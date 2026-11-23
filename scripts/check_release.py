#!/usr/bin/env python3
"""Read-only checks of documentation links, scene counts and local-path leakage."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SKIP = {"build", "install", "log", "artifacts", ".git", "__pycache__", ".pytest_cache"}
errors = []
for path in ROOT.rglob("*"):
    if not path.is_file() or any(
        part in SKIP or part.endswith(".egg-info") for part in path.relative_to(ROOT).parts
    ):
        continue
    if path.suffix not in {".md", ".py", ".yaml", ".xacro", ".sh", ".xml", ".cfg", ".ini"}:
        continue
    text = path.read_text()
    if re.search(r"/home/[^/]+/(?:lzy|Documents)/", text):
        errors.append(f"{path.relative_to(ROOT)}: machine-specific absolute path")
    if path.suffix == ".md":
        if re.search(r"五个场景|course-five|case[45]|500\s*字上限|BFS/A\*\s*二选一", text):
            errors.append(f"{path.relative_to(ROOT)}: outdated task scope")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if "://" in target or target.startswith("#"):
                continue
            target = target.split("#")[0]
            if not (path.parent / target).exists():
                errors.append(f"{path.relative_to(ROOT)}: missing link {target}")

main = (ROOT / "README.md").read_text()
if re.search(r"^### 参考资料", main, re.M):
    errors.append("Main README must keep task references in module READMEs")
if "bilibili.com/video/BV1tW42197za" not in main:
    errors.append("User-provided WSL video link missing")
print(
    "\n".join(errors)
    if errors
    else "PASS: documentation links, three-scene scope, portable paths and WSL reference"
)
sys.exit(bool(errors))
