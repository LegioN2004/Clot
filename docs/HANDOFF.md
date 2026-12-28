# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.1.0` (Read-Only Core)  
**Date:** 2026-12-28

---

## 1. Git Identity, Branch & Remote Sync Status

- **Repository:** `/workspace/modelvault`
- **Branch:** `agent/dev` (never `main`)
- **Verified Code, Test, Benchmark & Docs Baseline Commit:** `a598ccbef5d7397148ea6bad309f35880b2eaaaa` (`a598ccb`)
  - Remediates `origin/agent/qa` @ `246c801` (`QA-001`–`QA-028` + `docs/ARCHITECTURE.md` §7 pre-`v0.2.0` protocols) in 19 per-file commits:
    - `src/`: `7ae5ada` (`model`), `791bf42` (`fs`), `bf8a9ef` (`hash`), `ee3aa1a` (`dedup`), `351e439` (`gguf`), `c477024` (`discover`), `0901f2c` (`index`), `b467bfa` (`ops`), `9a39fe1` (`cli`)
    - `tests/`: `f5b9ba9` (`hash_dedup_tests`), `476c182` (`gguf_tests`), `66d6365` (`discover_tests`), `39a7308` (`index_crash_tests`), `7caa6d3` (`cli_e2e_tests`), `f50360b` (`bench_tests`)
    - `docs/`: `405a821` (`ARCHITECTURE.md`), `c7ba255` (`ROADMAP.md`), `0ba5ae8` (`REQUIREMENTS.md`), `a598ccb` (`PROGRESS.md`)
  - Prior initial baseline: `bd89c664f6c30061a8277204c1bcdd58df9be064` (`bd89c66`, wrapping `e502856`).
- **Handoff Commit:** This document (`docs/HANDOFF.md`) is committed directly atop `a598ccb` as `HEAD` on `agent/dev`. QA can verify via `git log -n 2 --oneline` and `git show HEAD --stat` that only `docs/HANDOFF.md` follows `a598ccb`.
- **Remote Push Status:** Pushed to `origin/agent/dev` (`https://github.com/legion2004/modelvault.git`).

---

## 2. Pinned Toolchain & Build Environment

- **Pinned Blood Compiler:** `blood 0.0.25 (store vintage #e480e909)` (pinned via `toolchain: "0.0.25"` in both `package.blood` and `phase0/package.blood`)
- **Lint Configuration:** `blood-lint.json` (`{"lexicon": true}`)
- **Dependencies & FFI:** Zero external `pkg/*` dependencies (`std`-only offline build) and zero FFI symbols (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`)
- **Host C Compiler:** `clang 21.1.8` (Linux `x86_64`, `5.15.167.4-microsoft-standard-WSL2`)

---

## 3. Complete Relevant File Inventory

### Manifests, Lint & Skills
- `package.blood` — Root package manifest (`modelvault 0.1.0`, entry `modelvault.main`, Blood `0.0.25`)
- `blood-lint.json` — Strict Blood lexicon lint config (`{"lexicon": true}`)
- `.gitignore` — Excludes `target/`, object/IR/temp files
- `.agents/skills/blood/{SKILL.md,references/{packages,traps}.md}` — Blood `0.0.25` coding skill & references

### Core Application (`src/*.blood`, 10 modules)
- `src/model.blood` — Domain types (`EngineKind`, `ModelFormat`, `FileIdKey`, `FileIdentity`, `QuantKind`, `GgufSummary`, `MemoryAssumptions`, `MemoryEstimate`, `ModelEntry`, `DuplicateGroup`, `HardLinkedGroup`, `ScanDiagnostic`, `VaultIndex`, `VaultConfig`, `DiskSpace`, `ModelVaultError`, formatters)
- `src/fs.blood` — Iterative symlink-safe traversal (`walk_tree`), `FaultFs` forwarding layer, `StorageInfo.{Host, Fixed}`
- `src/hash.blood` — Streaming XXH64 prefilter (`compute_prefilter_xxh64`), zero-alloc `1 MiB` streaming BLAKE3/SHA-256 (`compute_full_hashes_with_buf`) with pre/post `stat_fd` + `stat_follow_os` mid-scan checks, bounded `PoolTasks` parallel hashing (`hash_candidates_parallel`)
- `src/dedup.blood` — 5-stage dedup (`find_duplicates`): hard-link identity collapse, size grouping, XXH64 prefilter, live-`stat` cache freshness + mandatory BLAKE3 verification, recoverable calculation
- `src/gguf.blood` — Bounded `64 KiB` streaming GGUF v1/v2/v3 parser (`inspect_gguf_file`, `parse_gguf_bytes`) & explicit-assumption memory estimator (`estimate_memory`, `estimate_memory_with_file_size`)
- `src/discover.blood` — Engine adapters (`Ollama`, `LmStudio`, `HuggingFace`, `LlamaCpp`, `Custom`) and cross-adapter symlink overlap consolidation (`discover_models`)
- `src/index.blood` — XDG/env path resolution, config/index load (`IndexCorrupt` detection), advisory sibling lock (`Fs.with_lock`), `Fs.write_durable(..., SyncMode.Ordered)`, stale temp cleanup
- `src/ops.blood` — Implementations, structured `--json` schemas (`schema_version: 1`), human formatters, and exit codes for `scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`
- `src/cli.blood` — `@derive(cli.Command)` parser (`RootCli`, `SubCmd`, `run_args`)
- `src/main.blood` — Native entrypoint providing `std.sys.Host`, `std.tasks.PoolTasks`, `modelvault.fs.StorageInfo.Host`

### Automated Test & Benchmark Suites (`tests/*.blood`, `scripts/bench.sh`)
- `tests/hash_dedup_tests.blood` — 9 M1 tests (empty dirs, `SystemFs`/`MemFs` parity, hard links, XXH64 negative control, broken symlinks, mutual/ancestor loops, DAG dedup, non-UTF-8, `FaultFs` permissions & `MutateOnRead`, live rewrite, `PoolTasks`, `StorageInfo`, `Tape` VM property test)
- `tests/gguf_tests.blood` — 7 M2 tests (v1/v2/v3, iterative array skip, `FUGG`/version/truncation rejection, adversarial bounds, sparse 2 GiB header-only `FaultFs` check, memory estimator exact GQA vs fallback, `Tape` VM property test)
- `tests/discover_tests.blood` — 5 M2 tests (Ollama, LM Studio + llama.cpp shards/`mmproj`, HF cache symlinks/blobs, custom dirs/`FaultFs`/loops, cross-adapter overlap vs hard links)
- `tests/index_crash_tests.blood` — 7 M3 tests (XDG/env precedence, atomic save/load parity, `IndexCorrupt` cases, stale temp cleanup, `FaultFs` `ENOSPC`/`EIO`, `SimFsFaults` + `sim_fs_cut_sweep`, `Tape` VM property test)
- `tests/cli_e2e_tests.blood` — 2 M3 tests (usage/exit-code `2`/help/version/before-after global flags + full 7-command E2E across synthetic 5-engine layout)
- `tests/bench_tests.blood` — `needs`-free CPU/in-memory microbenchmarks (`blood bench`) + 1 M4 smoke test (`31` total root workspace tests)
- `scripts/bench.sh` — Isolated 8-metric end-to-end release CLI benchmark harness (`mktemp -d`, cleans up on exit)

### Phase 0 Research (`phase0/`)
- `phase0/package.blood`, `phase0/src/{main,fs_ops,parse_hash,effects_faults}.blood`, `phase0/tests/phase0_tests.blood` (19 feasibility topics, `19/19` tests passing)

### Documentation (`AGENTS.md`, `README.md`, `docs/*`)
- `AGENTS.md`, `README.md`, `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/BLOOD-RESEARCH.md`, `docs/LEARNING.md`, `docs/PROGRESS.md`, `docs/HANDOFF.md`

---

## 4. Canonical Verification & Benchmark Commands

Run all commands from `/workspace/modelvault` with `export PATH="$HOME/.blood/bin:$PATH"`:

```sh
# 1. Phase 0 19-topic feasibility suite
(cd phase0 && blood check && blood lint && blood test)
# Verified at a598ccb: ok: check | ok: 0 lint findings | passed=19 failed=0

# 2. Root type & effect check
blood check
# Verified at a598ccb: ok: check

# 3. Root static & lexicon lint check
blood lint
# Verified at a598ccb: exit 0; 0 errors/warnings; 7 expected advice items
# (lex_stutter_type on SPEC.md public names + large_copy_struct on 88B MemoryEstimate)

# 4. Full test suite (auto-routes Tape property tests to VM and host/SimFs tests to native)
blood test
# Verified at a598ccb: ok listed=0 picked=36 executed=28 passed=36 failed=0 skipped=0 refused=0 cached=8

# 5. Explicit Blood VM property-test execution
blood test --engine vm -k "(VM)"
# Verified at a598ccb: ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0

# 6. Debug & optimized release binary builds
blood build modelvault.main --dev -o target/modelvault-dev
blood build modelvault.main --release --opt 3 -o target/modelvault
# Verified at a598ccb: target/modelvault = 2,070,920 bytes (1.98 MiB), --version -> 0.1.0

# 7. Microbenchmarks (needs-free CPU/in-memory) and 8-metric isolated E2E benchmarks
blood bench
./scripts/bench.sh
```

---

## 5. External QA & Security Acceptance Criteria Checklist

- [ ] **Language & Toolchain Integrity (`R1`):** Confirm 100% Blood core (`src/*.blood`, `tests/*.blood`, `phase0/`), pinned `toolchain: "0.0.25"`, zero external `pkg/*` dependencies, zero FFI symbols, and complete Phase 0 report (`docs/BLOOD-RESEARCH.md`).
- [ ] **Read-Only `v0.1.0` Safety Boundary (`R2`, `R3`):** Confirm no command or code path in `v0.1.0` deletes, unlinks, or modifies user model files (writes are restricted to ModelVault's own `index.json`, `index.json.lock`, and sibling atomic temp files).
- [ ] **Pre-Alpha & Non-Cryptographic Disclaimers (`R3`):** Verify `README.md`, `AGENTS.md`, and `modelvault doctor` explicitly document Blood `0.0.25` pre-alpha status and that `std.hash.Blake3` / `std.crypto.Sha256` are unaudited content-identification/integrity checksums (not production cryptographic security).
- [ ] **Synthetic Isolation (`R3`):** Verify all tests (`tests/*.blood`) and benchmarks (`scripts/bench.sh`) run exclusively on `TempDir`, `MemFs`, `SimFs`, `Env.Test`/`Env.Empty`, or `mktemp -d`, never touching `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, production credentials, or Docker sockets.
- [ ] **Edge-Case & Fault Resilience (`R2`, `R3`):** Verify automated coverage and behavior for empty directories, duplicates + XXH64 negative control, hard-link identity collapse, broken symlinks, mutual & ancestor symlink loops vs valid DAGs, non-UTF-8 entries, `FaultFs` permission errors, `FileChangedMidScan` (`MutateOnRead` + live rewrite), adversarial/truncated/big-endian GGUF inputs, sparse 2 GiB header-only GGUF read, `IndexCorrupt` & stale temp cleanup, `FaultFs`/`SimFsFaults` (`ENOSPC`, `EIO`, `short_write_at`), `sim_fs_cut_sweep`, and `Tape` VM property tests.
- [ ] **CLI & Machine-Readable Output (`R2`):** Verify all 7 subcommands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`), global flags before/after subcommands, RFC 8259 `--json` on `stdout` only, and exit codes (`0` success, `1` operational/verify/`doctor` error, `2` CLI usage error).
- [ ] **Baseline Benchmarks & Documentation (`R3`, `R4`):** Cross-check `docs/PROGRESS.md` against `blood bench` and `./scripts/bench.sh` outputs, and review `docs/ARCHITECTURE.md` §7 + `docs/ROADMAP.md` §2 to confirm `share` and `move` remain deferred until after external QA sign-off.
- [ ] **Re-Verification of `QA-001`–`QA-028` (`origin/agent/qa` @ `246c801`):** Re-run the 13 independent tests (`tests/qa_fs_concurrency_tests.blood`, `tests/qa_gguf_cli_tests.blood`) plus macOS/Linux repros for `QA-023` (`manifests-v2/`), `QA-006` (same-engine & dir symlinks), `QA-024` (`recoverable_bytes_mode: "logical_upper_bound"`), `QA-025` (Qwen3 `key_length`/`value_length`), `QA-001` (locked RMW & stale temp cleanup), `QA-003` (`FaultFs`), `QA-004` (`df -Pk --`), and `docs/ARCHITECTURE.md` §7.
