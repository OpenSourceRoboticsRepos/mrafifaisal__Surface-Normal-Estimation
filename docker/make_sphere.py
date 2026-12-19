"""Generate the paper's Table III sphere test case as files for the CLI test mode.

Scene as in App::DrawSceneSphere (app.cpp) and the default Camera (camera.hpp):
camera at z=5 looking at the origin, fovy 60 deg, sphere of radius 1.4 centred at
z=2 (3 units from the camera), backdrop plane at z=1 (4 units from the camera),
stereo baseline 0.3, resolution 1024x1024. Disparities are computed analytically
by ray casting; N(0, sigma) noise is added. Ground-truth normals use the 3F2N
convention of the bundled tests (camera frame, x right, y down, z forward,
encoded as (n + 1) / 2 in a 16-bit RGB PNG); the mask covers the sphere only.

usage: make_sphere.py <out_dir> <sigma> [<sigma> ...]
"""
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image

RES = 1024
FOVY = np.radians(60.0)
BASELINE = 0.3
CAM_TO_CENTER = 3.0
RADIUS = 1.4
CAM_TO_PLANE = 4.0
SEED = 12345


def write_png16(path, rgb):
    """Write an HxWx3 uint16 array as a 16-bit RGB PNG (Pillow cannot)."""
    h, w, _ = rgb.shape
    rows = np.zeros((h, 1 + w * 6), dtype=np.uint8)
    rows[:, 1:] = rgb.astype(">u2").view(np.uint8).reshape(h, w * 6)

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n")
        fh.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0)))
        fh.write(chunk(b"IDAT", zlib.compress(rows.tobytes(), 6)))
        fh.write(chunk(b"IEND", b""))


def render():
    f = (RES / 2.0) / np.tan(FOVY / 2.0)
    c = RES / 2.0
    v, u = np.mgrid[0:RES, 0:RES].astype(np.float64)
    rays = np.stack([(u + 0.5 - c) / f, (v + 0.5 - c) / f, np.ones_like(u)], -1)
    rays /= np.linalg.norm(rays, axis=-1, keepdims=True)
    center = np.array([0.0, 0.0, CAM_TO_CENTER])
    b = rays @ center
    disc = b * b - (center @ center - RADIUS * RADIUS)
    hit = disc >= 0
    t_sphere = np.where(hit, b - np.sqrt(np.maximum(disc, 0.0)), np.inf)
    t_plane = CAM_TO_PLANE / rays[..., 2]
    sphere = hit & (t_sphere < t_plane)
    t = np.where(sphere, t_sphere, t_plane)
    pts = rays * t[..., None]
    normals = np.where(sphere[..., None], (pts - center) / RADIUS,
                       np.array([0.0, 0.0, -1.0]))
    disparity = f * BASELINE / pts[..., 2]
    return f, c, disparity, normals, sphere


def main():
    out = sys.argv[1]
    sigmas = [float(s) for s in sys.argv[2:]]
    os.makedirs(out, exist_ok=True)
    f, c, disparity, normals, mask = render()
    with open(os.path.join(out, "sphere.calib"), "w", encoding="ascii") as fh:
        # baseline, principal point, resolution, fx, fy, doffs (calibration.cpp)
        fh.write(f"{BASELINE * 1000:.1f}\n{c} {c}\n{RES} {RES}\n{f:.6f}\n{f:.6f}\n0\n")
    enc = np.round((normals + 1.0) / 2.0 * 65535.0).astype(np.uint16)
    write_png16(os.path.join(out, "sphere_normal.png"), enc)
    Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(out, "sphere_mask.png"))
    rng = np.random.default_rng(SEED)
    for s in sigmas:
        noisy = disparity + rng.normal(0.0, s, disparity.shape)
        Image.fromarray(noisy.astype(np.float32)).save(os.path.join(out, f"sphere_disp_{s:g}.tiff"))
    print(f"[sphere] f={f:.3f}px sphere_px={int(mask.sum())} "
          f"disp_range={disparity.min():.2f}..{disparity.max():.2f}px sigmas={sigmas}")


if __name__ == "__main__":
    main()
