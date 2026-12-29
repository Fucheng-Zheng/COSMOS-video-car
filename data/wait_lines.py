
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
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_wait_lines\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

if not tar_path.exists():
    raise FileNotFoundError(
        f"TAR 文件不存在: {tar_path}"
    )


# ============================================================
# 2. 自动识别并读取 TAR 内部 JSON
# ============================================================

print("\n" + "=" * 75)
print("STEP 1: READ TAR FILE")
print("=" * 75)

with tarfile.open(tar_path, "r:*") as tar:

    all_members = [
        m for m in tar.getmembers()
        if m.isfile()
    ]

    print("\nTAR 内部全部文件:")

    for m in all_members:
        print(
            f"{m.name} ({m.size} bytes)"
        )

    json_members = [
        m for m in all_members
        if m.name.lower().endswith(".json")
    ]

    # 优先匹配 wait_lines.json
    candidates = [
        m for m in json_members
        if m.name.lower().endswith("wait_lines.json")
    ]

    # 如果没有精确匹配，使用包含 wait_lines 的文件名
    if not candidates:

        candidates = [
            m for m in json_members
            if "wait_lines" in m.name.lower()
        ]

    # 只有一个 JSON 时允许自动回退
    if len(candidates) == 0 and len(json_members) == 1:
        candidates = json_members

    if len(candidates) != 1:

        print("\nJSON 候选文件:")

        for m in candidates:
            print(m.name)

        raise ValueError(
            f"无法唯一确定目标 JSON，"
            f"候选数量: {len(candidates)}"
        )

    target_member = candidates[0]

    print("\n成功匹配 JSON:")
    print(target_member.name)

    print(
        "文件大小:",
        target_member.size,
        "bytes"
    )

    file_obj = tar.extractfile(target_member)

    if file_obj is None:
        raise ValueError("无法读取 TAR 内部 JSON")

    json_data = json.loads(
        file_obj.read().decode("utf-8-sig")
    )

print("\nJSON 加载成功！")


# ============================================================
# 3. 查看 JSON 数据结构
# ============================================================

print("\n" + "=" * 75)
print("STEP 2: JSON STRUCTURE")
print("=" * 75)

print("顶层 Keys:", list(json_data.keys()))

if "labels" not in json_data:
    raise KeyError("JSON 中不存在 labels 字段")

labels = json_data["labels"]

if not isinstance(labels, list):
    raise TypeError("labels 必须是列表")

print("Wait Line 总标注数量:", len(labels))


# ============================================================
# 4. 查看第一个 Wait Line 的完整 JSON
# ============================================================

if labels:

    print("\n" + "=" * 75)
    print("STEP 3: FIRST WAIT LINE")
    print("=" * 75)

    print(
        json.dumps(
            labels[0],
            ensure_ascii=False,
            indent=2
        )[:15000]
    )

    label_data = labels[0].get(
        "labelData", {}
    )

    shape3d = label_data.get(
        "shape3d", {}
    )

    print("\nLabel Keys:", list(labels[0].keys()))

    print(
        "LabelData Keys:",
        list(label_data.keys())
    )

    print(
        "Shape3D Keys:",
        list(shape3d.keys())
    )

    if "polyline3d" in shape3d:

        print(
            "Polyline3D Keys:",
            list(shape3d["polyline3d"].keys())
        )

    print("\nAttributes:")

    print(
        json.dumps(
            shape3d.get("attributes", []),
            ensure_ascii=False,
            indent=2
        )
    )


# ============================================================
# 5. 提取 is_implicit 属性
# ============================================================

def get_is_implicit(label):

    label_data = label.get(
        "labelData", {}
    )

    shape3d = label_data.get(
        "shape3d", {}
    )

    # 优先检查官方规定的位置
    attribute_locations = [

        shape3d.get("attributes", []),

        label_data.get("attributes", []),

        label.get("attributes", [])

    ]

    for attributes in attribute_locations:

        if not isinstance(attributes, list):
            continue

        for attr in attributes:

            if not isinstance(attr, dict):
                continue

            if attr.get("name") != "is_implicit":
                continue

            flag = attr.get("flag")

            if isinstance(flag, bool):
                return flag

            print(
                "WARNING: is_implicit 的 flag 不是 bool:",
                flag
            )

            return False

    # 官方格式规定：缺失时按显式停止线处理
    return False


# ============================================================
# 6. 提取全部 3D Wait Lines
# ============================================================

print("\n" + "=" * 75)
print("STEP 4: EXTRACT WAIT LINE GEOMETRY")
print("=" * 75)

wait_lines = []

for i, label in enumerate(labels):

    try:

        shape3d = label["labelData"]["shape3d"]

        vertices = np.asarray(
            shape3d["polyline3d"]["vertices"],
            dtype=float
        )

        is_implicit = get_is_implicit(label)

    except (KeyError, TypeError, ValueError) as e:

        print(
            f"Wait Line {i+1}: 读取失败: {e}"
        )

        continue

    # 检查顶点数据
    if (
        vertices.ndim != 2
        or vertices.shape[1] != 3
        or len(vertices) < 2
        or not np.isfinite(vertices).all()
    ):

        print(
            f"Wait Line {i+1}: "
            f"顶点数据无效，Shape={vertices.shape}"
        )

        continue

    wait_lines.append({

        "id": i + 1,

        "is_implicit": is_implicit,

        "vertices": vertices

    })


print("\n有效 Wait Line 数量:", len(wait_lines))

if not wait_lines:

    print(
        "当前文件没有有效等待线，"
        "可能是空标注数据。"
    )

    print("\n分析结束。")

    raise SystemExit


# ============================================================
# 7. 统计显式和隐式等待线
# ============================================================

print("\n" + "=" * 75)
print("STEP 5: WAIT LINE TYPE STATISTICS")
print("=" * 75)

type_counts = Counter(
    line["is_implicit"]
    for line in wait_lines
)

print(
    "Explicit Wait Lines:",
    type_counts.get(False, 0)
)

print(
    "Implicit Wait Lines:",
    type_counts.get(True, 0)
)

print(
    "Total Wait Lines:",
    len(wait_lines)
)


# ============================================================
# 8. 计算每条等待线的几何参数
# ============================================================

print("\n" + "=" * 75)
print("STEP 6: GEOMETRY ANALYSIS")
print("=" * 75)

all_points = []

for line in wait_lines:

    line_id = line["id"]

    is_implicit = line["is_implicit"]

    vertices = line["vertices"]

    all_points.append(vertices)

    # ------------------------------------------
    # 8.1 XYZ 坐标范围
    # ------------------------------------------

    min_xyz = vertices.min(axis=0)

    max_xyz = vertices.max(axis=0)

    # ------------------------------------------
    # 8.2 顶点平均位置
    # ------------------------------------------

    center = vertices.mean(axis=0)

    # ------------------------------------------
    # 8.3 计算相邻顶点之间的距离
    # ------------------------------------------

    edges = np.diff(
        vertices,
        axis=0
    )

    segment_lengths = np.linalg.norm(
        edges,
        axis=1
    )

    # ------------------------------------------
    # 8.4 计算三维折线总长度
    # ------------------------------------------

    total_length = segment_lengths.sum()

    # ------------------------------------------
    # 8.5 判断类型
    # ------------------------------------------

    line_type = (
        "IMPLICIT / 虚拟推断停止线"
        if is_implicit
        else "EXPLICIT / 实际标线"
    )

    # ------------------------------------------
    # 8.6 输出分析结果
    # ------------------------------------------

    print("\n" + "=" * 70)

    print(f"WAIT LINE {line_id}")

    print("=" * 70)

    print("类型:", line_type)

    print("is_implicit:", is_implicit)

    print("顶点数量:", len(vertices))

    print("\n中心位置 XYZ:")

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
        f"\n三维折线总长度: {total_length:.3f} m"
    )

    print("\n起点坐标:")

    print(vertices[0].round(3))

    print("\n终点坐标:")

    print(vertices[-1].round(3))

    print("\n各线段长度:")

    for j, length in enumerate(segment_lengths):

        print(
            f"Segment {j}: {length:.3f} m"
        )

    print("\n全部顶点坐标:")

    for j, point in enumerate(vertices):

        print(
            f"Vertex {j}: "
            f"X={point[0]:.3f}, "
            f"Y={point[1]:.3f}, "
            f"Z={point[2]:.3f}"
        )

    print("\n完整顶点矩阵:")

    print(vertices)


# ============================================================
# 9. 准备绘图数据
# ============================================================

print("\n" + "=" * 75)
print("STEP 7: CREATE 3D VISUALIZATION")
print("=" * 75)

all_points = np.vstack(all_points)

# 显式停止线：蓝色
# 隐式停止线：橙色

TYPE_COLORS = {

    False: "#1565C0",

    True: "#F57C00"

}

TYPE_STYLES = {

    False: "-",

    True: "--"

}


# ============================================================
# 10. 创建 3D + XY 俯视图
# ============================================================

plt.rcParams["font.sans-serif"] = [

    "Microsoft YaHei",

    "SimHei",

    "DejaVu Sans"

]

plt.rcParams["axes.unicode_minus"] = False

fig = plt.figure(
    figsize=(18, 9)
)

# 左边：3D 图
ax3d = fig.add_subplot(
    121,
    projection="3d"
)

# 右边：XY 俯视图
ax2d = fig.add_subplot(
    122
)


# ============================================================
# 11. 绘制所有 Wait Lines
# ============================================================

for line in wait_lines:

    line_id = line["id"]

    is_implicit = line["is_implicit"]

    vertices = line["vertices"]

    color = TYPE_COLORS[is_implicit]

    linestyle = TYPE_STYLES[is_implicit]

    line_type = (
        "Implicit"
        if is_implicit
        else "Explicit"
    )

    # ------------------------------------------
    # 11.1 绘制 3D 折线
    # ------------------------------------------

    ax3d.plot(

        vertices[:, 0],

        vertices[:, 1],

        vertices[:, 2],

        color=color,

        linestyle=linestyle,

        linewidth=2.5,

        marker="o",

        markersize=4

    )

    # ------------------------------------------
    # 11.2 绘制起点
    # ------------------------------------------

    ax3d.scatter(

        vertices[0, 0],

        vertices[0, 1],

        vertices[0, 2],

        color=color,

        marker="^",

        s=55,

        depthshade=False

    )

    # ------------------------------------------
    # 11.3 绘制终点
    # ------------------------------------------

    ax3d.scatter(

        vertices[-1, 0],

        vertices[-1, 1],

        vertices[-1, 2],

        color=color,

        marker="s",

        s=45,

        depthshade=False

    )

    # ------------------------------------------
    # 11.4 标注编号
    # ------------------------------------------

    center = vertices.mean(axis=0)

    ax3d.text(

        center[0],

        center[1],

        center[2],

        f"WL{line_id}",

        fontsize=9,

        color=color

    )

    # ------------------------------------------
    # 11.5 绘制 XY 俯视图
    # ------------------------------------------

    ax2d.plot(

        vertices[:, 0],

        vertices[:, 1],

        color=color,

        linestyle=linestyle,

        linewidth=2.5,

        marker="o",

        markersize=4

    )

    # 起点
    ax2d.scatter(

        vertices[0, 0],

        vertices[0, 1],

        color=color,

        marker="^",

        s=55

    )

    # 终点
    ax2d.scatter(

        vertices[-1, 0],

        vertices[-1, 1],

        color=color,

        marker="s",

        s=45

    )

    ax2d.annotate(

        f"WL{line_id}",

        (center[0], center[1]),

        fontsize=8,

        color=color

    )


# ============================================================
# 12. 设置 3D 坐标范围
# ============================================================

min_xyz = all_points.min(axis=0)

max_xyz = all_points.max(axis=0)

ranges = max_xyz - min_xyz

padding = np.maximum(
    ranges * 0.08,
    0.2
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

# 保持 XYZ 物理比例
ax3d.set_box_aspect(
    np.maximum(ranges, 0.01)
)


# ============================================================
# 13. 设置 3D 图样式
# ============================================================

ax3d.set_xlabel(
    "X (m)",
    fontsize=11
)

ax3d.set_ylabel(
    "Y (m)",
    fontsize=11
)

ax3d.set_zlabel(
    "Z (m)",
    fontsize=11
)

ax3d.set_title(
    "3D Wait Lines",
    fontsize=15,
    pad=15
)

ax3d.view_init(
    elev=30,
    azim=-60
)

ax3d.set_proj_type("ortho")

ax3d.grid(True)


# ============================================================
# 14. 设置 XY 俯视图
# ============================================================

ax2d.set_xlabel(
    "X (m)",
    fontsize=11
)

ax2d.set_ylabel(
    "Y (m)",
    fontsize=11
)

ax2d.set_title(
    "Wait Lines - Top View (XY)",
    fontsize=15
)

ax2d.set_aspect(
    "equal",
    adjustable="box"
)

ax2d.set_xlim(
    min_xyz[0] - padding[0],
    max_xyz[0] + padding[0]
)

ax2d.set_ylim(
    min_xyz[1] - padding[1],
    max_xyz[1] + padding[1]
)

ax2d.grid(
    True,
    alpha=0.3
)


# ============================================================
# 15. 添加图例
# ============================================================

legend_handles = [

    Line2D(

        [0],

        [0],

        color=TYPE_COLORS[False],

        linestyle="-",

        linewidth=2.5,

        label="Explicit Wait Line"

    ),

    Line2D(

        [0],

        [0],

        color=TYPE_COLORS[True],

        linestyle="--",

        linewidth=2.5,

        label="Implicit Wait Line"

    ),

    Line2D(

        [0],

        [0],

        color="black",

        marker="^",

        linestyle="None",

        label="Start Point"

    ),

    Line2D(

        [0],

        [0],

        color="black",

        marker="s",

        linestyle="None",

        label="End Point"

    )

]

ax3d.legend(
    handles=legend_handles,
    loc="upper left",
    fontsize=8
)

ax2d.legend(
    handles=legend_handles[:2],
    loc="upper right",
    fontsize=8
)


# ============================================================
# 16. 保存高清图片
# ============================================================

output_path = (

    tar_path.parent
    / "wait_lines_3d.png"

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

print("\n" + "=" * 75)

print("WAIT LINES ANALYSIS COMPLETED")

print("=" * 75)

print("原始 Label 数量:", len(labels))

print("有效 Wait Line 数量:", len(wait_lines))

print(
    "Explicit:",
    type_counts.get(False, 0)
)

print(
    "Implicit:",
    type_counts.get(True, 0)
)

print("\n生成图片:", output_path.name)

print("\n分析完成！")


# ============================================================
# 18. 显示交互式图像
# ============================================================

plt.show()
