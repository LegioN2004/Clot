# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui` @ `9b972f06f681566ec7bbf4b58f9266697c968fb1`; **local-only `[ahead 10]`** including this checkpoint commit)
- **State:** **`BLOCKED`** (solely on external release gates: HTTP `403` git push block -> live `windows-latest` CI for `QA-085` Option 1, plus external macOS `arm64`, Windows `x86_64`, and native Linux GPU/Wayland interactive runs; **zero code blockers on Linux `x86_64`**)
- **Latest Builder Code Candidate SHA:** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Reviewed Docs SHA (Round 4):** `0690aa115c26185f5b1a9d1c9cc43944f8da3353`
- **Previous Code Candidate SHA (Round 3, QA §35 PASS):** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Latest QA Verification Ref:** `local agent/qa` @ `3dd4323705587320f255f95fb3b0bcee9f7ca877` (parent `43bd108ee249835bb043f7b7ceab1e7c869d52b5`, Section 36; **local-only `[ahead 4]`** of `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398`)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Round 4 final Linux polish (`e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` / `0690aa115c26185f5b1a9d1c9cc43944f8da3353`) independently verified **`PASS` on Linux `x86_64`** by QA Section 36 (`local agent/qa @ 3dd4323705587320f255f95fb3b0bcee9f7ca877`); final checkpoint synced.
- **Current Task / Status:** `BLOCKED` on external push/CI/cross-platform interactive gates. Zero source, test, manifest, lock, or CI edits after `e3a6b3d`.
- **Next Action (Future Separate-Account Builder Session):**
  1. Wait until user pushes `feature/desktop-gui` (`[ahead 10]`) and `agent/qa` (`[ahead 4]`) to `LegioN2004/Clot.git` and GitHub Actions CI runs on `e3a6b3d`+.
  2. If `windows-latest` CI fails on `QA-085` Option 1 (`ui.desktop` `.Git` pin `e6c42ddbd582`), inspect the exact failure log and remediate (fallback: Option 3 temporary `ui.desktop` removal or approved Blood `v0.0.29+` migration). Do not broaden `$rootAllow` or skip tests.
  3. Optionally address non-blocking `v0.4.x` cosmetic notes (`QA-090` partial dialog scrim, `views.blood:535` post-rollback label) only if a follow-up code round is opened.
  4. Never modify `agent/dev`, `main`, `agent/qa`, or release tags.

## Findings Tracker

### Verified Closed (`local agent/qa @ 3dd4323705587320f255f95fb3b0bcee9f7ca877`, Section 36)
- `QA-069`–`QA-084`, `QA-086`–`QA-089` — **all `CLOSED`**.
- Round 3 §35 cosmetic notes (`[warn:malformed_gguf]` severity formatting + `800x540` wrapped long path bottom-border margin) — **both verified `CLOSED` in Round 4**.

### Open — Blocked Externally
- **`QA-085` (MEDIUM — Windows CI Option 1):** Fix implemented in `desktop/package.blood` + `package.lock` (`ui.desktop` `.Git` pin `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` / PR `#13413`; `<wchar.h>` dropped, `0` direct `__asm__` tokens). **Awaiting live `windows-latest` CI run** (blocked by HTTP `403` git push).

### Open — Non-Blocking `v0.4.x` Cosmetic Notes (from QA §36)
- **`QA-090` (LOW):** `Confirm Rollback` `ui.kit.dialog` partial scrim covers bottom ~45% of `1140x760`; all actions (`Cancel`, `Escape`, `Confirm Rollback`) work cleanly.
- **`views.blood:535` (Info):** Shows `(canonical_copy (verified))` when `tx.backup_removed` is true after a `backup_inode_swap` rollback completes.

## Round 4 Verification Summary (`e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`)

- **Builder gates:**
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood check`: `rc=0` (`ok: check`)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot`: `rc=0` (`0` err/warn, `7` pre-existing advice)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop`: `rc=0` (**`ok: 0 lint findings`**)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120`: `rc=0` (`87/87` passed, `78` executed, `9` cached, `0` failed/skipped/refused)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"`: `rc=0` (`3/3`, `cases=8` each)
  - `BLOOD_DB="$HOME/.cache/blood-builder" blood bench`: `rc=0` (`6/6` `-O3`, no regressions; `bench_gguf_parse_header` `9,422.3 ns/iter`, see `docs/PROGRESS.md`)
  - `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)`: `rc=0` (`0` lint, `19/19`, `cached=3`)
  - `target/clot`: `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
  - `target/clot-desktop` (`wgpu-clang`): `3,528,408` B (`--version` `0.4.0` `rc=0`, `--help` `rc=0`, headless `rc=2`, live `XDG_RUNTIME_DIR=<tmp> DISPLAY=:99` `1140x760` window `rc=124`, `0` stdout, `0` stderr)
- **Independent QA Round 4 (`local agent/qa @ 3dd4323705587320f255f95fb3b0bcee9f7ca877`, Section 36):**
  - Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`): **`PASS`** (`BUILD PASS`, `LAUNCH PASS` `rc=0` / `33 ms` / `0` stderr, **`INTERACTIVE TEST PASS`** — full live X11 typing into `Settings` + `Add Folder` writing `config.json`, `Ctrl+R`, `Scan`, live `Search models` `"qwen2"` + `Ctrl+A`/`BackSpace`, Light theme, `800x540` narrow, `[warn:malformed_gguf]`, and full live `Preview Share` -> `Apply Share` (hard-link + WAL) -> `Rollback` Cancel / `Escape` / Confirm round-trip).
  - QA bench cross-check (`blood bench -k bench_gguf_parse_header`): `9,716.5 ns/iter` median, `10,062 ns/iter` p95, `1,014.4 MB/s`, `2.1 MiB` peak RSS (corroborating Builder's `9,422.3 ns/iter`).

## Platform Coverage & Blockers

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (`Xvfb :99` + `llvmpipe`) | `PASS` | **`PASS`** (`3dd4323` on `e3a6b3d`) | None (native GPU/Wayland desktop check optional external gate) |
| Linux `x86_64`/`arm64` (native GPU/Wayland desktop) | `PASS` (`arm64` CI `83/83` on `9b972f0`) | `NOT TESTED` | External desktop hardware/compositor run pending |
| macOS `arm64` | `PASS` (CI `83/83` on `9b972f0`) | `NOT TESTED` | External interactive run pending |
| Windows `x86_64` | `PASS` (CLI + VM + `QA-050`; `26` exact symlink ENOSYS) | **`FIX IMPLEMENTED — AWAITING WINDOWS CI`** | HTTP `403` push block -> `windows-latest` CI |

## Recovery Push Commands (User / Authorized Host)

```sh
# 1. Confirm or update remote URL post-rename (ModelVault -> Clot):
git remote set-url origin https://github.com/LegioN2004/Clot.git
# 2. Push both local-only branches (feature/desktop-gui ahead 10; agent/qa ahead 4):
git push origin feature/desktop-gui
git push origin agent/qa
```

## Workspace Hygiene
- **Code/test/lock/CI diff vs `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`:** None (docs-only commits `0690aa1` and this checkpoint).
- **Local gitignored artifacts:** `target/{clot,clot-desktop}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None spawned by Builder running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only ahead `10` of `origin/feature/desktop-gui` (`9b972f0`).**


