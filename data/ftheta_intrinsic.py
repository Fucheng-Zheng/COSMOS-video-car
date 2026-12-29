
import tarfile
import io
import csv
import re
import math

import numpy as np
import matplotlib.pyplot as plt

from pathlib import Path


# ============================================================
# 1. 配置 TAR 文件路径
# ============================================================

tar_path = Path(
    r"C:\Users\lizus\Desktop\物理世界\data\rds_hq\ftheta_intrinsic\0d7766e8-25ed-11ef-8715-00044baf7cbc_1717889548967272_1717889568967272.tar"
)

if not tar_path.exists():
    raise FileNotFoundError(
        f"TAR 文件不存在: {tar_path}"
    )

output_dir = tar_path.parent


# ============================================================
# 2. 读取 TAR 内部所有 NPY 文件
# ============================================================

print("\n" + "=" * 75)
print("STEP 1: READ FT HETA INTRINSIC TAR")
print("=" * 75)

camera_intrinsics = {}

with tarfile.open(tar_path, "r:*") as tar:

    members = [
        m for m in tar.getmembers()
        if m.isfile()
    ]

    print("TAR 内部文件数量:", len(members))

    for member in members:

        filename = Path(member.name).name

        match = re.search(
            r"ftheta_intrinsic\.(.+)\.npy$",
            filename,
            re.IGNORECASE
        )

        if not match:
            continue

        camera_name = match.group(1)

        print("\n发现相机:", camera_name)

        file_obj = tar.extractfile(member)

        if file_obj is None:
            print("无法读取，跳过")
            continue

        array = np.load(
            io.BytesIO(file_obj.read()),
            allow_pickle=False
        )

        array = np.asarray(
            array,
            dtype=np.float64
        ).reshape(-1)

        print("原始数组:", array)

        print("数组长度:", len(array))

        if len(array) not in (11, 14):

            print(
                "WARNING: 数组长度不是 11 或 14，跳过"
            )

            continue

        if not np.isfinite(array).all():

            print("WARNING: 数组存在 NaN 或 Inf，跳过")
            continue

        camera_intrinsics[camera_name] = array


if not camera_intrinsics:

    raise ValueError(
        "没有读取到有效的 F-Theta NPY 文件"
    )

print("\n成功读取相机数量:", len(camera_intrinsics))


# ============================================================
# 3. 解析 F-Theta 参数
# ============================================================

print("\n" + "=" * 75)
print("STEP 2: DECODE CAMERA PARAMETERS")
print("=" * 75)


def decode_intrinsic(array):

    cx = array[0]

    cy = array[1]

    width = array[2]

    height = array[3]

    # 六阶槽位，实际为最高五次多项式
    poly = array[4:10]

    # 1: backward
    # 0: forward
    is_bw_poly = bool(array[10] > 0.5)

    # 可选线性校正
    if len(array) == 14:

        c, d, e = array[11:14]

    else:

        c, d, e = 1.0, 0.0, 0.0

    A = np.array([

        [c, d],

        [e, 1.0]

    ])

    determinant = np.linalg.det(A)

    if abs(determinant) < 1e-10:

        raise ValueError(
            "线性校正矩阵不可逆"
        )

    return {

        "cx": cx,

        "cy": cy,

        "width": width,

        "height": height,

        "poly": poly,

        "is_bw_poly": is_bw_poly,

        "c": c,

        "d": d,

        "e": e,

        "A": A,

        "A_inv": np.linalg.inv(A)

    }


decoded_cameras = {}

for camera_name, array in camera_intrinsics.items():

    params = decode_intrinsic(array)

    decoded_cameras[camera_name] = params

    print("\n" + "=" * 70)

    print("CAMERA:", camera_name)

    print("=" * 70)

    print(
        f"Image Resolution: "
        f"{params['width']} x {params['height']}"
    )

    print(
        f"Principal Point: "
        f"({params['cx']:.4f}, {params['cy']:.4f})"
    )

    print(
        "Polynomial Direction:",
        "Backward" if params["is_bw_poly"] else "Forward"
    )

    print("\nPolynomial Coefficients:")

    for i, value in enumerate(params["poly"]):

        print(
            f"p{i}: {value:.12g}"
        )

    print("\nLinear Correction Matrix:")

    print(params["A"])

    print("\nOriginal NPY Length:", len(array))


# ============================================================
# 4. 定义 F-Theta 多项式
# ============================================================

def polynomial(x, coefficients):

    return np.polynomial.polynomial.polyval(
        x,
        coefficients
    )


# ============================================================
# 5. 计算像素半径与角度的对应关系
# ============================================================

def build_camera_projection(params):

    cx = params["cx"]

    cy = params["cy"]

    width = int(round(params["width"]))

    height = int(round(params["height"]))

    poly = params["poly"]

    is_bw = params["is_bw_poly"]

    A_inv = params["A_inv"]

    # 四个图像角点
    corners = np.array([

        [0, 0],

        [width - 1, 0],

        [width - 1, height - 1],

        [0, height - 1]

    ], dtype=float)

    # 将像素坐标变换到线性校正前的径向坐标
    offsets = corners - np.array([cx, cy])

    corrected_offsets = (
        A_inv @ offsets.T
    ).T

    corner_radii = np.linalg.norm(
        corrected_offsets,
        axis=1
    )

    max_radius = float(
        corner_radii.max()
    )

    if max_radius <= 0:

        raise ValueError("图像最大有效半径异常")

    # --------------------------------------------------------
    # Backward Polynomial:
    # theta = P(r)
    # --------------------------------------------------------

    if is_bw:

        r_samples = np.linspace(
            0,
            max_radius,
            5000
        )

        theta_samples = polynomial(
            r_samples,
            poly
        )

        if not np.isfinite(theta_samples).all():

            raise ValueError("Backward 多项式结果无效")

        if np.any(np.diff(theta_samples) <= 0):

            raise ValueError(
                "Backward 多项式在图像范围内不是严格单调递增，"
                "无法可靠反演"
            )

        theta_max = float(theta_samples[-1])

        def radius_from_theta(theta):

            return np.interp(
                theta,
                theta_samples,
                r_samples
            )

        curve_x = r_samples

        curve_y = np.degrees(theta_samples)

    # --------------------------------------------------------
    # Forward Polynomial:
    # r = P(theta)
    # --------------------------------------------------------

    else:

        theta_samples = np.linspace(
            0,
            math.pi,
            10000
        )

        r_samples = polynomial(
            theta_samples,
            poly
        )

        if not np.isfinite(r_samples).all():

            raise ValueError("Forward 多项式结果无效")

        if np.any(np.diff(r_samples) <= 0):

            raise ValueError(
                "Forward 多项式在有效区间内不是严格单调递增，"
                "无法可靠反演"
            )

        if max_radius > r_samples[-1]:

            raise ValueError(
                "图像角点半径超出多项式可反演范围"
            )

        theta_max = float(
            np.interp(
                max_radius,
                r_samples,
                theta_samples
            )
        )

        def radius_from_theta(theta):

            return polynomial(
                theta,
                poly
            )

        curve_x = np.degrees(theta_samples)

        curve_y = r_samples

    if not np.isfinite(theta_max) or theta_max <= 0:

        raise ValueError("计算得到的最大角度无效")

    return {

        "max_radius": max_radius,

        "theta_max": theta_max,

        "radius_from_theta": radius_from_theta,

        "curve_x": curve_x,

        "curve_y": curve_y,

        "corner_radii": corner_radii

    }


# ============================================================
# 6. 绘制 F-Theta 多项式曲线
# ============================================================

print("\n" + "=" * 75)
print("STEP 3: POLYNOMIAL VISUALIZATION")
print("=" * 75)

projection_models = {}

for camera_name, params in decoded_cameras.items():

    print("\n处理相机:", camera_name)

    try:

        model = build_camera_projection(params)

        projection_models[camera_name] = model

    except ValueError as e:

        print(
            "无法生成投影模型:",
            e
        )

        continue

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    ax.plot(
        model["curve_x"],
        model["curve_y"],
        linewidth=2
    )

    if params["is_bw_poly"]:

        ax.set_xlabel(
            "Pixel Radius (pixels)"
        )

        ax.set_ylabel(
            "Ray Angle (degrees)"
        )

        ax.set_title(
            f"F-Theta Backward Polynomial\n{camera_name}"
        )

    else:

        ax.set_xlabel(
            "Ray Angle (degrees)"
        )

        ax.set_ylabel(
            "Pixel Radius (pixels)"
        )

        ax.set_title(
            f"F-Theta Forward Polynomial\n{camera_name}"
        )

    ax.grid(
        True,
        alpha=0.3
    )

    fig.tight_layout()

    output_path = (
        output_dir
        / f"ftheta_{camera_name}_polynomial.png"
    )

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    print(
        "多项式曲线保存:",
        output_path.name
    )

    print(
        "图像角点最大光线角度:",
        round(
            math.degrees(model["theta_max"]),
            3
        ),
        "degrees"
    )

    plt.close(fig)


# ============================================================
# 7. 绘制 F-Theta 鱼眼投影网格
# ============================================================

print("\n" + "=" * 75)
print("STEP 4: FISHEYE PROJECTION GRID")
print("=" * 75)


def project_fisheye_ray(
    theta,
    phi,
    params,
    model
):

    r = model["radius_from_theta"](
        theta
    )

    direction = np.array([

        np.cos(phi),

        np.sin(phi)

    ])

    radial = r * direction

    pixel_offset = (
        params["A"] @ radial
    )

    u = params["cx"] + pixel_offset[0]

    v = params["cy"] + pixel_offset[1]

    return u, v


for camera_name, params in decoded_cameras.items():

    if camera_name not in projection_models:

        continue

    model = projection_models[camera_name]

    width = int(round(params["width"]))

    height = int(round(params["height"]))

    theta_max = model["theta_max"]

    fig, ax = plt.subplots(
        figsize=(11, 8)
    )

    # --------------------------------------------------------
    # 7.1 绘制不同角度的同心圆
    # --------------------------------------------------------

    phi_values = np.linspace(
        0,
        2 * np.pi,
        500
    )

    angle_ratios = [
        0.15,
        0.30,
        0.45,
        0.60,
        0.75,
        0.90,
        0.98
    ]

    for ratio in angle_ratios:

        theta = theta_max * ratio

        pixels = [

            project_fisheye_ray(
                theta,
                phi,
                params,
                model
            )

            for phi in phi_values

        ]

        pixels = np.asarray(pixels)

        ax.plot(
            pixels[:, 0],
            pixels[:, 1],
            linewidth=1.0
        )

    # --------------------------------------------------------
    # 7.2 绘制不同方向的径向线
    # --------------------------------------------------------

    theta_values = np.linspace(
        0,
        theta_max,
        300
    )

    azimuths = np.linspace(
        0,
        2 * np.pi,
        16,
        endpoint=False
    )

    for phi in azimuths:

        pixels = [

            project_fisheye_ray(
                theta,
                phi,
                params,
                model
            )

            for theta in theta_values

        ]

        pixels = np.asarray(pixels)

        ax.plot(
            pixels[:, 0],
            pixels[:, 1],
            linewidth=0.8,
            alpha=0.8
        )

    # --------------------------------------------------------
    # 7.3 标记主点
    # --------------------------------------------------------

    ax.scatter(
        params["cx"],
        params["cy"],
        color="red",
        marker="+",
        s=150,
        linewidths=2,
        label="Principal Point"
    )

    # --------------------------------------------------------
    # 7.4 设置图像坐标
    # --------------------------------------------------------

    ax.set_xlim(
        0,
        width - 1
    )

    ax.set_ylim(
        height - 1,
        0
    )

    ax.set_aspect(
        "equal",
        adjustable="box"
    )

    ax.set_xlabel(
        "Image X (pixels)"
    )

    ax.set_ylabel(
        "Image Y (pixels)"
    )

    ax.set_title(
        f"F-Theta Fisheye Projection Grid\n{camera_name}"
    )

    ax.legend()

    ax.grid(
        True,
        alpha=0.2
    )

    fig.tight_layout()

    output_path = (
        output_dir
        / f"ftheta_{camera_name}_projection_grid.png"
    )

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    print(
        "鱼眼投影网格保存:",
        output_path.name
    )

    plt.close(fig)


# ============================================================
# 8. 输出所有相机的内参汇总 CSV
# ============================================================

print("\n" + "=" * 75)
print("STEP 5: EXPORT CAMERA INTRINSICS CSV")
print("=" * 75)

csv_path = (
    output_dir
    / "ftheta_intrinsic_summary.csv"
)

with open(
    csv_path,
    "w",
    newline="",
    encoding="utf-8-sig"
) as f:

    fieldnames = [

        "camera_name",

        "cx",
        "cy",

        "width",
        "height",

        "is_bw_poly",

        "p0",
        "p1",
        "p2",
        "p3",
        "p4",
        "p5",

        "c",
        "d",
        "e"

    ]

    writer = csv.DictWriter(
        f,
        fieldnames=fieldnames
    )

    writer.writeheader()

    for camera_name, params in decoded_cameras.items():

        row = {

            "camera_name": camera_name,

            "cx": params["cx"],

            "cy": params["cy"],

            "width": params["width"],

            "height": params["height"],

            "is_bw_poly": int(params["is_bw_poly"]),

            "c": params["c"],

            "d": params["d"],

            "e": params["e"]

        }

        for i, value in enumerate(params["poly"]):

            row[f"p{i}"] = value

        writer.writerow(row)


print("CSV 保存:", csv_path)


# ============================================================
# 9. 最终分析总结
# ============================================================

print("\n" + "=" * 75)

print("FTHE TA INTRINSIC ANALYSIS COMPLETED")

print("=" * 75)

print(
    "成功读取相机数量:",
    len(decoded_cameras)
)

print(
    "成功生成投影模型数量:",
    len(projection_models)
)

print("\n相机列表:")

for camera_name, params in decoded_cameras.items():

    print(
        f"{camera_name:<40} "
        f"{int(params['width'])}x{int(params['height'])} "
        f"{'Backward' if params['is_bw_poly'] else 'Forward'}"
    )

print("\n生成的文件:")

print(csv_path.name)

print("\n每个相机还会生成:")

print("* ftheta_CAMERA_polynomial.png")

print("* ftheta_CAMERA_projection_grid.png")

print("\n输出目录:")

print(output_dir.resolve())

print("\n分析完成！")
