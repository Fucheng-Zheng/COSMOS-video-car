# WSM4 / RDS-HQ Data Format Guide

[简体中文](./README_WSM4_DATA_FORMAT.md) \| **English**

**Document purpose:** Data handover and implementation reference for engineers who need to read, validate, associate, or convert the supplied WSM4 input data.

**Dataset / Clip ID**

```text
0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272
```

This document describes the files and values present in the supplied `data.zip`. Field names and sample structures below are taken from the delivered archives, CSV files, NumPy arrays, and bundled viewer/parser code. Where the package does not define a convention unambiguously, that limitation is called out rather than guessed.

------------------------------------------------------------------------

## 1. Dataset overview

The package contains one RDS-HQ clip with:

- 7 F-theta cameras.
- 8 static 3D map components.
- Dynamic object annotations with tracking IDs.
- Per-camera pose matrices at 30 Hz.
- Traffic-light state sequences at 30 Hz.
- F-theta intrinsic calibration for all 7 cameras.

**Important:** RGB camera images and LiDAR point clouds are **not included** in this package. PNG files are derived visualizations/debug plots, not raw camera frames. The HTML files are local data viewers.

### 1.1 Timeline and sampling rates

| Data stream          | Sampling | Frame indices      |                Count |     Time range |
|----------------------|---------:|--------------------|---------------------:|---------------:|
| Camera pose          |    30 Hz | `0` through `648`  |       649 per camera | `0.0`–`21.6 s` |
| Traffic-light states |    30 Hz | `0` through `648`  | 649 states per light | `0.0`–`21.6 s` |
| Dynamic objects      |    10 Hz | `0, 3, 6, ... 648` |           217 frames | `0.0`–`21.6 s` |

The 30 Hz frame index is the common timeline:

```text
time_seconds = frame_index / 30.0
```

Object annotations are sampled every third 30 Hz frame. The `frame` column in the object CSV is the **30 Hz timeline frame index**, not a zero-based 10 Hz row number. For example, object frame `3` corresponds to `0.1 s`, and object frame `648` corresponds to `21.6 s`.

------------------------------------------------------------------------

## 2. Package and directory layout

The outer ZIP has a `data/` root. The principal data directory is `data/rds_hq/`.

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
├── *.py                         # analysis / visualization scripts
├── rds_hq_4d_object_viewer.html
└── rds_hq_pose_ftheta_object_fusion.html
```

There are **12 TAR archives**: 8 static-map archives, 1 dynamic-object archive, 1 pose archive, 1 F-theta intrinsic archive, and 1 traffic-light-state archive.

The TAR files are ordinary TAR archives (not `.tar.gz`). Read the members inside each TAR; do not treat the TAR itself as JSON or NPY.

### 2.1 Archive member naming

Let `<clip_id>` be the Clip ID shown above.

| Component            | Member naming pattern                          | Member format |
|----------------------|------------------------------------------------|---------------|
| Static map           | `<clip_id>.<component>.json`                   | JSON          |
| Dynamic objects      | `<clip_id>.<frame:06d>.all_object_info.json`   | JSON          |
| Camera pose          | `<clip_id>.<frame:06d>.pose.<camera_name>.npy` | NumPy NPY     |
| F-theta intrinsic    | `<clip_id>.ftheta_intrinsic.<camera_name>.npy` | NumPy NPY     |
| Traffic-light states | `<clip_id>.aggregated_states.json`             | JSON          |

The `<frame:06d>` token is a six-digit, zero-padded frame index, for example `000000`, `000003`, and `000648`.

------------------------------------------------------------------------

## 3. Static 3D map data (JSON)

### 3.1 Common JSON structure

All 8 static-map JSON files have a top-level `labels` array. Each item contains `labelData.shape3d`. The geometry is represented by one of `polyline3d`, `surface`, or `cuboid3d`.

Generic examples:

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

The example values above are illustrative. Actual vertex coordinates and attribute values must be read from the corresponding archive.

### 3.2 Geometry definitions

| Geometry key | `vertices` structure                           | Meaning / observed usage                                                           |
|--------------|------------------------------------------------|------------------------------------------------------------------------------------|
| `polyline3d` | `N × 3` numeric array; each row is `[x, y, z]` | Open 3D line/polyline. Used by lane lines, road boundaries, poles, and wait lines. |
| `surface`    | `N × 3` numeric array; each row is `[x, y, z]` | Polygon boundary in 3D. Used by crosswalks and road markings.                      |
| `cuboid3d`   | `8 × 3` numeric array                          | Eight 3D corners of a cuboid. Used by traffic lights and traffic signs.            |

`N` is variable for polylines and surfaces. The delivered scripts validate at least 2 vertices for polylines and at least 3 for surfaces. Coordinates are numeric values; do not assume a different coordinate frame or axis order than `[x, y, z]`.

### 3.3 Map components and observed label counts

| Directory / component | Count | Geometry     | Attributes present in this clip |
|-----------------------|------:|--------------|---------------------------------|
| `3d_crosswalks`       |    11 | `surface`    | None observed                   |
| `3d_lanelines`        |   220 | `polyline3d` | `colors`, `styles`              |
| `3d_poles`            |   178 | `polyline3d` | None observed                   |
| `3d_road_boundaries`  |   349 | `polyline3d` | `boundary_type`                 |
| `3d_road_markings`    |   113 | `surface`    | `road_marking_class`            |
| `3d_traffic_lights`   |    44 | `cuboid3d`   | `feature_id`                    |
| `3d_traffic_signs`    |   182 | `cuboid3d`   | `sign_class`                    |
| `3d_wait_lines`       |    26 | `polyline3d` | `is_implicit`                   |

### 3.4 Attribute encoding

Attributes are stored as an array under `labelData.shape3d.attributes`. The `name` field identifies the attribute. The value is stored in a type-specific field:

| Value field | JSON type                             | Example                                                 |
|-------------|---------------------------------------|---------------------------------------------------------|
| `text`      | string                                | `{"name":"boundary_type","text":"road_boundary"}`       |
| `flag`      | boolean                               | `{"name":"is_implicit","flag":false}`                   |
| `enumsList` | object containing an array of strings | `{"name":"colors","enumsList":{"enumsList":["WHITE"]}}` |

Do not assume every geometry has an `attributes` array. Crosswalks and poles in this clip do not have one.

### 3.5 Attribute values observed in this clip

- `lanelines.colors`: `WHITE`, `YELLOW`.
- `lanelines.styles`: `SOLID_SINGLE`, `LONG_DASHED_SINGLE`, `SOLID_GROUP`, `SHORT_DASHED_SINGLE`, `OTHER`.
- `road_boundaries.boundary_type`: `tall_curb`, `road_boundary`, `barrier`.
- `wait_lines.is_implicit`: `false` for all 26 records in this clip.
- `road_markings.road_marking_class`:
  - `ROI_POLYGON_DIRECTION_PAINT_FORWARD`
  - `ROI_POLYGON_DIRECTION_PAINT_LEFT`
  - `ROI_POLYGON_TEXT_PAINT`
  - `ROI_POLYGON_DIRECTION_PAINT_RIGHT`
  - `OTHER`
  - `ROI_POLYGON_ROAD_MARKING_STOP`
  - `ROI_POLYGON_DIRECTION_PAINT_RIGHT_FORWARD`
  - `ROI_POLYGON_DIRECTION_PAINT_LEFT_FORWARD`
  - `ROI_POLYGON_KEEP_CLEAR`
- `traffic_signs.sign_class`:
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

### 3.6 Traffic-light geometry identity

Each traffic-light cuboid has an attribute named `feature_id`, encoded as a string in `text`. Use this `feature_id` to join static traffic-light geometry to the corresponding record in `aggregated_states.json` (see Section 7). Do not rely solely on array position when joining the two datasets.

------------------------------------------------------------------------

## 4. Dynamic object annotations (JSON + CSV)

### 4.1 Per-frame JSON structure

The `all_object_info` TAR contains 217 JSON files, one per 10 Hz object-observation frame. The root JSON object is a dictionary keyed by `tracking_id` (string). The ID is the dictionary key; it is not repeated as a field inside the object record.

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

The matrix values above are shortened for display; use the full precision values from the JSON file.

| Field              | Type                 | Definition                                                                                                                                                                           |
|--------------------|----------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Dictionary key     | string               | `tracking_id` for this object in this frame.                                                                                                                                         |
| `object_type`      | string               | Object category. Observed values: `Car`, `Pedestrian`, `Truck`, `Cyclist`, `Others`.                                                                                                 |
| `object_is_moving` | boolean              | Whether the object is marked as moving.                                                                                                                                              |
| `object_lwh`       | array of 3 numbers   | Object dimensions in `[length, width, height]` order.                                                                                                                                |
| `object_to_world`  | 4 × 4 numeric matrix | Homogeneous object-to-world transform. The upper-left `3 × 3` block is rotation; the last column `[0][3]`, `[1][3]`, `[2][3]` is the world position; the last row is `[0, 0, 0, 1]`. |

The bundled fusion viewer interprets object dimensions and distances in meters. The transform is applied to column-vector points (`p_world = object_to_world × p_object`).

### 4.2 Object CSV structure

File:

```text
data/rds_hq/all_object_info/all_object_info_observations.csv
```

The CSV is a flattened table of the same object observations. It contains 16,288 data rows and 11 columns.

| Column             | Type            | Definition                                                            |
|--------------------|-----------------|-----------------------------------------------------------------------|
| `frame`            | integer         | 30 Hz timeline frame index; values are `0, 3, 6, ..., 648`.           |
| `time_seconds`     | float           | Observation timestamp in seconds; equals `frame / 30.0` in this clip. |
| `tracking_id`      | integer-like ID | Object tracking identifier.                                           |
| `object_type`      | string          | `Car`, `Pedestrian`, `Truck`, `Cyclist`, or `Others`.                 |
| `object_is_moving` | boolean text    | `True` or `False` in the CSV. Convert to a boolean when loading.      |
| `x`                | float           | Translation X from `object_to_world[0][3]`.                           |
| `y`                | float           | Translation Y from `object_to_world[1][3]`.                           |
| `z`                | float           | Translation Z from `object_to_world[2][3]`.                           |
| `length`           | float           | Object length; corresponds to `object_lwh[0]`.                        |
| `width`            | float           | Object width; corresponds to `object_lwh[1]`.                         |
| `height`           | float           | Object height; corresponds to `object_lwh[2]`.                        |

Observed object statistics:

| Object type | Observation rows |
|-------------|-----------------:|
| Car         |           15,494 |
| Pedestrian  |              415 |
| Truck       |              205 |
| Others      |              163 |
| Cyclist     |               11 |
| **Total**   |       **16,288** |

There are 217 distinct observation frames and 320 distinct tracking IDs in the clip. The numeric tracking IDs range from 1 to 555; IDs are not a dense consecutive sequence.

**CSV encoding note:** The supplied CSV files may include a UTF-8 BOM. Open them with `encoding="utf-8-sig"` to avoid a BOM prefix in the first column name.

------------------------------------------------------------------------

## 5. Camera pose (NPY)

Archive:

```text
data/rds_hq/pose/<clip_id>.tar
```

The TAR contains 4,543 NPY files: 649 frames × 7 cameras.

### 5.1 File naming

```text
<clip_id>.<frame:06d>.pose.<camera_name>.npy
```

Example:

```text
<clip_id>.000000.pose.camera_front_wide_120fov.npy
```

### 5.2 Array format

| Property            | Value                                                              |
|---------------------|--------------------------------------------------------------------|
| Shape               | `(4, 4)`                                                           |
| Data type           | `float64` for 6 cameras; `float32` for `camera_front_tele_30fov`   |
| Matrix type         | 4 × 4 homogeneous transform                                        |
| Last row            | `[0, 0, 0, 1]` in the supplied data                                |
| Transform direction | Camera-to-world, as used by the bundled pose/F-theta fusion viewer |

The matrix is stored as a normal 2D NumPy array. The bundled viewer uses its inverse to transform world points into camera coordinates. Its camera convention treats local camera `+Z` as the forward direction.

### 5.3 Camera names

The following 7 camera names are present in both the pose and intrinsic archives:

1.  `camera_front_wide_120fov`
2.  `camera_front_tele_30fov`
3.  `camera_cross_left_120fov`
4.  `camera_cross_right_120fov`
5.  `camera_rear_left_70fov`
6.  `camera_rear_right_70fov`
7.  `camera_rear_tele_30fov`

Each camera has exactly 649 pose matrices, with frame indices `000000` through `000648`.

------------------------------------------------------------------------

## 6. F-theta camera intrinsic calibration (NPY + CSV)

Archive:

```text
data/rds_hq/ftheta_intrinsic/<clip_id>.tar
```

The TAR contains 7 NPY files, one per camera. Each supplied NPY array has shape `(11,)` and data type `float64`.

### 6.1 NPY vector layout

The 11 values are stored in this order:

| Index | Parameter    | Meaning                                                              |
|------:|--------------|----------------------------------------------------------------------|
|     0 | `cx`         | Principal-point X coordinate in pixels.                              |
|     1 | `cy`         | Principal-point Y coordinate in pixels.                              |
|     2 | `width`      | Image width in pixels.                                               |
|     3 | `height`     | Image height in pixels.                                              |
|     4 | `p0`         | F-theta polynomial coefficient for power 0.                          |
|     5 | `p1`         | F-theta polynomial coefficient for power 1.                          |
|     6 | `p2`         | F-theta polynomial coefficient for power 2.                          |
|     7 | `p3`         | F-theta polynomial coefficient for power 3.                          |
|     8 | `p4`         | F-theta polynomial coefficient for power 4.                          |
|     9 | `p5`         | F-theta polynomial coefficient for power 5.                          |
|    10 | `is_bw_poly` | Direction flag: `1` = backward polynomial; `0` = forward polynomial. |

The bundled viewer evaluates the polynomial as:

```text
P(x) = p0 + p1*x + p2*x^2 + p3*x^3 + p4*x^4 + p5*x^5
```

For a backward polynomial, the viewer uses image radius as input and obtains the ray angle. For a forward polynomial, it uses ray angle as input and obtains image radius.

### 6.2 Intrinsic summary CSV

File:

```text
data/rds_hq/ftheta_intrinsic/ftheta_intrinsic_summary.csv
```

Columns:

```text
camera_name,cx,cy,width,height,is_bw_poly,p0,p1,p2,p3,p4,p5,c,d,e
```

The CSV contains 7 camera rows. In addition to the 11 NPY values, it includes `c`, `d`, and `e`, which define the optional 2D linear correction matrix used by the bundled viewer:

```text
A = [[c, d],
     [e, 1]]
```

For this supplied clip, the CSV values are `c=1`, `d=0`, and `e=0` for all cameras (identity correction). The bundled parser also supports an optional 14-value NPY variant where `c`, `d`, and `e` are appended at indices 11–13; however, the NPY files in this delivered clip are all 11 values long.

All cameras in this clip have image dimensions `1924 × 1084`. The CSV should also be opened with `encoding="utf-8-sig"` because its first header field contains a UTF-8 BOM.

------------------------------------------------------------------------

## 7. Traffic-light states (JSON)

Archive:

```text
data/rds_hq/3d_traffic_lights_lightnet_status/<clip_id>.tar
```

The TAR contains one JSON file named `<clip_id>.aggregated_states.json`.

### 7.1 Top-level structure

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

The example state array is abbreviated. In the supplied file, every traffic-light `state` array contains 649 entries, one per 30 Hz frame.

| Field                          | Type              | Meaning                                                                                      |
|--------------------------------|-------------------|----------------------------------------------------------------------------------------------|
| `state_to_legacy_render_state` | object/dictionary | Maps each raw LightNet state string to a simplified render state.                            |
| `traffic_light_states`         | object/dictionary | Records keyed by string indices (`"0"` through `"43"` in this clip).                         |
| `feature_id`                   | string            | Traffic-light identity; join to `feature_id` on the static traffic-light geometry.           |
| `state`                        | array of strings  | Raw state sequence indexed by 30 Hz frame. `state[0]` is frame 0; `state[648]` is frame 648. |

### 7.2 Raw states and simplified mapping

Raw states present in this clip:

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

The supplied mapping groups them as follows:

| Raw state                     | Simplified state |
|-------------------------------|------------------|
| `green_left_arrow`            | `green`          |
| `green_right_arrow`           | `green`          |
| `green_right_arrow_red_solid` | `green`          |
| `green_solid`                 | `green`          |
| `green_up_arrow`              | `green`          |
| `red_left_arrow`              | `red`            |
| `red_solid`                   | `red`            |
| `red_vru`                     | `red`            |
| `stateless`                   | `unknown`        |
| `unknown`                     | `unknown`        |

There is no raw `yellow` state in the supplied clip. A downstream consumer should preserve unknown/unmapped values rather than silently treating them as green or red.

------------------------------------------------------------------------

## 8. Data association rules

Use the following keys to align the streams:

1.  **Clip identity:** all archives must use the same `<clip_id>`.
2.  **Camera identity:** match pose and intrinsic data by the exact `camera_name` suffix in the NPY filename.
3.  **Frame identity:** parse the six-digit frame token from pose and object JSON filenames as an integer.
4.  **Time:** calculate `time_seconds = frame_index / 30.0` for the common timeline.
5.  **Object-to-CSV association:** `tracking_id` is the object JSON dictionary key and the CSV `tracking_id` column. CSV `x/y/z` correspond to the translation column of `object_to_world`; CSV `length/width/height` correspond to `object_lwh`.
6.  **Traffic-light geometry-to-state association:** join by `feature_id`, not by the order of records in two JSON objects/arrays.
7.  **Object/pose synchronization:** object frames exist every 3 pose frames. Use the same frame index to match exact observations; if an application interpolates object positions between 10 Hz observations, interpolation is an application-level operation, not an additional raw data stream.

------------------------------------------------------------------------

## 9. Python reading examples

The examples below use only standard Python plus NumPy. They read directly from TAR archives without extracting every member to disk.

### 9.1 Read a JSON member from a TAR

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

### 9.2 Read object frames from the object TAR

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

### 9.3 Read pose and intrinsic NPY arrays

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

### 9.4 Read the object observation CSV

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

## 10. Validation checklist

A reader implementation should be able to verify the following against this delivered clip:

- [ ] All 12 component TAR archives can be opened as ordinary TAR files.
- [ ] Each of the 8 static-map JSON files has a top-level `labels` array.
- [ ] Static-map label counts match Section 3.3.
- [ ] Dynamic-object TAR contains 217 frame JSON members: `000000`, `000003`, ..., `000648`.
- [ ] Every object record contains `object_type`, `object_is_moving`, `object_lwh`, and `object_to_world`.
- [ ] `object_lwh` has 3 positive values and `object_to_world` has shape `4 × 4` with homogeneous last row `[0, 0, 0, 1]`.
- [ ] Object CSV contains 16,288 data rows and 217 distinct frame values.
- [ ] For every CSV row, `time_seconds == frame / 30.0` (within floating-point tolerance).
- [ ] Pose TAR contains 4,543 arrays: 649 frames for each of 7 cameras; every array is `4 × 4`.
- [ ] Intrinsic TAR contains 7 arrays, each of shape `(11,)` for this clip.
- [ ] Traffic-light state JSON contains 44 records, each with a 649-element `state` array.
- [ ] Traffic-light state records can be joined to the 44 traffic-light geometries using `feature_id`.

------------------------------------------------------------------------

## 11. Package limitations and items to confirm with the data producer

The following points are not fully specified by the delivered package and should be confirmed before implementing a strict cross-system interface:

1.  **World-frame definition:** the package provides 3D coordinates and camera-to-world matrices, but does not include a formal statement of the world-frame origin, handedness, or global axis orientation.
2.  **Coordinate units:** the bundled fusion viewer labels object dimensions and distances in meters. Confirm that the same unit convention applies to every map vertex and pose translation in the consuming system.
3.  **Static map identity:** most static-map label records do not expose a separate stable label ID in the supplied JSON. Traffic lights do expose `feature_id`; other components should not be assigned synthetic persistent IDs unless the producer defines an ID policy.
4.  **Missing sensor payloads:** no RGB frames or LiDAR point clouds are present. A consumer that requires image pixels or point-cloud geometry needs those streams supplied separately.
5.  **Interpolation policy:** raw object annotations are 10 Hz while pose and traffic-light states are 30 Hz. Any interpolation or hold-last-value behavior must be agreed at the application layer.

------------------------------------------------------------------------

## 12. Included utilities (not part of the raw data schema)

- `rds_hq_4d_object_viewer.html`: browser-based viewer for the `all_object_info` TAR.
- `rds_hq_pose_ftheta_object_fusion.html`: browser-based fusion viewer for object annotations, camera-to-world pose, and F-theta intrinsics. It can project 3D object boxes onto a calibrated F-theta image plane, but no RGB image is included in this package.
- The supplied `.py` files are analysis/visualization scripts for map components, object observations, traffic-light states, and camera intrinsics.
- PNG files are generated visualizations, not source RGB camera images.
