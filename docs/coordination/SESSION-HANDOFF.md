# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`READY_FOR_QA`**
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `27250cc978938a368bfb54efb5714284f045fbb5`
- **Previous Checkpoint SHA (Round 4):** `8c51b41ed5655f02746fadb836a1bc0101c8ff82`
- **Previous Code Candidate SHA (Round 4, CI `52978958793`):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Latest QA Report / Test SHA:** `agent/qa` @ `3dd4323705587320f255f95fb3b0bcee9f7ca877` (Section 36)
- **Overall `v0.4.0` Status:** **`READY_FOR_QA`** (PR `#13413` verified `PASS` on BOTH `windows-latest` CI `52978958793` & user's Clang 23.1.7; real macOS Sequoia `15.8.3` M4 Metal 3 `LAUNCH + AX E2E PASS`; Linux `x86_64`/`arm64`/macOS CI `87/87` PASS; Round 5 `27250cc` fixes sole Windows CI failure `QA-084`, macOS traffic light alignment, `QA-090` full-window dialog scrim, rollback mode label, and 3 Windows live visual items)
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Round 5 Summary (`27250cc978938a368bfb54efb5714284f045fbb5`)

- **Trigger:** User's real native **macOS Sequoia `15.8.3` (Apple M4, Metal 3)**, real native **Windows `x86_64` (Clang 23.1.7, MSVC, Win11 SDK)**, Linux `arm64`/`x86_64`, and GitHub Actions CI run **`52978958793`**.
- **Fixes in `27250cc`:**
  1. macOS unified titlebar (`ui.app.Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header with `84pt` left clearance + `1pt` `header_sep`).
  2. Full-window `Confirm Rollback` dialog scrim via `v.stack("win_root", ui.Box.fill())` (`QA-090`) + honest `rollback_mode_label` (`"restored"` once `status == "rolled_back"`).
  3. Sole Windows CI failure (`desktop_tests.blood:736,744`, `QA-084`) fixed cross-platform via `FaultFs` (`FaultOp.Stat`, `FaultKind.Denied`) and synthetic `identity_only` parent-dir `PreviewFingerprint` (POSIX retains real `ENOTDIR` + `Fs.symlink` checks; zero allowlist broadening).
  4. Windows live screenshot polish: `normalize_display_path` / `split_display_path_parts`, `primary_btn_kind(disabled)` (`.Secondary` for disabled `Primary` buttons), and tighter `Storage & Health` / `Settings` vertical fit (`1140x760`).
- **Diagnostic Note (Non-Blocking):** Real Mac M4 10-core local test run logged `85/87` (`937.3% CPU` spin in 2 concurrent tests vs `macos-15` CI `87/87` PASS). Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.
- **Builder Gates on `27250cc`:** `blood check` `ok`, `blood lint clot` `0` err/warn (`7` advice), `blood lint clot_desktop` **`0` findings**, `blood test --timeout 120` **`88/88`**, `VM` **`3/3`**, `phase0` **`19/19` (`0` lint)**, `target/clot` `2,730,400` B (`libc.so.6` only), `target/clot-desktop` `3,548,888` B (headless `rc=2`, live `Xvfb :99` `rc=124` / `0` stderr).

## Next Role Actions

- **Builder:** Attempt `git push origin feature/desktop-gui` once; report exact SHAs & gate outputs back to Coordinator.
- **QA:** Re-run CI across all 4 runners on `27250cc` (confirming `windows-latest` has `0` non-allowlisted failures) and inspect updated macOS/Windows/Linux visual checks for final `v0.4.0` sign-off.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `agent/qa` @ `3dd4323705587320f255f95fb3b0bcee9f7ca877`

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`
- Apple M4 10-core `PoolTasks` spin investigation (if reproducible with `sample <pid> 2`)


