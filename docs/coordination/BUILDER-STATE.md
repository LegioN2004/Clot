# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui`; synced and pushed — draft PR ready, **do NOT merge** until both native macOS gates clear)
- **State:** **`BLOCKED`** (solely on the 2 remaining native macOS merge/release gates below)
- **Exact Identities (kept strictly separate):**
  - **Latest code candidate (`src/` + `desktop/src/`):** `27250cc978938a368bfb54efb5714284f045fbb5`
  - **Latest test/CI-green candidate:** `cce5bffb936430863e7a9d09cccbf133166836f3` (adds `content_root_key()` macOS body-wrapper assertion helper in `desktop/tests/desktop_tests.blood`; zero production code changes vs `27250cc`)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) (`cce5bff`):** **`SUCCESS 4/4`**
  - **Latest prior committed QA SHA:** `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (Round 5 §37 on `origin/agent/qa`, parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`; QA §38 follow-up lands on `origin/agent/qa`)
  - **Previous historical refs:** Round 4 code `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` / checkpoint `8c51b41ed5655f02746fadb836a1bc0101c8ff82` / CI `52978958793`; intermediate Round 5 docs `641ce429368da0b38bc27f719bd43c0471564096` / `43f99a3` / CI `52984396339` (3 macOS scene key assertions fixed in `cce5bff`).
- **Toolchain & Lock Revisions (untouched):**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` (SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Merged `origin/agent/dev` (`ec43416`) into `feature/desktop-gui` (`522e366`, resolving `README.md` only, preserving all `agent/dev` wording/formatting and `v0.4.0` desktop docs) and reconciled all product/coordination docs with verified CI `53087395841` (`4/4` green) and zero production code/test edits vs `cce5bff`.
- **Current Task / Status:** `BLOCKED` solely on the 2 native macOS merge/release gates below. Draft PR is ready for review; **do NOT merge** until both gates clear.
- **Next Action:**
  1. **User / macOS host:** Capture live macOS Sequoia screenshot for `27250cc`/`cce5bff` confirming unified toolbar traffic-light clearance at normal (`1140x760`) and minimum (`800x540`) window sizes.
  2. **User / macOS host:** Investigate Apple M4 10-core `PoolTasks` spin (`85/87`, `937.3% CPU` in 2 concurrent tests) via `BLOOD_THREADS=1 blood test --timeout 120` and `sample <pid> 2`.
  3. Never modify `agent/dev`, `main`, `agent/qa`, `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, or release tags.

## Findings Tracker (`QA-069`–`QA-090` All `CLOSED`)

- **`QA-069`–`QA-083`, `QA-086`–`QA-089`:** **`CLOSED`** (verified prior rounds & QA §37 `6254d4e`).
- **`QA-084` (`desktop_tests.blood` Windows CI stat/parent-identity test):** **`CLOSED`** — fixed cross-platform in `27250cc` via `FaultFs` (`FaultOp.Stat`, `FaultKind.Denied`) + synthetic `identity_only` `PreviewFingerprint`; passed `windows-latest` CI [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) with `0` non-allowlisted failures (`26/26` exact `$rootAllow`).
- **`QA-085` (PR `#13413` Windows `clot-desktop.exe` build):** **`CLOSED`** (`ui.desktop` `.Git` pin `e6c42ddbd582`; CI `52978958793`/`53087395841` `0` refused + user Clang `23.1.7` live window).
- **`QA-090` (Full-window `Confirm Rollback` dialog scrim) & `rollback_mode_label`:** **`CLOSED`** (verified in QA §37 `6254d4e`, `header/top/bottom diff=1.000`, `(restored)` label).

## Merge / Release Blockers vs. Non-Blocking Limitations

### Actual Merge / Release Blockers (2 Native macOS Gates)
1. **Live macOS Sequoia screenshot (`27250cc`/`cce5bff`):** Confirm `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left clearance) traffic-light alignment at normal (`1140x760`) and minimum (`800x540`) window sizes (headlessly verified `app_title.x >= 80.0`, `ui.lint_layout == 0`).
2. **Unresolved Apple M4 10-core `PoolTasks` spin:** User's local Sequoia `15.8.3` run hit `85/87` with `937.3% CPU` spin in 2 concurrent tests. **Not dismissed as harmless** because `macos-15` CI `53087395841` passed `88/88`. Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.

### Unsupported / Untested Platform Behavior
- Linux `ui.desktop` folder picker returns `Unsupported` (path-input fallback provided).
- Blood UI `0.0.25` has no text clipboard API (manual selectable copy field provided).
- `ui.FieldSpec` has no Enter/submit callback (`inspect_path` uses the Inspect button).
- CI does not build or launch `clot-desktop` on `ubuntu-24.04-arm`, `macos-15`, or `windows-latest`.
- Native desktop GPU/Wayland Linux `x86_64`/`arm64`, interactive Windows GUI QA, and `x86_64-apple-darwin` remain `NOT TESTED`.

### Non-Blocking Accepted Limitations
- `QA-024`: CoW extent accounting remains `recoverable_bytes_mode: "logical_upper_bound"`.
- `QA-048`: Safetensors trailing binary bytes (`ADR-009`).
- Soft Light-theme disabled `Add Folder` contrast; `Confirm Rollback` long `tx_id` mid-hex wrap; synthetic `inode_low: 999999`/`dev: 1` negligible collision risk in `desktop_tests.blood`.

## CI Run `53087395841` Summary (`cce5bffb936430863e7a9d09cccbf133166836f3`)

| Platform | Core & Workspace Tests | `phase0` | GUI (`clot-desktop`) |
|---|---|---|---|
| Linux `x86_64` (`ubuntu-24.04`) | **`PASS`** (`88/88`, VM `3/3`) | **`PASS`** (`19/19`) | **`PASS`** — CI built `0.4.0` + headless `rc=2`; QA §37 (`6254d4e` on `27250cc`) **`BUILD/LAUNCH/INTERACTIVE PASS`** |
| Linux `arm64` (`ubuntu-24.04-arm`) | **`PASS`** (`88/88`, VM `3/3`) | **`PASS`** (`19/19`) | Lint only (`0` findings); desktop binary not built in CI |
| macOS `arm64` (`macos-15` APFS) | **`PASS`** (`88/88`, VM `3/3`) | **`PASS`** (`19/19`) | **`BLOCKED` (2 gates)** — lint only in CI; earlier M4 launch/AX E2E passed |
| Windows `x86_64` (`windows-latest` NTFS) | **`PASS`** (`62/88`, `26/26` exact `$rootAllow`, VM `3/3`, reg `1/1`) | **`PASS`** (`17/19`, `2/2` exact allowlist) | **`QA-084`/`QA-085` `CLOSED`** — lint only in CI; prior Clang `23.1.7` built/launched; interactive QA `NOT TESTED` |

## Deferred Workstreams (`v0.5.0+`)
- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` resumable downloads & user-facing inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`

## Workspace Hygiene & Historical Push Note
- **Code/test/manifest/lock/CI diff vs `cce5bff`:** None (merge `522e366` touches `README.md` only; this reconciliation commit touches docs only).
- **Untouched protected files:** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, `agent/qa`, `agent/dev`, `main`, release tags.
- **Push status:** Pushed to `origin/feature/desktop-gui` (earlier Round 4–5 HTTP `403` / local-only `[ahead N]` blocks are historical and resolved).
- **Background processes:** None left running.
