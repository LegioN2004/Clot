# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui` @ `8c51b41ed5655f02746fadb836a1bc0101c8ff82`; **local-only `[ahead 3]`** including this checkpoint commit)
- **State:** **`BLOCKED`** (solely on external release gates: user push of Round 5 commits + `windows-latest` CI re-run confirming `QA-084` fix + live macOS screenshot confirming unified toolbar traffic lights)
- **Latest Builder Code Candidate SHA:** `27250cc978938a368bfb54efb5714284f045fbb5`
- **Reviewed Docs SHA (Round 5):** `641ce429368da0b38bc27f719bd43c0471564096`
- **Previous Checkpoint SHA (Round 4):** `8c51b41ed5655f02746fadb836a1bc0101c8ff82`
- **Previous Code Candidate SHA (Round 4, CI `52978958793`):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Latest QA Verification Ref:** `local agent/qa` @ `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`, Section 37; **local-only `[ahead 1]`** of `origin/agent/qa` @ `3dd4323705587320f255f95fb3b0bcee9f7ca877`)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Round 5 (`27250cc978938a368bfb54efb5714284f045fbb5` / `641ce429368da0b38bc27f719bd43c0471564096`) independently verified **`PASS` on Linux `x86_64`** by QA Section 37 (`local agent/qa @ 6254d4e3488e8f0ff70de09bab877e01b19cf6be`): `BUILD PASS`, `LAUNCH PASS` (`rc=0`, `33 ms`, `0` stderr), `INTERACTIVE TEST PASS` (`qa/x11_interactive_r5.py`); `QA-085`, `QA-090`, and `rollback_mode_label` verified **`CLOSED`**.
- **Current Task / Status:** `BLOCKED` solely on external push/CI/live-macOS-screenshot gates. Zero source, test, manifest, lock, or CI edits after `27250cc`.
- **Next Action:**
  1. Push `feature/desktop-gui` (`[ahead 3]`) and `agent/qa` (`[ahead 1]`) from an authorized host (see recovery commands below).
  2. Confirm `windows-latest` CI re-run on `27250cc`+ passes with `0` non-allowlisted failures (`QA-084` at `desktop_tests.blood:736,744`).
  3. Confirm live macOS Sequoia screenshot shows traffic lights cleanly centered inside the flush `52pt` unified header (`Toolbar.Unified { sidebar_w: 0.0 }`, `84pt` left clearance).
  4. Never modify `agent/dev`, `main`, `agent/qa`, or release tags.

## Findings Tracker

### Verified Closed (`local agent/qa @ 6254d4e3488e8f0ff70de09bab877e01b19cf6be`, Section 37)
- `QA-069`–`QA-083`, `QA-086`–`QA-089` — **verified `CLOSED`**.
- **`QA-085` (PR `#13413` Windows `clot-desktop.exe` build):** **verified `CLOSED`** (`windows-latest` CI `52978958793` with `0` refused + user Clang `23.1.7` live window).
- **`QA-090` (Full-window `Confirm Rollback` dialog scrim):** **verified `CLOSED`** (`header/top/bottom diff=1.000` visually + programmatically verified).
- **`views.blood:535` (`rollback_mode_label`):** **verified `CLOSED`** (`(restored)` label verified post-rollback).

### Open — Blocked Externally (Pending Push / CI / Screenshot)
- **`QA-084` (`desktop_tests.blood:736,744` Windows CI fix in `27250cc`):** Fixed cross-platform via `FaultFs` (`FaultOp.Stat`, `FaultKind.Denied`) + synthetic `identity_only` parent-dir `PreviewFingerprint`; **awaiting `windows-latest` CI re-run after push**.
- **macOS Traffic Light Alignment (`Toolbar.Unified { sidebar_w: 0.0 }` + `52pt` flush header / `84pt` left clearance in `27250cc`):** Verified headlessly (`app_title.x >= 80.0`, `lint_layout == 0`); **awaiting live macOS Sequoia screenshot**.

### Diagnostic Note (Non-Blocking)
- **Mac M4 10-core `PoolTasks` spin:** User's local Sequoia `15.8.3` run hit `85/87` with `937.3% CPU` spin in 2 concurrent tests (vs `macos-15` CI `52978958793` `87/87` PASS). Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.

## Round 5 Verification Summary (`27250cc978938a368bfb54efb5714284f045fbb5`)

- **Builder gates:**
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood check`: `rc=0` (`ok: check`)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot`: `rc=0` (`0` err/warn, `7` pre-existing advice)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop`: `rc=0` (**`ok: 0 lint findings`**)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120`: `rc=0` (`88/88` passed, `79` executed, `9` cached, `0` failed/skipped/refused)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"`: `rc=0` (`3/3`, `cases=8` each)
  - `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)`: `rc=0` (`0` lint, `19/19`, `cached=3`)
  - `target/clot`: `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
  - `target/clot-desktop` (`wgpu-clang`): `3,548,888` B (`--version` `0.4.0` `rc=0`, `--help` `rc=0`, headless `rc=2`, live `XDG_RUNTIME_DIR=<chmod 700 tmp> DISPLAY=:99` `rc=124`, `0` stdout, `0` stderr)
- **Independent QA Round 5 (`local agent/qa @ 6254d4e3488e8f0ff70de09bab877e01b19cf6be`, Section 37):**
  - Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`): **`PASS`** (`BUILD PASS`, `LAUNCH PASS` `rc=0` / `33 ms` / `0` stderr, **`INTERACTIVE TEST PASS`** via `qa/x11_interactive_r5.py`).
  - `QA-085`, `QA-090` (`header/top/bottom diff=1.000`), and `rollback_mode_label` (`(restored)`) verified **`CLOSED`**.

## Platform Coverage Matrix

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Notes |
|---|---|---|---|
| Linux `x86_64` | `PASS` (CI `52978958793` `87/87`) | **`PASS`** (QA §37 `6254d4e` on `27250cc`) | All Linux checks green |
| Linux `arm64` | `PASS` (CI `52978958793` `87/87`) | `BLOCKED` (CI re-run on `27250cc`) | Awaiting push |
| macOS `arm64` | `PASS` (CI `52978958793` `87/87`) | **`LAUNCH + AX E2E PASS`** (Sequoia `15.8.3` M4 Metal 3) | Awaiting live screenshot of `Toolbar.Unified` + `52pt` header; M4 `PoolTasks` note logged |
| Windows `x86_64` | `PASS` (CI `52978958793`: `26` `$rootAllow` + `QA-084` fixed in `27250cc`) | **`QA-085 CLOSED`** (`3,657,216` B, `0` refused, live Clang `23.1.7`) | Awaiting `windows-latest` CI re-run for `QA-084` |

## Recovery Push Commands (User / Authorized Host)

```sh
git push origin feature/desktop-gui   # pushes [ahead 3] atop 8c51b41
git push origin agent/qa              # pushes [ahead 1] atop 3dd4323
```

## Workspace Hygiene
- **Code/test/manifest/lock/CI diff vs `27250cc978938a368bfb54efb5714284f045fbb5`:** None (docs-only commits `641ce42` and this checkpoint).
- **Untouched protected files:** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, `agent/qa`, `agent/dev`, `main`, release tags.
- **Local gitignored artifacts:** `target/{clot,clot-desktop}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None left running.
- **Push status:** **`BLOCKED (HTTP 403)` — not retried this checkpoint (`feature/desktop-gui [ahead 3]`, `agent/qa [ahead 1]`).**


