
import tarfile
import json
import re
import csv

import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import Counter, defaultdict
from matplotlib.lines import Line2D


# ============================================================
# 1. 配置
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\all_object_info\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

# 要观察的 Frame
SELECTED_FRAME = 0

# None = 自动选择出现次数最多的 Tracking ID
# 也可以填写具体 ID，例如 "tracking_id_001"
TRACKING_ID_TO_PLOT = None

# Frame 编号对应的时间基准
# RDS-HQ 相机 Pose 为 30 FPS，常见目标标注索引间隔为 3
FRAME_INDEX_FPS = 30.0

# 是否在 3D 图上标注 Tracking ID
SHOW_TRACK_ID_LABELS = False

if not tar_path.exists():
    raise FileNotFoundError(
        f"TAR 文件不存在: {tar_path}"
    )


# ============================================================
# 2. 读取 TAR 内所有逐帧 JSON
# ============================================================

print("\n" + "=" * 75)
print("STEP 1: READ TAR FILE")
print("=" * 75)

frames = {}

with tarfile.open(tar_path, "r:*") as tar:

    members = [
        m for m in tar.getmembers()
        if m.isfile()
    ]

    print("TAR 内部文件总数:", len(members))

    json_members = []

    for member in members:

        filename = Path(member.name).name

        match = re.search(
            r"(\d+)\.all_object_info\.json$",
            filename,
            re.IGNORECASE
        )

        if match:

            frame_index = int(match.group(1))

            json_members.append(
                (frame_index, member)
            )

    if not json_members:

        print("\nTAR 内部 JSON 文件:")

        for member in members:

            if member.name.lower().endswith(".json"):
                print(member.name)

        raise ValueError(
            "没有找到符合 "
            "XXXXXX.all_object_info.json "
            "格式的文件"
        )

    json_members.sort(
        key=lambda item: item[0]
    )

    for frame_index, member in json_members:

        if frame_index in frames:

            raise ValueError(
                f"发现重复 Frame: {frame_index}"
            )

        file_obj = tar.extractfile(member)

        if file_obj is None:
            continue

        data = json.loads(
            file_obj.read().decode("utf-8-sig")
        )

        if not isinstance(data, dict):

            print(
                f"Frame {frame_index}: JSON 根节点不是 dict，跳过"
            )

            continue

        frames[frame_index] = data

        print(
            f"Frame {frame_index:06d}: "
            f"{len(data)} objects"
        )


if not frames:

    raise ValueError("没有读取到有效的 Frame 数据")

frame_indices = sorted(frames.keys())

print("\n成功读取 Frame 数量:", len(frames))

print("第一个 Frame:", frame_indices[0])

print("最后一个 Frame:", frame_indices[-1])


# ============================================================
# 3. 查看第一个非空 Frame 的完整 JSON
# ============================================================

print("\n" + "=" * 75)
print("STEP 2: JSON STRUCTURE")
print("=" * 75)

first_nonempty_frame = next(
    (
        frame_id
        for frame_id in frame_indices
        if frames[frame_id]
    ),
    None
)

if first_nonempty_frame is None:

    print("所有 Frame 均没有目标标注。")

    raise SystemExit

first_frame_data = frames[first_nonempty_frame]

first_tracking_id = next(
    iter(first_frame_data)
)

first_object = first_frame_data[first_tracking_id]

print("\n第一个非空 Frame:")
print(first_nonempty_frame)

print("\nTracking ID:")
print(first_tracking_id)

print("\n第一个 Object 完整 JSON:")

print(
    json.dumps(
        first_object,
        ensure_ascii=False,
        indent=2
    )
)

print("\nObject Keys:")

print(list(first_object.keys()))


# ============================================================
# 4. 检查数据结构
# ============================================================

required_fields = [

    "object_to_world",

    "object_lwh",

    "object_is_moving",

    "object_type"

]

print("\n" + "=" * 75)
print("STEP 3: FIELD VALIDATION")
print("=" * 75)

for field in required_fields:

    print(
        f"{field}:",
        field in first_object
    )


# ============================================================
# 5. 提取所有目标数据
# ============================================================

print("\n" + "=" * 75)
print("STEP 4: EXTRACT OBJECTS")
print("=" * 75)

frame_objects = {}

observations = []

track_history = defaultdict(list)

invalid_objects = 0

for frame_index in frame_indices:

    objects = frames[frame_index]

    frame_objects[frame_index] = []

    for tracking_id, obj in objects.items():

        try:

            matrix = np.asarray(
                obj["object_to_world"],
                dtype=float
            )

            lwh = np.asarray(
                obj["object_lwh"],
                dtype=float
            )

            object_type = str(
                obj.get("object_type", "UNKNOWN")
            )

            is_moving = obj.get(
                "object_is_moving",
                None
            )

        except (KeyError, TypeError, ValueError):

            invalid_objects += 1

            continue

        # --------------------------------------
        # 检查 4x4 变换矩阵
        # --------------------------------------

        if (
            matrix.shape != (4, 4)
            or not np.isfinite(matrix).all()
        ):

            invalid_objects += 1

            continue

        # 检查齐次坐标最后一行
        if not np.allclose(
            matrix[3],
            [0, 0, 0, 1],
            atol=1e-4
        ):

            print(
                f"WARNING: Frame {frame_index}, "
                f"ID {tracking_id}: "
                "齐次矩阵最后一行异常"
            )

        # --------------------------------------
        # 检查 LWH
        # --------------------------------------

        if (
            lwh.shape != (3,)
            or not np.isfinite(lwh).all()
            or np.any(lwh <= 0)
        ):

            invalid_objects += 1

            continue

        # --------------------------------------
        # 提取中心位置
        # --------------------------------------

        center = matrix[:3, 3]

        # --------------------------------------
        # 提取旋转矩阵
        # --------------------------------------

        rotation = matrix[:3, :3]

        record = {

            "frame": frame_index,

            "tracking_id": str(tracking_id),

            "object_type": object_type,

            "is_moving": is_moving,

            "object_to_world": matrix,

            "rotation": rotation,

            "center": center,

            "lwh": lwh

        }

        frame_objects[frame_index].append(
            record
        )

        observations.append(record)

        track_history[str(tracking_id)].append(
            record
        )


if not observations:

    raise ValueError("没有提取到有效目标数据")

print("\n有效目标观测数量:", len(observations))

print("无效目标数量:", invalid_objects)

print("不同 Tracking ID 数量:", len(track_history))


# ============================================================
# 6. 目标类别统计
# ============================================================

print("\n" + "=" * 75)
print("STEP 5: OBJECT TYPE STATISTICS")
print("=" * 75)

type_observation_counts = Counter()

type_tracking_ids = defaultdict(set)

moving_counts = Counter()

for record in observations:

    object_type = record["object_type"]

    tracking_id = record["tracking_id"]

    type_observation_counts[object_type] += 1

    type_tracking_ids[object_type].add(
        tracking_id
    )

    if record["is_moving"] is True:

        moving_counts["Moving"] += 1

    elif record["is_moving"] is False:

        moving_counts["Not Moving"] += 1

    else:

        moving_counts["Unknown"] += 1


print("\n类别统计:")

for object_type, count in type_observation_counts.most_common():

    unique_tracks = len(
        type_tracking_ids[object_type]
    )

    print(
        f"{object_type:<25} "
        f"Observations={count:<6} "
        f"Unique Tracks={unique_tracks}"
    )


# ============================================================
# 7. 运动状态统计
# ============================================================

print("\n" + "=" * 75)
print("STEP 6: MOVEMENT STATISTICS")
print("=" * 75)

for state, count in moving_counts.items():

    print(
        f"{state:<20}: {count}"
    )


# ============================================================
# 8. 计算每个 Frame 的目标数量
# ============================================================

print("\n" + "=" * 75)
print("STEP 7: FRAME STATISTICS")
print("=" * 75)

frame_object_counts = {

    frame: len(frame_objects[frame])

    for frame in frame_indices

}

for frame, count in frame_object_counts.items():

    print(
        f"Frame {frame:06d}: "
        f"{count} objects"
    )

frame_gaps = np.diff(frame_indices)

if len(frame_gaps):

    print("\nFrame 间隔统计:")

    print(
        "最常见间隔:",
        Counter(frame_gaps.tolist()).most_common(5)
    )

    print(
        "平均间隔:",
        round(float(np.mean(frame_gaps)), 3)
    )


# ============================================================
# 9. 打印第一个目标的几何参数
# ============================================================

print("\n" + "=" * 75)
print("STEP 8: OBJECT GEOMETRY ANALYSIS")
print("=" * 75)

for record in observations[:10]:

    matrix = record["object_to_world"]

    center = record["center"]

    lwh = record["lwh"]

    print("\n" + "-" * 65)

    print("Frame:", record["frame"])

    print("Tracking ID:", record["tracking_id"])

    print("Object Type:", record["object_type"])

    print("Is Moving:", record["is_moving"])

    print("\nWorld Position:")

    print(center.round(3))

    print("\nLength:", round(lwh[0], 3), "m")

    print("Width:", round(lwh[1], 3), "m")

    print("Height:", round(lwh[2], 3), "m")

    print("\nRotation Matrix:")

    print(matrix[:3, :3].round(3))

    print("\nTransformation Matrix:")

    print(matrix.round(3))


# ============================================================
# 10. 定义 3D Bounding Box 的 8 个顶点
# ============================================================

def get_cuboid_corners(matrix, lwh):

    length, width, height = lwh

    # 局部坐标系中的 8 个角点
    local_corners = np.array([

        [-length/2, -width/2, -height/2],

        [ length/2, -width/2, -height/2],

        [ length/2,  width/2, -height/2],

        [-length/2,  width/2, -height/2],

        [-length/2, -width/2,  height/2],

        [ length/2, -width/2,  height/2],

        [ length/2,  width/2,  height/2],

        [-length/2,  width/2,  height/2]

    ])

    rotation = matrix[:3, :3]

    translation = matrix[:3, 3]

    # Local -> World
    world_corners = (
        local_corners @ rotation.T
        + translation
    )

    return world_corners


# 12 条边
BOX_EDGES = [

    (0, 1),
    (1, 2),
    (2, 3),
    (3, 0),

    (4, 5),
    (5, 6),
    (6, 7),
    (7, 4),

    (0, 4),
    (1, 5),
    (2, 6),
    (3, 7)

]


# ============================================================
# 11. 设置类别颜色
# ============================================================

object_types = sorted(
    type_observation_counts.keys()
)

color_map = plt.cm.tab20(
    np.linspace(
        0,
        1,
        max(len(object_types), 1)
    )
)

TYPE_COLORS = {

    object_type: color_map[i]

    for i, object_type in enumerate(object_types)

}


# ============================================================
# 12. 选择要显示的 Frame
# ============================================================

if SELECTED_FRAME in frame_objects:

    selected_frame = SELECTED_FRAME

else:

    selected_frame = min(
        frame_indices,
        key=lambda x: abs(x - SELECTED_FRAME)
    )

print("\n" + "=" * 75)

print("STEP 9: 3D OBJECT VISUALIZATION")

print("=" * 75)

print("Requested Frame:", SELECTED_FRAME)

print("Actual Frame:", selected_frame)

selected_objects = frame_objects[selected_frame]

print("该帧目标数量:", len(selected_objects))

if not selected_objects:

    nonempty_frames = [
        f for f in frame_indices
        if frame_objects[f]
    ]

    selected_frame = min(
        nonempty_frames,
        key=lambda x: abs(x - selected_frame)
    )

    selected_objects = frame_objects[selected_frame]

    print(
        "该帧为空，改用最近的非空 Frame:",
        selected_frame
    )


# ============================================================
# 13. 绘制指定 Frame 的 3D Bounding Boxes
# ============================================================

fig1 = plt.figure(
    figsize=(17, 11)
)

ax3d = fig1.add_subplot(
    121,
    projection="3d"
)

ax_top = fig1.add_subplot(
    122
)

all_corners = []

for record in selected_objects:

    matrix = record["object_to_world"]

    lwh = record["lwh"]

    tracking_id = record["tracking_id"]

    object_type = record["object_type"]

    corners = get_cuboid_corners(
        matrix,
        lwh
    )

    all_corners.append(corners)

    color = TYPE_COLORS[object_type]

    # --------------------------------------
    # 绘制 3D 盒子
    # --------------------------------------

    for a, b in BOX_EDGES:

        ax3d.plot(

            [
                corners[a, 0],
                corners[b, 0]
            ],

            [
                corners[a, 1],
                corners[b, 1]
            ],

            [
                corners[a, 2],
                corners[b, 2]
            ],

            color=color,

            linewidth=1.4

        )

    # 中心点
    center = record["center"]

    ax3d.scatter(

        center[0],

        center[1],

        center[2],

        color=color,

        s=18

    )

    if SHOW_TRACK_ID_LABELS:

        ax3d.text(

            center[0],

            center[1],

            center[2],

            tracking_id,

            fontsize=6

        )

    # --------------------------------------
    # 绘制 XY 俯视图
    # --------------------------------------

    bottom = corners[
        [0, 1, 2, 3, 0]
    ]

    ax_top.plot(

        bottom[:, 0],

        bottom[:, 1],

        color=color,

        linewidth=1.4

    )

    ax_top.scatter(

        center[0],

        center[1],

        color=color,

        s=15

    )


# ============================================================
# 14. 设置 3D 坐标范围
# ============================================================

if all_corners:

    all_corners = np.vstack(all_corners)

    min_xyz = all_corners.min(axis=0)

    max_xyz = all_corners.max(axis=0)

    ranges = max_xyz - min_xyz

    padding = np.maximum(
        ranges * 0.1,
        0.5
    )

    ax3d.set_xlim(
        min_xyz[0] - padding[0],
        max_xyz[0] + padding[0]
    )

    ax3d.set_ylim(
        min_xyz[1] - padding[1],
        max_xyz[1] + padding[1]
    )

    ax3d.set_zlim(
        min_xyz[2] - padding[2],
        max_xyz[2] + padding[2]
    )

    ax3d.set_box_aspect(
        np.maximum(ranges, 0.01)
    )

    ax_top.set_xlim(
        min_xyz[0] - padding[0],
        max_xyz[0] + padding[0]
    )

    ax_top.set_ylim(
        min_xyz[1] - padding[1],
        max_xyz[1] + padding[1]
    )


# ============================================================
# 15. 设置绘图样式
# ============================================================

plt.rcParams["font.sans-serif"] = [

    "Microsoft YaHei",

    "SimHei",

    "DejaVu Sans"

]

plt.rcParams["axes.unicode_minus"] = False

ax3d.set_xlabel("X (m)")

ax3d.set_ylabel("Y (m)")

ax3d.set_zlabel("Z (m)")

ax3d.set_title(
    f"3D Object Bounding Boxes - Frame {selected_frame}"
)

ax3d.view_init(
    elev=25,
    azim=-60
)

ax3d.set_proj_type("ortho")

ax3d.grid(True)

ax_top.set_xlabel("X (m)")

ax_top.set_ylabel("Y (m)")

ax_top.set_title(
    f"Object Top View - Frame {selected_frame}"
)

ax_top.set_aspect(
    "equal",
    adjustable="box"
)

ax_top.grid(
    True,
    alpha=0.3
)

legend_handles = [

    Line2D(

        [0],

        [0],

        color=TYPE_COLORS[t],

        linewidth=2,

        label=t

    )

    for t in object_types

]

ax3d.legend(
    handles=legend_handles,
    loc="upper left",
    fontsize=8
)

fig1.tight_layout()

output_3d = (

    tar_path.parent
    / f"all_object_info_frame_{selected_frame:06d}_3d.png"

)

fig1.savefig(
    output_3d,
    dpi=300,
    bbox_inches="tight"
)

print("\n3D 图片保存:", output_3d)


# ============================================================
# 16. 绘制目标数量和类别统计图
# ============================================================

print("\n" + "=" * 75)

print("STEP 10: OBJECT STATISTICS VISUALIZATION")

print("=" * 75)

fig2, (ax_count, ax_type) = plt.subplots(
    1,
    2,
    figsize=(16, 6)
)

# 每帧目标数量
ax_count.plot(

    frame_indices,

    [
        frame_object_counts[f]
        for f in frame_indices
    ],

    marker="o",

    markersize=3,

    linewidth=1.5

)

ax_count.set_xlabel("Frame Index")

ax_count.set_ylabel("Number of Objects")

ax_count.set_title("Object Count per Frame")

ax_count.grid(
    True,
    alpha=0.3
)

# 目标类别数量
types_sorted = type_observation_counts.most_common()

type_names = [
    x[0] for x in types_sorted
]

type_values = [
    x[1] for x in types_sorted
]

type_colors = [
    TYPE_COLORS[t] for t in type_names
]

ax_type.barh(

    type_names,

    type_values,

    color=type_colors

)

ax_type.invert_yaxis()

ax_type.set_xlabel("Object Observations")

ax_type.set_title("Object Type Distribution")

ax_type.grid(
    axis="x",
    alpha=0.3
)

fig2.tight_layout()

output_stats = (

    tar_path.parent
    / "all_object_info_statistics.png"

)

fig2.savefig(
    output_stats,
    dpi=300,
    bbox_inches="tight"
)

print("统计图片保存:", output_stats)


# ============================================================
# 17. 选择一个 Tracking ID 绘制运动轨迹
# ============================================================

print("\n" + "=" * 75)

print("STEP 11: TRACKING TRAJECTORY")

print("=" * 75)

if TRACKING_ID_TO_PLOT is None:

    selected_tracking_id = max(

        track_history,

        key=lambda k: len(track_history[k])

    )

else:

    selected_tracking_id = str(
        TRACKING_ID_TO_PLOT
    )


if selected_tracking_id not in track_history:

    print(
        "找不到 Tracking ID:",
        selected_tracking_id
    )

else:

    trajectory_records = sorted(

        track_history[selected_tracking_id],

        key=lambda x: x["frame"]

    )

    trajectory = np.array([

        r["center"]

        for r in trajectory_records

    ])

    trajectory_frames = np.array([

        r["frame"]

        for r in trajectory_records

    ])

    object_type = trajectory_records[0]["object_type"]

    print("Tracking ID:", selected_tracking_id)

    print("Object Type:", object_type)

    print("观测帧数:", len(trajectory_records))

    print("起始 Frame:", trajectory_frames[0])

    print("结束 Frame:", trajectory_frames[-1])

    print("\n起点 XYZ:")

    print(trajectory[0].round(3))

    print("\n终点 XYZ:")

    print(trajectory[-1].round(3))

    # 轨迹相邻观测点之间的距离
    if len(trajectory) >= 2:

        distances = np.linalg.norm(

            np.diff(trajectory, axis=0),

            axis=1

        )

        total_distance = distances.sum()

    else:

        total_distance = 0.0

    print(
        "\n轨迹累计位移长度:",
        round(total_distance, 3),
        "m"
    )

    # 绘制 3D 和 XY 轨迹
    fig3 = plt.figure(
        figsize=(16, 7)
    )

    ax_traj_3d = fig3.add_subplot(
        121,
        projection="3d"
    )

    ax_traj_xy = fig3.add_subplot(
        122
    )

    color = TYPE_COLORS[object_type]

    ax_traj_3d.plot(

        trajectory[:, 0],

        trajectory[:, 1],

        trajectory[:, 2],

        color=color,

        linewidth=2,

        marker="o",

        markersize=3

    )

    ax_traj_3d.scatter(

        *trajectory[0],

        color="green",

        s=80,

        label="Start"

    )

    ax_traj_3d.scatter(

        *trajectory[-1],

        color="red",

        s=80,

        label="End"

    )

    ax_traj_xy.plot(

        trajectory[:, 0],

        trajectory[:, 1],

        color=color,

        linewidth=2,

        marker="o",

        markersize=3

    )

    ax_traj_xy.scatter(

        trajectory[0, 0],

        trajectory[0, 1],

        color="green",

        s=80,

        label="Start"

    )

    ax_traj_xy.scatter(

        trajectory[-1, 0],

        trajectory[-1, 1],

        color="red",

        s=80,

        label="End"

    )

    ax_traj_3d.set_xlabel("X (m)")

    ax_traj_3d.set_ylabel("Y (m)")

    ax_traj_3d.set_zlabel("Z (m)")

    ax_traj_3d.set_title(
        f"3D Trajectory - {selected_tracking_id}"
    )

    ax_traj_3d.view_init(
        elev=25,
        azim=-60
    )

    ax_traj_3d.legend()

    ax_traj_xy.set_xlabel("X (m)")

    ax_traj_xy.set_ylabel("Y (m)")

    ax_traj_xy.set_title("Trajectory Top View")

    ax_traj_xy.set_aspect(
        "equal",
        adjustable="datalim"
    )

    ax_traj_xy.grid(
        True,
        alpha=0.3
    )

    ax_traj_xy.legend()

    fig3.tight_layout()

    output_trajectory = (

        tar_path.parent
        / f"trajectory_{selected_tracking_id}.png"

    )

    fig3.savefig(

        output_trajectory,

        dpi=300,

        bbox_inches="tight"

    )

    print(
        "\n轨迹图片保存:",
        output_trajectory
    )


# ============================================================
# 18. 导出 CSV
# ============================================================

print("\n" + "=" * 75)

print("STEP 12: EXPORT CSV")

print("=" * 75)

csv_path = (

    tar_path.parent
    / "all_object_info_observations.csv"

)

with open(

    csv_path,

    "w",

    newline="",

    encoding="utf-8-sig"

) as f:

    writer = csv.writer(f)

    writer.writerow([

        "frame",

        "time_seconds",

        "tracking_id",

        "object_type",

        "object_is_moving",

        "x",

        "y",

        "z",

        "length",

        "width",

        "height"

    ])

    for record in observations:

        x, y, z = record["center"]

        length, width, height = record["lwh"]

        writer.writerow([

            record["frame"],

            record["frame"] / FRAME_INDEX_FPS,

            record["tracking_id"],

            record["object_type"],

            record["is_moving"],

            x,

            y,

            z,

            length,

            width,

            height

        ])

print("CSV 保存:", csv_path)


# ============================================================
# 19. 最终统计
# ============================================================

print("\n" + "=" * 75)

print("ALL OBJECT INFO ANALYSIS COMPLETED")

print("=" * 75)

print("Frame 数量:", len(frames))

print("有效目标观测数量:", len(observations))

print("Tracking ID 数量:", len(track_history))

print("无效数据数量:", invalid_objects)

print("目标类别数量:", len(type_observation_counts))

print("\n生成文件:")

print(output_3d.name)

print(output_stats.name)

if selected_tracking_id in track_history:

    print(output_trajectory.name)

print(csv_path.name)


# ============================================================
# 20. 显示所有图像
# ============================================================

plt.show()
