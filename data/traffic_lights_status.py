
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import Counter
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch


# ============================================================
# 1. 配置文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_traffic_lights_lightnet_status\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

# 之前读取的交通灯几何文件
geometry_tar_path = (
    tar_path.parent.parent
    / "3d_traffic_lights"
    / tar_path.name
)

# 想查看哪一帧的 3D 交通灯状态
SELECTED_FRAME = 0

if not tar_path.exists():
    raise FileNotFoundError(
        f"TAR 文件不存在: {tar_path}"
    )


# ============================================================
# 2. 通用函数：从 TAR 中读取 JSON
# ============================================================

def read_json_from_tar(path, preferred_suffix):

    if not path.exists():
        raise FileNotFoundError(
            f"TAR 文件不存在: {path}"
        )

    with tarfile.open(path, "r:*") as tar:

        members = [
            m for m in tar.getmembers()
            if m.isfile()
        ]

        print("\nTAR 内部文件:")

        for member in members:
            print(
                f"{member.name} "
                f"({member.size} bytes)"
            )

        json_members = [
            m for m in members
            if m.name.lower().endswith(".json")
        ]

        candidates = [
            m for m in json_members
            if m.name.lower().endswith(
                preferred_suffix.lower()
            )
        ]

        # 只有一个 JSON 时允许自动回退
        if len(candidates) == 0 and len(json_members) == 1:
            candidates = json_members

        if len(candidates) != 1:

            raise ValueError(
                f"无法唯一确定目标 JSON。\n"
                f"期望后缀: {preferred_suffix}\n"
                f"候选数量: {len(candidates)}\n"
                f"JSON 文件: {[m.name for m in json_members]}"
            )

        target = candidates[0]

        print("\n成功匹配:", target.name)

        file_obj = tar.extractfile(target)

        if file_obj is None:
            raise ValueError("无法提取 JSON")

        data = json.loads(
            file_obj.read().decode("utf-8-sig")
        )

    return data


# ============================================================
# 3. 读取 aggregated_states.json
# ============================================================

print("\n" + "=" * 75)
print("STEP 1: READ TRAFFIC LIGHT STATUS TAR")
print("=" * 75)

json_data = read_json_from_tar(
    tar_path,
    ".aggregated_states.json"
)

print("\nJSON 加载成功！")


# ============================================================
# 4. 查看 JSON 数据结构
# ============================================================

print("\n" + "=" * 75)
print("STEP 2: JSON STRUCTURE")
print("=" * 75)

print("顶层 Keys:", list(json_data.keys()))

state_mapping = json_data.get(
    "state_to_legacy_render_state",
    {}
)

signal_records = json_data.get(
    "traffic_light_states",
    {}
)

if not isinstance(state_mapping, dict):
    raise TypeError("state_to_legacy_render_state 必须是 dict")

if not isinstance(signal_records, dict):
    raise TypeError("traffic_light_states 必须是 dict")

print("\n状态映射表:")
print(
    json.dumps(
        state_mapping,
        ensure_ascii=False,
        indent=2
    )
)

print("\n交通灯数量:", len(signal_records))


# ============================================================
# 5. 查看第一个交通灯的完整 JSON
# ============================================================

if signal_records:

    first_key = sorted(
        signal_records.keys(),
        key=lambda x: (
            0, int(x)
        ) if str(x).isdigit() else (
            1, str(x)
        )
    )[0]

    print("\n" + "=" * 75)
    print("STEP 3: FIRST TRAFFIC LIGHT")
    print("=" * 75)

    print("索引:", first_key)

    print(
        json.dumps(
            signal_records[first_key],
            ensure_ascii=False,
            indent=2
        )
    )

    print(
        "\n第一个交通灯的 Keys:",
        list(signal_records[first_key].keys())
    )


# ============================================================
# 6. 提取全部交通灯状态序列
# ============================================================

print("\n" + "=" * 75)
print("STEP 4: EXTRACT TRAFFIC LIGHT STATES")
print("=" * 75)

signals = []

raw_state_counts = Counter()

basic_state_counts = Counter()

BASIC_STATES = [
    "red",
    "yellow",
    "green",
    "unknown"
]

# 状态颜色
STATE_COLORS = {
    "red": "#E53935",
    "yellow": "#FBC02D",
    "green": "#43A047",
    "unknown": "#9E9E9E"
}

for key in sorted(
    signal_records.keys(),
    key=lambda x: (
        0, int(x)
    ) if str(x).isdigit() else (
        1, str(x)
    )
):

    record = signal_records[key]

    if not isinstance(record, dict):
        print(f"Signal {key}: 数据格式错误，跳过")
        continue

    feature_id = record.get("feature_id")

    raw_states = record.get("state")

    if not isinstance(raw_states, list):
        print(f"Signal {key}: state 不是列表，跳过")
        continue

    # 根据官方映射表转换基础颜色
    basic_states = []

    for raw_state in raw_states:

        mapped_state = state_mapping.get(
            raw_state,
            "unknown"
        )

        if mapped_state not in BASIC_STATES:
            print(
                f"WARNING: 未识别的映射值: "
                f"{raw_state} -> {mapped_state}"
            )
            mapped_state = "unknown"

        basic_states.append(mapped_state)

    raw_state_counts.update(raw_states)

    basic_state_counts.update(basic_states)

    # 计算状态变化次数
    transitions = sum(
        raw_states[i] != raw_states[i - 1]
        for i in range(1, len(raw_states))
    )

    signals.append({

        "index": str(key),

        "feature_id": feature_id,

        "raw_states": raw_states,

        "basic_states": basic_states,

        "frame_count": len(raw_states),

        "transitions": transitions

    })


# ============================================================
# 7. 输出每个交通灯的详细分析
# ============================================================

print("\n" + "=" * 75)
print("STEP 5: TRAFFIC LIGHT STATE ANALYSIS")
print("=" * 75)

if not signals:

    print("当前数据没有交通灯状态记录。")

else:

    for signal in signals:

        print("\n" + "=" * 70)

        print(
            f"SIGNAL INDEX: {signal['index']}"
        )

        print("=" * 70)

        print(
            "Feature ID:",
            signal["feature_id"]
        )

        print(
            "Frame 数量:",
            signal["frame_count"]
        )

        print(
            "状态变化次数:",
            signal["transitions"]
        )

        print("\n原始状态统计:")

        print(
            dict(Counter(signal["raw_states"]))
        )

        print("\n基础颜色统计:")

        print(
            dict(Counter(signal["basic_states"]))
        )

        print("\n前 30 帧状态:")

        for i, state in enumerate(
            signal["raw_states"][:30]
        ):

            print(
                f"Frame {i:06d}: "
                f"{state:<30} "
                f"({signal['basic_states'][i]})"
            )

        if signal["frame_count"] > 30:
            print("... 后续状态省略")


# ============================================================
# 8. 检查不同交通灯的时间序列长度
# ============================================================

print("\n" + "=" * 75)
print("STEP 6: FRAME COUNT VALIDATION")
print("=" * 75)

if signals:

    frame_lengths = [
        signal["frame_count"]
        for signal in signals
    ]

    print("各交通灯 Frame 数量:", frame_lengths)

    if len(set(frame_lengths)) == 1:

        total_frames = frame_lengths[0]

        print(
            "所有交通灯帧数一致:",
            total_frames
        )

    else:

        total_frames = max(frame_lengths)

        print(
            "WARNING: 不同交通灯的状态序列长度不一致"
        )

        print(
            "最大 Frame 数:",
            total_frames
        )

        print(
            "请进一步检查原始数据和 Pose 时间轴"
        )

else:

    total_frames = 0


# ============================================================
# 9. 绘制交通灯状态时间轴 Heatmap
# ============================================================

if signals and total_frames > 0:

    print("\n" + "=" * 75)
    print("STEP 7: STATE TIMELINE VISUALIZATION")
    print("=" * 75)

    state_to_number = {
        "red": 0,
        "yellow": 1,
        "green": 2,
        "unknown": 3
    }

    # 默认填充 unknown
    matrix = np.full(
        (len(signals), total_frames),
        3,
        dtype=int
    )

    for i, signal in enumerate(signals):

        for j, state in enumerate(
            signal["basic_states"]
        ):

            matrix[i, j] = state_to_number.get(
                state,
                3
            )

    cmap = ListedColormap([
        STATE_COLORS["red"],
        STATE_COLORS["yellow"],
        STATE_COLORS["green"],
        STATE_COLORS["unknown"]
    ])

    fig1, ax1 = plt.subplots(
        figsize=(
            16,
            max(4, len(signals) * 0.65)
        )
    )

    ax1.imshow(
        matrix,
        aspect="auto",
        interpolation="nearest",
        cmap=cmap,
        vmin=-0.5,
        vmax=3.5
    )

    # Y 轴显示交通灯 ID
    y_labels = [
        f"{s['index']} | {s['feature_id']}"
        for s in signals
    ]

    ax1.set_yticks(
        np.arange(len(signals))
    )

    ax1.set_yticklabels(
        y_labels
    )

    # X 轴显示 Frame
    tick_step = max(
        1,
        total_frames // 15
    )

    x_ticks = np.arange(
        0,
        total_frames,
        tick_step
    )

    ax1.set_xticks(x_ticks)

    ax1.set_xticklabels(
        x_ticks,
        rotation=45
    )

    ax1.set_xlabel(
        "Frame Index",
        fontsize=12
    )

    ax1.set_ylabel(
        "Traffic Light",
        fontsize=12
    )

    ax1.set_title(
        "NVIDIA RDS-HQ - Traffic Light State Timeline",
        fontsize=15
    )

    legend_handles = [
        Patch(
            color=STATE_COLORS[state],
            label=state.upper()
        )
        for state in BASIC_STATES
    ]

    ax1.legend(
        handles=legend_handles,
        loc="upper right",
        bbox_to_anchor=(1.0, -0.15),
        ncol=4
    )

    ax1.grid(
        False
    )

    fig1.tight_layout()

    timeline_path = (
        tar_path.parent
        / "traffic_light_status_timeline.png"
    )

    fig1.savefig(
        timeline_path,
        dpi=300,
        bbox_inches="tight"
    )

    print(
        "状态时间轴图片:",
        timeline_path.resolve()
    )


# ============================================================
# 10. 绘制原始状态分布图
# ============================================================

if raw_state_counts:

    print("\n" + "=" * 75)
    print("STEP 8: STATE DISTRIBUTION")
    print("=" * 75)

    sorted_states = raw_state_counts.most_common()

    state_names = [
        item[0]
        for item in sorted_states
    ]

    state_values = [
        item[1]
        for item in sorted_states
    ]

    bar_colors = []

    for state in state_names:

        basic = state_mapping.get(
            state,
            "unknown"
        )

        bar_colors.append(
            STATE_COLORS.get(
                basic,
                STATE_COLORS["unknown"]
            )
        )

    fig2, ax2 = plt.subplots(
        figsize=(
            13,
            max(5, len(state_names) * 0.45)
        )
    )

    ax2.barh(
        state_names,
        state_values,
        color=bar_colors
    )

    ax2.invert_yaxis()

    ax2.set_xlabel(
        "Number of Frame Observations"
    )

    ax2.set_ylabel(
        "Raw Traffic Light State"
    )

    ax2.set_title(
        "Traffic Light Raw State Distribution",
        fontsize=15
    )

    ax2.grid(
        axis="x",
        alpha=0.3
    )

    fig2.tight_layout()

    distribution_path = (
        tar_path.parent
        / "traffic_light_status_distribution.png"
    )

    fig2.savefig(
        distribution_path,
        dpi=300,
        bbox_inches="tight"
    )

    print(
        "状态统计图片:",
        distribution_path.resolve()
    )

    print("\n全部原始状态统计:")

    for state, count in sorted_states:

        print(
            f"{state:<35}: {count}"
        )


# ============================================================
# 11. 读取之前的 3D Traffic Lights 几何数据
# ============================================================

print("\n" + "=" * 75)
print("STEP 9: LOAD TRAFFIC LIGHT GEOMETRY")
print("=" * 75)

traffic_light_geometry = []

if geometry_tar_path.exists():

    geometry_json = read_json_from_tar(
        geometry_tar_path,
        ".traffic_lights.json"
    )

    geometry_labels = geometry_json.get(
        "labels",
        []
    )

    print(
        "\n几何标注数量:",
        len(geometry_labels)
    )

    for i, label in enumerate(geometry_labels):

        try:

            shape3d = (
                label["labelData"]["shape3d"]
            )

            vertices = np.asarray(
                shape3d["cuboid3d"]["vertices"],
                dtype=float
            )

            attributes = shape3d.get(
                "attributes",
                []
            )

            feature_id = None

            for attr in attributes:

                if (
                    isinstance(attr, dict)
                    and attr.get("name") == "feature_id"
                ):

                    feature_id = attr.get("text")
                    break

        except (KeyError, TypeError, ValueError) as e:

            print(
                f"Geometry {i}: 读取失败: {e}"
            )

            continue

        if (
            vertices.shape != (8, 3)
            or not np.isfinite(vertices).all()
        ):

            print(
                f"Geometry {i}: 顶点数据异常"
            )

            continue

        traffic_light_geometry.append({

            "index": str(i),

            "feature_id": feature_id,

            "vertices": vertices

        })

else:

    print(
        "没有找到之前的 3d_traffic_lights TAR。"
    )

    print(
        "将跳过空间 3D 可视化，只生成状态时间轴和统计图。"
    )


# ============================================================
# 12. 根据 Feature ID 检查两个数据层是否对应
# ============================================================

print("\n" + "=" * 75)
print("STEP 10: FEATURE ID MATCHING")
print("=" * 75)

signal_lookup = {
    signal["index"]: signal
    for signal in signals
}

for geometry in traffic_light_geometry:

    index = geometry["index"]

    signal = signal_lookup.get(index)

    if signal is None:

        print(
            f"Geometry {index}: "
            "状态记录缺失"
        )

        continue

    geometry_id = geometry["feature_id"]

    status_id = signal["feature_id"]

    if geometry_id == status_id:

        print(
            f"Index {index}: "
            f"Feature ID MATCH -> {geometry_id}"
        )

    else:

        print(
            f"WARNING: Index {index} "
            f"Feature ID MISMATCH"
        )

        print(
            "Geometry:",
            geometry_id
        )

        print(
            "Status:",
            status_id
        )


# ============================================================
# 13. 绘制指定 Frame 的 3D 交通灯状态
# ============================================================

if traffic_light_geometry:

    print("\n" + "=" * 75)
    print("STEP 11: 3D TRAFFIC LIGHT STATUS")
    print("=" * 75)

    frame_index = SELECTED_FRAME

    if frame_index < 0:
        raise ValueError("SELECTED_FRAME 不能小于 0")

    fig3 = plt.figure(
        figsize=(14, 11)
    )

    ax3 = fig3.add_subplot(
        111,
        projection="3d"
    )

    # Cuboid 的 12 条棱
    EDGES = [

        (0, 1), (1, 2),
        (2, 3), (3, 0),

        (4, 5), (5, 6),
        (6, 7), (7, 4),

        (0, 4), (1, 5),
        (2, 6), (3, 7)

    ]

    all_points = []

    for geometry in traffic_light_geometry:

        index = geometry["index"]

        feature_id = geometry["feature_id"]

        vertices = geometry["vertices"]

        all_points.append(vertices)

        signal = signal_lookup.get(index)

        if signal is None:

            raw_state = "unknown"

            basic_state = "unknown"

        elif frame_index >= signal["frame_count"]:

            raw_state = "unknown"

            basic_state = "unknown"

        else:

            raw_state = signal["raw_states"][frame_index]

            basic_state = signal["basic_states"][frame_index]

        color = STATE_COLORS.get(
            basic_state,
            STATE_COLORS["unknown"]
        )

        # --------------------------------------
        # 绘制交通灯外壳：灰色线框
        # --------------------------------------

        for a, b in EDGES:

            ax3.plot(
                [
                    vertices[a, 0],
                    vertices[b, 0]
                ],
                [
                    vertices[a, 1],
                    vertices[b, 1]
                ],
                [
                    vertices[a, 2],
                    vertices[b, 2]
                ],
                color="gray",
                linewidth=1.8
            )

        # --------------------------------------
        # 计算正面中心位置
        # 官方正面顶点：[2, 3, 7, 6]
        # --------------------------------------

        front_center = vertices[
            [2, 3, 7, 6]
        ].mean(axis=0)

        # 注意：这是状态示意标记，
        # 不是原始数据中的真实灯泡位置。

        ax3.scatter(
            front_center[0],
            front_center[1],
            front_center[2],
            color=color,
            s=120,
            edgecolors="black",
            depthshade=False
        )

        ax3.text(
            front_center[0],
            front_center[1],
            front_center[2],
            f"  {feature_id}\n  {raw_state}",
            fontsize=8,
            color=color
        )

        print(
            f"Traffic Light {index}: "
            f"ID={feature_id}, "
            f"Frame={frame_index}, "
            f"State={raw_state}"
        )

    # --------------------------------------
    # 设置 XYZ 坐标范围
    # --------------------------------------

    all_points = np.vstack(all_points)

    min_xyz = all_points.min(axis=0)

    max_xyz = all_points.max(axis=0)

    ranges = max_xyz - min_xyz

    plot_ranges = np.where(
        ranges > 0,
        ranges,
        1.0
    )

    padding = np.maximum(
        plot_ranges * 0.15,
        0.2
    )

    ax3.set_xlim(
        min_xyz[0] - padding[0],
        max_xyz[0] + padding[0]
    )

    ax3.set_ylim(
        min_xyz[1] - padding[1],
        max_xyz[1] + padding[1]
    )

    ax3.set_zlim(
        min_xyz[2] - padding[2],
        max_xyz[2] + padding[2]
    )

    ax3.set_box_aspect(
        plot_ranges
    )

    ax3.set_xlabel("X (m)")

    ax3.set_ylabel("Y (m)")

    ax3.set_zlabel("Z (m)")

    ax3.set_title(
        f"Traffic Light 3D Status - Frame {frame_index}",
        fontsize=15
    )

    ax3.view_init(
        elev=25,
        azim=-60
    )

    ax3.grid(True)

    legend_handles = [

        Patch(
            color=STATE_COLORS["red"],
            label="RED"
        ),

        Patch(
            color=STATE_COLORS["yellow"],
            label="YELLOW"
        ),

        Patch(
            color=STATE_COLORS["green"],
            label="GREEN"
        ),

        Patch(
            color=STATE_COLORS["unknown"],
            label="UNKNOWN / STATELESS"
        )

    ]

    ax3.legend(
        handles=legend_handles,
        loc="upper left"
    )

    fig3.tight_layout()

    spatial_path = (
        tar_path.parent
        / f"traffic_light_3d_frame_{frame_index:06d}.png"
    )

    fig3.savefig(
        spatial_path,
        dpi=300,
        bbox_inches="tight"
    )

    print(
        "\n3D 状态图片:",
        spatial_path.resolve()
    )


# ============================================================
# 14. 最终分析结果
# ============================================================

print("\n" + "=" * 75)
print("TRAFFIC LIGHT STATUS ANALYSIS COMPLETED")
print("=" * 75)

print("交通灯状态记录数量:", len(signals))

print("总 Frame 数:", total_frames)

print("\n原始状态统计:")

for state, count in raw_state_counts.items():

    print(
        f"{state:<35}: {count}"
    )

print("\n基础颜色统计:")

for state, count in basic_state_counts.items():

    print(
        f"{state:<15}: {count}"
    )

print("\n生成的图片保存在:")

print(tar_path.parent)

# 显示所有绘图窗口
plt.show()
