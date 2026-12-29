
import tarfile
import json
import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


# ============================================================
# 1. 配置文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\3d_crosswalks\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

if not tar_path.exists():
    raise FileNotFoundError(f"文件不存在: {tar_path}")


# ============================================================
# 2. 读取 TAR 内部 JSON
# ============================================================

with tarfile.open(tar_path, "r:*") as tar:

    json_members = [
        m for m in tar.getmembers()
        if m.isfile() and m.name.endswith(".crosswalks.json")
    ]

    if len(json_members) != 1:
        raise ValueError(
            f"预期找到一个 JSON，实际找到 {len(json_members)} 个"
        )

    file_obj = tar.extractfile(json_members[0])

    if file_obj is None:
        raise ValueError("无法读取 JSON")

    json_data = json.load(file_obj)

labels = json_data["labels"]

print("Crosswalk Labels:", len(labels))


# ============================================================
# 3. 提取所有斑马线的 3D 顶点
# ============================================================

crosswalks = []

for i, label in enumerate(labels):

    vertices = np.asarray(
        label["labelData"]["shape3d"]["surface"]["vertices"],
        dtype=float
    )

    if (
        vertices.ndim != 2
        or vertices.shape[1] != 3
        or len(vertices) < 3
        or not np.isfinite(vertices).all()
    ):
        print(f"Label {i + 1}: 数据异常，跳过")
        continue

    crosswalks.append({
        "id": i + 1,
        "vertices": vertices
    })


# ============================================================
# 4. 创建 3D Figure
# ============================================================

fig = plt.figure(figsize=(14, 10))

ax = fig.add_subplot(111, projection="3d")

# 使用不同颜色
colors = plt.cm.tab20(
    np.linspace(0, 1, max(len(crosswalks), 1))
)

all_points = []


# ============================================================
# 5. 绘制每一个 Crosswalk
# ============================================================

for i, crosswalk in enumerate(crosswalks):

    vertices = crosswalk["vertices"]

    label_id = crosswalk["id"]

    color = colors[i]

    all_points.append(vertices)

    # --------------------------------------------------------
    # 5.1 绘制多边形表面
    # --------------------------------------------------------

    polygon = Poly3DCollection(
        [vertices],
        facecolors=[color],
        edgecolors="black",
        linewidths=1.5,
        alpha=0.45
    )

    ax.add_collection3d(polygon)

    # --------------------------------------------------------
    # 5.2 绘制闭合边界
    # --------------------------------------------------------

    closed_vertices = np.vstack([
        vertices,
        vertices[0]
    ])

    ax.plot(
        closed_vertices[:, 0],
        closed_vertices[:, 1],
        closed_vertices[:, 2],
        color=color,
        linewidth=2.0
    )

    # --------------------------------------------------------
    # 5.3 绘制顶点
    # --------------------------------------------------------

    ax.scatter(
        vertices[:, 0],
        vertices[:, 1],
        vertices[:, 2],
        color=[color],
        s=35,
        edgecolors="black",
        depthshade=False
    )

    # --------------------------------------------------------
    # 5.4 标注顶点编号
    # --------------------------------------------------------

    center = vertices.mean(axis=0)

    ax.text(
        center[0],
        center[1],
        center[2],
        f"  Crosswalk {label_id}",
        fontsize=9,
        color="black"
    )


# ============================================================
# 6. 设置 XYZ 坐标轴范围
# ============================================================

all_points = np.vstack(all_points)

min_xyz = all_points.min(axis=0)
max_xyz = all_points.max(axis=0)

ranges = max_xyz - min_xyz

# 防止某个轴范围为 0
ranges[ranges == 0] = 1.0

# 留出边缘空间
padding = ranges * 0.08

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

# XYZ 保持真实空间比例
ax.set_box_aspect(ranges)


# ============================================================
# 7. 设置图像显示
# ============================================================

ax.set_xlabel("X (m)", fontsize=12, labelpad=10)
ax.set_ylabel("Y (m)", fontsize=12, labelpad=10)
ax.set_zlabel("Z (m)", fontsize=12, labelpad=10)

ax.set_title(
    "NVIDIA RDS-HQ - 3D Crosswalk Visualization",
    fontsize=15,
    pad=20
)

# 设置初始观察角度
ax.view_init(
    elev=25,
    azim=-60
)

# 正交投影
ax.set_proj_type("ortho")

ax.grid(True)

plt.tight_layout()


# ============================================================
# 8. 保存图像
# ============================================================

output_path = Path("crosswalk_3d.png")

plt.savefig(
    output_path,
    dpi=300,
    bbox_inches="tight"
)

print("\n3D Visualization saved:", output_path.resolve())

print("绘制的多边形数量:", len(crosswalks))

# 显示交互式 3D 窗口
plt.show()
