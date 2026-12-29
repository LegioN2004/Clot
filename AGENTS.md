# ModelVault Repository Instructions (`AGENTS.md`)

**Repository:** `/workspace/modelvault`  
**Active Branch:** `agent/dev`  
**Pinned Toolchain:** `blood 0.0.25` (`store vintage #e480e909`) — pinned in `package.blood` and `phase0/package.blood`.

This document defines mandatory toolchain, safety, architecture, and workflow rules for contributors and coding agents working in ModelVault.

---

## 1. Mandatory Reading & Blood Toolchain Rules

1. **Read the Blood skill first:** Before modifying any `.blood` file or `package.blood`, read `.agents/skills/blood/SKILL.md`.
2. **Keep the compiler pinned:** Both `package.blood` and `phase0/package.blood` pin `toolchain: "0.0.25"`. Never auto-upgrade the toolchain mid-milestone.
3. **Zero external packages:** `package.blood` depends strictly on Blood's `std` (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`) with zero `pkg/*` dependencies and zero FFI symbols (`ffi` omitted). Do not introduce `blood pkg add` dependencies or FFI without an approved ADR.
4. **100% Blood core:** All core application logic, tests, and Phase 0 experiments are written in Blood. Shell scripts are permitted only for development and benchmark automation (e.g., `scripts/bench.sh`).
5. **Strict `blood-lint.json` (`{"lexicon": true}`):**
   - Never use `/* */` comments (`//` and `///` only) or trailing `;`.
   - Never write `let mut`; all `let` bindings are mutable until borrowed (`let x: u64 = 0`).
   - Pass `mut x` and `move x` explicitly at both definition and call site (`f(mut x)`, `f(move x)`).
   - Never write bare `catch { _ => () }` or `catch { _ => "" }` or discard `try` (`silent_catch` / `silent_try_discard`); match concrete errors or propagate with `?`.
   - Use `pub` for exported items/fields and `priv` for internal helpers; keep test-only helpers `priv` inside test files (`tests/*_tests.blood`) to avoid `unwired_export` lint findings in binary packages.
   - Annotate all-scalar structs with `@derive(Copy)` when <= 64 bytes; use `view str` / `[T]` / `get_view` instead of unnecessary `.clone()`.
   - Consume `linear` resources (`std.os.Fd`, `std.sys.AtomicFile`, `std.ReadMap`, `std.r#test.TempDir`, `std.tasks.Task`, `std.sync.Shared<Mutex<T>>`) on every control-flow path via `defer` or explicit cleanup.
   - Avoid unbounded recursion (Blood has no guaranteed TCO); use iterative `loop`/`while` with explicit `Vec` stacks and hard bounds.

---

## 2. Canonical Build, Check, Lint & Test Commands

Run all commands from `/workspace/modelvault` (or `/workspace/modelvault/phase0` for Phase 0) with `export PATH="$HOME/.blood/bin:$PATH"`:

```sh
# Bind/sync workspace store
blood load .

# Type & effect check
blood check

# Lexicon & static lint gate
blood lint

# Run full test suite (auto-routes Tape property tests to VM and host/SimFs tests to native)
blood test

# Run VM-compatible Tape property tests explicitly under the Blood VM engine
blood test --engine vm -k "(VM)"

# List all tests with their assigned execution engine (native vs vm)
blood test --list

# Build debug and optimized release binaries
blood build modelvault.main --dev -o target/modelvault-dev
blood build modelvault.main --release --opt 3 -o target/modelvault

# Run needs-free CPU/in-memory microbenchmarks
blood bench

# Run Phase 0 research suite
(cd phase0 && blood check && blood lint && blood test)
```

> **Note on `blood test --engine vm`:** Invoking `blood test --engine vm` without `-k "(VM)"` will execute VM-compatible tests and refuse the tests that require native host/mutex/`SimFs` effects (`refused: host effects require native execution`, exiting with code `2`). Use `-k "(VM)"` when targeting VM-only property tests explicitly.

---

## 3. Non-Negotiable Safety & Isolation Rules

1. **Experimental pre-alpha disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations. ModelVault uses them strictly for content identification and integrity verification — **never** claim production cryptographic security guarantees.
2. **Synthetic fixtures only:** Tests and benchmarks MUST operate exclusively on `std.r#test.TempDir`, `std.sys.MemFs`, `std.sys.SimFs`, `std.sys.Env.Test` / `std.sys.Env.Empty`, and `mktemp -d` temporary directories.
3. **Never touch real host state in tests/benchmarks:** Never read or mutate `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, production credentials, Docker sockets, or unrelated repositories during automated tests or benchmarks. Always isolate `HOME`, `XDG_STATE_HOME`, and `XDG_CONFIG_HOME` via `std.sys.Env.Test` or `--config`/`--index` flags.
4. **Never download real/large AI models:** Generate minimal valid synthetic GGUF headers, sparse multi-GiB files (`write_at`), and synthetic payloads in memory or temp directories.
5. **Preview-by-default mutation safety (`v0.2.0`):** ModelVault `v0.1.x` commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) never modify or delete discovered model files. `v0.2.0` mutating commands (`share`, `move`) default to `--dry-run` and require explicit `--apply`/`--yes`, keeping Ollama/HF immutability guardrails and pre-mutation rollback WALs (`docs/ARCHITECTURE.md` §7, `ADR-008`).

---

## 4. Branch & Commit Conventions

- **Branch:** Work strictly on `agent/dev` in `/workspace/modelvault`. Never modify `main`, QA branches, or rewrite published history (no force-push).
- **Logical cohesive commits:** Prefer small, logically cohesive commits (for example, pairing a fix with its regression tests, or cohesive documentation updates) using this structured message format:
  ```text
  <type>(<scope>): <concise summary>

  What: <what changed>
  Why: <rationale / requirement>
  Decisions: <key design choices>
  Affected: <file/module>
  Verified: <exact command run and pass result>
  ```
- **Push policy:** Push verified commits to `origin agent/dev` if the remote is reachable; otherwise keep clean local commits on `agent/dev`. Never commit build artifacts (`target/`, `*.o`, `*.ll`) or credentials.

---

## 5. Module & Test Map

| Path | Namespace / Role | Key Symbols |
|---|---|---|
| `package.blood` | Root package manifest (`modelvault 0.3.0`, `blood 0.0.25`) | `modelvault.main` |
| `blood-lint.json` | Lint configuration (`{"lexicon": true}`) | — |
| `src/model.blood` | `modelvault.model`: Domain types, enums, error model, hex/byte formatters | `EngineKind`, `ModelFormat`, `FileIdKey`, `FileIdentity`, `QuantKind`, `GgufSummary`, `MemoryAssumptions`, `MemoryEstimate`, `ModelEntry`, `DuplicateGroup`, `HardLinkedGroup`, `ScanDiagnostic`, `VaultIndex`, `VaultConfig`, `DiskSpace`, `ModelVaultError`, `format_bytes_human` |
| `src/fs.blood` | `modelvault.fs`: Iterative symlink-safe traversal, `FaultFs`, `StorageInfo` | `WalkOptions`, `WalkEntry`, `WalkResult`, `walk_tree`, `FaultOp`, `FaultKind`, `FaultRule`, `FaultState`, `FaultFs`, `StorageInfo`, `StorageInfo.Fixed`, `StorageInfo.Host` |
| `src/hash.blood` | `modelvault.hash`: Streaming XXH64 prefilter + BLAKE3/SHA-256 + mid-scan checks + `PoolTasks` | `CHUNK_SIZE`, `PREFILTER_FULL_THRESHOLD`, `PREFILTER_WINDOW_SIZE`, `HashDigest`, `CandidateHashOutcome`, `compute_prefilter_xxh64`, `compute_full_hashes_with_buf`, `compute_full_hashes`, `hash_candidates_parallel` |
| `src/dedup.blood` | `modelvault.dedup`: Hard-link collapse, size grouping, prefilter, verified BLAKE3 dedup | `DedupReport`, `find_duplicates` |
| `src/gguf.blood` | `modelvault.gguf`: Bounded streaming GGUF v1/v2/v3 parser & memory estimator | `GgufSource`, `FileGgufSource`, `DummyGgufSource`, `TensorRecord`, `GgufInspectResult`, `parse_gguf_bytes`, `inspect_gguf_file`, `inspect_gguf_summary`, `default_assumptions`, `estimate_memory`, `estimate_memory_with_file_size` |
| `src/formats.blood` | `modelvault.formats`: Bounded Safetensors, ONNX protobuf, MLX package inspectors & shard group type (`v0.3.0`) | `SafetensorsSummary`, `OnnxSummary`, `PackageInspectResult`, `ShardGroupSummary`, `parse_safetensors_bytes`, `inspect_safetensors_file`, `parse_onnx_bytes`, `inspect_onnx_file`, `inspect_package_dir` |
| `src/discover.blood` | `modelvault.discover`: Engine discovery adapters, shard parser & overlap consolidation | `ResolvedRoot`, `DiscoveryOptions`, `DiscoveryResult`, `ShardInfo`, `parse_shard_info`, `resolve_roots`, `discover_models` |
| `src/index.blood` | `modelvault.index`: XDG path resolution, config/index load & durable save, advisory lock, recovery | `SCHEMA_VERSION`, `resolve_index_path`, `resolve_config_path`, `load_config_or_default`, `save_config`, `load_index`, `try_load_index`, `save_index`, `find_stale_temp_files`, `cleanup_stale_temp_files` |
| `src/ops.blood` | `modelvault.ops`: Implementations & formatters for read-only, `config`, `inspect`, and `--watch` commands | `run_scan`, `run_scan_watch`, `run_list`, `run_duplicates`, `run_inspect`, `run_inspect_any`, `run_storage`, `run_verify`, `run_verify_watch`, `run_doctor`, `run_config_{init,show,add_dir,validate}` |
| `src/migrate.blood` | `modelvault.migrate`: Safe `share`, `rollback`, and `move` (`v0.2.0`) | `ShareOptions`, `RollbackOptions`, `MoveOptions`, `run_share`, `run_rollback`, `run_move`, `resolve_rollback_dir`, `is_valid_tx_id` |
| `src/cli.blood` | `modelvault.cli`: `@derive(cli.Command)` parser & dispatcher | `RootCli`, `SubCmd`, `ConfigSubCmd`, `run_args` |
| `src/main.blood` | `modelvault.main`: Native entrypoint providing `Host`, `PoolTasks`, `StorageInfo.Host` | `main` |
| `tests/hash_dedup_tests.blood` | `modelvault.tests`: M1 traversal, symlinks/loops/DAGs, `FaultFs`, hashing, dedup, `Tape` tests | `12` tests (`M1 ...`, QA) |
| `tests/gguf_tests.blood` | `modelvault.tests`: M2 GGUF v1/v2/v3, adversarial bounds, sparse 2 GiB, memory estimator, `Tape` tests | `8` tests (`M2 ...`, QA) |
| `tests/discover_tests.blood` | `modelvault.tests`: M2 Ollama, LM Studio, HF cache, llama.cpp, custom, overlap consolidation tests | `14` tests (M2 + QA + `v0.1.x` `QA-031`/`QA-033`/`PERF-1` tests) |
| `tests/index_crash_tests.blood` | `modelvault.tests`: M3 index paths, corruption, stale temps, `FaultFs`, `SimFsFaults`, `sim_fs_cut_sweep`, `Tape` tests | `8` tests (`M3 ...`, `VaultIndexCutTarget`, QA) |
| `tests/cli_e2e_tests.blood` | `modelvault.tests`: M3 CLI usage/help/version/flags + full 7-command E2E suite | `15` tests (M3 + QA + `v0.1.x` `QA-030`/`QA-032`/`OBS-1`/`QA-034` tests) |
| `tests/migrate_tests.blood` | `modelvault.tests`: `v0.2.0` `share`, `rollback`, `move`, guardrails, `FaultFs`, `SimFs` cut sweeps, CLI E2E | `11` tests (`ShareCutTarget`, `MoveCutTarget`, `QA-035`–`QA-041`) |
| `tests/formats_tests.blood` | `modelvault.tests`: `v0.3.0` Safetensors, ONNX, MLX, split-shard GGUF, `config`, and `--watch` tests | `5` tests (`v0.3.0 ...`) |
| `tests/bench_tests.blood` | `modelvault.tests`: `needs`-free CPU/in-memory microbenchmarks (`blood bench`) | `1` test + `6` `bench_*` kernels (`74` root tests total) |
| `scripts/bench.sh` | End-to-end I/O, RSS, large-file, concurrency, binary-size, and startup benchmarks | Release CLI harness |
| `phase0/` | `phase0`: Self-contained 19-topic feasibility probe package | `phase0/src/{main,fs_ops,parse_hash,effects_faults}.blood`, `phase0/tests/phase0_tests.blood` |
| `docs/BLOOD-RESEARCH.md` | Phase 0 empirical findings across all 19 topics + cross-arch targets | — |
