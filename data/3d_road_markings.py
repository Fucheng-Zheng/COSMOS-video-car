
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import Counter
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# ============================================================
# 1. 配置 TAR 文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_road_markings\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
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
        and m.name.endswith(".road_markings.json")
    ]

    if len(json_members) != 1:
        raise ValueError(
            f"预期找到一个 road_markings.json，"
            f"实际找到 {len(json_members)} 个"
        )

    target_member = json_members[0]

    print("内部 JSON 文件:", target_member.name)
    print("文件大小:", target_member.size, "bytes")

    file_obj = tar.extractfile(target_member)

    if file_obj is None:
        raise ValueError("无法读取 JSON")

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

print("Road Marking 总标注数量:", len(labels))


# ============================================================
# 4. 查看第一个标注的完整 JSON
# ============================================================

if labels:

    print("\n" + "=" * 70)
    print("STEP 3: FIRST ROAD MARKING")
    print("=" * 70)

    print(
        json.dumps(
            labels[0],
            ensure_ascii=False,
            indent=2
        )[:12000]
    )

    label_data = labels[0].get("labelData", {})
    shape3d = label_data.get("shape3d", {})

    print("\nLabel Keys:", list(labels[0].keys()))
    print("LabelData Keys:", list(label_data.keys()))
    print("Shape3D Keys:", list(shape3d.keys()))

    if "surface" in shape3d:
        print(
            "Surface Keys:",
            list(shape3d["surface"].keys())
        )

    print(
        "Attributes:",
        json.dumps(
            shape3d.get("attributes", []),
            ensure_ascii=False,
            indent=2
        )
    )


# ============================================================
# 5. 提取 road_marking_class
# ============================================================

def get_road_marking_class(shape3d):

    attributes = shape3d.get("attributes", [])

    if not isinstance(attributes, list):
        return "UNKNOWN"

    for attr in attributes:

        if not isinstance(attr, dict):
            continue

        if attr.get("name") != "road_marking_class":
            continue

        # 格式一：text
        if isinstance(attr.get("text"), str):
            return attr["text"]

        # 格式二：enum
        if isinstance(attr.get("enum"), str):
            return attr["enum"]

        # 格式三：enumsList
        enums = attr.get("enumsList")

        if isinstance(enums, list) and enums:
            return str(enums[0])

        if isinstance(enums, dict):

            inner = enums.get("enumsList")

            if isinstance(inner, list) and inner:
                return str(inner[0])

    return "UNKNOWN"


# ============================================================
# 6. 道路标记类别中文说明
# ============================================================

CLASS_NAMES = {

    "ROI_POLYGON_DIRECTION_PAINT_FORWARD":
        "直行箭头",

    "ROI_POLYGON_DIRECTION_PAINT_LEFT":
        "左转箭头",

    "ROI_POLYGON_DIRECTION_PAINT_RIGHT":
        "右转箭头",

    "ROI_POLYGON_DIRECTION_PAINT_LEFT_FORWARD":
        "直行或左转",

    "ROI_POLYGON_DIRECTION_PAINT_RIGHT_FORWARD":
        "直行或右转",

    "ROI_POLYGON_DIRECTION_PAINT_MERGE_LEFT":
        "向左汇入",

    "ROI_POLYGON_DIRECTION_PAINT_MERGE_RIGHT":
        "向右汇入",

    "ROI_POLYGON_ROAD_MARKING_STOP":
        "STOP停车标记",

    "ROI_POLYGON_KEEP_CLEAR":
        "禁止占用区域",

    "ROI_POLYGON_TEXT_PAINT":
        "道路文字标记",

    "ROI_POLYGON_ROADNET_MASK":
        "道路辅助掩膜"
}


# ============================================================
# 7. 提取全部 3D Polygon
# ============================================================

print("\n" + "=" * 70)
print("STEP 4: EXTRACT ROAD MARKINGS")
print("=" * 70)

markings = []

for i, label in enumerate(labels):

    try:

        label_data = label["labelData"]

        shape3d = label_data["shape3d"]

        vertices = np.asarray(
            shape3d["surface"]["vertices"],
            dtype=float
        )

        marking_class = get_road_marking_class(
            shape3d
        )

    except (KeyError, TypeError, ValueError) as e:

        print(f"Marking {i+1}: 数据读取失败: {e}")
        continue

    # 检查数据合法性
    if (
        vertices.ndim != 2
        or vertices.shape[1] != 3
        or len(vertices) < 3
        or not np.isfinite(vertices).all()
    ):

        print(f"Marking {i+1}: 顶点数据无效，跳过")
        continue

    markings.append({

        "id": i + 1,

        "class": marking_class,

        "vertices": vertices

    })


if not markings:

    raise ValueError(
        "没有找到有效的 Road Marking Polygon"
    )

print("有效标注数量:", len(markings))


# ============================================================
# 8. 统计不同类型的道路标记
# ============================================================

print("\n" + "=" * 70)
print("STEP 5: ROAD MARKING CLASS STATISTICS")
print("=" * 70)

class_counts = Counter(
    item["class"]
    for item in markings
)

for marking_class, count in class_counts.items():

    chinese_name = CLASS_NAMES.get(
        marking_class,
        "其他类型"
    )

    print(
        f"{marking_class:<55} "
        f"{chinese_name:<15} "
        f"{count}"
    )


# ============================================================
# 9. 计算每个标记的几何参数
# ============================================================

print("\n" + "=" * 70)
print("STEP 6: GEOMETRY ANALYSIS")
print("=" * 70)

all_points = []

for marking in markings:

    marking_id = marking["id"]

    marking_class = marking["class"]

    vertices = marking["vertices"]

    all_points.append(vertices)

    # XYZ 范围
    min_xyz = vertices.min(axis=0)

    max_xyz = vertices.max(axis=0)

    # 顶点平均位置
    center = vertices.mean(axis=0)

    # XY 平面投影面积
    x = vertices[:, 0]

    y = vertices[:, 1]

    area_xy = 0.5 * abs(
        np.dot(x, np.roll(y, -1))
        - np.dot(y, np.roll(x, -1))
    )

    # 三维多边形周长
    edges = np.roll(vertices, -1, axis=0) - vertices

    edge_lengths = np.linalg.norm(
        edges,
        axis=1
    )

    perimeter = edge_lengths.sum()

    print("\n" + "=" * 70)

    print(f"ROAD MARKING {marking_id}")

    print("=" * 70)

    print("类别:", marking_class)

    print(
        "中文类别:",
        CLASS_NAMES.get(marking_class, "其他类型")
    )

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

    print(
        f"\nXY 投影面积: {area_xy:.3f} m²"
    )

    print(
        f"多边形周长: {perimeter:.3f} m"
    )

    print("\n顶点坐标:")

    for j, point in enumerate(vertices):

        print(
            f"Vertex {j}: "
            f"X={point[0]:.3f}, "
            f"Y={point[1]:.3f}, "
            f"Z={point[2]:.3f}"
        )


# ============================================================
# 10. 创建 3D Figure
# ============================================================

print("\n" + "=" * 70)
print("STEP 7: CREATE 3D VISUALIZATION")
print("=" * 70)

fig = plt.figure(figsize=(16, 12))

ax = fig.add_subplot(
    111,
    projection="3d"
)


# ============================================================
# 11. 根据类别分配颜色
# ============================================================

class_colors = {

    "ROI_POLYGON_DIRECTION_PAINT_FORWARD":
        "#FFD700",

    "ROI_POLYGON_DIRECTION_PAINT_LEFT":
        "#1E90FF",

    "ROI_POLYGON_DIRECTION_PAINT_RIGHT":
        "#FF6347",

    "ROI_POLYGON_DIRECTION_PAINT_LEFT_FORWARD":
        "#9370DB",

    "ROI_POLYGON_DIRECTION_PAINT_RIGHT_FORWARD":
        "#00CED1",

    "ROI_POLYGON_DIRECTION_PAINT_MERGE_LEFT":
        "#32CD32",

    "ROI_POLYGON_DIRECTION_PAINT_MERGE_RIGHT":
        "#FF8C00",

    "ROI_POLYGON_ROAD_MARKING_STOP":
        "#DC143C",

    "ROI_POLYGON_KEEP_CLEAR":
        "#00A86B",

    "ROI_POLYGON_TEXT_PAINT":
        "#708090",

    "ROI_POLYGON_ROADNET_MASK":
        "#AAAAAA",

    "UNKNOWN":
        "#FF00FF"
}


# 为未知类别自动分配颜色
unknown_classes = [
    c for c in class_counts
    if c not in class_colors
]

extra_colors = plt.cm.tab20(
    np.linspace(
        0,
        1,
        max(len(unknown_classes), 1)
    )
)

for i, cls in enumerate(unknown_classes):

    class_colors[cls] = extra_colors[i]


# ============================================================
# 12. 绘制全部道路标记 Polygon
# ============================================================

all_points = np.vstack(all_points)

for marking in markings:

    marking_id = marking["id"]

    marking_class = marking["class"]

    vertices = marking["vertices"]

    color = class_colors[marking_class]

    is_mask = (
        marking_class == "ROI_POLYGON_ROADNET_MASK"
    )

    # ------------------------------------------
    # 12.1 绘制多边形表面
    # ------------------------------------------

    polygon = Poly3DCollection(
        [vertices],
        facecolors=[color],
        edgecolors=color,
        linewidths=1.5,
        alpha=0.10 if is_mask else 0.50
    )

    ax.add_collection3d(polygon)

    # ------------------------------------------
    # 12.2 绘制多边形闭合边界
    # ------------------------------------------

    closed_vertices = np.vstack([
        vertices,
        vertices[0]
    ])

    ax.plot(
        closed_vertices[:, 0],
        closed_vertices[:, 1],
        closed_vertices[:, 2],
        color=color,
        linewidth=2.0,
        linestyle="--" if is_mask else "-"
    )

    # ------------------------------------------
    # 12.3 绘制所有顶点
    # ------------------------------------------

    ax.scatter(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color=color,
        s=18,
        depthshade=False
    )

    # ------------------------------------------
    # 12.4 标记编号
    # ------------------------------------------

    center = vertices.mean(axis=0)

    ax.text(
        center[0],
        center[1],
        center[2],
        f"M{marking_id}",
        fontsize=8,
        color="black"
    )


# ============================================================
# 13. 设置 XYZ 坐标范围
# ============================================================

min_xyz = all_points.min(axis=0)

max_xyz = all_points.max(axis=0)

ranges = max_xyz - min_xyz

plot_ranges = np.where(
    ranges > 0,
    ranges,
    1.0
)

padding = np.maximum(
    plot_ranges * 0.08,
    0.2
)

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

# XYZ 真实比例
ax.set_box_aspect(plot_ranges)


# ============================================================
# 14. 设置图像样式
# ============================================================

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "DejaVu Sans"
]

plt.rcParams["axes.unicode_minus"] = False

ax.set_xlabel(
    "X (m)",
    fontsize=12,
    labelpad=10
)

ax.set_ylabel(
    "Y (m)",
    fontsize=12,
    labelpad=10
)

ax.set_zlabel(
    "Z (m)",
    fontsize=12,
    labelpad=10
)

ax.set_title(
    "NVIDIA RDS-HQ - 3D Road Markings",
    fontsize=16,
    pad=20
)

ax.view_init(
    elev=30,
    azim=-60
)

ax.set_proj_type("ortho")

ax.grid(True)


# ============================================================
# 15. 创建类别图例
# ============================================================

legend_handles = []

for marking_class, count in class_counts.items():

    color = class_colors[marking_class]

    chinese_name = CLASS_NAMES.get(
        marking_class,
        "其他类型"
    )

    legend_handles.append(
        Patch(
            facecolor=color,
            edgecolor=color,
            alpha=0.7,
            label=f"{chinese_name} ({count})"
        )
    )

ax.legend(
    handles=legend_handles,
    loc="upper left",
    fontsize=9
)


# ============================================================
# 16. 保存 3D 图片
# ============================================================

output_path = (
    tar_path.parent / "road_markings_3d.png"
)

plt.tight_layout()

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

print("\n图片保存位置:")

print(output_path.resolve())


# ============================================================
# 17. 最终统计
# ============================================================

print("\n" + "=" * 70)

print("ROAD MARKINGS ANALYSIS COMPLETED")

print("=" * 70)

print("原始 Label 数量:", len(labels))

print("有效 Polygon 数量:", len(markings))

print("\n类别统计:")

for marking_class, count in class_counts.items():

    print(f"{marking_class}: {count}")

print("\n生成图片:", output_path.name)


# ============================================================
# 18. 显示交互式 3D 图
# ============================================================

plt.show()
