# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin feature/desktop-gui` @ `9b972f06f681566ec7bbf4b58f9266697c968fb1`)
- **State:** `READY_FOR_QA`
- **Latest Builder Code Candidate SHA:** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`
- **Previous Code Candidate Reviewed by QA:** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (`FAIL` — `QA-069`–`QA-081` all `CLOSED`; new `QA-082`–`QA-086`)
- **Peer Branch / QA Ref:** `origin/agent/qa` @ `03849db1731e51062a1431baae2f58958139992a` (QA Round 1 report)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` in `workspace.blood` and `phase0/package.blood`
  - `package.lock`: `11` deps at `anomalyco/blood` commit `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + **`ui.desktop`** via `source: .Git` pinned to `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, hash `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`).
  - Blood stores: `$HOME/.cache/blood-builder` (workspace) and `$HOME/.cache/blood-builder-p0` (`phase0`); external pkg cache at `$HOME/.cache/blood/v1/pkgs`.
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`), wrapper `$HOME/.local/wgpu-native/bin/wgpu-clang`.
- **Last Completed Task:** Round 2 remediation (`QA-082`–`QA-086`, polish nits, rootless `wgpu-clang` build + live `Xvfb :99` `1140x760` launch verification, full verification gates, docs sync).
- **Current Task / Status:** `READY_FOR_QA` — candidate `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` ready for QA Round 2 (including live `Xvfb :99` + `llvmpipe` interactive probes).
- **Next Action:** QA reviews `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`; user/Coordinator resolves git push HTTP `403` so commits reach GitHub and trigger live `windows-latest` CI for `QA-085` Option 1.

## Findings Tracker

### Fixed (in `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`, Pending QA Round 2)
- `QA-082` (MEDIUM): Skipped `run_storage` in `RefreshAll` when `try_load_index` returns no index (or fails), preserving onboarding notice on fresh launches.
- `QA-083` (MEDIUM): Retained `error`, `tech_detail`, and `.Failed` status when `WorkerOutcome` is cancelled with error; extracted `AutoQuitCheck` + `should_auto_quit` blocking deferred auto-quit whenever `outcome.error.is_some()`.
- `QA-084` (LOW): Propagated non-`NotFound` stat errors from `capture_preview_snapshots_mode` (handled in `PreviewShare`/`PreviewMove`) and added `identity_only` nearest-existing-parent snapshot (`stat_follow_os`) for absent move destinations so retargeted symlinked parents invalidate previews.
- `QA-085` (MEDIUM — Option 1, **awaiting live Windows CI**): Pinned `ui.desktop` only to `anomalyco/blood` commit `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `0` direct `__asm__` tokens, `<wchar.h>` dropped). `windows-latest` CI cannot execute until push HTTP `403` is resolved.
- `QA-086` (LOW): Changed `validate_non_empty_opt` and `validate_non_empty_paths` in `src/ops.blood` to `trim_view().is_empty()`.
- Polish: `model_scroll_y` clamp on index shrink, stale `rollbacks` cleared when `rollbacks_error` arrives without fresh list, `ui.lint_layout` `findings.len() == 0` assertion, `rect_of` assertions for `sh_pw_0`/`mv_pw_0`/`rb_err_row`. Note: `ui.FieldSpec` in `ui` `0.0.25` has no Enter/submit callback (`inspect_path` stays button-triggered).

### Verified Closed (by QA Round 1 @ `03849db1731e51062a1431baae2f58958139992a`)
- `QA-069` through `QA-081`.

## Round 2 Verification Evidence (`f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`)

- `blood pkg fetch` (`rc=0`): `pkg: 12 verified dependencies`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood load .` (`rc=0`): `ok: load`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood check` (`rc=0`): `ok: check`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot` (`rc=0`): `0` err/warn (`7` pre-existing advice)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop` (`rc=0`): **`ok: 0 lint findings`**
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120` (`rc=0`): **`ok listed=0 picked=85 executed=84 passed=85 failed=0 skipped=0 refused=0 cached=1`**
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"` (`rc=0`): `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0`
- `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood load . && blood check && blood lint && blood test)` (`rc=0`): `ok: 0 lint findings`, `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood build clot.main --release --opt 3 -o target/clot` (`rc=0`): `2,726,304` B, `0.3.2`, `ldd`: `libc.so.6` only
- `BLOOD_DB="$HOME/.cache/blood-builder" BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` (`rc=0`): `3,520,216` B, `libwgpu_native.so => /home/antigravity/.local/wgpu-native/lib/libwgpu_native.so`
- `target/clot-desktop` probes:
  - `--version` -> `rc=0` (`0.4.0`), `0` stderr
  - `--help` -> `rc=0`, `2` stdout lines, `0` stderr
  - `DISPLAY="" WAYLAND_DISPLAY="" timeout 6s ...` -> `rc=2`, `2` stderr lines (`no Wayland or X11 display...`)
  - `DISPLAY=:99 WAYLAND_DISPLAY="" timeout 6s ...` (no `LD_LIBRARY_PATH`) -> `xdotool`: `wid=2097152 name='Clot — Universal Local AI Model Manager' WIDTH=1140 HEIGHT=760`, exit `rc=124`, `0` stdout, `0` stderr

## Platform Coverage & Blockers

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (this VM, `Xvfb :99` + `llvmpipe`) | `PASS` (standalone offline verified) | **`BUILD + LIVE LAUNCH PASS`** | Interactive Round 2 QA pending |
| Linux `arm64` (CI run `52898187012`) | `PASS` (`83/83` on `9b972f0`) | `NOT BUILT` | CI gates desktop binary to `linux-x86_64` |
| macOS `arm64` (CI run `52898187012`) | `PASS` (`83/83` on `9b972f0`) | `NOT TESTED` | External interactive run pending |
| Windows `x86_64` (CI run `52898187012` failed on `9b972f0`) | `PASS` (CLI + VM + `QA-050`; `26` exact symlink ENOSYS) | **`FIX IMPLEMENTED — AWAITING CI`** | `QA-085` Option 1 pending push (`HTTP 403`) |

## Workspace Hygiene
- **Local artifacts (gitignored):** `target/clot`, `target/clot-desktop`, `target/clot-desktop-wgpu`. `$HOME/.local/wgpu-native` kept for QA reuse.
- **Background processes:** None running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only commits ahead of `origin/feature/desktop-gui` (`9b972f0`).** No credential workarounds attempted.
