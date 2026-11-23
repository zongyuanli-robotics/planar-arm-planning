#!/usr/bin/env bash

set -Eeuo pipefail

repository_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "${repository_root}/scripts/activate_course_env.sh"

failures=0

check_command() {
  local label="$1"
  local command_name="$2"
  if command -v "${command_name}" >/dev/null 2>&1; then
    echo "PASS  ${label}: $(command -v "${command_name}")"
  else
    echo "FAIL  ${label}: command '${command_name}' not found"
    failures=$((failures + 1))
  fi
}

check_command "ROS 2 CLI" ros2
check_command "Gazebo CLI" gz
check_command "colcon" colcon
check_command "rosdep" rosdep
check_command "system Python" python3

if [[ "${ROS_DISTRO:-}" == "jazzy" ]]; then
  echo "PASS  ROS_DISTRO=jazzy"
else
  echo "FAIL  expected ROS_DISTRO=jazzy, found ${ROS_DISTRO:-unset}"
  failures=$((failures + 1))
fi

if [[ "$(command -v python3)" == "/usr/bin/python3" ]]; then
  echo "PASS  Python is isolated from Conda"
else
  echo "FAIL  expected /usr/bin/python3"
  failures=$((failures + 1))
fi

if [[ -d "${ROS_HOME}" && -w "${ROS_HOME}" ]]; then
  echo "PASS  ROS_HOME is writable: ${ROS_HOME}"
else
  echo "FAIL  ROS_HOME is not writable: ${ROS_HOME}"
  failures=$((failures + 1))
fi

for package_name in ros_gz_sim gz_ros2_control joint_trajectory_controller; do
  if ros2 pkg prefix "${package_name}" >/dev/null 2>&1; then
    echo "PASS  ROS package: ${package_name}"
  else
    echo "FAIL  ROS package missing: ${package_name}"
    failures=$((failures + 1))
  fi
done

if [[ -f "${repository_root}/install/setup.bash" ]]; then
  if ros2 pkg prefix planar_arm_lab >/dev/null 2>&1; then
    echo "PASS  course workspace is built"
  else
    echo "FAIL  install/setup.bash exists but course package is unavailable"
    failures=$((failures + 1))
  fi
else
  echo "INFO  course workspace has not been built yet"
fi

if (( failures > 0 )); then
  echo "Environment check failed: ${failures} problem(s)."
  exit 1
fi

echo "Environment check passed."
