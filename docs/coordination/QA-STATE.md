# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (`v0.5.0` Slice 4 — §44)
- **Milestone:** Clot `v0.5.0` Slice 4 (`ADR-013`: `clot download`, `clot bench-model`, `QA-024` docs, QA §43 nits)
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `0b02398`)
- **Peer Branch:** `feature/v0.5.0` (parent `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`)
- **Candidate Reviewed (frozen):** `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`, `target/` cleaned, spotless)
- **CI Run Audited (`8a35d56`):** `https://github.com/LegioN2004/Clot/actions/runs/53268264708` — **`4/4` `success`**
  - `164962655183` Linux `arm64` (`ubuntu-24.04-arm`): **`success`** (`57s`, `99/99`, VM `3/3`, `phase0` `19/19`)
  - `164962655146` Linux `x86_64` (`ubuntu-24.04`): **`success`** (`1m 50s`, `99/99`, VM `3/3`, `phase0` `19/19`, `clot-desktop` headless `rc=2`)
  - `164962655174` Windows `x86_64` (`windows-latest`): **`success`** (`2m 4s`, VM `3/3`, `QA-050` `1/1`, `D:\a\_temp\mv-win-smoke available_bytes=235766321152`, `Windows CLI smoke battery passed`, root **`73/99`** w/ `26` symlink allowlist, `phase0` **`17/19`** w/ `2`)
  - `164962654865` macOS `arm64` (`macos-15 APFS`): **`success`** (`2m 16s`, `99/99`, VM `3/3`, `phase0` `19/19`)
- **Verdict:** **`FAIL`** — **do NOT merge `feature/v0.5.0` into `agent/dev` until `QA-092` + `QA-093` (+ `QA-094`) are fixed in `src/bench_model.blood`.**

## Toolchain & Lock Revisions
- **Blood (`0.0.30`):** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Locked Deps (`package.lock`):** `12` deps @ `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`), `0` `.Git` overrides (zero diff in `package.blood`, `workspace.blood`, `package.lock`, `native/clot_fs_space.c`)
- **FFI Scope (`ADR-010`):** Root `package.blood` declares `1` symbol (`clot_disk_space` in `native/clot_fs_space.c`); `desktop/package.blood` adds `allow_ffi: true` on `clot`; `phase0/` stays zero-FFI.

## Finding Status
- **`QA-069`–`QA-091`:** **`CLOSED`**
- **`QA-092` (`Medium`, `OPEN` — `src/bench_model.blood:190-204,329-337,409-417`):** `bench-model` parsers accept negative values (`-800.0`, `-40.0`, `-12.5`) and emit `"eval_tps": null` with `rc=0` on `f64` overflow (`9`*400 → `+inf` coerced to `null` by `std.json.encode_pretty`). Reject non-finite (`x - x != 0.0`) and negative values (`<= 0.0` for `eval_tps`).
- **`QA-093` (`Medium`, `OPEN` — `src/bench_model.blood:481-485,529-536`):** Leading-`-` option injection on `ollama` positional `--model` (and `--prompt`): `--model=-h` invokes `['run', '-h', ..., '--verbose']` (`rc=0`).
- **`QA-094` (`Low`, `OPEN` — `src/bench_model.blood:491-495,529-536`, `src/cli.blood:221`):** `--tokens` is validated (`1..=4096`) for `ollama` but silently ignored. Document as `llama-cpp`-only and warn on stderr (or reject non-default `--tokens`).
- **Non-blocking Informational Notes (§44.5):** `clot` lint advice rose `11 → 40` (`20` `needless_clone` in `tests/v050_tests.blood`, etc.); `can_resume_meta` permits resume when `meta.total_bytes` is `None`; POSIX `rename_os` theoretical TOCTOU consistent with existing Clot modules.

## Evidence Summary (`8a35d56`)
- **Local Verification:** `blood load .` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `40` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`99/99`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), release `clot` (`0.3.2`, `2,718,160` B, `libc.so.6` only), standalone offline CLI build w/o `desktop/` (`rc=0`, `2,718,160` B, `libc.so.6` only), `clot-desktop` (`0.4.0`, `3,618,608` B, headless `rc=2`).
- **Smoke & Adversarial Probes:** All `clot download` probes passed (`--help`, `https://`/`HTTP://` honest `ADR-013` refusal, `file://` valid SHA-256 RFC 8259 JSON, wrong SHA-256 cleanup, `--keep-part`, corrupt JSON meta reset, forged matching meta `HashMismatch`, nested missing parent, empty file, dir src, symlink dst/`.clot-part`/`.meta.json`, `--dry-run`, `--reserve-bytes`, Ollama/HF guardrails). `clot bench-model` verified strict argv (shell metachars inert, `peak_rss_bytes: null`, `--bin /nonexistent/ollama` `rc=1`, `--runtime`/`--tokens` bounds), and exposed `QA-092`–`QA-094`. QA §43 nits verified fixed (`README.md:19`, zero backticks in `format_move_error_gui`).

## Platform Coverage (`8a35d56`)
- **Linux `x86_64`:** CLI `BUILD PASS` / `download` & `bench-model` smoke probes completed (exposing `QA-092`–`QA-094`); `clot-desktop` `BUILD PASS` (headless `rc=2`, live GUI `NOT TESTED` at `8a35d56`); CI `164962655146` `success` (`99/99`)
- **Linux `arm64`:** CI `164962655183` `success` (`99/99`); live GUI `NOT TESTED`
- **macOS `arm64`:** CI `164962654865` `success` (`99/99`); live GUI `NOT TESTED`
- **Windows `x86_64`:** CI `164962655174` `success` (`73/99` w/ `26` symlink allowlist, `phase0` `17/19` w/ `2`); live GUI `NOT TESTED`
- **Real `llama-cli`/`ollama` binaries & `x86_64-apple-darwin`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (`target/` removed; spotless at `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`)
- **Push Status:** Committing & pushing §44 update to `origin agent/qa`
