# Clot External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Active Branch / Milestone:** **`feature/desktop-gui`** — **`v0.4.0` "Native Desktop GUI — Blood UI"** (branched from `agent/dev` @ `e69bea5`, **`ready_for_QA`** pending per-platform desktop launches)  
**Latest Released CLI Tag:** **Clot `v0.3.2`** (`f33d291`, **`PASS`** across all 4 CLI CI platforms — `origin/agent/qa` @ `65fcaea` §30)  
**Date:** 2026-12-30

---

## 1. Git Identity & Technology Exception

- **Branches:** `feature/desktop-gui` (active GUI work; `agent/dev`, `main`, `agent/qa`, and tags `v0.3.0`/`v0.3.1`/`v0.3.2` untouched).
- **Blood UI Stack (`ADR-011`, `AGENTS.md` §1.3):**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` in root `workspace.blood`.
  - Locked first-party UI packages (`package.lock`, rev `427981f4d5a5`, `12` deps): `ui` (`allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"]`), `ui.app`, `ui.desktop`, `ui.tokens`, `motion`.
  - Root `package.blood` (`clot` CLI) stays **zero `pkg/*`, zero FFI, zero GUI linkage** (`ldd target/clot` shows only `libc.so.6`).
- **Deferred Backlog (`v0.5.0+`):** `ADR-010` / [Issue #3](https://github.com/LegioN2004/Clot/issues/3) disk-space subprocess replacement, `ADR-009` downloads & inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), and Blood `v0.0.28+` evaluation.
- **Disclaimers:** Blood `0.0.25` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees. Zero foreign-language GUI frameworks; OS subprocesses remain limited to `StorageInfo.Host` disk-space queries (`ADR-001`).

---

## 2. Verification Gates & Per-Platform Status Matrix

| Gate / Platform | Command / Env | Status |
|---|---|---|
| Workspace type/effect check | `BLOOD_CC=clang-19 blood check` | **`PASS`** (`ok: check`) |
| Desktop lint (`{"lexicon": true}`) | `BLOOD_CC=clang-19 blood lint clot_desktop` | **`PASS`** (`ok: 0 lint findings`) |
| Core lint (`{"lexicon": true}`) | `BLOOD_CC=clang-19 blood lint clot` | **`PASS`** (`0` err/warn, `7` pre-existing advice) |
| Full workspace tests | `BLOOD_CC=clang-19 blood test --timeout 120` | **`PASS`** (`83/83`: `77` core + `6` desktop) |
| VM property tests | `BLOOD_CC=clang-19 blood test --engine vm -k "(VM)"` | **`PASS`** (`3/3`, `cases=8` each) |
| Standalone CLI build | `blood build clot.main --release --opt 3 -o target/clot` | **`PASS`** (`2,726,304` B, `0.3.2`, `ldd`: `libc.so.6` only) |
| Phase 0 suite | `(cd phase0 && blood check && blood lint && blood test)` | **`PASS`** (`19/19`, `0` lint findings) |
| **Linux `x86_64` GUI (this VM)** | `BLOOD_CC=clang-19 blood build clot_desktop.main` | **`BUILD PASS`** (`3,434,184` B, without `wgpu-native`); `--help`/`--version` `rc=0`, bad/empty flags `rc=2`, headless launch exits **cleanly once** with `rc=2` (`QA-070` fixed); **`LAUNCH`/`INTERACTIVE`: `BLOCKED`** (Blood `0.0.25` refuses `-I$HOME/.local/wgpu-native/include` outside external `ui` package root — `docs/BLOOD-RESEARCH.md` §5.2) |
| **Linux GUI (with `/usr/local` `wgpu-native` v29)** | Install `wgpu-native` `v29.0.1.1` to `/usr/local/{include,lib}` | **`NOT TESTED`** (external QA) |
| **macOS `arm64` GUI** | Xcode CLT 16.3+ (AppKit/Metal/CoreText) | **`NOT TESTED`** (external QA) |
| **Windows `x86_64` GUI** | Experimental Blood UI (Win32/DComp/D3D12/DirectWrite) | **`NOT TESTED`** (external QA) |

### Section 32 (`origin/agent/qa @ f5eb480`) Remediation Summary (`QA-069`–`QA-081`)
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

