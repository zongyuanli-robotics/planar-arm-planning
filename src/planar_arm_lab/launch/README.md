# 启动、控制与结果记录

所有命令从仓库根目录执行，并先 `source scripts/activate_course_env.sh`。每次只启动一套课程模型/仿真，多个运行入口不要叠加。退出用 Ctrl+C。

## 模型查看

```bash
ros2 launch planar_arm_lab view_model.launch.py starter:=true
ros2 launch planar_arm_lab view_model.launch.py
```

两条命令分别运行。第一条看基座；第二条看完整模型并提供关节滑条。
滑条发布关节状态给 RViz，不向 Gazebo 发送轨迹。

## 空场景模型检查

```bash
ros2 launch planar_arm_lab simulation.launch.py
```


## case1 完整演示

```bash
ros2 launch planar_arm_lab demo.launch.py method:=astar

ros2 launch planar_arm_lab demo.launch.py method:=bfs
```


## 可选参数

| 参数 | 默认值 | 用途 |
|---|---|---|
| `method` | `astar` | `bfs` 或 `astar` |
| `gui` | `true` | `false` 为无界面仿真 |
| `execute` | `true` | `false` 仍做规划与检查，但不发送轨迹 |
| `auto_exit` | `false` | 规划节点结束后关闭整套仿真，便于批量检查 |
| `startup_delay` | `0` | 规划后、发送轨迹前等待的墙钟秒数，便于录屏 |
| `output` | `artifacts/execution` | 本次规划与执行记录目录 |

```bash
ros2 launch planar_arm_lab demo.launch.py gui:=false auto_exit:=true output:=artifacts/headless
ros2 launch planar_arm_lab demo.launch.py startup_delay:=10 output:=artifacts/video
```


若只想显示 case1 的障碍物而不规划：

```bash
ros2 launch planar_arm_lab simulation.launch.py empty:=false scene:=case1
```



## 输出与验收视频

运行目录包括：

- `planned_path.json`：计划角度路径；
- `05_path_<method>_case1.png`：计划结果图；
- `joint_feedback.csv`：实际关节反馈及推算的末端位置；
- `execution.json`：成功/失败、实际终点、目标距离与误差等。

验收视频请使用系统录屏，提前开始录制，保留起始姿态、完整运动及到达绿色目标区域的画面，保存为 `06_demo.mp4`。

绿色区域是任务目标，不要求末端到圆心；不能仅用控制器 Action 返回成功代替目标区域检查。

## 参考资料

- [BME Simple Arm](https://github.com/MOGI-ROS/Week-9-10-Simple-arm)
- [gz_ros2_control / Jazzy](https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html)
- [Joint trajectory controller](https://control.ros.org/jazzy/doc/ros2_controllers/joint_trajectory_controller/doc/userdoc.html)
- [轨迹插值说明](https://control.ros.org/jazzy/doc/ros2_controllers/joint_trajectory_controller/doc/trajectory.html)



