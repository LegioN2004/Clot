# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Round 1)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `f5eb4805034cc58f5113438b7596d89f51a43398`)
- **Peer Branch:** `feature/desktop-gui`
- **Candidate Reviewed (frozen):** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (parent `9e302e99f683d31a660738b90408649608e8e222`, diff `12` files `+818/-186`)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `9b972f06f681566ec7bbf4b58f9266697c968fb1`, clean)
- **QA Test Overlay Record:** `qa/sec33_desktop_probes_tests.blood` (saved on `agent/qa`; ran temporarily inside `clot-review/desktop/tests/qa_sec33_tests.blood` and removed after testing; zero candidate production/test files edited)
- **Verdict:** **`FAIL`** (Round 1 — 0 Critical/High data-safety bugs remaining; 3 Medium `QA-082`/`QA-083`/`QA-085` + 2 Low `QA-084`/`QA-086`)

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`)
- **C compiler used (start & end):** `Ubuntu clang version 18.1.3 (1ubuntu1)` (`x86_64-pc-linux-gnu`)
- **Locked Blood UI revision:** `427981f4d5a5` (`package.lock`, `12` verified deps)

## Finding Status
- **Closed (`QA-069`–`QA-081`):** `QA-069` (CRITICAL), `QA-070` (HIGH), `QA-071` (HIGH, defense-in-depth split to `QA-084`), `QA-072` (HIGH), `QA-073` (MEDIUM, `cancelled && error` split to `QA-083`), `QA-074` (MEDIUM, core whitespace split to `QA-086`), `QA-075` (MEDIUM), `QA-076` (MEDIUM — phase-boundary polling + honest labels), `QA-077` (MEDIUM), `QA-078` (LOW — fresh-launch regression split to `QA-082`), `QA-079` (LOW), `QA-080` (LOW), `QA-081` (LOW — Windows CI failure tracked in `QA-085`).
- **Reopened:** none (all original Section 32 items verified fixed; residual/new issues tracked under `QA-082`–`QA-086`).
- **Open (New):**
  - `QA-082` (**MEDIUM**) — Fresh launch with no `index.json` shows red `Storage error: not found` banner hiding onboarding notice (`desktop/src/worker.blood:288-292`).
  - `QA-083` (**MEDIUM**) — `apply_worker_outcome` drops `o.error`/`o.tech_detail` and permits auto-quit when `o.cancelled && o.error.is_some()` (`desktop/src/worker.blood:651-653`, `desktop/src/main.blood:323`).
  - `QA-085` (**MEDIUM**) — Windows CI failure on run `52898187012` (`refused=6` on `clot_desktop.tests.*`: Blood `0.0.25` rejects `__asm__` in `ui.desktop/win/desktop_win.c`); scope Windows CI `blood test` to `clot` core & mark Windows GUI `BUILD BLOCKED`.
  - `QA-084` (**LOW**) — `capture_preview_snapshots_mode` drops non-`NotFound` errors (`ENOTDIR`/`Denied`) and `PreviewMove` misses retargeted symlinked parent dirs for absent destinations (`desktop/src/state.blood:814-826`).
  - `QA-086` (**LOW**) — `validate_non_empty_opt` allows whitespace-only `--config "   "` / `--index "   "` in direct `clot.ops` callers, creating literal `"   "` and `".   .lock"` in CWD (`src/ops.blood:392-400`).

## Commands & Evidence Summary
- `blood pkg fetch` (`rc=0`, `12 verified dependencies`)
- `blood load .` (`rc=0`, `ok: load`)
- `blood check` (`rc=0`, `ok: check`)
- `blood lint clot` (`rc=0`, `0` err/warn, `7` pre-existing advice)
- `blood lint clot_desktop` (`rc=0`, `ok: 0 lint findings`)
- `blood test --timeout 120` (`rc=0`, `83/83`, `failed=0 skipped=0 refused=0`)
- `blood test --engine vm -k "(VM)"` (`rc=0`, `3/3`, `cases=8` each)
- `env -C phase0` (`load`, `check`, `lint`, `test` — all `rc=0`, `19/19`)
- `blood build clot.main --release --opt 3 -o target/clot` (`rc=0`, `2,726,304` B, `ldd`: `libc.so.6` only, `--version` -> `0.3.2`, headless CLI smoke passed incl. spaces/Unicode/hardlink/dup/`bad.gguf`)
- `blood build clot_desktop.main -o target/clot-desktop` (`rc=0`, `3,475,144` B, linked Wayland/XCB/xkb/HB/FT/FC, no `wgpu-native` v29)
- `clot-desktop` probes (`DISPLAY="" WAYLAND_DISPLAY=""`): `--version`/`-V`/`--help`/`-h` `rc=0` (`6–8 ms`), invalid/empty/ws/dangling/`--config=` flags `rc=2` (`6–15 ms`), headless launch `rc=2` (`71–72 ms`, `2` stderr lines, zero spin-loop)
- `blood test -k "QA-SEC33" --show-output --timeout 120` (`rc=0`, `4/4`; `ui.lint_layout` `0` default findings on all 6 tabs at `1140x760` and `780x520`, `0` strict on Operations, `1` strict `viewport_read` info on Models `v.list`)

## CI Run Reviewed
- **Run ID:** `52898187012` (`9b972f06`)
- **Linux `x86_64`, Linux `arm64`, macOS `arm64`:** `success` (per dispatch context)
- **Windows `x86_64`:** `failure` — independently verified from `win-ci-52898187012.log`: `listed=0 picked=83 executed=77 passed=51 failed=26 skipped=0 refused=6` (`26/26` `fail` lines = allowlisted `std.sys.IoError (tag 1)`; `6/6` `refused` lines = `clot_desktop.tests.*` MSVC `__asm__` rejection in `ui.desktop/win/desktop_win.c`; `clot.exe` `0.3.2` CLI/NTFS smoke battery passed)

## Platform Coverage & Blockers
- **Linux `x86_64` (this VM, `clang 18.1.3`):** `BUILD PASS` (`3,475,144` B), `LAUNCH BLOCKED` (clean `rc=2`, missing `/usr/local` `wgpu-native` v29), `INTERACTIVE BLOCKED`
- **Linux `x86_64`/`arm64` (with `clang-19` + `/usr/local` `wgpu-native` v29):** `NOT TESTED`
- **macOS `arm64`:** `NOT TESTED` (interactive desktop)
- **Windows `x86_64`:** `BUILD BLOCKED` (`QA-085`, Blood `0.0.25` MSVC `__asm__` check on `ui.desktop/win/desktop_win.c`), `LAUNCH`/`INTERACTIVE`: `NOT TESTED`
- **macOS `x86_64`:** `NOT TESTED` (no Blood `0.0.25` tarball)

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (overlay, `target/`, and `QA-086` artifacts `"   "` / `".   .lock"` removed; verified clean)
- **Stray Processes:** none
- **Push Status:** Pending commit & push to `origin agent/qa`
