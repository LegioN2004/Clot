# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`BLOCKED`** (solely on external release gates — zero code blockers on Linux `x86_64`)
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `27250cc978938a368bfb54efb5714284f045fbb5`
- **Reviewed Docs SHA (Round 5):** `641ce429368da0b38bc27f719bd43c0471564096`
- **Previous Checkpoint SHA (Round 4):** `8c51b41ed5655f02746fadb836a1bc0101c8ff82`
- **Previous Code Candidate SHA (Round 4, CI `52978958793`):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654`
- **Latest QA Report / Test SHA:** `local agent/qa` @ `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`, Section 37)
- **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** (Linux `x86_64` `Xvfb :99` + Vulkan `llvmpipe`: **`PASS`** across BUILD/LAUNCH/INTERACTIVE in QA §37; `QA-085`, `QA-090`, and `rollback_mode_label` **`CLOSED`**; awaiting push + `windows-latest` CI re-run for `QA-084` + live macOS screenshot of unified toolbar traffic lights)
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Local-Only Branch Status & Recovery Commands

- **`feature/desktop-gui`:** **`[ahead 3]`** of `origin/feature/desktop-gui` (`8c51b41ed5655f02746fadb836a1bc0101c8ff82`) — includes Round 5 code+tests (`27250cc`), Round 5 docs (`641ce42`), and this final checkpoint commit.
- **`agent/qa`:** **`[ahead 1]`** of `origin/agent/qa` (`3dd4323705587320f255f95fb3b0bcee9f7ca877`) — Round 5 QA Section 37 (`6254d4e`).
- **Push status:** HTTP `403` (`Permission denied to LegioN2004`); not retried in this checkpoint.

```sh
# Run from an authenticated host:
git push origin feature/desktop-gui
git push origin agent/qa
```

## Round 5 Outcome (`27250cc` / QA §37 `6254d4e`)

- **QA Round 5 (`local agent/qa @ 6254d4e3488e8f0ff70de09bab877e01b19cf6be`, Section 37) — Linux `x86_64` `PASS`:**
  - `BUILD PASS`, `LAUNCH PASS` (`rc=0`, `33 ms`, `0` stderr), **`INTERACTIVE TEST PASS`** (`qa/x11_interactive_r5.py`).
  - **`QA-085` (Windows `clot-desktop.exe` build):** **`CLOSED`** (`windows-latest` CI `52978958793` `0` refused + user Clang `23.1.7` live window).
  - **`QA-090` (Full-window scrim) & `rollback_mode_label`:** **`CLOSED`** (`header/top/bottom diff=1.000`, `(restored)` label verified).
- **Remaining External Blocking Gates:**
  1. Push `feature/desktop-gui` (`[ahead 3]`) and `agent/qa` (`[ahead 1]`).
  2. Verify `windows-latest` CI re-run on `27250cc`+ passes with `0` non-allowlisted failures (`QA-084` fix at `desktop_tests.blood:736,744`).
  3. Capture live **macOS Sequoia** screenshot confirming Round 5 unified toolbar traffic lights (`Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header with `84pt` left clearance).
- **Diagnostic Note (Non-Blocking):** Real Mac M4 10-core local test run logged `85/87` (`937.3% CPU` spin in 2 concurrent tests vs `macos-15` CI `87/87` PASS). Repro: `BLOOD_THREADS=1 blood test --timeout 120` & `sample <pid> 2`.

## Next Role Actions

- **User / Authorized Host:** Push `feature/desktop-gui` (`[ahead 3]`) and `agent/qa` (`[ahead 1]`), run CI on `27250cc`+, and capture live macOS Sequoia screenshot.
- **QA:** Audit `windows-latest` CI (`QA-084`) and updated macOS screenshot; issue final `v0.4.0` sign-off if clean.
- **Builder:** Stand by unless CI or live macOS screenshot surfaces a follow-up finding.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `local agent/qa` @ `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (`docs/QA-REPORT.md` §37, `docs/QA-HANDOFF.md` §0, `docs/coordination/QA-STATE.md`)

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`
- Apple M4 10-core `PoolTasks` spin investigation (if reproducible with `sample <pid> 2`)


