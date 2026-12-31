# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Round 5 Final Verification)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior local HEAD `3dd4323705587320f255f95fb3b0bcee9f7ca877`)
- **Peer Branch:** `feature/desktop-gui`
- **Code Candidate Reviewed (frozen):** `27250cc978938a368bfb54efb5714284f045fbb5` (parent `8c51b41ed5655f02746fadb836a1bc0101c8ff82`)
- **Docs/Coordination SHA (review HEAD):** `641ce429368da0b38bc27f719bd43c0471564096`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `641ce429368da0b38bc27f719bd43c0471564096`, spotless)
- **QA Test Artifacts:** `qa/sec33_desktop_probes_tests.blood` (R1), `qa/sec34_round2_probes_tests.blood` (R2), `qa/x11_gui_probe.py` (R2–R3), `qa/x11_interactive_r4.py` (R4), `qa/x11_interactive_r5.py` (R5)
- **Verdict:** **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`): `PASS`** | **Overall `v0.4.0`: `BLOCKED`** (solely awaiting push + `windows-latest` CI re-run for `QA-084` + live macOS screenshot for unified toolbar traffic lights)

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`, `phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`)
- **C Compiler & Renderer:** `clang-19` (`19.1.1`), rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`

## Finding Status
- **Closed:** `QA-069`–`QA-083`, **`QA-085`** (verified in CI `52978958793` + user native Clang `23.1.7`), `QA-086`–`QA-089`, **`QA-090`** (full-window scrim verified visually & programmatically), and `rollback_mode_label` (`(restored)` verified visually).
- **Code Verified / Awaiting Windows CI Re-Run:** `QA-084` (`FaultFs` `Stat`/`Denied` + synthetic `identity_only: true` parent check pass cross-platform; POSIX `ENOTDIR` + `Fs.symlink` retained; awaiting push + `windows-latest` CI re-run on `27250cc+`).
- **Code & Scene Verified / Pending Live macOS Screenshot:** macOS `Toolbar.Unified { sidebar_w: 0.0 }` + `draw_app_with_chrome(..., true)` (`app_title.x >= 80.0`, `header_sep.y >= 51.0`).
- **Minor Non-Blocking Notes:** Light disabled `Add Folder` text contrast soft; `Confirm Rollback` wraps long `tx_id` mid-hex; synthetic `inode_low: 999999`/`dev: 1` negligible collision risk; user/Builder M4 Sequoia `15.8.3` `PoolTasks` `85/87` `937.3% CPU` spin note (vs `macos-15` CI `87/87`).

## Evidence Summary (Fresh Round 5 Runs)
- Protected files check: `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml` — `0` diff lines
- Independent CI audit (`52978958793` @ `8c51b41`): Linux `x86_64` `87/87` (`clot-desktop` `rc=2` headless), Linux `arm64` `87/87` (`clot` only), macOS `arm64` `87/87` (`clot` only), Windows `x86_64` `60/87` (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)` + `1` at `desktop_tests.blood:736`, `phase0` skipped)
- `blood check` / `blood lint clot` (`0` err/warn, `7` advice) / `blood lint clot_desktop` (`0` findings) — all `rc=0`
- `blood test --timeout 120`: **`88/88`** (`79` executed, `9` cached, `failed=0 skipped=0 refused=0`, `rc=0`)
- `blood test --engine vm -k "(VM)"`: **`3/3`** (`cases=8` each, `rc=0`)
- `env -C phase0` (`blood-qa-p0`): `check`/`lint`/`test` — **`19/19`** (`16` executed, `3` cached, `0` lint, `rc=0`)
- `clot` release CLI (`2,730,400` B, `libc.so.6` only, `0.3.2`), `clot-desktop` (`3,548,888` B, `0.4.0`, `--help` `rc=0`, no-display `rc=2`, `2` stderr lines)
- Live `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r5.py`, **`rc=0`**): fresh onboarding, Settings Dark + Light (`Save Settings Atomically` unclipped, disabled `Add Folder` `.Secondary`), live typing with spaces -> `config.json`, `Ctrl+R` + `Scan` -> `index.json` (`7` entries incl. `日本語 dir`, `1` `malformed_gguf`), live `"qwen2"` search (`diff=0.1052`) & clear (`diff=0.0000`), Light theme (`lum 25.7 -> 243.5`), `800x540` narrow (**no mid-filename wrap**), `Storage & Health` (**all `11` doctor checks incl. `runtime_capabilities` + `[warn:malformed_gguf]` unclipped with no scroll**), full Share/Move round-trip (`Preview` zero mutation, `Apply` `nlink=3` + `2` WALs, **`QA-090` full-window scrim** `hdr 27.8->15.6`/`top 26.3->14.6`/`bot 29.4->16.8`, `diff=1.000`, `Cancel` & `Escape` unchanged, `Confirm Rollback` distinct inode `2228822 != 2228823` SHA-256 verified + **`(restored)`** label), clean `WM_DELETE_WINDOW` exit (`rc=0` in `33 ms`, `0` stdout / `0` stderr)

## Platform Coverage & Blockers
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`
- **Linux `x86_64`/`arm64` (native desktop GPU / Wayland):** `NOT TESTED` (CI headless `87/87` PASS; `x86_64` `clot-desktop` built `rc=2` headless)
- **Windows `x86_64`:** `QA-085` `BUILD PASS` verified; user native Clang `23.1.7` reported `LAUNCH PASS`; `QA-084` fix awaiting push + `windows-latest` CI re-run (`INTERACTIVE`: `NOT TESTED` by QA)
- **macOS `arm64`:** CI `87/87` (`clot` only); user native M4 reported `LAUNCH PASS` (local `85/87` spin noted); Round 5 unified toolbar live screenshot pending (`INTERACTIVE`: `NOT TESTED` by QA)
- **macOS `x86_64`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (spotless at `641ce429368da0b38bc27f719bd43c0471564096`)
- **Stray Processes:** none
- **Push Status:** Local-only commit on `agent/qa` (not retrying HTTP `403` push per Coordinator instruction)
