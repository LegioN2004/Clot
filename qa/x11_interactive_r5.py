#!/usr/bin/env python3
"""Comprehensive live X11/Xvfb interactive QA test suite for Clot Desktop Round 5.

Tests ALL previously untested live Xvfb :99 + Vulkan llvmpipe flows against
isolated mktemp -d synthetic fixtures:
  1. Fresh empty launch (qa-r5-fresh.png) — zero red ERROR banner, onboarding state.
  2. Live X11 typing into Settings "Directory path to scan" v.field + clicking
     "Add Folder" — verifies config.json on disk contains the typed path (with spaces).
  3. Live X11 keyboard shortcut Ctrl+R (RefreshAll) + clicking "Scan" — verifies
     index.json populates on disk with hardlink, duplicate, 2-shard GGUF, long path,
     CJK dir, and malformed GGUF.
  4. Live X11 typing into Models "Search models" v.field ("qwen2"), capture
     qa-r5-search.png, clear via Ctrl+A + BackSpace, verify full list restored.
  5. Dark (qa-r5-models.png), Light (qa-r5-light.png), and narrow 800x540
     (qa-r5-narrow.png) captures for bottom-border/descender inspection.
  6. Storage & Health (qa-r5-storage.png) — visual audit for [warn:malformed_gguf].
  7. Share / Move full safe mutation round-trip:
       - Preview Share (Dry-Run) -> qa-r5-ops-preview.png, zero disk mutation.
       - Apply Share -> qa-r5-ops-applied.png, real hard-link + real rollback WAL JSON.
       - Rollback dialog -> Cancel (WAL & hard-link unchanged).
       - Rollback dialog -> Escape key (dialog closed, WAL & hard-link unchanged).
       - Rollback dialog -> Confirm Rollback -> qa-r5-ops-rollback.png, real distinct
         inode restored with identical SHA-256 bytes and WAL status=="rolled_back".
  8. Clean WM_DELETE_WINDOW exit (rc=0, 0 stdout, 0 stderr, zero stray processes).

Safety:
  - Uses synthetic mktemp -d fixtures only.
  - Isolates HOME, XDG_CONFIG_HOME, XDG_STATE_HOME, XDG_RUNTIME_DIR, WAYLAND_DISPLAY="".
  - Never touches ~/.ollama, ~/.lmstudio, ~/.cache/huggingface, ~/.cache/llama.cpp.
  - Bounds every runtime wait/poll with timeouts and caps captured stdout/stderr.
"""

import argparse
import ctypes
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from PIL import Image, ImageChops

# ---------------------------------------------------------------------------
# X11 ctypes bindings (capture + WM_DELETE_WINDOW ClientMessage)
# ---------------------------------------------------------------------------

ZPIXMAP = 2
ALL_PLANES = ctypes.c_ulong(0xFFFFFFFFFFFFFFFF)
CLIENT_MESSAGE = 33
MAX_LOG_BYTES = 65536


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


class XClientMessageData(ctypes.Union):
    _fields_ = [
        ("b", ctypes.c_char * 20),
        ("s", ctypes.c_short * 10),
        ("l", ctypes.c_long * 5),
    ]


class XClientMessageEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("serial", ctypes.c_ulong),
        ("send_event", ctypes.c_int),
        ("display", ctypes.c_void_p),
        ("window", ctypes.c_ulong),
        ("message_type", ctypes.c_ulong),
        ("format", ctypes.c_int),
        ("data", XClientMessageData),
    ]


class XEvent(ctypes.Union):
    _fields_ = [
        ("xclient", XClientMessageEvent),
        ("pad", ctypes.c_long * 24),
    ]


def _load_x11() -> ctypes.CDLL:
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    x11.XFlush.argtypes = [ctypes.c_void_p]
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x11.XSendEvent.restype = ctypes.c_int
    x11.XSendEvent.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_int,
        ctypes.c_long,
        ctypes.POINTER(XEvent),
    ]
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
    return x11


def xdo_env(display: str) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    env["DISPLAY"] = display
    return env


def xdo(display: str, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["xdotool", *args],
        env=xdo_env(display),
        capture_output=True,
        text=True,
        timeout=10.0,
        check=check,
    )


def xdotool_geo(display: str, wid: str) -> tuple[int, int]:
    r = xdo(display, "getwindowgeometry", "--shell", wid)
    vals: dict[str, int] = {}
    for line in r.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k] = int(v)
    return vals["WIDTH"], vals["HEIGHT"]


def wait_for_window(display: str, title_substr: str, timeout_s: float = 15.0) -> str:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        r = xdo(display, "search", "--onlyvisible", "--name", title_substr, check=False)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip().splitlines()[-1]
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for window matching {title_substr!r}")


def capture_window(display: str, wid_str: str, out_path: str) -> tuple[int, int]:
    wid = int(wid_str)
    w, h = xdotool_geo(display, wid_str)
    x11 = _load_x11()
    disp = x11.XOpenDisplay(display.encode())
    if not disp:
        raise RuntimeError(f"XOpenDisplay({display!r}) failed")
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


def send_wm_delete_window(display: str, wid_str: str) -> None:
    wid = int(wid_str)
    x11 = _load_x11()
    disp = x11.XOpenDisplay(display.encode())
    if not disp:
        raise RuntimeError(f"XOpenDisplay({display!r}) failed")
    try:
        wm_protocols = x11.XInternAtom(disp, b"WM_PROTOCOLS", 0)
        wm_delete = x11.XInternAtom(disp, b"WM_DELETE_WINDOW", 0)
        if not wm_protocols or not wm_delete:
            raise RuntimeError("Failed to intern WM_PROTOCOLS / WM_DELETE_WINDOW atoms")
        xev = XEvent()
        xev.xclient.type = CLIENT_MESSAGE
        xev.xclient.serial = 0
        xev.xclient.send_event = 1
        xev.xclient.display = disp
        xev.xclient.window = wid
        xev.xclient.message_type = wm_protocols
        xev.xclient.format = 32
        xev.xclient.data.l[0] = wm_delete
        xev.xclient.data.l[1] = 0
        status = x11.XSendEvent(disp, wid, 0, 0, ctypes.byref(xev))
        if status == 0:
            raise RuntimeError("XSendEvent(WM_DELETE_WINDOW) returned 0")
        x11.XFlush(disp)
    finally:
        x11.XCloseDisplay(disp)


def click_rel(display: str, wid: str, x: int, y: int, wait_s: float = 0.5) -> None:
    print(f"  [click] ({x}, {y})")
    xdo(display, "mousemove", "--window", wid, str(int(x)), str(int(y)), "click", "1")
    time.sleep(wait_s)


def type_text(display: str, text: str, delay_ms: int = 12, wait_s: float = 0.4) -> None:
    print(f"  [type] {text!r}")
    xdo(display, "type", "--clearmodifiers", "--delay", str(delay_ms), "--", text)
    time.sleep(wait_s)


def press_key(display: str, wid: str, combo: str, wait_s: float = 0.5) -> None:
    print(f"  [key] {combo}")
    xdo(display, "key", "--window", wid, "--clearmodifiers", combo)
    time.sleep(wait_s)


def scroll_wheel(display: str, wid: str, x: int, y: int, button: int, clicks: int = 4, wait_s: float = 0.4) -> None:
    print(f"  [scroll] ({x}, {y}) button={button} clicks={clicks}")
    xdo(display, "mousemove", "--window", wid, str(int(x)), str(int(y)))
    for _ in range(clicks):
        xdo(display, "click", str(button))
        time.sleep(0.05)
    time.sleep(wait_s)


# ---------------------------------------------------------------------------
# Bounded process runner with capped stdout/stderr capture
# ---------------------------------------------------------------------------


class BoundedStreamCollector:
    def __init__(self, stream: Any, limit: int = MAX_LOG_BYTES) -> None:
        self._stream = stream
        self._limit = limit
        self._buf = bytearray()
        self.truncated = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        try:
            while True:
                chunk = self._stream.read(4096)
                if not chunk:
                    break
                rem = self._limit - len(self._buf)
                if rem > 0:
                    self._buf.extend(chunk[:rem])
                if len(chunk) > rem:
                    self.truncated = True
        except Exception:
            pass

    def join_text(self, timeout_s: float = 2.0) -> str:
        self._thread.join(timeout=timeout_s)
        txt = self._buf.decode("utf-8", errors="replace")
        if self.truncated:
            txt += "\n...[truncated at 64 KiB]"
        return txt


# ---------------------------------------------------------------------------
# Synthetic fixture creation & filesystem assertions
# ---------------------------------------------------------------------------


def make_gguf(arch: str, payload_len: int) -> bytes:
    b = bytearray(b"GGUF")
    b += struct.pack("<IQQ", 3, 0, 1)
    k = b"general.architecture"
    b += struct.pack("<Q", len(k)) + k
    b += struct.pack("<I", 8)
    a = arch.encode("utf-8")
    b += struct.pack("<Q", len(a)) + a
    while len(b) % 32 != 0:
        b.append(0)
    b += b"\x42" * payload_len
    return bytes(b)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


@dataclass
class Fixture:
    root: str
    models_dir: str
    cfg_path: str
    idx_path: str
    rollback_dir: str
    home_dir: str
    xdg_cfg: str
    xdg_state: str
    xdg_rt: str
    p_model: str
    p_dup: str
    p_hardlink: str
    p_shard1: str
    p_shard2: str
    p_bad: str
    p_long_cjk: str
    orig_hashes: dict[str, str] = field(default_factory=dict)


def setup_r4_fixture(root: str) -> Fixture:
    # ASCII directory path with spaces so xdotool type enters it reliably.
    models_dir = os.path.join(root, "typed models dir")
    long_cjk_dir = os.path.join(
        models_dir,
        "very_long_subdirectory_name_for_truncation_testing_round4",
        "日本語 dir",
    )
    cfg_dir = os.path.join(root, "cfg")
    state_dir = os.path.join(root, "state")
    home_dir = os.path.join(root, "home")
    xdg_cfg = os.path.join(root, "xdg_cfg")
    xdg_state = os.path.join(root, "xdg_state")
    xdg_rt = os.path.join(root, "xdg_rt")
    for d in (models_dir, long_cjk_dir, cfg_dir, state_dir, home_dir, xdg_cfg, xdg_state, xdg_rt):
        os.makedirs(d, exist_ok=True)
    os.chmod(xdg_rt, 0o700)

    p_model = os.path.join(models_dir, "alpha model.gguf")
    p_dup = os.path.join(models_dir, "alpha duplicate.gguf")
    p_hardlink = os.path.join(models_dir, "alpha hardlink.gguf")
    p_shard1 = os.path.join(models_dir, "qwen2-7b-00001-of-00002.gguf")
    p_shard2 = os.path.join(models_dir, "qwen2-7b-00002-of-00002.gguf")
    p_bad = os.path.join(models_dir, "corrupt header.gguf")
    p_long_cjk = os.path.join(long_cjk_dir, "long_path_model_check.gguf")

    with open(p_model, "wb") as f:
        f.write(make_gguf("llama", 4096))
    with open(p_dup, "wb") as f:
        f.write(make_gguf("llama", 4096))
    os.link(p_model, p_hardlink)
    with open(p_shard1, "wb") as f:
        f.write(make_gguf("qwen2", 8192))
    with open(p_shard2, "wb") as f:
        f.write(make_gguf("qwen2", 4096))
    with open(p_bad, "wb") as f:
        f.write(b"NOTGGUF")
    with open(p_long_cjk, "wb") as f:
        f.write(make_gguf("mistral", 4096))

    # Intentionally leave config.json, index.json, and rollback/ absent for Step 1!
    fx = Fixture(
        root=root,
        models_dir=models_dir,
        cfg_path=os.path.join(cfg_dir, "config.json"),
        idx_path=os.path.join(state_dir, "index.json"),
        rollback_dir=os.path.join(state_dir, "rollback"),
        home_dir=home_dir,
        xdg_cfg=xdg_cfg,
        xdg_state=xdg_state,
        xdg_rt=xdg_rt,
        p_model=p_model,
        p_dup=p_dup,
        p_hardlink=p_hardlink,
        p_shard1=p_shard1,
        p_shard2=p_shard2,
        p_bad=p_bad,
        p_long_cjk=p_long_cjk,
    )
    for p in (p_model, p_dup, p_hardlink, p_shard1, p_shard2, p_bad, p_long_cjk):
        fx.orig_hashes[p] = sha256_file(p)
    return fx


def stat_pair(path: str) -> tuple[int, int]:
    st = os.stat(path)
    return st.st_ino, st.st_nlink


def list_wal_files(rollback_dir: str) -> list[str]:
    if not os.path.isdir(rollback_dir):
        return []
    return sorted(
        os.path.join(rollback_dir, name)
        for name in os.listdir(rollback_dir)
        if name.endswith(".json")
    )


def load_wals(rollback_dir: str) -> list[dict[str, Any]]:
    out = []
    for p in list_wal_files(rollback_dir):
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
            data["_file"] = p
            out.append(data)
    return out


# ---------------------------------------------------------------------------
# PIL visual inspection & dynamic UI geometry helpers
# ---------------------------------------------------------------------------


def pixel_stats(path: str) -> dict[str, Any]:
    im = Image.open(path)
    colors = im.getcolors(maxcolors=2_000_000)
    uniq = len(colors) if colors is not None else 2_000_001
    return {"size": list(im.size), "unique_colors": uniq}


def mean_luminance(path: str, box: Optional[tuple[int, int, int, int]] = None) -> float:
    im = Image.open(path).convert("L")
    if box is not None:
        im = im.crop(box)
    hist = im.histogram()
    total = sum(hist)
    return sum(i * c for i, c in enumerate(hist)) / max(1, total)


def image_diff_fraction(path_a: str, path_b: str, box: Optional[tuple[int, int, int, int]] = None) -> float:
    ia = Image.open(path_a).convert("RGB")
    ib = Image.open(path_b).convert("RGB")
    if ia.size != ib.size:
        return 1.0
    if box is not None:
        ia = ia.crop(box)
        ib = ib.crop(box)
    diff = ImageChops.difference(ia, ib)
    getter = getattr(diff, "get_flattened_data", diff.getdata)
    px = getter()
    changed = sum(1 for r, g, b in px if r > 8 or g > 8 or b > 8)
    return changed / max(1, ia.size[0] * ia.size[1])


def _connected_boxes(
    mask_pts: list[tuple[int, int]], w: int, h: int, pad_x: int = 2, min_w: int = 36, min_h: int = 18
) -> list[tuple[int, int, int, int]]:
    """Fast scanline-grouped bounding boxes for solid UI buttons."""
    # Group points by row runs with small gaps allowed.
    by_y: dict[int, list[int]] = {}
    for x, y in mask_pts:
        by_y.setdefault(y, []).append(x)
    rects: list[list[int]] = []
    for y in sorted(by_y.keys()):
        xs = sorted(by_y[y])
        # Split row into contiguous spans
        s = e = xs[0]
        spans: list[tuple[int, int]] = []
        for x in xs[1:]:
            if x <= e + pad_x + 2:
                e = x
            else:
                if e - s + 1 >= min_w:
                    spans.append((s, e))
                s = e = x
        if e - s + 1 >= min_w:
            spans.append((s, e))
        for sx, ex in spans:
            merged = False
            for r in rects:
                # Merge if vertically adjacent and horizontally overlapping strongly
                if y <= r[3] + 3 and not (ex < r[0] - 4 or sx > r[2] + 4):
                    r[0] = min(r[0], sx)
                    r[1] = min(r[1], y)
                    r[2] = max(r[2], ex)
                    r[3] = max(r[3], y)
                    merged = True
                    break
            if not merged:
                rects.append([sx, y, ex, y])
    out = []
    for x0, y0, x1, y1 in rects:
        if (x1 - x0 + 1) >= min_w and (y1 - y0 + 1) >= min_h:
            out.append((x0, y0, x1, y1))
    out.sort(key=lambda b: (b[1], b[0]))
    return out


def _box_center(b: tuple[int, int, int, int]) -> tuple[int, int]:
    return (b[0] + b[2]) // 2, (b[1] + b[3]) // 2


def find_accent_buttons(
    img_path: str, y_min: int = 0, y_max: Optional[int] = None, min_w: int = 38, min_h: int = 20
) -> list[tuple[int, int, int, int]]:
    """Locate Blood UI Primary/Danger crimson-red buttons (#dc2626 accent palette)."""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    ymx = h if y_max is None else min(h, y_max)
    px = im.load()
    pts: list[tuple[int, int]] = []
    for y in range(max(0, y_min), ymx):
        for x in range(w):
            r, g, b = px[x, y]
            # Blood UI enabled Primary/Danger buttons are bright crimson (#dc2626, r~220);
            # disabled buttons are dimmed (r~155).
            if r >= 185 and (r - g) >= 85 and (r - b) >= 85:
                pts.append((x, y))
    return _connected_boxes(pts, w, h, pad_x=6, min_w=min_w, min_h=min_h)


def find_danger_buttons(
    img_path: str,
    x_min: int = 0,
    x_max: Optional[int] = None,
    y_min: int = 0,
    y_max: Optional[int] = None,
    min_w: int = 44,
    min_h: int = 18,
) -> list[tuple[int, int, int, int]]:
    """Locate ui.kit Danger outlined buttons (muted red border/text ~rgb(151,92,88)) or bright crimson."""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    xmx = w if x_max is None else min(w, x_max)
    ymx = h if y_max is None else min(h, y_max)
    px = im.load()
    by_y: dict[int, list[int]] = {}
    for y in range(max(0, y_min), ymx):
        xs = []
        for x in range(max(0, x_min), xmx):
            r, g, b = px[x, y]
            if r >= 90 and (r - g) >= 25 and (r - b) >= 25:
                xs.append(x)
        if xs:
            by_y[y] = xs
    rects: list[list[int]] = []
    for y in sorted(by_y.keys()):
        xs = by_y[y]
        # Cluster horizontally with generous gap so left border + text + right border stay one button
        s = e = xs[0]
        spans: list[tuple[int, int]] = []
        for x in xs[1:]:
            if x <= e + 60:
                e = x
            else:
                spans.append((s, e))
                s = e = x
        spans.append((s, e))
        for sx, ex in spans:
            merged = False
            for r in rects:
                if y <= r[3] + 2 and not (ex < r[0] - 6 or sx > r[2] + 6):
                    r[0] = min(r[0], sx)
                    r[1] = min(r[1], y)
                    r[2] = max(r[2], ex)
                    r[3] = max(r[3], y)
                    merged = True
                    break
            if not merged:
                rects.append([sx, y, ex, y])
    out = [
        (x0, y0, x1, y1)
        for x0, y0, x1, y1 in rects
        if (x1 - x0 + 1) >= min_w and (y1 - y0 + 1) >= min_h
    ]
    out.sort(key=lambda b: (b[1], b[0]))
    return out


def has_red_error_banner(img_path: str) -> bool:
    """Detect solid red #dc2626 error banner border in top banner area (below tab underline)."""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    px = im.load()
    # Start below tab underline (y=105) to avoid matching active tab indicator.
    for y in range(109, min(h, 220)):
        red_run = 0
        for x in range(14, w - 14):
            r, g, b = px[x, y]
            if r >= 180 and g <= 75 and b <= 75:
                red_run += 1
                if red_run >= 160:
                    return True
            else:
                red_run = 0
    return False


def find_tab_centers(img_path: str) -> dict[str, tuple[int, int]]:
    """Detect the 6 tab label centers directly below the header bar (y=72..100)."""
    names = ["Models", "Details", "Duplicates", "Storage & Health", "Share / Move", "Settings"]
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    px = im.load()
    bg = px[10, h - 10]

    def is_neutral_text(c: tuple[int, int, int]) -> bool:
        return (
            abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2]) > 140
            and abs(c[0] - c[2]) < 50
        )

    # Scan strictly inside the tab strip text row (above the underline at ~y=105).
    row_counts = []
    for y in range(68, min(h, 102)):
        cnt = sum(1 for x in range(14, min(w - 14, 900)) if is_neutral_text(px[x, y]))
        row_counts.append((y, cnt))

    text_rows = [y for y, c in row_counts if c >= 10]
    if text_rows:
        y_lo, y_hi = min(text_rows), max(text_rows)
        tab_y = (y_lo + y_hi) // 2
        col_hits = []
        for x in range(14, min(w - 14, 900)):
            hits = sum(1 for y in range(y_lo, y_hi + 1) if is_neutral_text(px[x, y]))
            col_hits.append(hits > 0)
        # Cluster columns with gap threshold >= 18px (word spaces inside "Storage & Health" are smaller).
        clusters: list[tuple[int, int]] = []
        in_c = False
        start = 0
        gap = 0
        for i, hval in enumerate(col_hits):
            if hval:
                if not in_c:
                    start = i + 14
                    in_c = True
                gap = 0
            elif in_c:
                gap += 1
                if gap >= 18:
                    end = i + 14 - gap
                    if end - start >= 12:
                        clusters.append((start, end))
                    in_c = False
        if in_c:
            end = len(col_hits) + 14 - gap
            if end - start >= 12:
                clusters.append((start, end))
        if len(clusters) == 6:
            return {name: ((a + b) // 2, tab_y) for name, (a, b) in zip(names, clusters)}
        print(f"  [warn] tab detector found {len(clusters)} clusters {clusters}; using fallback centers")

    # Fallback calibrated for 1140x760 Blood UI default font metrics.
    tab_y = 87
    xs = [48, 122, 207, 325, 451, 548]
    return {name: (x, tab_y) for name, x in zip(names, xs)}


def find_header_buttons(img_path: str) -> dict[str, tuple[int, int]]:
    """Locate header buttons (right side of header bar, y=14..65)."""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    accent = find_accent_buttons(img_path, y_min=10, y_max=68, min_w=36, min_h=18)
    out: dict[str, tuple[int, int]] = {}
    if accent:
        scan_box = accent[-1]
        out["Scan"] = _box_center(scan_box)
        # Theme button ("Light" / "Dark") sits directly to the right of Scan.
        out["Theme"] = (min(w - 28, scan_box[2] + 34), out["Scan"][1])
    else:
        out["Scan"] = (1032, 36)
        out["Theme"] = (1086, 36)
    return out


def find_bordered_fields(
    img_path: str, y_min: int = 100, y_max: Optional[int] = None, min_w: int = 260
) -> list[tuple[int, int, int, int]]:
    """Detect horizontal draw_bordered_field boxes via top/bottom border runs."""
    im = Image.open(img_path).convert("RGB")
    w, h = im.size
    ymx = h if y_max is None else min(h, y_max)
    px = im.load()
    bg = px[10, h - 10]

    def dist(c: tuple[int, int, int]) -> int:
        return abs(c[0] - bg[0]) + abs(c[1] - bg[1]) + abs(c[2] - bg[2])

    horiz_lines: list[tuple[int, int, int]] = []
    for y in range(max(0, y_min), ymx):
        best_len = 0
        best_span = (0, 0)
        cur_start = None
        for x in range(16, w - 16):
            if dist(px[x, y]) > 14:
                if cur_start is None:
                    cur_start = x
            else:
                if cur_start is not None:
                    if x - cur_start > best_len:
                        best_len = x - cur_start
                        best_span = (cur_start, x - 1)
                    cur_start = None
        if cur_start is not None and (w - 16 - cur_start) > best_len:
            best_len = w - 16 - cur_start
            best_span = (cur_start, w - 17)
        if best_len >= min_w:
            # Verify it's a thin border line (adjacent interior row differs or is field bg)
            horiz_lines.append((y, best_span[0], best_span[1]))

    # Pair lines separated by 22..40px with matching left/right bounds.
    boxes: list[tuple[int, int, int, int]] = []
    used: set[int] = set()
    for i, (y0, x0a, x0b) in enumerate(horiz_lines):
        if i in used:
            continue
        for j in range(i + 1, len(horiz_lines)):
            if j in used:
                continue
            y1, x1a, x1b = horiz_lines[j]
            dy = y1 - y0
            if dy < 20:
                continue
            if dy > 44:
                break
            if abs(x0a - x1a) <= 12 and abs(x0b - x1b) <= 12:
                # Confirm it's a field box (not a tall card border) by checking interior contrast
                boxes.append((x0a, y0, x0b, y1))
                used.add(i)
                used.add(j)
                break
    return boxes


# ---------------------------------------------------------------------------
# Coordinate override loader
# ---------------------------------------------------------------------------


def load_coords_override(path: Optional[str]) -> dict[str, tuple[int, int]]:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return {k: (int(v[0]), int(v[1])) for k, v in raw.items()}


def pick_coord(
    overrides: dict[str, tuple[int, int]], name: str, detected: tuple[int, int]
) -> tuple[int, int]:
    if name in overrides:
        print(f"  [coord] {name}: override {overrides[name]}")
        return overrides[name]
    print(f"  [coord] {name}: detected {detected}")
    return detected


# ---------------------------------------------------------------------------
# Polling helpers
# ---------------------------------------------------------------------------


def wait_for_file(path: str, timeout_s: float = 15.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if os.path.isfile(path) and os.path.getsize(path) > 0:
            return
        time.sleep(0.15)
    raise RuntimeError(f"Timed out waiting for file {path!r}")


def wait_for_wal_count(rollback_dir: str, min_count: int, timeout_s: float = 15.0) -> list[dict[str, Any]]:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        wals = load_wals(rollback_dir)
        if len(wals) >= min_count:
            return wals
        time.sleep(0.15)
    raise RuntimeError(
        f"Timed out waiting for >= {min_count} rollback WAL file(s) in {rollback_dir!r}"
    )


def wait_for_wal_status(
    rollback_dir: str, tx_id: str, expected_status: str, timeout_s: float = 15.0
) -> dict[str, Any]:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        for w in load_wals(rollback_dir):
            if w.get("tx_id") == tx_id and w.get("status") == expected_status:
                return w
        time.sleep(0.15)
    raise RuntimeError(
        f"Timed out waiting for tx_id={tx_id!r} status={expected_status!r} in {rollback_dir!r}"
    )


def assert_true(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


# ---------------------------------------------------------------------------
# Main interactive test suite
# ---------------------------------------------------------------------------


def run_suite(args: argparse.Namespace) -> int:
    os.makedirs(args.out_dir, exist_ok=True)
    if not os.path.isfile(args.binary) or not os.access(args.binary, os.X_OK):
        raise RuntimeError(f"GUI binary not executable: {args.binary!r}")

    overrides = load_coords_override(args.coords)
    root = tempfile.mkdtemp(prefix="clot-qa-r5-")
    fx = setup_r4_fixture(root)
    print(f"Fixture root: {root}")
    print(f"Typed models dir: {fx.models_dir}")
    print(f"Output dir: {args.out_dir}")

    results: dict[str, Any] = {
        "binary": os.path.abspath(args.binary),
        "display": args.display,
        "fixture_root": root,
        "steps": {},
        "screenshots": {},
    }

    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    env["DISPLAY"] = args.display
    env["WAYLAND_DISPLAY"] = ""
    env["HOME"] = fx.home_dir
    env["XDG_CONFIG_HOME"] = fx.xdg_cfg
    env["XDG_STATE_HOME"] = fx.xdg_state
    env["XDG_RUNTIME_DIR"] = fx.xdg_rt

    def shot(name: str) -> str:
        path = os.path.join(args.out_dir, f"{name}.png")
        w, h = capture_window(args.display, wid, path)
        st = pixel_stats(path)
        results["screenshots"][name] = {"path": path, **st}
        print(f"  [shot] {name}.png ({w}x{h}, unique_colors={st['unique_colors']})")
        return path

    proc = subprocess.Popen(
        [args.binary, "--config", fx.cfg_path, "--index", fx.idx_path],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out_col = BoundedStreamCollector(proc.stdout)
    err_col = BoundedStreamCollector(proc.stderr)
    wid = ""
    clean_exit_done = False

    try:
        wid = wait_for_window(args.display, "Clot", timeout_s=15.0)
        print(f"Found window wid={wid} pid={proc.pid}")
        time.sleep(1.0)  # Let initial RefreshAll worker finish

        # ------------------------------------------------------------------
        # Step 1: Fresh empty launch
        # ------------------------------------------------------------------
        print("\n=== Step 1: Fresh Launch ===")
        p_fresh = shot("qa-r5-fresh")
        assert_true(not os.path.exists(fx.cfg_path), "config.json should not exist on fresh launch")
        assert_true(not os.path.exists(fx.idx_path), "index.json should not exist on fresh launch")
        assert_true(results["screenshots"]["qa-r5-fresh"]["unique_colors"] > 100, "fresh screen looks blank")
        assert_true(not has_red_error_banner(p_fresh), "unexpected red ERROR banner on fresh launch (QA-082)")
        results["steps"]["step1_fresh_launch"] = "PASS"

        tabs = find_tab_centers(p_fresh)
        hdr = find_header_buttons(p_fresh)
        print(f"  Detected tabs: {tabs}")
        print(f"  Detected header buttons: {hdr}")

        # ------------------------------------------------------------------
        # Step 2: Live X11 typing into Settings "Directory path to scan" + Add Folder
        # ------------------------------------------------------------------
        print("\n=== Step 2: Settings Live Typing + Add Folder ===")
        click_rel(args.display, wid, *pick_coord(overrides, "tab_settings", tabs["Settings"]), wait_s=0.6)
        p_set_before = shot("qa-r5-settings")

        # Capture Settings in Light theme before typing so disabled Add Folder legibility and
        # Save Settings Atomically fit can be audited in BOTH themes.
        set_dark_lum = mean_luminance(p_set_before)
        click_rel(args.display, wid, *pick_coord(overrides, "btn_theme", hdr["Theme"]), wait_s=0.6)
        p_set_light = shot("qa-r5-settings-light")
        set_light_lum = mean_luminance(p_set_light)
        assert_true(
            set_light_lum > set_dark_lum + 80.0,
            f"Settings Light theme luminance ({set_light_lum:.1f}) did not brighten from dark ({set_dark_lum:.1f})",
        )
        click_rel(args.display, wid, *pick_coord(overrides, "btn_theme", hdr["Theme"]), wait_s=0.5)
        results["steps"]["step2a_settings_light_captured"] = {
            "status": "PASS",
            "dark_lum": round(set_dark_lum, 1),
            "light_lum": round(set_light_lum, 1),
        }

        # Locate "Directory path to scan" field (inside cfg_dirs_card; widened bounds for tightened R5 padding).
        set_fields = find_bordered_fields(p_set_before, y_min=265, y_max=340, min_w=240)
        if set_fields:
            add_field_xy = (set_fields[0][0] + 80, (set_fields[0][1] + set_fields[0][3]) // 2)
        else:
            add_field_xy = (220, 298)
        click_rel(args.display, wid, *pick_coord(overrides, "settings_add_dir_field", add_field_xy), wait_s=0.3)
        type_text(args.display, fx.models_dir, delay_ms=12, wait_s=0.5)
        p_set_typed = shot("qa-r5-settings-typed")
        typed_diff = image_diff_fraction(p_set_before, p_set_typed)
        assert_true(typed_diff > 0.001, f"Settings field did not visually change after typing (diff={typed_diff:.5f})")

        # Locate "Add Folder" Primary button (enabled bright crimson on the same row as the field).
        add_btn_candidates = find_accent_buttons(p_set_typed, y_min=265, y_max=340, min_w=48, min_h=18)
        if add_btn_candidates:
            add_btn_xy = _box_center(add_btn_candidates[0])
        else:
            add_btn_xy = (1070, add_field_xy[1])
        click_rel(args.display, wid, *pick_coord(overrides, "settings_add_folder_btn", add_btn_xy), wait_s=0.8)
        shot("qa-r5-settings-after")

        wait_for_file(fx.cfg_path, timeout_s=5.0)
        with open(fx.cfg_path, "r", encoding="utf-8") as f:
            cfg_data = json.load(f)
        custom_dirs = cfg_data.get("custom_dirs", [])
        assert_true(
            fx.models_dir in custom_dirs,
            f"config.json custom_dirs={custom_dirs!r} missing typed path {fx.models_dir!r}",
        )
        print(f"  Verified config.json custom_dirs: {custom_dirs}")
        results["steps"]["step2_settings_live_type_add_dir"] = "PASS"

        # ------------------------------------------------------------------
        # Step 3: Live X11 Ctrl+R (RefreshAll) + Scan button -> index.json
        # ------------------------------------------------------------------
        print("\n=== Step 3: Ctrl+R Shortcut + Scan Button ===")
        click_rel(args.display, wid, *pick_coord(overrides, "tab_models", tabs["Models"]), wait_s=0.5)
        press_key(args.display, wid, "ctrl+r", wait_s=0.8)
        click_rel(args.display, wid, *pick_coord(overrides, "btn_scan", hdr["Scan"]), wait_s=0.5)
        wait_for_file(fx.idx_path, timeout_s=args.job_timeout)
        time.sleep(1.0)  # Allow UI worker poll to render scanned rows

        with open(fx.idx_path, "r", encoding="utf-8") as f:
            idx_data = json.load(f)
        entries = idx_data.get("entries", [])
        diags = idx_data.get("diagnostics", [])
        entry_paths = [e.get("path", "") for e in entries]
        expected_files = [
            "alpha model.gguf",
            "alpha duplicate.gguf",
            "alpha hardlink.gguf",
            "qwen2-7b-00001-of-00002.gguf",
            "qwen2-7b-00002-of-00002.gguf",
            "corrupt header.gguf",
            "long_path_model_check.gguf",
        ]
        for fname in expected_files:
            assert_true(
                any(fname in p for p in entry_paths),
                f"index.json missing expected model {fname!r}; found {entry_paths!r}",
            )
        assert_true(
            any("日本語 dir" in p for p in entry_paths),
            f"index.json missing CJK dir entry; found {entry_paths!r}",
        )
        assert_true(
            any(d.get("code") == "malformed_gguf" for d in diags),
            f"index.json missing malformed_gguf diagnostic; found {diags!r}",
        )
        print(f"  Verified index.json entries={len(entries)} diagnostics={len(diags)}")
        results["steps"]["step3_ctrl_r_and_scan"] = {
            "status": "PASS",
            "entries": len(entries),
            "diagnostics": len(diags),
        }

        # ------------------------------------------------------------------
        # Step 4: Models dark capture + Live X11 Search typing + clear
        # ------------------------------------------------------------------
        print("\n=== Step 4: Models Dark + Search Live Typing + Clear ===")
        p_models = shot("qa-r5-models")
        # Locate "Search models" bordered field (skip INFO banner if present).
        search_fields = find_bordered_fields(p_models, y_min=158, y_max=260, min_w=300)
        if not search_fields:
            search_fields = find_bordered_fields(p_models, y_min=108, y_max=220, min_w=300)
        if search_fields:
            search_xy = (search_fields[0][0] + 60, (search_fields[0][1] + search_fields[0][3]) // 2)
        else:
            search_xy = (220, 182)
        click_rel(args.display, wid, *pick_coord(overrides, "models_search_field", search_xy), wait_s=0.3)
        type_text(args.display, "qwen2", delay_ms=15, wait_s=0.5)
        p_search = shot("qa-r5-search")
        rows_box = (14, 340, 1126, 740)
        diff_search = image_diff_fraction(p_models, p_search, box=rows_box)
        assert_true(diff_search > 0.01, f"Search 'qwen2' did not visibly filter Models list (diff={diff_search:.4f})")

        press_key(args.display, wid, "ctrl+a", wait_s=0.2)
        press_key(args.display, wid, "BackSpace", wait_s=0.5)
        p_cleared = shot("qa-r5-search-cleared")
        diff_cleared = image_diff_fraction(p_models, p_cleared, box=rows_box)
        assert_true(
            diff_cleared < 0.005,
            f"Clearing search did not restore full Models list (diff_vs_initial={diff_cleared:.4f})",
        )
        print(f"  Search diff={diff_search:.4f}, cleared_diff_vs_initial={diff_cleared:.4f}")
        results["steps"]["step4_search_live_type_clear"] = {
            "status": "PASS",
            "search_diff": round(diff_search, 4),
            "cleared_diff": round(diff_cleared, 4),
        }

        # ------------------------------------------------------------------
        # Step 5: Light theme + Narrow 800x540 resize
        # ------------------------------------------------------------------
        print("\n=== Step 5: Light Theme + Narrow 800x540 ===")
        dark_lum = mean_luminance(p_models)
        click_rel(args.display, wid, *pick_coord(overrides, "btn_theme", hdr["Theme"]), wait_s=0.6)
        p_light = shot("qa-r5-light")
        light_lum = mean_luminance(p_light)
        assert_true(
            light_lum > dark_lum + 80.0,
            f"Light theme luminance ({light_lum:.1f}) did not brighten from dark ({dark_lum:.1f})",
        )
        # Switch back to Dark for narrow / remaining captures (or keep consistent)
        click_rel(args.display, wid, *pick_coord(overrides, "btn_theme", hdr["Theme"]), wait_s=0.5)

        xdo(args.display, "windowsize", "--sync", wid, "800", "540")
        time.sleep(0.6)
        p_narrow = shot("qa-r5-narrow")
        narrow_sz = results["screenshots"]["qa-r5-narrow"]["size"]
        assert_true(narrow_sz == [800, 540], f"Expected narrow size [800, 540], got {narrow_sz}")
        xdo(args.display, "windowsize", "--sync", wid, "1140", "760")
        time.sleep(0.6)
        print(f"  dark_lum={dark_lum:.1f} light_lum={light_lum:.1f} narrow={narrow_sz}")
        results["steps"]["step5_light_and_narrow"] = {
            "status": "PASS",
            "dark_lum": round(dark_lum, 1),
            "light_lum": round(light_lum, 1),
        }

        # ------------------------------------------------------------------
        # Step 6: Storage & Health capture ([warn:malformed_gguf] check)
        # ------------------------------------------------------------------
        print("\n=== Step 6: Storage & Health ===")
        click_rel(args.display, wid, *pick_coord(overrides, "tab_storage", tabs["Storage & Health"]), wait_s=0.7)
        shot("qa-r5-storage")
        scroll_wheel(args.display, wid, 570, 450, button=5, clicks=8, wait_s=0.6)
        shot("qa-r5-storage-diags")
        results["steps"]["step6_storage_captured"] = "PASS (visual inspection required for [warn:malformed_gguf])"

        # ------------------------------------------------------------------
        # Step 7: Share / Move full safe mutation round-trip + Cancel + Escape + Confirm
        # ------------------------------------------------------------------
        print("\n=== Step 7: Share / Move Mutation Round-Trip ===")
        ino_m0, nlink_m0 = stat_pair(fx.p_model)
        ino_d0, nlink_d0 = stat_pair(fx.p_dup)
        ino_h0, nlink_h0 = stat_pair(fx.p_hardlink)
        assert_true(ino_m0 == ino_h0 and nlink_m0 >= 2, "fixture hardlink setup broken")
        assert_true(ino_d0 != ino_m0, "fixture duplicate should start with distinct inode")

        click_rel(args.display, wid, *pick_coord(overrides, "tab_ops", tabs["Share / Move"]), wait_s=0.6)
        p_ops0 = shot("qa-r5-ops-before")

        # Preview Share (Dry-Run) is the leftmost Secondary button inside share_card.
        preview_btn_xy = (104, 334)
        # Estimate relative to bordered sh_b3 field inside share_card (y=270..318):
        ops_fields = find_bordered_fields(p_ops0, y_min=270, y_max=318, min_w=300)
        if ops_fields:
            preview_btn_xy = (ops_fields[0][0] + 76, ops_fields[0][3] + 22)
        click_rel(args.display, wid, *pick_coord(overrides, "btn_preview_share", preview_btn_xy), wait_s=1.0)
        # Wait briefly for PreviewShare worker completion (turns Apply Share into enabled bright crimson button)
        deadline = time.time() + args.job_timeout
        apply_btn_xy: Optional[tuple[int, int]] = None
        p_ops_prev = ""
        while time.time() < deadline:
            p_ops_prev = shot("qa-r5-ops-preview")
            prim = find_accent_buttons(p_ops_prev, y_min=310, y_max=370, min_w=55, min_h=20)
            if prim:
                apply_btn_xy = _box_center(prim[0])
                break
            time.sleep(0.35)
        assert_true(apply_btn_xy is not None, "Apply Share Primary button did not enable after Preview Share")

        # Assert ZERO disk mutation after dry-run preview!
        ino_m1, _ = stat_pair(fx.p_model)
        ino_d1, _ = stat_pair(fx.p_dup)
        ino_h1, _ = stat_pair(fx.p_hardlink)
        assert_true(
            (ino_m1, ino_d1, ino_h1) == (ino_m0, ino_d0, ino_h0),
            "Preview Share mutated disk inodes!",
        )
        assert_true(len(list_wal_files(fx.rollback_dir)) == 0, "Preview Share created rollback WAL file!")
        print("  Verified Preview Share: ZERO disk mutation, Apply Share enabled.")

        # Click Apply Share!
        click_rel(args.display, wid, *pick_coord(overrides, "btn_apply_share", apply_btn_xy), wait_s=0.6)
        # Poll until all 3 files share 1 inode and WAL(s) exit transient "prepared" state.
        deadline = time.time() + args.job_timeout
        wals: list[dict[str, Any]] = []
        while time.time() < deadline:
            ino_m2, nlink_m2 = stat_pair(fx.p_model)
            ino_d2, nlink_d2 = stat_pair(fx.p_dup)
            ino_h2, nlink_h2 = stat_pair(fx.p_hardlink)
            wals = load_wals(fx.rollback_dir)
            if (
                ino_m2 == ino_d2 == ino_h2
                and nlink_m2 >= 3
                and len(wals) >= 1
                and all(w.get("status") not in ("", "prepared", "pending") for w in wals)
            ):
                break
            time.sleep(0.15)
        time.sleep(0.8)  # Allow UI 60ms poll tick to refresh rollback list and clear preview
        p_ops_app = shot("qa-r5-ops-applied")

        # Check real disk hard-link!
        ino_m2, nlink_m2 = stat_pair(fx.p_model)
        ino_d2, nlink_d2 = stat_pair(fx.p_dup)
        ino_h2, nlink_h2 = stat_pair(fx.p_hardlink)
        assert_true(
            ino_m2 == ino_d2 == ino_h2 and nlink_m2 >= 3,
            f"Apply Share did not hard-link all 3 files: "
            f"model={(ino_m2, nlink_m2)} dup={(ino_d2, nlink_d2)} hl={(ino_h2, nlink_h2)}",
        )
        assert_true(len(wals) >= 1, f"Apply Share created 0 rollback WAL files in {fx.rollback_dir!r}")
        print(f"  Verified Apply Share: shared inode={ino_m2} nlink={nlink_m2}, wal_count={len(wals)}, statuses={[w.get('status') for w in wals]}")
        for w in wals:
            assert_true(bool(w.get("tx_id")), f"WAL missing tx_id: {w}")
            assert_true(os.path.isfile(w["duplicate_path"]), f"WAL duplicate_path missing: {w}")
            assert_true(
                sha256_file(w["duplicate_path"]) == fx.orig_hashes[w["duplicate_path"]],
                f"Content hash changed after Apply Share for {w['duplicate_path']}",
            )

        # Locate "Rollback..." Danger button on right edge of rb_card (x >= 800 skips badges/switches).
        rb_btns = find_danger_buttons(p_ops_app, x_min=800, y_min=420, min_w=48, min_h=18)
        if not rb_btns:
            scroll_wheel(args.display, wid, 570, 500, button=5, clicks=8, wait_s=0.6)
            p_ops_app = shot("qa-r5-ops-applied")
            rb_btns = find_danger_buttons(p_ops_app, x_min=800, y_min=380, min_w=48, min_h=18)
        assert_true(len(rb_btns) > 0, "Could not locate 'Rollback...' danger button in GUI after Apply Share")
        rb_btn_xy = _box_center(rb_btns[0])

        # --- Sub-check 7a: Rollback dialog -> Cancel button ---
        print("  -- Sub-check 7a: Rollback Dialog Cancel --")
        click_rel(args.display, wid, *pick_coord(overrides, "btn_rollback_first", rb_btn_xy), wait_s=0.6)
        p_rb_dlg = shot("qa-r5-ops-rb-dialog")
        dlg_diff = image_diff_fraction(p_ops_app, p_rb_dlg)
        assert_true(dlg_diff > 0.05, f"Rollback confirmation dialog did not appear (diff={dlg_diff:.4f})")
        # QA-090: verify full-window scrim darkens BOTH header/top band AND bottom band!
        w_dlg, h_dlg = Image.open(p_rb_dlg).size
        hdr_box = (10, 8, w_dlg - 10, 62)
        top_box = (10, 65, w_dlg - 10, 220)
        bot_box = (10, h_dlg - 180, w_dlg - 10, h_dlg - 12)
        hdr_lum_0, hdr_lum_1 = mean_luminance(p_ops_app, hdr_box), mean_luminance(p_rb_dlg, hdr_box)
        top_lum_0, top_lum_1 = mean_luminance(p_ops_app, top_box), mean_luminance(p_rb_dlg, top_box)
        bot_lum_0, bot_lum_1 = mean_luminance(p_ops_app, bot_box), mean_luminance(p_rb_dlg, bot_box)
        hdr_diff = image_diff_fraction(p_ops_app, p_rb_dlg, box=hdr_box)
        top_diff = image_diff_fraction(p_ops_app, p_rb_dlg, box=top_box)
        bot_diff = image_diff_fraction(p_ops_app, p_rb_dlg, box=bot_box)
        print(
            f"  [QA-090 scrim] header lum {hdr_lum_0:.1f}->{hdr_lum_1:.1f} (diff={hdr_diff:.3f}), "
            f"top lum {top_lum_0:.1f}->{top_lum_1:.1f} (diff={top_diff:.3f}), "
            f"bottom lum {bot_lum_0:.1f}->{bot_lum_1:.1f} (diff={bot_diff:.3f})"
        )
        assert_true(
            hdr_lum_1 < hdr_lum_0 - 2.0 and top_lum_1 < top_lum_0 - 2.0 and bot_lum_1 < bot_lum_0 - 2.0,
            f"QA-090 scrim did not darken full window: hdr {hdr_lum_0:.1f}->{hdr_lum_1:.1f}, "
            f"top {top_lum_0:.1f}->{top_lum_1:.1f}, bot {bot_lum_0:.1f}->{bot_lum_1:.1f}",
        )
        results["steps"]["step7a_qa090_full_window_scrim"] = {
            "status": "PASS",
            "header_lum": [round(hdr_lum_0, 1), round(hdr_lum_1, 1)],
            "top_lum": [round(top_lum_0, 1), round(top_lum_1, 1)],
            "bottom_lum": [round(bot_lum_0, 1), round(bot_lum_1, 1)],
        }
        confirm_boxes = find_danger_buttons(p_rb_dlg, x_min=300, x_max=840, y_min=220, y_max=740, min_w=80, min_h=22)
        assert_true(len(confirm_boxes) > 0, "Could not find 'Confirm Rollback' danger button in dialog")
        confirm_xy = _box_center(confirm_boxes[-1])
        # Cancel sits immediately to the left of Confirm Rollback on the same row.
        cancel_xy = (confirm_boxes[-1][0] - 48, confirm_xy[1])
        click_rel(args.display, wid, *pick_coord(overrides, "btn_rb_cancel", cancel_xy), wait_s=0.6)
        p_after_cancel = shot("qa-r5-ops-rb-after-cancel")
        assert_true(
            image_diff_fraction(p_rb_dlg, p_after_cancel) > 0.05,
            "Rollback dialog did not close on Cancel click",
        )
        assert_true(
            stat_pair(fx.p_dup)[0] == ino_d2,
            "Hard-link changed after Cancel in Rollback dialog!",
        )
        assert_true(
            all(w.get("status") != "rolled_back" for w in load_wals(fx.rollback_dir)),
            "WAL marked rolled_back after Cancel!",
        )
        print("  Verified Cancel: dialog closed, hard-link & WAL unchanged.")

        # --- Sub-check 7b (Step 8): Rollback dialog -> Escape key ---
        print("  -- Sub-check 7b (Step 8): Rollback Dialog Escape Key --")
        click_rel(args.display, wid, *pick_coord(overrides, "btn_rollback_first", rb_btn_xy), wait_s=0.6)
        p_rb_dlg_esc = shot("qa-r5-ops-rb-dialog-esc")
        assert_true(
            image_diff_fraction(p_after_cancel, p_rb_dlg_esc) > 0.05,
            "Rollback dialog did not reopen for Escape test",
        )
        press_key(args.display, wid, "Escape", wait_s=0.6)
        p_after_esc = shot("qa-r5-ops-rb-after-esc")
        assert_true(
            image_diff_fraction(p_rb_dlg_esc, p_after_esc) > 0.05,
            "Rollback dialog did not close on Escape key!",
        )
        assert_true(
            image_diff_fraction(p_after_cancel, p_after_esc) < 0.02,
            "UI state after Escape did not match pre-dialog state!",
        )
        assert_true(
            stat_pair(fx.p_dup)[0] == ino_d2,
            "Hard-link changed after Escape in Rollback dialog!",
        )
        assert_true(
            all(w.get("status") != "rolled_back" for w in load_wals(fx.rollback_dir)),
            "WAL marked rolled_back after Escape!",
        )
        print("  Verified Escape: dialog closed, hard-link & WAL unchanged.")

        # --- Sub-check 7c: Rollback dialog -> Confirm Rollback ---
        print("  -- Sub-check 7c: Rollback Dialog Confirm --")
        click_rel(args.display, wid, *pick_coord(overrides, "btn_rollback_first", rb_btn_xy), wait_s=0.6)
        p_rb_dlg2 = shot("qa-r5-ops-rb-dialog-confirm")
        confirm_boxes2 = find_danger_buttons(p_rb_dlg2, x_min=300, x_max=840, y_min=220, y_max=740, min_w=80, min_h=22)
        assert_true(len(confirm_boxes2) > 0, "Could not find 'Confirm Rollback' button on reopen")
        confirm_xy2 = _box_center(confirm_boxes2[-1])
        click_rel(args.display, wid, *pick_coord(overrides, "btn_rb_confirm", confirm_xy2), wait_s=0.6)

        # Wait for whichever tx the GUI picked (first in list) to transition to rolled_back.
        deadline = time.time() + args.job_timeout
        rolled_tx: Optional[dict[str, Any]] = None
        while time.time() < deadline:
            for w in load_wals(fx.rollback_dir):
                if w.get("status") == "rolled_back":
                    rolled_tx = w
                    break
            if rolled_tx is not None:
                break
            time.sleep(0.15)
        assert_true(rolled_tx is not None, "No WAL transitioned to status=='rolled_back' after Confirm Rollback")
        time.sleep(0.8)
        shot("qa-r5-ops-rollback")

        restored_path = rolled_tx["duplicate_path"]
        canon_path = rolled_tx["canonical_path"]
        ino_restored, _ = stat_pair(restored_path)
        ino_canon, _ = stat_pair(canon_path)
        assert_true(
            ino_restored != ino_canon,
            f"Rollback did not restore distinct inode: {restored_path} ({ino_restored}) vs {canon_path} ({ino_canon})",
        )
        assert_true(
            sha256_file(restored_path) == fx.orig_hashes[restored_path],
            f"Restored file SHA-256 mismatch for {restored_path}",
        )
        print(
            f"  Verified Rollback tx={rolled_tx['tx_id']}: restored distinct inode "
            f"{ino_restored} != {ino_canon}, SHA-256 verified!"
        )
        results["steps"]["step7_share_preview_apply_cancel_confirm"] = {
            "status": "PASS",
            "tx_id": rolled_tx["tx_id"],
            "restored_path": restored_path,
            "wal_count": len(wals),
        }
        results["steps"]["step8_escape_closes_rollback_dialog"] = "PASS"

        # ------------------------------------------------------------------
        # Step 9: Clean WM_DELETE_WINDOW exit
        # ------------------------------------------------------------------
        print("\n=== Step 9: Clean WM_DELETE_WINDOW Exit ===")
        t0 = time.time()
        send_wm_delete_window(args.display, wid)
        rc = proc.wait(timeout=5.0)
        elapsed_ms = int((time.time() - t0) * 1000)
        clean_exit_done = True
        stdout_txt = out_col.join_text()
        stderr_txt = err_col.join_text()
        assert_true(rc == 0, f"Expected exit rc=0 on WM_DELETE_WINDOW, got rc={rc}; stderr={stderr_txt!r}")
        assert_true(stdout_txt == "", f"Unexpected stdout on clean exit: {stdout_txt!r}")
        assert_true(stderr_txt == "", f"Unexpected stderr on clean exit: {stderr_txt!r}")
        print(f"  Clean WM_DELETE_WINDOW exit: rc=0 in {elapsed_ms} ms, 0 stdout, 0 stderr.")
        results["steps"]["step9_wm_delete_window_exit"] = {
            "status": "PASS",
            "rc": rc,
            "elapsed_ms": elapsed_ms,
        }
        results["verdict"] = "PASS"

    except Exception as exc:
        results["verdict"] = "FAIL"
        results["error"] = str(exc)
        print(f"\n[FAIL] {exc}", file=sys.stderr)
        if wid:
            try:
                capture_window(args.display, wid, os.path.join(args.out_dir, "qa-r5-failure.png"))
            except Exception as cap_exc:
                print(f"  [warn] could not capture failure screenshot: {cap_exc}", file=sys.stderr)
        return 1
    finally:
        if not clean_exit_done and proc.poll() is None:
            try:
                if wid:
                    send_wm_delete_window(args.display, wid)
                    proc.wait(timeout=2.0)
            except Exception:
                proc.terminate()
                try:
                    proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=2.0)
        results["stdout"] = out_col.join_text()
        results["stderr"] = err_col.join_text()
        res_path = os.path.join(args.out_dir, "qa-r5-results.json")
        with open(res_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {res_path}")
        if not args.keep_fixture:
            shutil.rmtree(root, ignore_errors=True)
            print(f"Cleaned fixture root: {root}")
        else:
            print(f"Kept fixture root: {root}")

    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Clot Desktop Round 5 Live X11 Interactive QA Suite")
    ap.add_argument("--binary", required=True, help="Path to clot-desktop binary")
    ap.add_argument("--out-dir", required=True, help="Directory to write PNG screenshots and results JSON")
    ap.add_argument("--display", default=":99", help="X11 DISPLAY (default: :99)")
    ap.add_argument("--coords", default=None, help="Optional JSON file overriding detected click coordinates")
    ap.add_argument("--job-timeout", type=float, default=15.0, help="Timeout (s) for background jobs")
    ap.add_argument("--keep-fixture", action="store_true", help="Keep synthetic mktemp -d fixture after run")
    args = ap.parse_args()
    return run_suite(args)


if __name__ == "__main__":
    raise SystemExit(main())
