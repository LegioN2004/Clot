#!/usr/bin/env python3
"""Rootless X11/Xvfb screenshot & interaction helper for Clot Desktop Round 2 QA."""

import ctypes
import json
import os
import struct
import subprocess
import sys
import time
from PIL import Image


class XImage(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_int),
        ("height", ctypes.c_int),
        ("xoffset", ctypes.c_int),
        ("format", ctypes.c_int),
        ("data", ctypes.c_void_p),
        ("byte_order", ctypes.c_int),
        ("bitmap_unit", ctypes.c_int),
        ("bitmap_bit_order", ctypes.c_int),
        ("bitmap_pad", ctypes.c_int),
        ("depth", ctypes.c_int),
        ("bytes_per_line", ctypes.c_int),
        ("bits_per_pixel", ctypes.c_int),
        ("red_mask", ctypes.c_ulong),
        ("green_mask", ctypes.c_ulong),
        ("blue_mask", ctypes.c_ulong),
        ("obdata", ctypes.c_void_p),
        ("create_image", ctypes.c_void_p),
        ("destroy_image", ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p)),
    ]


ZPIXMAP = 2
ALL_PLANES = ctypes.c_ulong(0xFFFFFFFFFFFFFFFF)


def xdotool_geo(wid: str) -> tuple[int, int]:
    out = subprocess.check_output(
        ["xdotool", "getwindowgeometry", "--shell", wid],
        env={**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":99")},
        text=True,
    )
    vals = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k] = int(v)
    return vals["WIDTH"], vals["HEIGHT"]


def capture_window(wid_str: str, out_path: str) -> tuple[int, int]:
    wid = int(wid_str)
    w, h = xdotool_geo(wid_str)
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x11.XGetImage.restype = ctypes.POINTER(XImage)
    x11.XGetImage.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
        ctypes.c_uint,
        ctypes.c_ulong,
        ctypes.c_int,
    ]
    disp = x11.XOpenDisplay(os.environ.get("DISPLAY", ":99").encode())
    if not disp:
        raise RuntimeError("XOpenDisplay failed")
    try:
        img_ptr = x11.XGetImage(disp, wid, 0, 0, w, h, ALL_PLANES, ZPIXMAP)
        if not img_ptr:
            raise RuntimeError(f"XGetImage failed for wid={wid_str} ({w}x{h})")
        try:
            xi = img_ptr.contents
            if xi.bits_per_pixel != 32:
                raise RuntimeError(f"Unsupported bpp={xi.bits_per_pixel}")
            nbytes = xi.bytes_per_line * xi.height
            buf = ctypes.string_at(xi.data, nbytes)
            im = Image.frombytes(
                "RGB", (xi.width, xi.height), buf, "raw", "BGRX", xi.bytes_per_line, 1
            )
            im.save(out_path)
            return xi.width, xi.height
        finally:
            xi.destroy_image(img_ptr)
    finally:
        x11.XCloseDisplay(disp)


def wait_for_window(title_substr: str, timeout_s: float = 10.0) -> str:
    deadline = time.time() + timeout_s
    env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":99")}
    while time.time() < deadline:
        r = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", title_substr],
            env=env,
            capture_output=True,
            text=True,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip().splitlines()[-1]
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for window matching {title_substr!r}")


def make_gguf(arch: str, payload_len: int) -> bytes:
    b = bytearray(b"GGUF")
    b += struct.pack("<IQQ", 3, 0, 1)
    k = b"general.architecture"
    b += struct.pack("<Q", len(k)) + k
    b += struct.pack("<I", 8)
    a = arch.encode()
    b += struct.pack("<Q", len(a)) + a
    while len(b) % 32 != 0:
        b.append(0)
    b += b"\x42" * payload_len
    return bytes(b)


def setup_synthetic_fixture(root: str) -> tuple[str, str, str]:
    models = os.path.join(root, "my models", "日本語 dir")
    cfg_dir = os.path.join(root, "cfg")
    state_dir = os.path.join(root, "state")
    os.makedirs(models, exist_ok=True)
    os.makedirs(cfg_dir, exist_ok=True)
    os.makedirs(state_dir, exist_ok=True)
    p1 = os.path.join(models, "alpha model.gguf")
    p2 = os.path.join(models, "alpha duplicate.gguf")
    ph = os.path.join(models, "alpha hardlink.gguf")
    p3 = os.path.join(models, "qwen2-7b-00001-of-00002.gguf")
    p4 = os.path.join(models, "qwen2-7b-00002-of-00002.gguf")
    pbad = os.path.join(models, "corrupt header.gguf")
    with open(p1, "wb") as f:
        f.write(make_gguf("llama", 4096))
    with open(p2, "wb") as f:
        f.write(make_gguf("llama", 4096))
    os.link(p1, ph)
    with open(p3, "wb") as f:
        f.write(make_gguf("qwen2", 8192))
    with open(p4, "wb") as f:
        f.write(make_gguf("qwen2", 4096))
    with open(pbad, "wb") as f:
        f.write(b"NOTGGUF")
    cfg = os.path.join(cfg_dir, "config.json")
    idx = os.path.join(state_dir, "index.json")
    with open(cfg, "w") as f:
        json.dump({"schema_version": 1, "custom_dirs": [models]}, f)
    return cfg, idx, models


def xdo(*args: str) -> None:
    env = {**os.environ, "DISPLAY": os.environ.get("DISPLAY", ":99")}
    subprocess.run(["xdotool", *args], env=env, check=True)


def click_rel(wid: str, x: int, y: int, wait_s: float = 0.6) -> None:
    xdo("mousemove", "--window", wid, str(x), str(y), "click", "1")
    time.sleep(wait_s)


def pixel_stats(path: str) -> str:
    im = Image.open(path)
    ext = im.getextrema()
    colors = im.getcolors(maxcolors=2_000_000)
    uniq = len(colors) if colors is not None else ">2M"
    return f"size={im.size} unique_colors={uniq} extrema={ext}"


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "capture":
        wid, out = sys.argv[2], sys.argv[3]
        w, h = capture_window(wid, out)
        print(f"captured {out} ({w}x{h}) {pixel_stats(out)}")
    elif mode == "fixture":
        cfg, idx, models = setup_synthetic_fixture(sys.argv[2])
        print(f"CFG={cfg}\nIDX={idx}\nMODELS={models}")
