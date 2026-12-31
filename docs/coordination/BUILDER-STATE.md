# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui` @ `9b972f06f681566ec7bbf4b58f9266697c968fb1`; **local-only `[ahead 7]`** including this checkpoint commit)
- **State:** **`BLOCKED`** (solely on external gates: HTTP `403` git push block -> live `windows-latest` CI for `QA-085`, plus external macOS `arm64`, Windows `x86_64`, and native Linux GPU/Wayland interactive runs; **zero code blockers on Linux `x86_64`**)
- **Latest Builder Code Candidate SHA:** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Reviewed Docs SHA (Round 3):** `f220469ad21d5b46e0cbb55b95de362dc7b79d2f`
- **Latest QA Verification Ref:** `local agent/qa` @ `43bd108ee249835bb043f7b7ceab1e7c869d52b5` (parent `84d6cc2055f48fecf5386296d68ebe165cadad8b`, Section 35; **local-only `[ahead 3]`** of `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398`)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Round 3 final polish (`340d902` / `f220469`) independently verified **`PASS` on Linux `x86_64`** by QA Section 35 (`local agent/qa @ 43bd108`); final checkpoint synced.
- **Current Task / Status:** `BLOCKED` on external push/CI/cross-platform interactive gates. Zero source/test/manifest/CI edits after `340d902`.
- **Next Action (Future Separate-Account Builder Session):**
  1. Wait until user pushes `feature/desktop-gui` (and `agent/qa`) to `LegioN2004/Clot.git` and CI runs on `340d902` (or checkpoint HEAD).
  2. If `windows-latest` CI fails on `QA-085` Option 1 (`ui.desktop` `.Git` pin `e6c42ddbd582`), inspect the exact failure log and remediate (fallback: Option 3 temporary `ui.desktop` removal or approved Blood `v0.0.29+` migration).
  3. Optionally address non-blocking `v0.4.x` polish notes below if a follow-up code round is opened.
  4. Never modify `agent/dev`, `main`, `agent/qa`, or release tags.

## Findings Tracker

### Verified Closed (`local agent/qa @ 43bd108ee249835bb043f7b7ceab1e7c869d52b5`, Section 35)
- `QA-069`–`QA-084` and `QA-086`–`QA-089` — **all `CLOSED`**.

### Open — Blocked Externally
- **`QA-085` (MEDIUM — Windows CI Option 1):** Fix implemented in `desktop/package.blood` + `package.lock` (`ui.desktop` `.Git` pin `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` / PR `#13413`; `<wchar.h>` dropped, `0` direct `__asm__` tokens). **Awaiting live `windows-latest` CI run** (blocked by HTTP `403` git push).

### Minor Non-Blocking `v0.4.x` Notes (from QA §35)
- `Scan Diagnostics (1)` prints raw `DiagnosticSeverity.Warning` instead of `"warn"`.
- One long wrapped path touches the bottom border of a row card at `800x540`.

## Round 3 Verification Summary (`340d9024b92b31096301f663f0fbb633dc5f7efe`)

- `BLOOD_DB="$HOME/.cache/blood-builder" blood check`: `rc=0` (`ok: check`)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot`: `rc=0` (`0` err/warn, `7` pre-existing advice)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop`: `rc=0` (**`ok: 0 lint findings`**)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120`: `rc=0` (`86/86` passed, `77` executed, `9` cached, `0` failed/skipped/refused)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"`: `rc=0` (`3/3`, `cases=8` each)
- `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)`: `rc=0` (`0` lint, `19/19`)
- `target/clot`: `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
- `target/clot-desktop` (`wgpu-clang`): `3,528,408` B (`libwgpu_native.so` via baked rpath; `--version`/`--help` `rc=0`, headless `rc=2`, live `Xvfb :99` `1140x760` window `rc=124`, `0` stderr)
- Independent QA Round 3 (`local agent/qa @ 43bd108`): **Linux `x86_64` `PASS`** (`BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`).

## Platform Coverage & Blockers

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (`Xvfb :99` + `llvmpipe`) | `PASS` | **`PASS`** (`43bd108` on `340d902`) | None (native GPU/Wayland desktop check optional external gate) |
| Linux `x86_64`/`arm64` (native GPU/Wayland desktop) | `PASS` (`arm64` CI `83/83` on `9b972f0`) | `NOT TESTED` | External desktop hardware/compositor run pending |
| macOS `arm64` | `PASS` (CI `83/83` on `9b972f0`) | `NOT TESTED` | External interactive run pending |
| Windows `x86_64` | `PASS` (CLI + VM + `QA-050`; `26` exact symlink ENOSYS) | **`FIX IMPLEMENTED — AWAITING WINDOWS CI`** | HTTP `403` push block -> `windows-latest` CI |

## Recovery Push Commands (User / Authorized Host)

```sh
# 1. Confirm or update remote URL post-rename (ModelVault -> Clot):
git remote set-url origin https://github.com/LegioN2004/Clot.git
# 2. Push both local-only branches (feature/desktop-gui ahead 7; agent/qa ahead 3):
git push origin feature/desktop-gui
git push origin agent/qa
```

## Workspace Hygiene
- **Code/test/lock/CI diff vs `340d9024b92b31096301f663f0fbb633dc5f7efe`:** None (docs-only commits `f220469` and this checkpoint).
- **Local gitignored artifacts:** `target/{clot,clot-desktop,clot-desktop-wgpu}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only ahead `7` of `origin/feature/desktop-gui` (`9b972f0`).**
