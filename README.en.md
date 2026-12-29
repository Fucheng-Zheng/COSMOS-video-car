# COSMOS-video-car

[简体中文](./README.md) | **English**

---

## 1. Project Overview

This repository organizes three real-vehicle motion experiments and browser-based tools for replaying and visualizing the experiment data. Each experiment includes TAR data organized in the WSM4 RDS-HQ format, a vehicle video, an ego-vehicle trajectory, an experiment manifest, and checksum files.

The repository contains:

- `version1/`, `version2/`, and `version3/`: three independent real-vehicle experiments.
- `data/rds_hq/`: RDS-HQ component TAR files for each experiment.
- `others/`: experiment video, trajectory CSV, HTML viewer, experiment notes, manifest, and SHA-256 checksums.

## 2. WSM4 / RDS-HQ Format and Data Provenance

**Format:** Data under each version's `data/rds_hq/` directory are organized according to the official WSM4 RDS-HQ format, including its component-directory conventions, TAR organization, and JSON/NPY data-structure conventions.

**Data provenance:** This repository contains three real-vehicle experiment clips organized through the project's WSM4 scene-export workflow. They document and support replay of this project's experiments. Do not mislabel these experiment clips as original scene samples publicly released as part of the official WSM4 dataset. Each version's `manifest.json` records the Clip ID, source path, experiment parameters, time compensation, data statistics, and quality limitations.

### 2.1 Repository Structure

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

Each experiment currently provides TAR files for these four RDS-HQ component categories:

1. `3d_road_boundaries`: road-boundary data.
2. `all_object_info`: per-frame object information and annotations.
3. `ftheta_intrinsic`: F-Theta camera intrinsics.
4. `pose`: camera pose data.

The WSM4 RDS-HQ format defines additional component categories, but components not collected in these three experiments are not included in this repository revision. Their absence must not be interpreted as data being available.

### 2.2 Overview of the Three Experiments

| Experiment | Clip ID | Video frames | Target distance | Mocap XY displacement | Non-zero command duration | Speed cap |
|---|---|---:|---:|---:|---:|---:|
| Version 1 | `scene_20261229_111214` | 929 | 0.30 m | 0.3059 m | 7.800 s | 0.05 m/s |
| Version 2 | `scene_20261229_121826` | 928 | 2.00 m | 1.8435 m | 10.001 s | 0.20 m/s |
| Version 3 | `scene_20261229_125836` | 1173 | 2.25 m | 2.2233 m | 15.001 s | 0.15 m/s |

All three experiments include video frames recorded before and after motion, and the final stop feedback was confirmed to be zero. The displacement values are 2D planar measurements from the motion-capture system; they are not independently validated positioning-accuracy metrics. Refer to each version's `manifest.json` for detailed parameters and quality limitations.

### 2.3 Files in Each Experiment Version

Each `versionN/` directory contains `data/rds_hq/` and `others/`.

**`data/rds_hq/`**

- `pose/<clip_id>.tar`: camera pose data.
- `ftheta_intrinsic/<clip_id>.tar`: F-Theta camera intrinsics.
- `all_object_info/<clip_id>.tar`: per-frame dynamic object information.
- `3d_road_boundaries/<clip_id>.tar`: road-boundary data.

**`others/`**

| File | Description |
|---|---|
| `viewer.html` | Browser-based experiment replay and visualization tool. A corresponding viewer is provided for all three versions. |
| `experimentN.mp4` | Experiment video paired with the corresponding Clip and F-Theta intrinsics. |
| `trajectory.csv` | Approximately 30 Hz mocap trajectory of the ego vehicle `small`, aligned to the video timeline. |
| `manifest.json` | Clip ID, data paths, experiment parameters, time compensation, data statistics, and quality notes. |
| `README.md` | Detailed notes for the experiment. |
| `SHA256SUMS` | SHA-256 checksums for experiment files. |

The main fields in `trajectory.csv` are:

```text
frame,time_seconds,x_m,y_m,z_m,odom_speed_m_s,lateral_mm
```

Dynamic object annotations include the ego vehicle `small` (Tracking ID `0`), `ugv5` (ID `5`), and `ugv7` (ID `7`). The ego vehicle is included in `all_object_info` so that the complete vehicle relationship can be inspected in the bird's-eye view.

## 3. Experiment Replay and Visualization

Each experiment has its own `others/viewer.html`. Use the video, TAR files, and trajectory CSV from the same version and Clip. Do not mix files from different experiments.

### 3.1 How to Open the Viewer

1. Clone or download the repository.
2. Open the `others/` directory of the desired experiment version.
3. Open `viewer.html` in Chrome or Firefox.
4. When prompted, load that version's `experimentN.mp4`, TAR files for the matching Clip ID, and `trajectory.csv`.
5. After parsing finishes, use the timeline and view controls to replay the experiment.

The viewer supports loading local files through file pickers. If the current version supports automatic loading, the page can also be opened through a local HTTP server to load experiment files from the same directory.

### 3.2 TAR Selection Rules

- Use the `pose`, `ftheta_intrinsic`, `all_object_info`, and `3d_road_boundaries` TAR files that share the same Clip ID.
- TAR files can be added sequentially from different component directories; previously selected components are retained.
- Selecting the same component again replaces that component. Individual files can be removed, or all loaded TAR files can be cleared.
- Clear the previously loaded TAR files before switching experiment versions.
- The viewer checks Clip IDs to prevent incorrect mixing of data from different experiments.

### 3.3 Viewer Capabilities and Limitations

The viewer provides local replay and inspection of the timing relationship among video, camera pose, object annotations, road boundaries, and the ego trajectory. The ego vehicle can be shown in the bird's-eye view; its own bounding box is hidden in the camera control projection to avoid self-occlusion.

The control/projection view is a local visualization preview. It is not an official WSM4 model inference result and does not indicate that spatial projection accuracy has passed independent validation.

## 4. Time Compensation and Data Processing Conventions

- The time-compensation value for each experiment is recorded in its `manifest.json`.
- Native camera driver timestamps are used; mocap trajectories are aligned to the video timeline according to the experiment's processing workflow.
- The corresponding TAR files and `trajectory.csv` have already received the time compensation recorded in the manifest. The viewer's manual CSV offset should normally remain `0` to avoid applying compensation twice.
- Trajectory interpolation uses real bracketing samples: linear interpolation for translation and quaternion SLERP for orientation, with no extrapolation.
- Version 2 allows a maximum source-sample interval of 60 ms; Version 1 and Version 3 use a 50 ms limit.
- Ego dimensions, bounding-box center, ground height, and fixed camera-mount extrinsics include approximations. See each version's `manifest.json` for assumptions and limitations.
- The manifests state that physical sensor latency between camera exposure and mocap has not been independently calibrated. Software timestamp alignment must therefore not be treated as final physical synchronization accuracy in dynamic scenes.

## 5. Data Integrity and Reproducibility

Each experiment's `others/SHA256SUMS` contains SHA-256 values for key TAR, video, CSV, manifest, and viewer files. To verify file integrity, recalculate SHA-256 values in the corresponding version directory and compare them with the checksum list.

For reproducible replay and analysis:

1. Use the Clip ID and file paths in `manifest.json` as the source of truth.
2. Use video, TAR files, and trajectory CSV from the same version and Clip for a replay.
3. Do not mix same-named TAR files from different experiments.
4. Do not apply another time offset to TAR/CSV files that have already been compensated.
5. Distinguish software timestamp alignment from physical sensor synchronization accuracy.

## 6. Detailed Documentation

- [Version 1 experiment notes](./version1/others/README.md)
- [Version 2 experiment notes](./version2/others/README.md)
- [Version 3 experiment notes](./version3/others/README.md)

---

## 7. Repository Maintenance

When adding a new experiment, follow the `versionN/data/rds_hq/` and `versionN/others/` organization and update:

- The version-specific `README.md`.
- The `manifest.json` with Clip ID, data statistics, time compensation, and quality limitations.
- `SHA256SUMS`.
- The Chinese and English project READMEs in this repository.

Always distinguish between the official WSM4 RDS-HQ data format, content released as part of the official dataset, and the provenance of experiment data organized by this project.
