# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Active Branch / Milestone:** **`feature/desktop-gui`** — **`v0.4.0` "Native Desktop GUI — Blood UI"** (merged `origin/agent/dev` @ `ec43416eaecf5ec09db688a1e77420adb8f59c55` via `522e366adf106d59221e92ed7428581ad1f9a8b2`; **`BLOCKED` on 2 native macOS gates — draft PR ready, do NOT merge yet**)  
**Latest Released CLI Tag:** **Clot `v0.3.2`** (`f33d291`, **`PASS`** across all 4 CLI CI platforms — `origin/agent/qa` @ `65fcaea` §30)  
**Date:** 2027-01-01

---

## 1. Git Identity & Technology Exception

- **Exact Branch / Candidate Identities:**
  - **Latest code candidate (`src/` + `desktop/src/`):** `27250cc978938a368bfb54efb5714284f045fbb5`
  - **Latest test & CI-green candidate:** `cce5bffb936430863e7a9d09cccbf133166836f3` (adds `content_root_key()` macOS body-wrapper assertion helper in `desktop/tests/desktop_tests.blood`; CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) **`4/4` green**)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **Latest prior committed QA SHA:** `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (Round 5 §37 on `origin/agent/qa`, parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`; §38 follow-up lands on `origin/agent/qa`)
  - **Protected refs untouched:** `agent/dev`, `main`, `agent/qa`, and tags `v0.3.0`/`v0.3.1`/`v0.3.2`.
- **Blood UI Stack (`ADR-011`, `AGENTS.md` §1.3):**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` in root `workspace.blood` and `phase0/package.blood`.
  - Locked first-party UI packages (`package.lock`): `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (upstream PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`): `ui` (`allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"]`), `ui.app`, `ui.desktop`, `ui.tokens`, `motion`.
  - Root `package.blood` (`clot` CLI) stays **zero `pkg/*`, zero FFI, zero GUI linkage** (`ldd target/clot` shows only `libc.so.6`).
- **Deferred Backlog (`v0.5.0+`):** `ADR-010` / [Issue #3](https://github.com/LegioN2004/Clot/issues/3) disk-space subprocess replacement, `ADR-009` resumable downloads & user-facing inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), and Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop the `.Git` override on `ui.desktop`.
- **Disclaimers:** Blood `0.0.25` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero foreign-language GUI frameworks; OS subprocesses remain limited to `StorageInfo.Host` disk-space queries (`ADR-001`).

---

## 2. Verification Gates & Per-Platform Status Matrix

| Gate / Platform | Command / Env | Status |
|---|---|---|
| Workspace type/effect check | `BLOOD_DB="$HOME/.cache/blood-builder" blood check` | **`PASS`** (`ok: check`) |
| Desktop lint (`{"lexicon": true}`) | `blood lint clot_desktop` | **`PASS`** (`ok: 0 lint findings`) |
| Core lint (`{"lexicon": true}`) | `blood lint clot` | **`PASS`** (`0` err/warn, `7` pre-existing advice) |
| Full workspace tests | `blood test --timeout 120` | **`PASS`** (`88/88`: `79` executed, `9` cached; `0` failed/skipped/refused) |
| VM property tests | `blood test --engine vm -k "(VM)"` | **`PASS`** (`3/3`, `cases=8` each) |
| Standalone CLI build | `blood build clot.main --release --opt 3 -o target/clot` | **`PASS`** (`2,730,400` B, `0.3.2`, `ldd`: `libc.so.6` only) |
| Phase 0 suite | `(cd phase0 && BLOOD_DB="$HOME/.cache/blood-builder-p0" blood check && blood lint && blood test)` | **`PASS`** (`19/19`, `0` lint findings) |
| **Linux `x86_64` GUI (CI + `Xvfb :99` + `llvmpipe`)** | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | **`PASS`** — CI `53087395841` (`88/88`, VM `3/3`, `phase0` `19/19`, `clot-desktop` `0.4.0` headless `rc=2`); QA §37 (`6254d4e` on `27250cc`: `3,548,888` B, `BUILD/LAUNCH/INTERACTIVE PASS`). Native desktop GPU/Wayland: **`NOT TESTED`**. |
| **Linux `arm64` (`ubuntu-24.04-arm`)** | GitHub Actions CI `53087395841` | **CLI/tests `PASS`** (`88/88`, VM `3/3`, `phase0` `19/19`, `clot_desktop` lint only). Desktop binary build/launch: **`NOT TESTED`** (not built in CI). |
| **macOS `arm64` (`macos-15` APFS / Sequoia `15.8.3` M4)** | Xcode CLT 16.3+ (AppKit/Metal 3/CoreText) | **`BLOCKED` (2 merge/release gates)** — CI `53087395841` `88/88` (`clot_desktop` lint only; binary not built in CI). Earlier M4 launch/AX E2E passed, but merge/release is held on: (1) **live screenshot for `27250cc`/`cce5bff`** confirming unified toolbar traffic-light clearance at normal (`1140x760`) & minimum (`800x540`) sizes; (2) **unresolved Apple M4 10-core `PoolTasks` spin** (`85/87`, `937.3% CPU` in 2 concurrent tests — NOT dismissed because CI passed). |
| **Windows `x86_64` (`windows-latest` NTFS / Clang 23.1.7)** | Win32/DComp/D3D12/DirectWrite | **`QA-084` & `QA-085` `CLOSED`** — CI `53087395841` `62/88` (`26/26` exact `$rootAllow` symlink `ENOSYS`), `phase0` `17/19` (`2/2` exact symlink allowlist), VM `3/3`, non-symlink regression `1/1`, `clot_desktop` lint `0` findings. Prior Clang `23.1.7` native `clot-desktop.exe` (`3,657,216` B) built/launched; CI does not build/launch desktop binary. Interactive GUI QA: **`NOT TESTED`**. |

### Merge / Release Blockers vs. Accepted Limitations & Untested Scope

- **Actual Merge / Release Blockers (2 remaining native macOS gates — do NOT merge draft PR yet):**
  1. **Live macOS Sequoia screenshot for `27250cc`/`cce5bff`:** Confirm `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left clearance) traffic-light alignment at both normal (`1140x760`) and minimum (`800x540`) window sizes.
  2. **Unresolved Apple M4 10-core `PoolTasks` spin:** User's local macOS Sequoia `15.8.3` run hit `85/87` with `937.3% CPU` spin in 2 concurrent tests. Not dismissed as harmless because `macos-15` CI `53087395841` passed `88/88`. Repro: `BLOOD_THREADS=1 blood test --timeout 120` and `sample <pid> 2`.
- **Unsupported / Untested Platform Behavior:**
  - Linux `ui.desktop` folder picker returns `Unsupported` (path-input fallback provided).
  - Blood UI `0.0.25` has no text clipboard API (manual selectable copy field provided).
  - `ui.FieldSpec` has no Enter/submit callback (`inspect_path` uses the explicit Inspect button).
  - CI does not build or launch `clot-desktop` on `ubuntu-24.04-arm`, `macos-15`, or `windows-latest`.
  - Native desktop GPU/Wayland Linux `x86_64`/`arm64`, interactive Windows GUI QA, and `x86_64-apple-darwin` remain `NOT TESTED`.
- **Non-Blocking Accepted Limitations:**
  - `QA-024`: CoW extent accounting remains `recoverable_bytes_mode: "logical_upper_bound"`.
  - `QA-048`: Safetensors trailing binary bytes past `data_offsets` end (`ADR-009`).
  - Soft Light-theme disabled `Add Folder` button contrast; `Confirm Rollback` long `tx_id` mid-hex wrap; synthetic `inode_low: 999999`/`dev: 1` negligible collision risk in `desktop_tests.blood`.

### Test/CI-Green Candidate `cce5bffb936430863e7a9d09cccbf133166836f3` — CI `53087395841` (`4/4` Green, 2027-01-01)
- **Fix:** Added `content_root_key()` helper in `desktop/tests/desktop_tests.blood` selecting `win_root -> root -> body` on macOS (`mac_chrome == true`) and `win_root -> root` elsewhere, resolving the 3 macOS scene key assertions that failed on intermediate CI run `52984396339` (`43f99a3`). Zero production code or layout changes vs `27250cc`.
- **CI Run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) (`SUCCESS` `4/4`):** `ubuntu-24.04` `88/88` + headless `clot-desktop` `rc=2`, `ubuntu-24.04-arm` `88/88`, `macos-15` `88/88`, `windows-latest` `62/88` (`26/26` exact `$rootAllow`) + `phase0` `17/19` (`2/2` exact symlink allowlist). **`QA-084` reconciled `CLOSED`; `QA-069`–`QA-090` all `CLOSED`.**

### Code Candidate `27250cc978938a368bfb54efb5714284f045fbb5` — Round 5 Cross-Platform Polish & Windows CI Fix (2026-12-31)
- **macOS Unified Chrome:** Enabled `ui.app.Toolbar.Unified { sidebar_w: 0.0 }` on macOS and added `draw_app_with_chrome(..., mac_chrome: bool)` (`52pt` flush header, `84pt` left clearance, `1pt` `header_sep`). Verified headlessly (`app_title.x >= 80.0`, `ui.lint_layout == 0` at `1140x760` and `800x540`); live macOS screenshot still pending.
- **`QA-090` Full-Window Dialog Scrim & Rollback Label:** Wrapped root view in `v.stack("win_root", ui.Box.fill())` so `Confirm Rollback` dialog covers 100% of `1140x760` (`x=0, y=0, w=1140, h=760`). Added `rollback_mode_label(tx)` returning `"restored"` when `tx.status == "rolled_back"`. Both verified **`CLOSED`** by QA §37 (`6254d4e`).
- **Windows CI `QA-084` (closed in CI `53087395841`):** Verified non-`NotFound` stat error propagation on all OSes via `FaultFs` (`FaultOp.Stat`, `FaultKind.Denied`) and parent-dir identity mismatch on all OSes via synthetic `identity_only` `PreviewFingerprint`; real `ENOTDIR` and `Fs.symlink` tests remain active on POSIX. Zero allowlist broadening.
- **Windows Live Screenshot Polish:** Added `normalize_display_path`, `format_model_display_path`, and `split_display_path_parts` (no mixed `\`/`/` or mid-filename wraps at `800x540`); `primary_btn_kind` uses `.Secondary` for disabled `Primary` buttons (Light theme contrast); tightened `Storage & Health` (11 doctor checks) and `Settings` (`btn_save_cfg`) spacing to fit `1140x760`.

### Earlier Round — Code Candidate `340d9024b92b31096301f663f0fbb633dc5f7efe` — Round 3 Final Polish (`QA-087`–`QA-089`, `local agent/qa @ 84d6cc2055f48fecf5386296d68ebe165cadad8b`)
- **`QA-087` (LOW — Visual):** Raised `Models` `VList` row height (`MODEL_ROW_HEIGHT_PT=82.0`, row box `76.0pt`, `MODEL_LIST_VIEW_HEIGHT_PT=480.0`) and added UTF-8-boundary `middle_truncate_path` (`72` bytes, preserving basename) so long paths no longer clip descenders at `1140x760` or `800x540`.
- **`QA-088` (LOW — Visual/UX):** Replaced hardcoded `Fixed(260..420)` scroll/list heights across tabs with `h: .Fill` inside `h: .Fill` columns; wrapped all `v.field` inputs in rounded bordered `draw_bordered_field` containers (`t.surface` on outer rows, `t.bg` on cards); added `format_share_reason_gui` rewriting CLI dry-run flag text to `"preview — click Apply Share to execute"` without changing CLI output.
- **`QA-089` (LOW — Core accuracy):** Added `charge_saved_bytes` + `Set<FileIdKey>` tracking in `src/migrate.blood` `run_share` so hard-linked duplicate paths sharing one source inode are counted once per inode in both dry-run and apply `total_saved_bytes` / `ShareAction.saved_bytes`. Regression test added in `tests/migrate_tests.blood`.

### Earlier Round — Code Candidate `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` — Round 2 Remediation (`QA-082`–`QA-086`, verified `CLOSED` except `QA-085` awaiting Windows CI in `local agent/qa @ 84d6cc2`)
- **`QA-082` (MEDIUM):** `RefreshAll` skips `run_storage` when `try_load_index` returns no index (or failed), keeping the friendly onboarding notice on fresh launches instead of a red `Storage error: not found`.
- **`QA-083` (MEDIUM):** `apply_worker_outcome` retains `error`, `tech_detail`, and `.Failed` status when `o.cancelled && o.error.is_some()`; `AutoQuitCheck` + `should_auto_quit` blocks `.PollWorker` auto-quit whenever `outcome.error.is_some()`.
- **`QA-084` (LOW):** `capture_preview_snapshots_mode` propagates non-`NotFound` stat errors (`PreviewShare`/`PreviewMove` surface them explicitly) and snapshots the nearest existing parent directory (`stat_follow_os`, `identity_only`) for absent move destinations so retargeted symlinked parents invalidate previews.
- **`QA-085` (MEDIUM — Option 1, `CLOSED`):** Switched **only** `ui.desktop` in `desktop/package.blood` to `source: .Git` pinned to `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (upstream PR `#13413` dropping `<wchar.h>` from `win/desktop_win.c`; 0 direct `__asm__` tokens) and re-locked `package.lock` (`blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`); other 11 deps remain at `v0.0.25`. Verified `CLOSED` in CI `52978958793`, CI `53087395841`, and native Windows Clang `23.1.7`.
- **`QA-086` (LOW):** `src/ops.blood` uses `trim_view().is_empty()` in `validate_non_empty_opt` and `validate_non_empty_paths` so whitespace-only `--config`/`--index`/`--path` fail `InvalidConfig` without creating files.
- **Polish:** Clamped `model_scroll_y` on index updates, cleared stale `rollbacks` when `rollbacks_error` arrives without a fresh list, asserted `ui.lint_layout` `findings.len() == 0` (note: default config; `check_viewport_read` is `false`), and asserted `rect_of` for `sh_pw_0`, `mv_pw_0`, and `rb_err_row`. Note: `ui.FieldSpec` in `ui` `0.0.25` has no Enter/submit callback, so `inspect_path` remains explicit-button triggered.

### Earlier Round — Section 32 (`origin/agent/qa @ f5eb480`) Remediation Summary (`QA-069`–`QA-081`, all verified `CLOSED` in `03849db`)
- **`QA-069` (CRITICAL):** `SelectModel` clears stale `move_preview` on source change; `build_job_request` freezes `sp.options`/`mp.options` for `ApplyShare`/`ApplyMove`.
- **`QA-070` (HIGH):** `run_desktop` breaks immediately on `runner.open_error_count() > 0` and exits `rc=2` once (verified live with `DISPLAY="" WAYLAND_DISPLAY=""`).
- **`QA-071` (HIGH):** `PreviewFingerprint` tracks `existed`/`follow`; `PreviewMove` snapshots both source (`stat_follow_os`) and destination (`stat_os`) paths, rejecting newly created files/dangling symlinks.
- **`QA-072` (HIGH):** `SelectModel` guards on `is_busy(s)`; `main.blood` checks `!is_slot_active(slot)` before `join_active_tasks` so UI interactions never block on active workers.
- **`QA-073` (MEDIUM):** `.PollWorker` captures `had_close_wait` before `apply_worker_outcome` and keeps the window open on `.Failed` outcomes.
- **`QA-074` (MEDIUM):** Added locked reload-merge-save `clot.ops.run_config_update_settings` preserving concurrent `custom_dirs` edits under the sibling advisory lock.
- **`QA-075` (MEDIUM):** Added `Msg.SetInspectTarget` so editing `inspect_path` never triggers `.Inspect` per keystroke.
- **`QA-076` (MEDIUM):** Added `execute_job_with_slot` checking `slot.cancel_requested` between worker phases on read-only jobs and updated Cancel labels to state exact safe-step boundaries; removed unwired `execute_job` wrapper.
- **`QA-077` (MEDIUM):** Rendered every warning line in `sp.plan.warnings` and `mp.plan.warnings` in the Operations preview cards.
- **`QA-078` (LOW):** Added `record_sub_error` and `rollbacks_error` so `run_doctor`, `run_storage`, `try_load_index`, and `list_rollback_txs` failures surface explicitly.
- **`QA-079` (LOW):** Strict `parse_desktop_args` (`--help`/`-h`, `--version`/`-V`, empty/dangling/unknown rejected `rc=2` before opening `Runner`); `QuitRequested` matches `CloseRequested` read-only cancel/wait; header badge displays `v0.4.0 · core v0.3.2`.
- **`QA-080` (LOW):** Replaced 250-row `v.scroll` cap with virtualized `ui.VList` (`v.list` + wheel `on_input` + `Prev`/`Next` buttons), verified with 400 rows + `ui.lint_layout`; honest manual-copy notice because `ui` `0.0.25` has no text clipboard API.
- **`QA-081` (LOW):** Added `blood pkg fetch` to `README.md` & `.github/workflows/ci.yml`, added `feature/desktop-gui` CI trigger + `clot_desktop` lint/build/headless-`rc=2` check on Linux `x86_64`, and synced `docs/REQUIREMENTS.md` R5, `docs/DECISIONS.md` ADR-011, and `docs/BLOOD-RESEARCH.md` §5.

---

## 3. Independent QA Checklist (`feature/desktop-gui`)

- [ ] **Linux (root `/usr/local` `wgpu-native` v29), macOS `arm64`, Windows `x86_64`:** Build `clot-desktop`, launch with isolated `--config <tmp>/config.json --index <tmp>/index.json`, verify window resize, keyboard navigation (`Tab`, `Cmd/Ctrl+R`, `Escape`), dark/light toggle, folder picker (native on macOS/Windows, graceful path-input fallback on Linux), and clean shutdown.
- [ ] **CLI/GUI equivalence:** Scan synthetic Ollama/LM Studio/HF/llama.cpp/custom fixtures via both `clot` and `clot-desktop`; verify matching model counts, duplicate groups, hard-linked groups, `logical_upper_bound` wording, verification counters, and doctor checks.
- [ ] **Large lists & non-blocking workers:** Verify scrolling/filtering/sorting remains responsive during scans/hashing, repeated clicks do not submit duplicate jobs, and cooperative cancel works on read-only jobs.
- [ ] **Phase C safety & stale previews:** Verify dry-run preview is required before Apply Share/Apply Move, modifying a previewed file aborts Apply as stale, Ollama/HF protected paths are refused, Rollback confirmation dialog works, closing during a running mutation stays blocked until atomic completion, and concurrent CLI/GUI lock access behaves safely.
- [ ] **Edge cases & packaging:** Test Unicode, spaces, long paths, symlinks/hard links, malformed GGUF/Safetensors, empty/missing dirs, permission errors, and confirm `clot` CLI still builds/runs independently without GUI packages or display server.

