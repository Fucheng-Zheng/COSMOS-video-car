#!/usr/bin/env python3
import glob
import os
import tarfile
import tempfile

import cv2
import matplotlib.pyplot as plt
import numpy as np


ARCHIVE = "/home/wheeltec-client/Desktop/wsm4_camera_calibration_raw_20261228.tar.gz"
OUT = "/home/wheeltec-client/Desktop/wsm4_calibration_evidence"
PATTERN = (9, 7)
SQUARE = 0.018
IMAGE_SIZE = (1280, 720)
OUTLIER = "left-0020.png"

K_FINAL = np.array([
    [890.697840, 0.0, 656.590954],
    [0.0, 895.367281, 330.656322],
    [0.0, 0.0, 1.0],
], dtype=np.float64)
D_FINAL = np.array([-0.412468, 0.139498, 0.004736, 0.002491, 0.0], dtype=np.float64)


def detect(path):
    image = cv2.imread(path)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
    ok, corners = cv2.findChessboardCorners(gray, PATTERN, flags)
    if not ok:
        return image, None
    term = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
    corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), term)
    return image, corners


def object_points():
    points = np.zeros((PATTERN[0] * PATTERN[1], 3), np.float32)
    points[:, :2] = np.mgrid[0:PATTERN[0], 0:PATTERN[1]].T.reshape(-1, 2) * SQUARE
    return points


def calibrate(records):
    rms, k, d, rvecs, tvecs = cv2.calibrateCamera(
        [r[2] for r in records], [r[3] for r in records], IMAGE_SIZE,
        None, None, flags=cv2.CALIB_FIX_K3)
    return rms, k, d.reshape(-1), rvecs, tvecs


def pose_error(record, k, d):
    ok, rvec, tvec = cv2.solvePnP(record[2], record[3], k, d)
    if not ok:
        return np.nan, None, None, None
    projected, _ = cv2.projectPoints(record[2], rvec, tvec, k, d)
    observed = record[3].reshape(-1, 2)
    projected = projected.reshape(-1, 2)
    residual = observed - projected
    rmse = float(np.sqrt(np.mean(np.sum(residual ** 2, axis=1))))
    return rmse, projected, rvec, tvec


os.makedirs(OUT, exist_ok=True)
with tempfile.TemporaryDirectory(prefix="wsm4_verify_") as work:
    with tarfile.open(ARCHIVE, "r:gz") as archive:
        archive.extractall(work)

    obj = object_points()
    records = []
    for path in sorted(glob.glob(os.path.join(work, "left-*.png"))):
        image, corners = detect(path)
        if corners is None:
            continue
        records.append((os.path.basename(path), image, obj.copy(), corners))

    retained = [r for r in records if r[0] != OUTLIER]
    all_rms, all_k, all_d, _, _ = calibrate(records)
    kept_rms, kept_k, kept_d, _, _ = calibrate(retained)

    errors = []
    projections = {}
    for record in records:
        error, projected, _, _ = pose_error(record, K_FINAL, D_FINAL)
        errors.append((record[0], error))
        projections[record[0]] = projected

    # Alternating-subset calibration stability check.
    subset_a = retained[::2]
    subset_b = retained[1::2]
    rms_a, k_a, d_a, _, _ = calibrate(subset_a)
    rms_b, k_b, d_b, _, _ = calibrate(subset_b)
    param_labels = ["fx", "fy", "cx", "cy"]
    params_final = np.array([K_FINAL[0, 0], K_FINAL[1, 1], K_FINAL[0, 2], K_FINAL[1, 2]])
    params_a = np.array([k_a[0, 0], k_a[1, 1], k_a[0, 2], k_a[1, 2]])
    params_b = np.array([k_b[0, 0], k_b[1, 1], k_b[0, 2], k_b[1, 2]])
    rel_a = 100.0 * (params_a - params_final) / params_final
    rel_b = 100.0 * (params_b - params_final) / params_final

    # Dashboard: per-view error and spatial coverage.
    fig, axes = plt.subplots(2, 1, figsize=(14, 10))
    names = [name for name, _ in errors]
    vals = np.array([value for _, value in errors])
    colors = ["#d62728" if name == OUTLIER else "#2878b5" for name in names]
    axes[0].bar(np.arange(len(vals)), vals, color=colors)
    axes[0].axhline(1.0, color="#2ca02c", linestyle="--", label="1 px reference")
    axes[0].set_ylabel("Per-view corner RMSE (px)")
    axes[0].set_xlabel("Captured image index")
    axes[0].set_title("Reprojection consistency for all 43 captured views")
    axes[0].legend()
    axes[0].annotate(
        f"Excluded outlier\n{OUTLIER}: {vals[names.index(OUTLIER)]:.2f} px",
        xy=(names.index(OUTLIER), vals[names.index(OUTLIER)]), xytext=(24, 8),
        arrowprops=dict(arrowstyle="->", color="#d62728"), color="#d62728")

    centers = []
    sizes = []
    for record in retained:
        points = record[3].reshape(-1, 2)
        center = points.mean(axis=0)
        area = cv2.contourArea(cv2.convexHull(points.astype(np.float32)))
        centers.append(center)
        sizes.append(np.sqrt(max(area, 0.0)))
    centers = np.asarray(centers)
    sizes = np.asarray(sizes)
    scatter = axes[1].scatter(centers[:, 0], centers[:, 1], c=sizes, s=55,
                              cmap="viridis", edgecolor="black", linewidth=0.3)
    axes[1].set_xlim(0, IMAGE_SIZE[0])
    axes[1].set_ylim(IMAGE_SIZE[1], 0)
    axes[1].set_aspect("equal")
    axes[1].set_title("Checkerboard-center coverage across the 1280×720 image")
    axes[1].set_xlabel("u (pixel)")
    axes[1].set_ylabel("v (pixel)")
    fig.colorbar(scatter, ax=axes[1], label="sqrt(board image area), relative scale")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "01_error_and_coverage.png"), dpi=180)
    plt.close(fig)

    # Residual overlay for representative retained frames and the excluded frame.
    retained_errors = sorted((value, name) for name, value in errors if name != OUTLIER)
    selected = [retained_errors[0][1], retained_errors[len(retained_errors)//2][1],
                retained_errors[-1][1], OUTLIER]
    title_prefix = ["Best retained", "Median retained", "Worst retained", "Excluded outlier"]
    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    for ax, name, prefix in zip(axes.ravel(), selected, title_prefix):
        record = next(r for r in records if r[0] == name)
        rgb = cv2.cvtColor(record[1], cv2.COLOR_BGR2RGB)
        observed = record[3].reshape(-1, 2)
        projected = projections[name]
        error = dict(errors)[name]
        ax.imshow(rgb)
        ax.scatter(observed[:, 0], observed[:, 1], s=14, facecolors="none",
                   edgecolors="#00ff55", linewidths=0.8, label="Detected")
        ax.scatter(projected[:, 0], projected[:, 1], s=8, c="#ff3030", marker="+",
                   linewidths=0.8, label="Reprojected")
        # Residual arrows are magnified 10x so subpixel deviations remain visible.
        delta = (observed - projected) * 10.0
        ax.quiver(projected[:, 0], projected[:, 1], delta[:, 0], delta[:, 1],
                  angles="xy", scale_units="xy", scale=1, color="#ffd000", width=0.002)
        ax.set_title(f"{prefix}: {name}, RMSE={error:.2f}px\nYellow residual arrows magnified 10×")
        ax.axis("off")
    axes[0, 0].legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "02_reprojection_overlays.png"), dpi=180)
    plt.close(fig)

    # Raw vs undistorted visual evidence on a central, near, and edge view.
    compare_names = ["left-0004.png", "left-0027.png", "left-0012.png"]
    fig, axes = plt.subplots(len(compare_names), 2, figsize=(15, 12))
    new_k, _ = cv2.getOptimalNewCameraMatrix(K_FINAL, D_FINAL, IMAGE_SIZE, 0, IMAGE_SIZE)
    for row, name in enumerate(compare_names):
        record = next(r for r in records if r[0] == name)
        raw = record[1]
        undistorted = cv2.undistort(raw, K_FINAL, D_FINAL, None, new_k)
        axes[row, 0].imshow(cv2.cvtColor(raw, cv2.COLOR_BGR2RGB))
        axes[row, 1].imshow(cv2.cvtColor(undistorted, cv2.COLOR_BGR2RGB))
        axes[row, 0].set_title(f"Raw image — {name}")
        axes[row, 1].set_title("Undistorted using validated K and D")
        axes[row, 0].axis("off")
        axes[row, 1].axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "03_raw_vs_undistorted.png"), dpi=180)
    plt.close(fig)

    # Alternating-subset parameter stability visualization.
    x = np.arange(len(param_labels))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(x - 0.18, rel_a, width=0.36, label=f"Alternating subset A ({len(subset_a)} views)")
    ax.bar(x + 0.18, rel_b, width=0.36, label=f"Alternating subset B ({len(subset_b)} views)")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(param_labels)
    ax.set_ylabel("Difference from final value (%)")
    ax.set_title("Parameter stability when recalibrating from two disjoint view subsets")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "04_subset_stability.png"), dpi=180)
    plt.close(fig)

    kept_values = np.array([v for n, v in errors if n != OUTLIER])
    with open(os.path.join(OUT, "verification_report.txt"), "w", encoding="utf-8") as report:
        report.write("WSM4 camera calibration verification\n")
        report.write("===================================\n")
        report.write(f"Detected checkerboards: {len(records)}/43\n")
        report.write(f"Final calibration images: {len(retained)}\n")
        report.write(f"Excluded outlier: {OUTLIER}\n")
        report.write(f"All-view calibration RMS before exclusion: {all_rms:.6f} px\n")
        report.write(f"Validated calibration RMS after exclusion: {kept_rms:.6f} px\n")
        report.write(f"Median retained per-view RMSE: {np.median(kept_values):.6f} px\n")
        report.write(f"Mean retained per-view RMSE: {np.mean(kept_values):.6f} px\n")
        report.write(f"Maximum retained per-view RMSE: {np.max(kept_values):.6f} px\n")
        report.write(f"Excluded view RMSE: {dict(errors)[OUTLIER]:.6f} px\n\n")
        report.write("Final K:\n" + np.array2string(K_FINAL, precision=6) + "\n")
        report.write("Final D:\n" + np.array2string(D_FINAL, precision=6) + "\n\n")
        report.write(f"Subset A calibration RMS: {rms_a:.6f} px\n")
        report.write(f"Subset B calibration RMS: {rms_b:.6f} px\n")
        for label, final, va, vb, da, db in zip(param_labels, params_final, params_a, params_b, rel_a, rel_b):
            report.write(f"{label}: final={final:.6f}, A={va:.6f} ({da:+.3f}%), B={vb:.6f} ({db:+.3f}%)\n")
        report.write("\nInterpretation:\n")
        report.write("These checks demonstrate internal geometric consistency, field-of-view coverage,\n")
        report.write("and parameter stability. They do not replace an independent physical validation\n")
        report.write("using a separately measured target or known 3D distances.\n")

print(OUT)
