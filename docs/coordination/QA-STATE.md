# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Round 2)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior local HEAD `03849db1731e51062a1431baae2f58958139992a`)
- **Peer Branch:** `feature/desktop-gui`
- **Code Candidate Reviewed (frozen):** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` (parent `9b972f06f681566ec7bbf4b58f9266697c968fb1`)
- **Docs/Coordination SHA (HEAD of review worktree):** `22e92441259233aa408be9f676a51006e6c0d57a`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `22e92441259233aa408be9f676a51006e6c0d57a`, spotless)
- **QA Test Artifacts:** `qa/sec34_round2_probes_tests.blood` (Round 2 overlay, adapted for `QA-084` `fails { ClotError }`), `qa/x11_gui_probe.py` (X11 screenshot & fixture helper), `qa/sec33_desktop_probes_tests.blood` (Round 1 archive)
- **Verdict:** **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`): `PASS`** | **Overall `v0.4.0`: `BLOCKED`** (`QA-085` Windows CI pending HTTP `403` push resolution)

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`, `phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`)
- **C Compiler & Renderer:** `clang-19` (`Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)`), rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`)
- **Locked Deps:** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (`blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Finding Status
- **Closed:** `QA-069`–`QA-084`, `QA-086`
- **Blocked (Awaiting Windows CI):** `QA-085` (MEDIUM — `ui.desktop/win/desktop_win.c` verified 0 `<wchar.h>` / 0 `__asm__`, `ci.yml` untouched, awaiting push + live `windows-latest` CI)
- **Open (New Non-Blocking Low Polish / Core Estimate Bugs):**
  - `QA-087` (**LOW**) — Fixed `58pt` `Models` row height clips wrapped 2-line paths (`desktop/src/views.blood:187`).
  - `QA-088` (**LOW**) — Hardcoded `h: .Fixed(260..420)` scroll heights leave wasted space & slice bottom controls (`desktop/src/views.blood:164,258,298,347,422,549`); `search_input`/`inspect_path` lack inset border; GUI preview leaks CLI `(pass --apply or --yes to execute)`.
  - `QA-089` (**LOW**, pre-existing core) — `run_share` dry-run double-counts `total_saved_bytes` across hard-linked pair sharing one inode (`8.18 KiB` vs `Duplicates`'s `4.09 KiB`, `src/migrate.blood`).

## Evidence Summary
- `blood pkg fetch` (`rc=0`, `12 verified dependencies`), `win/desktop_win.c` verified 0 `<wchar.h>` / 0 `__asm__`
- `blood load .` / `check` / `lint clot` (`0` err/warn, `7` advice) / `lint clot_desktop` (`0` findings) — all `rc=0`
- `blood test --timeout 120` (`rc=0`, `85/85`), VM (`rc=0`, `3/3`), `phase0` (`rc=0`, `19/19`), `QA-SEC34` overlay (`rc=0`, `2/2`)
- `clot` release CLI (`2,726,304` B, `libc.so.6` only, `0.3.2`, headless smoke pass)
- `clot-desktop` (`wgpu-clang`, `3,520,216` B, baked rpath to `libwgpu_native.so`): `--version`/`-V`/`--help`/`-h` `rc=0`, bad/empty/ws/literal-tab/dangling `rc=2`, no-display `rc=2` (`74 ms`, `2` stderr lines)
- Live `Xvfb :99` + `llvmpipe`: 14 screenshots (`.../scratch/qa-r2-*.png`) visually audited via `view_file`; fresh onboarding, live `Scan + Hash` (`6/6/1`), Details shard group + BLAKE3, Duplicates (`logical_upper_bound`), Storage & Health + Verify (`6/5/1`), dry-run Preview Share (no mutation), Settings `Browse...` fallback, filter/sort, Light theme, `800x540` resize, and `WM_DELETE_WINDOW` close (`rc=0`, `107 ms`, `0` stderr) all passed.

## Platform Coverage & Blockers
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS` (Low visual/polish `QA-087`–`QA-089` open)
- **Linux `x86_64`/`arm64` (native desktop GPU / Wayland):** `NOT TESTED`
- **macOS `arm64`:** `NOT TESTED`
- **Windows `x86_64`:** `BLOCKED` (`QA-085` awaiting push + live `windows-latest` CI), `LAUNCH`/`INTERACTIVE`: `NOT TESTED`
- **macOS `x86_64`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (spotless at `22e92441259233aa408be9f676a51006e6c0d57a`)
- **Stray Processes:** none
- **Push Status:** Pending commit & push attempt to `origin agent/qa` (note Round 1 hit HTTP `403`)
