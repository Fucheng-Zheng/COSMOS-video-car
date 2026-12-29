# COSMOS-video-car

[简体中文](./README.md) \| **English**

------------------------------------------------------------------------

## 1. Project Overview

This repository stores and provides tools for inspecting data related to
a vehicle vision system, including camera intrinsics, camera poses, 3D
maps, dynamic object annotations, traffic-light states, Python analysis
scripts, and visualization tools.

## 2. Official WSM4 Dataset

The [`data/`](./data/) directory in this repository contains **RDS-HQ
data from the official WSM4 dataset**. These are real input data
provided as part of the official dataset, not data generated or
synthesized by this project.

The current RDS-HQ Clip ID is:

``` text
0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272
```

The clip includes:

- F-Theta intrinsic calibration data for 7 cameras.
- Pose matrices for all 7 cameras.
- 8 categories of static 3D map components.
- Dynamic object annotations with Tracking IDs, covering Car,
  Pedestrian, Truck, Cyclist, and Others.
- LightNet traffic-light state sequences.
- An object-observation CSV, an F-Theta intrinsic summary CSV, Python
  analysis scripts, and PNG visualizations.

### 2.1 Dataset Scope and Timeline

| Data stream                |           Sampling rate |                   Frames / Count |
|----------------------------|------------------------:|---------------------------------:|
| Camera pose                |                   30 Hz | 649 frames per camera, 7 cameras |
| Traffic-light states       |                   30 Hz |     649 states per traffic light |
| Dynamic object annotations |                   10 Hz |                       217 frames |
| Static 3D maps             |                  Static |       8 map component categories |
| F-Theta intrinsics         | Static calibration data |                        7 cameras |

The common timeline uses the 30 Hz frame index:

``` text
time_seconds = frame_index / 30.0
```

Dynamic object annotations are sampled once every three 30 Hz frames.
The `frame` column in the object CSV refers to the 30 Hz timeline index,
not a 10 Hz row number.

### 2.2 `data/` Directory Structure

The dataset has been uploaded to the repository as a folder. It is
available directly after cloning or downloading the repository. The main
directory structure is:

``` text
COSMOS-video-car/
├── README.md
├── README.en.md
└── data/
    ├── rds_hq_4d_object_viewer.html
    ├── rds_hq_pose_ftheta_object_fusion.html
    ├── *.py
    ├── *.png
    └── rds_hq/
        ├── 3d_crosswalks/
        ├── 3d_lanelines/
        ├── 3d_poles/
        ├── 3d_road_boundaries/
        ├── 3d_road_markings/
        ├── 3d_traffic_lights/
        ├── 3d_traffic_lights_lightnet_status/
        ├── 3d_traffic_signs/
        ├── 3d_wait_lines/
        ├── all_object_info/
        ├── ftheta_intrinsic/
        ├── pose/
        └── README.md
```

The `data/rds_hq/` directory contains 12 TAR archives:

- 8 static 3D map component archives: Crosswalks, Lane Lines, Poles,
  Road Boundaries, Road Markings, Traffic Lights, Traffic Signs, and
  Wait Lines.
- 1 dynamic object annotation archive (`all_object_info`).
- 1 camera pose archive (`pose`).
- 1 F-Theta camera intrinsic archive (`ftheta_intrinsic`).
- 1 traffic-light state archive (`3d_traffic_lights_lightnet_status`).

The directory also contains an object-observation CSV, an F-Theta
intrinsic summary CSV, Python analysis scripts, and PNG visualizations.

### 2.3 Data Availability and Limitations

The current clip **does not include raw RGB camera frames or LiDAR point
clouds**. The PNG files in the directory are visualizations generated
for analysis or debugging; they are not raw camera images.

## 3. Visualization Tools

### 3.1 RDS-HQ 4D Object Tracking Viewer

File:
[`data/rds_hq_4d_object_viewer.html`](./data/rds_hq_4d_object_viewer.html)

This viewer reads per-frame object JSON records from the
`all_object_info` TAR archive. It supports:

- Inspecting the 3D scene and object 3D bounding boxes.
- Reviewing object trajectories across frames by Tracking ID.
- Inspecting object category, motion status, world coordinates, and
  dimensions.
- Filtering objects by category.
- Toggling trajectory trails, Tracking ID labels, and the ground grid.
- Browsing or playing object data with the timeline controls.

### 3.2 RDS-HQ 4D Camera Projection and Data Fusion Viewer

File:
[`data/rds_hq_pose_ftheta_object_fusion.html`](./data/rds_hq_pose_ftheta_object_fusion.html)

This viewer fuses dynamic object annotations, camera poses, and F-Theta
intrinsics to project objects from 3D world coordinates onto the camera
image plane. It supports:

- Loading `all_object_info.tar`, `pose.tar`, and `ftheta_intrinsic.tar`.
- Selecting a camera view and configuring Pose FPS.
- Inspecting 2D projections on the F-Theta camera image plane.
- Viewing the world-coordinate XY top-down view.
- Inspecting object Tracking IDs, world coordinates, dimensions, motion
  status, and camera coordinates.
- Using the timeline, frame-step controls, trajectory display, and
  moving-object filter.
- Optionally loading RGB video aligned with the selected camera and clip
  as the background.

## 4. How to Use

1.  Clone the repository or download the complete repository from
    GitHub.
2.  Keep the `data/` directory and its internal folder structure intact.
    Do not move TAR files or HTML files out of their original locations.
3.  Open the relevant HTML viewer in Chrome or Edge.
4.  Select the required TAR files from `data/rds_hq/` when prompted.
5.  After parsing is complete, use the viewer's scene, object-selection,
    and timeline controls to inspect the data.

**Local processing:** The HTML viewers read user-selected files locally
in the browser. They do not automatically upload the selected TAR or
video files to a server.

**GitHub note:** GitHub normally displays HTML source code rather than
running interactive viewers. Clone or download the complete repository
and open the HTML file locally in a browser. To serve the viewer online,
configure GitHub Pages separately.

## 5. Data Format Documentation

- [WSM4 / RDS-HQ Data Format Guide
  (English)](./README_WSM4_DATA_FORMAT.en.md)
- [WSM4 / RDS-HQ 数据格式指南（简体中文）](./README_WSM4_DATA_FORMAT.md)
- [Data documentation inside the data
  directory](./data/rds_hq/README.md)

When parsing the data, follow the field definitions, data types, matrix
conventions, and time-alignment rules in the actual data files and the
data format guide.

## 6. Data Usage Notes

- The TAR files in `data/rds_hq/` are ordinary `.tar` archives, not
  `.tar.gz` files.
- Use the same Clip ID to associate data across streams.
- Camera poses and traffic-light states are sampled at 30 Hz; dynamic
  object annotations are sampled at 10 Hz.
- Match camera poses and F-Theta intrinsics using the exact
  `camera_name`.
- Join traffic-light geometry and state records using `feature_id`.
- Raw RGB frames and LiDAR point clouds are not included. Obtain these
  sensor streams separately if your application requires them.

## 7. Repository Maintenance

When adding or updating official dataset files, data format
documentation, or visualization tools, update both the Chinese and
English READMEs to keep dataset provenance, directory structure, tool
inputs, and usage instructions consistent.
