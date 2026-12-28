# ModelVault Progress & Baseline Benchmark Log (`docs/PROGRESS.md`)

**Branch:** `agent/dev`  
**Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)`  
**Scope:** Read-Only Core `v0.1.0` (M0–M4)

---

## 1. Milestone Summary

| Milestone | Scope | Key Commits (`agent/dev`) | Status |
|---|---|---|---|
| **M0: Phase 0 & Scaffolding** | Installed Blood skill, `package.blood`, `blood-lint.json`, standalone `phase0/` package, 19-topic feasibility & cross-arch research (`docs/BLOOD-RESEARCH.md`) | `e4bcd00`–`5409330` | Complete (`19/19` Phase 0 tests pass) |
| **M1: Core Model, FS/FaultFs, Hashing & Dedup** | Domain types (`src/model.blood`), iterative symlink-safe traversal + `FaultFs` + `StorageInfo` (`src/fs.blood`), streaming XXH64/BLAKE3/SHA-256 + `PoolTasks` (`src/hash.blood`), 5-stage dedup (`src/dedup.blood`), M1 + `Tape` property tests | `71068e7`–`3b36b50`, `ce47f7e`, `e39ad8e` | Complete (`9` M1 tests pass) |
| **M2: GGUF Parser, Memory Estimator & Discovery** | Bounded 64 KiB streaming GGUF v1/v2/v3 parser + explicit-assumption memory estimator (`src/gguf.blood`), Ollama/LM Studio/HF/llama.cpp/custom adapters + overlap merge (`src/discover.blood`), M2 + `Tape` property tests | `43a8d7d`–`2adc2d8`, `d46f9fa`, `d717879` | Complete (`7` GGUF + `5` discover tests pass) |
| **M3: Atomic Index, Crash Recovery, Ops & CLI** | Atomic durable JSON index + sibling lock + stale temp cleanup (`src/index.blood`), all 7 read-only CLI operations (`src/ops.blood`), `@derive(cli.Command)` dispatcher (`src/cli.blood`), `Host`/`PoolTasks`/`StorageInfo.Host` entrypoint (`src/main.blood`), `FaultFs`/`SimFs`/`sim_fs_cut_sweep`/`Tape` + CLI E2E tests | `9b98e90`–`4e12eb5` | Complete (`7` index/crash + `2` CLI E2E tests pass) |
| **M4a: Baseline Benchmarks** | `needs`-free CPU/in-memory kernels (`tests/bench_tests.blood`, `blood bench`) and 8-metric isolated end-to-end release CLI harness (`scripts/bench.sh`) | `efe2e10`, `5c3a6e5` | Complete (all 8 metrics recorded below) |
| **M4b: Documentation & Learning Guide** | `AGENTS.md`, `README.md`, `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/LEARNING.md`, `docs/PROGRESS.md` | `2752e4a`–`925e2fb` + this commit | Complete |

---

## 2. Environment, Hardware & Toolchain Metadata

All baseline measurements below were collected from a single verified run on `agent/dev`:

- **Date (UTC):** `2026-12-28T09:37:45Z`
- **OS / Kernel:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`
- **CPU:** `AMD Ryzen 5 3500U with Radeon Vega Mobile Gfx (8 logical cores)`
- **Total RAM:** `6.73 GiB`
- **Temp Dir FS:** `tmpfs (/tmp, avail 1957316 KiB)`
- **Blood Toolchain:** `blood 0.0.25 (store vintage #e480e909)`
- **C Compiler:** `clang version 21.1.8`

---

## 3. Microbenchmarks (`blood bench`, `-O3`)

Executed via `blood bench` over `needs`-free CPU and in-memory kernels in `tests/bench_tests.blood` (`efe2e10`):

```text
name                                      median ns/iter  p95 ns/iter     MB/s  peak RSS
----------------------------------------------------------------------------------------
modelvault.tests.bench_blake3_1mb                 587385       839694   1785.2   2.8 MiB
modelvault.tests.bench_gguf_parse_header           16827        17529   1103.0   2.1 MiB
modelvault.tests.bench_index_json_100            1120181      1934343    194.5   2.8 MiB
modelvault.tests.bench_index_json_1000          10771771     15188068    202.3   8.9 MiB
modelvault.tests.bench_sha256_1mb                 633961       639610   1654.0   3.0 MiB
modelvault.tests.bench_xxh64_1mb                   85873        99793  12210.8   2.9 MiB
```

---

## 4. End-to-End Baseline Benchmarks (`./scripts/bench.sh`)

Executed against a fresh `blood build modelvault.main --release --opt 3` binary over isolated `mktemp -d` synthetic fixtures on `tmpfs` (`HOME`, `XDG_STATE_HOME`, `XDG_CONFIG_HOME`, `MODELVAULT_CONFIG`, and `MODELVAULT_INDEX` redirected inside the temp directory; real host model directories never touched):

### Metric 1 — Directory Scanning Performance
- **1,000 files** (multi-engine, cold/first-pass): `22.44 ms` (`44,554.2 files/s`)
- **1,000 files** (multi-engine, warm/cached): `16.39 ms` (`60,999.2 files/s`)
- **5,000 files** (multi-engine, cold/first-pass): `72.41 ms` (`69,049.1 files/s`)
- **5,000 files** (multi-engine, warm/cached): `77.99 ms` (`64,107.0 files/s`)
- **5,000-file scan Max RSS:** `13,988 KiB` (`13.66 MiB`)
- *Methodology note:* No root `drop_caches`; compares first-pass scan against immediate repeat warm pass on `tmpfs`.

### Metric 2 — End-to-End Streaming File Hashing (`256 MiB`)
- `scan --hash --no-index` (`256 MiB` single synthetic file): `319.31 ms` (`801.74 MiB/s`)
- `duplicates --live` (`2 x 128 MiB = 256 MiB` synthetic duplicates): `181.78 ms` (`1,408.33 MiB/s`)

### Metric 3 — Peak Memory Usage (Max RSS via `/usr/bin/time -v`)
- Streaming hash `512 MiB` file: `616.28 ms` (`830.79 MiB/s`), **Max RSS = `4,468 KiB` (`4.36 MiB`)** — confirms `O(CHUNK_SIZE)` (`1 MiB` buffer) constant memory independent of file size.
- Scanning `5,000` files (no hash): `76.61 ms`, **Max RSS = `14,144 KiB` (`13.81 MiB`)**.

### Metric 4 — Indexing Performance (`write_durable` + JSON Load)
- **100 entries:** `scan+write_durable = 7.55 ms`, `list load = 3.07 ms`, index size = `111,772 B` (`109.2 KiB`)
- **1,000 entries:** `scan+write_durable = 27.21 ms`, `list load = 20.30 ms`, index size = `1,114,307 B` (`1,088.2 KiB`)
- **5,000 entries:** `scan+write_durable = 89.16 ms`, `list load = 78.85 ms`, index size = `5,580,567 B` (`5,449.8 KiB`)

### Metric 5 — Large-File Handling (Sparse `2 GiB` GGUF `inspect`)
- `inspect --json` (`2 GiB` sparse GGUF): `3.34 ms`, **Max RSS = `3,556 KiB` (`3.47 MiB`)**
- Verified header-only bounded read (`1,120 B` parsed vs `2,147,483,648 B` file size).

### Metric 6 — Sequential vs. Concurrent Hashing (`16 x 32 MiB = 512 MiB`)
- `--concurrency 1`: `640.76 ms` (`799.05 MiB/s`, `1.00x` vs `c=1`)
- `--concurrency 4`: `279.55 ms` (`1,831.53 MiB/s`, `2.29x` vs `c=1`)
- `--concurrency auto (0)`: `225.60 ms` (`2,269.50 MiB/s`, `2.84x` vs `c=1`)

### Metric 7 — Binary Size (`modelvault.main`)
- `--dev`: `5,756,368 bytes` (`5.49 MiB`)
- `--release`: `1,948,040 bytes` (`1.86 MiB`)
- `--release --opt 3`: `1,948,040 bytes` (`1.86 MiB`)
- `--release --opt 3 (stripped)`: `1,948,040 bytes` (`1.86 MiB`)

### Metric 8 — Startup Time (`20` runs each)
- `modelvault --version`: `min=1.38 ms`, `median=1.75 ms`, `IQR=0.27 ms`, `max=2.22 ms`
- `modelvault list --json` (`10` entries): `min=1.56 ms`, `median=1.90 ms`, `IQR=0.34 ms`, `max=2.45 ms`

---

## 5. Methodological Limitations

1. **In-memory `tmpfs` backing:** End-to-end fixtures ran on `tmpfs` (`/tmp`) in WSL2; physical NVMe/SATA/HDD storage will exhibit higher cold-scan seek latency and real `fsync` overhead in `write_durable`.
2. **No root `drop_caches`:** Without root privileges, cold vs. warm scan comparisons reflect first-pass vs. immediate repeat execution on `tmpfs` rather than a cold kernel page-cache flush.
3. **Sparse 2 GiB GGUF fixture:** Metric 5 validates header-only GGUF parsing latency and RSS without reading 2 GiB of weight bytes (full streaming read throughput is measured separately in Metrics 2, 3, and 6).

---

## 6. External QA Remediation Pass (`origin/agent/qa` @ `246c801`)

All findings from `origin/agent/qa:docs/QA-REPORT.md` (`QA-001`–`QA-028`) and `docs/ARCHITECTURE.md` §7 pre-`v0.2.0` protocol clarifications were addressed on `agent/dev` without modifying `agent/qa` or `main`:

- **Critical (`QA-023`):** `src/discover.blood` now scans both `<root>/manifests` and `<root>/manifests-v2` (Ollama `0.40.17+`), sharing a single `referenced_blobs` `SecureMap`.
- **High (`QA-001`–`QA-004`, `QA-006`, `QA-024`):**
  - `QA-001`: `src/index.blood` exposes `acquire_index_lock`/`release_index_lock` via `std.sys.Fs.lock_path`; `save_index` and `cleanup_stale_temp_files` support `acquire_lock: bool = true`; `run_scan` holds `<index>.lock` across `try_load_index`, stale cleanup, discovery, hashing, non-overlapping `--path` merge, and `save_index(index_path, vault_idx, false)`.
  - `QA-002`: `dedup.find_duplicates` and `run_scan` verify `HashDigest.{size_bytes, modified_ns, changed_ns, identity}` matches the discovery entry (`file_changed_mid_scan` on mismatch).
  - `QA-003`: `FaultFs` intercepts the remaining `std.sys.Fs` methods (`stat_fd`, `size`, `exists`, `exists_os`, `read_link`, `resolve`, `make_dir_all`, `create_dir_mode`, `create_dir_mode_os`, `remove_tree`, `lock`, `write_at`, `truncate`, `link_os`, `symlink`, `mmap_ro_os`, `mmap_ro_fd`, `copy_file_with`, `close`), tracks `fd -> path` via `fd.borrow().raw_fd()`, injects non-`MutateOnRead` read faults before underlying reads, clamps `MutateOnRead` to `max_bytes`/`len`, supports `MutateOnRead` in `read_text`, and uses `continue` on `after_calls > 0`.
  - `QA-004`: `StorageInfo.Host` passes `--` before the target in `df -Pk`, normalizes paths in `find_existing_ancestor` (up to `256` steps, no `"."` fallback on missing absolute paths), splits on spaces/tabs, anchors columns from `Capacity%` (`parse_df_pk_line`), and uses `std.u64.checked_mul(1024)`.
  - `QA-006` & `QA-027`: `add_consolidated_entry` consolidates same-engine and cross-engine symlinks, `walk_tree` canonicalizes symlinked directories, `merge`/`promote_regular_over_symlink` prefers regular backing files over earlier symlinks, and `dedup.find_duplicates` restricts `HardLinkedGroup` to non-symlink entries sharing `(dev, ino)` with `max_nlink >= 2`.
  - `QA-024`: `DedupReport`, `DuplicatesResult`, and `StorageResult` expose `recoverable_bytes_mode: "logical_upper_bound"` (and human formatters note it) because pure-Blood zero-FFI `v0.1.0` does not query APFS/FIEMAP CoW clone extent sharing.
- **Medium (`QA-005`, `QA-007`–`QA-015`, `QA-025`):** Removed `by_symlink_inode` collapse on regular entries (`QA-005`); parsed `<arch>.attention.{key_length,value_length}` into `GgufSummary` for exact Qwen3 KV cache calculation (`QA-025`); fixed independent `verify` failure counters, `--all` + target rejection, unhashed-entry skip, direct GGUF magic probe (`QA-007`); normalized `blake3:<64-hex>` case-insensitively and verified all matching duplicates (`QA-008`); enforced `schema_version` + regular-file check in `load_config_or_default` and narrowed `is_lock_unsupported` to `ENOTSUP`/`ENOSYS` (`QA-009`); rejected empty `--config`, `--index`, `--path`, engine overrides, `inspect`, and `verify` targets (`QA-010`); fixed `walk_tree` `max_entries` outer-loop exit + `readdir`->`stat` dir-to-symlink race (`QA-011`); switched untrusted-key maps in `dedup`, `discover`, and `ops` to `std.SecureMap` (`QA-012`); capped `general.alignment <= 1_048_576`, `MAX_TENSOR_TABLE_BYTES = 128 MiB`, checked `MAX_METADATA_BYTES` after every KV entry, and rejected overlapping/oversized tensor ranges (`QA-013`); guarded zero dimensions and saturated before division in `estimate_memory_with_weights` (`QA-014`); raised `pending_arch` cap to `1024` and broke early on `got > len - total_read` in `hash.blood` (`QA-015`).
- **Low/Info (`QA-016`–`QA-022`, `QA-026`, `QA-028`) & `v0.2.0` Architecture:** Handled `doctor --path <file>` (`QA-016`), deduplicated `RootRecord.files_found` (`QA-017`), added `"pre-alpha"`/`"unaudited"` wording in `doctor` and merged discovery diagnostics in `duplicates --live` (`QA-018`), scoped `matches_ignore` with iterative `*` globbing (`QA-019`), confined HF `extract_hf_blob_sha256` to `<repo>/blobs/` (`QA-020`), used saturating arithmetic + deterministic `hard_linked_groups` tie-break + `normalize_hex_64` (`QA-021`), fixed `bench_gguf_parse_header` bytes-per-iter and doc alignment (`QA-022`), deduplicated `storage` `disks[]` by `st.dev` (`QA-026`), deduplicated `run_scan` hashing by `FileIdKey` (`QA-028`), and updated all 6 `v0.2.0` `share`/`move` protocol steps in `docs/ARCHITECTURE.md` §7.

### Re-Verification Results (QA Remediation Pass)
- `blood check` -> PASS (`ok: check`)
- `blood lint` -> PASS (exit `0`; `0` errors, `0` warnings, `7` pre-existing expected `advice` items)
- `blood test` -> PASS (`36 passed, 0 failed, 0 skipped, 0 refused`, including 5 new QA regression test suites)
- `blood test --engine vm -k "(VM)"` -> PASS (`3 passed`, `cases=8` each)
- `blood build modelvault.main --release --opt 3 -o target/modelvault` -> PASS (`2,070,920` bytes / `1.98 MiB`, `--version` -> `0.1.0`)
- `blood bench -k bench_gguf_parse_header` -> PASS (`median=18,839 ns/iter`, `p95=21,119 ns/iter`, `523.2 MB/s` header/table, `2.1 MiB` peak RSS)
- `(cd phase0 && blood check && blood lint && blood test)` -> PASS (`ok: check`, `ok: 0 lint findings`, `19 passed, 0 failed`)

---

## 7. QA Re-Verification Sign-Off & `QA-029` / Minor Nit Closure (`origin/agent/qa` @ `540e24a`)

Independent QA re-verification (`origin/agent/qa` @ `540e24a`) recorded **PASS — Approve `v0.1.0` Read-Only Release** (conditional on one real-Ollama `0.40.17` macOS Sequoia smoke check for `QA-023`): **27/28** findings verified fixed, `QA-024` mitigated via `recoverable_bytes_mode: "logical_upper_bound"`, and all **6** `docs/ARCHITECTURE.md` §7 pre-`v0.2.0` protocol clarifications verified resolved.

Follow-up closure of the remaining non-blocking items from `540e24a`:
- **`QA-029` (`src/fs.blood`, `tests/hash_dedup_tests.blood`):** Added `check_mutate_fault` so `FaultFs.apply_mutate_if_any` matches strictly `.MutateOnRead` rules without double-decrementing `after_calls` on non-mutate `FaultOp.Read` rules or double-counting `call_count`/`intercepted_ops`. Added a regression test proving `after_calls: 1` passes the first `read_some_max` (counting 1 op) and fails `Io` on the second.
- **Nit 1 (`docs/ARCHITECTURE.md`):** Updated Ollama table description to `manifests/** and manifests-v2/**`.
- **Nit 2 (`src/ops.blood`):** Validated `blake3:<64-hex>` syntax in `run_inspect` and `run_verify` before calling `load_index`, ensuring malformed `blake3:` targets return `InvalidConfig` even when no index exists yet.
- **Nit 3 (`src/gguf.blood`):** Checked `r.pos - meta_end > MAX_TENSOR_TABLE_BYTES` after each tensor entry (as well as loop top) to prevent final-entry overshoot.
- **Verification (`QA-029` + nits):** `blood check` (`ok: check`), `blood lint` (`0` errors, `0` warnings, `7` pre-existing `advice`), `blood test` (`36 passed, 0 failed`), `blood test --engine vm -k "(VM)"` (`3 passed`, `cases=8` each), `blood build modelvault.main --release --opt 3 -o target/modelvault` (`ok: built`).
- **Remaining External Item:** One macOS Sequoia smoke check of `agent/dev` against real Ollama `0.40.17` (`QA-023`). Mutating `v0.2.0` (`share`/`move`) remains gated on user approval / macOS check confirmation.
