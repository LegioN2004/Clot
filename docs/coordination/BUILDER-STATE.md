# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin feature/desktop-gui` @ `9b972f06f681566ec7bbf4b58f9266697c968fb1`)
- **State:** `READY_FOR_QA`
- **Latest Builder Code Candidate SHA:** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Previous Code Candidate Reviewed by QA:** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` (Linux `x86_64` **`PASS`** across BUILD/LAUNCH/INTERACTIVE; `QA-069`–`QA-084` & `QA-086` `CLOSED`; `QA-085` awaiting Windows CI; new LOW `QA-087`–`QA-089`)
- **Peer Branch / QA Ref:** `local agent/qa` @ `84d6cc2055f48fecf5386296d68ebe165cadad8b` (local-only; HTTP `403` blocked pushing `agent/qa` as well)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` in `workspace.blood` and `phase0/package.blood`
  - `package.lock`: `11` deps at `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) at `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (`blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`) — untouched in Round 3.
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` + `bin/wgpu-clang`.
- **Last Completed Task:** Round 3 final polish (`QA-087`–`QA-089`, regression tests, verification gates, docs sync).
- **Current Task / Status:** `READY_FOR_QA` — candidate `340d9024b92b31096301f663f0fbb633dc5f7efe` ready for final quick QA verification (visual re-check of `QA-087`/`QA-088` screenshots + `QA-089`).
- **Next Action:** QA verifies `340d9024b92b31096301f663f0fbb633dc5f7efe`; user/Coordinator resolves git push HTTP `403` to push branches and trigger live `windows-latest` CI for `QA-085` Option 1.

## Findings Tracker

### Fixed in Round 3 (`340d9024b92b31096301f663f0fbb633dc5f7efe`, Pending Final QA Check)
- `QA-087` (LOW — Visual): Raised `Models` `VList` row height (`MODEL_ROW_HEIGHT_PT=82.0`, row `76.0pt`, `MODEL_LIST_VIEW_HEIGHT_PT=480.0`) + UTF-8-boundary `middle_truncate_path` (`72` bytes, preserving basename).
- `QA-088` (LOW — Visual/UX): Replaced hardcoded `Fixed(260..420)` heights on main tab scroll/list containers with `h: .Fill` inside `h: .Fill` columns; wrapped all `v.field` inputs in `draw_bordered_field` contrast boxes (`t.surface` on outer rows, `t.bg` on cards); added `format_share_reason_gui` rewriting CLI dry-run flag text to `"preview — click Apply Share to execute"`.
- `QA-089` (LOW — Core): Added `charge_saved_bytes` + `Set<FileIdKey>` tracking in `src/migrate.blood` `run_share` (dry-run & apply) so hard-linked duplicate paths sharing one source inode are counted once.

### Open / Blocked Externally
- `QA-085` (MEDIUM — Option 1): **`FIX IMPLEMENTED — AWAITING WINDOWS CI`** (live `windows-latest` CI blocked until HTTP `403` push issue is resolved).

### Verified Closed (by QA Round 2 `local agent/qa @ 84d6cc2055f48fecf5386296d68ebe165cadad8b`)
- `QA-069`–`QA-084` and `QA-086`.

## Round 3 Verification Evidence (`340d9024b92b31096301f663f0fbb633dc5f7efe`)

- `BLOOD_DB="$HOME/.cache/blood-builder" blood check` (`rc=0`): `ok: check`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot` (`rc=0`): `0` err/warn (`7` pre-existing advice)
- `BLOOD_DB="$HOME/.cache/blood-builder" blood lint clot_desktop` (`rc=0`): **`ok: 0 lint findings`**
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --timeout 120` (`rc=0`): **`ok listed=0 picked=86 executed=77 passed=86 failed=0 skipped=0 refused=0 cached=9`**
- `BLOOD_DB="$HOME/.cache/blood-builder" blood test --engine vm -k "(VM)"` (`rc=0`): `3/3` passed (`cases=8` each)
- `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)` (`rc=0`): `ok: 0 lint findings`, `19/19` passed (`cached=3`)
- `blood build clot.main --release --opt 3 -o target/clot` (`rc=0`): `2,730,400` B (`0.3.2`, `ldd`: `libc.so.6` only)
- `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` (`rc=0`): `3,528,408` B
- `target/clot-desktop` probes: `--version` `rc=0` (`0.4.0`), `--help` `rc=0`, `DISPLAY="" WAYLAND_DISPLAY=""` `rc=2` (`2` stderr lines), `DISPLAY=:99` (rpath, no `LD_LIBRARY_PATH`) live `1140x760` window `'Clot — Universal Local AI Model Manager'` (`wid=2097152`), `rc=124`, `0` stdout, `0` stderr.

## Platform Coverage & Blockers

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (this VM, `Xvfb :99` + `llvmpipe`) | `PASS` | **`PASS` (Round 2 `84d6cc2` on `f4caf02`)**; Round 3 `340d902` visual re-check pending | None |
| Linux `arm64` (CI) | `PASS` (`83/83` on `9b972f0`) | `NOT BUILT` | CI gates desktop binary to `linux-x86_64` |
| macOS `arm64` (CI) | `PASS` (`83/83` on `9b972f0`) | `NOT TESTED` | External interactive run pending |
| Windows `x86_64` | `PASS` (CLI + VM + `QA-050`; `26` exact symlink ENOSYS) | **`FIX IMPLEMENTED — AWAITING WINDOWS CI`** | HTTP `403` push block |

## Workspace Hygiene
- **Untouched manifests/CI:** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`.
- **Local artifacts (gitignored):** `target/{clot,clot-desktop,clot-desktop-wgpu}`. `$HOME/.local/wgpu-native` kept.
- **Background processes:** None running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only commits ahead of `origin/feature/desktop-gui` (`9b972f0`).**
