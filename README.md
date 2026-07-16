# LiDAR Point Cloud Labeling Sample Files

본 저장소는 라이다 포인트 클라우드 라벨링 가이드라인 발표 자료에서 사용한 예시 파일과 코드 구조를 정리한 저장소입니다.

발표 자료에서는 Segments.ai를 이용한 라벨링 과정, Camera-LiDAR Extrinsic Calibration, 데이터 업로드, 라벨 데이터 변환 과정을 설명합니다.  
본 저장소는 발표 내용을 보조하기 위해 관련 파일 구조와 주요 코드 및 설정 파일을 제공합니다.

## Repository Structure

```text
segments-ai/
├── common/
├── configs/
│   ├── calibration_points.yaml
│   ├── camera_intrinsic.yaml
│   ├── camera_lidar_extrinsic.yaml
│   └── upload_config.yaml
├── label_sample/
│   ├── CAMERA/
│   │   ├── camera1/
│   │   │   ├── 000003.jpg
│   │   │   ├── 000013.jpg
│   │   │   └── ...
│   │   ├── camera2/
│   │   │   ├── 000003.jpg
│   │   │   ├── 000013.jpg
│   │   │   └── ...
│   │   ├── camera3/
│   │   │   ├── 000003.jpg
│   │   │   ├── 000013.jpg
│   │   │   └── ...
│   │   └── camera6/
│   │       ├── 000003.jpg
│   │       ├── 000013.jpg
│   │       └── ...
│   └── LiDAR/
│       ├── 000003.pcd
│       ├── 000013.pcd
│       └── ...
├── detection_test.txt
├── calibration.py
├── camera_point.py
├── upload_label.py
└── upload_to_segments.py
```

## Folder Description

### common

데이터 업로드 및 라벨 데이터 변환 과정에서 공통으로 사용되는 함수 또는 모듈이 포함된 폴더입니다.

### configs

Calibration과 Segments.ai 업로드에 필요한 설정 파일이 포함된 폴더입니다.

주요 파일은 다음과 같습니다.

- `calibration_points.yaml`  
  Camera image에서 선택한 2D 좌표와 LiDAR point cloud에서 선택한 3D 좌표를 기록하는 파일입니다.

- `camera_intrinsic.yaml`  
  카메라 내부 파라미터 정보를 저장하는 파일입니다.

- `camera_lidar_extrinsic.yaml`  
  Camera와 LiDAR 사이의 Extrinsic Calibration 결과를 저장하는 파일입니다.

- `upload_config.yaml`  
  Segments.ai 업로드 설정 파일입니다.  
  실습자는 해당 파일에 본인의 API Key와 업로드할 Dataset 정보를 입력한 뒤 사용합니다.  
  GitHub에 업로드되는 파일에는 실제 API Key나 개인 계정 정보를 포함하지 않습니다.

### label_sample

발표 자료에서 사용한 샘플 데이터를 포함하는 폴더입니다.

- `CAMERA/`  
  카메라 이미지 파일이 저장되는 폴더입니다.  
  `camera1`, `camera2`, `camera3`, `camera6` 폴더로 구분됩니다.  
  각 카메라 폴더는 `000003.jpg`부터 `000053.jpg`까지 직접 수집한 2D 이미지를 포함합니다.

- `LiDAR/`  
  라이다 포인트 클라우드 파일이 저장되는 폴더입니다.  
  `000003.pcd`부터 `000053.pcd`까지 직접 수집한 3D PCD 파일을 포함합니다.

같은 번호의 이미지 파일과 PCD 파일은 같은 시점에 수집된 데이터입니다.

## Python Scripts

### camera_point.py

카메라 이미지에서 Extrinsic Calibration에 사용할 2D 좌표를 추출하는 코드입니다.

### calibration.py

Camera image의 2D 좌표와 LiDAR point cloud의 3D 좌표를 이용하여 Camera-LiDAR Extrinsic Calibration을 수행하는 코드입니다.

### upload_to_segments.py

카메라 이미지와 라이다 포인트 클라우드 데이터를 Segments.ai에 업로드하는 코드입니다.

### upload_label.py

TXT로 변환된 라벨 데이터를 Segments.ai에 업로드하는 코드입니다.

## TXT File

### detection_test.txt

라벨링 샘플 예제 파일입니다.  
일부 라벨링 데이터를 이용해 학습한 모델이 생성한 라벨 데이터입니다.  
직접 라벨링을 진행한 데이터가 아니라 모델이 객체를 예측한 데이터 파일로, 라벨링 과정에서 보조 자료로 사용됩니다.

## Notice

본 저장소는 발표 자료의 이해를 돕기 위한 보조 자료입니다.  
자세한 작업 절차와 설명은 발표 자료를 기준으로 합니다.

`upload_config.yaml`은 실습자가 본인의 Segments.ai 정보를 입력하기 위한 설정 파일입니다.  
저장소에 포함된 파일에는 실제 API Key, 개인 계정 정보, 비공개 데이터가 포함되어 있지 않습니다.
