# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Round 6 Review — §39)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `4760884`)
- **Peer Branch:** `feature/desktop-gui` (Draft PR #5)
- **Candidate Reviewed (frozen):**
  - Code/Tests SHA: `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent `f5401f3d170e579be8307cab6c4528fe52261461`)
  - Docs HEAD SHA: `2c9995916ef9c8996cf196df68abfb086c53b486` (zero `.blood`/`.lock`/`.yml`/`.yaml` diffs vs `fde4b48`)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `2c9995916ef9c8996cf196df68abfb086c53b486`, spotless)
- **QA Test Artifacts:** `qa/sec33_desktop_probes_tests.blood` (R1), `qa/sec34_round2_probes_tests.blood` (R2), `qa/x11_gui_probe.py` (R2–R3), `qa/x11_interactive_r4.py` (R4), `qa/x11_interactive_r5.py` (R5), `qa/x11_interactive_r6.py` (R6)
- **CI Runs Audited (`2c99959`):**
  - Push: `https://github.com/LegioN2004/Clot/actions/runs/53133852302` (**4/4 `success`**)
  - PR #5: `https://github.com/LegioN2004/Clot/actions/runs/53133857545` (**4/4 `success`**)
- **Verdict / Merge Recommendation:** **`PASS` — Ready to merge Draft PR #5** (no release tag created; honest untested-platform caveats listed below)

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`)
- **C Compiler & Renderer:** `clang-19` (`19.1.1`), rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`

## Finding Status
- **`QA-069`–`QA-090`:** **`CLOSED`**
- **`QA-091` (HIGH — `AGENTS.md` §3.3 test env isolation):** **`CLOSED`** — all `5` `std.sys.Host` test blocks in `desktop/tests/desktop_tests.blood` wrapped with `provide { std.sys.Env.Empty }` after `TempDir.with_prefix`; independent static audit confirmed zero unisolated env-reading calls in `tests/` or `desktop/tests/`; independent sentinel-`HOME` test passed `10/10` (`SENTINEL_ATIME_DIFF=0`); `windows-latest` CI `53133852302` passed `63/89` (`26/26` exact `$rootAllow`, `0` `clot_desktop`/`QA-091` failures). Disproved the apparent Apple M4 `PoolTasks` spin.
- **Round 6 Polish (`fde4b48`):**
  - Stale Share/Move `"dry-run preview ready"` banner clearing: **`PASS`** (unit + live Xvfb `banner_diff=0.0545`, unrelated notices preserved).
  - Duplicates `[hard-linked]` role badge (`duplicate_member_role`): **`PASS`** (unit + zero-inode check + live Xvfb `qa-r6-duplicates.png`, display only, dedup math untouched).
  - Non-Models tab `normalize_display_path` / `format_scan_diagnostic_for`: **`PASS`** (code + unit + live Xvfb).

## Evidence Summary
- **Local `clot-review` (`2c99959` / `fde4b48`):** `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `7` pre-existing advice), `blood lint clot_desktop` (`rc=0`, `0` findings), `blood test --timeout 120` (`rc=0`, `89/89`, `cached=9`), `blood test --engine vm -k "(VM)"` (`rc=0`, `3/3`), sentinel-`HOME` `-k "clot_desktop"` (`rc=0`, `10/10`, `SENTINEL_ATIME_DIFF=0`), `clot-desktop` build (`rc=0`, `3,536,600` B, headless `rc=2`).
- **Round 6 Live `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r6.py`):** **`rc=0`** (`BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`); verified `[hard-linked]`, Move invalidation (`banner_diff=0.0545`, `Apply Move` disabled), `QA-090` full-window scrim (`hdr 27.8->15.6`, `top 26.3->14.6`, `bot 29.4->16.8`), `(restored)` label (distinct inode + SHA-256), `WM_DELETE_WINDOW` exit (`rc=0` in `32 ms`, `0` stdout / `0` stderr).
- **CI Run `53133852302` (`2c99959`, 4/4 `success`):**
  - `164536178557` Linux `x86_64` (`2m 4s`): `89/89`, VM `3/3`, `phase0` `19/19`, `clot-desktop` `0.4.0` built (headless `rc=2`).
  - `164536178201` Linux `arm64` (`1m 17s`): `89/89`, VM `3/3`, `phase0` `19/19` (`clot-desktop` skipped).
  - `164536178680` macOS `arm64` (`2m 16s`): `89/89`, VM `3/3`, `phase0` `19/19` (`clot-desktop` skipped).
  - `164536178451` Windows `x86_64` (`3m 24s`): `63/89` (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, `0` `clot_desktop`/`QA-091` failures, `0` unexpected, `0` refused); `phase0` `17/19` (`2/2` exact symlink allowlist); `QA-050` `available_bytes=157510602752`; `Windows CLI smoke battery passed` (`clot-desktop.exe` skipped).

## Platform Coverage & Honest Limitations
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS` (bare-metal GPU/Wayland Linux `x86_64`: `NOT TESTED`)
- **Linux `arm64`:** `clot` CI `89/89` `PASS` (live GUI: `NOT TESTED`)
- **macOS `arm64` (Sequoia `15.8.3` M4):** CI `89/89` `PASS`; user native GUI `PASS` on `f5401f3` (quirk: launched at `1512x944` & ignored scripted resize API; manual `800x540` resize untested)
- **Windows `x86_64` (NTFS):** CI `63/89` (`26/26` exact allowlist) `PASS`; user native GUI `PASS` on `f5401f3` (CI skips `clot-desktop.exe` build)
- **macOS `x86_64`:** `NOT TESTED`
- **Minor non-blocking notes:** `BUILDER-STATE.md`/`SESSION-HANDOFF.md` cite prior QA SHA `6254d4e` (§37) rather than `4760884` (§38); core Move hard-link error mentions `--break-hardlink`; `QA-024`; `QA-048`.

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (spotless at `2c9995916ef9c8996cf196df68abfb086c53b486`)
- **Stray Processes:** none
- **Push Status:** Pushing Round 6 Section 39 commit to `origin agent/qa`
