import os


def generate_frame_list(start, end, step, exclude=None):
    """[start, end] 구간을 step 간격으로 순회하며 %06d 문자열 프레임 이름 목록 생성 (기존 indexing.py 로직)."""
    exclude = set(exclude or [])
    return [f"{i:06d}" for i in range(start, end + 1, step) if i not in exclude]


def generate_frame_list_from_config(frame_index_cfg):
    return generate_frame_list(
        frame_index_cfg["start"],
        frame_index_cfg["end"],
        frame_index_cfg["step"],
        frame_index_cfg.get("exclude", []),
    )


def write_frame_list(path, frames):
    path = os.path.expanduser(path)
    with open(path, "w") as f:
        f.write("\n".join(frames) + "\n")
    return path
