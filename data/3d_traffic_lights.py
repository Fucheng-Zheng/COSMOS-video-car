
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from matplotlib.colors import to_rgba
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# ============================================================
# 1. 配置 TAR 文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_traffic_lights\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

if not tar_path.exists():
    raise FileNotFoundError(f"TAR 文件不存在: {tar_path}")



# ============================================================
# 2. 自动识别并读取 TAR 内部 JSON
# ============================================================

print("\n" + "=" * 70)
print("STEP 1: READ TAR FILE")
print("=" * 70)

with tarfile.open(tar_path, "r:*") as tar:

    # 获取 TAR 内部所有文件
    all_members = [
        m for m in tar.getmembers()
        if m.isfile()
    ]

    print("\nTAR 内部全部文件:")

    for m in all_members:
        print(f"{m.name} ({m.size} bytes)")

    # 找出所有 JSON
    json_members = [
        m for m in all_members
        if m.name.lower().endswith(".json")
    ]

    print("\nJSON 文件数量:", len(json_members))

    # 自动匹配 traffic lights JSON
    candidates = [
        m for m in json_members
        if (
            "traffic" in m.name.lower()
            and "light" in m.name.lower()
            and "lightnet_status" not in m.name.lower()
        )
    ]

    # 如果只有一个 JSON，允许直接读取
    if len(candidates) == 0 and len(json_members) == 1:
        candidates = json_members

    if len(candidates) != 1:

        print("\n无法唯一确定目标 JSON。")
        print("候选文件:")

        for m in candidates:
            print(m.name)

        raise ValueError(
            f"需要唯一确定 JSON，当前候选数量: {len(candidates)}"
        )

    target_member = candidates[0]

    print("\n成功匹配 JSON:")
    print(target_member.name)

    print("文件大小:", target_member.size, "bytes")

    file_obj = tar.extractfile(target_member)

    if file_obj is None:
        raise ValueError("无法读取 TAR 内部 JSON")

    json_data = json.loads(
        file_obj.read().decode("utf-8-sig")
    )

print("\nJSON 加载成功！")
print("顶层 Keys:", list(json_data.keys()))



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

print("Traffic Light 总标注数量:", len(labels))


# ============================================================
# 4. 查看第一个交通灯完整 JSON
# ============================================================

if labels:

    print("\n" + "=" * 70)
    print("STEP 3: FIRST TRAFFIC LIGHT")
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

    if "cuboid3d" in shape3d:
        print(
            "Cuboid3D Keys:",
            list(shape3d["cuboid3d"].keys())
        )


# ============================================================
# 5. 提取 feature_id
# ============================================================

def get_feature_id(label):

    label_data = label.get("labelData", {})

    shape3d = label_data.get("shape3d", {})

    # 官方规范中 attributes 位于 shape3d 下。
    # 同时检查其他位置，方便诊断实际数据结构。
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

            if attr.get("name") == "feature_id":

                return attr.get("text")

    return None


# ============================================================
# 6. 提取所有交通灯的 Cuboid
# ============================================================

print("\n" + "=" * 70)
print("STEP 4: EXTRACT TRAFFIC LIGHT GEOMETRY")
print("=" * 70)

traffic_lights = []

for i, label in enumerate(labels):

    try:

        vertices = np.asarray(
            label["labelData"]["shape3d"]
            ["cuboid3d"]["vertices"],
            dtype=float
        )

        feature_id = get_feature_id(label)

    except (KeyError, TypeError, ValueError) as e:

        print(f"Traffic Light {i+1}: 读取失败: {e}")
        continue

    # 官方要求 8 个三维顶点
    if (
        vertices.shape != (8, 3)
        or not np.isfinite(vertices).all()
    ):

        print(
            f"Traffic Light {i+1}: "
            f"顶点数据异常，Shape={vertices.shape}"
        )
        continue

    if feature_id is None:
        print(
            f"WARNING: Traffic Light {i+1} "
            "缺少 feature_id"
        )

    traffic_lights.append({

        "id": i + 1,

        "feature_id": feature_id,

        "vertices": vertices

    })


if not traffic_lights:

    raise ValueError(
        "没有找到有效的 Traffic Light Cuboid"
    )

print("有效交通灯数量:", len(traffic_lights))


# ============================================================
# 7. 定义 Cuboid 的 6 个面
# ============================================================

# NVIDIA 官方规定的顶点顺序
#
# Bottom: [0, 1, 2, 3]
# Top:    [4, 5, 6, 7]
# Front:  [2, 3, 7, 6]
# Back:   [0, 1, 5, 4]
#
# Side:   [0, 3, 7, 4]
# Side:   [1, 2, 6, 5]

FACES = [
    [0, 1, 2, 3],
    [4, 5, 6, 7],
    [2, 3, 7, 6],
    [0, 1, 5, 4],
    [0, 3, 7, 4],
    [1, 2, 6, 5]
]


# ============================================================
# 8. 计算交通灯几何参数
# ============================================================

print("\n" + "=" * 70)
print("STEP 5: GEOMETRY ANALYSIS")
print("=" * 70)

# 每个方向的四条对应棱
EDGE_GROUPS = {

    "Thickness": [
        (0, 3), (1, 2),
        (4, 7), (5, 6)
    ],

    "Width": [
        (0, 1), (3, 2),
        (4, 5), (7, 6)
    ],

    "Height": [
        (0, 4), (1, 5),
        (2, 6), (3, 7)
    ]
}

all_points = []

for light in traffic_lights:

    light_id = light["id"]

    feature_id = light["feature_id"]

    vertices = light["vertices"]

    all_points.append(vertices)

    # 中心位置
    center = vertices.mean(axis=0)

    # XYZ 轴对齐包围范围
    min_xyz = vertices.min(axis=0)

    max_xyz = vertices.max(axis=0)

    # 计算三个局部方向的实际尺寸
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
    print(f"TRAFFIC LIGHT {light_id}")
    print("=" * 70)

    print("Feature ID:", feature_id)

    print("顶点数量:", len(vertices))

    print("\n中心位置:")
    print(center.round(3))

    print("\nXYZ 轴对齐范围:")

    print(
        f"X: {min_xyz[0]:.3f} ~ {max_xyz[0]:.3f} m"
    )

    print(
        f"Y: {min_xyz[1]:.3f} ~ {max_xyz[1]:.3f} m"
    )

    print(
        f"Z: {min_xyz[2]:.3f} ~ {max_xyz[2]:.3f} m"
    )

    print("\nCuboid 实际尺寸:")

    print(
        f"Thickness: {dimensions['Thickness']:.3f} m"
    )

    print(
        f"Width: {dimensions['Width']:.3f} m"
    )

    print(
        f"Height: {dimensions['Height']:.3f} m"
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
# 9. 创建 3D Figure
# ============================================================

print("\n" + "=" * 70)
print("STEP 6: CREATE 3D VISUALIZATION")
print("=" * 70)

fig = plt.figure(figsize=(15, 12))

ax = fig.add_subplot(
    111,
    projection="3d"
)

colors = plt.cm.tab20(
    np.linspace(
        0,
        1,
        len(traffic_lights)
    )
)


# ============================================================
# 10. 绘制所有交通灯 Cuboid
# ============================================================

all_points = np.vstack(all_points)

for i, light in enumerate(traffic_lights):

    light_id = light["id"]

    feature_id = light["feature_id"]

    vertices = light["vertices"]

    base_color = colors[i]

    # ------------------------------------------
    # 10.1 提取六个面
    # ------------------------------------------

    face_vertices = [
        vertices[face]
        for face in FACES
    ]

    # 普通表面使用透明颜色
    face_colors = [
        to_rgba(base_color, alpha=0.20)
        for _ in FACES
    ]

    # 正面 [2, 3, 7, 6] 使用橙色突出显示
    face_colors[2] = to_rgba(
        "#FF5722",
        alpha=0.70
    )

    # ------------------------------------------
    # 10.2 绘制六个面
    # ------------------------------------------

    cuboid = Poly3DCollection(
        face_vertices,
        facecolors=face_colors,
        edgecolors="black",
        linewidths=1.5
    )

    ax.add_collection3d(cuboid)

    # ------------------------------------------
    # 10.3 绘制八个顶点
    # ------------------------------------------

    ax.scatter(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color="black",
        s=25,
        depthshade=False
    )

    # ------------------------------------------
    # 10.4 绘制顶点编号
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
    # 10.5 标注 Traffic Light ID
    # ------------------------------------------

    center = vertices.mean(axis=0)

    label_text = (
        f"TL{light_id}\n{feature_id}"
        if feature_id is not None
        else f"TL{light_id}\nID missing"
    )

    ax.text(
        center[0],
        center[1],
        center[2],
        label_text,
        fontsize=8,
        color="darkblue"
    )


# ============================================================
# 11. 设置 XYZ 坐标轴范围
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
    plot_ranges * 0.15,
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
ax.set_box_aspect(plot_ranges)


# ============================================================
# 12. 设置图像样式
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
    "NVIDIA RDS-HQ - 3D Traffic Lights",
    fontsize=16,
    pad=20
)

# 初始视角
ax.view_init(
    elev=25,
    azim=-60
)

ax.set_proj_type("ortho")

ax.grid(True)


# ============================================================
# 13. 添加图例
# ============================================================

from matplotlib.patches import Patch

legend_handles = [

    Patch(
        facecolor="#FF5722",
        edgecolor="black",
        label="Front Face"
    ),

    Patch(
        facecolor="#6495ED",
        edgecolor="black",
        alpha=0.3,
        label="Other Housing Faces"
    )
]

ax.legend(
    handles=legend_handles,
    loc="upper left"
)


# ============================================================
# 14. 保存图片
# ============================================================

output_path = (
    tar_path.parent / "traffic_lights_3d.png"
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
# 15. 最终统计
# ============================================================

print("\n" + "=" * 70)
print("TRAFFIC LIGHT ANALYSIS COMPLETED")
print("=" * 70)

print("原始标注数量:", len(labels))

print("有效交通灯数量:", len(traffic_lights))

print("生成图片:", output_path.name)


# ============================================================
# 16. 显示交互式 3D 图
# ============================================================

plt.show()
