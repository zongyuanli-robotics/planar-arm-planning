#!/usr/bin/env bash

# Source this file; do not execute it as a child process:
#   source scripts/activate_course_env.sh

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
  echo "Use: source scripts/activate_course_env.sh"
  exit 2
fi

# Some upstream ROS and Conda shell hooks read optional variables without a
# default. Preserve the caller's nounset preference while sourcing them.
course_restore_nounset=false
if [[ "$-" == *u* ]]; then
  set +u
  course_restore_nounset=true
fi

# ROS 2 Jazzy deb packages are built for Ubuntu's Python 3.12. Conda base or a
# different Python must not shadow /usr/bin/python3 in a ROS shell.
if [[ -n "${VIRTUAL_ENV:-}" ]]; then
  if declare -F deactivate >/dev/null 2>&1; then
    deactivate
  else
    course_clean_path=""
    IFS=':' read -r -a course_path_entries <<< "${PATH}"
    for course_path_entry in "${course_path_entries[@]}"; do
      if [[ "${course_path_entry}" == "${VIRTUAL_ENV}/bin" ]]; then
        continue
      fi
      course_clean_path="${course_clean_path:+${course_clean_path}:}${course_path_entry}"
    done
    export PATH="${course_clean_path}"
    unset VIRTUAL_ENV
    hash -r
    unset course_clean_path course_path_entries course_path_entry
  fi
fi

if [[ -n "${CONDA_PREFIX:-}" ]]; then
  conda_executable="${CONDA_EXE:-$(command -v conda 2>/dev/null || true)}"
  conda_base="${conda_executable%/bin/conda}"
  if [[ -f "${conda_base}/etc/profile.d/conda.sh" ]]; then
    # An executable named `conda` cannot deactivate a parent shell. Loading the
    # shell integration first makes `conda deactivate` work when this file is
    # sourced from scripts, IDEs, and non-interactive terminals.
    source "${conda_base}/etc/profile.d/conda.sh"
  fi

  while [[ -n "${CONDA_PREFIX:-}" ]] && declare -F conda >/dev/null 2>&1; do
    previous_conda_prefix="${CONDA_PREFIX}"
    conda deactivate
    if [[ "${CONDA_PREFIX:-}" == "${previous_conda_prefix}" ]]; then
      echo "Warning: could not deactivate Conda environment ${CONDA_PREFIX}."
      break
    fi
  done
fi

# Conda's bin directory can stay on PATH without CONDA_PREFIX, e.g. from the
# fallback branch of `conda init` or a terminal started by a desktop launcher.
# Drop any directory that belongs to a Conda installation (contains `conda` or
# sits next to `conda-meta`). This changes PATH in this shell only.
course_clean_path=""
IFS=':' read -r -a course_path_entries <<< "${PATH}"
for course_path_entry in "${course_path_entries[@]}"; do
  if [[ -x "${course_path_entry}/conda" || -d "${course_path_entry}/../conda-meta" ]]; then
    continue
  fi
  course_clean_path="${course_clean_path:+${course_clean_path}:}${course_path_entry}"
done
export PATH="${course_clean_path}"
hash -r
unset course_clean_path course_path_entries course_path_entry

# Keep this host-side ROS 2 environment separate from the Kuavo ROS 1 Docker
# container, which intentionally bind-mounts $HOME/.ros as /root/.ros.
export ROS_HOME="${HOME}/.ros-jazzy"
mkdir -p "${ROS_HOME}"

export ROS_DOMAIN_ID="${ROS_DOMAIN_ID:-37}"
export GZ_PARTITION="${GZ_PARTITION:-planar-arm-lab-${USER}}"
source /opt/ros/jazzy/setup.bash

course_workspace_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -f "${course_workspace_root}/install/setup.bash" ]]; then
  source "${course_workspace_root}/install/setup.bash"
fi

if [[ "$(command -v python3)" != "/usr/bin/python3" ]]; then
  echo "Warning: expected /usr/bin/python3, found $(command -v python3)."
fi

echo "Course environment active: ROS ${ROS_DISTRO}, ROS_HOME=${ROS_HOME}, Python $(python3 --version 2>&1)"

if [[ "${course_restore_nounset}" == true ]]; then
  set -u
fi
unset course_restore_nounset
