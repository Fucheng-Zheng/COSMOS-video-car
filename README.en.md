# COSMOS-video-car

[简体中文](./README.md) \| **English**

------------------------------------------------------------------------

## 1. Project Overview

This repository stores vehicle camera intrinsic and extrinsic
calibration data, related documentation, and visualization tools. It
supports workflows involving visual perception, coordinate
transformations, object tracking, and camera projection analysis.

## 2. Visualization Tools

### 2.1 RDS-HQ 4D Object Tracking Viewer

**File:**
[`rds_hq_4d_object_viewer.html`](./rds_hq_4d_object_viewer.html)

This tool provides frame-by-frame visualization of RDS-HQ object
tracking data. It parses the per-frame JSON records in
`all_object_info.tar` locally in the browser.

Key features:

-   Inspect the 3D scene and object 3D bounding boxes.
-   Review object trajectories across frames by Tracking ID.
-   View per-frame statistics, including object count, visible Tracking
    IDs, motion status, and object categories.
-   Inspect a selected object's category, motion status, world
    coordinates (X/Y/Z), dimensions (length/width/height), and number of
    observed frames.
-   Filter objects by category and toggle trajectory trails, Tracking ID
    labels, and the ground grid.
-   Browse frames with the timeline or playback controls; playback
    speeds include 0.25×, 0.5×, 1×, 2×, and 4×.

**Input:** `all_object_info.tar`.

**Timing:** The timeline follows the Frame numbers in the TAR file. Time
is calculated at a default rate of 30 FPS. Position and orientation are
interpolated between adjacent sampled frames for the same Tracking ID.

### 2.2 RDS-HQ 4D Camera Projection and Data Fusion Viewer

**File:**
[`rds_hq_pose_ftheta_object_fusion.html`](./rds_hq_pose_ftheta_object_fusion.html)

This tool fuses object information, camera poses, and F-Theta fisheye
camera intrinsics, then projects objects from 3D world coordinates onto
the camera image plane.

Key features:

-   Fuse `all_object_info.tar`, `pose.tar`, and `ftheta_intrinsic.tar`.
-   Select a camera view and configure Pose FPS and playback speed.
-   Inspect 2D projections on the F-Theta camera image plane.
-   View the world-coordinate top-down (XY) view, per-frame statistics,
    and object list.
-   Select an object to inspect its Tracking ID, world coordinates,
    dimensions, motion status, and camera coordinates.
-   Use the timeline and frame-step controls, show trajectories and ID
    labels, and filter for moving objects.
-   Optionally load camera RGB video as the image background.

**Required inputs:** `all_object_info.tar`, `pose.tar`, and
`ftheta_intrinsic.tar` from the same Clip.

**Optional input:** RGB video aligned with the selected camera and the
same Clip. If no video is supplied, projections are displayed on the
calibrated image plane.

**Scope:** This tool performs geometric projection. It does not perform
occlusion inference, instance segmentation, or learned object-visibility
estimation. If RGB video is loaded, it must be aligned with the selected
camera and the same Clip.

## 3. How to Use

1.  Download the HTML tool you want to use from this GitHub repository.
2.  Open the downloaded HTML file in a modern browser (Chrome or Edge
    recommended).
3.  Select the required local TAR files as prompted by the tool.
4.  After parsing is complete, use the view, object-selection, and
    timeline controls to inspect the data.

**Local processing:** Both HTML tools read and process the files
selected by the user locally in the browser. The selected TAR and video
files are not uploaded to a server.

**GitHub note:** Opening an HTML file in the GitHub repository normally
displays its source code rather than running it as an interactive page.
To use the tool, download the HTML file and open it in a browser. To
host it at a web address, configure GitHub Pages separately.

## 4. Repository Structure

``` text
COSMOS-video-car/
├── README.md
├── README.en.md
├── README_WSM4_DATA_FORMAT.md
├── rds_hq_4d_object_viewer.html
└── rds_hq_pose_ftheta_object_fusion.html
```

  -----------------------------------------------------------------------------
  File                                      Description
  ----------------------------------------- -----------------------------------
  `README.md`                               Project documentation (Simplified
                                            Chinese)

  `README.en.md`                            Project documentation (English)

  `README_WSM4_DATA_FORMAT.md`              WSM4 data format specification

  `rds_hq_4d_object_viewer.html`            RDS-HQ 4D object tracking viewer

  `rds_hq_pose_ftheta_object_fusion.html`   RDS-HQ 4D camera projection and
                                            data fusion viewer
  -----------------------------------------------------------------------------

## 5. Data Format Documentation

-   [WSM4 Data Format Specification](./README_WSM4_DATA_FORMAT.md)
    *(currently documented in Chinese)*
-   [简体中文 README](./README.md)

Before using or parsing calibration data, read the relevant data format
documentation and verify the data structure, field definitions, and
units.

## 6. Maintenance

When adding or updating data files, visualization tools, or data format
definitions, update both this README and its Chinese counterpart to keep
the repository contents and documentation consistent.
