#!/usr/bin/env python3
"""이미지를 클릭해서 픽셀 좌표를 뽑는 도구.
클릭한 좌표는 configs/calibration_points.yaml의 해당 카메라 image_pts에 수동으로 옮겨 적는다.

사용법:
    python camera_point.py --img /path/to/000001.jpg
"""

import argparse
import cv2

parser = argparse.ArgumentParser()
parser.add_argument('--img', required=True, help='클릭할 이미지 경로')
args = parser.parse_args()

img = cv2.imread(args.img)
if img is None:
    raise FileNotFoundError(f"이미지 로드 실패: {args.img}")

points = []


def click(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        points.append((x, y))
        cv2.circle(img, (x, y), 5, (0, 255, 0), -1)
        cv2.putText(img, f"P{len(points)}: ({x},{y})", (x+10, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        print(f"P{len(points)}: ({x}, {y})")
        cv2.imshow("image", img)


cv2.imshow("image", img)
cv2.setMouseCallback("image", click)
cv2.waitKey(0)
cv2.destroyAllWindows()
