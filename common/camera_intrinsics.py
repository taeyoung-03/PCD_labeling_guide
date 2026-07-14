import numpy as np

from .yaml_io import load_yaml


def load_intrinsics(path):
    """camera_intrinsic.yaml -> {cam_name: {width,height,fx,fy,cx,cy,k1,k2,p1,p2,k3}}"""
    return load_yaml(path)


def build_K(intr):
    return np.array([
        [intr["fx"], 0.0, intr["cx"]],
        [0.0, intr["fy"], intr["cy"]],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)


def build_dist(intr):
    return np.array(
        [intr["k1"], intr["k2"], intr["p1"], intr["p2"], intr["k3"]],
        dtype=np.float64,
    )


def build_intrinsic_matrix_list(intr):
    """Segments.ai JSON 업로드용 (numpy가 아닌 plain list)."""
    return [
        [intr["fx"], 0, intr["cx"]],
        [0, intr["fy"], intr["cy"]],
        [0, 0, 1],
    ]


def build_distortion_dict(intr):
    """Segments.ai JSON 업로드용 brown-conrady distortion 블록."""
    return {
        "model": "brown-conrady",
        "coefficients": {
            "k1": intr["k1"], "k2": intr["k2"], "k3": intr["k3"],
            "p1": intr["p1"], "p2": intr["p2"],
        },
    }
