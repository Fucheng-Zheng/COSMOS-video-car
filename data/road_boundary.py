
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import Counter
from matplotlib.lines import Line2D


# ============================================================
# 1. 配置 TAR 文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_road_boundaries\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

if not tar_path.exists():
    raise FileNotFoundError(f"TAR 文件不存在: {tar_path}")


# ============================================================
# 2. 读取 TAR 内部 JSON
# ============================================================

print("\n" + "=" * 70)
print("STEP 1: READ TAR FILE")
print("=" * 70)

with tarfile.open(tar_path, "r:*") as tar:

    json_members = [
        m for m in tar.getmembers()
        if m.isfile()
        and m.name.endswith(".road_boundaries.json")
    ]

    if len(json_members) != 1:
        raise ValueError(
            f"预期找到一个 road_boundaries.json，"
            f"实际找到 {len(json_members)} 个"
        )

    target_member = json_members[0]

    print("内部 JSON 文件:", target_member.name)
    print("文件大小:", target_member.size, "bytes")

    file_obj = tar.extractfile(target_member)

    if file_obj is None:
        raise ValueError("无法读取 TAR 内部 JSON")

    json_data = json.loads(
        file_obj.read().decode("utf-8-sig")
    )

print("JSON 加载成功！")


# ============================================================
# 3. 查看 JSON 数据结构
# ============================================================

print("\n" + "=" * 70)
print("STEP 2: JSON STRUCTURE")
print("=" * 70)

print("顶层 Keys:", list(json_data.keys()))

if "labels" not in json_data:
    raise KeyError("JSON 中不存在 labels 字段")

labels = json_data["labels"]

print("Road Boundary 标注数量:", len(labels))


# ============================================================
# 4. 打印第一个标注的完整 JSON
# ============================================================

if labels:

    print("\n" + "=" * 70)
    print("STEP 3: FIRST ROAD BOUNDARY")
    print("=" * 70)

    print(
        json.dumps(
            labels[0],
            ensure_ascii=False,
            indent=2
        )[:10000]
    )

    label_data = labels[0].get("labelData", {})
    shape3d = label_data.get("shape3d", {})

    print("\nLabel Keys:", list(labels[0].keys()))
    print("LabelData Keys:", list(label_data.keys()))
    print("Shape3D Keys:", list(shape3d.keys()))

    if "polyline3d" in shape3d:
        print(
            "Polyline3D Keys:",
            list(shape3d["polyline3d"].keys())
        )


# ============================================================
# 5. 提取 boundary_type 属性
# ============================================================

def get_boundary_type(shape3d):

    attributes = shape3d.get("attributes", [])

    if not isinstance(attributes, list):
        return "unknown"

    for attr in attributes:

        if (
            isinstance(attr, dict)
            and attr.get("name") == "boundary_type"
        ):

            return str(
                attr.get("text", "unknown")
            ).lower()

    return "unknown"


# ============================================================
# 6. 提取全部道路边界的 3D 顶点
# ============================================================

print("\n" + "=" * 70)
print("STEP 4: EXTRACT ROAD BOUNDARIES")
print("=" * 70)

boundaries = []

for i, label in enumerate(labels):

    try:

        shape3d = label["labelData"]["shape3d"]

        vertices = np.asarray(
            shape3d["polyline3d"]["vertices"],
            dtype=float
        )

        boundary_type = get_boundary_type(shape3d)

    except (KeyError, TypeError, ValueError) as e:

        print(f"Boundary {i+1}: 数据读取失败: {e}")
        continue

    # 检查顶点是否合法
    if (
        vertices.ndim != 2
        or vertices.shape[1] != 3
        or len(vertices) < 2
        or not np.isfinite(vertices).all()
    ):

        print(f"Boundary {i+1}: 顶点数据无效，跳过")
        continue

    boundaries.append({
        "id": i + 1,
        "type": boundary_type,
        "vertices": vertices
    })

print("有效道路边界数量:", len(boundaries))

if not boundaries:
    raise ValueError(
        "没有有效的道路边界数据，请检查 JSON 结构"
    )


# ============================================================
# 7. 统计不同类型的道路边界
# ============================================================

print("\n" + "=" * 70)
print("STEP 5: BOUNDARY TYPE STATISTICS")
print("=" * 70)

type_counts = Counter(
    boundary["type"]
    for boundary in boundaries
)

for boundary_type, count in type_counts.items():

    print(
        f"{boundary_type:<25}: {count}"
    )


# ============================================================
# 8. 计算每条道路边界的几何参数
# ============================================================

print("\n" + "=" * 70)
print("STEP 6: GEOMETRY ANALYSIS")
print("=" * 70)

all_points = []

for boundary in boundaries:

    boundary_id = boundary["id"]
    boundary_type = boundary["type"]
    vertices = boundary["vertices"]

    all_points.append(vertices)

    # XYZ 范围
    min_xyz = vertices.min(axis=0)
    max_xyz = vertices.max(axis=0)

    # 顶点平均位置
    center = vertices.mean(axis=0)

    # 相邻顶点之间的三维距离
    segments = np.diff(vertices, axis=0)

    segment_lengths = np.linalg.norm(
        segments,
        axis=1
    )

    # 折线总长度
    total_length = segment_lengths.sum()

    print("\n" + "=" * 65)
    print(f"ROAD BOUNDARY {boundary_id}")
    print("=" * 65)

    print("边界类型:", boundary_type)
    print("顶点数量:", len(vertices))

    print("\n中心位置:")
    print(center.round(3))

    print("\nXYZ 坐标范围:")

    print(
        f"X: {min_xyz[0]:.3f} ~ {max_xyz[0]:.3f} m"
    )

    print(
        f"Y: {min_xyz[1]:.3f} ~ {max_xyz[1]:.3f} m"
    )

    print(
        f"Z: {min_xyz[2]:.3f} ~ {max_xyz[2]:.3f} m"
    )

    print("\n方向跨度:")

    print(
        f"X: {max_xyz[0] - min_xyz[0]:.3f} m"
    )

    print(
        f"Y: {max_xyz[1] - min_xyz[1]:.3f} m"
    )

    print(
        f"Z: {max_xyz[2] - min_xyz[2]:.3f} m"
    )

    print(
        f"\n折线总长度: {total_length:.3f} m"
    )

    print("\n各段长度:")

    for j, length in enumerate(segment_lengths):

        print(
            f"Segment {j}: {length:.3f} m"
        )

    print("\n3D 顶点坐标:")

    for j, point in enumerate(vertices):

        print(
            f"Vertex {j}: "
            f"X={point[0]:.3f}, "
            f"Y={point[1]:.3f}, "
            f"Z={point[2]:.3f}"
        )


# ============================================================
# 9. 创建 3D Figure
# ============================================================

print("\n" + "=" * 70)
print("STEP 7: 3D VISUALIZATION")
print("=" * 70)

fig = plt.figure(figsize=(15, 11))

ax = fig.add_subplot(
    111,
    projection="3d"
)


# ============================================================
# 10. 按照 boundary_type 分配颜色
# ============================================================

type_colors = {
    "curb": "orange",
    "low_curb": "gold",
    "tall_curb": "red",
    "barrier": "blue",
    "fence": "purple",
    "road_boundary": "green",
    "obstacle_bars": "brown",
    "wall": "black",
    "other_marking": "cyan",
    "other_physical": "gray",
    "unknown": "magenta"
}

# 未知类型也自动分配颜色
extra_types = [
    t for t in type_counts
    if t not in type_colors
]

extra_colors = plt.cm.tab20(
    np.linspace(0, 1, max(len(extra_types), 1))
)

for i, boundary_type in enumerate(extra_types):

    type_colors[boundary_type] = extra_colors[i]


# ============================================================
# 11. 绘制全部道路边界
# ============================================================

all_points = np.vstack(all_points)

for boundary in boundaries:

    boundary_id = boundary["id"]
    boundary_type = boundary["type"]
    vertices = boundary["vertices"]

    color = type_colors[boundary_type]

    # 11.1 绘制 3D 折线
    ax.plot(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color=color,
        linewidth=2.5
    )

    # 11.2 绘制顶点
    ax.scatter(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color=color,
        s=15,
        depthshade=False
    )

    # 11.3 标记第一个顶点
    ax.scatter(
        vertices[0, 0],
        vertices[0, 1],
        vertices[0, 2],
        color="lime",
        marker="o",
        s=45,
        depthshade=False
    )

    # 11.4 标记最后一个顶点
    ax.scatter(
        vertices[-1, 0],
        vertices[-1, 1],
        vertices[-1, 2],
        color="red",
        marker="^",
        s=50,
        depthshade=False
    )

    # 11.5 标记边界编号
    middle = vertices[len(vertices) // 2]

    ax.text(
        middle[0],
        middle[1],
        middle[2],
        f"B{boundary_id}",
        fontsize=8,
        color="black"
    )


# ============================================================
# 12. 设置 XYZ 坐标范围
# ============================================================

min_xyz = all_points.min(axis=0)
max_xyz = all_points.max(axis=0)

ranges = max_xyz - min_xyz

plot_ranges = np.where(
    ranges > 0,
    ranges,
    1.0
)

padding = plot_ranges * 0.08

ax.set_xlim(
    min_xyz[0] - padding[0],
    max_xyz[0] + padding[0]
)

ax.set_ylim(
    min_xyz[1] - padding[1],
    max_xyz[1] + padding[1]
)

ax.set_zlim(
    min_xyz[2] - padding[2],
    max_xyz[2] + padding[2]
)

# XYZ 保持相同的物理比例
ax.set_box_aspect(plot_ranges)


# ============================================================
# 13. 设置图像样式
# ============================================================

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "DejaVu Sans"
]

plt.rcParams["axes.unicode_minus"] = False

ax.set_xlabel("X (m)", fontsize=12, labelpad=10)
ax.set_ylabel("Y (m)", fontsize=12, labelpad=10)
ax.set_zlabel("Z (m)", fontsize=12, labelpad=10)

ax.set_title(
    "NVIDIA RDS-HQ - 3D Road Boundaries",
    fontsize=16,
    pad=20
)

# 初始观察角度
ax.view_init(
    elev=30,
    azim=-60
)

ax.set_proj_type("ortho")

ax.grid(True)


# ============================================================
# 14. 创建类型图例
# ============================================================

legend_handles = []

for boundary_type in type_counts:

    legend_handles.append(
        Line2D(
            [0],
            [0],
            color=type_colors[boundary_type],
            linewidth=3,
            label=f"{boundary_type} ({type_counts[boundary_type]})"
        )
    )

ax.legend(
    handles=legend_handles,
    loc="upper left",
    fontsize=9
)


# ============================================================
# 15. 保存 3D 图像
# ============================================================

output_path = (
    tar_path.parent / "road_boundaries_3d.png"
)

plt.tight_layout()

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

print("\n3D 图片保存位置:")
print(output_path.resolve())


# ============================================================
# 16. 最终统计
# ============================================================

print("\n" + "=" * 70)
print("ROAD BOUNDARIES ANALYSIS COMPLETED")
print("=" * 70)

print("原始标注数量:", len(labels))
print("有效标注数量:", len(boundaries))

print("\n边界类型统计:")

for boundary_type, count in type_counts.items():

    print(f"{boundary_type}: {count}")

print("\n生成文件:", output_path.name)

# 显示可交互的 3D 窗口
plt.show()
