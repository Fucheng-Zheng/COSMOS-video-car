
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from mpl_toolkits.mplot3d import Axes3D


# ============================================================
# 1. 配置文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_poles\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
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
        if m.isfile() and m.name.endswith(".poles.json")
    ]

    if len(json_members) != 1:
        raise ValueError(
            f"预期找到一个 poles.json，实际找到 {len(json_members)} 个"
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

print("Pole 标注总数量:", len(labels))


# ============================================================
# 4. 打印第一个 Pole 的完整 JSON
# ============================================================

if len(labels) > 0:

    print("\n" + "=" * 70)
    print("STEP 3: FIRST POLE JSON")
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
# 5. 提取所有 Pole 的 3D 顶点
# ============================================================

print("\n" + "=" * 70)
print("STEP 4: EXTRACT POLE GEOMETRY")
print("=" * 70)

poles = []

for i, label in enumerate(labels):

    try:

        vertices = np.asarray(
            label["labelData"]["shape3d"]
            ["polyline3d"]["vertices"],
            dtype=float
        )

    except (KeyError, TypeError) as e:

        print(f"Pole {i+1}: 几何字段缺失，跳过。原因: {e}")
        continue

    # 检查顶点数据
    if (
        vertices.ndim != 2
        or vertices.shape[1] != 3
        or len(vertices) < 2
        or not np.isfinite(vertices).all()
    ):

        print(f"Pole {i+1}: 顶点数据无效，跳过")
        continue

    poles.append({
        "id": i + 1,
        "vertices": vertices
    })

print("有效 Pole 数量:", len(poles))

if not poles:
    raise ValueError(
        "没有提取到有效 Pole，请检查上面打印的 JSON 几何结构"
    )


# ============================================================
# 6. 计算每根 Pole 的几何参数
# ============================================================

print("\n" + "=" * 70)
print("STEP 5: POLE GEOMETRY ANALYSIS")
print("=" * 70)

all_points = []

for pole in poles:

    pole_id = pole["id"]
    vertices = pole["vertices"]

    all_points.append(vertices)

    # XYZ 坐标范围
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

    # XYZ 方向跨度
    x_range = max_xyz[0] - min_xyz[0]
    y_range = max_xyz[1] - min_xyz[1]
    z_range = max_xyz[2] - min_xyz[2]

    print("\n" + "=" * 65)
    print(f"POLE {pole_id}")
    print("=" * 65)

    print("顶点数量:", len(vertices))

    print("\n中心位置:")
    print(center.round(3))

    print("\nXYZ 坐标范围:")
    print(f"X: {min_xyz[0]:.3f} ~ {max_xyz[0]:.3f} m")
    print(f"Y: {min_xyz[1]:.3f} ~ {max_xyz[1]:.3f} m")
    print(f"Z: {min_xyz[2]:.3f} ~ {max_xyz[2]:.3f} m")

    print("\nXYZ 方向跨度:")
    print(f"X: {x_range:.3f} m")
    print(f"Y: {y_range:.3f} m")
    print(f"Z: {z_range:.3f} m")

    print(f"\n折线总长度: {total_length:.3f} m")

    print("\n各段长度:")

    for j, length in enumerate(segment_lengths):
        print(f"Segment {j}: {length:.3f} m")

    print("\n3D 顶点坐标:")

    for j, point in enumerate(vertices):

        print(
            f"Vertex {j}: "
            f"X={point[0]:.3f}, "
            f"Y={point[1]:.3f}, "
            f"Z={point[2]:.3f}"
        )


# ============================================================
# 7. 创建 3D 图像
# ============================================================

print("\n" + "=" * 70)
print("STEP 6: 3D VISUALIZATION")
print("=" * 70)

fig = plt.figure(figsize=(14, 10))

ax = fig.add_subplot(
    111,
    projection="3d"
)

colors = plt.cm.tab20(
    np.linspace(0, 1, len(poles))
)

all_points = np.vstack(all_points)


# ============================================================
# 8. 绘制所有 Pole
# ============================================================

for i, pole in enumerate(poles):

    vertices = pole["vertices"]
    pole_id = pole["id"]

    color = colors[i]

    # ------------------------------------------
    # 8.1 绘制 3D 折线
    # ------------------------------------------

    ax.plot(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color=color,
        linewidth=3,
        marker="o",
        markersize=5,
        label=f"Pole {pole_id}"
    )

    # ------------------------------------------
    # 8.2 标记第一个顶点
    # ------------------------------------------

    ax.scatter(
        vertices[0, 0],
        vertices[0, 1],
        vertices[0, 2],
        color="green",
        marker="o",
        s=55,
        depthshade=False
    )

    # ------------------------------------------
    # 8.3 标记最后一个顶点
    # ------------------------------------------

    ax.scatter(
        vertices[-1, 0],
        vertices[-1, 1],
        vertices[-1, 2],
        color="red",
        marker="^",
        s=65,
        depthshade=False
    )

    # ------------------------------------------
    # 8.4 标记 Pole 编号
    # ------------------------------------------

    middle = vertices[len(vertices) // 2]

    ax.text(
        middle[0],
        middle[1],
        middle[2],
        f"P{pole_id}",
        fontsize=9,
        color="black"
    )


# ============================================================
# 9. 设置 XYZ 坐标轴
# ============================================================

min_xyz = all_points.min(axis=0)
max_xyz = all_points.max(axis=0)

ranges = max_xyz - min_xyz

# 防止某个轴范围为零
plot_ranges = np.where(ranges > 0, ranges, 1.0)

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

# 保持 XYZ 真实比例
ax.set_box_aspect(plot_ranges)


# ============================================================
# 10. 设置图像样式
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
    "NVIDIA RDS-HQ - 3D Poles Visualization",
    fontsize=15,
    pad=20
)

# 初始观察角度
ax.view_init(
    elev=25,
    azim=-60
)

# 正交投影
ax.set_proj_type("ortho")

ax.grid(True)

# Pole 数量较少时显示图例
if len(poles) <= 20:
    ax.legend(
        loc="upper left",
        fontsize=8
    )


# ============================================================
# 11. 保存 3D 图像
# ============================================================

output_path = tar_path.parent / "poles_3d.png"

plt.tight_layout()

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

print("\n图片保存位置:")
print(output_path.resolve())


# ============================================================
# 12. 显示交互式 3D 图像
# ============================================================

print("\n" + "=" * 70)
print("ANALYSIS COMPLETED")
print("=" * 70)

print("总标注数量:", len(labels))
print("有效 Pole 数量:", len(poles))

plt.show()
