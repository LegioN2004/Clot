# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.1.x` (Read-Only Core — QA Follow-Up Remediation)  
**Handoff Status:** **`ready_for_QA` (NOT release-approved — pending external `QA-023` macOS Sequoia + real Ollama `0.40.17` check)**  
**Date:** 2026-12-29

---

## 1. Git Identity, Branch & Remote Sync Status

- **Repository:** `/workspace/modelvault`
- **Active Branch:** `agent/dev` (never `main`)
- **Reviewed QA Commits:**
  - `origin/agent/qa` @ `dcadb35` (`dcadb35a05e4cb771fd59f6491046fb182fb9bab`, reviewing `agent/dev` at `b910a03`)
  - Prior review: `origin/agent/qa` @ `e928b0d` (`e928b0d74528e236c73646aece8da5fec02677da`, reviewing `agent/dev` at `63a14b2`)
- **`v0.1.x` Code, Test & Documentation Commits on `agent/dev`:**
  - `6e468d8`: `fix(discover): preserve structured names, hardlink extra_engines, and cache parent dir resolve` (`src/discover.blood`, `tests/discover_tests.blood` — `QA-031`, `QA-033`, `PERF-1`)
  - `21927a8`: `fix(ops): unify scan --hash inode counts, preserve legacy diagnostics, and dedup doctor disk_space` (`src/ops.blood`, `tests/cli_e2e_tests.blood` — `QA-030`, `QA-032`, `OBS-1`)
  - `70761ec`: `docs(roadmap): audit full spec gaps and record v0.1.x through v0.3.0+ milestones` (`docs/ROADMAP.md`)
  - `5115065`: `docs(decisions,requirements,readme,agents): add ADR-007 and sync v0.1.x traceability and test map` (`docs/DECISIONS.md`, `docs/REQUIREMENTS.md`, `README.md`, `AGENTS.md`)
  - `a4803b3`: `docs(progress): record v0.1.x QA remediation, verification gates, and benchmarks` (`docs/PROGRESS.md`)
  - `b910a03`: `docs(handoff): mark v0.1.x ready_for_QA and preserve pending macOS Ollama QA-023 check` (`docs/HANDOFF.md`)
- **`QA-034` Follow-Up & Handoff Commit:** The `QA-034` fix (`src/ops.blood`, `AGENTS.md`), `4` new E2E regression tests (`tests/cli_e2e_tests.blood`), and post-verification doc/handoff sync (`docs/PROGRESS.md`, `docs/HANDOFF.md`) follow directly atop `b910a03` as `HEAD` on `agent/dev`. QA can verify via `git log -n 8 --oneline` and `git show HEAD --stat`.
- **Prior Baselines:** `63a14b2` (symlinked-root parity & malformed GGUF regression tests), `c8d96c0` (`QA-029` + minor nits), `52566df` (`QA-001`–`QA-028` + `docs/ARCHITECTURE.md` §7), `bd89c66` (initial `v0.1.0`).
- **Remote Push Status:** `b910a03` and prior baselines are pushed to `origin/agent/dev` (`https://github.com/legion2004/modelvault.git`); `QA-034` remediation, tests, and doc sync follow atop `b910a03` on `agent/dev`.
- **Scope Boundary:** Mutating `v0.2.0+` features (`modelvault share`, `modelvault rollback`, `modelvault move`, downloads, inference benchmarks) remain paused and strictly gated until `v0.1.x` QA re-verification and external `QA-023` sign-off.

---

## 2. Pinned Toolchain & Build Environment

- **Pinned Blood Compiler:** `blood 0.0.25 (store vintage #e480e909)` (pinned via `toolchain: "0.0.25"` in both `package.blood` and `phase0/package.blood`)
- **Lint Configuration:** `blood-lint.json` (`{"lexicon": true}`)
- **Dependencies & FFI:** Zero external `pkg/*` dependencies (`std`-only offline build) and zero FFI symbols (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`)
- **Host C Compiler:** `clang version 21.1.8` (`Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`)

---

## 3. Platform Coverage & Verification Status

| Target Architecture / OS | Status | Notes |
|---|---|---|
| `x86_64-unknown-linux-gnu` (`Linux 5.15.167.4-microsoft-standard-WSL2`) | **Built & Tested** | All `58` root workspace tests (`54` native + `4` vm), `19` Phase 0 tests (`18` native + `1` vm), `blood check`, `blood lint`, `blood bench`, `--release --opt 3`, isolated `QA-v01x` (`7/7`), and live adversarial CLI probes passed for `QA-034` (plus `./scripts/bench.sh` baseline recorded `2026-12-29T07:10:37Z`). |
| `aarch64-unknown-linux-gnu` | **Not Built / Not Tested in This Environment** | Cross-compilation requires target sysroot/`lld` not provisioned in this container (`docs/BLOOD-RESEARCH.md` Topic 19). |
| `aarch64-apple-darwin` (macOS Sequoia) | **Not Built / Not Tested in This Environment** | Cross-linking requires Apple SDK (`ld64.lld` + SDK). **Required external `QA-023` smoke target** (also verify `BLOOD_CPU=generic` for Armv8.2 notes if applicable). |
| `x86_64-apple-darwin` | **Not Built / Not Tested in This Environment** | Cross-linking requires Apple SDK. |

---

## 4. Complete Relevant File Inventory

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
- `src/discover.blood` — Engine adapters (`Ollama`, `LmStudio`, `HuggingFace`, `LlamaCpp`, `Custom`), strict `(by_path, by_canon)` consolidation (`QA-033`), structured `model_name` preservation (`QA-031`), and scan-scoped `dir_resolve_cache` (`PERF-1`)
- `src/index.blood` — XDG/env path resolution, config/index load (`IndexCorrupt` detection), advisory sibling lock (`Fs.with_lock`), `Fs.write_durable(..., SyncMode.Ordered)`, stale temp cleanup
- `src/ops.blood` — Implementations, structured `--json` schemas (`schema_version: 1`), human formatters, and exit codes for `scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor` (including `QA-030` `record_hashed_entry`, `QA-032` incremental diagnostics merge + `run_duplicates` dead-loop removal, `OBS-1` `st.dev` volume dedup, and `QA-034` `RootMatchSet` / `resolve_path_with_ancestor_fallback` / `resolve_parent_for_coverage` symlink-safe incremental root & diagnostic eviction)
- `src/cli.blood` — `@derive(cli.Command)` parser (`RootCli`, `SubCmd`, `run_args`)
- `src/main.blood` — Native entrypoint providing `std.sys.Host`, `std.tasks.PoolTasks`, `modelvault.fs.StorageInfo.Host`

### Automated Test & Benchmark Suites (`tests/*.blood`, `58` Root Tests + `6` `bench_*` Kernels)
- `tests/hash_dedup_tests.blood` — `12` tests (M1 traversal, `SystemFs`/`MemFs` parity, hard links, XXH64 negative control, broken symlinks, loops, DAG dedup, non-UTF-8, `FaultFs`, live rewrite, `PoolTasks`, `StorageInfo`, `logical_entry_indices`, `Tape` VM property test)
- `tests/gguf_tests.blood` — `8` tests (M2 v1/v2/v3, iterative array skip, `FUGG`/version/truncation rejection, adversarial bounds, sparse 2 GiB header-only `FaultFs` check, memory estimator, QA bounds/Qwen3, `Tape` VM property test)
- `tests/discover_tests.blood` — `14` tests (M2 adapters & consolidation, QA `manifests-v2`/overlap/hardlink+symlink/glob/HF confinement, `v0.1.x` `QA-031` structured name preservation [2 tests], `QA-033` double/chained symlink-to-hardlinks [2 tests], `PERF-1` `ResolveCountFs` & edge cases [2 tests])
- `tests/index_crash_tests.blood` — `8` tests (M3 XDG/env precedence, atomic save/load parity, `IndexCorrupt` cases, stale temp cleanup, `FaultFs` `ENOSPC`/`EIO`, `SimFsFaults` + `sim_fs_cut_sweep`, QA config schema/locked cleanup, `Tape` VM property test)
- `tests/cli_e2e_tests.blood` — `15` tests (M3 usage/exit-code `2`/help/version/before-after global flags (`vm`), full 7-command E2E, QA CLI/malformed/symlinked-root tests, `v0.1.x` `QA-030` warm/partial `scan --hash` [2 tests], `QA-032` raw-JSON v1 index & incremental merge [2 tests], `OBS-1` `doctor` `st.dev` dedup [2 tests], `QA-034` symlinked roots, `sym_parent/sub` vs `real_parent/sub`, retargeted & 1-hop dangling symlinks, prefix collision, and `FaultFs`/`MemFs` lexical fallback [4 tests])
- `tests/bench_tests.blood` — `1` smoke test + `6` `needs`-free CPU/in-memory microbenchmark kernels (`blood bench`)
- `scripts/bench.sh` — Isolated 8-metric end-to-end release CLI benchmark harness (`mktemp -d`, cleans up on exit)

### Phase 0 Research (`phase0/`)
- `phase0/package.blood`, `phase0/src/{main,fs_ops,parse_hash,effects_faults}.blood`, `phase0/tests/phase0_tests.blood` (19 feasibility topics, `19/19` tests passing: `18` native + `1` vm)

### Documentation (`AGENTS.md`, `README.md`, `docs/*`)
- `AGENTS.md`, `README.md`, `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md` (`ADR-001`–`ADR-007`), `docs/BLOOD-RESEARCH.md`, `docs/LEARNING.md`, `docs/PROGRESS.md`, `docs/HANDOFF.md`

---

## 5. Canonical Verification Commands & `v0.1.x` Benchmark Summary

Run all commands from `/workspace/modelvault` with `export PATH="$HOME/.blood/bin:$PATH"`:

```sh
# 1. Phase 0 19-topic feasibility suite
(cd phase0 && blood check && blood lint && blood test)
# Verified: ok: check | ok: 0 lint findings | picked=19 executed=16 passed=19 failed=0 cached=3

# 2. Root type & effect check
blood check
# Verified: ok: check (exit 0)

# 3. Root static & lexicon lint check
blood lint
# Verified: exit 0; 0 findings in src/ops.blood and tests/*.blood; 7 pre-existing non-blocking advice items in src/*.blood (0 errors/warnings)

# 4. Full test suite (auto-routes Tape property tests to VM and host/SimFs tests to native)
blood test
# Verified: ok listed=0 picked=58 executed=50 passed=58 failed=0 skipped=0 refused=0 cached=8
# `blood test --list` -> 58 tests (54 native + 4 vm)

# 5. Explicit Blood VM property-test execution
blood test --engine vm -k "(VM)"
# Verified: ok picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0 (cases=8 each)

# 6. Optimized release binary build
blood build modelvault.main --release --opt 3 -o target/modelvault
# Verified: ok: built modelvault.main.main -> target/modelvault (--version -> 0.1.0)

# 7. Microbenchmarks (needs-free CPU/in-memory) and 8-metric isolated E2E benchmarks
blood bench
# Verified: 6/6 benchmarks (-O3) pass
./scripts/bench.sh
```
*(Also verified in Gate 2: isolated scratch `QA-v01x` suite `7/7` pass and live adversarial CLI symlink probes pass.)*

**`v0.1.x` Benchmark Highlights (`2026-12-29T07:10:37Z`, `tmpfs` `/tmp/modelvault-bench.oz8ORA`):**
- `blood bench` (`-O3`): `bench_blake3_1mb` `1882.7 MB/s` (`556,948 ns`), `bench_sha256_1mb` `1706.7 MB/s` (`614,405 ns`), `bench_xxh64_1mb` `12414.8 MB/s` (`84,462 ns`), `bench_gguf_parse_header` `546.8 MB/s` (`18,026 ns`), `bench_index_json_100` `210.3 MB/s`, `bench_index_json_1000` `202.2 MB/s`.
- `./scripts/bench.sh`: `1,000`-file scan `25.06 ms` cold / `21.12 ms` warm; `5,000`-file scan `87.88 ms` cold / `106.17 ms` warm (`14.79 MiB` Max RSS); `512 MiB` streaming hash Max RSS `4.52 MiB` (`812.65 MiB/s`); `16 x 32 MiB` concurrency scaling `1.00x` (`811.72 MiB/s`) -> `2.09x` (`c=4`) -> `2.83x` (`auto`, `2300.47 MiB/s`); sparse `2 GiB` GGUF `inspect` `3.49 ms` (`3.69 MiB` Max RSS); `--version` startup median `1.48 ms`; release binary `2.02 MiB`.

---

## 6. QA Follow-Up Closure Checklist (`origin/agent/qa` @ `e928b0d` & `dcadb35`)

- [ ] **`QA-030` (`src/ops.blood`, `tests/cli_e2e_tests.blood`):** Verify `scan --hash` reports consistent `hashed_count` and `unique_inodes_hashed` across cold, warm/cached, and both partial-hit scenarios (`record_hashed_entry` + `counted_inodes`), plus `--hash` reset and `FaultFs MutateOnRead` exclusion.
- [ ] **`QA-031` (`src/discover.blood`, `tests/discover_tests.blood`):** Verify `promote_regular_over_symlink` (`has_structured_model_name`) preserves structured `HuggingFace` (`org/repo`), `LmStudio` (`publisher/repo`), and `Ollama` (`ns/model`) `model_name` when promoted over by `Custom` or `LlamaCpp`, while preserving `LlamaCpp` -> `Custom` filename-stem promotion.
- [ ] **`QA-032` (`src/ops.blood`, `tests/cli_e2e_tests.blood`):** Verify incremental `scan --path` merges non-covered `prev_idx.diagnostics` (preserving legacy pre-`5c9976a` v1 `malformed_gguf` diagnostics and `gguf_invalid` backfill), dead `gguf_invalid` loop is removed from `run_duplicates`, and raw-JSON v1 `index.json` omitting `"gguf_invalid"` passes `list`, `list --json`, incremental `scan --path`, and `duplicates`.
- [ ] **`QA-033` (`src/discover.blood`, `tests/discover_tests.blood`):** Verify removal of `by_symlink_inode` preserves `extra_engines` on both `hl1` and `hl2` for double-symlink-to-hardlinks (`s1 -> hl1`, `s2 -> hl2`) and chained symlinks while `dedup.find_duplicates` collapses shared inodes into 1 `HardLinkedGroup` with `0` recoverable bytes.
- [ ] **`PERF-1` (`src/discover.blood`, `tests/discover_tests.blood`, `docs/PROGRESS.md`):** Verify scan-scoped `EntryRegistry.dir_resolve_cache` (`resolve_dir_cached`, `resolve_regular_path_cached`, HF `blobs` reuse) passes `ResolveCountFs` (`<= 4` `Fs.resolve` calls across `40` regular files in `2` dirs), preserves symlinked parent and `".."` semantics, avoids double `Fs.resolve` on `ENOTSUP`/`ENOSYS`, and honestly documents `scripts/bench.sh` numbers in `docs/PROGRESS.md`.
- [ ] **`OBS-1` (`src/ops.blood`, `tests/cli_e2e_tests.blood`):** Verify `doctor` `disk_space` deduplicates volumes by `st.dev` (`push_unique_disk_target` + `stat_dev_with_notfound_fallback`, bounded 256-step ancestor walk on `NotFound` only, `MemFs` `st.dev == 0` fallback) and produces exactly `1` `"disk_space"` check for multiple roots on the same `TempDir` filesystem.
- [ ] **`QA-034` (`origin/agent/qa` @ `dcadb35`; `src/ops.blood`, `tests/cli_e2e_tests.blood`, `AGENTS.md`):** Verify symlink-aware incremental `scan --path` eviction (`RootMatchSet`, `resolve_path_with_ancestor_fallback`, `resolve_parent_for_coverage`, `build_root_match_sets`, `root_in_list`) evicts deleted entries and stale diagnostics for symlinked roots (`sym_dir -> real_dir`), `sym_parent/sub` vs `real_parent/sub`, retargeted & 1-hop dangling symlinks, deduplicates `VaultIndex.roots` without accumulating `(sym, real)` aliases, preserves prefix-collision safety and `FaultFs`/`MemFs` lexical fallback, aligns `AGENTS.md` §3.5 `"Read-only v0.1.x boundary"` wording, and retains `verify` per-entry counters vs per-check `VerifyResult.failures` records.

---

## 7. Core External QA & Security Acceptance Criteria Checklist

- [ ] **Language & Toolchain Integrity (`R1`):** Confirm 100% Blood core (`src/*.blood`, `tests/*.blood`, `phase0/`), pinned `toolchain: "0.0.25"`, zero external `pkg/*` dependencies, zero FFI symbols, and complete Phase 0 report (`docs/BLOOD-RESEARCH.md`).
- [ ] **Read-Only `v0.1.x` Safety Boundary (`R2`, `R3`):** Confirm no command or code path in `v0.1.x` deletes, unlinks, or modifies user model files (writes are restricted to ModelVault's own `index.json`, `index.json.lock`, and sibling atomic temp files). Mutating `share`/`rollback`/`move` remain gated behind `v0.1.x` QA sign-off and `QA-023`.
- [ ] **Pre-Alpha & Non-Cryptographic Disclaimers (`R3`):** Verify `README.md`, `AGENTS.md`, and `modelvault doctor` explicitly document Blood `0.0.25` pre-alpha status and that `std.hash.Blake3` / `std.crypto.Sha256` are unaudited content-identification/integrity checksums (not production cryptographic security).
- [ ] **Synthetic Isolation (`R3`):** Verify all tests (`tests/*.blood`) and benchmarks (`scripts/bench.sh`) run exclusively on `TempDir`, `MemFs`, `SimFs`, `Env.Test`/`Env.Empty`, or `mktemp -d`, never touching `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, production credentials, or Docker sockets.
- [ ] **CLI & Machine-Readable Output (`R2`):** Verify all 7 subcommands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`), global flags before/after subcommands, RFC 8259 `--json` on `stdout` only, and exit codes (`0` success, `1` operational/verify/`doctor` error, `2` CLI usage error).
- [ ] **Roadmap & Specification Gap Audit (`R4`):** Review `docs/ROADMAP.md` to confirm `v0.1.x` is clearly marked as a remediation checkpoint (not product completion), "deferred deduplication" and "deferred benchmarks" are clarified accurately, and `v0.2.0`/`v0.3.0+` requirements retain measurable acceptance criteria and gates.

---

## 8. Pending External Gate: `QA-023` macOS Sequoia + Real Ollama `0.40.17` Smoke Check

> **`ready_for_QA` != release-approved:** Because this Linux WSL2 environment cannot build or run macOS binaries or access a real macOS Ollama `0.40.17` installation, `QA-023` remains **pending external verification** on `aarch64-apple-darwin` (macOS Sequoia).

**Reproduction Steps on macOS Sequoia (`aarch64-apple-darwin`):**
1. Ensure Blood `0.0.25` (`store vintage #e480e909`) and Xcode Command Line Tools are installed (if Armv8.2 CPU compatibility is needed, set `BLOOD_CPU=generic` per `.agents/skills/blood/SKILL.md`).
2. Checkout `agent/dev` and run the local verification and release build:
   ```sh
   blood load .
   blood check
   blood lint
   blood test
   blood build modelvault.main --release --opt 3 -o target/modelvault
   ```
3. Run read-only discovery, listing, verification, storage, and health checks against a real Ollama `0.40.17+` store (`manifests-v2/` + `blobs/sha256-*`) using an isolated temporary index:
   ```sh
   TMP_IDX="$(mktemp -d)/index.json"
   ./target/modelvault --index "$TMP_IDX" scan --ollama-dir "${OLLAMA_MODELS:-$HOME/.ollama/models}" --json
   ./target/modelvault --index "$TMP_IDX" list --engine ollama --json
   ./target/modelvault --index "$TMP_IDX" verify --all --json
   ./target/modelvault --index "$TMP_IDX" storage --json
   ./target/modelvault --index "$TMP_IDX" doctor --json
   ```
4. **Confirm Pass Criteria:**
   - All `manifests-v2/` models appear under `engine: "Ollama"` with non-empty `model_name`, valid `expected_sha256`, and resolved `blobs/sha256-*` paths.
   - `verify --all` exits `0` with matching `expected_sha256` digests; `storage` reports macOS `df -Pk` disk capacity (`available: true`); `doctor` exits `0` with no false `broken_symlink` or `unreferenced_blob` errors for `manifests-v2/` models.
