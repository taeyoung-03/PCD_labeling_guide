import numpy as np
from scipy.spatial.transform import Rotation

from .yaml_io import load_yaml, update_yaml_entry


def load_extrinsics(path):
    """camera_lidar_extrinsic.yaml -> {cam_name: {yaw,pitch,roll,tx,ty,tz}} (raw, LiDAR->Camera)"""
    return load_yaml(path)


def save_extrinsic(path, cam_name, yaw, pitch, roll, tx, ty, tz):
    """해당 카메라 항목만 갱신하고 나머지 카메라는 그대로 둔 채 파일에 반영한다."""
    entry = {
        "yaw": float(yaw), "pitch": float(pitch), "roll": float(roll),
        "tx": float(tx), "ty": float(ty), "tz": float(tz),
    }
    update_yaml_entry(path, cam_name, entry)
    return entry


def raw_to_Rt(entry):
    """raw extrinsic(yaw/pitch/roll/tx/ty/tz) -> (R, t), LiDAR->Camera 방향 그대로."""
    R = Rotation.from_euler("ZYX", [entry["yaw"], entry["pitch"], entry["roll"]]).as_matrix()
    t = np.array([entry["tx"], entry["ty"], entry["tz"]])
    return R, t


def make_segments_extrinsics(entry):
    """solvePnP raw 결과(LiDAR->Camera) -> Segments.ai 형식(Camera->LiDAR 역변환 + 쿼터니언).
    기존 upload_to_segments.py의 make_extrinsics()와 동일한 로직."""
    R_pnp, t_pnp = raw_to_Rt(entry)
    R_inv = R_pnp.T
    t_inv = -R_pnp.T @ t_pnp
    q = Rotation.from_matrix(R_inv).as_quat()  # [qx, qy, qz, qw]
    return {
        "translation": {"x": float(t_inv[0]), "y": float(t_inv[1]), "z": float(t_inv[2])},
        "rotation": {"qx": float(q[0]), "qy": float(q[1]), "qz": float(q[2]), "qw": float(q[3])},
    }
