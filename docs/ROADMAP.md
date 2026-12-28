# ModelVault Roadmap (`docs/ROADMAP.md`)

ModelVault follows a strict **safety-first, QA-gated release progression**. Mutating operations against user model directories are intentionally withheld from `v0.1.0` until the read-only core, crash-consistency primitives, and Blood `0.0.25` toolchain behaviors pass external QA and security review.

---

## Phase 1: `v0.1.0` — Read-Only Core (Current Release)

**Goal:** Deliver a reliable, single-binary, read-only local AI model manager written 100% in Blood `0.0.25` (`std`-only, zero FFI), validated via synthetic fixtures, fault injection, crash-cut simulation, and property tests.

- [x] **Phase 0 Blood Feasibility (`phase0/` -> `docs/BLOOD-RESEARCH.md`):**
  - Validate all 19 systems-programming topics (file creation, `list_lossless`, zero-alloc streaming, binary parsing, `Stat` vs `df -Pk`, symlinks/`ELOOP`/hard links/`FileId`, streaming hashes, `write_durable`/`AtomicFile`, `EXDEV` fallback, `TempDir`, `mmap_ro`, `PoolTasks`/`Shared<Mutex>`, typed effects, `MemFs`/`SimFs`, `FaultFs` + `sim_fs_cut_sweep`, `@derive(cli.Command)`, `@derive(std.Json)`, and cross-arch target probes).
- [x] **Core Engine & Deduplication (`src/model.blood`, `src/fs.blood`, `src/hash.blood`, `src/dedup.blood`):**
  - Iterative symlink-safe traversal (`walk_tree`) distinguishing true ancestor loops from valid DAG aliases and reporting broken symlinks, permission errors, and non-UTF-8 entries as non-fatal diagnostics.
  - `FaultFs` forwarding layer and `StorageInfo.{Host, Fixed}` service.
  - Hard-link collapse via `FileIdentity` + size grouping + XXH64 partial prefilter + mandatory parallel streaming BLAKE3 (`1 MiB` reusable buffer) + live `stat` and `FileChangedMidScan` protection.
- [x] **GGUF Parser & Discovery (`src/gguf.blood`, `src/discover.blood`):**
  - Bounded `64 KiB` streaming GGUF v1/v2/v3 parser hardened against crafted headers, integer overflow, deep nested arrays, and invalid UTF-8.
  - Explicit-assumption memory estimator (weights + exact GQA KV cache / fallback heuristic + runtime overhead).
  - Discovery adapters for Ollama, LM Studio, Hugging Face cache, llama.cpp, and custom directories with overlap consolidation.
- [x] **Durable Index & CLI (`src/index.blood`, `src/ops.blood`, `src/cli.blood`, `src/main.blood`):**
  - Atomic durable JSON index (`Fs.with_lock` + `Fs.write_durable(..., SyncMode.Ordered)`) with `IndexCorrupt` detection and stale temp-file recovery.
  - All 7 read-only CLI commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) with RFC 8259 `--json` output and `0`/`1`/`2` exit codes.
- [x] **Final Benchmark & External QA Handoff Gate:**
  - Complete 8-metric baseline benchmarks (`tests/bench_tests.blood` + `scripts/bench.sh`), record measurements in `docs/PROGRESS.md`, and finalize `docs/HANDOFF.md` for external QA & security review.
- [x] **External QA Remediation Pass (`QA-001`–`QA-028`):**
  - Remediate all Critical (`QA-023` Ollama `manifests-v2/`), High (`QA-001`–`QA-004`, `QA-006`, `QA-024`), Medium (`QA-005`, `QA-007`–`QA-015`, `QA-025`), and Low/Info (`QA-016`–`QA-022`, `QA-026`–`QA-028`) findings plus the 6 `v0.2.0` protocol clarifications in `docs/ARCHITECTURE.md` §7.

---

## Phase 2: `v0.2.0` — Safe Interoperability & Migration (Post-QA)

**Entry Criteria:** `v0.1.0` passes external QA and security review.

**Goal:** Enable opt-in storage reclamation (`modelvault share`) and model relocation (`modelvault move`) using the safety boundaries and crash-consistent protocols specified in `docs/ARCHITECTURE.md` §7.

- **`modelvault share` (Cross-Engine Weight Deduplication):**
  - `--dry-run` default preview showing exact hard-link/symlink plan, `FileIdentity.dev` compatibility, and recoverable bytes; require explicit `--apply` / `--yes` to mutate.
  - Pre-link live `stat` + full streaming BLAKE3 verification (plus SHA-256 verification when `expected_sha256` is present).
  - Engine-aware guardrails: never mutate Ollama manifests/internal DBs or Hugging Face `.locks/`; permit safe hard links or symlinks only where engine semantics remain intact.
  - Atomic staging with sibling backup hard links and durable rollback tokens (`rollback/<tx_id>.json`), plus `modelvault rollback <tx_id>` recovery command.
- **`modelvault move` (Same-FS & Cross-FS Migration):**
  - Same-filesystem atomic `Fs.rename_os` + `Fs.sync_dir_os`.
  - Cross-filesystem (`EXDEV`) protocol: `StorageInfo.disk_space` pre-flight capacity gate -> source snapshot & BLAKE3 -> exclusive `O_EXCL` chunked copy with streaming digest verification -> `SyncMode.Ordered` flush + atomic destination rename -> source stability verification (`FileChangedMidScan` guard) -> source unlink & atomic index update.
  - Atomic shard-group handling for llama.cpp split GGUF files (`*-NNNNN-of-MMMMM.gguf`).
- **Verification Expansion:**
  - `FaultFs` (`ENOSPC`, `EIO`, `EXDEV`, `MutateOnRead`) and `SimFs` `sim_fs_cut_sweep` crash-consistency suites covering every edge of `share`, `move`, and `rollback`.

---

## Phase 3: `v0.3.0+` — Extended Formats, Watch Mode & Cross-Platform CI

**Goal:** Broaden model ecosystem inspection, incremental indexing, and multi-architecture distribution as Blood matures toward `1.0`.

- **Additional Format Inspectors (Read-Only):**
  - **Safetensors** header parser (bounded JSON metadata length check, tensor shape/dtype breakdown, parameter count, BF16/FP16/FP8 weight estimation).
  - **ONNX** protobuf header summary and **MLX** directory/config inspection.
- **Workflow Ergonomics:**
  - `modelvault config` subcommands (`init`, `show`, `add-dir`, `validate`) using `write_durable`.
  - Incremental `scan --watch` / `verify --watch` event-driven index refresh (evaluating Blood `watch` capabilities once available offline or in `std`).
  - Split-shard GGUF aggregation in `inspect` (automatically summing multi-shard parameter counts and tensor payloads).
- **Cross-Architecture & Platform Support:**
  - Automated cross-compilation and native test CI for `aarch64-unknown-linux-gnu` (with arm64 sysroot/`lld`) and `aarch64-apple-darwin` (verifying `BLOOD_CPU=generic` for Armv8.2 compatibility notes in `.agents/skills/blood/SKILL.md` and Apple SDK linker requirements in `docs/BLOOD-RESEARCH.md`).
  - Re-evaluate Blood compiler upgrades beyond `0.0.25` and `std.crypto` / `std.hash` audit status as Blood progresses toward 1.0.
