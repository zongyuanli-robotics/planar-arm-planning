# 环境安装与自检

官方入口：
- [ROS 2 Jazzy：Ubuntu 安装](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html)
- [Gazebo Harmonic 与 ROS](https://gazebosim.org/docs/harmonic/ros_installation/)
- [Microsoft WSL 安装](https://learn.microsoft.com/en-us/windows/wsl/install)

统一使用 **Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic, 系统 Python 3.12**。Windows 命令也在 WSL Ubuntu 中运行；原生 Ubuntu 不需要安装 WSL。

## 1. 先检查，不要重复安装

```bash
cat /etc/os-release
/usr/bin/python3 --version
ls /opt/ros/jazzy/setup.bash
```

已经安装 Jazzy 的机器跳过第 2 节，检查第 3 节依赖即可。不要为了本课程卸载其他机器人项目或改变 Docker 挂载；不要用 Conda 的 pip 安装 ROS。

## 2. 首次安装 ROS（没有 Jazzy 时才执行）

先按上方官方文档检查 UTF-8 locale；以下以英文 UTF-8 为例，不要求更改桌面语言。

```bash
sudo apt update
sudo apt install -y locales software-properties-common curl
sudo locale-gen en_US en_US.UTF-8
export LANG=en_US.UTF-8
sudo add-apt-repository -y universe
```

按 ROS 官方 `ros2-apt-source` 方式配置软件源：

```bash
ROS_APT_SOURCE_VERSION=$(curl -fsSL https://api.github.com/repos/ros-infrastructure/ros-apt-source/releases/latest | /usr/bin/python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])')
# 上一行必须成功且变量非空。API 限流或网络失败时停下，按官方安装页重试，不继续拼空地址。
test -n "$ROS_APT_SOURCE_VERSION"
curl -fL -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb
sudo apt update
sudo apt install -y ros-jazzy-desktop
```

每条命令成功后再继续。

## 3. 安装课程依赖

```bash
sudo apt install -y \
  ros-jazzy-ros-gz ros-jazzy-gz-ros2-control ros-jazzy-ros2-controllers \
  ros-jazzy-xacro ros-jazzy-joint-state-publisher-gui ros-jazzy-rviz2 \
  python3-colcon-common-extensions python3-rosdep \
  python3-numpy python3-matplotlib python3-yaml python3-pytest
```

这会安装匹配 Jazzy 的 Gazebo 集成；不要另外装 Gazebo Classic 来替代 Harmonic。录屏可用系统录屏工具，不要求安装特定软件。

## 4. 加载环境、安装包依赖、构建

以下从**课程仓库根目录**执行：

```bash
source scripts/activate_course_env.sh
# 仅当系统还没有初始化 rosdep：
# sudo rosdep init
rosdep update
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
bash scripts/check_environment.sh
```

如果 `rosdep init` 提示默认源文件已经存在，不要重复初始化。`rosdep update` 用普通用户运行。

环境脚本仅调整当前 shell：退出 Conda/venv、加载 Jazzy 和当前工作空间，将 `ROS_HOME` 指向 `~/.ros-jazzy`。它不会修改 shell 配置文件，也不改 `~/.ros` 的权限。默认课程 ROS domain 为 37，Gazebo partition 为当前用户的课程分区；通信的多个终端必须使用相同设置。不要同时启动两套课程仿真。

如果同一终端此前加载过别的 ROS 工作空间，请开一个新终端，避免旧 overlay 残留。

## 5. 每次开终端

进入本课程仓库根目录后：

```bash
source scripts/activate_course_env.sh
```

代码首次构建后可直接运行。新增文件或修改包的注册信息后重新 `colcon build --symlink-install`，然后重新加载环境。

## 6. 自检与 Task 1

```bash
bash scripts/check_environment.sh
ros2 launch planar_arm_lab view_model.launch.py starter:=true
```

看到基座且 RViz 无模型错误后，保存验收 1 的截图。关闭当前查看器，再按 [URDF 说明](../src/planar_arm_lab/urdf/README.md) 建模。


