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
| Full workspace tests | `BLOOD_CC=clang-19 blood test --timeout 120` | **`PASS`** (`82/82`: `77` core + `5` desktop) |
| VM property tests | `BLOOD_CC=clang-19 blood test --engine vm -k "(VM)"` | **`PASS`** (`3/3`, `cases=8` each) |
| Standalone CLI build | `blood build clot.main --release --opt 3 -o target/clot` | **`PASS`** (`2,726,304` B, `0.3.2`, `ldd`: `libc.so.6` only) |
| Phase 0 suite | `(cd phase0 && blood check && blood lint && blood test)` | **`PASS`** (`19/19`, `0` lint findings) |
| **Linux `x86_64` GUI (this VM)** | `BLOOD_CC=clang-19 blood build clot_desktop.main` | **`BUILD PASS`** (`3,430,088` B, without `wgpu-native`); **`LAUNCH`/`INTERACTIVE`: `BLOCKED`** (`rc=2`; Blood `0.0.25` refuses `-I$HOME/.local/wgpu-native/include` outside external `ui` package root — `docs/BLOOD-RESEARCH.md` §5.2) |
| **Linux GUI (with `/usr/local` `wgpu-native` v29)** | Install `wgpu-native` `v29.0.1.1` to `/usr/local/{include,lib}` | **`NOT TESTED`** (external QA) |
| **macOS `arm64` GUI** | Xcode CLT 16.3+ (AppKit/Metal/CoreText) | **`NOT TESTED`** (external QA) |
| **Windows `x86_64` GUI** | Experimental Blood UI (Win32/DComp/D3D12/DirectWrite) | **`NOT TESTED`** (external QA) |

---

## 3. Independent QA Checklist (`feature/desktop-gui`)

- [ ] **Linux (root `/usr/local` `wgpu-native` v29), macOS `arm64`, Windows `x86_64`:** Build `clot-desktop`, launch with isolated `--config <tmp>/config.json --index <tmp>/index.json`, verify window resize, keyboard navigation (`Tab`, `Cmd/Ctrl+R`, `Escape`), dark/light toggle, folder picker (native on macOS/Windows, graceful path-input fallback on Linux), and clean shutdown.
- [ ] **CLI/GUI equivalence:** Scan synthetic Ollama/LM Studio/HF/llama.cpp/custom fixtures via both `clot` and `clot-desktop`; verify matching model counts, duplicate groups, hard-linked groups, `logical_upper_bound` wording, verification counters, and doctor checks.
- [ ] **Large lists & non-blocking workers:** Verify scrolling/filtering/sorting remains responsive during scans/hashing, repeated clicks do not submit duplicate jobs, and cooperative cancel works on read-only jobs.
- [ ] **Phase C safety & stale previews:** Verify dry-run preview is required before Apply Share/Apply Move, modifying a previewed file aborts Apply as stale, Ollama/HF protected paths are refused, Rollback confirmation dialog works, closing during a running mutation stays blocked until atomic completion, and concurrent CLI/GUI lock access behaves safely.
- [ ] **Edge cases & packaging:** Test Unicode, spaces, long paths, symlinks/hard links, malformed GGUF/Safetensors, empty/missing dirs, permission errors, and confirm `clot` CLI still builds/runs independently without GUI packages or display server.

