
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from collections import Counter
from matplotlib.colors import to_rgba
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# ============================================================
# 1. 配置 TAR 文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_traffic_signs\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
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

    print("\nTAR 内部文件:")

    for m in all_members:
        print(
            f"{m.name} ({m.size} bytes)"
        )

    json_members = [
        m for m in all_members
        if m.name.lower().endswith(".json")
    ]

    # 自动识别 traffic_signs JSON
    candidates = [
        m for m in json_members
        if "traffic_signs" in m.name.lower()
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

print("Traffic Sign 总标注数量:", len(labels))


# ============================================================
# 4. 查看第一个交通标志的完整 JSON
# ============================================================

if labels:

    print("\n" + "=" * 75)
    print("STEP 3: FIRST TRAFFIC SIGN")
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

    if "cuboid3d" in shape3d:

        print(
            "Cuboid3D Keys:",
            list(shape3d["cuboid3d"].keys())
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
# 5. 提取 sign_class 属性
# ============================================================

def get_sign_class(label):

    label_data = label.get(
        "labelData", {}
    )

    shape3d = label_data.get(
        "shape3d", {}
    )

    # 兼容不同可能的属性存储位置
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

            if attr.get("name") != "sign_class":
                continue

            for field in [
                "text",
                "enum",
                "value"
            ]:

                value = attr.get(field)

                if isinstance(value, str) and value.strip():

                    return value.strip().upper()

    return "UNKNOWN"


# ============================================================
# 6. 交通标志类别中文说明
# ============================================================

SIGN_CLASS_NAMES = {

    "TRAFFIC_SIGN_REGULATORY_R1_STOP":
        "停车标志",

    "TRAFFIC_SIGN_REGULATORY_R1_YIELD":
        "减速让行",

    "TRAFFIC_SIGN_REGULATORY_R5_DO_NOT_ENTER":
        "禁止驶入",

    "TRAFFIC_SIGN_GERMAN_BASICS_NO_ENTER":
        "禁止驶入",

    "TRAFFIC_SIGN_REGULATORY_R2_SPEED_LIMIT":
        "限速标志",

    "TRAFFIC_SIGN_REGULATORY_R6_ONEWAY_ARROW_LEFT":
        "左向单行道",

    "TRAFFIC_SIGN_REGULATORY_R6_ONEWAY_ARROW_RIGHT":
        "右向单行道",

    "TRAFFIC_SIGN_REGULATORY_R6_ONEWAY_RECTANGULAR_LEFT":
        "左向单行道",

    "TRAFFIC_SIGN_REGULATORY_R6_ONEWAY_RECTANGULAR_RIGHT":
        "右向单行道",

    "TRAFFIC_SIGN_REGULATORY_R6_ONEWAY":
        "单行道",

    "TRAFFIC_SIGN_WARNING_W11_PEDESTRAIN_CROSSING":
        "人行横道警告",

    "TRAFFIC_SIGN_WARNING_W11_PEDESTRIAN_CROSSING":
        "人行横道警告",

    "TRAFFIC_SIGN_REGULATORY_R3_NO_U_TURN":
        "禁止掉头",

    "TRAFFIC_SIGN_REGULATORY_R3_NO_LEFT_TURN":
        "禁止左转",

    "TRAFFIC_SIGN_REGULATORY_R3_NO_RIGHT_TURN":
        "禁止右转",

    "TRAFFIC_SIGN_REGULATORY_R4_KEEP_RIGHT":
        "靠右行驶"

}


# ============================================================
# 7. 提取全部交通标志 Cuboid
# ============================================================

print("\n" + "=" * 75)
print("STEP 4: EXTRACT TRAFFIC SIGN GEOMETRY")
print("=" * 75)

traffic_signs = []

for i, label in enumerate(labels):

    try:

        shape3d = label["labelData"]["shape3d"]

        vertices = np.asarray(
            shape3d["cuboid3d"]["vertices"],
            dtype=float
        )

        sign_class = get_sign_class(label)

    except (KeyError, TypeError, ValueError) as e:

        print(
            f"Traffic Sign {i+1}: 读取失败: {e}"
        )

        continue

    # 官方格式要求 8 个三维顶点
    if (
        vertices.shape != (8, 3)
        or not np.isfinite(vertices).all()
    ):

        print(
            f"Traffic Sign {i+1}: "
            f"顶点数据异常，Shape={vertices.shape}"
        )

        continue

    traffic_signs.append({

        "id": i + 1,

        "sign_class": sign_class,

        "vertices": vertices

    })


print(
    "\n有效交通标志数量:",
    len(traffic_signs)
)

if not traffic_signs:

    raise ValueError(
        "没有找到有效的 Traffic Sign Cuboid，"
        "请检查上面打印的 JSON 结构"
    )


# ============================================================
# 8. 统计不同交通标志类别
# ============================================================

print("\n" + "=" * 75)
print("STEP 5: SIGN CLASS STATISTICS")
print("=" * 75)

class_counts = Counter(
    item["sign_class"]
    for item in traffic_signs
)

for sign_class, count in class_counts.items():

    chinese_name = SIGN_CLASS_NAMES.get(
        sign_class,
        "其他/未分类标志"
    )

    print(
        f"{sign_class:<65} "
        f"{chinese_name:<15} "
        f"{count}"
    )


# ============================================================
# 9. 定义 Cuboid 的 12 条边
# ============================================================

EDGES = [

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
# 10. 定义 Cuboid 的 6 个面
# ============================================================

FACES = [

    [0, 1, 2, 3],  # Bottom

    [4, 5, 6, 7],  # Top

    [2, 3, 7, 6],  # Front

    [0, 1, 5, 4],  # Back

    [0, 3, 7, 4],  # Side

    [1, 2, 6, 5]   # Side

]


# ============================================================
# 11. 计算每个交通标志的几何参数
# ============================================================

print("\n" + "=" * 75)
print("STEP 6: GEOMETRY ANALYSIS")
print("=" * 75)

EDGE_GROUPS = {

    "Thickness": [
        (0, 3),
        (1, 2),
        (4, 7),
        (5, 6)
    ],

    "Width": [
        (0, 1),
        (3, 2),
        (4, 5),
        (7, 6)
    ],

    "Height": [
        (0, 4),
        (1, 5),
        (2, 6),
        (3, 7)
    ]

}

all_points = []

for sign in traffic_signs:

    sign_id = sign["id"]

    sign_class = sign["sign_class"]

    vertices = sign["vertices"]

    all_points.append(vertices)

    # 中心位置
    center = vertices.mean(axis=0)

    # XYZ 轴对齐包围范围
    min_xyz = vertices.min(axis=0)

    max_xyz = vertices.max(axis=0)

    # 计算 Cuboid 三个局部方向的尺寸
    dimensions = {}

    for name, edges in EDGE_GROUPS.items():

        lengths = [

            np.linalg.norm(
                vertices[b] - vertices[a]
            )

            for a, b in edges

        ]

        dimensions[name] = np.mean(lengths)

    print("\n" + "=" * 70)

    print(f"TRAFFIC SIGN {sign_id}")

    print("=" * 70)

    print("类别:", sign_class)

    print(
        "中文类别:",
        SIGN_CLASS_NAMES.get(
            sign_class,
            "其他/未分类标志"
        )
    )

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

    print("\nCuboid 尺寸:")

    print(
        f"厚度: {dimensions['Thickness']:.3f} m"
    )

    print(
        f"宽度: {dimensions['Width']:.3f} m"
    )

    print(
        f"高度: {dimensions['Height']:.3f} m"
    )

    print("\n8 个三维顶点:")

    for j, point in enumerate(vertices):

        print(
            f"Vertex {j}: "
            f"X={point[0]:.3f}, "
            f"Y={point[1]:.3f}, "
            f"Z={point[2]:.3f}"
        )


# ============================================================
# 12. 为不同类别分配颜色
# ============================================================

print("\n" + "=" * 75)
print("STEP 7: CREATE 3D VISUALIZATION")
print("=" * 75)

unique_classes = list(class_counts.keys())

colors = plt.cm.tab20(
    np.linspace(
        0,
        1,
        max(len(unique_classes), 1)
    )
)

class_colors = {

    sign_class: colors[i]

    for i, sign_class in enumerate(unique_classes)

}


# ============================================================
# 13. 创建 3D Figure
# ============================================================

fig = plt.figure(
    figsize=(16, 12)
)

ax = fig.add_subplot(
    111,
    projection="3d"
)

all_points = np.vstack(all_points)


# ============================================================
# 14. 绘制全部交通标志 Cuboid
# ============================================================

for sign in traffic_signs:

    sign_id = sign["id"]

    sign_class = sign["sign_class"]

    vertices = sign["vertices"]

    base_color = class_colors[sign_class]

    # ------------------------------------------
    # 14.1 提取六个面
    # ------------------------------------------

    face_vertices = [

        vertices[face]

        for face in FACES

    ]

    # ------------------------------------------
    # 14.2 设置面颜色
    # ------------------------------------------

    face_colors = [

        to_rgba(
            base_color,
            alpha=0.15
        )

        for _ in FACES

    ]

    # 正面使用更高透明度
    face_colors[2] = to_rgba(
        base_color,
        alpha=0.70
    )

    # 背面
    face_colors[3] = to_rgba(
        base_color,
        alpha=0.25
    )

    # ------------------------------------------
    # 14.3 绘制六个表面
    # ------------------------------------------

    cuboid = Poly3DCollection(
        face_vertices,
        facecolors=face_colors,
        edgecolors="black",
        linewidths=1.4
    )

    ax.add_collection3d(cuboid)

    # ------------------------------------------
    # 14.4 绘制 12 条边
    # ------------------------------------------

    for a, b in EDGES:

        ax.plot(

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

            color="black",
            linewidth=1.2

        )

    # ------------------------------------------
    # 14.5 绘制 8 个顶点
    # ------------------------------------------

    ax.scatter(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color="black",
        s=20,
        depthshade=False
    )

    # ------------------------------------------
    # 14.6 绘制顶点编号
    # ------------------------------------------

    for j, point in enumerate(vertices):

        ax.text(

            point[0],
            point[1],
            point[2],

            str(j),

            fontsize=7,

            color="black"

        )

    # ------------------------------------------
    # 14.7 标注交通标志编号
    # ------------------------------------------

    center = vertices.mean(axis=0)

    ax.text(

        center[0],
        center[1],
        center[2],

        f"Sign {sign_id}",

        fontsize=9,

        color="darkblue"

    )


# ============================================================
# 15. 设置 XYZ 坐标范围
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
    plot_ranges * 0.12,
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

# 保持 XYZ 物理比例
ax.set_box_aspect(
    plot_ranges
)


# ============================================================
# 16. 设置图像样式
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

    "NVIDIA RDS-HQ - 3D Traffic Signs",

    fontsize=16,

    pad=20

)

ax.view_init(
    elev=25,
    azim=-60
)

ax.set_proj_type("ortho")

ax.grid(True)


# ============================================================
# 17. 创建类别图例
# ============================================================

legend_handles = []

for sign_class, count in class_counts.items():

    color = class_colors[sign_class]

    chinese_name = SIGN_CLASS_NAMES.get(
        sign_class,
        "其他/未分类"
    )

    legend_handles.append(

        Patch(

            facecolor=color,

            edgecolor="black",

            alpha=0.7,

            label=(
                f"{chinese_name} "
                f"({count})"
            )

        )

    )

ax.legend(

    handles=legend_handles,

    loc="upper left",

    fontsize=8

)


# ============================================================
# 18. 保存 3D 图片
# ============================================================

output_path = (

    tar_path.parent
    / "traffic_signs_3d.png"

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
# 19. 最终统计
# ============================================================

print("\n" + "=" * 75)

print("TRAFFIC SIGNS ANALYSIS COMPLETED")

print("=" * 75)

print("原始 Label 数量:", len(labels))

print("有效交通标志数量:", len(traffic_signs))

print("\n类别统计:")

for sign_class, count in class_counts.items():

    print(
        f"{sign_class}: {count}"
    )

print("\n生成图片:", output_path.name)


# ============================================================
# 20. 显示交互式 3D 图
# ============================================================

plt.show()
