# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui`; Draft PR #5 **`PASS` — ready to merge into `agent/dev`**; **NOT yet merged in this commit, no release tag created**)
- **State:** **`READY_TO_MERGE`** (QA Round 6 §39 `62f113c` **`PASS`**; CI `53133852302` & `53133857545` **`success` `4/4`**; bare-metal Linux `x86_64` AMD Vega 8 Wayland + XWayland **`BUILD/LAUNCH PASS`**)
- **Exact Identities (kept strictly separate):**
  - **QA-passed & bare-metal Linux-verified Round 6 docs HEAD (`2c99959`):** `2c9995916ef9c8996cf196df68abfb086c53b486` (CI push [`53133852302`](https://github.com/LegioN2004/Clot/actions/runs/53133852302) & PR #5 [`53133857545`](https://github.com/LegioN2004/Clot/actions/runs/53133857545) both **`success` `4/4`**; this commit is docs-only atop `2c99959`, zero `.blood`/`.lock`/`.yml` diffs vs `fde4b48`)
  - **Round 6 code/test candidate (`fde4b48`):** `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent `f5401f3d170e579be8307cab6c4528fe52261461`)
  - **Native macOS/Windows hardware-verified Round 5 baseline:** `f5401f3d170e579be8307cab6c4528fe52261461` (docs over `cce5bffb936430863e7a9d09cccbf133166836f3` / code `27250cc978938a368bfb54efb5714284f045fbb5`; CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) **`SUCCESS 4/4`**)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **Latest committed QA SHA:** `62f113cf100c405d9e9ed75b760dd6db5986b5f5` (Round 6 §39 **`PASS`** on `origin/agent/qa`; lineage: `4760884` §38, `6254d4e` §37)
- **Toolchain & Lock Revisions (untouched):**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` + `$HOME/.local/wgpu-native/bin/wgpu-clang` (`WGPU_NATIVE_DIR` alone confirmed insufficient on Blood `0.0.25`)
- **Last Completed Task:** Final docs-only update recording QA Round 6 §39 **`PASS`** (`62f113c`), CI `53133852302`/`53133857545`, bare-metal Linux `x86_64` AMD Vega 8 Wayland + XWayland hardware verification, upstream `pkg/ui` `0.0.25` limitations, and pre-merge status of PR #5.
- **Next Action:** Push docs-only commit to `origin feature/desktop-gui`. Ready to merge PR #5 into `agent/dev` (as directed by user); do NOT merge, tag a release (latest remains `v0.3.2`), or modify `agent/qa`, `agent/dev`, `main`, `.blood`, `.lock`, or `.yml` files from Builder.

## Findings Tracker (`QA-069`–`QA-091`)

- **`QA-069`–`QA-091`:** **`CLOSED`** (verified in QA Round 6 §39 `origin/agent/qa` @ `62f113cf100c405d9e9ed75b760dd6db5986b5f5`; `QA-091` root cause fixed via `std.sys.Env.Empty` on all 5 `Host` tests in `desktop/tests/desktop_tests.blood` + fake-`HOME` sentinel test in `fde4b48`; `0` `clot_desktop`/`QA-091` failures on Windows CI `53133852302`/`53133857545`).
- **Round 6 LOW Cosmetic Polish:** **`CLOSED`** (`fde4b48` — stale Share/Move ready banner clearing, `[hard-linked]` duplicate role badge display only, and `normalize_display_path` on `Duplicates`, `Storage & Health`, `Share / Move`, and `Rollback` tabs).

## Per-Platform Verification Matrix

| Platform | Status | Notes |
|---|---|---|
| **Linux `x86_64` (bare-metal AMD Vega 8 + `Xvfb :99` / `llvmpipe`)** | **`BUILD/LAUNCH PASS` (bare-metal Wayland & X11/XWayland on `2c99959`); `INTERACTIVE PASS` (`Xvfb :99`)** | EndeavourOS `2026.08.15`, Linux `6.18.67-1-lts`, 8 vCPUs, 13 GiB RAM, KDE Plasma KWin Wayland `1366x768@60.06` `1x`, `RADV RAVEN`, Mesa `26.3.1-arch1.3`, Vulkan `1.4.363`, `clang 23.1.7`, `wayland-client 1.26.0`, `xcb 1.17.0`, `xkbcommon 1.13.3`, `Noto Sans CJK JP/HK/KR/SC`. `89/89`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2` `libc.so.6` only, `clot-desktop` `0.4.0` `3.5M`. Wayland (`5.9–10.9%` CPU, `187–197 MiB` RSS) & X11/XWayland (`1140x740`, min `780x520`, `9.3%` CPU, `187 MiB` RSS), `0` stdout/stderr; onboarding, `broken.gguf` `malformed`, `PARTIAL 1 scan diagnostic(s)`, descenders `gjpqy`, `780px` min width `PASS`. Synthetic `xdotool` clicks blocked by KDE Wayland Remote Control dialog (not bypassed); click-driven flows covered by `qa/x11_interactive_r6.py` `rc=0`. |
| **macOS `arm64` (Sequoia `15.8.3` M4)** | **`PASS` (`2c99959` CI `89/89` + `f5401f3` live hardware)** | `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left pad) cleared traffic lights (`PASS` at `1512x944`); `QA-090` scrim, `(restored)` label, all 6 tabs/Light/Dark/CJK/Share/Rollback/Move `PASS`. Quirk: launched at `1512x944` instead of `1140x760` and ignored scripted resize APIs (upstream `ui.desktop`; `main.blood` passes `initial_size: 1140x760`; manual `800x540` resize `NOT TESTED`). |
| **Windows `x86_64` (NTFS)** | **`PASS` (`2c99959` CI + `f5401f3` live hardware)** | CI `53133852302`/`53133857545`: `63/89` + `17/19` `phase0` exact symlink allowlist, `0` `clot_desktop`/`QA-091` failures. `f5401f3`: `QA-084` `PASS` (`clot_desktop` `9/9` on NTFS), all Round 5 visual checks `PASS`, `WM_CLOSE` `RC=0`. |
| **Linux `arm64`** | **CLI `PASS`; GUI `NOT TESTED`** | CI `53133852302`/`53133857545`: `89/89` (`clot_desktop` lint only). Live Linux `arm64` GUI `NOT TESTED` (OrbStack/Kiri runs were headless containers only). |

## Accepted Upstream `pkg/ui` `0.0.25` Limitations, Non-Blocking Notes & `NOT TESTED`
- **Upstream `pkg/ui` `0.0.25` (Linux, NOT Clot bugs):**
  1. CJK tofu `□□□` (`linux/text_linux.c:207-209`: single hardcoded fallback face `"DejaVu Sans"` / `"Noto Sans"` / `faces[0]`, no per-glyph `FC_CHARSET`/`FcFontSort`).
  2. X11 legacy `WM_NAME(STRING)` mojibake (`linux/x11_linux.c:1203,1692`: raw UTF-8 in Latin-1 `XCB_ATOM_STRING`; modern WMs display `—` via `_NET_WM_NAME`).
  3. Generic `W`/`X` window icon (no `.desktop` entry / app icon packaged in `v0.4.0`).
- **Other `pkg/ui` `0.0.25` / non-blocking:** Linux folder picker `Unsupported` (path-input fallback), no text clipboard API (manual selectable copy field), no `FieldSpec` Enter/submit callback, macOS `1512x944` initial-size / resize quirk, `QA-024` (`logical_upper_bound`), `QA-048` (`ADR-009`), soft Light-theme disabled `Add Folder` contrast, `Confirm Rollback` long `tx_id` wrap, CI does not build desktop binary on `ubuntu-24.04-arm`/`macos-15`/`windows-latest`.
- **Remaining `NOT TESTED`:** live Linux `arm64` GUI, `x86_64-apple-darwin`, manual macOS `800x540` resize, interactive KDE Wayland clicks.

## Workspace Hygiene
- **Untouched protected files:** All `.blood`, `.lock`, `.yml`, `.yaml`, `agent/qa`, `agent/dev`, `main`, release tags.
- **Background processes:** None left running. `target/` clean.


