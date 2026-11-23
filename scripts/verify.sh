#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--simulation" ) ]]; then
  echo "Usage: bash scripts/verify.sh [--simulation]"; exit 2
fi
source scripts/activate_course_env.sh
mkdir -p artifacts
colcon build --symlink-install
source scripts/activate_course_env.sh
python3 scripts/check_release.py
python3 -m pytest -q --junitxml=artifacts/pytest.xml | tee artifacts/pytest.log
python3 -m planar_arm_lab.offline --task compare --scene-set course-three --repeats 3
if [[ "${1:-}" == "--simulation" ]]; then
  python3 scripts/smoke_simulation.py
fi
