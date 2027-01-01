#!/usr/bin/env python3
"""Round 6 targeted live X11/Xvfb interactive QA verification for Clot Desktop.

Reuses helpers from qa/x11_interactive_r5.py against isolated mktemp -d synthetic
fixtures to verify Round 6 polish fixes plus QA-090 / (restored) / WM_DELETE_WINDOW:
  1. Duplicates tab: capture qa-r6-duplicates.png showing [canonical (proposed)],
     [hard-linked], and [duplicate copy] labels with POSIX separators.
  2. Move invalidation: Preview Move (Dry-Run) -> confirm Apply Move enables and
     capture qa-r6-move-preview.png -> edit Destination field -> confirm Apply Move
     disables and stale "Move dry-run preview ready" banner is cleared/replaced
     (capture qa-r6-move-invalidated.png).
  3. Share -> Apply Share -> Rollback dialog (QA-090 full-window scrim check across
     header/top/bottom bands -> qa-r6-rb-dialog.png) -> Confirm Rollback (distinct
     inode + SHA-256 + (restored) label -> qa-r6-rb-restored.png).
  4. Clean WM_DELETE_WINDOW exit (rc=0, 0 stdout, 0 stderr).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x11_interactive_r5 as r5  # noqa: E402
from PIL import Image  # noqa: E402


def run_r6_suite(args: argparse.Namespace) -> int:
    os.makedirs(args.out_dir, exist_ok=True)
    root = tempfile.mkdtemp(prefix="clot-qa-r6-")
    fx = r5.setup_r4_fixture(root)
    env = os.environ.copy()
    env.pop("LD_LIBRARY_PATH", None)
    env["DISPLAY"] = args.display
    env["WAYLAND_DISPLAY"] = ""
    env["HOME"] = fx.home_dir
    env["XDG_CONFIG_HOME"] = fx.xdg_cfg
    env["XDG_STATE_HOME"] = fx.xdg_state
    env["XDG_RUNTIME_DIR"] = fx.xdg_rt
    results: dict[str, Any] = {
        "binary": os.path.abspath(args.binary),
        "display": args.display,
        "fixture_root": root,
        "steps": {},
        "screenshots": {},
        "verdict": "PENDING",
    }

    def shot(name: str) -> str:
        path = os.path.join(args.out_dir, f"{name}.png")
        w, h = r5.capture_window(args.display, wid, path)
        results["screenshots"][name] = {"path": path, "size": [w, h]}
        print(f"  [shot] {name}.png ({w}x{h})")
        return path

    cmd = [args.binary, "--config", fx.cfg_path, "--index", fx.idx_path]
    print(f"Launching: {' '.join(cmd)}")
    proc = subprocess.Popen(
        cmd,
        env=env,
        cwd=root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out_col = r5.BoundedStreamCollector(proc.stdout)
    err_col = r5.BoundedStreamCollector(proc.stderr)
    wid = ""
    clean_exit_done = False

    try:
        wid = r5.wait_for_window(args.display, "Clot", timeout_s=15.0)
        print(f"Found window wid={wid} pid={proc.pid}")
        time.sleep(1.0)

        p_fresh = shot("qa-r6-fresh")
        r5.assert_true(not r5.has_red_error_banner(p_fresh), "unexpected red ERROR banner on fresh launch")
        tabs = r5.find_tab_centers(p_fresh)
        hdr = r5.find_header_buttons(p_fresh)
        print(f"  Detected tabs: {tabs}")
        print(f"  Detected header buttons: {hdr}")

        # Step 1: Add folder in Settings + Scan
        print("\n=== Step 1: Settings Add Folder + Scan ===")
        r5.click_rel(args.display, wid, *tabs["Settings"], wait_s=0.6)
        p_set = shot("qa-r6-settings")
        set_fields = r5.find_bordered_fields(p_set, y_min=265, y_max=340, min_w=240)
        add_field_xy = (
            (set_fields[0][0] + 80, (set_fields[0][1] + set_fields[0][3]) // 2)
            if set_fields
            else (220, 298)
        )
        r5.click_rel(args.display, wid, *add_field_xy, wait_s=0.3)
        r5.type_text(args.display, fx.models_dir, delay_ms=10, wait_s=0.4)
        p_set_typed = shot("qa-r6-settings-typed")
        add_btns = r5.find_accent_buttons(p_set_typed, y_min=265, y_max=340, min_w=48, min_h=18)
        add_btn_xy = r5._box_center(add_btns[0]) if add_btns else (1070, add_field_xy[1])
        r5.click_rel(args.display, wid, *add_btn_xy, wait_s=0.8)
        r5.wait_for_file(fx.cfg_path, timeout_s=5.0)

        r5.click_rel(args.display, wid, *tabs["Models"], wait_s=0.5)
        r5.click_rel(args.display, wid, *hdr["Scan"], wait_s=0.5)
        r5.wait_for_file(fx.idx_path, timeout_s=args.job_timeout)
        time.sleep(1.2)
        results["steps"]["step1_add_and_scan"] = "PASS"

        # Step 2: Duplicates tab ([hard-linked] badge + POSIX separators)
        print("\n=== Step 2: Duplicates Tab ([hard-linked] Badge) ===")
        r5.click_rel(args.display, wid, *tabs["Duplicates"], wait_s=0.6)
        p_dup0 = shot("qa-r6-duplicates-before")
        dup_btn = r5.find_accent_buttons(p_dup0, y_min=150, y_max=210, min_w=90, min_h=18)
        dup_btn_xy = r5._box_center(dup_btn[0]) if dup_btn else (88, 177)
        r5.click_rel(args.display, wid, *dup_btn_xy, wait_s=1.2)
        shot("qa-r6-duplicates")
        results["steps"]["step2_duplicates_captured"] = "PASS (visual inspection required for [hard-linked])"

        # Step 3: Move dry-run preview -> edit dst -> verify stale ready banner cleared
        print("\n=== Step 3: Move Preview & Invalidation Banner Clearing ===")
        r5.click_rel(args.display, wid, *tabs["Share / Move"], wait_s=0.7)
        p_ops0 = shot("qa-r6-ops-initial")
        # Exact 1140x760 coordinates measured from qa-r6-ops-initial.png with 1-line INFO banner:
        # Source path y~435..467, Destination y~476..508, Preview Move y~567..595.
        src_xy = (180, 451)
        dst_xy = (180, 492)
        prev_mv_xy = (92, 581)
        move_dst_path = os.path.join(root, "moved_out.gguf")

        r5.click_rel(args.display, wid, *src_xy, wait_s=0.25)
        r5.type_text(args.display, fx.p_dup, delay_ms=8, wait_s=0.35)
        r5.click_rel(args.display, wid, *dst_xy, wait_s=0.25)
        r5.type_text(args.display, move_dst_path, delay_ms=8, wait_s=0.35)
        shot("qa-r6-move-typed")

        r5.click_rel(args.display, wid, *prev_mv_xy, wait_s=1.0)

        deadline = time.time() + args.job_timeout
        apply_mv_found = False
        p_mv_prev = ""
        while time.time() < deadline:
            p_mv_prev = shot("qa-r6-move-preview")
            prim = r5.find_accent_buttons(p_mv_prev, y_min=555, y_max=615, min_w=55, min_h=18)
            if prim:
                apply_mv_found = True
                break
            time.sleep(0.35)
        r5.assert_true(apply_mv_found, "Apply Move Primary button did not enable after Preview Move")
        r5.assert_true(not os.path.exists(move_dst_path), "Preview Move mutated destination on disk!")

        # Edit destination field -> must clear preview AND clear stale "preview ready" banner
        r5.click_rel(args.display, wid, *dst_xy, wait_s=0.25)
        r5.type_text(args.display, "2", delay_ms=10, wait_s=0.6)
        p_mv_inv = shot("qa-r6-move-invalidated")
        prim_after = r5.find_accent_buttons(p_mv_inv, y_min=555, y_max=615, min_w=55, min_h=18)
        r5.assert_true(len(prim_after) == 0, f"Apply Move remained enabled after editing destination: {prim_after}")
        banner_diff = r5.image_diff_fraction(p_mv_prev, p_mv_inv, box=(14, 106, 1126, 156))
        print(f"  Move invalidation banner diff={banner_diff:.4f}, apply_enabled_after={len(prim_after) > 0}")
        r5.assert_true(banner_diff > 0.002, f"Notice banner did not visibly change after Move invalidation (diff={banner_diff:.4f})")
        results["steps"]["step3_move_invalidation"] = {
            "status": "PASS",
            "apply_disabled_after_edit": True,
            "banner_diff": round(banner_diff, 4),
        }

        # Step 4: Share -> Apply -> Rollback dialog (QA-090 scrim) -> Confirm ((restored) label)
        print("\n=== Step 4: Share -> Rollback Scrim (QA-090) & (restored) Label ===")
        prev_sh_xy = (92, 333)
        r5.click_rel(args.display, wid, *prev_sh_xy, wait_s=1.0)

        deadline = time.time() + args.job_timeout
        apply_sh_xy: Optional[tuple[int, int]] = None
        while time.time() < deadline:
            p_sh_prev = shot("qa-r6-share-preview")
            prim = r5.find_accent_buttons(p_sh_prev, y_min=305, y_max=365, min_w=55, min_h=18)
            if prim:
                apply_sh_xy = r5._box_center(prim[0])
                break
            time.sleep(0.35)
        r5.assert_true(apply_sh_xy is not None, "Apply Share did not enable after Preview Share")

        r5.click_rel(args.display, wid, *apply_sh_xy, wait_s=0.6)
        deadline = time.time() + args.job_timeout
        wals: list[dict[str, Any]] = []
        while time.time() < deadline:
            wals = r5.load_wals(fx.rollback_dir)
            if len(wals) >= 1 and all(w.get("status") not in ("", "prepared", "pending") for w in wals):
                break
            time.sleep(0.15)
        r5.assert_true(len(wals) >= 1, "Apply Share created 0 WAL files")
        time.sleep(0.9)
        p_sh_app = shot("qa-r6-share-applied")

        rb_btns = r5.find_danger_buttons(p_sh_app, x_min=800, y_min=420, min_w=48, min_h=18)
        if not rb_btns:
            r5.scroll_wheel(args.display, wid, 570, 500, button=5, clicks=8, wait_s=0.6)
            p_sh_app = shot("qa-r6-share-applied")
            rb_btns = r5.find_danger_buttons(p_sh_app, x_min=800, y_min=380, min_w=48, min_h=18)
        r5.assert_true(len(rb_btns) > 0, "Could not locate Rollback... button after Apply Share")

        r5.click_rel(args.display, wid, *r5._box_center(rb_btns[0]), wait_s=0.6)
        p_dlg = shot("qa-r6-rb-dialog")
        w_dlg, h_dlg = Image.open(p_dlg).size
        hdr_box = (10, 8, w_dlg - 10, 62)
        top_box = (10, 65, w_dlg - 10, 220)
        bot_box = (10, h_dlg - 180, w_dlg - 10, h_dlg - 12)
        hdr_l0, hdr_l1 = r5.mean_luminance(p_sh_app, hdr_box), r5.mean_luminance(p_dlg, hdr_box)
        top_l0, top_l1 = r5.mean_luminance(p_sh_app, top_box), r5.mean_luminance(p_dlg, top_box)
        bot_l0, bot_l1 = r5.mean_luminance(p_sh_app, bot_box), r5.mean_luminance(p_dlg, bot_box)
        print(
            f"  [QA-090 scrim] header {hdr_l0:.1f}->{hdr_l1:.1f}, "
            f"top {top_l0:.1f}->{top_l1:.1f}, bottom {bot_l0:.1f}->{bot_l1:.1f}"
        )
        r5.assert_true(
            hdr_l1 < hdr_l0 - 2.0 and top_l1 < top_l0 - 2.0 and bot_l1 < bot_l0 - 2.0,
            f"QA-090 scrim did not darken full window",
        )
        confirm_boxes = r5.find_danger_buttons(p_dlg, x_min=300, x_max=840, y_min=220, y_max=740, min_w=80, min_h=22)
        r5.assert_true(len(confirm_boxes) > 0, "Could not find Confirm Rollback button")
        r5.click_rel(args.display, wid, *r5._box_center(confirm_boxes[-1]), wait_s=0.6)

        deadline = time.time() + args.job_timeout
        rolled_tx: Optional[dict[str, Any]] = None
        while time.time() < deadline:
            for w in r5.load_wals(fx.rollback_dir):
                if w.get("status") == "rolled_back":
                    rolled_tx = w
                    break
            if rolled_tx is not None:
                break
            time.sleep(0.15)
        r5.assert_true(rolled_tx is not None, "No WAL transitioned to rolled_back")
        time.sleep(0.8)
        shot("qa-r6-rb-restored")
        restored_path = rolled_tx["duplicate_path"]
        canon_path = rolled_tx["canonical_path"]
        ino_r, _ = r5.stat_pair(restored_path)
        ino_c, _ = r5.stat_pair(canon_path)
        r5.assert_true(ino_r != ino_c, "Rollback did not restore distinct inode")
        r5.assert_true(r5.sha256_file(restored_path) == fx.orig_hashes[restored_path], "Restored SHA-256 mismatch")
        results["steps"]["step4_qa090_scrim_and_restored"] = {
            "status": "PASS",
            "header_lum": [round(hdr_l0, 1), round(hdr_l1, 1)],
            "top_lum": [round(top_l0, 1), round(top_l1, 1)],
            "bottom_lum": [round(bot_l0, 1), round(bot_l1, 1)],
            "tx_id": rolled_tx["tx_id"],
        }

        # Step 5: Clean WM_DELETE_WINDOW exit
        print("\n=== Step 5: Clean WM_DELETE_WINDOW Exit ===")
        t0 = time.time()
        r5.send_wm_delete_window(args.display, wid)
        rc = proc.wait(timeout=5.0)
        elapsed_ms = int((time.time() - t0) * 1000)
        clean_exit_done = True
        stdout_txt = out_col.join_text()
        stderr_txt = err_col.join_text()
        r5.assert_true(rc == 0, f"Expected rc=0, got rc={rc}; stderr={stderr_txt!r}")
        r5.assert_true(stdout_txt == "", f"Unexpected stdout: {stdout_txt!r}")
        r5.assert_true(stderr_txt == "", f"Unexpected stderr: {stderr_txt!r}")
        print(f"  Clean WM_DELETE_WINDOW exit: rc=0 in {elapsed_ms} ms, 0 stdout, 0 stderr.")
        results["steps"]["step5_wm_delete_window_exit"] = {"status": "PASS", "rc": rc, "elapsed_ms": elapsed_ms}
        results["verdict"] = "PASS"

    except Exception as exc:
        results["verdict"] = "FAIL"
        results["error"] = str(exc)
        print(f"\n[FAIL] {exc}", file=sys.stderr)
        if wid:
            try:
                r5.capture_window(args.display, wid, os.path.join(args.out_dir, "qa-r6-failure.png"))
            except Exception as cap_exc:
                print(f"  [warn] could not capture failure screenshot: {cap_exc}", file=sys.stderr)
        return 1
    finally:
        if not clean_exit_done and proc.poll() is None:
            try:
                if wid:
                    r5.send_wm_delete_window(args.display, wid)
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
        res_path = os.path.join(args.out_dir, "qa-r6-results.json")
        with open(res_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {res_path}")
        shutil.rmtree(root, ignore_errors=True)
        print(f"Cleaned fixture root: {root}")

    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Clot Desktop Round 6 Targeted Live X11 QA Suite")
    ap.add_argument("--binary", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--display", default=":99")
    ap.add_argument("--job-timeout", type=float, default=15.0)
    return run_r6_suite(ap.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
