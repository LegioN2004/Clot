# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (`v0.5.0` Slice 1 — §41)
- **Milestone:** Clot `v0.5.0` Slice 1 (Blood `v0.0.30` Toolchain Migration & Dependency Cleanup)
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `f53fac3c0e059787ffdb7d9c24305ebad063b59d`)
- **Peer Branch:** `feature/v0.5.0` (base: `02d8ab8ac0f1096f3c314bb19c7c66d6cdc61b94`)
- **Candidate Reviewed (frozen):** `c60f792f0bcb899ab378bf64f1e11748cc71d423`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `c60f792f0bcb899ab378bf64f1e11748cc71d423`, `target/` cleaned, spotless)
- **QA Test Artifacts Reused:** `qa/x11_interactive_r6.py` (screenshots written to artifact scratch dir, zero untracked PNGs in repo)
- **CI Run Audited (`c60f792`):** `https://github.com/LegioN2004/Clot/actions/runs/53245144314`
  - `164889306780` macOS `arm64` (`macos-15 APFS`): **`success`** (`2m 11s`)
  - `164889306966` Linux `x86_64` (`ubuntu-24.04`): **`success`** (`2m 4s`)
  - `164889306990` Linux `arm64` (`ubuntu-24.04-arm`): **`success`** (`1m 22s`)
  - `164889306988` Windows `x86_64` (`windows-latest`): **`in_progress`** at review close
- **Verdict:** **`PASS`** (confirm Windows CI job `164889306988` completes green before merging or opening Slice 2)

## Toolchain & Lock Revisions
- **Blood (`0.0.30`):** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Blood (`0.0.25` retained):** `blood 0.0.25 (store vintage #e480e909)` at `$HOME/.blood/bin/blood` (untouched)
- **Locked Deps (`package.lock`):** **`12` deps** uniformly pinned to `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`), **0** `.Git` overrides
- **QA VM Stack:** `clang-19`, rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe`

## Finding Status
- **`QA-069`–`QA-091`:** **`CLOSED`** (zero new defects opened in §41)
- **Non-blocking Informational Notes:**
  1. `README.md` still references `Blood 0.0.25` (lines 11, 17, 52, 62, 84, 87, 90, 119, 120, 143, 388)
  2. `.agents/skills/blood/SKILL.md` (lines 16, 158) still cites `0.0.25`
  3. `src/fs.blood:419` comment intentionally unchanged (noted in `docs/BLOOD-RESEARCH.md` §5.6)
  4. Blood `0.0.30` `blood lint` emits `11` advice items on `clot`, `2` on `clot_desktop` (`rc=0`)
  5. `clot doctor --json` session probe omitted `HOME="$HOME_TMP"` (stat'd absent default dirs under `/home/antigravity`; zero files read/created)

## Evidence Summary (`c60f792`)
- **Diff Audit (`02d8ab8..c60f792`):** 15 files (`+176 / -103`). `workspace.blood` & `phase0/package.blood` pin `0.0.30`; `desktop/package.blood` dropped `ui.desktop` `.Git` override; root `package.blood` untouched (zero `pkg/*`, zero FFI); versions unchanged (`0.3.2` / `0.4.0`); all 4 CI SHA-256 digests match official `anomalyco/blood` `v0.0.30` `SHA256SUMS.txt`; Clang floor check strict (`>= 18` Linux arm64, `>= 17` Apple clang / `>= 18` upstream macOS arm64); minimal code diffs and `ADR-012` / `docs/BLOOD-RESEARCH.md` §5.6 verified.
- **Local Verification:** `blood pkg fetch` (`rc=0`, `12` deps), `blood load .` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, `89/89` cold), `blood test --engine vm -k "(VM)"` (`rc=0`, `3/3`), `phase0` (`rc=0`, `0 lint findings`, `19/19`), `clot` release (`0.3.2`, `2,574,752` B, `libc.so.6` only, `doctor --json` reports `Blood 0.0.30`), `clot-desktop` (`0.4.0`, `3,688,240` B, links `libwgpu_native.so`, headless `rc=2`).
- **Live `Xvfb :99` + `llvmpipe` Smoke (`qa/x11_interactive_r6.py`):** **`rc=0`** (`BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`). Visually verified `[hard-linked]`, Move invalidation (`banner_diff=0.0545`, `apply_disabled_after_edit=true`), `QA-090` scrim (`header 27.8->15.6`, `top 26.3->14.6`, `bottom 29.4->16.8`), `(restored)`, and `WM_DELETE_WINDOW` exit (`rc=0` in `32 ms`, `0` stdout / `0` stderr).

## Platform Coverage (`0.0.30`)
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`; CI `164889306966` `success` (`2m 4s`)
- **Linux `arm64`:** CI `164889306990` `success` (`1m 22s`); live GUI `NOT TESTED`
- **macOS `arm64`:** CI `164889306780` `success` (`2m 11s`); live `0.0.30` GUI `NOT TESTED`
- **Windows `x86_64`:** CI `164889306988` `in_progress` at review close; live `0.0.30` GUI `NOT TESTED`
- **Bare-metal Linux GPU/Wayland (`0.0.30`) & `x86_64-apple-darwin`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (`target/` removed; spotless at `c60f792f0bcb899ab378bf64f1e11748cc71d423`)
- **Stray Processes:** none (existing `Xvfb :99` left running)
- **Push Status:** Committing & pushing §41 update to `origin agent/qa`
