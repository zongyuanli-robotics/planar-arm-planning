# Task 2 / Task 3：几何、构型空间与搜索

学生编写本目录的 `geometry.py`、`transform.py`、`search.py`。`Arm`、`ArmLink`、`Maze`及 `util.py`,`const.py` 由教师提供，直接调用，不要修改。

## 1. 统一约定

| 对象 | 约定 |
|---|---|
| 工作空间 | 米制，X 向右、Y 向上；使用浮点数，不是 Pygame 像素坐标 |
| 算法角度 | 度；第二关节为相对角，第二杆方向为 `alpha + beta` |
| ROS / URDF | 弧度；教师适配层负责转换 |
| `window` | `(width,height)`，逻辑范围 `0≤x≤width, 0≤y≤height` |
| 圆形物体 | `(cx,cy,r)`，相切算接触 |
| 场景 | `case1`、`case2`、`case3`，每个场景一个工作空间目标圆 |
| 网格 | 基础粒度 2°，函数保持参数化；四邻接，每一步只变一个关节 |
| 限位 | 有限区间，不首尾环绕 |
| 搜索目标 | 到达任意一个合法目标配置，不需要访问所有目标格，不做 IK |

<img src="../../../../docs/assets/student-guide/01-joint-angles.png" alt="关节角示意" width="300">

图片来自 UIUC MP2，帮助理解相对关节角；图中的像素坐标和长度不替代本课程的米制约定。

## 2. Geometry 的四个接口

### `computeCoordinate(start, length, angle)`

输入起点 `(x,y)`、单杆长度、相对世界 +X 的角度；输出该杆末端的浮点坐标。这个函数已经承担单杆 FK。教师 `Arm` 负责累加相对角、连接两根杆。

### `doesArmTipTouchGoals(armEnd, goals)`

输入末端坐标和圆列表，返回布尔值。末端在任一圆内或边界上即为 True；空列表为 False。这里不使用 padding。

### `doesArmTouchObjects(armPosDist, objects, isGoal=False)`

- `armPosDist`：`[(start, end, padding), ...]`，每根杆一项。
- `objects`：圆形物体列表。
- 障碍物模式：圆与连杆中心线距离需考虑 padding。
- 目标模式 `isGoal=True`：不加 padding。
- 返回任意杆是否接触任意物体。需要正确处理线段端点、线段内部以及长度为零的退化线段；不能把线段当作无限直线。

### `isArmWithinWindow(armPos, window)`

`armPos` 为 `[(start,end), ...]`。检查所有杆的中心线是否在矩形窗口内，允许恰好位于边界；不额外加 padding。实体围栏由教师放在逻辑边界之外，保留厚度与执行余量。

## 3. 配置分类顺序

| 顺序 | 条件 | 分类 |
|---|---|---|
| 1 | 角度非法或越过关节限位 | 非法 |
| 2 | 接触普通障碍，或中心线超出窗口 | 墙 `%` |
| 3 | 前述检查通过，末端接触或进入目标圆 | 目标 `.` |
| 4 | 末端未到目标，但杆身接触目标圆 | 墙 `%` |
| 5 | 其余 | 自由空格 |

不能先判断“末端到目标”就忽略障碍。目标在 Gazebo 中是无碰撞的绿色标记，但算法仍遵守目标接触规则。

| 目标接触反例 | 障碍接触 | 窗口限制 |
| :---: | :---: | :---: |
| <img src="../../../../docs/assets/student-guide/02-invalid-goal-contact.png" alt="目标接触反例" width="180"> | <img src="../../../../docs/assets/student-guide/03-invalid-obstacle-contact.png" alt="障碍接触" width="180"> | <img src="../../../../docs/assets/student-guide/04-invalid-outside-window.png" alt="窗口限制" width="180"> |

## 4. Arm 与网格辅助接口

| 调用 | 返回/作用 |
|---|---|
| `arm.getArmAngle()` | 当前相对角二元组（度） |
| `arm.getArmLimit()` | 两个关节各自的上下限 |
| `arm.setArmAngle((alpha,beta))` | 设置姿态，越限返回 False |
| `arm.getArmPos()` | 各连杆两端点 |
| `arm.getArmPosDist()` | 各连杆两端点和 padding |
| `arm.getEnd()` | 末端 XY |
| `angleToIdx(angles, offsets, granularity)` | 角度转索引；不在网格上则报错 |
| `idxToAngle(index, offsets, granularity)` | 索引转角度 |

二维数组第一个维度对应 alpha，第二个维度对应 beta。公共限位和起点都与 2° 网格对齐。

## 5. `transformToMaze(arm, goals, obstacles, window, granularity)`

保留五个输入，返回 `Maze(input_map, offsets, granularity)`。遍历关节限位内的网格，按上表分类，然后标记起点 `P`。

- 不要改变调用者的机械臂姿态；结束或异常时恢复原角度。
- 起点非法时应明确报错，不能用 `P` 把墙覆盖掉。
- 起点也可能是目标，此时字符用 `P`，但需通过 `maze.setObjectives(...)` 保留目标集合成员关系。
- 无目标格时可返回目标列表为空的 Maze，搜索应返回 None；不要退出整个进程。
- 课程验收场景的起点均合法且尚未到达目标；上述边界情形用于让接口健壮。

| 细网格 | 粗网格 |
| :---: | :---: |
| <img src="../../../../docs/assets/student-guide/05-cspace-fine.png" alt="细网格" width="180"> | <img src="../../../../docs/assets/student-guide/06-cspace-coarse.png" alt="粗网格" width="180"> |

图片用于解释分辨率，不要求额外提交多分辨率实验。

### 建图命令

从仓库根目录加载环境后：

```bash
python3 -m planar_arm_lab.offline --task cspace --scene case1
python3 -m planar_arm_lab.offline --task cspace --scene-set course-three
```

默认输出到当前目录的 `artifacts`，得到 `04_cspace_case1.png`～`04_cspace_case3.png`。每个场景独立一张图，含工作空间与 C-space 两个视图，不拼接不同场景。

## 6. `search(maze, searchMethod)`

自行实现 BFS 和 A*，不提供算法填空框架。`searchMethod` 为 `bfs` 或 `astar`；返回包含起点、终点的角度二元组列表，失败返回 `None`。不返回数组索引、末端 XY、第三维或额外计数。

| Maze 接口 | 含义 |
|---|---|
| `getStart()` | 起点角度 |
| `getObjectives()` | 所有合法目标角度的列表 |
| `isObjective(alpha,beta)` | 是否属于目标集合 |
| `getNeighbors(alpha,beta)` | 安全四邻接角度列表，并记录一次扩展 |
| `getDimensions()` | 网格两个维度的大小，不是角度范围 |
| `granularity` | 相邻关节角的步长 |
| `getStatesExplored()` | 已查询邻接的次数 |

教师工具在搜索前检查网格连接边并缓存安全邻接。搜索必须调用 `getNeighbors`，不要自行绕开接口构造邻居。

自行选择数据结构、记录前驱并恢复路径。A* 的启发函数需针对“任意一个目标格”的任务设计，在报告解释它的含义；不能把目标误当作必须全部访问的多目标巡回问题。不要调用现成规划求解器替代实现。

| 工作空间轨迹示意 | 构型空间路径示意 |
| :---: | :---: |
| <img src="../../../../docs/assets/student-guide/07-workspace-trajectory.png" alt="工作空间轨迹示意" width="240"> | <img src="../../../../docs/assets/student-guide/08-cspace-path.png" alt="构型空间路径示意" width="160"> |

### 规划与比较

```bash
python3 -m planar_arm_lab.offline --task plan --scene case1 --method bfs
python3 -m planar_arm_lab.offline --task plan --scene case1 --method astar
python3 -m planar_arm_lab.offline --task compare --scene-set course-three --repeats 3
```

最后一个命令生成三个场景的 3 张 C-space 图、6 张路径图、`comparison.csv` 和 `comparison.json`；另保存角度路径 JSON 供调试。`--output` 可指定其他输出目录。

comparison.csv 中的三项指标：
- **运行时间**：先预热一次，然后重复搜索，报告搜索时间的中位数；不包含建图、安全边预计算、路径检查或绘图。
- **扩展节点数**：每次 `getNeighbors` 调用计一次，包括重复扩展；工具在每次搜索前清零。目标若未查询邻接，不计入扩展。
- **路径步数**：`len(path)-1`。

只有三个固定场景、两种算法都得到合法路径才满足离线验收。不要修改布局或硬编码路径。Gazebo 执行见 [Launch 说明](../../launch/README.md)。

## 参考资料

- [UIUC MP2：Geometry / Configuration Space / Search](https://courses.grainger.illinois.edu/cs440/fa2020/MPs/mp2/assignment2.html)：接口和八张教学图的来源。
- [UIUC MP1：Search](https://courses.grainger.illinois.edu/cs440/fa2020/MPs/mp1/assignment1.html)：搜索方法与扩展统计参考。

