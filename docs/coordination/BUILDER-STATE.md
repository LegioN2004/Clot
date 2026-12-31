# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui` @ `8c51b41ed5655f02746fadb836a1bc0101c8ff82`; Round 5 commits atop `8c51b41`)
- **State:** **`READY_FOR_QA`**
- **Latest Builder Code Candidate SHA:** `27250cc978938a368bfb54efb5714284f045fbb5`
- **Previous Checkpoint SHA (Round 4):** `8c51b41ed5655f02746fadb836a1bc0101c8ff82`
- **Previous Code Candidate SHA (Round 4, CI `52978958793`):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Latest QA Verification Ref:** `agent/qa` @ `3dd4323705587320f255f95fb3b0bcee9f7ca877` (Section 36)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Round 5 cross-platform polish & sole Windows CI fix (`27250cc978938a368bfb54efb5714284f045fbb5`): macOS `Toolbar.Unified` + 52pt flush header (84pt left clearance), full-window `Confirm Rollback` dialog scrim (`QA-090`), honest `rollback_mode_label`, cross-platform `QA-084` (`FaultFs` + synthetic parent-dir identity), Windows normalized split model paths, readable disabled `Primary` buttons (`.Secondary`), and tighter `Storage & Health` / `Settings` fit.
- **Current Task / Status:** `READY_FOR_QA` on `27250cc978938a368bfb54efb5714284f045fbb5`.
- **Next Action:**
  1. Push Round 5 commits to `origin feature/desktop-gui` (or have user push if HTTP `403` persists) and trigger GitHub Actions CI.
  2. QA verifies Round 5 `27250cc` on Linux/macOS/Windows CI (expecting `windows-latest` `0` non-allowlisted failures) and live screenshots (macOS traffic lights, full-window dialog scrim, Windows Light-theme buttons, `800x540` paths, `Settings`/`Storage` bottom fit).
  3. Never modify `agent/dev`, `main`, `agent/qa`, or release tags.

## Findings Tracker

### Verified Closed
- `QA-069`–`QA-083`, `QA-086`–`QA-089` — **verified `CLOSED`** in QA §36 (`3dd4323`).
- **`QA-085` (PR `#13413` Windows `ui.desktop` `.Git` pin `e6c42ddbd582`):** **verified `PASS` on BOTH `windows-latest` CI `52978958793` AND user's real Windows `x86_64` Clang 23.1.7** (`clot-desktop.exe` `3,657,216` B, `BUILD PASS`, `LAUNCH PASS`, `0` `refused` tests).

### Fixed in Round 5 (`27250cc`, Awaiting QA Verification)
- **`QA-084` Windows CI failure (`52978958793`, `desktop_tests.blood:736,744`):** Fixed cross-platform via `FaultFs` (`FaultOp.Stat`, `FaultKind.Denied`) + synthetic `identity_only` parent-dir `PreviewFingerprint`; real `ENOTDIR` & `Fs.symlink` tests retained on POSIX.
- **macOS Traffic Light Alignment:** `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header with `84pt` left clearance + `1pt` `header_sep` (`app_title.x >= 80.0`).
- **`QA-090` (LOW):** `v.stack("win_root", ui.Box.fill())` gives `Confirm Rollback` dialog scrim 100% full-window coverage.
- **`views.blood:535` (Info):** `rollback_mode_label` returns `"restored"` when `tx.status == "rolled_back"`.
- **Windows live screenshot polish:** `normalize_display_path` / `split_display_path_parts`, `primary_btn_kind(disabled)`, tighter `Storage & Health` / `Settings` spacing.

### Diagnostic Note (Non-Blocking)
- **Mac M4 10-core `PoolTasks` spin:** User's local Sequoia `15.8.3` run hit `85/87` with `937.3% CPU` spin in 2 concurrent tests (vs `macos-15` CI `52978958793` `87/87` PASS). Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.

## Round 5 Verification Summary (`27250cc978938a368bfb54efb5714284f045fbb5`)

- `BLOOD_DB="$HOME/.cache/blood-builder" blood check`: `rc=0` (`ok: check`)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot`: `rc=0` (`0` err/warn, `7` pre-existing advice)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop`: `rc=0` (**`ok: 0 lint findings`**)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120`: `rc=0` (`88/88` passed, `79` executed, `9` cached, `0` failed/skipped/refused)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"`: `rc=0` (`3/3`, `cases=8` each)
- `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)`: `rc=0` (`0` lint, `19/19`, `cached=3`)
- `target/clot`: `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
- `target/clot-desktop` (`wgpu-clang`): `3,548,888` B (`--version` `0.4.0` `rc=0`, `--help` `rc=0`, headless `rc=2`, live `XDG_RUNTIME_DIR=<chmod 700 tmp> DISPLAY=:99` `rc=124`, `0` stdout, `0` stderr)

## Platform Coverage Matrix

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Notes |
|---|---|---|---|
| Linux `x86_64` | `PASS` (CI `52978958793` `87/87`) | **`PASS`** (`3dd4323` + Round 5 `27250cc` gates) | Ready for Round 5 QA |
| Linux `arm64` | `PASS` (CI `52978958793` `87/87`) | `READY_FOR_QA` | Re-run CI on `27250cc` |
| macOS `arm64` | `PASS` (CI `52978958793` `87/87`) | **`LAUNCH + AX E2E PASS`** (Sequoia `15.8.3` M4 Metal 3) | Round 5 adds `Toolbar.Unified` chrome; M4 `PoolTasks` note logged |
| Windows `x86_64` | `PASS` (CI `52978958793`: `26` exact `$rootAllow` + `1` `QA-084` fixed in `27250cc`) | **`PR #13413 VERIFIED PASS`** (`3,657,216` B, `BUILD`+`LAUNCH` PASS, `0` refused) | Round 5 fixes `QA-084` + 3 live visual items |

## Workspace Hygiene
- **Untouched protected files:** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, `agent/qa`, `agent/dev`, `main`, release tags.
- **Local gitignored artifacts:** `target/{clot,clot-desktop}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None left running.


