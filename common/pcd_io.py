"""PCD(ascii/binary) 최소 읽기/쓰기 — x y z intensity (+rgb) 필드만 다룸.
colorize_pcd.py에 있던 로직을 그대로 이관."""

import numpy as np

_TYPE_MAP = {('F', 4): 'f4', ('F', 8): 'f8', ('U', 1): 'u1', ('U', 2): 'u2',
             ('U', 4): 'u4', ('I', 1): 'i1', ('I', 2): 'i2', ('I', 4): 'i4'}


def read_pcd_xyzi(path):
    """PCD(ascii/binary)에서 x,y,z,intensity만 추출 -> (N,4) float32. intensity 없으면 0."""
    with open(path, 'rb') as f:
        fields, sizes, types, counts = [], [], [], []
        data_format, width, height, points_count = 'ascii', 0, 1, 0
        while True:
            line = f.readline()
            if not line:
                raise ValueError(f"헤더를 읽다가 파일이 끝났습니다: {path}")
            line_str = line.decode('utf-8', errors='ignore').strip()
            if not line_str or line_str.startswith('#'):
                continue
            parts = line_str.split()
            key = parts[0].upper()
            if key == 'FIELDS':
                fields = parts[1:]
            elif key == 'SIZE':
                sizes = [int(x) for x in parts[1:]]
            elif key == 'TYPE':
                types = parts[1:]
            elif key == 'COUNT':
                counts = [int(x) for x in parts[1:]]
            elif key == 'WIDTH':
                width = int(parts[1])
            elif key == 'HEIGHT':
                height = int(parts[1])
            elif key == 'POINTS':
                points_count = int(parts[1])
            elif key == 'DATA':
                data_format = parts[1].lower()
                break
        if not counts:
            counts = [1] * len(fields)
        if points_count == 0:
            points_count = width * height

        if data_format == 'ascii':
            raw = f.read().decode('utf-8', errors='ignore')
            lines = [l for l in raw.strip().split('\n') if l.strip()]
            data = np.array([list(map(float, l.split())) for l in lines], dtype=np.float64)
            col_idx, col = {}, 0
            for fname, fcount in zip(fields, counts):
                col_idx[fname] = col
                col += fcount
            x = data[:, col_idx['x']]
            y = data[:, col_idx['y']]
            z = data[:, col_idx['z']]
            intensity = data[:, col_idx['intensity']] if 'intensity' in col_idx else np.zeros(len(data))
            points = np.stack([x, y, z, intensity], axis=1).astype(np.float32)
        elif data_format == 'binary':
            offset, field_offsets = 0, {}
            for fname, fsize, fcount in zip(fields, sizes, counts):
                field_offsets[fname] = (offset, fsize, fcount)
                offset += fsize * fcount
            point_step = offset
            buf = f.read(points_count * point_step)
            dtype_fields = []
            for fname, fsize, ftype, fcount in zip(fields, sizes, types, counts):
                np_type = _TYPE_MAP.get((ftype.upper(), fsize), 'f4')
                dtype_fields.append((fname, np_type, fcount) if fcount > 1 else (fname, np_type))
            dt = np.dtype(dtype_fields)
            arr = np.frombuffer(buf, dtype=dt, count=points_count)
            names = arr.dtype.names
            x = arr['x'].astype(np.float32)
            y = arr['y'].astype(np.float32)
            z = arr['z'].astype(np.float32)
            intensity = arr['intensity'].astype(np.float32) if 'intensity' in names else np.zeros(points_count, dtype=np.float32)
            points = np.stack([x, y, z, intensity], axis=1).astype(np.float32)
        else:
            raise NotImplementedError(f"지원 안 하는 DATA 포맷: {data_format}")
    return points


def pack_rgb_float(r, g, b):
    """PCL 표준: RGB를 4바이트로 패킹 후 float으로 재해석."""
    packed = (np.uint32(r) << 16) | (np.uint32(g) << 8) | np.uint32(b)
    return packed.astype(np.uint32).view(np.float32)


def write_pcd_xyzi_rgb(path, points_xyzi, rgb_uint8, binary=True):
    """points_xyzi: (N,4) x,y,z,intensity / rgb_uint8: (N,3) uint8 (R,G,B)"""
    n = len(points_xyzi)
    rgb_packed = pack_rgb_float(rgb_uint8[:, 0], rgb_uint8[:, 1], rgb_uint8[:, 2])

    header = (
        "# .PCD v0.7 - Point Cloud Data file format\n"
        "VERSION 0.7\n"
        "FIELDS x y z intensity rgb\n"
        "SIZE 4 4 4 4 4\n"
        "TYPE F F F F F\n"
        "COUNT 1 1 1 1 1\n"
        f"WIDTH {n}\n"
        "HEIGHT 1\n"
        "VIEWPOINT 0 0 0 1 0 0 0\n"
        f"POINTS {n}\n"
        f"DATA {'binary' if binary else 'ascii'}\n"
    )

    with open(path, 'wb') as f:
        f.write(header.encode('utf-8'))
        if binary:
            out = np.zeros(n, dtype=[('x', 'f4'), ('y', 'f4'), ('z', 'f4'),
                                      ('intensity', 'f4'), ('rgb', 'f4')])
            out['x'], out['y'], out['z'] = points_xyzi[:, 0], points_xyzi[:, 1], points_xyzi[:, 2]
            out['intensity'] = points_xyzi[:, 3]
            out['rgb'] = rgb_packed
            f.write(out.tobytes())
        else:
            lines = []
            for i in range(n):
                lines.append(f"{points_xyzi[i,0]} {points_xyzi[i,1]} {points_xyzi[i,2]} "
                              f"{points_xyzi[i,3]} {rgb_packed[i]}")
            f.write(('\n'.join(lines) + '\n').encode('utf-8'))
