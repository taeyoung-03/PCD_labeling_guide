#!/usr/bin/env python3
"""
Segments.ai 센서 퓨전 데이터 업로드 스크립트

- LiDAR (.pcd) + Camera (camera1/2/3/6 .jpg) 업로드
- solvePnP로 구한 extrinsic 적용 (역변환 + OpenCV convention)

사전 설치:
    pip install segments-ai scipy pyyaml

폴더 구조 (data_root, configs/upload_config.yaml 참고):
    labeling/
    ├── LiDAR/000001.pcd ...
    ├── CAMERA/
    │   ├── camera1/000001.jpg ...
    │   ├── camera2/000001.jpg ...
    │   ├── camera3/000001.jpg ...
    │   └── camera6/000001.jpg ...

API 키 (우선순위):
    1. --api-key CLI 인자
    2. configs/upload_config.yaml의 api_key
    3. api_key_env(기본 SEGMENTS_API_KEY)로 지정한 환경변수
"""

import argparse
import os

from common.camera_intrinsics import load_intrinsics, build_intrinsic_matrix_list, build_distortion_dict
from common.extrinsics import load_extrinsics, make_segments_extrinsics
from common.frame_index import generate_frame_list_from_config, write_frame_list
from common.segments_client import get_client, upload_with_retry
from common.yaml_io import load_yaml

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
UPLOAD_CONFIG_PATH = os.path.join(CONFIG_DIR, "upload_config.yaml")
INTRINSICS_PATH = os.path.join(CONFIG_DIR, "camera_intrinsic.yaml")
EXTRINSICS_PATH = os.path.join(CONFIG_DIR, "camera_lidar_extrinsic.yaml")


def build_image_entry(cam, url, row, col, intr, extrinsic_entry):
    entry = {
        "name": cam,
        "url": url,
        "row": row,
        "col": col,
        "intrinsics": {"intrinsic_matrix": build_intrinsic_matrix_list(intr)},
        "distortion": build_distortion_dict(intr),
    }
    if extrinsic_entry is not None:
        entry["extrinsics"] = make_segments_extrinsics(extrinsic_entry)
        entry["camera_convention"] = "OpenCV"
    return entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default=UPLOAD_CONFIG_PATH, help='upload_config.yaml 경로')
    parser.add_argument('--dataset', default=None, help='설정 파일의 dataset을 오버라이드')
    parser.add_argument('--api-key', default=None, help='설정 파일의 api_key/api_key_env 대신 직접 API 키 전달')
    parser.add_argument('--export-frame-list', action='store_true',
                         help='설정의 export_frame_list 값과 무관하게 frames.txt를 강제로 출력')
    args = parser.parse_args()

    cfg = load_yaml(args.config)
    dataset_name = args.dataset or cfg["dataset"]
    data_root = os.path.expanduser(cfg["data_root"])
    sample_name = cfg["sample_name"]
    cameras = cfg["cameras"]
    cam_layout = cfg["cam_layout"]

    intrinsics = load_intrinsics(INTRINSICS_PATH)
    extrinsics = load_extrinsics(EXTRINSICS_PATH)

    frames = generate_frame_list_from_config(cfg["frame_index"])
    if args.export_frame_list or cfg.get("export_frame_list", False):
        out_path = os.path.join(data_root, cfg.get("frame_list_filename", "frames.txt"))
        write_frame_list(out_path, frames)
        print(f"[frames] {out_path} 에 {len(frames)}개 프레임 기록")

    client = get_client(cfg, override=args.api_key)

    print(f"총 {len(frames)}개 프레임 업로드 시작")
    print("Extrinsic 준비 상태:")
    for cam in cameras:
        status = "✅ 완료" if cam in extrinsics else "⚠️  미완료 (calibration.py 먼저 실행 필요)"
        print(f"  {cam}: {status}")

    lidar_frames = []

    for i, frame_no in enumerate(frames):
        print(f"\n[{i+1}/{len(frames)}] 프레임 {frame_no} 처리 중...")

        pcd_path = os.path.join(data_root, "LiDAR", f"{frame_no}.pcd")
        if not os.path.exists(pcd_path):
            print(f"  ⚠️  PCD 없음 — 스킵")
            continue
        pcd_asset = upload_with_retry(client, pcd_path, f"{frame_no}.pcd")

        images = []
        for cam in cameras:
            img_path = os.path.join(data_root, "CAMERA", cam, f"{frame_no}.jpg")
            if not os.path.exists(img_path):
                print(f"  ⚠️  {cam} 이미지 없음")
                continue
            img_asset = upload_with_retry(client, img_path, f"{cam}_{frame_no}.jpg")
            row, col = cam_layout[cam]
            images.append(build_image_entry(
                cam, img_asset.url, row, col, intrinsics[cam], extrinsics.get(cam)
            ))

        lidar_frames.append({
            "name": frame_no,
            "pcd": {"url": pcd_asset.url, "type": "pcd"},
            "images": images,
        })

    print("\nSample 생성 중...")
    sensors = [
        {
            "name": "Lidar",
            "task_type": "pointcloud-cuboid-sequence",
            "attributes": {"frames": lidar_frames},
        }
    ]

    for cam in cameras:
        cam_frames = []
        for frame_entry in lidar_frames:
            matched = next(
                (img for img in frame_entry["images"] if img["name"] == cam), None
            )
            if matched:
                cam_frames.append({"image": {"url": matched["url"]}})
        sensors.append({
            "name": cam,
            "task_type": "image-vector-sequence",
            "attributes": {"frames": cam_frames},
        })

    sample = client.add_sample(dataset_name, sample_name, {"sensors": sensors})
    print(f"\n✅ 완료! Sample UUID: {sample.uuid}")
    print(f"   https://segments.ai/{dataset_name}/samples/{sample.uuid}")


if __name__ == "__main__":
    main()
