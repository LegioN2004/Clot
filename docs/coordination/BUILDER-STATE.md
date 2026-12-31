# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui` @ `9b972f06f681566ec7bbf4b58f9266697c968fb1`; **local-only `[ahead 9]`** including this docs commit)
- **State:** **`READY_FOR_QA`** (Round 4 Linux polish candidate ready for QA re-verification; external release gates remain HTTP `403` push block -> `windows-latest` CI for `QA-085`, plus macOS `arm64`, Windows `x86_64`, and native Linux GPU/Wayland interactive runs)
- **Latest Builder Code Candidate SHA:** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Previous Code Candidate SHA (Round 3, QA §35 PASS):** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Latest QA Verification Ref:** `local agent/qa` @ `43bd108ee249835bb043f7b7ceab1e7c869d52b5` (parent `84d6cc2055f48fecf5386296d68ebe165cadad8b`, Section 35; **local-only `[ahead 3]`** of `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398`)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Round 4 final Linux polish (`e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`): fixed both QA §35 minor visual notes (`format_diag_severity` / `format_scan_diagnostic`, `MODEL_ROW_HEIGHT_PT = 88.0`, row box `82.0pt`, `MODEL_PATH_MAX_BYTES = 56`, UTF-8 ceil tail rounding in `middle_truncate_path`), added Round 4 unit test (`87/87` passing), ran `blood bench` (`6/6` `-O3`, no regressions), and passed all build/lint/test/probe gates.
- **Current Task / Status:** `READY_FOR_QA` for Round 4 visual verification on Linux `x86_64` (`qa-r3-storage.png` / `qa-r3-narrow.png` equivalents). `package.lock`, `desktop/package.blood`, `workspace.blood`, and `.github/workflows/ci.yml` untouched.
- **Next Action:**
  1. QA re-verifies `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` on Linux `x86_64` (confirming `[warn:malformed_gguf]` in `Scan Diagnostics` and crisp bottom padding on wrapped long paths at `800x540`).
  2. External gate: once user pushes `feature/desktop-gui` (`[ahead 9]`) and `agent/qa` (`[ahead 3]`) to `LegioN2004/Clot.git`, verify `windows-latest` CI for `QA-085` Option 1 plus macOS `arm64` / Windows `x86_64` / native Linux GPU interactive runs.
  3. Never modify `agent/dev`, `main`, `agent/qa`, or release tags.

## Findings Tracker

### Verified Closed (`local agent/qa @ 43bd108ee249835bb043f7b7ceab1e7c869d52b5`, Section 35)
- `QA-069`–`QA-084` and `QA-086`–`QA-089` — **all `CLOSED`**.

### Fixed in Round 4 — Pending QA Verification (`e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`)
- `Scan Diagnostics (1)` raw `DiagnosticSeverity.Warning` -> replaced with `format_diag_severity` / `format_scan_diagnostic` (`info`/`warn`/`error`).
- Wrapped long path touching bottom border of row card at `800x540` -> `MODEL_ROW_HEIGHT_PT = 88.0`, row box `82.0pt`, `MODEL_PATH_MAX_BYTES = 56`, UTF-8 ceil tail rounding in `middle_truncate_path`.

### Open — Blocked Externally
- **`QA-085` (MEDIUM — Windows CI Option 1):** Fix implemented in `desktop/package.blood` + `package.lock` (`ui.desktop` `.Git` pin `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` / PR `#13413`; `<wchar.h>` dropped, `0` direct `__asm__` tokens). **Awaiting live `windows-latest` CI run** (blocked by HTTP `403` git push).

## Round 4 Verification Summary (`e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`)

- `BLOOD_DB="$HOME/.cache/blood-builder" blood check`: `rc=0` (`ok: check`)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot`: `rc=0` (`0` err/warn, `7` pre-existing advice)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop`: `rc=0` (**`ok: 0 lint findings`**)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120`: `rc=0` (`87/87` passed, `78` executed, `9` cached, `0` failed/skipped/refused)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"`: `rc=0` (`3/3`, `cases=8` each)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood bench`: `rc=0` (`6/6` `-O3`, no regressions; see `docs/PROGRESS.md` table & Xeon 8581C hardware note)
- `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)`: `rc=0` (`0` lint, `19/19`, `cached=3`)
- `target/clot`: `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
- `target/clot-desktop` (`wgpu-clang`): `3,528,408` B (`--version` `0.4.0` `rc=0`, `--help` `rc=0`, headless `rc=2`, live `XDG_RUNTIME_DIR=<tmp> DISPLAY=:99` `1140x760` window `'Clot — Universal Local AI Model Manager'` verified via `xdotool`, `rc=124`, `0` stdout, `0` stderr)

## Platform Coverage & Blockers

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (`Xvfb :99` + `llvmpipe`) | `PASS` | **`READY_FOR_QA`** (`e3a6b3d`; prior `340d902` **`PASS`** in QA §35) | QA Round 4 visual re-check pending |
| Linux `x86_64`/`arm64` (native GPU/Wayland desktop) | `PASS` (`arm64` CI `83/83` on `9b972f0`) | `NOT TESTED` | External desktop hardware/compositor run pending |
| macOS `arm64` | `PASS` (CI `83/83` on `9b972f0`) | `NOT TESTED` | External interactive run pending |
| Windows `x86_64` | `PASS` (CLI + VM + `QA-050`; `26` exact symlink ENOSYS) | **`FIX IMPLEMENTED — AWAITING WINDOWS CI`** | HTTP `403` push block -> `windows-latest` CI |

## Recovery Push Commands (User / Authorized Host)

```sh
# 1. Confirm or update remote URL post-rename (ModelVault -> Clot):
git remote set-url origin https://github.com/LegioN2004/Clot.git
# 2. Push both local-only branches (feature/desktop-gui ahead 9; agent/qa ahead 3):
git push origin feature/desktop-gui
git push origin agent/qa
```

## Workspace Hygiene
- **Code/test diff vs `340d9024b92b31096301f663f0fbb633dc5f7efe`:** `desktop/src/state.blood`, `desktop/src/views.blood`, `desktop/tests/desktop_tests.blood` (`+117/-6`). `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml` untouched.
- **Local gitignored artifacts:** `target/{clot,clot-desktop}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only ahead `9` of `origin/feature/desktop-gui` (`9b972f0`).**

