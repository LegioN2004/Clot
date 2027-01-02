# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (`v0.5.0` Slice 4 Re-QA — §45)
- **Milestone:** Clot `v0.5.0` Slice 4 Fixup (`QA-092`, `QA-093`, `QA-094`)
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `844c7b4`)
- **Peer Branch:** `feature/v0.5.0` (parent `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`)
- **Candidate Reviewed (frozen):** `b7ef6d661c70041052c64843a2bfde686c9dc53e`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `b7ef6d661c70041052c64843a2bfde686c9dc53e`, `target/` cleaned, spotless)
- **CI Run Audited (`b7ef6d6`):** `https://github.com/LegioN2004/Clot/actions/runs/53268974855` — **`in_progress` snapshot (`1/4` completed `success`, `3/4` `in_progress`)**
  - `164964906462` Linux `arm64` (`ubuntu-24.04-arm`): **`success`**
  - `164964906723` macOS `arm64` (`macos-15 APFS`): `in_progress`
  - `164964906758` Linux `x86_64` (`ubuntu-24.04`): `in_progress`
  - `164964906772` Windows `x86_64` (`windows-latest`): `in_progress`
- **Verdict:** **`PASS`** — **`QA-092`, `QA-093`, and `QA-094` are `CLOSED`. `feature/v0.5.0` is ready to merge into `agent/dev` once CI run `53268974855` finishes `4/4` `success`.**

## Toolchain & Lock Revisions
- **Blood (`0.0.30`):** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`)
- **Locked Deps (`package.lock`):** untouched in `8a35d56..b7ef6d6` (`package.blood`, `workspace.blood`, `package.lock`, `native/clot_fs_space.c`, `src/download.blood`, and `desktop/` all untouched)
- **FFI Scope (`ADR-010`):** unchanged (`1` symbol `clot_disk_space` in root `package.blood`)

## Finding Status
- **`QA-069`–`QA-091`:** **`CLOSED`**
- **`QA-092` (`Medium` → `CLOSED`):** Negative timings/rates, `0.0` `eval_tps`, `400×'9'`, `inf`/`-inf`/`NaN`, `1e309`, `-1e309`, `1e308+1e308`, `1e-308 ms` derived rate, `308×'9'h` duration, and `0s` duration all rejected (`rc=1`); valid scientific notation accepted; unit words starting with `e` (`200.0eval`, `42.5eval/s`) not consumed; `ollama` derived `prompt_eval_tps` and `ttft_ms` validated.
- **`QA-093` (`Medium` → `CLOSED`):** `--model=-h`, `--model " -h"`, `--prompt=-x`, `--prompt " -x"` all rejected (`rc=1`) before invoking `BenchRunner` (verified with marker file + unit tests).
- **`QA-094` (`Low` → `CLOSED`):** `--tokens` documented as `llama-cpp`-only in `--help` and `README.md:401`; `--runtime ollama --tokens 128 --json` emits stderr warning while keeping stdout strictly valid RFC 8259 JSON; `--quiet` suppresses warning; default `--tokens 64` silent.
- **Non-blocking Informational Notes (§45.5):** `-0.0 ms` emits valid finite IEEE 754 `"ttft_ms": -0.0`; `parse_duration_ms` skips scientific notation (`1e-308s`/`1e309s` → `null` optional field); explicit `--tokens 64` matches `DEFAULT_TOKENS`.

## Evidence Summary (`b7ef6d6`)
- **Delta Check:** Only `README.md`, `src/bench_model.blood`, `src/cli.blood`, `tests/v050_tests.blood` changed (`+258/-35`).
- **Local Verification:** `blood load .` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `40` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`100/100`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), release `clot` (`0.3.2`, `2,726,352` B).
- **Adversarial CLI Probes:** Full `QA-092`/`QA-093`/`QA-094` matrix executed on release `target/clot` with synthetic scripts in isolated `mktemp -d`; zero failures.

## Platform Coverage (`b7ef6d6`)
- **Linux `x86_64`:** CLI `BUILD PASS` / `bench-model` re-QA probes `PASS`; CI `164964906758` `in_progress`; live GUI `NOT TESTED` at `b7ef6d6` (no `desktop/` changes)
- **Linux `arm64`:** CI `164964906462` **`success`**; live GUI `NOT TESTED`
- **macOS `arm64`:** CI `164964906723` `in_progress`; live GUI `NOT TESTED`
- **Windows `x86_64`:** CI `164964906772` `in_progress`; live GUI `NOT TESTED`
- **Real `llama-cli`/`ollama` binaries & `x86_64-apple-darwin`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (`target/` removed; spotless at `b7ef6d661c70041052c64843a2bfde686c9dc53e`)
- **Push Status:** Committing & pushing §45 update to `origin agent/qa`
