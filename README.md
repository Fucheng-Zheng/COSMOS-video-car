# COSMOS-video-car

**简体中文** | [English](./README.en.md)

---

## 1. 项目简介

本仓库整理了小车视觉系统的三轮实车运动实验数据，以及用于实验数据回放和可视化的浏览器工具。每轮实验均包含按 WSM4 RDS-HQ 数据组织方式导出的 TAR 数据、实车视频、主车轨迹、实验清单和校验文件。

仓库主要包含：

- `version1/`、`version2/`、`version3/`：三轮独立实车运动实验。
- `data/rds_hq/`：每轮实验对应的 RDS-HQ 组件 TAR 文件。
- `others/`：实验视频、轨迹 CSV、HTML Viewer、实验说明、Manifest 和 SHA-256 校验清单。

## 2. WSM4 / RDS-HQ 数据格式与数据来源

**数据格式说明：** 各版本 `data/rds_hq/` 下的数据按照 WSM4 官方 RDS-HQ 数据格式组织，使用对应的组件目录、TAR 文件组织方式及 JSON/NPY 数据结构约定。

**数据来源说明：** 本仓库收录的是项目在 WSM4 场景导出流程中整理的三轮实车实验 Clip。它们用于记录和回放本项目的实验过程；不要将这些实验 Clip 误标为 WSM4 官方公开发布的原始场景样本。各版本的 `manifest.json` 记录了 Clip ID、来源路径、实验参数、时间补偿、数据统计及质量限制。

### 2.1 仓库目录结构

```text
COSMOS-video-car/
├── README.md
├── README.en.md
├── version1/
│   ├── data/rds_hq/
│   │   ├── 3d_road_boundaries/<clip_id>.tar
│   │   ├── all_object_info/<clip_id>.tar
│   │   ├── ftheta_intrinsic/<clip_id>.tar
│   │   └── pose/<clip_id>.tar
│   └── others/
│       ├── viewer.html
│       ├── experiment1.mp4
│       ├── trajectory.csv
│       ├── manifest.json
│       ├── README.md
│       └── SHA256SUMS
├── version2/
│   ├── data/rds_hq/              # Same four component categories
│   └── others/                  # Same types of experiment files
└── version3/
    ├── data/rds_hq/              # Same four component categories
    └── others/                  # Same types of experiment files, including viewer.html
```

当前每轮实验实际提供以下四类 RDS-HQ 组件 TAR：

1. `3d_road_boundaries`：道路边界数据。
2. `all_object_info`：逐帧目标信息与标注。
3. `ftheta_intrinsic`：F-Theta 相机内参。
4. `pose`：相机位姿数据。

WSM4 RDS-HQ 格式还定义了其他组件类别，但本仓库这三轮实验没有采集的组件不包含在当前提交中。不要将未采集组件理解为已提供的数据。

### 2.2 三轮实车实验概览

| 实验 | Clip ID | 视频帧数 | 目标行程 | 动捕实测 XY 位移 | 非零运动指令时长 | 速度上限 |
|---|---|---:|---:|---:|---:|---:|
| Version 1 | `scene_20261229_111214` | 929 | 0.30 m | 0.3059 m | 7.800 s | 0.05 m/s |
| Version 2 | `scene_20261229_121826` | 928 | 2.00 m | 1.8435 m | 10.001 s | 0.20 m/s |
| Version 3 | `scene_20261229_125836` | 1173 | 2.25 m | 2.2233 m | 15.001 s | 0.15 m/s |

三轮实验均记录了运动前后的视频帧，并在结束时确认停止反馈为零。表中位移为动捕记录的二维平面位移；它不是独立验收后的定位精度指标。各轮实验的具体参数和质量限制以对应 `manifest.json` 为准。

### 2.3 每轮实验的文件说明

每个 `versionN/` 包含 `data/rds_hq/` 和 `others/` 两部分。

**`data/rds_hq/`**

- `pose/<clip_id>.tar`：相机位姿数据。
- `ftheta_intrinsic/<clip_id>.tar`：F-Theta 相机内参。
- `all_object_info/<clip_id>.tar`：逐帧动态目标信息。
- `3d_road_boundaries/<clip_id>.tar`：道路边界数据。

**`others/`**

| 文件 | 说明 |
|---|---|
| `viewer.html` | 浏览器端实验数据回放与可视化工具。三个版本均提供对应 Viewer。 |
| `experimentN.mp4` | 与对应 Clip 和 F-Theta 内参配套的实验视频。 |
| `trajectory.csv` | 与视频时间轴对齐的主车 `small` 动捕轨迹，约 30 Hz。 |
| `manifest.json` | Clip ID、数据路径、实验参数、时间补偿、数据统计和质量说明。 |
| `README.md` | 当前实验的详细说明。 |
| `SHA256SUMS` | 实验文件的 SHA-256 校验值。 |

`trajectory.csv` 的主要字段为：

```text
frame,time_seconds,x_m,y_m,z_m,odom_speed_m_s,lateral_mm
```

动态目标标注包含主车 `small`（Tracking ID `0`）、`ugv5`（ID `5`）和 `ugv7`（ID `7`）。主车被纳入 `all_object_info`，便于在俯视图中查看完整车辆关系。

## 3. 实验回放与可视化

每轮实验均有独立的 `others/viewer.html`。请使用同一版本、同一 Clip 对应的视频、TAR 和轨迹 CSV，不要混用不同实验的数据。

### 3.1 打开方式

1. 克隆或下载整个仓库。
2. 进入目标实验版本的 `others/` 目录。
3. 使用 Chrome 或 Firefox 打开 `viewer.html`。
4. 按页面提示加载该版本的 `experimentN.mp4`、对应 Clip ID 的 TAR 文件及 `trajectory.csv`。
5. 等待解析完成后，通过时间轴和视图控件回放实验。

Viewer 支持通过文件选择器加载本地文件。若当前版本支持自动加载，也可以通过本地 HTTP 服务打开页面并加载同目录实验文件。

### 3.2 TAR 文件选择规则

- 一轮实验应配套使用同一 Clip ID 的 `pose`、`ftheta_intrinsic`、`all_object_info` 和 `3d_road_boundaries` TAR。
- 可以从不同组件目录分批添加 TAR；已选择的其他组件会保留。
- 同一组件重新选择时会替换该组件；可按页面控件移除单个文件或清空已加载 TAR。
- 切换实验版本前，先清空上一轮已加载的 TAR。
- Viewer 会检查 Clip ID，避免将不同实验的 TAR 错误混合。

### 3.3 Viewer 能力与适用边界

Viewer 用于本地回放和检查视频、相机 Pose、目标标注、道路边界及主车轨迹之间的时间关系。主车可在俯视图中显示；相机控制投影视图会隐藏主车自身车框，以避免自遮挡。

Viewer 中的控制/投影视图属于本地可视化预览，不是 WSM4 官方模型推理结果，也不代表相关空间投影精度已经通过独立验收。

## 4. 时间补偿与数据处理约定

- 每轮实验使用的时间补偿值记录在对应 `manifest.json` 中。
- 相机时间戳采用原生驱动时间戳；动捕轨迹按实验处理流程对齐到视频时间轴。
- 对应 TAR 和 `trajectory.csv` 已按 Manifest 记录完成时间补偿。使用 Viewer 时，手动 CSV 时间偏移通常应保持为 `0`，避免重复补偿。
- 轨迹插值使用真实前后样本：平移采用线性插值，姿态采用四元数 SLERP，不进行外推。
- Version 2 的最大允许源采样间隔为 60 ms；Version 1 和 Version 3 使用 50 ms 限制。
- 主车尺寸、车框中心、地面高度及相机固定安装外参包含近似假设；详细来源和限制见各版本 `manifest.json`。
- Manifest 标明相机曝光与动捕之间的物理传感器延迟尚未完成独立校准。因此，软件时间戳对齐结果不能直接等同于动态场景下的最终物理同步精度。

## 5. 数据完整性与复现

每轮实验的 `others/SHA256SUMS` 保存了关键 TAR、视频、CSV、Manifest 和 Viewer 文件的 SHA-256 值。需要验证文件完整性时，可在对应版本目录中重新计算 SHA-256，并与清单中的值比较。

建议复现实验时遵循以下原则：

1. 以 `manifest.json` 中的 Clip ID 和文件路径为准。
2. 同一轮回放只使用同一版本、同一 Clip 的视频、TAR 和轨迹 CSV。
3. 不要将不同实验的同名 TAR 混合加载。
4. 不要对已经完成时间补偿的 TAR/CSV 再次施加时间偏移。
5. 将软件时间戳对齐结果与物理传感器同步精度区分开。

## 6. 详细文档入口

- [Version 1 实验说明](./version1/others/README.md)
- [Version 2 实验说明](./version2/others/README.md)
- [Version 3 实验说明](./version3/others/README.md)

---

## 7. 维护说明

新增实验时，建议沿用 `versionN/data/rds_hq/` 与 `versionN/others/` 的组织方式，并同步更新：

- 对应版本的 `README.md`；
- `manifest.json` 中的 Clip ID、数据统计、时间补偿和质量限制；
- `SHA256SUMS`；
- 本仓库的中英文项目 README。

新增数据时，应明确区分 WSM4 官方 RDS-HQ 数据格式、官方发布的数据内容，以及本项目整理的实验数据来源。
