# Clot Requirements Traceability Matrix (`docs/REQUIREMENTS.md`)

**Baseline:** `ORIGINAL_REQUEST.md` (`R1`–`R5` & Acceptance Criteria)  
**Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)`  
**Scope:** Read-Only Core `v0.1.0` + Active `v0.1.x` QA Remediation (`QA-030`–`QA-033`, `PERF-1`, `OBS-1`; mutating `share`/`rollback`/`move` gated on `v0.1.x` QA sign-off and `QA-023` macOS/Ollama check)

---

## 1. `R1` — Language Discipline, Blood Skill, and Phase Zero Research

| Req ID | Requirement | Implementation / Artifact | Verification / Tests |
|---|---|---|---|
| `R1.1` | Core application written 100% in Blood without substituting Rust/Go/C++/Python | `package.blood`, `src/{model,fs,hash,dedup,gguf,discover,index,ops,cli,main}.blood` | `blood check`, `blood lint`, `blood build clot.main --release --opt 3` |
| `R1.2` | Install & follow official Blood coding agent skill; pin compiler version | `.agents/skills/blood/SKILL.md`, `package.blood` (`toolchain: "0.0.25"`), `phase0/package.blood` (`toolchain: "0.0.25"`), `blood-lint.json` (`{"lexicon": true}`) | `blood --version` (`0.0.25`), `AGENTS.md` |
| `R1.3` | Do not invent unsupported APIs; zero external packages (`std`-only offline resilience) | `package.blood` (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`, zero FFI/external deps) | `blood load .`, `blood check` |
| `R1.4` | Phase 0 Topic 1: File & directory creation (`make_dir_all`, `create_dir`, `OpenHow`) | `phase0/src/fs_ops.blood` (`probe_creation`), `docs/BLOOD-RESEARCH.md` §3 Topic 1 | `phase0/tests/phase0_tests.blood` (`T1 creation on SystemFs and MemFs`) |
| `R1.5` | Phase 0 Topic 2: Recursive/iterative directory traversal & non-UTF-8 entries | `phase0/src/fs_ops.blood` (`walk_iterative`, `list_lossless`), `docs/BLOOD-RESEARCH.md` §3 Topic 2 | `phase0/tests/phase0_tests.blood` (`T2 iterative traversal and non-UTF-8 entry via list_lossless`) |
| `R1.6` | Phase 0 Topic 3: Streaming reads/writes with zero-alloc buffer reuse | `phase0/src/fs_ops.blood` (`probe_streaming`), `docs/BLOOD-RESEARCH.md` §3 Topic 3 | `phase0/tests/phase0_tests.blood` (`T3 streaming reads and writes with zero-alloc buffer reuse`) |
| `R1.7` | Phase 0 Topic 4: Binary file parsing & UTF-8 validation | `phase0/src/parse_hash.blood` (`probe_binary_reader`), `docs/BLOOD-RESEARCH.md` §3 Topic 4 | `phase0/tests/phase0_tests.blood` (`T4 binary reader and UTF-8 validation`, `T4/18 property probe on Tape (VM)`) |
| `R1.8` | Phase 0 Topic 5: File size & filesystem metadata (`Stat` + `statvfs` vs `df -Pk`) | `phase0/src/fs_ops.blood` (`probe_metadata`), `docs/BLOOD-RESEARCH.md` §3 Topic 5 | `phase0/tests/phase0_tests.blood` (`T5 metadata and df fallback`) |
| `R1.9` | Phase 0 Topics 6 & 7: Symlinks, `ELOOP`, hard links, `FileId` shared storage | `phase0/src/fs_ops.blood` (`probe_links_and_identity`), `docs/BLOOD-RESEARCH.md` §3 Topics 6–7 | `phase0/tests/phase0_tests.blood` (`T6 and T7 symlinks, ELOOP, hard links, and FileId on SystemFs and MemFs`) |
| `R1.10` | Phase 0 Topic 8: Streaming file hashing (`Blake3`, `Sha256`, `Xxh64`) | `phase0/src/parse_hash.blood` (`probe_streaming_hashing`), `docs/BLOOD-RESEARCH.md` §3 Topic 8 | `phase0/tests/phase0_tests.blood` (`T8 streaming hashing Blake3 Sha256 Xxh64 constant memory`) |
| `R1.11` | Phase 0 Topic 9: Atomic rename & durability (`write_atomic`, `write_durable`, `AtomicFile`) | `phase0/src/fs_ops.blood` (`probe_atomic`), `docs/BLOOD-RESEARCH.md` §3 Topic 9 | `phase0/tests/phase0_tests.blood` (`T9 atomic rename and symlink replacement`) |
| `R1.12` | Phase 0 Topic 10: Cross-filesystem movement (`EXDEV` fallback) | `phase0/src/fs_ops.blood` (`move_with_exdev_fallback`), `docs/BLOOD-RESEARCH.md` §3 Topic 10 | `phase0/tests/phase0_tests.blood` (`T10 cross-FS EXDEV fallback via FaultFs`) |
| `R1.13` | Phase 0 Topic 11: Temporary files (`TempDir`, `temp_seed`, `CreateNew`) | `phase0/src/fs_ops.blood` (`probe_tempfiles`), `docs/BLOOD-RESEARCH.md` §3 Topic 11 | `phase0/tests/phase0_tests.blood` (`T11 TempDir and temp_seed`) |
| `R1.14` | Phase 0 Topic 12: Memory-mapped files (`mmap_ro_fd`, `mmap_ro_os`, `ReadMap`, 0-byte edge) | `phase0/src/fs_ops.blood` (`probe_mmap`), `docs/BLOOD-RESEARCH.md` §3 Topic 12 | `phase0/tests/phase0_tests.blood` (`T12 mmap_ro_fd and mmap_ro_os on SystemFs and MemFs`) |
| `R1.15` | Phase 0 Topic 13: Concurrent file ops (`PoolTasks`, `Tasks.Deterministic`, `Shared<Mutex<T>>`, `with_lock`) | `phase0/src/effects_faults.blood` (`probe_concurrency`), `docs/BLOOD-RESEARCH.md` §3 Topic 13 | `phase0/tests/phase0_tests.blood` (`T13 concurrent file ops under PoolTasks`, `T13/15 deterministic concurrency...`) |
| `R1.16` | Phase 0 Topics 14 & 15: Typed FS effects & in-memory FS (`MemFs`, `Fs.Empty`, `SimFs`) | `phase0/src/effects_faults.blood` (`write_and_read_typed`, `probe_memfs_gaps`), `docs/BLOOD-RESEARCH.md` §3 Topics 14–15 | `phase0/tests/phase0_tests.blood` (`T14 and T15 ...`) |
| `R1.17` | Phase 0 Topic 16: Error handling, `FaultFs` forwarding layer, `SimFsFaults`, `sim_fs_cut_sweep` | `phase0/src/effects_faults.blood` (`FaultFs`, `DurableIndexCutTarget`), `docs/BLOOD-RESEARCH.md` §3 Topic 16 | `phase0/tests/phase0_tests.blood` (`T16 FaultFs ...`, `T16 SimFsFaults and sim_fs_cut_sweep`) |
| `R1.18` | Phase 0 Topic 17: CLI argument parsing (`@derive(cli.Command)`, `Stdio.Capture`) | `phase0/src/parse_hash.blood` (`ProbeCli`, `probe_cli`), `docs/BLOOD-RESEARCH.md` §3 Topic 17 | `phase0/tests/phase0_tests.blood` (`T17 CLI derive and Stdio.Capture`) |
| `R1.19` | Phase 0 Topic 18: Persistent storage & JSON (`@derive(std.Json)`, `Cursor`, `std.json.Bad`) | `phase0/src/parse_hash.blood` (`ProbeRecord`, `probe_json`), `docs/BLOOD-RESEARCH.md` §3 Topic 18 | `phase0/tests/phase0_tests.blood` (`T18 JSON roundtrip, Cursor, and std.json.Bad`) |
| `R1.20` | Phase 0 Topic 19: Native & cross-architecture compilation findings | `docs/BLOOD-RESEARCH.md` §3 Topic 19 (`x86_64-linux-gnu` Ok; `aarch64-linux-gnu`, `wasm32-wasip1`, `x86_64-apple-darwin` IR/link findings) | `blood build` (`--dev`, `--release --opt 3`, `--lto thin`, `--target ...`) |

---

## 2. `R2` — Modular Architecture and Initial Release Functionality (Read-Only Core)

| Req ID | Requirement | Module(s) & Key Symbols | Verification / Tests |
|---|---|---|---|
| `R2.1` | Single native CLI executable (no daemons, servers, web frameworks) | `src/main.blood` (`main`), `src/cli.blood` (`RootCli`, `SubCmd`, `run_args`) | `blood build clot.main --release --opt 3`, `tests/cli_e2e_tests.blood` |
| `R2.2` | Typed filesystem abstraction & replaceable FS / storage services | `src/fs.blood` (`walk_tree`, `FaultFs`, `StorageInfo`, `StorageInfo.Fixed`, `StorageInfo.Host`) | `tests/hash_dedup_tests.blood` (`M1 StorageInfo Fixed and Host`, `M1 FaultFs permission errors...`) |
| `R2.3` | Model discovery across Ollama, LM Studio, Hugging Face cache, llama.cpp, and custom dirs (`v0.1.x`: `QA-031`, `QA-033`, `PERF-1`, `ADR-007`) | `src/discover.blood` (`resolve_roots`, `discover_models`, `discover_ollama_root`, `discover_lmstudio_root`, `discover_hf_root`, `discover_llamacpp_root`, `discover_custom_root`, `add_consolidated_entry`, `has_structured_model_name`, `resolve_dir_cached`, `resolve_regular_path_cached`) | `tests/discover_tests.blood` (`M2 discover ...` + `QA-031` structured name preservation, `QA-033` double-symlink-to-hardlinks, `PERF-1` `ResolveCountFs` `O(dirs)` cache verification), `tests/cli_e2e_tests.blood` |
| `R2.4` | Persistent atomic JSON index (`path`, `size_bytes`, `engine`, `format`, `identity`, hashes, GGUF summary; `v0.1.x`: `QA-032` v1 legacy diagnostics merge) | `src/model.blood` (`VaultIndex`, `ModelEntry`, `RootRecord`, `ScanDiagnostic`, `VaultConfig`), `src/index.blood` (`resolve_index_path`, `resolve_config_path`, `load_config_or_default`, `load_index`, `try_load_index`, `save_index`, `find_stale_temp_files`, `cleanup_stale_temp_files`), `src/ops.blood` (`diag_covered_by_roots`) | `tests/index_crash_tests.blood` (all 7 `M3 ...` tests), `tests/cli_e2e_tests.blood` (`QA-032` raw-JSON v1 index omitting `"gguf_invalid"` + incremental `scan --path`) |
| `R2.5` | Duplicate detection: size grouping -> partial XXH64 prefilter -> mandatory full streaming BLAKE3 (`O(CHUNK_SIZE)` RAM; `v0.1.x`: `QA-030`, `QA-032`) | `src/hash.blood` (`CHUNK_SIZE`, `compute_prefilter_xxh64`, `compute_full_hashes_with_buf`, `hash_candidates_parallel`), `src/dedup.blood` (`find_duplicates`, `DedupReport`), `src/ops.blood` (`record_hashed_entry`, dead loop removed in `run_duplicates`) | `tests/hash_dedup_tests.blood` (`M1 negative control...`, `M1 concurrent PoolTasks...`, `M1 SystemFs and MemFs parity...`), `tests/cli_e2e_tests.blood` (`QA-030` cold/warm/partial-hit `scan --hash` counts, `QA-032`) |
| `R2.6` | Distinguish byte-identical duplicates from hard-linked shared storage (`FileIdentity`; `v0.1.x`: `QA-033` physical collapse with preserved `extra_engines`) | `src/model.blood` (`FileIdentity`, `FileIdKey`, `HardLinkedGroup`, `DuplicateGroup`), `src/dedup.blood` (`physical_key`, `find_duplicates`), `src/discover.blood` (strict `(by_path, by_canon)` consolidation) | `tests/hash_dedup_tests.blood` (`M1 SystemFs and MemFs parity...`, `M1 property test...`), `tests/discover_tests.blood` (`M2 discover consolidates...`, `QA-033` double-symlink-to-hardlinks) |
| `R2.7` | Handle files changing during scans (`FileChangedMidScan` + live `stat` cache check) without deleting anything | `src/hash.blood` (`compute_full_hashes_with_buf` pre/post `stat_fd` & `stat_follow_os`), `src/dedup.blood` (`live_stat_matches_entry`, `skipped_changed_files`), `src/ops.blood` (`run_scan`, `run_duplicates`) | `tests/hash_dedup_tests.blood` (`M1 mid-scan change via FaultFs MutateOnRead and live rewrite handled per-file`) |
| `R2.8` | GGUF v1/v2/v3 streaming inspection (`architecture`, params, tensors, quantization) & safe handling of malformed/truncated/unsupported files | `src/gguf.blood` (`GgufSource`, `FileGgufSource`, `parse_gguf_bytes`, `inspect_gguf_file`, `inspect_gguf_summary`, `MAX_KV_COUNT`, `MAX_TENSOR_COUNT`, `MAX_STRING_LEN`, `MAX_NESTED_DEPTH`, `MAX_ARRAY_SKIP_BYTES`, `MAX_METADATA_BYTES`), `src/model.blood` (`QuantKind`, `QuantBucket`, `GgufSummary`) | `tests/gguf_tests.blood` (`M2 GGUF v1, v2, and v3...`, `M2 GGUF skips...`, `M2 GGUF rejects FUGG...`, `M2 GGUF adversarial bounds...`, `M2 sparse multi-GiB...`, `M2 property test...`) |
| `R2.9` | Memory requirement estimation with explicit documented assumptions | `src/gguf.blood` (`default_assumptions`, `estimate_memory`, `estimate_memory_with_file_size`), `src/model.blood` (`MemoryAssumptions`, `MemoryEstimate`), `src/ops.blood` (`format_inspect_human`) | `tests/gguf_tests.blood` (`M2 memory estimator exact GQA KV cache vs fallback heuristic and overrides`), `tests/cli_e2e_tests.blood` |
| `R2.10` | All 7 CLI commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) with progress, errors, exit codes, and `--json` (`v0.1.x`: `QA-030`, `QA-032`, `OBS-1`) | `src/cli.blood` (`RootCli`, `SubCmd`, `run_args`), `src/ops.blood` (`run_scan`, `run_list`, `run_duplicates`, `run_inspect`, `run_storage`, `run_verify`, `run_doctor`, `verify_exit_code`, `doctor_exit_code`, `record_hashed_entry`, `diag_covered_by_roots`, `push_unique_disk_target`, `stat_dev_with_notfound_fallback`) | `tests/cli_e2e_tests.blood` (`M3 CLI usage errors...`, `M3 CLI E2E across all 7 commands...`, `QA-030` warm/partial-hit `scan --hash`, `QA-032` raw-JSON v1 index + incremental scan, `OBS-1` `doctor` `st.dev` dedup) |
| `R2.11` | Interoperability & migration readiness research (`share` & `move` deferred post-QA) | `docs/ARCHITECTURE.md` §7, `docs/ROADMAP.md` §2, `docs/DECISIONS.md` (`ADR-006`) | Architectural review & `phase0` `T10` `EXDEV` probe |

---

## 3. `R3` — Safety, Synthetic Testing, and Benchmarking

| Req ID | Requirement | Implementation / Artifact | Verification / Tests |
|---|---|---|---|
| `R3.1` | Pre-alpha Blood & unaudited stdlib crypto disclaimers; no real host model access in tests/benchmarks | `AGENTS.md`, `README.md`, `src/ops.blood` (`doctor` `runtime_capabilities`), `tests/*.blood` (all use `TempDir`/`MemFs`/`SimFs`/`Env.Test`/`Env.Empty`) | Code inspection of `tests/*.blood` |
| `R3.2` | Empty directories | `src/fs.blood` (`walk_tree`), `src/discover.blood` | `tests/hash_dedup_tests.blood` (`M1 empty directories...`), `tests/discover_tests.blood` (`M2 discover custom dirs...`) |
| `R3.3` | Duplicate model files & prefilter negative control | `src/hash.blood`, `src/dedup.blood` | `tests/hash_dedup_tests.blood` (`M1 SystemFs and MemFs parity...`, `M1 negative control...`) |
| `R3.4` | Existing hard links | `src/model.blood` (`FileIdentity`), `src/dedup.blood` | `tests/hash_dedup_tests.blood` (`M1 SystemFs and MemFs parity...`), `tests/discover_tests.blood` (`M2 discover consolidates...`) |
| `R3.5` | Broken symlinks & symlink loops (`ELOOP` & ancestor cycles vs valid DAGs) | `src/fs.blood` (`walk_tree`, `ancestor_ids`, `visited_dirs`, `classify_io_diagnostic`) | `tests/hash_dedup_tests.blood` (`M1 broken symlinks, symlink loops (mutual and ancestor), DAG dedup, and non-UTF-8`), `tests/discover_tests.blood` |
| `R3.6` | Permission errors (`Denied`, `NotPermitted`) | `src/fs.blood` (`FaultFs`, `walk_tree`), `src/ops.blood` (`run_doctor`) | `tests/hash_dedup_tests.blood` (`M1 FaultFs permission errors...`), `tests/discover_tests.blood` (`M2 discover custom dirs...`) |
| `R3.7` | Malformed & adversarial GGUF metadata | `src/gguf.blood` (`parse_gguf_core`) | `tests/gguf_tests.blood` (`M2 GGUF rejects FUGG...`, `M2 GGUF adversarial bounds...`) |
| `R3.8` | Interrupted writes, stale temp files, & corrupt index detection | `src/index.blood` (`load_index`, `save_index`, `find_stale_temp_files`, `cleanup_stale_temp_files`) | `tests/index_crash_tests.blood` (`M3 load_index fails IndexCorrupt...`, `M3 stale temp file detection...`) |
| `R3.9` | Simulated failed transfers & insufficient disk capacity (`FaultFs`, `SimFsFaults`) | `src/fs.blood` (`FaultFs`, `StorageInfo.Fixed`), `src/index.blood` (`save_index`) | `tests/index_crash_tests.blood` (`M3 FaultFs ENOSPC on write and EIO on rename...`, `M3 SimFsFaults...`) |
| `R3.10` | Concurrent file operations & mid-scan mutation | `src/hash.blood` (`hash_candidates_parallel` via `std.tasks.Tasks`), `src/fs.blood` (`FaultFs.MutateOnRead`) | `tests/hash_dedup_tests.blood` (`M1 concurrent PoolTasks...`, `M1 mid-scan change...`) |
| `R3.11` | Recovery/index consistency after unexpected termination (`sim_fs_cut_sweep`) | `src/index.blood` (`write_durable` + `SyncMode.Ordered`), `tests/index_crash_tests.blood` (`VaultIndexCutTarget`) | `tests/index_crash_tests.blood` (`M3 SimFsFaults ... and sim_fs_cut_sweep crash consistency`) |
| `R3.12` | Property-based testing (`std.Tape` under VM) | `tests/hash_dedup_tests.blood`, `tests/gguf_tests.blood`, `tests/index_crash_tests.blood` | `blood test --engine vm -k "(VM)"` (3 property tests, 8 cases each) |
| `R3.13` | Baseline benchmarks (8 metrics: scan, hash, peak RSS, index, large file, seq vs conc, binary size, startup) | `tests/bench_tests.blood` (`blood bench` kernels) & `scripts/bench.sh` (end-to-end release CLI harness) | Executed in final M4 benchmark & QA gate (`docs/PROGRESS.md`, `docs/HANDOFF.md`) |

---

## 4. `R4` — Documentation, Learning Guide, Git Workflow, and QA Handoff

| Req ID | Requirement | Artifact | Status |
|---|---|---|---|
| `R4.1` | Repository instructions | `AGENTS.md` | Complete |
| `R4.2` | Open-source README | `README.md` | Complete |
| `R4.3` | Requirements traceability matrix | `docs/REQUIREMENTS.md` | Complete |
| `R4.4` | System architecture & deferred `share`/`move` design | `docs/ARCHITECTURE.md` | Complete |
| `R4.5` | Phased roadmap & full gap audit (`v0.1.0`, `v0.1.x` Phase 1.5, gated `v0.2.0`, `v0.3.0+`) | `docs/ROADMAP.md` | Complete (`v0.1.x` gap audit & pending `QA-023` gate recorded) |
| `R4.6` | Architectural Decision Records (`ADR-001`–`ADR-007`) | `docs/DECISIONS.md` | Complete (`ADR-007` added for `v0.1.x` `PERF-1`/`QA-031`/`QA-033`) |
| `R4.7` | Phase 0 Blood research report | `docs/BLOOD-RESEARCH.md` | Complete |
| `R4.8` | Educational Blood & systems guide | `docs/LEARNING.md` | Complete |
| `R4.9` | Structured progress/benchmark log & final QA handoff (`v0.1.x` `PERF-1` bench + `ready_for_QA` + pending `QA-023`) | `docs/PROGRESS.md`, `docs/HANDOFF.md` | Updated for `v0.1.x` remediation & re-verification |
| `R4.10` | Cohesive logical commits (fix + regression test) on `agent/dev` / `feature/desktop-gui` | `git log` | Enforced per logical deliverable |

---

## 5. `R5` — Native Desktop GUI — Blood UI (`v0.4.0`, `feature/desktop-gui`)

| Req ID | Requirement | Target Artifact | Verification |
|---|---|---|---|
| `R5.1` | First-party Blood UI stack (`pkg/ui`, `ui.app`, `ui.desktop`, `ui.tokens`, `motion`), pinned exact versions; no Electron/Tauri/web/TUI | `workspace.blood`, `desktop/package.blood`, `package.lock`, `ADR-011`, `AGENTS.md` | `blood pkg fetch`, `blood check`, `blood load .` |
| `R5.2` | Standalone `clot` CLI stays independently buildable and runnable with zero GUI deps, graphics libs, or display server | root `package.blood` (zero GUI/FFI deps; `toolchain` pinned in `workspace.blood`) | `blood build clot.main --release --opt 3` |
| `R5.3` | Shared Blood core for discovery, config/index, hashing, dedup, format parsing, memory estimates, storage, verify, doctor, share, move, rollback | root `workspace.blood` (`members: [".", "desktop"]`) | Shared-core + CLI/GUI equivalence tests |
| `R5.4` | Phase A prototype: window creation/close, buttons, text input, virtualized list, folder selection (graceful `Unsupported` fallback on Linux), background scan + progress + error delivery + safe cancel | `desktop/src/main.blood`, `desktop/src/state.blood`, `docs/BLOOD-RESEARCH.md` | `ui.Scene` headless tests + Linux build/exit probe (`rc=2` without native host) |
| `R5.5` | Phase B read-only views: Models (search/filter/sort/virtualized `ui.VList`/logical vs shard vs physical/states), Model Details (GGUF/Safetensors/ONNX/MLX/shards/memory assumptions/manual copy fallback since `ui` `0.0.25` lacks text clipboard), Duplicates (dup vs hardlink/logical upper bound), Storage & Health (`doctor`/`verify`/honest unavailable), Settings (locked reload-merge-save config add/remove/update, atomic writes, whole-drive warning), Refresh action | `desktop/src/state.blood`, `desktop/src/views.blood`, `desktop/src/worker.blood`, `desktop/src/main.blood` | `desktop/tests/desktop_tests.blood` (`ui.Scene` + `FakeShell` + `OutlineText` + real `TempDir` worker tests) |
| `R5.6` | Phase C mutating views: `share`/`move` dry-run preview first (with preview warnings rendered and previewed options frozen for Apply), explicit apply, execution-time revalidation (including absent move destinations), engine guardrails, `rollback` list (explicit error state) + confirm + recovery guidance, safe cancel (slot-polled between phases) & close/quit-during-mutation guard (`ClosePolicy.Ask` / `QuitPolicy.Ask` / `Shell.on_close` / `Shell.on_quit`) | `desktop/src/state.blood`, `desktop/src/worker.blood`, `desktop/src/main.blood`, `src/migrate.blood` | Mutation confirmation, cross-file drift, dest fingerprint, rollback, cancel, and close/quit-guard tests |
| `R5.7` | Accessibility & usability: keyboard focus/navigation, meaningful labels, readable contrast, resizable layout, long-path handling, duplicate-submit prevention, virtualized `ui.VList` | `desktop/src/views.blood` | `ui.lint_layout` + `ui.Scene` 400-row virtualization + keyboard/focus tests |
| `R5.8` | Honest per-platform status matrix (`BUILD PASS` / `LAUNCH PASS` / `INTERACTIVE TEST PASS` / `BLOCKED` / `NOT TESTED`); no cross-OS inference | `docs/PROGRESS.md`, `docs/HANDOFF.md` | Independent QA on exact commit |
