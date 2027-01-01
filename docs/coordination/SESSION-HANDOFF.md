# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`BLOCKED`** (**draft PR ready — do NOT merge** until both native macOS gates clear)
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Exact Identities (kept strictly separate):**
  - **Latest code candidate (`src/` + `desktop/src/`):** `27250cc978938a368bfb54efb5714284f045fbb5`
  - **Latest test/CI-green candidate:** `cce5bffb936430863e7a9d09cccbf133166836f3`
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) (`cce5bff`):** **`SUCCESS 4/4`**
  - **Latest prior committed QA SHA:** `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (Round 5 §37 on `origin/agent/qa`, parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`; QA §38 follow-up will land on `origin/agent/qa`)
  - **Previous historical refs:** Round 4 code `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` / checkpoint `8c51b41ed5655f02746fadb836a1bc0101c8ff82` / CI `52978958793`; intermediate Round 5 docs `641ce429368da0b38bc27f719bd43c0471564096` / `43f99a3` / CI `52984396339` (3 macOS scene key assertions fixed in `cce5bff`).
- **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** — Linux `x86_64` `Xvfb :99` + `llvmpipe` interactive QA §37 **`PASS`**; 4-platform CI `53087395841` **`4/4` green**; **`QA-069`–`QA-090` all `CLOSED`** (incl. `QA-084` & `QA-085`); **held solely on the 2 native macOS gates below**.
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Verified Status & Findings Summary

- **Implemented & Verified:**
  - `v0.4.0` Blood UI desktop Phases A–C (`Models`, `Details`, `Duplicates`, `Storage & Health`, `Settings`, `Share/Move/Rollback`, cooperative read-only cancel, close-during-mutation guard).
  - Linux `x86_64` (`Xvfb :99` + `llvmpipe`): QA §37 (`6254d4e` on `27250cc`) **`BUILD/LAUNCH/INTERACTIVE PASS`**, `QA-090` full-window scrim (`header/top/bottom diff=1.000`), `rollback_mode_label` (`(restored)`).
  - CI [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) (`cce5bff`, **`SUCCESS 4/4`**): `ubuntu-24.04` `88/88` + headless `clot-desktop` `rc=2`; `ubuntu-24.04-arm` `88/88`; `macos-15` `88/88`; `windows-latest` `62/88` (`26/26` exact `$rootAllow`) + `phase0` `17/19` (`2/2` exact symlink allowlist).
  - **`QA-069`–`QA-090` all `CLOSED`** (`QA-084` closed via CI `53087395841`; `QA-085` closed via PR `#13413` `ui.desktop` `.Git` pin).
- **Actual Merge / Release Blockers (2 Native macOS Gates — Do NOT Merge Yet):**
  1. **Live macOS Sequoia screenshot (`27250cc`/`cce5bff`):** Confirm `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left clearance) traffic-light clearance at both normal (`1140x760`) and minimum (`800x540`) window sizes.
  2. **Unresolved Apple M4 10-core `PoolTasks` spin:** User's local Sequoia `15.8.3` run hit `85/87` with `937.3% CPU` spin in 2 concurrent tests. **Not dismissed** because `macos-15` CI `53087395841` passed `88/88`. Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.
- **Unsupported / Untested Platform Behavior:**
  - Linux `ui.desktop` folder picker returns `Unsupported` (path-input fallback provided).
  - Blood UI `0.0.25` has no text clipboard API (manual selectable copy field provided).
  - `ui.FieldSpec` has no Enter/submit callback (`inspect_path` uses the Inspect button).
  - CI does not build or launch `clot-desktop` on `ubuntu-24.04-arm`, `macos-15`, or `windows-latest`.
  - Native desktop GPU/Wayland Linux `x86_64`/`arm64`, interactive Windows GUI QA, and `x86_64-apple-darwin` remain `NOT TESTED`.
- **Non-Blocking Accepted Limitations:**
  - `QA-024` (`logical_upper_bound`), `QA-048` (`ADR-009` Safetensors trailing bytes), soft Light disabled `Add Folder` contrast, `Confirm Rollback` long `tx_id` wrap, negligible synthetic `inode_low: 999999`/`dev: 1` risk in `desktop_tests.blood`.
- **Historical note:** Earlier Round 4–5 HTTP `403` push blocks, local-only `[ahead N]` branches, and pending Windows CI notes are resolved; `origin/feature/desktop-gui` is pushed and synced with `origin/agent/dev` (`ec43416` via `522e366`).

## Next Role Actions

- **User / macOS Host:** Capture live macOS Sequoia screenshots of `27250cc`/`cce5bff` (`1140x760` and `800x540`) and investigate M4 10-core `PoolTasks` spin (`BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`). Keep draft PR unmerged until both clear.
- **QA:** Record §38 follow-up audit on `origin/agent/qa` (CI `53087395841` + `QA-084` closure); later sign off once both macOS gates clear.
- **Builder:** Standing by on `feature/desktop-gui` (zero `.blood`/`.lock`/`.yml` diffs vs `cce5bff`) unless macOS gates surface a follow-up fix.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Roadmap: [`docs/ROADMAP.md`](../ROADMAP.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `origin/agent/qa` (latest prior committed SHA `6254d4e3488e8f0ff70de09bab877e01b19cf6be` §37; §38 follow-up pending on `origin/agent/qa`)

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` resumable downloads & user-facing inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`
