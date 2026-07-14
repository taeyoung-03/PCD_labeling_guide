#!/usr/bin/env python3
"""
LiDAR-Camera Extrinsic Calibration + 투영 시각화
=================================================

사용법:
    python3 calibration.py \
        --cam   camera1 \
        --pcd   path/to/000001.pcd \
        --img   path/to/000001.jpg

    결과: result_camera1.jpg (투영 결과 이미지)
          configs/camera_lidar_extrinsic.yaml의 camera1 항목 갱신

대응점 입력 방법:
    configs/calibration_points.yaml에 카메라별로 채워넣기
    - lidar_pts : RViz(Publish Point) 또는 CloudCompare에서 측정한 3D 좌표 (x, y, z)
    - image_pts : camera_point.py로 클릭해서 얻은 동일 지점의 픽셀 좌표 (u, v)

권장:
    - 최소 6점 이상, 10점 내외가 적당
    - 이미지 전체 영역에 고르게 분포
    - 선박 모서리, 구조물 끝 등 명확한 특징점 사용
"""

import argparse
import os

import numpy as np
import cv2
import open3d as o3d
from scipy.spatial.transform import Rotation

from common.camera_intrinsics import load_intrinsics, build_K, build_dist
from common.extrinsics import save_extrinsic
from common.yaml_io import load_yaml

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
INTRINSICS_PATH = os.path.join(CONFIG_DIR, "camera_intrinsic.yaml")
POINTS_PATH = os.path.join(CONFIG_DIR, "calibration_points.yaml")
EXTRINSICS_PATH = os.path.join(CONFIG_DIR, "camera_lidar_extrinsic.yaml")


# =============================================================================
# solvePnP
# =============================================================================
def solve_pnp(cam_name, points, K, dist):
    pts = points[cam_name]
    obj_pts = np.array(pts["lidar_pts"], dtype=np.float64)
    img_pts = np.array(pts["image_pts"], dtype=np.float64)

    if len(obj_pts) < 4:
        raise ValueError(f"{cam_name}: 포인트 부족 ({len(obj_pts)}개, 최소 4개 필요)")

    success, rvec, tvec, inliers = cv2.solvePnPRansac(
        obj_pts, img_pts, K, dist,
        flags=cv2.SOLVEPNP_ITERATIVE,
        reprojectionError=8.0,
        confidence=0.99,
    )
    if not success:
        raise RuntimeError(f"{cam_name}: solvePnP 실패")

    # 재투영 오차
    proj, _ = cv2.projectPoints(obj_pts, rvec, tvec, K, dist)
    errors  = np.linalg.norm(proj.reshape(-1, 2) - img_pts, axis=1)
    inlier_count = len(inliers) if inliers is not None else len(obj_pts)

    print(f"\n[solvePnP 결과 — {cam_name}]")
    print(f"  포인트: {len(obj_pts)}개 (인라이어: {inlier_count}개)")
    print(f"  재투영 오차: 평균 {errors.mean():.2f}px, 최대 {errors.max():.2f}px")
    for i, (err, p3, p2, pp) in enumerate(zip(errors, obj_pts, img_pts, proj.reshape(-1,2))):
        flag = " ← 아웃라이어 의심" if err > 15 else ""
        print(f"  pt{i+1:02d}: ({p3[0]:.3f},{p3[1]:.3f},{p3[2]:.3f}) "
              f"→ 실제({p2[0]:.1f},{p2[1]:.1f}) 투영({pp[0]:.1f},{pp[1]:.1f}) {err:.2f}px{flag}")

    # yaw/pitch/roll 산출
    R, _ = cv2.Rodrigues(rvec)
    yaw, pitch, roll = Rotation.from_matrix(R).as_euler('ZYX')
    tx, ty, tz = tvec.flatten()

    # configs/camera_lidar_extrinsic.yaml의 해당 카메라 항목만 갱신 (손으로 옮겨 적지 않음)
    save_extrinsic(EXTRINSICS_PATH, cam_name, yaw, pitch, roll, tx, ty, tz)
    print(f"\n  [{cam_name}] {EXTRINSICS_PATH} 갱신 완료 "
          f"(yaw={yaw:.6f}, pitch={pitch:.6f}, roll={roll:.6f}, "
          f"tx={tx:.6f}, ty={ty:.6f}, tz={tz:.6f})")

    R_extr = R
    t_extr = tvec.flatten()
    return R_extr, t_extr, rvec, tvec


# =============================================================================
# 투영 + 시각화
# =============================================================================
def project_and_visualize(pts_lidar, img, cam_name, points, R_extr, t_extr, rvec, tvec, K, dist, w, h, point_size):
    # LiDAR → 카메라 좌표계
    pts_cam = (R_extr @ pts_lidar.T).T + t_extr
    front   = pts_cam[:, 2] > 0
    pts_cam = pts_cam[front]

    print(f"\n[투영] z>0: {front.sum()}/{len(front)}, z range: {pts_cam[:,2].min():.2f}~{pts_cam[:,2].max():.2f}")

    if len(pts_cam) == 0:
        print("  [WARN] 전방 포인트 없음")
        return img.copy()

    uv, _ = cv2.projectPoints(pts_cam.reshape(-1, 1, 3), np.eye(3, dtype=np.float64),
                               np.zeros(3), K, dist)
    uv = uv.reshape(-1, 2)

    in_img = (uv[:, 0] >= 0) & (uv[:, 0] < w) & (uv[:, 1] >= 0) & (uv[:, 1] < h)
    uv     = uv[in_img]
    depths = pts_cam[in_img, 2]
    print(f"  이미지 내 포인트: {len(uv)}개")

    d_norm = ((depths - depths.min()) / (depths.max() - depths.min() + 1e-6) * 255).astype(np.uint8)
    colors = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET).reshape(-1, 3)

    overlay = img.copy()
    for (u, v), (b, g, r) in zip(uv.astype(int), colors):
        cv2.circle(overlay, (u, v), point_size, (int(b), int(g), int(r)), -1)

    # 대응점도 표시 (초록 원 = 실제 픽셀, 빨간 십자 = 재투영)
    obj_pts = np.array(points[cam_name]["lidar_pts"], dtype=np.float64)
    img_pts = np.array(points[cam_name]["image_pts"], dtype=np.float64)
    if len(obj_pts) > 0:
        proj, _ = cv2.projectPoints(obj_pts, rvec, tvec, K, dist)
        proj = proj.reshape(-1, 2)
        for (u2, v2) in img_pts.astype(int):
            cv2.circle(overlay, (u2, v2), 8, (0, 255, 0), 2)       # 초록: 실제
        for (u2, v2) in proj.astype(int):
            cv2.drawMarker(overlay, (u2, v2), (0, 0, 255),
                           cv2.MARKER_CROSS, 16, 2)                  # 빨강: 재투영

    return overlay


# =============================================================================
# Main
# =============================================================================
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cam',        required=True,       help='카메라 이름 (camera1/2/3/6)')
    parser.add_argument('--pcd',        required=True,       help='PCD 파일 경로')
    parser.add_argument('--img',        required=True,       help='이미지 파일 경로')
    parser.add_argument('--point_size', type=int, default=3, help='점 크기 (default: 3)')
    args = parser.parse_args()

    cam = args.cam
    intrinsics = load_intrinsics(INTRINSICS_PATH)
    points     = load_yaml(POINTS_PATH)

    intr = intrinsics[cam]
    K, dist = build_K(intr), build_dist(intr)
    w, h = intr["width"], intr["height"]

    # PCD 로드
    pcd = o3d.io.read_point_cloud(args.pcd)
    pts = np.asarray(pcd.points, dtype=np.float64)
    print(f"[PCD] {pts.shape[0]} points loaded")

    # 이미지 로드
    img = cv2.imread(args.img)
    if img is None:
        raise FileNotFoundError(f"이미지 로드 실패: {args.img}")
    print(f"[IMG] {img.shape[1]}x{img.shape[0]}")

    # solvePnP (+ configs/camera_lidar_extrinsic.yaml 갱신)
    R_extr, t_extr, rvec, tvec = solve_pnp(cam, points, K, dist)

    # 투영 + 저장
    result   = project_and_visualize(pts, img, cam, points, R_extr, t_extr, rvec, tvec, K, dist, w, h, args.point_size)
    out_path = f"result_{cam}.jpg"
    cv2.imwrite(out_path, result)
    print(f"\n[OUT] 저장 완료: {out_path}")
    print("      초록 원 = 입력한 대응점 / 빨간 십자 = 재투영 위치")
