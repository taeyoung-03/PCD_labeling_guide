# LiDAR Labeling Guide - Sample Files

본 저장소는 라이다 포인트 클라우드 라벨링 가이드라인 발표 자료에서 사용한 예시 파일과 코드 구성을 정리한 저장소입니다.

발표 자료에서는 Segments.ai를 이용한 라벨링 과정, Camera-LiDAR Extrinsic Calibration, 데이터 업로드 및 라벨링 결과 확인 과정을 설명합니다.  
본 저장소는 해당 과정에서 사용되는 파일 구조와 주요 코드 및 설정 파일을 참고용으로 제공합니다.

## Repository Structure

```text
LiDAR-Labeling-Guide/
├── common/
├── configs/
├── label_sample/
│   ├── CAMERA/
│   │   ├── camera1/
│   │   ├── camera2/
│   │   ├── camera3/
│   │   └── camera6/
│   └── LiDAR/
├── camera_point.py
├── calibration.py
├── upload_to_segments.py
└── upload_label.py
