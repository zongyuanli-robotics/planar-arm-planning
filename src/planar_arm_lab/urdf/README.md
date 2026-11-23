# Task 1：平面二连杆模型

只编写本目录的 `two_r_arm.urdf.xacro`。公共参数、基座、惯性宏和控制接口由教师提供；不要求编写 ROS 节点或控制器。

## 先看起始基座

从仓库根目录加载环境后：

```bash
ros2 launch planar_arm_lab view_model.launch.py starter:=true
```

这个入口只加载 `starter.urdf.xacro`，不依赖尚未完成的模型或算法，得到验收 1。

## 文件与参数

- `parameters.xacro`：公共参数和教师资源导入。
- `base.xacro`：`course_base` 宏，提供固定的 `world → base_link`。
- `materials.xacro`：颜色。
- `inertial_macros.xacro`：`box_inertial(mass, length, width, height)`，中心位于连杆长度的一半。
- `control.xacro`：只在仿真模式启用 `ros2_control` 和 Gazebo 插件。

保留起始文件中的公共资源接入、基座调用和末尾的控制接入；自己编写两根杆、两个关节和末端坐标系。文件不提供连杆/关节的填空示例。

| 符号 | 含义 |
|---|---|
| `${L1}`、`${L2}` | 杆长，1.0 m、0.8 m |
| `${W}`、`${H}` | 连杆 box 的宽与高，均为 0.06 m |
| `$(arg joint1_lower/upper)`、`$(arg joint2_lower/upper)` | 各关节限位参数；这里斜线表示 lower、upper 两个独立参数，不是实际参数名 |
| `$(arg plane_height)` | 运动平面高度 0.45 m |

参数由共同场景配置传入，URDF 长度为米、角度为弧度。

## 必须满足的模型约束

```text
world --(fixed)--> base_link
base_link --joint1--> link1 --joint2--> link2 --(fixed)--> tool0
```

- 恰好两个可动关节，名字为 `joint1`、`joint2`，类型为 `revolute`，轴为 `0 0 1`。
- `joint1` 位于基座原点；`joint2` 位于 `link1` 的末端；固定的 `tool0` 位于 `link2` 末端。
- 零位两杆沿 +X，不额外旋转关节或连杆坐标系。各 origin 的 RPY 保持为零。
- 两杆使用 box visual 和 collision，长度分别为 `${L1}`、`${L2}`，宽高为 `${W}`、`${H}`；几何中心沿 X 偏移半个杆长。
- 提供正质量和正确惯性，可以调用教师的惯性宏。
- 第二关节角是相对角，不是第二杆在世界坐标系中的绝对角。
- 不添加腕、夹爪或第三个转动关节；不考核自碰撞。
- 保留 `control.xacro` 接入，不修改控制器和场景来迁就错误模型。

启动时会检查关节树、轴、尺寸、限位与公共配置是否一致；不匹配会直接报错，先修模型再执行。

## 查看完整模型

```bash
ros2 launch planar_arm_lab view_model.launch.py
```

在关节滑条窗口设置非零姿态，检查链接关系和旋转方向。截图应同时看到机械臂和滑条数值，作为验收 2。
## 加载空场景

先关闭 RViz 查看器，再运行：

```bash
ros2 launch planar_arm_lab simulation.launch.py
```

默认是无任务障碍物、无目标的模型检查场景，仍显示边界围栏。模型加载且控制器就绪后保存验收 3。用 Ctrl+C 关闭。

## 原理与参考资料

- [BME Simple Arm：建模、关节状态与控制](https://github.com/MOGI-ROS/Week-9-10-Simple-arm)：参考基座起始包和模型检查流程；本课程裁剪为平面二连杆。
- [ROS 2 URDF 教程](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/URDF/URDF-Main.html)
- [ROS 2 Xacro 教程](https://docs.ros.org/en/jazzy/Tutorials/Intermediate/URDF/Using-Xacro-to-Clean-Up-a-URDF-File.html)


