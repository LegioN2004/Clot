# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`READY_FOR_QA`** (Round 4 Linux polish & `blood bench` check complete; external release gates remain HTTP `403` push block -> `windows-latest` CI for `QA-085`, plus macOS `arm64`, Windows `x86_64`, and native Linux GPU/Wayland runs)
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Previous Code Candidate SHA (Round 3, QA §35 PASS):** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Latest QA Report / Test SHA:** `local agent/qa` @ `43bd108ee249835bb043f7b7ceab1e7c869d52b5` (parent `84d6cc2055f48fecf5386296d68ebe165cadad8b`, Section 35)
- **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** externally (Linux `x86_64` `340d902` **`PASS`** in QA §35; Round 4 polish `e3a6b3d` **`READY_FOR_QA`**; `QA-069`–`QA-084` & `QA-086`–`QA-089` all **`CLOSED`**)
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Local-Only Branch Status & Recovery Commands

- **`feature/desktop-gui`:** `[ahead 9]` of `origin/feature/desktop-gui` (`9b972f06f681566ec7bbf4b58f9266697c968fb1`) — includes Round 1 docs (`70cfe7c`, `17f2d89`), Round 2 (`f4caf02`, `22e9244`), Round 3 (`340d902`, `f220469`, `5c906eb`), and Round 4 (`e3a6b3d` + this docs commit).
- **`agent/qa`:** `[ahead 3]` of `origin/agent/qa` (`f5eb4805034cc58f5113438b7596d89f51a43398`) — includes Round 1 (`03849db`), Round 2 (`84d6cc2`), and Round 3 (`43bd108`).
- **Push failure:** Both `ModelVault.git` and `Clot.git` returned HTTP `403` (`Permission denied to LegioN2004`) from this sandbox even though `gh api repos/LegioN2004/Clot` reports `permissions.push=true`. No credential bypasses attempted.

```sh
# Run from an authenticated local machine / authorized token context:
git remote set-url origin https://github.com/LegioN2004/Clot.git
git push origin feature/desktop-gui
git push origin agent/qa
```

## Round 4 Polish & Remaining External Gates

- **Fixed in `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` (ready for QA Round 4 check):**
  - `Scan Diagnostics` severity label uses `format_diag_severity` / `format_scan_diagnostic` (`info`/`warn`/`error`, no raw `DiagnosticSeverity.`).
  - `Models` row cards raised to `82pt` (`MODEL_ROW_HEIGHT_PT = 88.0`) with `MODEL_PATH_MAX_BYTES = 56` and UTF-8 ceil tail rounding in `middle_truncate_path` so wrapped paths keep clean bottom padding at `800x540`.
  - `blood bench` (`-O3`, 6/6) verified on `Intel Xeon Platinum 8581C` devbox VM with zero regressions (see `docs/PROGRESS.md`).
  - Workspace tests: `87/87` (`+1` Round 4 test); VM `3/3`; `phase0` `19/19`; `lint clot_desktop` `0` findings; `clot` release `2,730,400` B (`libc.so.6` only); `clot-desktop` `3,528,408` B (`Xvfb :99` w/ `XDG_RUNTIME_DIR` `rc=124`, `0` stderr).
- **External blocking gates for `v0.4.0` release:**
  1. Push `feature/desktop-gui` (`[ahead 9]`) and `agent/qa` (`[ahead 3]`) (clears HTTP `403` block) and trigger GitHub Actions CI on `e3a6b3d`+.
  2. Verify **`QA-085`** (Option 1 `ui.desktop` `.Git` pin `e6c42ddbd582`) passes live `windows-latest` CI (all `clot_desktop` tests execute instead of `refused`, and all 26 root `fail cases=1` match `$rootAllow` with `0` unexpected failures).
  3. Complete external interactive checks on **macOS `arm64`** (AppKit/Metal), **Windows `x86_64`** (Win32/DComp/D3D12), and **native Linux GPU/Wayland desktop**.

## Next Role Actions

- **QA session (Round 4):**
  - Re-verify `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` on Linux `x86_64` (`[warn:malformed_gguf]` in `Scan Diagnostics` and crisp bottom padding on long wrapped paths at `800x540`).
  - Once pushed, audit GitHub Actions CI across all 4 jobs (especially `windows-latest` `QA-085` Option 1) plus macOS/Windows/native-Linux-GPU interactive reports before issuing final `v0.4.0` `PASS` release sign-off.
- **Builder session:**
  - Read this file, `docs/coordination/BUILDER-STATE.md`, `AGENTS.md`, and `.agents/skills/blood/SKILL.md`.
  - Address any QA Round 4 finding or `windows-latest` CI failure on `QA-085` Option 1 once pushed. Do not broaden `$rootAllow` or skip tests.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `local agent/qa` @ `43bd108ee249835bb043f7b7ceab1e7c869d52b5`

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`

## Local-Only Work Status

- All Round 1–4 commits on `feature/desktop-gui` (`[ahead 9]`) and Round 1–3 commits on `agent/qa` (`[ahead 3]`) remain local-only due to HTTP `403`.
- `$HOME/.local/wgpu-native` (`v29.0.1.1` + `bin/wgpu-clang`), `$HOME/.cache/blood-builder`, `$HOME/.cache/blood-builder-p0`, and gitignored `target/{clot,clot-desktop}` reside locally.

