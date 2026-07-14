"""
모델이 뱉은 txt 검출 결과만으로 segments.ai에 라벨을 바로 업로드하는 스크립트.
(로컬 reference json 불필요 - frame 순서/센서 목록/카테고리/sample uuid를 모두
 segments.ai API에서 실시간으로 조회해서 채움)

전제
----
- 데이터(포인트클라우드 + 카메라 이미지) 업로드는 이미 끝난 상태
- 데이터셋에서 라벨을 붙일 시퀀스는 0번 샘플(client.get_samples()가 반환하는 첫 번째)이라고 가정
  (기본 정렬은 이름순(asc)이라, 데이터셋에 샘플이 여러 개면 --sample-name으로 직접 지정 가능)

txt 한 줄 형식 (공백 구분):
    frame_name class x y z dx dy dz yaw
예:
    000001 boat 10 10 10 5 10 3 2.1

dataset/api-key는 configs/upload_config.yaml의 값을 기본으로 쓰고, --dataset/--api-key로 오버라이드 가능.

사용 예시
---------
python upload_label.py --txt detections.txt

# 실제 업로드 전에 결과 json만 먼저 보고 싶으면:
python upload_label.py --txt detections.txt --dry-run --output check.json
"""

import argparse
import json
import os
from pathlib import Path
from collections import defaultdict

from common.segments_client import get_client
from common.yaml_io import load_yaml

CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
UPLOAD_CONFIG_PATH = os.path.join(CONFIG_DIR, "upload_config.yaml")


def parse_txt(path):
    """frame_name -> [(class_name, x,y,z,dx,dy,dz,yaw), ...]"""
    detections = defaultdict(list)
    with open(path, 'r', encoding='utf-8') as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split()
            if len(parts) != 9:
                raise ValueError(
                    f"{path}:{line_no} 줄의 컬럼 수가 9개가 아닙니다 (frame_name class x y z dx dy dz yaw): {line}"
                )
            frame_name, cls = parts[0], parts[1]
            x, y, z, dx, dy, dz, yaw = (float(v) for v in parts[2:])
            detections[frame_name].append((cls, x, y, z, dx, dy, dz, yaw))
    return detections


def fetch_reference_live(client, dataset_identifier, sensor_name='Lidar', sample_name=None):
    """segments.ai API에서 실시간으로 frame 순서/센서 목록/카테고리/sample uuid를 조회.

    주의: client.get_samples()는 (최신 SDK 기준) attributes를 None으로 반환하므로,
    uuid/name만 거기서 찾고, 실제 attributes(센서/프레임)는 get_sample(uuid)로 별도 조회해야 함.
    """
    samples = client.get_samples(dataset_identifier)
    if not samples:
        raise ValueError(f"데이터셋 '{dataset_identifier}'에 샘플이 없습니다.")

    if sample_name:
        summary = next((s for s in samples if s.name == sample_name), None)
        if summary is None:
            raise ValueError(f"이름이 '{sample_name}'인 샘플을 찾지 못했습니다. "
                              f"사용 가능: {[s.name for s in samples][:10]}")
    else:
        summary = samples[0]  # 0번 샘플 가정

    sample = client.get_sample(summary.uuid)  # 전체 attributes는 단일 조회로 받아야 함

    sensors = sample.attributes.sensors
    lidar_sensor = next((s for s in sensors if s.name == sensor_name), None)
    if lidar_sensor is None:
        available = [s.name for s in sensors]
        raise ValueError(f"센서 '{sensor_name}'를 찾을 수 없습니다. 사용 가능: {available}")

    frame_names = [f.name for f in lidar_sensor.attributes.frames]
    sensor_order = [(s.name, s.task_type) for s in sensors]

    dataset = client.get_dataset(dataset_identifier)
    cat_map = {c.name: c.id for c in dataset.task_attributes.categories}

    return frame_names, sensor_order, cat_map, sample.uuid, sample.name


def build_label_attributes(detections, frame_names, sensor_order, cat_map, sensor_name='Lidar'):
    next_id = 1
    lidar_frames = []
    unmatched = set(detections.keys()) - set(frame_names)
    if unmatched:
        print(f"경고: txt에 있지만 샘플의 frame 목록에 없는 frame_name "
              f"({len(unmatched)}개): {sorted(unmatched)[:10]}")

    n_with_box = 0
    for idx, fid in enumerate(frame_names):
        dets = detections.get(fid, [])
        annotations = []
        for cls, x, y, z, dx, dy, dz, yaw in dets:
            if cls not in cat_map:
                raise ValueError(f"카테고리 '{cls}'가 데이터셋 categories에 없습니다. "
                                  f"사용 가능: {list(cat_map.keys())}")
            annotations.append({
                'track_id': next_id,
                'id': next_id,
                'category_id': cat_map[cls],
                'type': 'cuboid',
                'position': {'x': x, 'y': y, 'z': z},
                'dimensions': {'x': dx, 'y': dy, 'z': dz},
                'yaw': yaw,
                'is_keyframe': True,
                'index': idx,
            })
            next_id += 1
        if annotations:
            n_with_box += 1
        lidar_frames.append({'annotations': annotations})

    n_frames = len(frame_names)
    sensors_out = []
    for name, task_type in sensor_order:
        if name == sensor_name:
            sensors_out.append({
                'name': name,
                'task_type': task_type,
                'attributes': {'format_version': '0.2', 'frames': lidar_frames},
            })
        else:
            empty_frames = [{'annotations': []} for _ in range(n_frames)]
            sensors_out.append({
                'name': name,
                'task_type': task_type,
                'attributes': {'format_version': '0.2', 'frames': empty_frames},
            })

    print(f"전체 frame {n_frames}개 중 박스가 있는 frame {n_with_box}개, 총 박스 {next_id - 1}개")
    return {'sensors': sensors_out}


def main():
    parser = argparse.ArgumentParser(description="txt 검출 결과 -> segments.ai 라벨 바로 업로드 (reference json 불필요)")
    parser.add_argument('--txt', type=str, required=True)
    parser.add_argument('--config', type=str, default=UPLOAD_CONFIG_PATH, help='upload_config.yaml 경로')
    parser.add_argument('--dataset', type=str, default=None, help='설정 파일의 dataset을 오버라이드 ("owner/dataset_name")')
    parser.add_argument('--api-key', type=str, default=None, help='설정 파일의 api_key/api_key_env 대신 직접 API 키 전달')
    parser.add_argument('--sensor-name', type=str, default=None, help='기본값: 설정 파일의 label.sensor_name')
    parser.add_argument('--sample-name', type=str, default=None,
                         help='특정 샘플 이름 지정 (안 주면 0번 샘플 = get_samples()[0])')
    parser.add_argument('--labelset', type=str, default=None, help='기본값: 설정 파일의 label.labelset')
    parser.add_argument('--output', type=str, default=None, help='생성된 attributes json도 로컬에 저장 (선택)')
    parser.add_argument('--dry-run', action='store_true', help='실제 업로드 없이 attributes만 생성/저장')

    args = parser.parse_args()

    cfg = load_yaml(args.config)
    dataset = args.dataset or cfg["dataset"]
    sensor_name = args.sensor_name or cfg["label"]["sensor_name"]
    labelset = args.labelset or cfg["label"]["labelset"]

    client = get_client(cfg, override=args.api_key)

    print(f"'{dataset}'에서 샘플/센서/카테고리 조회 중...")
    frame_names, sensor_order, cat_map, sample_uuid, sample_name = fetch_reference_live(
        client, dataset, sensor_name, args.sample_name
    )
    print(f"대상 샘플: {sample_name} (uuid={sample_uuid}), frame {len(frame_names)}개, "
          f"센서 순서: {[n for n, _ in sensor_order]}")
    print(f"카테고리 매핑: {cat_map}")

    detections = parse_txt(args.txt)
    attributes = build_label_attributes(detections, frame_names, sensor_order, cat_map, sensor_name)

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(attributes, f, ensure_ascii=False, indent=2)
        print(f"attributes json 저장됨: {out_path}")

    if args.dry_run:
        print("\n(--dry-run 이라 실제 업로드는 하지 않았습니다.)")
        return

    existing_labelsets = {ls.name for ls in client.get_labelsets(dataset)}
    if labelset not in existing_labelsets:
        print(f"labelset '{labelset}'이 데이터셋에 없어서 새로 생성합니다.")
        client.add_labelset(dataset, labelset)

    label = client.add_label(sample_uuid, labelset, attributes)
    print(f"\n업로드 완료: sample={sample_name} ({sample_uuid}), labelset={labelset}")
    print(label)


if __name__ == '__main__':
    main()
