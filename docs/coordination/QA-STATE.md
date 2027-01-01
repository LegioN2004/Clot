# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Final Pre-PR Review)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `6254d4e3488e8f0ff70de09bab877e01b19cf6be`)
- **Peer Branch:** `feature/desktop-gui`
- **Candidate Reviewed (frozen):** `cce5bffb936430863e7a9d09cccbf133166836f3` (test-only delta over `27250cc` / `641ce42` / `43f99a3`)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `cce5bffb936430863e7a9d09cccbf133166836f3`, spotless)
- **QA Test Artifacts:** `qa/sec33_desktop_probes_tests.blood` (R1), `qa/sec34_round2_probes_tests.blood` (R2), `qa/x11_gui_probe.py` (R2–R3), `qa/x11_interactive_r4.py` (R4), `qa/x11_interactive_r5.py` (R5)
- **CI Run Audited:** `https://github.com/LegioN2004/Clot/actions/runs/53087395841` (`cce5bff`, **4/4 `success`** — latest on `feature/desktop-gui`)
- **Merge Recommendation:** **`DO NOT MERGE YET (RECOMMEND DRAFT PR / BLOCKED ON 2 NATIVE macOS CHECKS)`**

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`, `phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`)
- **C Compiler & Renderer:** `clang-19` (`19.1.1`), rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`

## Finding Status
- **Closed (`QA-069`–`QA-090`):** All automated-test findings closed, zero open Critical/High/Medium/Low defects.
  - **`QA-084`:** **`CLOSED`** (independently verified in `windows-latest` CI `53087395841`: `62/88`, `26/26` exact `$rootAllow` symlink `ENOSYS`, `0` unexpected, `0` refused; `phase0` `17/19`, `2/2` exact symlink `ENOSYS`).
  - **`QA-085`:** **`CLOSED`** (`windows-latest` CI `52978958793` & `53087395841`, `0` refused tests; user native Clang `23.1.7` reported `BUILD PASS` / `LAUNCH PASS`).
  - **`QA-090`:** **`CLOSED`** (full-window dialog scrim verified visually & programmatically in Round 5 §37).
- **2 Remaining Native macOS Merge / Release Blockers (NOT Dismissed):**
  1. **Live macOS `arm64` visual evidence missing for `27250cc`/`cce5bff`:** No screenshot confirms `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header clears macOS traffic lights at normal (`1140x760`) & minimum sizes (`image.png` was from older `8c51b41`).
  2. **Apple M4 `10`-core `PoolTasks` concurrency stall unresolved:** Earlier native M4 runs (`9b972f0`, `8c51b41`) stalled at `831.7%–937.3% CPU` (`85/87`). `macos-15` CI `53087395841` passed `88/88`, **but** this remains an unresolved M4 blocker requiring `BLOOD_THREADS=1` + `sample <pid> 2` on real M4 hardware (check nested `scope { fork }` inside `hash_candidates_parallel` called from `main.blood` worker tasks).

## Evidence Summary
- **Delta `27250cc..cce5bff`:** Zero production edits — only `desktop/tests/desktop_tests.blood` (`content_root_key()` + 6 strict lookups) and docs/coordination files. Remaining `.child("root")` / `win_root` lookups (`btn_theme`, `app_title`, `header_sep`, `rb_confirm_dialog`) verified accurate.
- **Local `clot-review` (`cce5bff`):** `blood check` (`rc=0`), `blood lint clot_desktop` (`rc=0`, `0` findings), `blood test --timeout 120 -k "clot_desktop"` (`rc=0`, `9/9` passed).
- **Round 5 Live `Xvfb :99` + `llvmpipe` (identical production code `27250cc`, §37):** `qa/x11_interactive_r5.py` **`rc=0`** (`BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`).
- **CI Run `53087395841` (`cce5bff`, 4/4 `success`):**
  - `164390843027` Linux `x86_64` (`1m 29s`): `88/88`, VM `3/3`, `phase0` `19/19`, `clot-desktop` `0.4.0` built (`rc=2` headless — NOT a live GUI launch).
  - `164390843084` Linux `arm64` (`1m 37s`): `88/88`, VM `3/3`, `phase0` `19/19` (`clot-desktop` skipped).
  - `164390843270` macOS `arm64` (`2m 17s`): `88/88`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2` only (`clot-desktop` skipped).
  - `164390842910` Windows `x86_64` (`2m 11s`): `clot.exe` `0.3.2` + `Windows CLI smoke battery passed` (`QA-050` `available_bytes=235741790208`); root `62/88` (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, `0` unexpected, `0` refused); `phase0` `17/19` (`2/2` exact symlink `std.sys.IoError (tag 1)`) (`clot-desktop.exe` skipped).
- **Concurrency Audit:** No lock-ordering deadlock or missing `release_mutex` in `src/hash.blood`, `desktop/src/{main,worker}.blood`, or `desktop_tests.blood:318` (uses separate inner `WorkerSlot`). Nested `scope { fork }` (`main.blood:268,366` -> `hash_candidates_parallel` `:293-323`) & repeated `provide { PoolTasks }` in tests flagged as prime M4 spin hypothesis.

## Platform Coverage
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS` (Round 5 `27250cc`; `cce5bff` `9/9` desktop tests + CI `88/88`)
- **Linux `arm64`:** `clot` CI `88/88` PASS (`clot-desktop` build/launch/interactive `NOT TESTED`)
- **Windows `x86_64`:** `QA-084` & `QA-085` `CLOSED`; CI `53087395841` `clot.exe` PASS (`62/88`, `26` symlink `ENOSYS`); user Clang `23.1.7` reported `LAUNCH PASS` (`INTERACTIVE`: `NOT TESTED` by QA)
- **macOS `arm64`:** CI `88/88` (`clot` only); **BLOCKED** on Round 5 screenshot + unresolved M4 `PoolTasks` spin
- **macOS `x86_64`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (spotless at `cce5bffb936430863e7a9d09cccbf133166836f3`)
- **Stray Processes:** none
- **Push Status:** Pushing Section 38 commit to `origin agent/qa`
