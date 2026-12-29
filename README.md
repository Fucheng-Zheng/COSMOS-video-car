# COSMOS-video-car

**简体中文** \| [English](./README.en.md)

------------------------------------------------------------------------

## 1. 项目简介

本仓库用于存放小车相关的相机内参、外参标定数据及配套工具和说明文档，为视觉感知、坐标转换、目标跟踪及相机投影分析提供数据与工具支持。

## 2. 可视化工具 \| Visualization Tools

### 2.1 RDS-HQ 4D 目标跟踪查看器

**文件：**
[`rds_hq_4d_object_viewer.html`](./rds_hq_4d_object_viewer.html)

用于逐帧查看 RDS-HQ 目标跟踪数据。工具在浏览器本地解析
`all_object_info.tar` 中的逐帧 JSON，可用于：

-   查看 3D 场景及目标 3D Bounding Box。
-   按 Tracking ID 查看目标跨帧运动轨迹。
-   查看当前帧目标数量、可见 Tracking ID、运动状态和目标类别统计。
-   查看选中目标的类别、运动状态、世界坐标（X/Y/Z）、长宽高及轨迹观测帧数。
-   按目标类别筛选，并控制历史轨迹、Tracking ID 标签和地面网格的显示。
-   使用时间轴逐帧浏览或播放，支持 0.25×、0.5×、1×、2×、4× 播放速度。

**输入文件：** `all_object_info.tar`。

**时间说明：** 时间轴根据 TAR 中的 Frame 编号推进，默认按 30 FPS
换算时间；同一 Tracking ID 在相邻采样帧之间进行位置与姿态插值。

### 2.2 RDS-HQ 4D 相机投影与数据融合查看器

**文件：**
[`rds_hq_pose_ftheta_object_fusion.html`](./rds_hq_pose_ftheta_object_fusion.html)

用于融合目标信息、相机位姿和 F-Theta 鱼眼相机内参，并将 3D
世界坐标中的目标投影到相机图像平面。主要功能包括：

-   融合 `all_object_info.tar`、`pose.tar` 和 `ftheta_intrinsic.tar`。
-   选择相机视角并设置 Pose FPS 和播放速度。
-   在 F-Theta 相机图像平面查看 2D 投影结果。
-   查看世界坐标俯视图（XY）、当前帧统计和目标列表。
-   选择目标，查看 Tracking ID、世界坐标、尺寸、运动状态及相机坐标。
-   控制时间轴、逐帧切换、显示轨迹和 ID 标签，并可筛选 moving 目标。
-   可选加载相机 RGB 视频作为图像背景。

**必需输入文件：** 同一个 Clip 对应的 `all_object_info.tar`、`pose.tar`
和 `ftheta_intrinsic.tar`。

**可选输入文件：** 与所选相机及同一 Clip 对齐的 RGB
视频。未提供视频时，工具会在标定图像平面上显示投影结果。

**功能边界：**
本工具执行几何投影，不包含遮挡推断、实例分割或目标可见性学习。若加载 RGB
视频，必须确保视频与所选相机及同一 Clip 对齐。

## 3. 使用方法 \| How to Use

1.  从 GitHub 下载需要使用的 HTML 文件。
2.  使用现代浏览器（建议 Chrome 或 Edge）打开下载的 HTML 文件。
3.  按工具页面提示选择对应的本地 TAR 文件。
4.  等待解析完成后，使用页面中的视图、目标选择和时间轴控件进行查看。

**本地处理说明：** 两个 HTML
工具均在浏览器本地读取和处理用户选择的文件，不会将所选 TAR
或视频文件上传到服务器。

**GitHub 页面说明：** 在 GitHub 仓库中点击 HTML
文件通常会显示源代码，而不是直接运行交互式页面。需要运行时，请下载 HTML
后在浏览器中打开；如需通过网页地址在线访问，可另行配置 GitHub Pages。

## 4. 仓库结构 \| Repository Structure

``` text
COSMOS-video-car/
├── README.md
├── README.en.md
├── README_WSM4_DATA_FORMAT.md
├── rds_hq_4d_object_viewer.html
└── rds_hq_pose_ftheta_object_fusion.html
```

  -----------------------------------------------------------------------------
  文件                                      说明
  ----------------------------------------- -----------------------------------
  `README.md`                               项目说明（简体中文）

  `README.en.md`                            Project documentation (English)

  `README_WSM4_DATA_FORMAT.md`              WSM4 数据格式说明

  `rds_hq_4d_object_viewer.html`            RDS-HQ 4D 目标跟踪查看器

  `rds_hq_pose_ftheta_object_fusion.html`   RDS-HQ 4D 相机投影与数据融合查看器
  -----------------------------------------------------------------------------

## 5. 数据格式文档 \| Data Format Documentation

-   [WSM4 数据格式说明](./README_WSM4_DATA_FORMAT.md)
-   [English README](./README.en.md)

使用或解析标定数据前，请先阅读对应的数据格式说明，确认数据结构、字段定义和单位。

## 6. 维护说明 \| Maintenance

新增或更新数据文件、可视化工具或数据格式时，请同步更新本 README 及英文版
README，确保仓库内容与文档说明一致。
