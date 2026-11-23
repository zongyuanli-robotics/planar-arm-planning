# 人工智能中的编程大作业（机器人任务）

在这次大作业里，你将从零搭建一个固定基座的**平面二连杆机械臂**，计算它的几何位置与碰撞，构造二维**构型空间（C-space）**，自己实现 **BFS 和 A\*** 两种搜索算法并比较它们，最后用规划出的路径驱动 Gazebo 中的机械臂绕过障碍物到达目标区域。

整体流程：

```text
Task 1  URDF 建模 → RViz / Gazebo 中显示自己的机械臂
Task 2  Geometry → transformToMaze → 三个场景的 C-space
Task 3  BFS + A* → 三个场景的路径与对比 → case1 在 Gazebo 中执行
```

本作业基于以下课程作业及其相关代码整合改编：

- [UIUC CS440/ECE448 Fall 2020 · MP1: Search](https://courses.grainger.illinois.edu/cs440/fa2020/MPs/mp1/assignment1.html)
- [UIUC CS440/ECE448 Fall 2020 · MP2: Configuration Space Planning](https://courses.grainger.illinois.edu/cs440/fa2020/MPs/mp2/assignment2.html)
- [BME MOGI · Week 9–10: Simple Arm](https://github.com/MOGI-ROS/Week-9-10-Simple-arm)

---

## 快速开始

### 环境要求

建议同学使用统一环境，否则教师提供的控制与仿真框架可能无法运行：

| 项目 | 版本 |
| --- | --- |
| 操作系统 | Ubuntu 24.04（原生），或 Windows 11 上的 WSL2 + Ubuntu 24.04 |
| ROS | ROS 2 Jazzy |
| 仿真 | Gazebo Harmonic（`ros-jazzy-ros-gz`） |
| 控制 | `ros-jazzy-gz-ros2-control`、`ros-jazzy-ros2-controllers` |
| Python | 系统 Python 3.12；不要在 Conda / venv 中运行 ROS |

使用 Windows 的同学，先按 [Microsoft WSL 安装](https://learn.microsoft.com/en-us/windows/wsl/install) 装好 WSL2 和 Ubuntu 24.04，之后的命令都在 Ubuntu 终端中运行。
参考视频：【超详细的WSL教程：Windows上的Linux子系统】https://www.bilibili.com/video/BV1tW42197za?vd_source=847fc656d33e4f46811d1ccca78d0464

### 获取课程仓库

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/zongyuanli-robotics/planar-arm-planning.git ~/planar-arm-planning
cd ~/planar-arm-planning
```



### 安装环境

打开仓库中的 [`docs/installation.md`](docs/installation.md)，按步骤安装 ROS 2 Jazzy、Gazebo Harmonic 和课程依赖，并构建课程包。文档最后有环境自检命令，自检通过后再开始 Task 1。

---

## 问题描述

机械臂为固定基座的平面二连杆：两个有限位的转动关节，杆长 `L1 = 1.0 m`、`L2 = 0.8 m`，两根杆在同一水平面内运动。

每个场景给出机械臂的**初始关节角**、工作空间中的**一个圆形目标区域**和若干圆柱障碍物。任务是让机械臂末端进入或接触目标圆，途中不碰障碍物、不超出工作窗口、不越过关节限位。

本作业**不做逆运动学（IK）**：对关节角网格逐点计算末端位置，末端落在目标圆内的合法配置都算目标，搜索到其中任意一个即可。

教师提供三个固定场景 `case1`～`case3`，它们的机械臂和初始姿态相同，只是障碍物和目标的布局不同。三个场景都要完成离线建图和规划，只有 `case1` 需要在 Gazebo 中执行。

单位、坐标、碰撞分类规则等统一约定见 [`student/README.md`](src/planar_arm_lab/planar_arm_lab/student/README.md)。

---

## 仓库结构

```text
planar-arm-planning/
├── docs/
│   ├── installation.md            环境安装与自检
│   └── faq.md                     常见问题
└── src/planar_arm_lab/
    ├── urdf/
    │   ├── README.md              ← 读：URDF 建模讲解与约束
    │   ├── two_r_arm.urdf.xacro   ★ 学生编写：连杆与两个关节
    │   └── (base / control xacro) 教师提供：基座、ros2_control、Gazebo 插件
    ├── config/                    教师提供：场景参数、三个验收场景、控制器配置
    ├── launch/
    │   ├── README.md              ← 选读：仿真、控制与 ROS 节点如何工作
    │   └── *.launch.py            教师提供
    └── planar_arm_lab/
        ├── student/
        │   ├── README.md          ← 读：统一约定、Geometry、C-space、搜索讲解
        │   ├── geometry.py        ★ 学生编写：四个几何函数
        │   ├── transform.py       ★ 学生编写：transformToMaze
        │   ├── search.py          ★ 学生编写：BFS 与 A*
        │   └── arm.py / armLink.py / maze.py / util.py / const.py   教师提供
        ├── offline.py             教师提供：离线建图、规划、导出结果图与对比表
        ├── planning_node.py       教师提供：调用算法、转换单位、发送轨迹
        └── support/               教师提供：场景加载、路径校验、执行记录
```

**学生只需编写带 ★ 的四个文件。**

各目录下的 `README.md` 是本作业的详细讲解。

---

## Task 1：机械臂建模与仿真

### 目标

自己编写二连杆机械臂的 URDF/Xacro 模型，使它能在 RViz 中正确显示，并能被 Gazebo 中的教师控制框架加载。

### 步骤

1. 启动模型查看器，确认教师提供的基座能正常显示（**验收 1**）。
2. 在 `two_r_arm.urdf.xacro` 中编写两根连杆、两个关节和末端坐标系。本任务不提供填空示例；模型须满足 [`urdf/README.md`](src/planar_arm_lab/urdf/README.md) 中的命名与约束，否则无法接入控制框架。
3. 在 RViz 中拖动关节滑条，检查连杆连接、转轴方向和限位（**验收 2**）。
4. 在 Gazebo 空场景中加载模型（**验收 3**）。

### 需要编写的文件

- `src/planar_arm_lab/urdf/two_r_arm.urdf.xacro`

---

## Task 2：几何计算与构型空间

### 目标

实现几何计算与碰撞判断，把工作空间中的障碍物和目标转换为二维构型空间（C-space）。

### 步骤

1. 在 `geometry.py` 中实现四个几何函数：单杆末端坐标、末端是否到达目标、连杆是否碰到圆形物体、机械臂是否在窗口内。
2. 在 `transform.py` 中实现 `transformToMaze`：遍历关节角网格，把每个配置分类为墙、目标或自由格。
3. 用教师工具生成三个场景的 C-space 图（**验收 4**）。

### 需要编写的文件

- `src/planar_arm_lab/planar_arm_lab/student/geometry.py`
- `src/planar_arm_lab/planar_arm_lab/student/transform.py`

---

## Task 3：路径搜索、算法对比与执行

### 目标

自己实现 BFS 和 A\* 两种搜索算法，在三个场景上比较它们，并用规划出的路径驱动 Gazebo 中的机械臂完成 `case1`。

### 步骤

1. 在 `search.py` 中自己实现 BFS 和 A\*（不提供填空框架）。A\* 的启发函数由你设计，并在报告中说明。
2. 用教师工具在三个场景上分别运行两种算法，生成路径图和对比表（**验收 5**）。
3. 比较两种算法的运行时间、扩展节点数和路径步数，写入报告。
4. 任选一种算法，在 Gazebo 中执行 `case1` 并录制视频（**验收 6**）。

### 需要编写的文件

- `src/planar_arm_lab/planar_arm_lab/student/search.py`

---

## 验收

验收内容为**五组图片和一个视频**。验收 4、5 的图片由教师工具按场景自动导出。

| 编号 | 内容 | 数量 | 对应任务 | 建议文件名 |
| --- | --- | --- | --- | --- |
| 1 | 起始包基座的 RViz 截图 | 1 张 | Task 1 | `01_starter.png` |
| 2 | 完整二连杆的非零姿态截图，滑条数值可见 | 1 张 | Task 1 | `02_arm_rviz.png` |
| 3 | Gazebo 空场景中加载自己模型的截图 | 1 张 | Task 1 | `03_arm_gazebo.png` |
| 4 | 三个场景的 C-space 图 | 3 张 | Task 2 | `04_cspace_case1.png` ～ `04_cspace_case3.png` |
| 5 | 三个场景 × 两种算法的路径图 | 6 张 | Task 3 | `05_path_bfs_case1.png` ～ `05_path_astar_case3.png` |
| 6 | `case1` 的完整运行视频 | 1 个 | Task 3 | `06_demo.mp4` |

- 三个场景都要找到合法路径。
- 视频须能看清机械臂从起始姿态运动到目标区域的全过程。
- 必须是你自己的模型与算法实际运行的结果：不能硬编码路径、替换生成的图片或录制其他程序的画面。

---

## 评分

评分同时看算法结果和实现质量：

1. 算法与模型实现

   - 1.1. 模型正确性：连杆、关节连接、转轴、限位与仿真加载（验收 1～3）
   - 1.2. 构型空间正确性：三个场景的分类结果符合规则（验收 4）
   - 1.3. 搜索结果：两种算法在三个场景上均得到合法路径，`case1` 执行成功（验收 5、6）

2. 实施细节

   - 2.1. 代码质量：结构清晰，命名规范，注释充分
   - 2.2. 对比实验：对运行时间、扩展节点数、路径步数的比较合理，启发函数说明清楚
   - 2.3. 报告完整性：报告包含实验背景、方法、结果、讨论、结论

---

## 提交

提交命名为 `Project_学号_姓名.zip`，包含：

- `code/`：四个必改文件（`two_r_arm.urdf.xacro`、`geometry.py`、`transform.py`、`search.py`）。教师提供的文件不需要提交。
- `report.pdf`：包含验收 1～5 的图片和算法对比表，以及实验背景、方法、结果、讨论、结论。每张图配简短说明。
- `06_demo.mp4`：`case1` 的完整运行视频。

不需要提交环境安装记录、单元测试或测试日志。

---

## 注意事项

> - 请遵守学术诚信，杜绝抄袭，一经发现，严肃处理。
> - 请在报告中写清楚如何运行你的代码，以及如何复现你的结果。
> - 不要修改教师提供的场景、控制器和控制框架。
