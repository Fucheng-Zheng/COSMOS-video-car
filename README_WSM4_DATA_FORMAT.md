# WSM4 / RDS-HQ 数据格式指南

**简体中文** \| [English](./README_WSM4_DATA_FORMAT.en.md)

**文档用途：** 本文档用于数据交付和工程实现，供需要读取、校验、关联或转换所提供的 WSM4 输入数据的工程人员参考。

**数据集 / Clip ID**

```text
0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272
```

本文档描述所提供的 `data.zip` 中包含的文件及数据值。字段名称和示例结构取自交付的归档文件、CSV 文件、NumPy 数组，以及随包提供的查看器/解析器代码。对于数据包未明确规定的约定，本文会明确指出其限制，而不会自行推测。

------------------------------------------------------------------------

## 1. 数据集概览

该数据包包含一个 RDS-HQ Clip，内容包括：

- 7 个 F-Theta 相机。
- 8 类静态 3D 地图组件。
- 带有 Tracking ID 的动态目标标注。
- 每个相机以 30 Hz 采样的 Pose 矩阵。
- 以 30 Hz 采样的交通灯状态序列。
- 覆盖全部 7 个相机的 F-Theta 内参标定数据。

**重要说明：** 本数据包**不包含** RGB 相机图像和 LiDAR 点云。PNG 文件是派生的可视化结果/调试图，并非原始相机帧。HTML 文件是本地数据查看器。

### 1.1 时间轴与采样频率

| 数据流     | 采样频率 | Frame 索引         |                  数量 |       时间范围 |
|------------|---------:|--------------------|----------------------:|---------------:|
| 相机 Pose  |    30 Hz | `0` 至 `648`       |       每个相机 649 帧 | `0.0`–`21.6 s` |
| 交通灯状态 |    30 Hz | `0` 至 `648`       | 每个交通灯 649 个状态 | `0.0`–`21.6 s` |
| 动态目标   |    10 Hz | `0, 3, 6, ... 648` |                217 帧 | `0.0`–`21.6 s` |

30 Hz 的 Frame 索引是各数据流共用的时间轴：

```text
time_seconds = frame_index / 30.0
```

目标标注每隔三个 30 Hz 帧采样一次。目标 CSV 中的 `frame` 列表示 **30 Hz 时间轴上的 Frame 索引**，而不是从 0 开始计数的 10 Hz 行号。例如，目标 Frame `3` 对应 `0.1 s`，Frame `648` 对应 `21.6 s`。

------------------------------------------------------------------------

## 2. 数据包与目录结构

外层 ZIP 的根目录为 `data/`。主要数据目录为 `data/rds_hq/`。

```text
data/
├── rds_hq/
│   ├── 3d_crosswalks/
│   │   └── <clip_id>.tar
│   ├── 3d_lanelines/
│   │   └── <clip_id>.tar
│   ├── 3d_poles/
│   │   └── <clip_id>.tar
│   ├── 3d_road_boundaries/
│   │   └── <clip_id>.tar
│   ├── 3d_road_markings/
│   │   └── <clip_id>.tar
│   ├── 3d_traffic_lights/
│   │   └── <clip_id>.tar
│   ├── 3d_traffic_lights_lightnet_status/
│   │   └── <clip_id>.tar
│   ├── 3d_traffic_signs/
│   │   └── <clip_id>.tar
│   ├── 3d_wait_lines/
│   │   └── <clip_id>.tar
│   ├── all_object_info/
│   │   ├── <clip_id>.tar
│   │   └── all_object_info_observations.csv
│   ├── ftheta_intrinsic/
│   │   ├── <clip_id>.tar
│   │   └── ftheta_intrinsic_summary.csv
│   ├── pose/
│   │   └── <clip_id>.tar
│   └── README.md
├── *.py                         # 分析 / 可视化脚本
├── rds_hq_4d_object_viewer.html
└── rds_hq_pose_ftheta_object_fusion.html
```

共有 **12 个 TAR 归档文件**：8 个静态地图归档、1 个动态目标归档、1 个 Pose 归档、1 个 F-Theta 内参归档，以及 1 个交通灯状态归档。

这些 TAR 文件是普通 TAR 归档（不是 `.tar.gz`）。应读取每个 TAR 内部的成员文件；不要将 TAR 文件本身当作 JSON 或 NPY 文件处理。

### 2.1 归档内部成员的命名规则

以下 `<clip_id>` 指上文给出的 Clip ID。

| 组件         | 成员命名格式                                   | 成员文件格式 |
|--------------|------------------------------------------------|--------------|
| 静态地图     | `<clip_id>.<component>.json`                   | JSON         |
| 动态目标     | `<clip_id>.<frame:06d>.all_object_info.json`   | JSON         |
| 相机 Pose    | `<clip_id>.<frame:06d>.pose.<camera_name>.npy` | NumPy NPY    |
| F-Theta 内参 | `<clip_id>.ftheta_intrinsic.<camera_name>.npy` | NumPy NPY    |
| 交通灯状态   | `<clip_id>.aggregated_states.json`             | JSON         |

`<frame:06d>` 表示 6 位、左侧补零的 Frame 索引，例如 `000000`、`000003` 和 `000648`。

------------------------------------------------------------------------

## 3. 静态 3D 地图数据（JSON）

### 3.1 通用 JSON 结构

全部 8 个静态地图 JSON 文件的顶层都包含一个 `labels` 数组。数组中的每个元素都包含 `labelData.shape3d`。几何形状由以下类型之一表示：`polyline3d`、`surface` 或 `cuboid3d`。

通用示例：

```json
{
  "labels": [
    {
      "labelData": {
        "shape3d": {
          "polyline3d": {
            "vertices": [
              [10.0, 20.0, 0.1],
              [11.0, 21.0, 0.1]
            ]
          },
          "attributes": [
            {"name": "boundary_type", "text": "road_boundary"}
          ]
        }
      }
    }
  ]
}
```

以上示例中的数值仅用于说明。实际顶点坐标和属性值必须从对应的归档文件中读取。

### 3.2 几何类型定义

| 几何类型键   | `vertices` 结构                      | 含义 / 本数据中的用途                                       |
|--------------|--------------------------------------|-------------------------------------------------------------|
| `polyline3d` | `N × 3` 数值数组；每行是 `[x, y, z]` | 开放的 3D 线/折线。用于车道线、道路边界、杆体和停车等待线。 |
| `surface`    | `N × 3` 数值数组；每行是 `[x, y, z]` | 3D 多边形边界。用于人行横道和道路标记。                     |
| `cuboid3d`   | `8 × 3` 数值数组                     | 长方体的 8 个 3D 角点。用于交通灯和交通标志。               |

`N` 对于折线和曲面是可变的。交付的脚本会校验：折线至少包含 2 个顶点，曲面至少包含 3 个顶点。坐标均为数值；不要假定坐标系或轴顺序与 `[x, y, z]` 不同。

### 3.3 地图组件及本 Clip 中观测到的标签数量

| 目录 / 组件          | 数量 | 几何类型     | 本 Clip 中存在的属性 |
|----------------------|-----:|--------------|----------------------|
| `3d_crosswalks`      |   11 | `surface`    | 未观测到             |
| `3d_lanelines`       |  220 | `polyline3d` | `colors`、`styles`   |
| `3d_poles`           |  178 | `polyline3d` | 未观测到             |
| `3d_road_boundaries` |  349 | `polyline3d` | `boundary_type`      |
| `3d_road_markings`   |  113 | `surface`    | `road_marking_class` |
| `3d_traffic_lights`  |   44 | `cuboid3d`   | `feature_id`         |
| `3d_traffic_signs`   |  182 | `cuboid3d`   | `sign_class`         |
| `3d_wait_lines`      |   26 | `polyline3d` | `is_implicit`        |

### 3.4 属性编码方式

属性以数组形式存储在 `labelData.shape3d.attributes` 下。`name` 字段用于标识属性。属性值根据类型存储在不同字段中：

| 值字段      | JSON 类型            | 示例                                                    |
|-------------|----------------------|---------------------------------------------------------|
| `text`      | 字符串               | `{"name":"boundary_type","text":"road_boundary"}`       |
| `flag`      | 布尔值               | `{"name":"is_implicit","flag":false}`                   |
| `enumsList` | 包含字符串数组的对象 | `{"name":"colors","enumsList":{"enumsList":["WHITE"]}}` |

不要假设每种几何形状都有 `attributes` 数组。本 Clip 中的人行横道和杆体没有该数组。

### 3.5 本 Clip 中观测到的属性值

- `lanelines.colors`：`WHITE`、`YELLOW`。
- `lanelines.styles`：`SOLID_SINGLE`、`LONG_DASHED_SINGLE`、`SOLID_GROUP`、`SHORT_DASHED_SINGLE`、`OTHER`。
- `road_boundaries.boundary_type`：`tall_curb`、`road_boundary`、`barrier`。
- 本 Clip 的全部 26 条 `wait_lines.is_implicit` 记录均为 `false`。
- `road_markings.road_marking_class`：
  - `ROI_POLYGON_DIRECTION_PAINT_FORWARD`
  - `ROI_POLYGON_DIRECTION_PAINT_LEFT`
  - `ROI_POLYGON_TEXT_PAINT`
  - `ROI_POLYGON_DIRECTION_PAINT_RIGHT`
  - `OTHER`
  - `ROI_POLYGON_ROAD_MARKING_STOP`
  - `ROI_POLYGON_DIRECTION_PAINT_RIGHT_FORWARD`
  - `ROI_POLYGON_DIRECTION_PAINT_LEFT_FORWARD`
  - `ROI_POLYGON_KEEP_CLEAR`
- `traffic_signs.sign_class`：
  - `OTHER`
  - `TRAFFIC_SIGN_REGULATORY_R1_STOP`
  - `TRAFFIC_SIGN_WARNING_W11_PEDESTRAIN_CROSSING`
  - `TRAFFIC_SIGN_REGULATORY_R3_NO_LEFT_U_TURN`
  - `TRAFFIC_SIGN_REGULATORY_R3_NO_U_TURN`
  - `TRAFFIC_SIGN_REGULATORY_R3_RIGHT_LANE_MUST_TURN_RIGHT`
  - `TRAFFIC_SIGN_REGULATORY_R3_NO_LEFT_TURN`
  - `TRAFFIC_SIGN_REGULATORY_R1_YIELD_TO_PEDESTRIAN`
  - `TRAFFIC_SIGN_REGULATORY_R1_YIELD`
  - `TRAFFIC_SIGN_REGULATORY_R5_DO_NOT_ENTER`
  - `TRAFFIC_SIGN_REGULATORY_R2_SPEED_LIMIT`
  - `TRAFFIC_SIGN_REGULATORY_R6_ONEWAY_ARROW_RIGHT`
  - `TRAFFIC_SIGN_REGULATORY_R3_HOV_LANE`
  - `TRAFFIC_SIGN_REGULATORY_R3_LEFT_U_TURN_ONLY`
  - `TRAFFIC_SIGN_REGULATORY_R3_NO_RIGHT_TURN`
  - `TRAFFIC_SIGN_REGULATORY_R10_STOP_HERE_ON_RED_NON_CURVE_ARROW`
  - `TRAFFIC_SIGN_REGULATORY_R3_RIGHT_ONLY`
  - `TRAFFIC_SIGN_REGULATORY_R5_NO_TRUCKS`

### 3.6 交通灯几何体标识

每个交通灯长方体都包含一个名为 `feature_id` 的属性，该属性以 `text` 字符串形式编码。使用此 `feature_id` 将静态交通灯几何体与 `aggregated_states.json` 中对应的记录关联起来（见第 7 节）。关联两个数据集时，不要仅依赖数组位置。

------------------------------------------------------------------------

## 4. 动态目标标注（JSON + CSV）

### 4.1 逐帧 JSON 结构

`all_object_info` TAR 包含 217 个 JSON 文件，每个文件对应一个 10 Hz 目标观测帧。根 JSON 对象是一个以 `tracking_id`（字符串）为键的字典。目标 ID 是字典键，不会在目标记录内部重复存储为字段。

```json
{
  "1": {
    "object_type": "Car",
    "object_is_moving": true,
    "object_lwh": [4.398128, 1.8892401, 1.4875027],
    "object_to_world": [
      [0.9999, 0.0088, -0.0017, 1.7097],
      [-0.0088, 0.9999, 0.0002, -3.3104],
      [0.0017, -0.0002, 1.0000, 0.7756],
      [0.0, 0.0, 0.0, 1.0]
    ]
  }
}
```

以上矩阵数值为便于展示而进行了截短；实际使用时应读取 JSON 文件中的完整精度数值。

| 字段               | 类型                  | 定义                                                                                                                                                     |
|--------------------|-----------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| 字典键             | 字符串                | 该目标在当前帧中的 `tracking_id`。                                                                                                                       |
| `object_type`      | 字符串                | 目标类别。观测到的值：`Car`、`Pedestrian`、`Truck`、`Cyclist`、`Others`。                                                                                |
| `object_is_moving` | 布尔值                | 表示该目标是否被标记为运动状态。                                                                                                                         |
| `object_lwh`       | 由 3 个数值组成的数组 | 目标尺寸，顺序为 `[length, width, height]`（长、宽、高）。                                                                                               |
| `object_to_world`  | 4 × 4 数值矩阵        | 从目标坐标系到世界坐标系的齐次变换矩阵。左上角 `3 × 3` 区块为旋转矩阵；最后一列 `[0][3]`、`[1][3]`、`[2][3]` 为世界坐标位置；最后一行为 `[0, 0, 0, 1]`。 |

随包提供的融合查看器将目标尺寸和距离解释为米。该变换作用于列向量形式的点（`p_world = object_to_world × p_object`）。

### 4.2 目标 CSV 结构

文件路径：

```text
data/rds_hq/all_object_info/all_object_info_observations.csv
```

该 CSV 是相同目标观测数据的扁平化表格，包含 16,288 条数据记录和 11 列。

| 列名               | 类型       | 定义                                                  |
|--------------------|------------|-------------------------------------------------------|
| `frame`            | 整数       | 30 Hz 时间轴 Frame 索引；取值为 `0, 3, 6, ..., 648`。 |
| `time_seconds`     | 浮点数     | 观测时间戳（秒）；在本 Clip 中等于 `frame / 30.0`。   |
| `tracking_id`      | 类整数 ID  | 目标跟踪标识符。                                      |
| `object_type`      | 字符串     | `Car`、`Pedestrian`、`Truck`、`Cyclist` 或 `Others`。 |
| `object_is_moving` | 布尔值文本 | CSV 中为 `True` 或 `False`。加载时应转换为布尔值。    |
| `x`                | 浮点数     | `object_to_world[0][3]` 中的 X 平移量。               |
| `y`                | 浮点数     | `object_to_world[1][3]` 中的 Y 平移量。               |
| `z`                | 浮点数     | `object_to_world[2][3]` 中的 Z 平移量。               |
| `length`           | 浮点数     | 目标长度；对应 `object_lwh[0]`。                      |
| `width`            | 浮点数     | 目标宽度；对应 `object_lwh[1]`。                      |
| `height`           | 浮点数     | 目标高度；对应 `object_lwh[2]`。                      |

观测到的目标统计信息：

| 目标类型   | 观测记录数 |
|------------|-----------:|
| Car        |     15,494 |
| Pedestrian |        415 |
| Truck      |        205 |
| Others     |        163 |
| Cyclist    |         11 |
| **总计**   | **16,288** |

该 Clip 包含 217 个不同的观测帧和 320 个不同的 Tracking ID。数值型 Tracking ID 的范围为 1 至 555；ID 并非连续、密集排列。

**CSV 编码说明：** 所提供的 CSV 文件可能包含 UTF-8 BOM。读取时请使用 `encoding="utf-8-sig"`，以避免第一列列名带有 BOM 前缀。

------------------------------------------------------------------------

## 5. 相机 Pose（NPY）

归档文件：

```text
data/rds_hq/pose/<clip_id>.tar
```

该 TAR 包含 4,543 个 NPY 文件，即 649 帧 × 7 个相机。

### 5.1 文件命名

```text
<clip_id>.<frame:06d>.pose.<camera_name>.npy
```

示例：

```text
<clip_id>.000000.pose.camera_front_wide_120fov.npy
```

### 5.2 数组格式

| 属性     | 数值                                                                                            |
|----------|-------------------------------------------------------------------------------------------------|
| 形状     | `(4, 4)`                                                                                        |
| 数据类型 | 6 个相机为 `float64`；`camera_front_tele_30fov` 为 `float32`                                    |
| 矩阵类型 | 4 × 4 齐次变换矩阵                                                                              |
| 最后一行 | 所提供数据中为 `[0, 0, 0, 1]`                                                                   |
| 变换方向 | Camera-to-world（相机坐标系到世界坐标系），与随包提供的 Pose/F-Theta 融合查看器中的使用方式一致 |

矩阵以普通二维 NumPy 数组形式存储。随包提供的查看器会使用该矩阵的逆矩阵，将世界坐标点变换到相机坐标系。其相机坐标约定将相机局部坐标系的 `+Z` 方向视为前方。

### 5.3 相机名称

Pose 归档和内参归档中均包含以下 7 个相机名称：

1.  `camera_front_wide_120fov`
2.  `camera_front_tele_30fov`
3.  `camera_cross_left_120fov`
4.  `camera_cross_right_120fov`
5.  `camera_rear_left_70fov`
6.  `camera_rear_right_70fov`
7.  `camera_rear_tele_30fov`

每个相机恰好有 649 个 Pose 矩阵，Frame 索引从 `000000` 到 `000648`。

------------------------------------------------------------------------

## 6. F-Theta 相机内参标定（NPY + CSV）

归档文件：

```text
data/rds_hq/ftheta_intrinsic/<clip_id>.tar
```

该 TAR 包含 7 个 NPY 文件，每个相机对应一个。所提供的每个 NPY 数组形状均为 `(11,)`，数据类型为 `float64`。

### 6.1 NPY 向量布局

11 个数值按以下顺序存储：

| 索引 | 参数         | 含义                                                                                        |
|-----:|--------------|---------------------------------------------------------------------------------------------|
|    0 | `cx`         | 像素坐标中的主点 X 坐标。                                                                   |
|    1 | `cy`         | 像素坐标中的主点 Y 坐标。                                                                   |
|    2 | `width`      | 图像宽度，单位为像素。                                                                      |
|    3 | `height`     | 图像高度，单位为像素。                                                                      |
|    4 | `p0`         | F-Theta 多项式的 0 次幂系数。                                                               |
|    5 | `p1`         | F-Theta 多项式的 1 次幂系数。                                                               |
|    6 | `p2`         | F-Theta 多项式的 2 次幂系数。                                                               |
|    7 | `p3`         | F-Theta 多项式的 3 次幂系数。                                                               |
|    8 | `p4`         | F-Theta 多项式的 4 次幂系数。                                                               |
|    9 | `p5`         | F-Theta 多项式的 5 次幂系数。                                                               |
|   10 | `is_bw_poly` | 方向标志：`1` = backward polynomial（反向多项式）；`0` = forward polynomial（正向多项式）。 |

随包提供的查看器按以下方式计算多项式：

```text
P(x) = p0 + p1*x + p2*x^2 + p3*x^3 + p4*x^4 + p5*x^5
```

对于反向多项式，查看器以图像半径作为输入，计算得到光线角度。对于正向多项式，查看器以光线角度作为输入，计算得到图像半径。

### 6.2 内参汇总 CSV

文件路径：

```text
data/rds_hq/ftheta_intrinsic/ftheta_intrinsic_summary.csv
```

列名：

```text
camera_name,cx,cy,width,height,is_bw_poly,p0,p1,p2,p3,p4,p5,c,d,e
```

该 CSV 包含 7 行相机记录。除 11 个 NPY 数值外，还包含 `c`、`d` 和 `e`，它们定义了随包提供的查看器使用的可选二维线性修正矩阵：

```text
A = [[c, d],
     [e, 1]]
```

对于本次提供的 Clip，所有相机的 CSV 数值均为 `c=1`、`d=0`、`e=0`（即单位修正矩阵）。随包提供的解析器也支持一种可选的 14 值 NPY 格式，其中 `c`、`d` 和 `e` 附加在索引 11–13 处；但是，本次交付的 Clip 中所有 NPY 文件长度均为 11。

本 Clip 中所有相机的图像尺寸均为 `1924 × 1084`。读取 CSV 时也应使用 `encoding="utf-8-sig"`，因为其第一个表头字段包含 UTF-8 BOM。

------------------------------------------------------------------------

## 7. 交通灯状态（JSON）

归档文件：

```text
data/rds_hq/3d_traffic_lights_lightnet_status/<clip_id>.tar
```

该 TAR 包含一个 JSON 文件，文件名为 `<clip_id>.aggregated_states.json`。

### 7.1 顶层结构

```json
{
  "state_to_legacy_render_state": {
    "green_solid": "green",
    "red_solid": "red",
    "unknown": "unknown"
  },
  "traffic_light_states": {
    "0": {
      "feature_id": "69645781",
      "state": ["unknown", "unknown", "red_vru"]
    }
  }
}
```

上面的状态数组为缩略示例。在所提供的文件中，每个交通灯的 `state` 数组都包含 649 个条目，每个条目对应一个 30 Hz Frame。

| 字段                           | 类型       | 含义                                                                                      |
|--------------------------------|------------|-------------------------------------------------------------------------------------------|
| `state_to_legacy_render_state` | 对象/字典  | 将每种原始 LightNet 状态字符串映射为简化的渲染状态。                                      |
| `traffic_light_states`         | 对象/字典  | 以字符串索引为键的记录；本 Clip 中索引范围为 `"0"` 至 `"43"`。                            |
| `feature_id`                   | 字符串     | 交通灯标识；用于关联静态交通灯几何体中的 `feature_id`。                                   |
| `state`                        | 字符串数组 | 原始状态序列，按 30 Hz Frame 索引。`state[0]` 对应 Frame 0；`state[648]` 对应 Frame 648。 |

### 7.2 原始状态及简化映射

本 Clip 中存在的原始状态：

- `green_left_arrow`
- `green_right_arrow`
- `green_right_arrow_red_solid`
- `green_solid`
- `green_up_arrow`
- `red_left_arrow`
- `red_solid`
- `red_vru`
- `stateless`
- `unknown`

所提供的映射关系如下：

| 原始状态                      | 简化状态  |
|-------------------------------|-----------|
| `green_left_arrow`            | `green`   |
| `green_right_arrow`           | `green`   |
| `green_right_arrow_red_solid` | `green`   |
| `green_solid`                 | `green`   |
| `green_up_arrow`              | `green`   |
| `red_left_arrow`              | `red`     |
| `red_solid`                   | `red`     |
| `red_vru`                     | `red`     |
| `stateless`                   | `unknown` |
| `unknown`                     | `unknown` |

所提供的 Clip 中不存在原始 `yellow` 状态。下游使用方应保留未知/未映射的状态值，不要在未明确约定的情况下将其默认为 green 或 red。

------------------------------------------------------------------------

## 8. 数据关联规则

使用以下键对齐各数据流：

1.  **Clip 标识：** 所有归档文件必须使用相同的 `<clip_id>`。
2.  **相机标识：** 通过 NPY 文件名后缀中的精确 `camera_name` 匹配 Pose 和内参数据。
3.  **Frame 标识：** 从 Pose 和目标 JSON 文件名中解析 6 位 Frame 字段，并转换为整数。
4.  **时间：** 对公共时间轴使用 `time_seconds = frame_index / 30.0` 计算时间。
5.  **目标与 CSV 的关联：** `tracking_id` 是目标 JSON 字典的键，也是 CSV 中的 `tracking_id` 列。CSV 的 `x/y/z` 对应 `object_to_world` 的平移列；CSV 的 `length/width/height` 对应 `object_lwh`。
6.  **交通灯几何体与状态的关联：** 使用 `feature_id` 进行关联，不要依赖两个 JSON 对象/数组中的记录顺序。
7.  **目标与 Pose 的时间同步：** 目标帧每隔 3 个 Pose 帧出现一次。精确观测应使用相同的 Frame 索引进行匹配；如果应用需要在 10 Hz 目标观测之间插值目标位置，该插值属于应用层操作，并不是额外的原始数据流。

------------------------------------------------------------------------

## 9. Python 读取示例

以下示例仅使用 Python 标准库和 NumPy。示例直接从 TAR 归档中读取成员文件，无需将所有成员解压到磁盘。

### 9.1 从 TAR 中读取 JSON 成员

```python
from pathlib import Path
import tarfile
import json

clip_id = (
    "0d7766e8-25ed-11ef-8715-00044baf7cbc_"
    "1717889548967272_1717889568967272"
)
root = Path("data/rds_hq")


def read_json_from_tar(tar_path: Path, suffix: str) -> dict:
    with tarfile.open(tar_path, "r:") as tf:
        matches = [
            m for m in tf.getmembers()
            if m.isfile() and m.name.endswith(suffix)
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Expected one member ending in {suffix!r}; found {len(matches)}"
            )
        stream = tf.extractfile(matches[0])
        if stream is None:
            raise IOError(f"Cannot read TAR member: {matches[0].name}")
        return json.loads(stream.read().decode("utf-8-sig"))


map_data = read_json_from_tar(
    root / "3d_lanelines" / f"{clip_id}.tar",
    ".lanelines.json",
)
print("Lane-line labels:", len(map_data["labels"]))
```

### 9.2 从目标 TAR 中读取目标帧

```python
import re

object_tar = root / "all_object_info" / f"{clip_id}.tar"
objects_by_frame = {}

with tarfile.open(object_tar, "r:") as tf:
    for member in tf.getmembers():
        if not member.isfile():
            continue
        name = Path(member.name).name
        match = re.search(r"(\d{6})\.all_object_info\.json$", name)
        if not match:
            continue
        frame = int(match.group(1))
        stream = tf.extractfile(member)
        if stream is None:
            continue
        objects_by_frame[frame] = json.loads(
            stream.read().decode("utf-8-sig")
        )

frame_0 = objects_by_frame[0]
for tracking_id, obj in frame_0.items():
    matrix = obj["object_to_world"]
    xyz = [matrix[0][3], matrix[1][3], matrix[2][3]]
    print(tracking_id, obj["object_type"], xyz, obj["object_lwh"])
```

### 9.3 读取 Pose 和内参 NPY 数组

```python
import io
import numpy as np

pose_tar = root / "pose" / f"{clip_id}.tar"
pose_by_camera_and_frame = {}

with tarfile.open(pose_tar, "r:") as tf:
    for member in tf.getmembers():
        if not member.isfile() or not member.name.endswith(".npy"):
            continue
        name = Path(member.name).name
        match = re.search(r"\.(\d{6})\.pose\.([A-Za-z0-9_-]+)\.npy$", name)
        if not match:
            continue
        frame = int(match.group(1))
        camera = match.group(2)
        stream = tf.extractfile(member)
        if stream is None:
            continue
        matrix = np.load(io.BytesIO(stream.read()), allow_pickle=False)
        if matrix.shape != (4, 4):
            raise ValueError(f"Unexpected pose shape: {matrix.shape}")
        pose_by_camera_and_frame[(camera, frame)] = matrix

intrinsic_tar = root / "ftheta_intrinsic" / f"{clip_id}.tar"
intrinsics_by_camera = {}

with tarfile.open(intrinsic_tar, "r:") as tf:
    for member in tf.getmembers():
        if not member.isfile() or not member.name.endswith(".npy"):
            continue
        name = Path(member.name).name
        match = re.search(r"ftheta_intrinsic\.([A-Za-z0-9_-]+)\.npy$", name)
        if not match:
            continue
        camera = match.group(1)
        stream = tf.extractfile(member)
        if stream is None:
            continue
        values = np.load(io.BytesIO(stream.read()), allow_pickle=False)
        if values.shape != (11,):
            raise ValueError(f"Unexpected intrinsic shape for {camera}: {values.shape}")
        intrinsics_by_camera[camera] = values

camera = "camera_front_wide_120fov"
pose_0 = pose_by_camera_and_frame[(camera, 0)]
intrinsic = intrinsics_by_camera[camera]
print("Pose:", pose_0.shape, pose_0.dtype)
print("Intrinsic:", intrinsic.shape, intrinsic.dtype)
```

### 9.4 读取目标观测 CSV

```python
import csv

csv_path = root / "all_object_info" / "all_object_info_observations.csv"
with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

for row in rows[:3]:
    frame = int(row["frame"])
    timestamp = float(row["time_seconds"])
    xyz = [float(row[k]) for k in ("x", "y", "z")]
    print(frame, timestamp, xyz)
```

------------------------------------------------------------------------

## 10. 数据校验清单

读取程序应能够针对本次交付的 Clip 验证以下内容：

- [ ] 全部 12 个组件 TAR 归档均可作为普通 TAR 文件打开。
- [ ] 8 个静态地图 JSON 文件的顶层均包含 `labels` 数组。
- [ ] 静态地图标签数量与第 3.3 节一致。
- [ ] 动态目标 TAR 包含 217 个帧 JSON 成员：`000000`、`000003`、...、`000648`。
- [ ] 每条目标记录都包含 `object_type`、`object_is_moving`、`object_lwh` 和 `object_to_world`。
- [ ] `object_lwh` 包含 3 个正数；`object_to_world` 的形状为 `4 × 4`，且齐次矩阵最后一行为 `[0, 0, 0, 1]`。
- [ ] 目标 CSV 包含 16,288 条数据记录和 217 个不同的 Frame 值。
- [ ] 对每条 CSV 记录，`time_seconds == frame / 30.0`（允许浮点误差）。
- [ ] Pose TAR 包含 4,543 个数组：7 个相机各 649 帧；每个数组均为 `4 × 4`。
- [ ] 内参 TAR 包含 7 个数组；对于本 Clip，每个数组的形状均为 `(11,)`。
- [ ] 交通灯状态 JSON 包含 44 条记录，每条记录的 `state` 数组均有 649 个元素。
- [ ] 可以使用 `feature_id` 将交通灯状态记录与 44 个交通灯几何体关联起来。

------------------------------------------------------------------------

## 11. 数据包限制及需要向数据提供方确认的事项

交付的数据包未完全明确以下事项。在实现严格的跨系统接口之前，应向数据提供方确认：

1.  **世界坐标系定义：** 数据包提供了 3D 坐标和 Camera-to-world 矩阵，但没有正式说明世界坐标系原点、左右手系或全局坐标轴方向。
2.  **坐标单位：** 随包提供的融合查看器将目标尺寸和距离标记为米。请确认所有地图顶点和 Pose 平移量在使用系统中是否也采用相同单位。
3.  **静态地图标识：** 所提供的 JSON 中，大多数静态地图标签记录没有独立且稳定的标签 ID。交通灯包含 `feature_id`；除非数据提供方定义了 ID 规则，否则不应为其他组件自行分配合成的持久 ID。
4.  **缺失的传感器数据：** 数据中没有 RGB 帧或 LiDAR 点云。需要图像像素或点云几何信息的使用方，必须另行获取这些数据流。
5.  **插值策略：** 原始目标标注为 10 Hz，而 Pose 和交通灯状态为 30 Hz。任何插值或保持上一状态（hold-last-value）的行为，都必须在应用层明确约定。

------------------------------------------------------------------------

## 12. 随包提供的工具（不属于原始数据 Schema）

- `rds_hq_4d_object_viewer.html`：用于查看 `all_object_info` TAR 的浏览器端工具。
- `rds_hq_pose_ftheta_object_fusion.html`：用于融合目标标注、Camera-to-world Pose 和 F-Theta 内参的浏览器端工具。该工具可将 3D 目标框投影到经过标定的 F-Theta 图像平面，但本数据包不包含 RGB 图像。
- 随包提供的 `.py` 文件是用于地图组件、目标观测、交通灯状态和相机内参的分析/可视化脚本。
- PNG 文件是生成的可视化结果，不是原始 RGB 相机图像。
