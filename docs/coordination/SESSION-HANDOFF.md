# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** `READY_FOR_QA`
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`
- **Current SHA Under Next QA Review:** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`
- **Previous SHA Reviewed by QA:** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (`FAIL` — `QA-069`–`QA-081` all `CLOSED`, new `QA-082`–`QA-086`)
- **Latest QA Report / Test SHA:** `origin/agent/qa` @ `03849db1731e51062a1431baae2f58958139992a`
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (`blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Round 2 Summary (`f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f`)

- **All Round 1 QA findings (`QA-082`–`QA-086` + polish nits) addressed:**
  - `QA-082`: fresh `RefreshAll` without index skips `run_storage`, preserving onboarding notice.
  - `QA-083`: cancel-with-error retains `error`/`tech_detail`/`.Failed` and blocks deferred auto-quit via `AutoQuitCheck`/`should_auto_quit`.
  - `QA-084`: `capture_preview_snapshots_mode` propagates non-`NotFound` stat errors and records `identity_only` nearest-existing-parent snapshots for absent move destinations.
  - `QA-085` (Option 1): `ui.desktop` pinned via `source: .Git` to PR `#13413` (`e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`, `<wchar.h>` dropped, `0` direct `__asm__` tokens). Live `windows-latest` CI pending push.
  - `QA-086`: `trim_view().is_empty()` in `src/ops.blood` rejects whitespace-only `--config`/`--index`/`--path`.
  - Polish: scroll clamp on index update, stale `rollbacks` cleared on `rollbacks_error`, `ui.lint_layout == 0`, warning/error `rect_of` assertions.
- **Rootless Linux `wgpu-native v29.0.1.1` verified:** `$HOME/.local/wgpu-native/bin/wgpu-clang` builds `target/clot-desktop` (`3,520,216` B, `libwgpu_native.so` via baked rpath) and opens a live `1140x760` X11/Vulkan (`llvmpipe`) window on `Xvfb :99` with `0` stderr (`rc=124` on `timeout 6s`).
- **Gates:** `pkg fetch` (`12` deps), `load` (`ok`), `check` (`ok`), `lint clot` (`0` err/warn, `7` pre-existing advice), `lint clot_desktop` (`ok: 0 lint findings`), `blood test` (`85/85`), VM (`3/3`), `phase0` (`19/19`, `0` lint), `target/clot` (`2,726,304` B, `libc.so.6` only).

## Next Role Actions

- **QA (Round 2):** Independently verify `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` (including live `Xvfb :99` + `llvmpipe` interactive probes reusing `$HOME/.local/wgpu-native/bin/wgpu-clang` and `target/clot-desktop`).
- **User / Coordinator:** Resolve git push HTTP `403` (`ModelVault.git` / `Clot.git` token/app scope) so `feature/desktop-gui` commits push to GitHub and trigger live `windows-latest` CI verification of `QA-085` Option 1.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `origin/agent/qa` @ `03849db1731e51062a1431baae2f58958139992a`

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`

## Local-Only Work Status

- All Round 1 + Round 2 commits on `feature/desktop-gui` are **local-only** ahead of `origin/feature/desktop-gui` (`9b972f0`) due to HTTP `403` on `git push` (not bypassed).
- `$HOME/.local/wgpu-native` (`v29.0.1.1` + `bin/wgpu-clang`), `$HOME/.cache/blood-builder`, `$HOME/.cache/blood-builder-p0`, and gitignored `target/{clot,clot-desktop,clot-desktop-wgpu}` reside locally.
