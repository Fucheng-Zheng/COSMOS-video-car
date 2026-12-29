# COSMOS-video-car

**简体中文** \| [English](./README.en.md)

------------------------------------------------------------------------

## 1. 项目简介

本仓库用于保存和查看小车视觉系统相关数据，包括相机内参、相机位姿、3D
地图、动态目标标注、交通灯状态，以及配套的数据查看工具。

## 2. WSM4 官方数据集

仓库中的 [`data.zip`](./data.zip) 是 **WSM4 官方数据集**中的真实 RDS-HQ
输入数据样例（real WSM4 input clip），不是本项目自行生成或合成的数据。

该数据对应一个 RDS-HQ Clip：

```text
0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272
```

该 Clip 包含：

- 7 个 F-Theta 相机的内参标定数据。
- 7 个相机的 Pose 矩阵。
- 8 类静态 3D 地图组件。
- 带 Tracking ID 的动态目标标注，覆盖 Car、Pedestrian、Truck、Cyclist 和
  Others 五类目标。
- LightNet 交通灯状态序列。
- 配套 CSV 汇总文件、Python 分析脚本、PNG 可视化结果和 HTML 查看工具。

### 2.1 数据规模与时间信息

| 数据流       |     采样频率 |                  帧数 / 数量 |
|--------------|-------------:|-----------------------------:|
| 相机 Pose    |        30 Hz | 每个相机 649 帧，共 7 个相机 |
| 交通灯状态   |        30 Hz |        每个交通灯 649 个状态 |
| 动态目标标注 |        10 Hz |                       217 帧 |
| 静态 3D 地图 |     静态数据 |                 8 类地图组件 |
| F-Theta 内参 | 静态标定数据 |                     7 个相机 |

公共时间轴以 30 Hz Frame 索引为基准：

```text
time_seconds = frame_index / 30.0
```

目标标注每隔 3 个 30 Hz 帧采样一次。目标 CSV 中的 `frame` 是 30 Hz
时间轴索引，不是 10 Hz 数据行号。

### 2.2 数据内容

解压 `data.zip` 后会得到 `data/` 目录，主要结构如下：

```text
data/
├── rds_hq/
│   ├── 3d_crosswalks/
│   ├── 3d_lanelines/
│   ├── 3d_poles/
│   ├── 3d_road_boundaries/
│   ├── 3d_road_markings/
│   ├── 3d_traffic_lights/
│   ├── 3d_traffic_lights_lightnet_status/
│   ├── 3d_traffic_signs/
│   ├── 3d_wait_lines/
│   ├── all_object_info/
│   ├── ftheta_intrinsic/
│   ├── pose/
│   └── README.md
├── *.py
├── *.png
├── rds_hq_4d_object_viewer.html
└── rds_hq_pose_ftheta_object_fusion.html
```

`data/rds_hq/` 下包含 12 个 TAR 归档：

- 8 个静态 3D 地图组件归档。
- 1 个动态目标标注归档。
- 1 个相机 Pose 归档。
- 1 个 F-Theta 相机内参归档。
- 1 个交通灯状态归档。

此外还包含目标观测 CSV、F-Theta 内参汇总 CSV、分析脚本和可视化图片。

### 2.3 数据范围说明

本次提供的 Clip **不包含原始 RGB 相机帧和 LiDAR 点云**。其中的 PNG
文件是数据分析或调试生成的可视化结果，不是原始相机图像。

## 3. 可视化工具

### 3.1 RDS-HQ 4D 目标跟踪查看器

文件：[`rds_hq_4d_object_viewer.html`](./data/rds_hq_4d_object_viewer.html)

用于读取 `all_object_info` TAR 中的逐帧目标 JSON 数据，支持：

- 查看 3D 场景和目标 3D Bounding Box。
- 按 Tracking ID 查看目标跨帧运动轨迹。
- 查看目标类别、运动状态、世界坐标和长宽高。
- 按目标类别筛选目标。
- 控制轨迹、Tracking ID 标签和地面网格显示。
- 使用时间轴逐帧浏览或播放目标数据。

### 3.2 RDS-HQ 4D 相机投影与数据融合查看器

文件：[`rds_hq_pose_ftheta_object_fusion.html`](./data/rds_hq_pose_ftheta_object_fusion.html)

用于融合动态目标、相机 Pose 和 F-Theta 内参，将 3D
世界坐标中的目标投影到相机图像平面，支持：

- 加载 `all_object_info.tar`、`pose.tar` 和 `ftheta_intrinsic.tar`。
- 选择相机视角并设置 Pose FPS。
- 查看 F-Theta 相机图像平面上的 2D 投影。
- 查看世界坐标系 XY 俯视图。
- 查看目标 Tracking ID、世界坐标、尺寸、运动状态和相机坐标。
- 使用时间轴、逐帧控制、轨迹显示和 moving 目标筛选。
- 可选加载与所选相机及 Clip 对齐的 RGB 视频作为背景。

## 4. 使用方法

1.  下载仓库中的 [`data.zip`](./data.zip)。
2.  解压 ZIP，保留 `data/` 目录及其内部文件夹结构。
3.  使用 Chrome 或 Edge 打开对应的 HTML 文件。
4.  按页面提示选择所需 TAR 文件。
5.  等待数据解析完成后，使用查看器中的视图、目标选择和时间轴控件进行分析。

**本地处理：** HTML 查看工具在浏览器本地读取用户选择的文件。所选 TAR
或视频文件不会由这些工具自动上传到服务器。

**GitHub 页面说明：** GitHub 仓库页面通常显示 HTML
源代码，不会直接运行交互式查看器。请下载并在本地浏览器中打开 HTML
文件；如需网页在线访问，可另行配置 GitHub Pages。

## 5. 数据格式文档

- [WSM4 / RDS-HQ 数据格式指南（简体中文）](./README_WSM4_DATA_FORMAT.md)
- [WSM4 / RDS-HQ Data Format Guide
  (English)](./README_WSM4_DATA_FORMAT.en.md)

数据解析时，请以实际数据文件及数据格式指南中的字段定义、数据类型、矩阵约定和时间同步规则为准。

## 6. 数据使用注意事项

- 所有 TAR 文件均为普通 `.tar` 归档，不是 `.tar.gz`。
- 各数据流应使用相同的 Clip ID 进行关联。
- Pose 和交通灯状态为 30 Hz，动态目标标注为 10 Hz。
- 相机 Pose 与 F-Theta 内参应通过准确的 `camera_name` 匹配。
- 交通灯几何数据与状态数据应通过 `feature_id` 关联。
- 本数据包没有 RGB 原始帧和 LiDAR
  点云；如应用依赖这些传感器数据，需要单独获取。

## 7. 仓库维护

新增或更新数据集、数据格式文档或可视化工具时，请同步更新中英文
README，确保数据来源、文件结构、工具输入和使用说明保持一致。
