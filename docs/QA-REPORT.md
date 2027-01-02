# ModelVault `v0.1.0` Independent QA, Security, Performance & Blood Suitability Report (`docs/QA-REPORT.md`)

**Prepared By:** Independent QA, Security & Performance Review Team  
**Target Repository:** `/workspace/modelvault` (`LegioN2004/ModelVault`)  
**Reviewed Branch & Commit Hash:** `agent/dev` @ `bd89c664f6c30061a8277204c1bcdd58df9be064` (`bd89c66`, §1–§7) → **Re-Verified:** `52566df` (§8) → **Follow-Up Audit:** `1b372489acdc8c2926dd3d3be2a9aeaa532e1232` (`1b37248`, §9) → **Re-Verification:** `63a14b229b7a958eb2a4eab0318b0b188dca0ba9` (`63a14b2`, §10) → **v0.1.x Remediation Audit:** `b910a033b7399028e1130514f8392035c01b794f` (`b910a03`, §11; **Verdict: PASS — Linux v0.1.x Remediation Verified, Conditional on External QA-023 macOS/Ollama Gate; Non-Blocking QA-034 Medium Logged**)  
**QA Branch:** `agent/qa` (isolated worktree `/workspace/modelvault-qa`; `agent/dev` and `main` untouched)  
**Pinned Blood Toolchain:** `blood 0.0.25 (store vintage #e480e909)`  
**Host / Verification Environment:**
- **Linux (`agent/qa`):** Linux `5.15.167.4-microsoft-standard-WSL2` `x86_64`, AMD Ryzen 5 3500U (8 logical cores), `clang 21.1.8`, `tmpfs` (`/tmp` `dev=108`, `/dev/shm` `dev=105`), `ext4` (`/workspace` `dev=2080`)
- **macOS (supplied external integration run):** macOS Sequoia (`arm64`, APFS) with real Hugging Face GGUF models (`646,971,264` B) and real Ollama `0.40.17` in an isolated temp dir (`/tmp/modelvault-macos-test.TerhPG`)
**Date:** 2026-12-28 (updated 2026-12-29 with §11 `v0.1.x` remediation & performance audit on `agent/dev` @ `b910a03`)

---

## 1. Executive Summary & Release Verdict

### Overall Verdict: **Read-Only Core Verified Safe Against Data Loss; Hold `v0.1.0` Sign-Off / `v0.2.0` Expansion Until Critical, High & Medium Findings Are Addressed**

1. **Read-Only `v0.1.0` Boundary (PASS):** Full static audit of `src/*.blood` and empirical snapshot verification (`SHA-256`, `st_ino`, `st_size`, `st_mtime_ns`, link count) across all 7 CLI commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) confirm **zero code paths delete, unlink, rename, or modify user model files**. All writes/unlinks in `src/` are strictly scoped to `index.json`, `index.json.lock`, and ModelVault's sibling temp files. Mutating `share` and `move` commands are verified absent from `src/cli.blood` and `src/ops.blood`.
2. **Pre-Alpha & Unaudited Crypto Disclaimers (PASS with minor CLI wording gap):** `README.md`, `AGENTS.md`, `docs/DECISIONS.md`, and `docs/HANDOFF.md` clearly state Blood `0.0.25` pre-alpha status and that `std.hash.Blake3`/`std.crypto.Sha256` are unaudited integrity-only digests (`QA-018` notes `doctor`'s `runtime_capabilities` message omits `"pre-alpha"` / `"unaudited"`).
3. **Synthetic Isolation (PASS):** All 31 existing tests (`tests/*.blood`), 19 Phase 0 tests (`phase0/tests/phase0_tests.blood`), 13 new independent QA tests (`tests/qa_fs_concurrency_tests.blood`, `tests/qa_gguf_cli_tests.blood`), and `scripts/bench.sh` run strictly in `TempDir`, `MemFs`, `SimFs`, `Env.Test`/`Env.Empty`, or `mktemp -d`, never touching real `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, or external repositories.
4. **Toolchain & Performance Claims (PASS):** All `blood check`, `blood lint`, `blood test`, `blood test --engine vm`, `blood bench`, and `./scripts/bench.sh` results in `docs/PROGRESS.md` and `docs/HANDOFF.md` reproduced cleanly on `blood 0.0.25` (`store vintage #e480e909`).
5. **Actionable Defects Discovered:** Combined Linux audit/probes and real macOS Sequoia (`arm64`, APFS) testing identified **1 Critical**, **6 High**, **11 Medium**, and **10 Low/Info** findings (`QA-001`–`QA-028`, plus **6 pre-implementation protocol flaws** in the deferred `v0.2.0` `share`/`move` architecture in `docs/ARCHITECTURE.md` §7). The highest-impact issues are:
   - **Critical (`QA-023`):** Real Ollama `0.40.17` writes manifests to `manifests-v2/`, which ModelVault ignores completely (`files_found: 0`, flagging live model blobs as `unreferenced_ollama_blob`).
   - **High (`QA-001`–`QA-004`, `QA-006` escalated, `QA-024`):** Unlocked `cleanup_stale_temp_files` race in `run_scan`, walk-to-hash TOCTOU mismatch in `dedup`/`scan`, `FaultFs` bypassing 14 `std.sys.Fs` ops, `StorageInfo.Host` `df -Pk` flag-injection/parsing flaws, same-engine & directory symlinks misclassified as `HardLinkedGroup` (`+100.56 MiB` inflation on macOS), and APFS CoW clones (`cp -c`) / reflinks misclassified as recoverable duplicates.
   - **Medium (`QA-025`):** Qwen3 KV cache underestimated 2× because `estimate_memory_with_weights` ignores `<arch>.attention.key_length` and `<arch>.attention.value_length`.

---

## 2. Independent Verification & Benchmark Evidence

### 2.1 Canonical Check, Lint, Build & Test Gates (on `agent/qa` with 13 New QA Tests)

| Check | Command | Outcome | Evidence Summary |
|---|---|---|---|
| Compiler Pin | `blood --version` | **PASS** | `blood 0.0.25 (store vintage #e480e909)` |
| Phase 0 Suite | `(cd phase0 && blood check && blood lint && blood test)` | **PASS** | `ok: check` \| `ok: 0 lint findings` \| `picked=19 executed=16 passed=19 failed=0 cached=3` (plus `19/19` fresh on initial run) |
| Workspace Bind | `blood load .` | **PASS** | `ok: load` |
| Root Type/Effect | `blood check` | **PASS** | `ok: check` |
| Root Lexicon Lint | `blood lint` | **PASS** | Exit `0`; `0` errors/warnings; `7` pre-existing `src/*.blood` advice items (`6` `lex_stutter_type`, `1` `large_copy_struct`); `0` findings in `tests/qa_*.blood` |
| Full Test Suite | `blood test` | **PASS** | `picked=44 executed=35 passed=44 failed=0 cached=9` (`31` dev tests + `13` new independent QA tests) |
| VM Property Suite | `blood test --engine vm -k "(VM)"` | **PASS** | `picked=3 executed=3 passed=3 failed=0` (8 `Tape` cases each) |
| Release Binary | `blood build modelvault.main --release --opt 3 -o target/modelvault` | **PASS** | `1,952,136` bytes (`1.86 MiB`); `./target/modelvault --version` -> `0.1.0` |

### 2.2 Benchmark Reproduction (`blood bench` & `./scripts/bench.sh` vs `docs/PROGRESS.md`)

Executed sequentially on an idle workspace (`tmpfs` `/tmp`, `2.0 GiB` free; `AMD Ryzen 5 3500U`, `clang 21.1.8`):

- **`blood bench` (`-O3`, 6 kernels):**
  - `bench_blake3_1mb`: `565,418 ns/iter` (`1,854.5 MB/s`, `2.9 MiB` RSS) vs `docs/PROGRESS.md` `587,385 ns/iter` (`1,785.2 MB/s`) — **Verified**
  - `bench_gguf_parse_header`: `16,180 ns/iter` (`1,147.1 MB/s`, `2.2 MiB` RSS) vs `16,827 ns/iter` (`1,103.0 MB/s`) — **Verified** *(Note `QA-022`: throughput uses total ~18.5 KiB buffer including trailing tensor pad)*
  - `bench_index_json_100`: `1,056,921 ns/iter` (`206.1 MB/s`, `2.8 MiB` RSS) vs `1,120,181 ns/iter` (`194.5 MB/s`) — **Verified**
  - `bench_index_json_1000`: `11,072,943 ns/iter` (`196.8 MB/s`, `10.9 MiB` RSS) vs `10,771,771 ns/iter` (`202.3 MB/s`) — **Verified**
  - `bench_sha256_1mb`: `624,395 ns/iter` (`1,679.3 MB/s`, `2.9 MiB` RSS) vs `633,961 ns/iter` (`1,654.0 MB/s`) — **Verified**
  - `bench_xxh64_1mb`: `85,501 ns/iter` (`12,264.0 MB/s`, `3.0 MiB` RSS) vs `85,873 ns/iter` (`12,210.8 MB/s`) — **Verified**
- **`./scripts/bench.sh` (8 Metrics, isolated `mktemp -d`):**
  - **Metric 1 (Scan):** `1,000` files `21.03 ms` cold / `20.81 ms` warm (`47.5k`–`48.1k files/s`); `5,000` files `81.72 ms` cold / `74.87 ms` warm (`61.2k`–`66.8k files/s`, Max RSS `12,228 KiB` / `11.94 MiB`) — **Verified**
  - **Metric 2 (256 MiB Hash):** `scan --hash` `333.05 ms` (`768.66 MiB/s`); `duplicates --live` `180.64 ms` (`1,417.15 MiB/s`) — **Verified**
  - **Metric 3 (Peak RSS):** `512 MiB` streaming hash `653.35 ms` (`783.66 MiB/s`), Max RSS = `4,472 KiB` (`4.37 MiB`) — **Verified constant `O(CHUNK_SIZE)` memory**
  - **Metric 4 (Index):** `100` (`7.80 ms` write / `3.70 ms` load), `1,000` (`24.18 ms` / `20.11 ms`), `5,000` (`102.40 ms` / `76.81 ms`, `5,583,710 B`) — **Verified**
  - **Metric 5 (Sparse 2 GiB GGUF):** `inspect --json` `4.51 ms`, Max RSS = `3,548 KiB` (`3.46 MiB`), `1,120 B` header parsed — **Verified**
  - **Metric 6 (Concurrency 16x32 MiB = 512 MiB):** `c=1` `655.76 ms` (`780.78 MiB/s`), `c=4` `263.59 ms` (`1,942.44 MiB/s`, `2.49x`), `auto` `222.55 ms` (`2,300.59 MiB/s`, `2.95x`) — **Verified**
  - **Metric 7 (Binary Size):** `--dev` `5,756,928 B` (`5.49 MiB`), `--release` / `--release --opt 3` / stripped `1,952,136 B` (`1.86 MiB`) — **Verified**
  - **Metric 8 (Startup):** `--version` median `1.75 ms` (`1.31`–`2.60 ms`); `list --json` median `2.21 ms` (`1.57`–`3.19 ms`) — **Verified**

### 2.3 External macOS Sequoia (`arm64`, APFS) Real-Model Verification (User-Supplied Run)

Executed in an isolated temp directory (`/tmp/modelvault-macos-test.TerhPG`, `2.5G` total, real user dirs untouched) using 3 real Hugging Face GGUF models (`646,971,264` B total, verified against HF LFS SHA-256, `chmod 444`): `SmolLM2-135M-Instruct-Q4_K_M.gguf`, `SmolLM2-135M-Instruct-Q8_0.gguf`, and `Qwen3-0.6B-Q4_K_M.gguf`.

- **Passed:**
  - `26/26` indexed entries matched `/usr/bin/shasum -a 256` (`0` mismatches).
  - Single-byte tamper detection caught by `verify` (`exit 1`).
  - All `3` duplicate groups matched independent SHA-256 groups; renamed copies grouped accurately; identical filenames with different content and `Q4_K_M` vs `Q8_0` stayed separate.
  - All `6` malformed GGUFs rejected cleanly; `.part`/`.incomplete` ignored; broken symlinks and loops warned without hanging; `-of-` shards and `mmproj-*` parsed cleanly.
- **Warm OS Page Cache Throughput (`2.14 GB` logical / `26` entries):**
  - Cold `scan --rebuild --hash --sha256`: `0.55 s` (`15.03 MiB` max RSS)
  - Warm cached `scan`: `0.02 s` (`3.16 MiB` max RSS)
  - BLAKE3-only scan at default width: `0.25 s` (`8.58 GB/s`)
  - Single-file `verify` on `Qwen3-0.6B-Q4_K_M.gguf` (`396.7 MB`): `0.33 s` (vs `0.70 s` `/usr/bin/shasum -a 256`, `0.19 s` `openssl dgst -sha256`)
- **Bugs Surfaced & Cross-Verified on Linux (`agent/qa`):** Recorded as **`QA-023`** (Critical), **`QA-006`** (escalated to High), **`QA-024`** (High), **`QA-025`** (Medium), and **`QA-026`–`QA-028`** (Low/Perf) below. *(Note: `MACOS-TEST-REPORT.md` from that macOS run is not committed on `agent/dev` or `agent/qa`.)*

---

## 3. Summary of Findings (`bd89c66`)

| ID | Severity | Area | Summary | Status |
|---|---|---|---|---|
| `QA-001` | **High** | Index / Concurrency | Unlocked `cleanup_stale_temp_files` in `run_scan` can delete another process's active `write_durable` temp file; concurrent `scan` read-modify-write loses updates | Open (Race audited; lost update reproduced) |
| `QA-002` | **High** | Dedup / TOCTOU | Walk-to-hash metadata mismatch (`HashDigest` vs `ModelEntry`) silently pairs mismatched `size_bytes`/stale `VaultIndex` metadata | Open (Code-audited) |
| `QA-003` | **High** | Fault Injection | `FaultFs` omits 14 `std.sys.Fs` methods (`stat_fd`, `exists`, `with_lock`, `link_os`, etc.), runs read I/O before error injection, violates `max_bytes` on `MutateOnRead`, and skips `match_prefix` on fd ops | Open (Code-audited) |
| `QA-004` | **High** | StorageInfo / CLI | `StorageInfo.Host` (`df -Pk`) lacks `--` (fails on `-h` / `./-h`), mis-parses numeric/space filesystem names, overflows `u64` on `>=16 EiB`, and falls back to `"."` after 32 steps | Open (Reproduced `./-h`) |
| `QA-005` | **Medium** | Discover / Dedup | Cross-adapter `symlink` + `hard link` to same inode hides regular hard-linked file from index, `list`, and `HardLinkedGroup` | Open (Reproduced via CLI) |
| `QA-006` | **High** *(escalated)* | FS / Discover / Dedup | Same-engine symlinks, directory symlinks across roots, and cross-FS symlinks cause double-counting and false `HardLinkedGroup` (`nlink: 1`) reports (`+100.56 MiB` on macOS) | Open (Reproduced via CLI on Linux & macOS) |
| `QA-007` | **Medium** | Ops (`verify`) | `verify` early-return skews `modified`/`hash_mismatch`/`gguf_invalid` counters vs `failures.len()`, skips GGUF magic probe on direct blobs, ignores `--all` + target, and hashes unhashed entries only to discard digest | Open (Reproduced via CLI) |
| `QA-008` | **Medium** | Ops (`inspect`/`verify`) | `blake3:<hex>` lookup ignores corrupted duplicate entries, rejects uppercase hex, and treats `"blake3:"` as a path | Open (Reproduced via CLI) |
| `QA-009` | **Medium** | Index / Config | `load_config_or_default` accepts `{}` missing `schema_version` due to `VaultConfig.schema_version = 1` default; lacks regular-file check; `is_lock_unsupported` swallows `IoKind.Invalid` | Open (Reproduced via Blood probe) |
| `QA-010` | **Medium** | CLI / Ops | Empty `--index ""`, `--config ""`, and `--path ""` silently fall back to `$HOME`/XDG or empty results | Open (Reproduced via CLI) |
| `QA-011` | **Medium** | FS (`walk_tree`) | `WalkOptions.max_entries` does not stop outer loop traversal; `lstat`->`readdir` race pushes symlink inode; `id_key == .None` skips cycle detection | Open (Code-audited) |
| `QA-012` | **Medium** | Security / HashDoS | Unseeded `std.Map`/`std.Set` keyed on untrusted filesystem paths, sizes, and unseeded XXH64 strings in `dedup.blood`, `discover.blood`, `ops.blood` | Open (Code-audited) |
| `QA-013` | **Medium** | GGUF Parser | `general.alignment` uncapped up to `2^63` with `tensor_count == 0`, overlapping tensor offsets unchecked, and `MAX_METADATA_BYTES` unchecked on final KV / tensor table | Open (Reproduced via CLI) |
| `QA-014` | **Medium** | GGUF Estimator | `estimate_memory_with_weights` marks `kv_cache_exact: true` with `0` bytes when `head_count_kv == 0` / `block_count == 0` / `head_dim == 0`, and saturates before division | Open (Reproduced via CLI) |
| `QA-015` | **Medium** | GGUF / Hash | `PendingArchKv` cap (`32`) drops out-of-order arch keys if 32+ matching suffix keys precede `general.architecture`; growing files read to EOF before `FileChangedMidScan` | Open (Code-audited) |
| `QA-016` | **Low** | Ops (`doctor`) | `doctor --path <file>` falsely warns `unreadable root: Not a directory` | Open (Reproduced via CLI) |
| `QA-017` | **Low** | Discover (`Ollama`) | Secondary Ollama manifests sharing a `blobs/sha256-*` silently drop alias metadata and inflate `RootRecord.files_found` | Open (Code-audited) |
| `QA-018` | **Low** | Ops (`doctor`) | `doctor` `runtime_capabilities` omits `"pre-alpha"` / `"unaudited"` wording; `run_duplicates --live` drops discovery diagnostics | Open (Code-audited) |
| `QA-019` | **Low** | Discover (`ignore`) | `matches_ignore` matches un-anchored patterns (e.g. `"tmp"`) against full paths rather than filenames/relative paths, and treats internal `*` literally | Open (Code-audited) |
| `QA-020` | **Low** | Discover (`HF`) | `extract_hf_blob_sha256` trusts any resolved path containing `/blobs/<64-hex>` without checking confinement under `<repo>/blobs/` | Open (Code-audited) |
| `QA-021` | **Low** | Dedup / Model | Checked `+`/`*` overflow risk in `dedup.blood` on multi-EiB sparse files; `hard_linked_groups` tie-break unspecified; uppercase `is_hex_64` cache mismatch | Open (Code-audited) |
| `QA-022` | **Info** | Docs / Bench | Minor doc discrepancies in `ARCHITECTURE.md` §5 (`is_stale_temp_name` globs), `ROADMAP.md` (`BLOOD_CPU=generic`, unchecked gate box), `phase0/`, and `bench.sh` wrapper timing | Open (Docs/Bench audited) |
| `QA-023` | **Critical** | Discover (`Ollama`) | Real Ollama `0.40.17` writes to `manifests-v2/`, missed by `discover_ollama_root` (`files_found: 0`, valid model blobs flagged `unreferenced_ollama_blob`) | Open (Reproduced on macOS & Linux) |
| `QA-024` | **High** | FS / Dedup (`APFS` / CoW) | APFS clones (`cp -c`, `EF_MAY_SHARE_BLOCKS=True`, `clone_id`) / CoW reflinks misclassified as recoverable duplicates (`1.19 GiB` vs `1.09 GiB` actual freeable) | Open (Reproduced on macOS; code-audited) |
| `QA-025` | **Medium** | GGUF Estimator (`Qwen3`) | `estimate_memory_with_weights` ignores `<arch>.attention.key_length` and `value_length`, underestimating Qwen3 KV cache 2× (`2.18 GiB` vs `4.375 GiB` actual) | Open (Reproduced on macOS & Linux) |
| `QA-026` | **Low** | Storage / UX | `run_storage` emits duplicate `disks[]` entries per root path on the same filesystem instead of deduplicating by volume/device | Open (Reproduced on macOS & Linux) |
| `QA-027` | **Low** | Discover / Overlap | Cross-engine overlap retains whichever adapter ran first, letting a symlink win canonical `path`/`engine`/`is_symlink` over the regular backing file | Open (Reproduced on macOS & Linux) |
| `QA-028` | **Low** | Scan / Performance | `run_scan` hashes every entry missing a cached digest without deduplicating shared `(dev, ino)` inodes | Open (Reproduced on macOS & Linux) |

---

## 4. Detailed Findings Log

### `QA-001` — Unlocked `cleanup_stale_temp_files` in `run_scan` Races with Active `save_index` + Concurrent `scan` Lost Updates
- **Reviewed Commit:** `bd89c66`
- **Severity:** High
- **Affected Files & Functions:** `src/ops.blood` (`run_scan`, lines 348–363), `src/index.blood` (`cleanup_stale_temp_files`, lines 295–308; `is_stale_temp_name`, lines 252–266; `save_index`, lines 225–249)
- **Reproduction Steps:**
  1. Process A runs `modelvault scan` and holds `<index>.lock` inside `save_index`, where `Fs.write_durable` creates `.<index_leaf>.blood-tmp-<pid>-<nonce>`.
  2. Concurrently, Process B starts `modelvault scan` (or `scan` fails immediately after on `IndexCorrupt`). At `src/ops.blood:349`, Process B executes `cleanup_stale_temp_files(index_path)` **before** acquiring `<index>.lock` or loading the index.
  3. Separately, run 2 concurrent `modelvault scan --path <rootA>` and 2 concurrent `modelvault scan --path <rootB>` processes targeting the same `--index` (`4` processes total, 30 files per root).
- **Expected Behavior:** Stale temp cleanup must only unlink temp files under `<index>.lock` (and after validating index readability/ownership) so it never deletes an in-flight writer's temp file; concurrent `scan` invocations should not silently overwrite distinct root scans without serialization or locking across read-modify-write.
- **Actual Behavior:** Process B matches `.<index_leaf>.blood-tmp-*` and can unlink Process A's active staged temp file mid-write, causing Process A's `rename_os` to fail `ENOENT`. Additionally, in the 4-process concurrent CLI probe on `--index`, all 4 exited `0` with no leftover `.blood-tmp-*` files, and the final index contained only `30` entries instead of `60` (last writer overwrote prior scan). Note also that `run_scan` deletes stale temp files even when `load_index` subsequently fails `IndexCorrupt` (`ops.blood:349` runs before `ops.blood:354`).
- **Test Evidence:** Code inspection of `src/ops.blood:348-363` & `src/index.blood:252-308`; empirical 4-way concurrent CLI probe (`exit=0`, final `models=30` instead of `60`) and `idx_3c.json` interrupted-index probe (where `scan` deleted `.idx_3c.json.blood-tmp-99999-1` before failing `IndexCorrupt`).
- **Proposed Fix:** Acquire `<index>.lock` inside `cleanup_stale_temp_files` (or run cleanup inside `save_index` while holding the exclusive lock), and serialize `run_scan`'s index read-modify-write under `<index>.lock` when `!options.no_index`.
- **Verification Status:** Open (Lost update & pre-failure cleanup reproduced via CLI; race window verified by code inspection).

---

### `QA-002` — Walk-to-Hash TOCTOU Metadata Mismatch Corrupts Dedup Accounting & `VaultIndex`
- **Reviewed Commit:** `bd89c66`
- **Severity:** High
- **Affected Files & Functions:** `src/dedup.blood` (`find_duplicates`, lines 232–246, 275–282), `src/ops.blood` (`run_scan`, lines 426–437), `src/hash.blood` (`compute_full_hashes_with_buf`, lines 131–225)
- **Reproduction Steps:**
  1. `walk_tree` captures `size_bytes = 1000`, `identity = (dev, ino1)` on `/dir/a.gguf` and `/dir/b.gguf`.
  2. Before `hash_candidates_parallel` opens `/dir/a.gguf`, replace `/dir/a.gguf` with a 2000-byte file matching another 2000-byte file (or `/dir/b.gguf` also replaced with the same 2000-byte file).
  3. `compute_full_hashes_with_buf` sees `pre_stat == post_stat` on the 2000-byte file and returns `HashDigest { size_bytes: 2000, blake3: H_2000, ... }`.
- **Expected Behavior:** `find_duplicates` and `run_scan` compare `HashDigest.{size_bytes, modified_ns, changed_ns, identity}` against the `ModelEntry` metadata from discovery and flag `file_changed_mid_scan` if they differ.
- **Actual Behavior:** `dedup.blood:243` keys `digest_buckets` by `"${d.size_bytes}:${d.blake3}"` (`2000:H_2000`), while lines 278–280 compute `DuplicateGroup.size_bytes` and `recoverable_bytes` from `first_pg.size_bytes` (`1000`). In `ops.blood:430-436`, `run_scan` stores the new `blake3` onto an `entries[e_idx]` that still carries the stale `size_bytes`, `modified_ns`, `changed_ns`, and `identity`.
- **Test Evidence:** Verified by code audit of `src/dedup.blood:232-282` and `src/ops.blood:426-437`.
- **Proposed Fix:** Reject `HashDigest` as `FileChangedMidScan` whenever `d.size_bytes != entry.size_bytes || d.modified_ns != entry.modified_ns || d.changed_ns != entry.changed_ns || d.identity.key() != entry.identity.key()`.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-003` — `FaultFs` Bypasses 14 `std.sys.Fs` Methods and Exhibits Pre-Error Read Execution & Prefix Gaps
- **Reviewed Commit:** `bd89c66`
- **Severity:** High
- **Affected Files & Functions:** `src/fs.blood` (`FaultFs`, lines 355–643; `check_fault`, lines 413–441; `apply_mutate_if_any`, lines 453–469; `read_text`, lines 522–525; `read_some`/`read_some_max`/`read_at`, lines 527–564)
- **Reproduction Steps:**
  1. Inject a `FaultRule` on `FaultOp.Stat` or `FaultOp.Open` with `match_prefix: "/dir/file"` and invoke `compute_full_hashes` or `inspect_gguf_file` (`stat_fd` is called via `..`, bypassing `FaultFs`).
  2. Inject `FaultOp.Read` -> `FaultKind.Io` with `match_prefix: "/dir/file"` on `read_some_max`: `FaultFs` executes `std.sys.Fs.read_some_max` first (mutating `into` and advancing `fd` offset) and never matches `match_prefix` because `apply_mutate_if_any` passes `path = ""`.
  3. Inject `MutateOnRead` with `new_bytes.len() > max_bytes` on `read_some_max` or against `Fs.read_text`: `read_text` ignores `MutateOnRead`, and `read_some_max` returns more bytes than `max_bytes`.
- **Expected Behavior:** All `std.sys.Fs` operations (including `stat_fd`, `exists`, `read_link`, `resolve`, `make_dir_all`, `create_dir`, `with_lock`, `write_at`, `link_os`, `symlink`, `mmap_ro_*`, `copy_file`) respect `FaultFs` rules; non-`MutateOnRead` faults fail *before* performing real I/O; fd-based operations preserve `match_prefix` via tracked `fd -> path`; `after_calls > 0` does not block subsequent rules.
- **Actual Behavior:** 14 `std.sys.Fs` operations delegate straight through `..`; `read_some`/`read_some_max`/`read_at` perform underlying reads before failing; `read_text` ignores `MutateOnRead`; fd ops pass `""` for `path`; `check_fault` `break`s on `after_calls > 0`.
- **Test Evidence:** Code audit of `src/fs.blood:355-643` cross-checked against `std.sys.Fs` callers in `src/hash.blood`, `src/gguf.blood`, `src/index.blood`, `src/discover.blood`.
- **Proposed Fix:** Override the 14 missing `std.sys.Fs` methods in `FaultFs`, track `fd -> path` in `FaultState` across `open`/`open_mode_os`/`close`, check non-`MutateOnRead` errors before underlying reads, support `MutateOnRead` in `read_text` (and clamp/slice to `max_bytes` unless testing oversized short-read guards), and use `continue` when `after_calls > 0`.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-004` — `StorageInfo.Host` (`df -Pk`) Lacks `--`, Mis-parses Numeric Filesystems, Overflows `u64`, and Falls Back to `"."`
- **Reviewed Commit:** `bd89c66`
- **Severity:** High
- **Affected Files & Functions:** `src/fs.blood` (`find_existing_ancestor`, lines 669–684; `StorageInfo.Host.disk_space`, lines 686–726)
- **Reproduction Steps:**
  1. From a temp directory `cd $TMP`, create directory `-h` and run `modelvault --json doctor --path ./-h` and `modelvault --json storage --live --path ./-h`.
  2. (By audit) Mount/path on a filesystem whose `df -Pk` `Filesystem` column ends with a space + numeric token (e.g., `"NAS 1"` or `"1000"`), tab-separated `df`, a `>= 16 EiB` volume (`total_blocks * 1024` overflows checked `u64`), or a missing path > 32 segments deep.
- **Expected Behavior:** `df -Pk -- <target>` treats `-h` as a path, parses `1024-blocks / Used / Available` anchored from `Capacity%` rather than scanning every `u64` token, uses `checked_mul(1024)`, and normalizes paths before ancestor walking without silently falling back to `"."` for deep missing absolute paths.
- **Actual Behavior:** `./-h` normalizes to `"-h"`, `df -Pk -h` treats `-h` as a flag, `doctor` emits `[warn] disk_space: disk space unavailable for '-h'`, and `storage --live --path ./-h` returns `"available": false, "total_bytes": 0`.
- **Test Evidence:** Reproduced empirically with `/workspace/modelvault-qa/target/modelvault`:
  - `modelvault --json doctor --path ./-h` -> `exit=0`, `disk_space: warn ("disk space unavailable for '-h'")`
  - `modelvault --json storage --live --path ./-h` -> `exit=0`, `"available": false, "total_bytes": 0`
- **Proposed Fix:** Pass `"--"` to `df -Pk`, split on `' '` and `'\t'`, locate the `%` capacity column from the right to extract the preceding 3 `u64` columns, use `checked_mul(1024)` (returning `unavailable_disk_space()` on overflow), and normalize `path` in `find_existing_ancestor` with `256` max steps and no `"."` fallback for absolute paths.
- **Verification Status:** Open (Reproduced `./-h` via CLI; overflow & column shift verified by code audit).

---

### `QA-005` — Cross-Adapter Symlink + Hard Link to Same Inode Hides Regular Hard-Linked File
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/discover.blood` (`add_consolidated_entry`, lines 286–352, specifically lines 327–336 and 344–348)
- **Reproduction Steps:**
  1. Create `custom_b/a.gguf` (384 B regular file) and hard-link `custom_b/b.gguf` to `custom_b/a.gguf` (`nlink = 2`).
  2. Create `llamacpp_b/sym_a.gguf` as a symlink pointing to `custom_b/a.gguf`.
  3. Run `modelvault --json scan --path <custom_b> --llamacpp-dir <llamacpp_b> --hash --rebuild`, then `list`, `duplicates`, and `storage`.
- **Expected Behavior:** `sym_a.gguf` consolidates with `a.gguf` (canonical overlap), while distinct regular hard link `b.gguf` remains a separate `ModelEntry` so `duplicates` reports a `HardLinkedGroup` (`[a.gguf/sym_a.gguf, b.gguf]`) and `storage` accounts for hard-link shared savings.
- **Actual Behavior:** Because `LlamaCpp` runs before `Custom`, `sym_a.gguf` registers the target inode in `by_symlink_inode`. When `Custom` discovers `b.gguf` (`is_symlink: false`), `add_consolidated_entry` matches `by_symlink_inode` and collapses `b.gguf` into `sym_a.gguf`. Result: `scanned_roots` reports `LlamaCpp: 1, Custom: 2`, yet `models_found: 1`, `list` omits `b.gguf`, `hard_linked_groups: []`, and `hard_linked_saved_bytes: 0`.
- **Test Evidence:** Reproduced empirically via CLI (`scanned_roots` `1 + 2`, `models_found: 1`, `hard_linked_groups: []`, `hard_linked_saved_bytes: 0`).
- **Proposed Fix:** Remove the `by_symlink_inode` merge in the `!entry.is_symlink` branch (`src/discover.blood:327-336`); only consolidate a regular file with a symlink when its normalized path matches `by_canon`.
- **Verification Status:** Open (Reproduced via CLI).

---

### `QA-006` — Same-Engine, Directory, and Cross-FS Symlinks Cause Double-Counting and False `HardLinkedGroup` (`nlink: 1`)
- **Reviewed Commit:** `bd89c66`
- **Severity:** High *(escalated from Medium following real-model macOS Sequoia reproduction)*
- **Affected Files & Functions:** `src/discover.blood` (`add_consolidated_entry`, lines 286–352, specifically lines 299–317), `src/dedup.blood` (`find_duplicates`, lines 35–41, 106–145), `src/fs.blood` (`walk_tree`, lines 139–146, 257–332)
- **Reproduction Steps:**
  1. *(Linux cross-FS/dir symlink)* Create `shared.gguf` (384 B, `nlink = 1`), two directory symlinks `llamacpp_a/dir_link -> real_dir` and `custom_a/dir_link2 -> real_dir`, and a cross-FS symlink `custom_a/link_to_shm.gguf` (`/tmp`, `dev=108`) -> `/dev/shm/.../target_in_shm.gguf` (`/dev/shm`, `dev=105`, `nlink = 1`).
  2. *(Single-root same-engine symlink — macOS & Linux)* Create `anchor_q4.gguf` (512 B on Linux; `SmolLM2-135M-Instruct-Q4_K_M.gguf` `100.56 MiB` on macOS) and symlink `symlink_q4.gguf -> anchor_q4.gguf` in the same `custom` root, then run `scan --rebuild --path <dir>`, `duplicates`, and `storage`.
- **Expected Behavior:** Symlinked directory aliases and same-engine or cross-FS symlink-to-target aliases do not double-count logical bytes and are not reported as physical hard links (`HardLinkedGroup` must represent regular `nlink >= 2` hard links, not symlinks).
- **Actual Behavior:**
  - Case 1 (Linux): `scan` reports `models_found: 4, total_bytes: 1536` (for 2 physical files = 768 B); `storage` reports `logical_bytes: 1536, unique_physical_bytes: 768, hard_linked_saved_bytes: 768`; `duplicates` reports 2 `hard_linked_groups` both with **`"nlink": 1`**.
  - Case 2 (macOS Sequoia & Linux): `add_consolidated_entry` only consolidates symlinks when `reg.entries[cidx].engine != entry.engine` (`src/discover.blood:302,311`), so same-engine `symlink_q4.gguf` is indexed separately and grouped with `anchor_q4.gguf` in `HardLinkedGroup` (`nlink: 1`). On macOS this inflated `logical_bytes` and `hard_linked_saved_bytes` by **`+100.56 MiB`**; on Linux (512 B synthetic fixture) `logical_bytes: 1024, unique_physical_bytes: 512, hard_linked_saved_bytes: 512, hard_linked_groups: [{identity: {dev: 97, inode_low: 31, nlink: 1}, paths: [anchor_q4.gguf, symlink_q4.gguf]}]`.
- **Test Evidence:** Reproduced empirically via CLI on Linux (`tmpfs` `/tmp` + `/dev/shm` and single-root `same_eng_sym`) and on macOS Sequoia (`arm64`, APFS) with real `SmolLM2-135M-Instruct-Q4_K_M.gguf`.
- **Proposed Fix:** Canonicalize traversed symlinked directories via `Fs.resolve` in `walk_tree`; consolidate same-engine symlinks pointing to an already-discovered target (or track symlink aliases separately from `ModelEntry` logical totals); and restrict `HardLinkedGroup` in `dedup.find_duplicates` to `!entry.is_symlink` entries sharing `(dev, ino)` with `nlink >= 2`.
- **Verification Status:** Open (Reproduced via CLI on both Linux and macOS Sequoia).

---

### `QA-007` — `modelvault verify` Counter Mismatch, Unhashed-Entry Overhead, `--all` Conflict, and Direct Blob GGUF Skip
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/ops.blood` (`verify_single_entry`, lines 986–1147; `run_verify`, lines 1149–1223)
- **Reproduction Steps:**
  1. Index a valid `v.gguf` with `--hash --sha256`, then overwrite it on disk changing size (`448->453`), mtime, magic (`BAD!`), and hashes. Run `modelvault --json verify --all`.
  2. Run `modelvault verify <target> --all` or `modelvault verify ""`.
  3. Index a GGUF file *without* `--hash` (`blake3: .None`, `sha256: .None`, `expected_sha256: .None`) and run `verify`.
  4. Run `modelvault verify /path/to/ollama/blobs/sha256-<hex>` directly (without an index).
- **Expected Behavior:** Summary counters match `failures` counts; `verify <target> --all` and `verify ""` reject invalid argument combinations; unhashed entries report `"unhashed"` or avoid reading GiBs of bytes only to discard the hash; direct `verify` on extensionless GGUF blobs probes GGUF magic.
- **Actual Behavior:** Step 1 exits `1` with `failures` containing **4** items (`modified`, `hash_mismatch` BLAKE3, `hash_mismatch` SHA-256, `gguf_invalid`), yet summary counters report `modified: 0, hash_mismatch: 1, gguf_invalid: 0` because lines 1134–1145 return early on the first failing flag. Step 2 silently ignores `--all` (or treats `""` as no target). Step 3 computes full BLAKE3 (`ops.blood:1069`) and discards it. Step 4 sets `format = ModelFormat.from_path(t)` = `Unknown`, skipping GGUF validation.
- **Test Evidence:** Reproduced Step 1 empirically via CLI (`failures.len() == 4` vs `modified=0, hash_mismatch=1, gguf_invalid=0`); Steps 2–4 verified by code audit of `src/ops.blood:986-1223`.
- **Proposed Fix:** Increment each active failure counter (`modified`, `hash_mismatch`, `gguf_invalid`) independently; reject `target.is_some() && options.all` and empty `target`; probe GGUF magic for direct extensionless files; skip/report unhashed entries when no expected digest exists.
- **Verification Status:** Open (Counter mismatch reproduced via CLI; remaining parts verified by code audit).

---

### `QA-008` — `blake3:<hex>` Lookup Ignores Corrupted Duplicates, Rejects Uppercase Hex, and Misroutes `"blake3:"`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/ops.blood` (`extract_blake3_target_hex`, lines 282–292; `resolve_entry_from_index`, lines 294–312; `run_inspect`, lines 732–748; `run_verify`, lines 1158–1170)
- **Reproduction Steps:**
  1. Scan two duplicate files `dup1.gguf` and `dup2.gguf` sharing `<hex>` with `--hash`. Corrupt `dup2.gguf` on disk and run `modelvault --json verify blake3:<hex>`.
  2. Run `modelvault inspect blake3:<UPPERCASE_HEX>` or `modelvault inspect blake3:`.
- **Expected Behavior:** `verify blake3:<hex>` verifies *all* indexed entries with that BLAKE3 digest; hex comparison is case-insensitive; `"blake3:"` or malformed `blake3:<non-hex>` fails with `InvalidConfig` rather than falling back to `std.path.normalize("blake3:")`.
- **Actual Behavior:** `verify blake3:<hex>` returns `exit=0`, `checked: 1, ok: 1, failures: []` (ignoring corrupted `dup2.gguf`); `inspect blake3:<UPPERCASE>` fails `NotFound`; `inspect blake3:` falls through to path lookup and fails `not found: 'blake3:'`.
- **Test Evidence:** Reproduced all 3 cases empirically via CLI.
- **Proposed Fix:** Parse/validate `blake3:<64-hex>` case-insensitively in `extract_blake3_target_hex` (failing `InvalidConfig` if prefix `blake3:` has invalid hex), and verify all matching entries in `run_verify`.
- **Verification Status:** Open (Reproduced via CLI).

---

### `QA-009` — `load_config_or_default` Silently Accepts `{}` Missing `schema_version` & Non-Regular Files; `is_lock_unsupported` Swallows `IoKind.Invalid`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/index.blood` (`load_config_or_default`, lines 68–103; `is_lock_unsupported`, lines 190–196), `src/model.blood` (`VaultConfig`, line 444)
- **Reproduction Steps:**
  1. Write `"{}"` (or `{"custom_dirs": ["/a"]}`) to `config.json` and call `modelvault.index.load_config_or_default`.
  2. Pass a directory as `--config <dir>`, or observe `Fs.with_lock` returning `IoKind.Invalid` on a real host filesystem.
- **Expected Behavior:** `load_config_or_default` requires `"schema_version"` in JSON (matching `load_index`) and verifies `st.kind is .File` -> `InvalidConfig`; `is_lock_unsupported` only falls back on `ENOTSUP`/`ENOSYS` (not `Invalid`).
- **Actual Behavior:** `VaultConfig { schema_version: u32 = 1, ... }` supplies default `1` when `"schema_version"` is omitted, so `{}` returns `Ok(...)` instead of `InvalidConfig`; directory `--config` returns `Io (IsDir)`; `IoKind.Invalid` silently disables advisory locking.
- **Test Evidence:** Confirmed via standalone Blood probe (`load_config_or_default` returned `Ok` on `{}`); locking check verified by code audit of `src/index.blood:190-196`.
- **Proposed Fix:** Add `stat_follow_os` `.File` check and `std.json.Cursor.new(bytes).field("schema_version")` check in `load_config_or_default` (matching `load_index`); remove `IoKind.Invalid` from `is_lock_unsupported` (or check why `MemFs`/`SimFs` return `Invalid`).
- **Verification Status:** Open (Missing `schema_version` reproduced via Blood probe; `Invalid` fallback verified by code audit).

---

### `QA-010` — Empty `--index ""`, `--config ""`, and `--path ""` Silently Fall Back or Exit `0`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/index.blood` (`resolve_index_path`, lines 27–32; `resolve_config_path`, lines 48–53), `src/ops.blood` (`build_discovery_options`, lines 236–254), `src/discover.blood` (`resolve_roots`, lines 441–446)
- **Reproduction Steps:** Run `modelvault scan --index "" --path <dir>`, `modelvault list --config ""`, or `modelvault scan --path ""`.
- **Expected Behavior:** Explicit empty CLI string arguments fail with exit `1` (`InvalidConfig`) or `2` (`Usage`).
- **Actual Behavior:** `--index ""` and `--config ""` silently fall back to env/`$HOME` paths (risking reading/writing `$HOME/.local/state/modelvault/index.json` when isolation was intended via `--index`); `--path ""` suppresses env defaults and exits `0` scanning 0 roots.
- **Test Evidence:** Reproduced empirically via CLI (`scan --path ""` -> `exit=0`, `scanned 0 root(s)`; `list --config ""` -> `exit=0`).
- **Proposed Fix:** Validate `!p.is_empty()` for explicit `--index`, `--config`, and `--path` values in `src/ops.blood` before falling back.
- **Verification Status:** Open (Reproduced via CLI).

---

### `QA-011` — `walk_tree` `max_entries` Does Not Stop Outer Loop; `readdir`->`stat` Race & `id_key == .None` Edge Cases
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/fs.blood` (`walk_tree`, lines 103–138, 179–188, 231–335; `classify_io_diagnostic`, line 64)
- **Reproduction Steps:** Call `walk_tree` with `WalkOptions { max_entries: 10, .. }` on a deep tree with thousands of subdirectories, or `max_entries: 0` on a single file; or replace a dir returned by `list_lossless` with a symlink before `Fs.stat(child_path)`.
- **Expected Behavior:** `walk_tree` terminates both loops once `max_entries` is reached, respects `max_entries == 0` for single-file roots, and handles directory-to-symlink replacement cleanly without pushing the symlink's own inode into `ancestor_ids`.
- **Actual Behavior:** `max_entries` only `continue`s the inner listing loop while continuing to push subdirectories onto `stack` and `list_lossless` the remaining tree; `max_entries == 0` is ignored on `.File`/`.Symlink` roots; a dir->symlink race pushes the symlink inode (`lstat`) into `ancestor_ids`; if `FileIdKey.from_stat` returns `.None`, cycle detection is bypassed (`O(2^max_depth)` fanout).
- **Test Evidence:** Verified by code audit of `src/fs.blood:103-335`.
- **Proposed Fix:** Enforce `max_entries` on root file/symlink paths and `break` out of the outer `while !stack.is_empty()` loop once `max_entries_warned` is set; verify `cst.kind is .Dir` before pushing dir frames (redirecting `.Symlink` to `stat_follow_os`).
- **Verification Status:** Open (Verified by code audit).

---

### `QA-012` — Unseeded `std.Map` / `std.Set` Used on Untrusted Filesystem Keys (HashDoS Risk)
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/dedup.blood` (`find_duplicates`, lines 94–95, 148, 173, 264), `src/discover.blood` (`EntryRegistry`, lines 270–275; `discover_ollama_root`, line 518), `src/ops.blood` (`run_scan`, line 346)
- **Reproduction Steps:** Scan directories containing thousands of adversarial filenames/paths crafted to collide in Blood's deterministic unseeded `std.Map`/`std.Set`.
- **Expected Behavior:** Collections keyed on untrusted filesystem paths, file sizes, or unseeded XXH64 strings use `std.SecureMap` (consistent with `SKILL.md` line 125 and `src/gguf.blood`'s HashDoS avoidance).
- **Actual Behavior:** `dedup.blood`, `discover.blood`, and `ops.blood` use unseeded `Map<str, ...>`, `Map<u64, ...>`, and `Set<str>`.
- **Test Evidence:** Verified by code audit against `.agents/skills/blood/SKILL.md:125` and `docs/ARCHITECTURE.md` §4.2.
- **Proposed Fix:** Use `std.SecureMap` (with `std.sys.Random` provided in `src/main.blood` / tests) for untrusted-key lookup tables in `dedup`, `discover`, and `ops`.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-013` — Uncapped `general.alignment` (up to `2^63`), Unchecked Overlapping Tensors, and `MAX_METADATA_BYTES` Tail Overshoot in GGUF Parser
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/gguf.blood` (`parse_gguf_core`, lines 614, 638–652, 669–692, 717–719, 756–776, 793–812), `estimate_memory` (lines 927–937)
- **Reproduction Steps:**
  1. Inspect a 128-byte GGUF v3 file with `tensor_count = 0` and `general.alignment = 1 << 63` (`9223372036854775808` u64).
  2. Inspect a 192-byte GGUF v3 file with `tensor_count = 4`, each declaring 64 bytes at `offset = 0`, and a 64-byte tensor payload.
- **Expected Behavior:** Reject absurd/oversized `general.alignment` (e.g. `> 1_048_576`) and non-integer/negative `general.alignment` values; reject overlapping tensor ranges (or `total_tensor_bytes > file_size - data_offset`); enforce `MAX_METADATA_BYTES` after every KV read and cap total tensor-table bytes.
- **Actual Behavior:** Case 1 exits `0` reporting `"alignment": 9223372036854775808, "data_offset": 9223372036854775808` (`weights_bytes = 8 EiB`); Case 2 exits `0` reporting `total_tensor_bytes: 256` on a 64-byte payload (`estimated_params` inflated 4x, up to 262,144x).
- **Test Evidence:** Reproduced both cases empirically with `/workspace/modelvault-qa/target/modelvault inspect --json`.
- **Proposed Fix:** Cap `general.alignment <= 1_048_576` (and fail `MalformedGguf` on wrong `vtype` / negative alignment), verify `total_tensor_bytes <= file_size - data_offset` (and optionally reject overlapping `[offset, end)` intervals), check `r.pos <= MAX_METADATA_BYTES` after KV reads, and bound tensor-table bytes.
- **Verification Status:** Open (Alignment & overlap reproduced via CLI; metadata tail overshoot verified by code audit).

---

### `QA-014` — `estimate_memory_with_weights` Reports `kv_cache_exact: true` with `0` Bytes on Zero `head_count_kv`/`block_count`/`head_dim` and Under-Saturates Before Division
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/gguf.blood` (`estimate_memory_with_weights`, lines 957–1000)
- **Reproduction Steps:** Inspect a GGUF file with `llama.block_count = 32`, `llama.embedding_length = 4096`, `llama.attention.head_count = 32`, and `llama.attention.head_count_kv = 0` (or `block_count = 0` / `embedding_length < head_count`); or pass huge `context_length` with heuristic fallback (`(base_kv.saturating_mul(ctx)) / 4096`).
- **Expected Behavior:** Zero `head_count_kv`, `block_count`, or `head_dim` falls back to heuristic estimation (`kv_cache_exact = false`); saturated fallback/overhead products saturate to `u64.MAX` rather than `u64.MAX / 4096` or `u64.MAX / 100`.
- **Actual Behavior:** `inspect --json` exits `0` with `"kv_cache_bytes": 0, "kv_cache_exact": true` when `head_count_kv = 0`.
- **Test Evidence:** Reproduced empirically via CLI `inspect --json` on synthetic GGUF with `llama.attention.head_count_kv = 0`.
- **Proposed Fix:** Require `layers > 0 && n_kv > 0 && head_dim > 0 && assumptions.kv_dtype_bytes > 0` for `kv_cache_exact = true`, and check overflow before dividing in lines 985 and 988.
- **Verification Status:** Open (`head_count_kv = 0` reproduced via CLI; saturation order verified by code audit).

---

### `QA-015` — `PendingArchKv` Cap (`32`) Drops Architecture Keys; Growing Files Read to EOF Before Failing
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/gguf.blood` (`parse_gguf_core`, lines 610, 653–665, 699–705), `src/hash.blood` (`compute_prefilter_xxh64`, lines 90–103; `compute_full_hashes_with_buf`, lines 166–181)
- **Reproduction Steps:**
  1. Place 32+ keys matching `is_arch_param_key` (e.g., `clip.*.context_length`) AND `llama.context_length` *before* `general.architecture = "llama"` in GGUF KV metadata. (Note: keys placed *after* `general.architecture` still resolve.)
  2. Continuously append to a file while `compute_full_hashes_with_buf` streams it.
- **Expected Behavior:** `PendingArchKv` handles realistic pre-`general.architecture` metadata without silently dropping `llama.*` keys; streaming hash fails `FileChangedMidScan` immediately once `total_read > pre_stat.len`.
- **Actual Behavior:** After 32 buffered entries, subsequent `<arch>.*` keys before `general.architecture` are silently ignored (`kv_cache_exact` degrades to heuristic). Growing files read until EOF before failing `total_read != pre_stat.len`.
- **Test Evidence:** Verified by code audit of `src/gguf.blood:653-665` and `src/hash.blood:166-181`.
- **Proposed Fix:** Increase `pending_arch` cap (e.g., `1024`) and break early with `FileChangedMidScan` inside the streaming loop when `total_read > pre_stat.len`.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-016` — `doctor --path <regular file>` Falsely Warns `unreadable root: Not a directory`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/ops.blood` (`run_doctor`, lines 1381–1406)
- **Reproduction Steps:** Run `modelvault --json doctor --path /path/to/model.gguf`.
- **Expected Behavior:** `doctor` handles a regular file passed via `--path` cleanly (`ok`), matching `scan --path <file>`.
- **Actual Behavior:** `doctor` exits `0` with `status: "warn"` and `[warn] root:custom: unreadable root: Not a directory` because `list_lossless` is called unconditionally on `st.kind is .File`.
- **Test Evidence:** Reproduced empirically via CLI (`modelvault --json doctor --path .../dup1.gguf`).
- **Proposed Fix:** Branch on `st.kind is .Dir` vs `.File` before calling `Fs.list_lossless` in `run_doctor`.
- **Verification Status:** Open (Reproduced via CLI).

---

### `QA-017` — `discover_ollama_root` Drops Secondary Manifest Metadata and Inflates `RootRecord.files_found`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`discover_ollama_root`, lines 520–633; `merge_entry`, lines 247–268)
- **Reproduction Steps:** Create two Ollama manifests (`llama3:8b` and `mymodel:custom`) referencing the same `blobs/sha256-<hex>`.
- **Expected Behavior:** Either preserve secondary manifest tag/name aliases or ensure `RootRecord.files_found` matches consolidated distinct entries rather than counting overwritten aliases.
- **Actual Behavior:** `add_consolidated_entry` merges into the first entry (dropping the second `model_name`/`tag_or_revision`) while `found_count += 1` still increments (`files_found == 2` for 1 entry).
- **Test Evidence:** Verified by code audit of `src/discover.blood:247-268, 520-633`.
- **Proposed Fix:** Return whether insertion was new from `add_consolidated_entry` (or record secondary manifest tags).
- **Verification Status:** Open (Verified by code audit).

---

### `QA-018` — `doctor` `runtime_capabilities` Wording Gap & `run_duplicates --live` Drops Discovery Diagnostics
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/ops.blood` (`run_doctor`, lines 1510–1517; `run_duplicates`, lines 649–674)
- **Detail:** `doctor` prints `"modelvault 0.1.0 (Blood 0.0.25), scheduler_width=..., hashes=BLAKE3/SHA256 (integrity-only, non-cryptographic)"` without explicitly including `"pre-alpha"` and `"unaudited"` (listed in `docs/HANDOFF.md` §5 item 3). Separately, `run_duplicates --live` discards `disc.diagnostics` from `discover_models`.
- **Proposed Fix:** Update `runtime_capabilities` wording to `"experimental pre-alpha Blood 0.0.25 ... unaudited BLAKE3/SHA256 (integrity-only, non-cryptographic)"`, and merge `disc.diagnostics` into `run_duplicates`'s `diagnostics` output.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-019` — `matches_ignore` Matches Un-Anchored Patterns Against Full Path and Treats Internal `*` Literally
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`matches_ignore`, lines 100–123)
- **Detail:** Patterns without `/` (such as `"tmp"` or `"*test*"`) call `path.contains(...)` on the full normalized path, unintentionally skipping all models stored under `/tmp/...` or `.../test_models/...`. Patterns with internal `*` (e.g., `"foo*.gguf"`) fall into `else { path.contains(pat) }` literally.
- **Proposed Fix:** Match patterns without `/` against `fname` (or path relative to discovery root) and support basic `*` wildcard matching.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-020` — `extract_hf_blob_sha256` Lacks `<repo_dir>/blobs/` Confinement Check
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`extract_hf_blob_sha256`, lines 750–765; `discover_hf_root`, line 849)
- **Detail:** A symlink under `snapshots/<rev>/` pointing outside the HF repo to `/external/blobs/<64-hex>` receives `expected_sha256` from the external filename. Note: `verify` still verifies actual file bytes against that digest, so there is no security bypass, only misleading `expected_sha256` attribution.
- **Proposed Fix:** Pass `repo_dir` and require `norm_target.starts_with("${blobs_dir}/")`.
- **Verification Status:** Open (Verified by code audit).

---

### `QA-021` — Checked Arithmetic Overflow in `dedup.blood`, Unsorted `hard_linked_groups` Tie-Break, and Uppercase `is_hex_64` Cache Mismatch
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/dedup.blood` (lines 112, 126, 138, 215–220, 280–281, 321–325), `src/model.blood` (`is_hex_64`, lines 557–569)
- **Detail:** `dedup.blood` uses `+`/`*` instead of `.saturating_add`/`.saturating_mul` on byte totals (risking `integer_overflow` traps on multiple sparse multi-EiB files); `hard_linked_groups` lacks a deterministic path/inode tie-breaker; `is_hex_64` accepts uppercase `A-F`, which mismatches lowercase `d.blake3` in `digest_buckets` if a manually edited index contains uppercase hex.
- **Proposed Fix:** Use `.saturating_add`/`.saturating_mul` in `dedup.blood`, add a deterministic tie-breaker for `hard_linked_groups`, and lowercase cached `blake3` (or restrict `is_hex_64` / normalize on load).
- **Verification Status:** Open (Verified by code audit).

---

### `QA-022` — Documentation, Benchmark & Phase 0 Minor Discrepancies
- **Reviewed Commit:** `bd89c66`
- **Severity:** Info
- **Affected Files & Functions:** `docs/ARCHITECTURE.md` (line 201), `docs/ROADMAP.md` (lines 24–25, 61), `docs/REQUIREMENTS.md` (line 86), `docs/BLOOD-RESEARCH.md` (§1–3 Topics 5, 15, 16), `scripts/bench.sh` (lines 239–257), `tests/bench_tests.blood` (lines 207–220, 260–274), `src/gguf.blood` (`batch_size`)
- **Detail:**
  1. `ARCHITECTURE.md` §5 states `find_stale_temp_files` detects `*.tmp`, `*.tmp.*`, `*.tmp-*`, and `tmp-*`, whereas `src/index.blood` intentionally narrows matching to `.<leaf>.blood-tmp-*`, `<leaf>.tmp*`, and `modelvault-tmp-*` (verified by `tests/index_crash_tests.blood`).
  2. `ROADMAP.md` §1 keeps the Final Benchmark & QA Handoff checkbox unchecked and §3 cites `BLOOD_CPU=generic` from `BLOOD-RESEARCH.md` (absent there); `REQUIREMENTS.md` `R4.9` still reads `"Finalized after benchmark suite & final gate pass"`.
  3. `BLOOD-RESEARCH.md` Topic 5 references an uncommitted scratch `statvfs` FFI probe; Topic 15's `probe_memfs_gaps` hardcodes `empty_fs_denied: false` (actual `Fs.Empty` test is in `phase0_tests.blood`); `--dev` `blood run` output omits `T15`/`T17` lines printed by `phase0/src/main.blood`.
  4. `scripts/bench.sh` includes `/usr/bin/time -v` inside the Python timing window when `measure_rss=True`; `bench_gguf_parse_header` passes total ~18.5 KiB buffer length (including trailing tensor pad) to `set_bytes_per_iter`.
  5. `--batch` (`MemoryAssumptions.batch_size`) is validated `> 0` and displayed in output, but unused in `estimate_memory_with_weights`.
- **Verification Status:** Open (Verified by audit).

---

### `QA-023` — Real Ollama `0.40.17` `manifests-v2/` Directory Completely Missed
- **Reviewed Commit:** `bd89c66`
- **Severity:** Critical
- **Affected Files & Functions:** `src/discover.blood` (`discover_ollama_root`, lines 513–656; `parse_ollama_manifest_name_tag`, lines 483–496)
- **Reproduction Steps:**
  1. *(macOS real Ollama `0.40.17`)* Run `ollama create` against an isolated `ollama serve` (`127.0.0.1:18434`); it writes manifests under `<OLLAMA_MODELS>/manifests-v2/ollama.com/library/<name>/<tag>` pointing into `<OLLAMA_MODELS>/blobs/sha256-<hex>`, leaving `<OLLAMA_MODELS>/manifests/` empty.
  2. *(Linux synthetic repro)* Create `<root>/manifests-v2/ollama.com/library/smollm2/135m` referencing `<root>/blobs/sha256-<hex>` (512 B valid GGUF payload) and run `modelvault --json scan --no-index --ollama-dir <root>`.
- **Expected Behavior:** `discover_ollama_root` scans both `<root>/manifests` (legacy) and `<root>/manifests-v2` (Ollama `0.40.17+`), resolving blob entries, preserving model name/tag metadata, and marking referenced blobs as referenced across both trees.
- **Actual Behavior:** `src/discover.blood:513` hardcodes `std.path.join(root, "manifests")` and never inspects `manifests-v2`. Both macOS (real `105.5 MB` Ollama model) and Linux (512 B synthetic fixture) report `files_found: 0`, `models_found: 0`, and emit an `unreferenced_ollama_blob` info diagnostic for the live model blob.
- **Test Evidence:** Reproduced on macOS Sequoia (`ollama 0.40.17`, `105.5 MB` blob missed) and reproduced empirically on Linux via `/tmp/modelvault-qa-repro --json scan --no-index --ollama-dir ...` (`rc=0`, `models_found: 0`, `files_found: 0`, diagnostic `unreferenced_ollama_blob`).
- **Proposed Fix:** Walk both `<root>/manifests` and `<root>/manifests-v2` (if present) inside `discover_ollama_root`, sharing a single `referenced_blobs` set across both trees (and guarding `files_found` against double-counting if both contain identical refs; see `QA-017`). Verify `parse_ollama_manifest_name_tag` yields expected `library/<model>` or `<ns>/<model>` names for `manifests-v2/ollama.com/<ns>/<model>/<tag>` (4 segments; lines 486–490 already slice the trailing 3 segments).
- **Verification Status:** Open (Reproduced on both macOS Sequoia with real Ollama `0.40.17` and Linux).

---

### `QA-024` — APFS Clones (`cp -c`) / CoW Reflinks Misclassified as Recoverable Duplicates
- **Reviewed Commit:** `bd89c66`
- **Severity:** High
- **Affected Files & Functions:** `src/model.blood` (`FileIdentity`), `src/fs.blood` (stat/identity collection), `src/dedup.blood` (`find_duplicates`, lines 106–128)
- **Reproduction Steps:**
  1. On macOS Sequoia (`arm64`, APFS), clone `anchor_q4.gguf` (`100.56 MiB`) with `cp -c anchor_q4.gguf apfs_clone_q4.gguf`.
  2. Confirm via `getattrlist` that `apfs_clone_q4.gguf` has a distinct inode (`83140890` vs `83140886`) while sharing `clone_id=83140886`, `priv_size=0`, and `EF_MAY_SHARE_BLOCKS=True`.
  3. Run `modelvault scan`, `duplicates`, and `storage`.
- **Expected Behavior:** Copy-on-write clones / reflinks (APFS `cp -c`, Btrfs/XFS/bcachefs `cp --reflink=auto`) that share underlying physical blocks are flagged as CoW clones / block-shared (not pure recoverable duplicate bytes), or explicitly labeled as estimated/upper-bound when the platform cannot expose extent-sharing metadata.
- **Actual Behavior:** ModelVault only compares `(st_dev, st_ino)` (`FileIdentity`). Because clones have distinct inodes, `apfs_clone_q4.gguf` is reported as a separate full-size recoverable duplicate (`+100.56 MiB`), overstating `recoverable_duplicate_bytes` (`1.19 GiB` reported vs `1.09 GiB` actual APFS freeable, excluding the missed Ollama copy).
- **Test Evidence:** Verified on macOS Sequoia (`arm64`, APFS) via `getattrlist` (`clone_id=83140886`, `priv_size=0`, `EF_MAY_SHARE_BLOCKS=True`); confirmed statically in `src/model.blood`, `src/fs.blood`, and `src/dedup.blood` (zero clone/extent/block-sharing queries anywhere in `src/`).
- **Proposed Fix:** Extend `FileIdentity` / platform storage helper (optional FFI layer or guarded probe) to detect APFS `ATTR_CMN_EXTENDED_FLAGS` (`EF_MAY_SHARE_BLOCKS`) / `ATTR_FILE_CLONEID` on macOS and `FIEMAP` (`FIEMAP_EXTENT_SHARED`) on Linux, or clearly separate logical duplicate bytes from guaranteed-reclaimable physical bytes (`recoverable_bytes_mode: "logical_upper_bound"` when clone detection is unavailable).
- **Verification Status:** Open (Reproduced on macOS Sequoia APFS; architectural gap confirmed statically on Linux).

---

### `QA-025` — Qwen3 KV Cache Underestimated 2× (`key_length` / `value_length` Ignored)
- **Reviewed Commit:** `bd89c66`
- **Severity:** Medium
- **Affected Files & Functions:** `src/gguf.blood` (`is_arch_param_key`, lines 439–445; `apply_arch_kv`, lines 447–460; `estimate_memory_with_weights`, lines 957–981), `src/model.blood` (`GgufSummary`)
- **Reproduction Steps:**
  1. Inspect real `Qwen3-0.6B-Q4_K_M.gguf` (`unsloth/Qwen3-0.6B-GGUF`) on macOS or a synthetic 512 B GGUF v3 header on Linux containing:
     - `general.architecture = "qwen3"`, `qwen3.block_count = 28`, `qwen3.context_length = 40960`, `qwen3.embedding_length = 1024`, `qwen3.attention.head_count = 16`, `qwen3.attention.head_count_kv = 8`, `qwen3.attention.key_length = 128`, `qwen3.attention.value_length = 128`.
  2. Run `modelvault --json inspect <file> --ctx 40960`.
- **Expected Behavior:** Use explicit `<arch>.attention.key_length` and `<arch>.attention.value_length` when present (falling back individually to `embd / head_count`), computing `(key_dim + value_dim) * layers * n_kv * kv_dtype_bytes * ctx` = `(128 + 128) * 28 * 8 * 2 * 40960` = **`4,697,620,480` B (`4.375 GiB`)**.
- **Actual Behavior:** `is_arch_param_key` and `apply_arch_kv` drop `.attention.key_length` and `.attention.value_length`. `estimate_memory_with_weights` computes `let head_dim = embd / heads` (`1024 / 16 = 64`), returning **`kv_cache_bytes: 2348810240` (`2.1875 GiB`)** with **`kv_cache_exact: true`** — a **2.0× underestimate**.
- **Test Evidence:** Reproduced on macOS Sequoia (`Qwen3-0.6B-Q4_K_M.gguf`: `2.18 GiB` vs `4.375 GiB`) and empirically on Linux with a synthetic GGUF v3 header (`reported: 2348810240`, `expected: 4697620480`, `ratio: 2.0`, `kv_cache_exact: True`).
- **Proposed Fix:** Add `key_length: Option<u64>` and `value_length: Option<u64>` to `GgufSummary`, parse `<arch>.attention.key_length` and `<arch>.attention.value_length` in `src/gguf.blood` (also addressing `QA-014` guards for zero dims and `QA-015` `PendingArchKv` cap), and compute `(k_dim.saturating_add(v_dim)).saturating_mul(layers).saturating_mul(n_kv).saturating_mul(assumptions.kv_dtype_bytes).saturating_mul(assumptions.context_len)`.
- **Verification Status:** Open (Reproduced on both macOS Sequoia and Linux).

---

### `QA-026` — `modelvault storage` Emits Duplicate `disks[]` Entries per Root on the Same Volume
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/ops.blood` (`run_storage`, lines 901–935)
- **Reproduction Steps:** Create two directories `root1/` and `root2/` on the same filesystem (`/tmp`), place one `.gguf` in each, run `scan --rebuild --path root1 --path root2`, then `modelvault --json storage`.
- **Expected Behavior:** Deduplicate disk capacity entries by filesystem volume / device (`st_dev` or resolved mount point), emitting one entry per underlying volume (with associated root paths if desired).
- **Actual Behavior:** `push_unique_str(mut disk_targets, r.path)` only deduplicates identical path strings, so `storage` returns `disks.len() == 2` on Linux (and 7 duplicate entries on macOS) for roots residing on the same filesystem.
- **Test Evidence:** Reproduced on macOS Sequoia and empirically on Linux (`disks count: 2`, paths `[.../root1, .../root2]`).
- **Proposed Fix:** Key `disk_targets` by filesystem `st_dev` (from `stat_follow_os`) or by `df -Pk` mount point once `QA-004` is fixed.
- **Verification Status:** Open (Reproduced on both macOS Sequoia and Linux).

---

### `QA-027` — Cross-Engine Overlap Retains Earlier Adapter's Symlink Path/Engine Over Backing File
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`add_consolidated_entry`, lines 318–326; `merge_entry`, lines 247–268)
- **Reproduction Steps:** Create `custom_real/real_model.gguf` (regular file) and `llamacpp_sym/alias_sym.gguf -> custom_real/real_model.gguf`. Run `scan --rebuild --llamacpp-dir llamacpp_sym --path custom_real` and `list --json`.
- **Expected Behavior:** When consolidating a symlink entry with its regular backing file across adapters, prefer the regular backing file's `path`, `engine`, and `is_symlink: false` (while recording the symlink's engine in `extra_engines` and retaining any manifest metadata like `model_name`/`expected_sha256`).
- **Actual Behavior:** Because `LlamaCpp` executes before `Custom`, `merge_entry` keeps the symlink as the primary entry: `engine: "LlamaCpp"`, `extra_engines: ["Custom"]`, `path: ".../llamacpp_sym/alias_sym.gguf"`, `is_symlink: true`, `resolved_path: ".../custom_real/real_model.gguf"`.
- **Test Evidence:** Reproduced on macOS Sequoia and empirically on Linux via `list --json`.
- **Proposed Fix:** In the `!entry.is_symlink` branch when matching an existing `is_symlink` entry (`src/discover.blood:321-325`), promote the regular file's `path`, `engine`, `is_symlink: false`, and `resolved_path: .None` (demoting the previous primary engine into `extra_engines`).
- **Verification Status:** Open (Reproduced on both macOS Sequoia and Linux).

---

### `QA-028` — Redundant Disk Hashing of Shared Inodes in `run_scan`
- **Reviewed Commit:** `bd89c66`
- **Severity:** Low *(Performance)*
- **Affected Files & Functions:** `src/ops.blood` (`run_scan`, lines 387–425)
- **Reproduction Steps:** Create `hl1.gguf` and hard-link `hl2.gguf` to `hl1.gguf` (`os.link`). Run `modelvault --json scan --rebuild --hash --path <dir>` and inspect stderr.
- **Expected Behavior:** Deduplicate `need_hash_paths` by `FileIdentity` (`FileIdKey`, `(dev, ino)`) so each physical inode is read and hashed once, copying the resulting `blake3`/`sha256` digest to all sibling entries sharing that inode (matching the same-inode stability check).
- **Actual Behavior:** `run_scan` pushes both paths into `need_hash_paths` and prints `modelvault: hashing 2 file(s)...` (redundant I/O and CPU on hard-linked or symlink-aliased large model weights).
- **Test Evidence:** Observed on macOS Sequoia and reproduced empirically on Linux (`models_found: 2`, `hashed_count: 2`, stderr: `modelvault: hashing 2 file(s)...`).
- **Proposed Fix:** Group `need_hash_indices` by `FileIdKey` (only for entries with `.Some(fk)`), hash one representative path per inode, and propagate the digest (checking `size_bytes`/`modified_ns`/`changed_ns`/`identity` match per `QA-002`) to all members of the group.
- **Verification Status:** Open (Reproduced on both macOS Sequoia and Linux).

---

## 5. Pre-Implementation Audit of Deferred `v0.2.0` `share` / `move` Architecture (`docs/ARCHITECTURE.md` §7 & `docs/ROADMAP.md` §2)

`v0.1.0` properly withholds all mutating `share` and `move` operations. Before `v0.2.0` implementation begins, the following **6 architectural protocol flaws** in `docs/ARCHITECTURE.md` §7 must be resolved:

1. **`move` (§7.3) commits `rename_os` *before* the source stability gate:** If `src` changed mid-copy (`FileChangedMidScan`) and `--force` overwrote an existing `final_dst`, unlinking `final_dst` destroys the prior destination; without `--force`, corrupt bytes are temporarily exposed at `final_dst`. Source stability MUST pass *before* `rename_os(tmp_dst, final_dst)`.
2. **`move` (§7.3) same-FS `--force` race & bind-mount `EXDEV`:** Checking `exists(dst)` before `Fs.rename_os(src, dst)` is a TOCTOU race (POSIX `rename` silently clobbers `dst`); same-FS non-overwrite requires `link_os` + `remove_os`. Furthermore, `src.dev == dst_parent.dev` does not preclude `EXDEV` across Linux bind mounts/subvolumes, so `rename_os` must always handle `EXDEV`.
3. **`move` (§7.3) post-sync destination verification:** Re-reading `tmp_dst` after `Fs.sync(dst_fd)` (not merely hashing the in-memory write buffer) is required to confirm written disk bytes match source `BLAKE3`.
4. **`move` (§7.1 / §7.3) multi-shard atomicity:** `*-NNNNN-of-MMMMM.gguf` shards require a two-phase protocol (capacity check for total shard bytes, stage & sync all $N$ destinations, verify all $N$ sources, commit all $N$ renames, then unlink all $N$ sources); a single-file loop strands partial shard groups on `ENOSPC`/`EIO`.
5. **Symlink & `nlink > 1` semantics (`share` & `move`):** Neither §7.2 nor §7.3 specifies behavior when `<src>`/`<dup>` is a symlink (e.g. HF `snapshots/<rev>/... -> ../../blobs/...`), nor `EMLINK`/`fs.protected_hardlinks`, nor moving an `nlink > 1` hard-linked file across filesystems (which unlinks one path and duplicates storage unless warned/handled).
6. **`share` (§7.2) rollback WAL ordering & post-delete contradiction:** Writing `rollback/<tx_id>.json` *after* `rename_os` leaves an unrecorded crash window; it must be persisted before mutating `<dup>`. Also, deleting `<dup>.mv-bak-<nonce>` immediately after linking contradicts `ROADMAP.md` §2's `modelvault rollback <tx_id>` (once the backup link is unlinked, independent restoration requires copying from `canonical`). Hard-linking immutable Ollama/HF blobs with writable Custom/LM Studio paths also creates silent cross-engine mutation risk unless targets are read-only/verified.

---

## 6. Independent QA Test Suites Added on `agent/qa`

To close test coverage gaps without touching `src/*.blood` or dev's `tests/*.blood`, two new Blood test suites (**13 tests total**) were created on `agent/qa` using exclusively `TempDir`, `MemFs`, `SimFs`, `FaultFs`, `Env.Test`, `Stdio.Capture`, and `StorageInfo.Fixed`:

1. **`tests/qa_fs_concurrency_tests.blood` (8 tests):**
   - `QA walk_tree max_depth, symlink follow flags, and non-dir/special roots`
   - `QA 0-byte file dedup exclusion and 0-byte hard-link preservation`
   - `QA PREFILTER_FULL_THRESHOLD exact boundaries and multi-chunk >1MiB streaming` (`196_607`, `196_608`, `196_609` B at gap offset `131_072`, plus `1_572_864` B with 1-byte diff at `1_100_000`)
   - `QA read_at_exact short-read resilience and MutateOnRead on >192 KiB prefilter`
   - `QA stale-cache same-length in-place overwrite vs valid cache hit in find_duplicates`
   - `QA hash_candidates_parallel edge cases and order preservation` (`[]`, `concurrency = 0, 1, 4`, mixed errors)
   - `QA cross-FS EXDEV on rename preserves prior index and read-only ops leave model files untouched`
   - `QA IndexCorrupt edge cases, stale temp symlink/dir preservation, and empty env vars`
2. **`tests/qa_gguf_cli_tests.blood` (5 tests):**
   - `QA GGUF FileGgufSource crossing READ_WINDOW_BYTES (65536) and rejecting directory`
   - `QA adversarial GGUF: bad UTF-8, QuantKind.Unknown, dim=0, overflows, and alignment`
   - `QA estimate_memory head_count=0 fallback and estimate_memory_with_file_size`
   - `QA discovery env precedence, traversal rejection, non-UTF-8 Ollama/HF, and extensionless GGUF`
   - `QA CLI E2E: flags, corrupt index/config, doctor warnings, verify mismatches, list sort, JSON escaping`

---

## 7. Honest Evaluation of Blood (`v0.0.25`) for Real-World Filesystem-Heavy Systems Programming

### Where Blood Excels
1. **Typed Effects & Layer Substitution (`needs`/`provide`/`layer ... ..`):** Running the exact production CLI, traversal, GGUF, dedup, and index modules unchanged over `Host`, `MemFs`, `SimFs`, `FaultFs`, `Env.Test`, `Stdio.Capture`, and `StorageInfo.Fixed` is a major engineering advantage over traditional systems languages (C/C++/Rust/Go), where mocking POSIX calls or testing `ENOSPC`/`EXDEV`/power-loss cuts (`sim_fs_cut_sweep`) typically requires LD_PRELOAD, FUSE, or intrusive trait generics everywhere.
2. **Compile-Time Linear Resource Safety (`Fd`, `ReadMap`, `AtomicFile`, `TempDir`, `Shared<Mutex<T>>`, `Task`):** Single-consumption linear types paired with `defer` prevented descriptor/tempdir/lock leaks across `?` error exits, a perennial source of bugs in C/Rust systems daemons.
3. **Native Binary & Streaming Performance:** With `--release --opt 3`, Blood compiles to a self-contained `1.86 MiB` binary with `~1.75 ms` startup, `1.85 GB/s` BLAKE3, `12.26 GB/s` XXH64, `0` loop heap allocations, and `4.37 MiB` Max RSS while hashing a `512 MiB` file.
4. **Batteries-Included Systems Ergonomics:** Built-in `Fs.list_lossless` (non-UTF-8 filename isolation), `Fs.write_durable(..., SyncMode.Ordered)`, `Fs.with_lock`, `@derive(cli.Command)`, `@derive(std.Json)` + zero-copy `Cursor`, and deterministic `std.Tape` VM property tests cover most CLI systems boilerplate with zero third-party packages.

### Where Blood Creates Friction or Real-World Limitations
1. **Pre-Alpha Maturity & Unaudited Cryptography:** Blood `0.0.25` explicitly disclaims backwards compatibility before `1.0`, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited. Teams shipping production storage tools cannot rely on Blood's stdlib crypto for security-critical verification (only non-adversarial content ID/integrity) without external audits or FFI.
2. **Unseeded `std.Map`/`std.Set` vs. Viral `Random` Effect:** Default `@prelude` hash maps (`Map`/`Set`/`OrderedMap`) are unseeded and vulnerable to HashDoS on untrusted filesystem paths/keys. Switching to `std.SecureMap` propagates `needs { std.sys.Random }` virally through pure functions, breaking `needs`-free microbenchmarks (`blood bench`) and pure VM tests unless manually avoided (as `src/gguf.blood` did, and `src/dedup.blood`/`src/discover.blood` have not yet done).
3. **Forwarding Layer (`..`) & Opaque `Fd` Footguns:** Layer authors must manually intercept every `*_os` and fd-based method used internally by `std.sys.Fs` (`write_durable` -> `open_mode_os`/`rename_os`/`sync_dir_os`), omit `from {}` on signatures, and track `fd -> path` manually because `std.os.Fd` exposes no path metadata (`QA-003`).
4. **Missing POSIX Storage Primitives & Subprocess Fallbacks:** `std.sys.Fs` lacks `statvfs`/`statfs`, `st_blocks` (sparse physical disk block accounting), and CoW clone / extent-sharing metadata (macOS APFS `getattrlist`/`EF_MAY_SHARE_BLOCKS`/`ATTR_FILE_CLONEID`, Linux `FIEMAP`/`FIEMAP_EXTENT_SHARED`). Avoiding C struct ABI fragility forced `StorageInfo.Host` to shell out to `df -Pk`, reintroducing CLI flag-injection (`-h`) and text-parsing fragility (`QA-004`), and left APFS clones indistinguishable from independent duplicates (`QA-024`).
5. **No Guaranteed Tail-Call Optimization & Collection Ergonomics:** Lack of guaranteed TCO requires manual explicit `Vec` stacks with exit sentinels (`walk_tree` in `src/fs.blood`, `SkipFrame` in `src/gguf.blood`). Lack of a mutable `Map` entry API also forces `remove` -> mutate -> `insert` churn when building buckets (`src/dedup.blood`).
6. **VM & Cross-Compilation Boundaries:** `--engine vm` refuses `Host`, `Shared.new_mutex` (`FaultFs`), `SimFs`, and `Stdio.Capture`; `par_map_dynamic` disallows `Fs` effects in closures (forcing manual `scope`/`fork`/`Shared<Mutex<u64>>` work-stealing). Cross-target builds (`aarch64-linux-gnu`, `wasm32-wasip1`, `x86_64-apple-darwin`) emit IR only without target sysroots/linkers, and prebuilt Linux binaries target `/lib64/ld-linux-x86-64.so.2` (requiring glibc or ELF interpreter patching on musl/Nix systems).

### Suitability Verdict
Blood `0.0.25` is **remarkably well-suited for verifiable, crash-consistent, single-binary local systems tools** (especially where `FaultFs`, `SimFs`, `MemFs`, linear `Fd`/`AtomicFile`, and `sim_fs_cut_sweep` replace fragile OS mocking) — **provided** teams respect its pre-alpha status, audit `std.Map` HashDoS surfaces (`std.SecureMap`), maintain read-only/durable-write safety boundaries, and avoid claiming production cryptographic guarantees until Blood reaches `1.0`.

---

## 8. Re-Verification Audit (`agent/dev` @ `52566df`, Baseline `a598ccb`)

**Reviewed Commits:** `bd89c66..52566df` (19 single-file remediation commits atop `bd89c66`; `docs/HANDOFF.md` at `52566df`, baseline `a598ccb`).  
**Verification Method:** Full diff audit of all changed `src/*.blood`, `tests/*.blood`, and `docs/*.md` files; isolated detached worktree `/tmp/modelvault-verify-52566df`; `blood check`, `blood lint`, `blood test` (`36/36`), `blood bench -k bench_gguf_parse_header`, release binary build (`2,070,920` B exact match with `docs/PROGRESS.md`), **18/18 live adversarial CLI assertions**, and our 13 independent QA tests (adapted with `std.sys.Random.Fixed` due to `QA-012` `std.SecureMap` effect propagation).

### 8.1 Re-Verification Release Verdict: **PASS — Approve `v0.1.0` Read-Only Release (Conditional on macOS Real-Ollama `0.40.17` Smoke Check)**

- `v0.1.0` read-only safety boundary remains **100% intact** (`snapshot_unchanged=True`, zero user model mutations).
- **27 of 28** prior findings (`QA-001`–`QA-028`) are **Verified Fixed**; **`QA-024`** is **Mitigated via Explicit Labeling** (`recoverable_bytes_mode: "logical_upper_bound"`, pending native APFS/FIEMAP support in `v0.2.0` or platform FFI).
- All **6** pre-implementation `v0.2.0` protocol flaws in `docs/ARCHITECTURE.md` §7 are **Verified Resolved**.
- **1 new Low test-layer finding (`QA-029`)** and 3 minor nits were discovered during diff audit (non-blocking for `v0.1.0`).

### 8.2 Gate & Benchmark Cross-Check at `52566df`

| Check | Result | Evidence |
|---|---|---|
| `blood check` | **PASS** | `ok: check` |
| `blood lint` | **PASS** | Exit `0`; `0` errors/warnings; `7` pre-existing `advice` items |
| `blood test` (dev + VM) | **PASS** | `picked=36 executed=36 passed=36 failed=0` (incl. `3/3` VM `Tape` property tests, `cases=8` each) |
| Release Binary Size | **PASS** | `2,070,920` B (`1.98 MiB`), exact match with `docs/PROGRESS.md` |
| `bench_gguf_parse_header` (`-O3`) | **PASS** | `median=18,633 ns/iter`, `p95=19,369 ns/iter`, `529.0 MB/s`, `2.0 MiB` peak RSS (vs `docs/PROGRESS.md` `18,839 ns/iter`, `523.2 MB/s`, `2.1 MiB` RSS) |
| Live Adversarial CLI Battery | **PASS** | **18/18** assertions passed (see §8.3) |
| Independent QA Suite (`Random.Fixed`) | **PASS (expected delta)** | `18/19` passed; 1 assertion in `QA read_at_exact short-read resilience and MutateOnRead on >192 KiB prefilter` failed specifically because `QA-003` now clamps `MutateOnRead` to `max_bytes=65536` instead of returning `65540` bytes |

### 8.3 Finding-by-Finding Status at `52566df`

| ID | Status at `52566df` | Verification Evidence |
|---|---|---|
| `QA-001` | **Verified Fixed** | Code audit (`src/index.blood`, `src/ops.blood`); live 4-way concurrent scan -> `rcs=[0,0,0,0], entries=60, leftover=[]`; `IndexCorrupt` -> `rc=1, stale_tmp_exists=True` |
| `QA-002` | **Verified Fixed** | Code audit (`digest_matches_entry` in `src/dedup.blood:79-87,276-284` & `src/ops.blood:333-338,571-580`) |
| `QA-003` | **Verified Fixed** *(see `QA-029`)* | Code audit (`src/fs.blood:561-850`: all 14 methods intercepted, `fd->path` tracking, pre-read fault check, `read_text` `MutateOnRead`, `max_len` clamping, `continue` on `after_calls > 0`); QA test confirmed `max_len=65536` clamping |
| `QA-004` | **Verified Fixed** | Live `doctor --path ./-h` -> `status: ok`; `storage --live --path ./-h` -> `available: True, total_bytes: 2147483648`; code audit of `parse_df_pk_line` (`checked_mul(1024)`, `Capacity%` anchor, `256` steps) |
| `QA-005` | **Verified Fixed** | Live symlink+hardlink -> `list_count=2`, `hard_linked_groups=[{nlink: 2, paths: [a.gguf, b.gguf]}]` |
| `QA-006` | **Verified Fixed** | Live same-engine symlink -> `hl=[], logical=512, saved=0`; live dir & cross-FS symlinks -> `hl=[], logical=1024, phys=1024` |
| `QA-007` | **Verified Fixed** | Live `verify --all` -> `mod=1, hm=1, gg=1, len(fail)=4`; `target + --all` -> `rc=1`; `""` -> `rc=1`; extless GGUF -> `gguf_invalid=1` |
| `QA-008` | **Verified Fixed** *(minor UX nit)* | Live `verify blake3:<hex>` -> `checked=2, ok=1, rc=1`; uppercase -> `rc=0`; `"blake3:"` -> `rc=1 (InvalidConfig)` *(with no index yet, reports `NotFound` before syntax check)* |
| `QA-009` | **Verified Fixed** | Code audit (`src/index.blood:69-129,216-221`: `.File` + `Cursor.field("schema_version")`; `is_lock_unsupported` narrowed to `ENOTSUP \|\| ENOSYS`) + dev `index_crash_tests.blood` |
| `QA-010` | **Verified Fixed** | Live `--index ""`, `--config ""`, `--path ""` all exit `1` |
| `QA-011` | **Verified Fixed** | Code audit (`src/fs.blood:104-107,130-133,180-182,251-298`) + dev `hash_dedup_tests.blood` |
| `QA-012` | **Verified Fixed** *(minor notes)* | Untrusted-key maps in `dedup`, `discover`, `ops` switched to `std.SecureMap` *(note: `visited_dirs` in `src/fs.blood:177` keyed on `(dev, ino)` remains `Set.new()`, and `new_secure_map` falls back to a fixed `SipKey` only on OS `Errno`)* |
| `QA-013` | **Verified Fixed** *(minor nit)* | Live `alignment=1<<63` -> `rc=1`; overlapping tensors -> `rc=1` *(nit: `MAX_TENSOR_TABLE_BYTES` checked at loop top in `src/gguf.blood:743`, allowing final tensor entry overshoot)* |
| `QA-014` | **Verified Fixed** | Live `head_count_kv=0` -> `kv_cache_exact: False, kv_bytes: 64` |
| `QA-015` | **Verified Fixed** | Code audit (`pending_arch` cap `1024`; `got > len - total_read` in `src/hash.blood:98,175`) + dev tests |
| `QA-016` | **Verified Fixed** | Live `doctor --path <file>` -> `status: ok` |
| `QA-017` | **Verified Fixed** | Code audit (`add_consolidated_entry` returns `bool`) + dev `discover_tests.blood` |
| `QA-018` | **Verified Fixed** | Live `doctor` `runtime_capabilities`: `"experimental pre-alpha modelvault 0.1.0 (Blood 0.0.25) ... unaudited BLAKE3/SHA256"` |
| `QA-019` | **Verified Fixed** | Code audit (iterative `glob_match` scoped by `/` vs filename in `src/discover.blood:90-132`) |
| `QA-020` | **Verified Fixed** | Code audit (`norm_target_fwd.starts_with(prefix_fwd)` in `src/discover.blood:827-836`) |
| `QA-021` | **Verified Fixed** | Code audit (`saturating_add`/`saturating_mul`, deterministic `hard_linked_groups` tie-break, `normalize_hex_64`) |
| `QA-022` | **Verified Fixed** *(1 doc nit)* | `bench_gguf_parse_header` measures `data_offset` (`529.0 MB/s`); `ROADMAP`/`REQUIREMENTS`/`PROGRESS` updated *(nit: `docs/ARCHITECTURE.md:121` table still says `Walks manifests/**` instead of `manifests/** and manifests-v2/**`)* |
| `QA-023` | **Verified Fixed (Linux)** | Live synthetic `manifests-v2/ollama.com/library/smollm2/135m` -> `models=1, files_found=1, diags=[]` *(recommend quick macOS Sequoia re-test against real Ollama `0.40.17`)* |
| `QA-024` | **Mitigated (Labeling)** | Live `duplicates` & `storage` JSON emit `recoverable_bytes_mode: "logical_upper_bound"` and human formatters label `(logical upper bound)`. Native APFS/FIEMAP clone detection deferred to `v0.2.0` / platform FFI |
| `QA-025` | **Verified Fixed** | Live Qwen3 header (`key_length=128, value_length=128, ctx=40960`) -> `kv_cache_bytes=4697620480, kv_cache_exact=True` |
| `QA-026` | **Verified Fixed** | Live 2 roots on `/tmp` -> `disks=1` |
| `QA-027` | **Verified Fixed** | Live cross-engine symlink -> `engine=Custom, extra=['LlamaCpp'], is_sym=False, path=.../real_model.gguf` |
| `QA-028` | **Verified Fixed** | Live hard-linked pair -> `hashed_count=2, stderr='...hashing 1 file(s)...', snapshot_unchanged=True` |
| `ARCH §7` | **Verified Fixed** | Doc audit confirms all 6 `v0.2.0` protocol fixes (pre-rename stability gate, `link_os` non-overwrite, post-sync re-read digest, two-phase multi-shard `move`, symlink/`nlink>1` rules, pre-mutation rollback WAL) |

### 8.4 New Non-Blocking Finding at `52566df`

#### `QA-029` — `FaultFs` Calls `check_fault` Twice on Successful Streaming Reads (`read_some` / `read_some_max` / `read_at`)
- **Reviewed Commit:** `52566df` (`791bf42`)
- **Severity:** Low *(Test-layer fidelity only; zero production impact)*
- **Affected Files & Functions:** `src/fs.blood` (`check_fault`, lines 495–523; `read_some`, lines 631–642; `read_some_max`, lines 644–655; `read_at`, lines 657–668)
- **Reproduction Steps:** Configure a `FaultRule { op: FaultOp.Read, kind: FaultKind.Io, after_calls: 1, remaining: 1 }` and call `read_some_max` once.
- **Expected Behavior:** The first read succeeds (decrementing `after_calls` `1 -> 0` and incrementing `call_count`/`intercepted_ops` by `1`), and the *second* read fails `Io`.
- **Actual Behavior:** `maybe_fail` calls `check_fault(..., allow_mutate: false)` (decrementing `after_calls` `1 -> 0`), the underlying read runs, and then `apply_mutate_if_any` calls `check_fault(..., allow_mutate: true)` — matching the **same non-mutate rule** (`after_calls == 0`), consuming `remaining`, and failing the **first** read after already reading bytes. It also double-counts `call_count`/`intercepted_ops` per read.
- **Proposed Fix:** Restrict `apply_mutate_if_any` to match *only* `.MutateOnRead { .. }` rules (and skip incrementing `call_count`/`intercepted_ops` on the post-read mutate hook).
- **Verification Status:** Open (Verified by code audit).

---

## 9. Follow-Up Audit (`agent/dev` @ `1b37248`, `c477024` Symlinked-Root Regressions, & macOS `15.8.3` Re-Test Verification)

**Reviewed Range:** `52566df..1b37248` (`7` single-file remediation/doc commits atop `52566df`) + implicated prior commit `c477024` (`bd89c66..52566df`).  
**Verification Environment:** Isolated detached worktree `/tmp/modelvault-verify-1b37248` (`1b372489acdc8c2926dd3d3be2a9aeaa532e1232`) on Linux `5.15.167.4-microsoft-standard-WSL2` `x86_64` (`tmpfs`, `blood 0.0.25 (store vintage #e480e909)`, `clang 21.1.8`), cross-checked against supplied external macOS `15.8.3` (`arm64`, APFS, `blood 0.0.25`) re-test findings at `/tmp/modelvault-macos-test.TerhPG` (`-> /private/tmp/modelvault-macos-test.TerhPG`).  
**Isolation:** All checks ran with isolated `HOME`, `XDG_STATE_HOME`, `XDG_CONFIG_HOME`, `--config`, and `--index`; `/workspace/modelvault` (`agent/dev`), `main`, `/workspace/modelvault-qa` (`agent/qa` tests), and real user model directories were never modified.

### 9.1 Git / GitHub Activity (`52566df..1b37248`, `c477024`, Issue #1, PR #2)

`git fetch origin --prune` shows two remote branches: `origin/agent/dev` (`1b37248`, `origin/HEAD`) and `origin/agent/qa` (`540e24a`). Since `52566df42212c16e1477edf7a27652a655ab3b85`, `origin/agent/dev` received **7 single-file commits** addressing `QA-029` and the 3 minor nits from §8:

| Commit | File (`diffstat`) | Summary |
|---|---|---|
| `45fc79b` | `src/fs.blood` (`+27/-1`) | `fix(fs): isolate FaultFs post-read mutate checks from non-mutate Read rules` (`check_mutate_fault` called by `apply_mutate_if_any`) |
| `1c15487` | `src/gguf.blood` (`+3/-0`) | `fix(gguf): enforce MAX_TENSOR_TABLE_BYTES after each tensor entry` |
| `f55c342` | `src/ops.blood` (`+2/-0`) | `fix(ops): validate blake3 target syntax before loading index` (`run_inspect` & `run_verify`) |
| `0316de8` | `tests/hash_dedup_tests.blood` (`+27/-0`) | `test(fs): add QA-029 regression check for FaultFs after_calls and call counting` (lines `553–579`) |
| `b3b5c11` | `docs/ARCHITECTURE.md` (`+1/-1`) | `docs(architecture): note manifests-v2 in Ollama adapter table` |
| `c8d96c0` | `docs/PROGRESS.md` (`+14/-0`) | `docs(progress): record QA conditional sign-off and QA-029/nit closure` (adds §7) |
| `1b37248` | `docs/HANDOFF.md` (`+7/-8`) | `docs(handoff): record v0.1.0 conditional sign-off and QA-029/nit closure` |

- **Earlier Implicated Commit (`c477024` in `bd89c66..52566df`):** `c477024fc239f540fc3edc8f3de548d39ecca62c` (`src/discover.blood`, `+173/-95`: `fix(discover): scan Ollama manifests-v2, promote regular backing files, and harden ignore/HF checks`) introduced `extract_hf_blob_sha256(..., repo_dir)` path confinement (`src/discover.blood:813–838`), same-engine symlink consolidation in `add_consolidated_entry` (`src/discover.blood:335–396`), and `promote_regular_over_symlink` (`src/discover.blood:298–332`). Those changes introduced `REG-1` and `REG-2` whenever any scanned root traverses a symlinked parent directory.
- **GitHub Issue #1 & PR #2 Closures:**
  - **Issue #1** (`LegioN2004/ModelVault#1`): **Closed** at `2026-12-28T15:10:34Z` (`#issuecomment-8154676432`) by the repository owner referencing `1b37248`'s closure of `QA-029` and the 3 minor nits, noting only the external macOS Sequoia real-Ollama `0.40.17` smoke check remaining.
  - **PR #2** (`LegioN2004/ModelVault#2`, `agent/qa` -> `agent/dev` at `540e24a`): **Closed** (`state: closed`, `merged_at: null`) at `2026-12-28T15:10:37Z`.

### 9.2 Updated Release Verdict (`1b37248`)

**Verdict: HOLD `v0.1.0` Final Sign-Off — Changes Requested (`REG-1` HIGH, `REG-2` MEDIUM)**

- Although `QA-029` and all 3 minor nits recorded at `540e24a` are **Verified Fixed** on `1b37248`, and the read-only `v0.1.0` safety boundary remains **100% intact** (`snapshot_unchanged: True`, zero user model mutations), commit `c477024` introduced **two symlinked-root regressions (`REG-1` High, `REG-2` Medium)**.
- These regressions break Hugging Face `expected_sha256` verification and inflate/corrupt consolidation & storage totals on macOS (`/tmp -> /private/tmp`) and on any Linux setup where a model root traverses a symlinked ancestor directory.
- Final `v0.1.0` / `v0.2.0` sign-off is gated on fixing `REG-1` and `REG-2` and passing the 3 post-fix symlinked-root verification criteria in §9.5, plus resolving or tracking `OBS-2`, `OBS-3`, and the APFS non-UTF-8 test portability failure (`tests/hash_dedup_tests.blood:199`).

### 9.3 Verification of `52566df..1b37248` Fixes (`QA-029` + 3 Minor Nits)

| Item | Commits & Location | Verification Result & Evidence |
|---|---|---|
| **`QA-029`** | `45fc79b`, `0316de8`<br>`src/fs.blood:535–583, 608–695`<br>`tests/hash_dedup_tests.blood:553–579` | **Verified Fixed.** `read_some` / `read_some_max` / `read_at` call `maybe_fail(state, fpath, FaultOp.Read)` (`check_fault(..., allow_mutate: false)`), which skips `.MutateOnRead` rules while counting `call_count`/`intercepted_ops` once. When `got > 0`, `apply_mutate_if_any` calls `check_mutate_fault` (`src/fs.blood:535–559`), matching **only** `.MutateOnRead { .. }` rules without incrementing `call_count` or `intercepted_ops`. Edge-case audit: `FaultFs.read_text` (`src/fs.blood:645–655`) calls `check_fault(state, path, FaultOp.Read, true)` once (never `apply_mutate_if_any`), so `after_calls > 0` decrements once per call (minor note: on `MutateOnRead` trigger, `read_text` returns `std.text.from_utf8(new_bytes)?` directly without reading the underlying file first, and 0-byte EOF `read_some_max` skips `apply_mutate_if_any` via `if got > 0`); `MutateOnRead` with `after_calls > 0` on `read_some*`/`read_at` also decrements once per non-empty read. `blood test -k "QA M1 FaultFs"` -> `1/1`; full `blood test` -> `36/36`. |
| **Nit 1 (`QA-013`)** | `1c15487`<br>`src/gguf.blood:742–745, 821–823` | **Verified Fixed.** Both top-of-loop (`742–745`) and end-of-loop (`821–823`: `if r.pos - meta_end > MAX_TENSOR_TABLE_BYTES`) checks are present, preventing final-tensor-entry overshoot past `134_217_728` B (`128 MiB`). |
| **Nit 2 (`QA-008`)** | `f55c342`<br>`src/ops.blood:948, 1419` | **Verified Fixed (Live CLI).** Tested with missing `--index .../missing_index.json` and `--config .../missing_cfg.toml`:<br>• `inspect blake3:bad --json` & human -> exit `1`, `modelvault: invalid config: invalid blake3 target 'blake3:bad' (expected blake3:<64 hex characters>)`<br>• `verify blake3: --json` -> exit `1`, `modelvault: invalid config: invalid blake3 target 'blake3:' (expected blake3:<64 hex characters>)`<br>• `verify blake3:bad --json` & human -> exit `1`, `modelvault: invalid config: invalid blake3 target 'blake3:bad' (expected blake3:<64 hex characters>)`<br>• Valid-hex control (`blake3:000...000`, missing index): `inspect` & `verify` -> exit `1`, `NotFound` (`index '.../missing_index.json' — run 'modelvault scan' first to look up/verify 'blake3:000...000'`). |
| **Nit 3 (`QA-022`)** | `b3b5c11`<br>`docs/ARCHITECTURE.md:121` | **Verified Fixed.** Ollama adapter row explicitly documents `Walks \`manifests/**\` and \`manifests-v2/**\` (Ollama \`0.40.17+\`)` and `Info` diagnostics for unreferenced `blobs/sha256-*`. |

### 9.4 Gate, Test, Build & Benchmark Verification (`1b37248`)

#### Compiler, Lint, Test & Build Gates

| Gate | Command | `1b37248` Linux (`tmpfs`) | `1b37248` macOS `15.8.3` (`APFS`, Supplied) |
|---|---|---|---|
| Toolchain Pin | `blood --version` | `blood 0.0.25 (store vintage #e480e909)` | `blood 0.0.25` |
| Type & Effect Check | `blood check` | **PASS** (`ok: check`, exit `0`) | **PASS** (`ok`) |
| Linter | `blood lint` | **PASS** (`0` err, `0` warn, `7` pre-existing `advice`) | **PASS** (`0` err, `0` warn, `7` `advice`) |
| Dev + VM Suite | `blood test` | **PASS** (`36/36`; includes `non-UTF-8` `1/1`, `QA M1 FaultFs` `1/1`) | **35/36** (`1` APFS failure at `tests/hash_dedup_tests.blood:199`) |
| VM Property Suite | `blood test --engine vm -k "(VM)"` | **PASS** (`3/3`, `cases=8` each) | — |
| Phase 0 Suite | `(cd phase0 && blood check && blood lint && blood test)` | **PASS** (`ok: check`, `0` lint findings, `19/19`) | — |
| Release Binary | `blood build modelvault.main --release --opt 3 -o target/modelvault` | **PASS** (`2,075,016` B / `1.98 MiB`, `--version` = `0.1.0`) | **PASS** (`ok`) |

#### Microbenchmarks (`blood bench`, `-O3`) vs `docs/PROGRESS.md`

| Kernel | `1b37248` Median (`p95`) | `1b37248` Throughput | `1b37248` Peak RSS | `docs/PROGRESS.md` Baseline (§3 / §6) |
|---|---|---|---|---|
| `bench_blake3_1mb` | `569,618 ns/iter` (`822,480`) | `1,840.8 MB/s` | `2.9 MiB` | `587,385 ns/iter` (`1,785.2 MB/s`) |
| `bench_gguf_parse_header` | `18,927 ns/iter` (`19,448`) | `520.7 MB/s` | `2.2 MiB` | `18,839 ns/iter` (`523.2 MB/s`, `2.1 MiB` §6) |
| `bench_index_json_100` | `1,112,787 ns/iter` (`1,251,431`) | `201.0 MB/s` | `2.8 MiB` | `1,120,181 ns/iter` (`194.5 MB/s`) |
| `bench_index_json_1000` | `11,295,930 ns/iter` (`15,095,644`) | `198.0 MB/s` | `8.8 MiB` | `10,771,771 ns/iter` (`202.3 MB/s`) |
| `bench_sha256_1mb` | `631,746 ns/iter` (`661,488`) | `1,659.8 MB/s` | `2.9 MiB` | `633,961 ns/iter` (`1,654.0 MB/s`) |
| `bench_xxh64_1mb` | `85,831 ns/iter` (`105,258`) | `12,216.7 MB/s` | `2.9 MiB` | `85,873 ns/iter` (`12,210.8 MB/s`) |

#### End-to-End 8-Metric Suite (`./scripts/bench.sh`, `2026-12-28T15:36:53Z`) vs `docs/PROGRESS.md`

| Metric | Sub-Metric | `1b37248` Measured | `docs/PROGRESS.md` Baseline (§4 / §6) |
|---|---|---|---|
| **1. Directory Scan** | `1,000` files cold / warm | `19.80 ms` (`50,515.9/s`) / `19.51 ms` (`51,243.2/s`) | `22.44 ms` (`44,554.2/s`) / `16.39 ms` (`60,999.2/s`) |
| | `5,000` files cold / warm | `74.58 ms` (`67,040.8/s`) / `71.89 ms` (`69,547.4/s`) | `72.41 ms` (`69,049.1/s`) / `77.99 ms` (`64,107.0/s`) |
| | `5,000`-file Max RSS | `12,684 KiB` (`12.39 MiB`) | `13,988 KiB` (`13.66 MiB`) |
| **2. Streaming Hash (`256 MiB`)** | `scan --hash --no-index` | `324.59 ms` (`788.69 MiB/s`) | `319.31 ms` (`801.74 MiB/s`) |
| | `duplicates --live` (`2x128 MiB`) | `187.30 ms` (`1,366.79 MiB/s`) | `181.78 ms` (`1,408.33 MiB/s`) |
| **3. Peak RSS** | `512 MiB` streaming hash | `653.23 ms` (`783.80 MiB/s`), `4,588 KiB` (`4.48 MiB`) | `616.28 ms` (`830.79 MiB/s`), `4,468 KiB` (`4.36 MiB`) |
| | `5,000` files scan (no hash) | `69.15 ms`, `14,744 KiB` (`14.40 MiB`) | `76.61 ms`, `14,144 KiB` (`13.81 MiB`) |
| **4. Indexing** | `100` entries | `7.32 ms` write / `4.23 ms` load / `113,222 B` | `7.55 ms` / `3.07 ms` / `111,772 B` |
| | `1,000` entries | `27.43 ms` write / `21.44 ms` load / `1,128,807 B` | `27.21 ms` / `20.30 ms` / `1,114,307 B` |
| | `5,000` entries | `89.57 ms` write / `73.49 ms` load / `5,651,679 B` | `89.16 ms` / `78.85 ms` / `5,580,567 B` |
| **5. Large File (`2 GiB` GGUF)** | `inspect --json` | `3.57 ms`, Max RSS `3,744 KiB` (`3.66 MiB`) | `3.34 ms`, Max RSS `3,556 KiB` (`3.47 MiB`) |
| **6. Concurrency (`16x32 MiB`)** | `--concurrency 1` / `4` / `auto` | `730.85 ms` (`1.00x`) / `280.66 ms` (`2.60x`) / `240.62 ms` (`3.04x`) | `640.76 ms` (`1.00x`) / `279.55 ms` (`2.29x`) / `225.60 ms` (`2.84x`) |
| **7. Binary Size** | `--dev` / `--release` / `--release --opt 3` / stripped | `5,973,528 B` (`5.70 MiB`) / `2,075,016 B` (`1.98 MiB`, all release) | `5,756,368 B` / `1,948,040 B` (§4) / `2,070,920 B` (§6) |
| **8. Startup (`20` runs)** | `--version` / `list --json (10)` | med `1.44 ms` (`1.27`–`2.31`) / med `2.00 ms` (`1.57`–`2.81`) | med `1.75 ms` (`1.38`–`2.22`) / med `1.90 ms` (`1.56`–`2.45`) |

*(Note: No separate macOS `1b37248` `blood bench` run was supplied; macOS `15.8.3` verification covered `blood check`/`lint`/`test`/`build` plus live integration runs on the `26`-entry / `2,144,198,788` B real-model fixture.)*

### 9.5 MacOS Re-Test Findings & Empirical Linux Reproductions on `1b37248`

To isolate the symlink-prefix confounder on Linux (`tmpfs`), we constructed a multi-engine fixture at `/tmp/mv-repro-1b37248/real_root` and a symlink `/tmp/mv-repro-1b37248/sym_root -> /tmp/mv-repro-1b37248/real_root` containing HF caches (`org/qwen3-gguf`, `org/smollm2-gguf`), Custom (`anchor_q4.gguf`, `symlink_q4.gguf -> anchor_q4.gguf`, `dup_copy.gguf`, `quants/SmolLM2-135M-Instruct-Q8_0.gguf`, hard-linked `hardlink_a.gguf`/`hardlink_b.gguf`, `malformed.gguf`), `llamacpp/linked_q8_from_custom.gguf -> ../custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf`, Ollama `manifests-v2/` + unreferenced blob, and LM Studio, and ran the compiled `1b37248` release binary (`2,075,016` B) against both `sym_root` and `real_root`.

#### `REG-1` (HIGH, Introduced in `c477024`) — `extract_hf_blob_sha256` Drops `expected_sha256` Under Symlinked Root Paths
- **Affected Code:** `src/discover.blood:813–838` (`extract_hf_blob_sha256`, `discover_hf_root`)
- **Root-Cause Mechanism:** `walk_tree` populates `resolved_path` via `std.sys.Fs.resolve()`, which canonicalizes all symlinked parent segments (e.g. `/tmp` -> `/private/tmp` on macOS, or `sym_root` -> `real_root` on Linux). However, `discover_hf_root` constructs `repo_dir = std.path.join(root, de.name)` from the unresolved `root`, and `extract_hf_blob_sha256` computes `blobs_dir = std.path.normalize(std.path.join(repo_dir, "blobs"))` lexically without resolving parent symlinks. Consequently, `norm_target_fwd.starts_with(prefix_fwd)` (`src/discover.blood:832`) evaluates `real_root/.../blobs/<64-hex>` against `sym_root/.../blobs/`, returns `false`, and sets `expected_sha256` to `null`.
- **Empirical Linux Reproduction (`1b37248`):**
  - Under `sym_root` (`list --json` HF entries):
    ```json
    [
      {
        "model_name": "org/qwen3-gguf",
        "path": "/tmp/mv-repro-1b37248/sym_root/hf_cache/models--org--qwen3-gguf/snapshots/main/qwen3-4b.gguf",
        "expected_sha256": null,
        "sha256": "58274d771a2572f2c8f21c5018a36792befd29a3f43ab2bc02525b78910b2cf7"
      },
      {
        "model_name": "org/smollm2-gguf",
        "path": "/tmp/mv-repro-1b37248/sym_root/hf_cache/models--org--smollm2-gguf/snapshots/main/smollm2.gguf",
        "expected_sha256": null,
        "sha256": "63e9a7894313d30181342a2040d167d7c9dbec3912aa0b9ada4113f56e63cecd"
      }
    ]
    ```
  - Under `real_root` (`list --json` HF entries):
    ```json
    [
      {
        "model_name": "org/qwen3-gguf",
        "path": "/tmp/mv-repro-1b37248/real_root/hf_cache/models--org--qwen3-gguf/snapshots/main/qwen3-4b.gguf",
        "expected_sha256": "58274d771a2572f2c8f21c5018a36792befd29a3f43ab2bc02525b78910b2cf7",
        "sha256": "58274d771a2572f2c8f21c5018a36792befd29a3f43ab2bc02525b78910b2cf7"
      },
      {
        "model_name": "org/smollm2-gguf",
        "path": "/tmp/mv-repro-1b37248/real_root/hf_cache/models--org--smollm2-gguf/snapshots/main/smollm2.gguf",
        "expected_sha256": "63e9a7894313d30181342a2040d167d7c9dbec3912aa0b9ada4113f56e63cecd",
        "sha256": "63e9a7894313d30181342a2040d167d7c9dbec3912aa0b9ada4113f56e63cecd"
      }
    ]
    ```
- **Proposed Fix:** Resolve `<repo_dir>/blobs` via `std.sys.Fs.resolve(...)` (falling back to `std.path.normalize(...)` only if resolution fails) before checking `norm_target_fwd.starts_with(prefix_fwd)` in `extract_hf_blob_sha256`, preserving `QA-020` confinement against external symlink escapes.
- **Post-Fix Criterion:** Under a symlinked root (`sym_root` -> `real_root`), **both** HF models MUST populate non-null `expected_sha256` matching their blob filename digest, while symlinks pointing outside `<repo>/blobs/` continue returning `null`.

#### `REG-2` (MEDIUM, Introduced in `c477024`) — Symlink Overlap Consolidation Fails & Storage/List Counts Diverge Under Symlinked Roots
- **Affected Code:** `src/discover.blood:335–396` (`add_consolidated_entry`), `src/dedup.blood:124–126` (`find_duplicates`), `src/ops.blood:1138–1140` (`run_storage`)
- **Root-Cause Mechanism:** In `add_consolidated_entry`:
  - Regular files have `resolved_path: .None`, so `norm_path = norm_canon = std.path.normalize(entry.path)` preserves the unresolved `sym_root/...` prefix.
  - Symlinks have `resolved_path: .Some(Fs.resolve(...))`, so `norm_canon` receives the canonical `real_root/...` prefix, and `reg.by_symlink_inode` is populated **only** when `entry.is_symlink` is `true` (`src/discover.blood:387–394`).
  - Under a symlinked root, two failure cases occur:
    1. **Same-engine regular-first (`custom/anchor_q4.gguf` then `custom/symlink_q4.gguf -> anchor_q4.gguf`):** `by_canon` stores `sym_root/.../anchor_q4.gguf`, `by_symlink_inode` is empty, and `symlink_q4.gguf`'s `norm_canon` (`real_root/.../anchor_q4.gguf`) misses `by_canon` — leaving `symlink_q4.gguf` unconsolidated.
    2. **Cross-engine symlink-first (`llamacpp/linked_q8_from_custom.gguf` then `custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf`):** `by_canon` stores `real_root/...`, and when regular `custom` arrives, `norm_path` (`sym_root/...`) misses `by_canon` — leaving both entries unconsolidated.
  - Additionally, `find_duplicates` (`src/dedup.blood:124–126`) skips `entry.is_symlink` when summing `total_logical_bytes`, whereas `run_storage` (`src/ops.blood:1138–1140`) sums every `ModelEntry` into `by_format` and `by_engine`, creating an internal `storage.logical_bytes != storage.by_format[0].logical_bytes` inconsistency alongside inflated `list.count` and `duplicates` counts.
- **Empirical Linux (`1b37248`) & Supplied macOS `15.8.3` Comparison:**

  | Metric | Linux `sym_root` (Regressed) | Linux `real_root` (Canonical) | macOS `15.8.3` `/tmp` (Regressed vs `/private/tmp` Expected) |
  |---|---|---|---|
  | `list --json` `count` | `12` | `10` | `28` vs `26` |
  | `list --json` `total_bytes` | `5725` | `4621` | `2,394,464,580` vs `2,144,198,788` |
  | `storage --json` `logical_bytes` | `4621` | `4621` | `2,144,198,788` (excludes symlinks) |
  | `storage --json` `by_format[0].logical_bytes` | `5725` (**`4621 != 5725`**) | `4621` (matches) | `2,394,464,580` (**mismatch**) |
  | `storage --json` `by_format[0].model_count` | `12` | `10` | `28` vs `26` |
  | `duplicates --json` duplicate count | `3` (`total_duplicate_files`, incl. `symlink_q4.gguf`) | `2` | `16` vs `14` entries |
  | `symlink_q4.gguf` | Unconsolidated (`is_symlink: true`) | Consolidated into `anchor_q4.gguf` | Unconsolidated |
  | `llamacpp/linked_q8_from_custom.gguf` | Unconsolidated (`is_symlink: true`, `extra_engines: []`) | Consolidated (`extra_engines: ["LlamaCpp"]`) | Unconsolidated |

- **Proposed Fix:** Canonicalize `norm_canon` for regular files in `add_consolidated_entry` (e.g., via `std.sys.Fs.resolve(entry.path)` with `std.path.normalize` fallback) and match regular-over-symlink lookups against `norm_canon` (`by_canon`) rather than `norm_path`, while keeping regular hard-linked siblings separate (`QA-005`). Also ensure `by_format`/`by_engine` logical-byte aggregation matches `DedupReport.total_logical_bytes` semantics if unconsolidated symlinks ever appear.
- **Post-Fix Criteria (3 Required Checks Under a Symlinked Root):**
  1. Both HF models have non-null `expected_sha256` (`REG-1`).
  2. `list.count` and `storage.logical_bytes == storage.by_format[0].logical_bytes` match resolved-root results (`10` / `4621` on the Linux repro fixture; `26` / `2,144,198,788` on the macOS fixture spec).
  3. `llamacpp/linked_q8_from_custom.gguf` consolidates with `custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf` (`is_symlink: false`, `extra_engines: ["LlamaCpp"]`).

#### `OBS-2` (Low / Partial) — `promote_regular_over_symlink` Retains Symlink's `model_name`
- **Affected Code:** `src/discover.blood:298–332` (`promote_regular_over_symlink`, specifically lines `316–318`)
- **Empirical Linux Reproduction (`1b37248` under resolved `real_root`):** Running `modelvault scan --rebuild --json --llamacpp-dir .../real_root/llamacpp --path .../real_root/custom --index <idx>` (`rc=0`) followed by `modelvault list --json --index <idx>` (`rc=0`) consolidates the entry onto the regular backing file (`is_symlink: false`, `extra_engines: ["LlamaCpp"]`), **but preserves `model_name: "linked_q8_from_custom"`** instead of `"SmolLM2-135M-Instruct-Q8_0"`:
  ```json
  {
    "id": "/tmp/mv-repro-1b37248/real_root/custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf",
    "path": "/tmp/mv-repro-1b37248/real_root/custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf",
    "resolved_path": null,
    "is_symlink": false,
    "engine": "Custom",
    "extra_engines": ["LlamaCpp"],
    "model_name": "linked_q8_from_custom"
  }
  ```
- **Cause & Proposed Fix:** `promote_regular_over_symlink` checks `if existing.model_name.is_empty() && !incoming.model_name.is_empty()`, so an earlier symlink's filename-derived `model_name` is never replaced by the promoted backing file's `model_name`. When promoting a regular file over a symlink (especially `LlamaCpp`/`Custom` filename-derived names), prefer `incoming.model_name` when `!incoming.model_name.is_empty()`.

#### `OBS-3` (Low / Open) — Malformed `.gguf` Lacks `list` Invalid Marker & `scan --hash` `hashed_count` Reports Entry Count Instead of Unique Inodes
- **Affected Code:** `src/discover.blood:230–249` (`maybe_enrich_gguf`), `src/ops.blood:553, 586, 744–834` (`run_scan`, `run_list`, `format_list_human`)
- **Empirical Linux Reproduction (`1b37248` under `real_root`):**
  - **Malformed GGUF in `list`:** `list --json` emits `"format": "Gguf", "gguf": null, "memory_estimate": null` with no invalid/malformed marker; human `list` prints `custom | gguf | 29 B | malformed | /tmp/mv-repro-1b37248/real_root/custom/malformed.gguf`, indistinguishable from an unparsed GGUF (`--no-gguf`).
  - **`scan --hash` inode vs entry count:** On the `real_root` fixture (`10` logical `ModelEntry` items across `9` unique inodes because `hardlink_a.gguf` and `hardlink_b.gguf` share inode `12381`, `608` B), `scan --hash --sha256 --rebuild --json` prints `modelvault: hashing 9 file(s)...` to `stderr` (`need_hash_paths.len()`), while stdout JSON reports `{"models_found": 10, "hashed_count": 10, "total_bytes": 4621, "skipped_changed_files": 0}` (`src/ops.blood:553, 586` increment per logical `ModelEntry` and sum logical bytes rather than unique inodes; similarly on macOS `28` entries / `2,394,464,580` B vs `25` unique inodes / `2,038,744,356` B).

#### APFS Non-UTF-8 Test Failure (`tests/hash_dedup_tests.blood:197–200`, `tests/qa_gguf_cli_tests.blood:443–455`)
- **Inspected Code & Comparison:**
  - `tests/hash_dedup_tests.blood:197–200` constructs `bad_leaf = [0x62, 0x61, 0x64, 0xFF, 0x2E, 0x67, 0x67, 0x75, 0x66]` (`bad\xFF.gguf`) and creates it directly on `Host` via `std.sys.Fs.open_mode_os(bad_path, std.sys.OpenHow.CreateNew, 420u32)?`.
  - On **Linux (`tmpfs`/`ext4`)**, filenames are opaque byte sequences (excluding `/` and `\0`), so `blood test -k "non-UTF-8"` passes (`36/36`).
  - On **macOS APFS**, the VFS rejects non-UTF-8 filename bytes at `open(2)` creation time (`EILSEQ`/`EINVAL`, surfacing as `std.sys.IoError`), causing `35/36` on `1b37248`.
  - *(QA Suite Sync Note for `v0.2.0`:)* `tests/qa_gguf_cli_tests.blood:443–455` on `agent/qa` similarly creates `[0x62, 0x61, 0x64, 0xFF, 0xFE, 0x31]` across `ol_bad`, `hf_bad_root`, and `hf_bad_snap` on `Host` and will hit the same APFS VFS rejection.
- **Portable Fix Recommendation:** Exercise `non_utf8_filename` lossy-entry handling unconditionally via `MemFs` / mock `Fs.list_lossless` injection (which does not depend on host VFS byte tolerance), and handle `EILSEQ`/`EINVAL` on `Host` fixture creation gracefully on non-UTF-8-forbidding filesystems like APFS.

### 9.6 Cross-Check of MacOS Re-Test Confirmed Fixes (`1b37248`)

All previously reported `v0.1.0` fixes confirmed on macOS `15.8.3` also passed independent Linux verification on `1b37248`:

- **`BUG-1` (`QA-023` — Ollama `manifests-v2/` + unreferenced blobs):** Discovered `1` Ollama entry (`"model_name": "library/smollm2"`, `"tag_or_revision": "135m"`, `"expected_sha256": "082495250edc5aecb3f478cc2393dd72d672c9ee1fbd27d1d273f03d7ee156a8"`) from `manifests-v2/ollama.com/library/smollm2/135m`, excluded unreferenced `sha256-023902c3...`, and emitted `Info` diagnostic `unreferenced_ollama_blob`.
- **`BUG-2` (`QA-006` — `HardLinkedGroup`):** Symlinks (`nlink: 1`) never appear in `hard_linked_groups`; regular hard-linked pair (`hardlink_a.gguf`, `hardlink_b.gguf`) grouped accurately (`dev: 97, inode_low: 12381, inode_high: 0, nlink: 2, size_bytes: 608`).
- **`BUG-3` (`QA-024` — `recoverable_bytes_mode`):** Both `duplicates --json` and `storage --json` emit `"recoverable_bytes_mode": "logical_upper_bound"`, and human output prints `(logical upper bound)` on `Duplicates:` and `Recoverable duplicates:`.
- **`BUG-4` (`QA-025` — Qwen3 KV cache):** `inspect .../qwen3-4b.gguf --ctx 40960 --json` (`block_count=28`, `head_count=16`, `head_count_kv=8`, `key_length=128`, `value_length=128`) reports `kv_cache_bytes == 4,697,620,480` and `kv_cache_exact: true`.
- **`OBS-1` (`QA-026` — `storage.disks[]` vs `doctor` `disk_space`):** `storage --json` deduplicates `disks[]` by `st.dev` (`1` disk across all 5 engine roots on `/tmp`), whereas `doctor --json` still reports `6` `disk_space` checks (index directory + 5 engine roots) deduplicated only by string path via `push_unique_str` at `src/ops.blood:1739–1743`.
- **SHA-256 Parity & `verify --all`:** `10/10` Linux entries matched Python `hashlib.sha256` (`mismatches=0`, matching macOS `28/28` `/usr/bin/shasum -a 256` parity); `verify --all --json` exited `1` on malformed GGUF (`checked: 10, ok: 9, gguf_invalid: 1`, `"reason": "gguf_invalid"`) and exited `1` on a tampered HF blob (`checked: 1, ok: 0, hash_mismatch: 1`, `"reason": "hash_mismatch"`).
- **Read-Only Safety Boundary:** Pre/post snapshots of `(type, st_ino, st_size, st_mtime_ns, sha256/readlink)` across all `16` fixture files across all `7` CLI subcommands (`scan`, `list`, `duplicates`, `storage`, `inspect`, `verify`, `doctor`) confirmed `snapshot_unchanged: True (files=16)`.

---

## 10. Re-Verification Audit (`agent/dev` @ `63a14b2`, `1b37248..63a14b2` Fix Series)

**Reviewed Range:** `1b37248..63a14b2` (`7` single-file remediation/test commits atop `1b37248`, HEAD `63a14b229b7a958eb2a4eab0318b0b188dca0ba9`).  
**Verification Environment:** Isolated detached worktree `/tmp/mv-gate1-1RHMdr` (`63a14b229b7a958eb2a4eab0318b0b188dca0ba9`) on Linux `5.15.167.4-microsoft-standard-WSL2` `x86_64` (`tmpfs`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`) + disposable adversarial probe workspace `/tmp/mv-chal-q_rgdjko`.  
**Isolation:** All probes ran with isolated `HOME`, `XDG_STATE_HOME`, `XDG_CONFIG_HOME`, `--config`, and `--index`; `/workspace/modelvault` (`agent/dev`), `main`, `/workspace/modelvault-qa` (`agent/qa` source/tests), and real user model directories were never modified.

### 10.1 Git & GitHub Activity (`1b37248..63a14b2`)

Since `1b37248`, `origin/agent/dev` received **7 single-file commits** addressing `REG-1`, `REG-2`, `OBS-2`, `OBS-3`, and APFS non-UTF-8 test portability:

| Commit | File (`diffstat`) | Summary |
|---|---|---|
| `5c9976a` | `src/model.blood` (`+1/-0`) | `feat(model): add gguf_invalid flag to ModelEntry for malformed GGUF tracking` (`gguf_invalid: bool = false`, preserving `SCHEMA_VERSION == 1`) |
| `22aff3d` | `src/dedup.blood` (`+64/-22`) | `feat(dedup): extract build_physical_groups and add logical_entry_indices` (aligns logical-byte & model-count aggregation across regular, hard-link, and symlink-only groups) |
| `f1a788d` | `src/discover.blood` (`+28/-10`) | `fix(discover): resolve symlinked roots for HF sha256, consolidation, OBS-2, and gguf_invalid` (`extract_hf_blob_sha256` resolves `blobs_dir`; `add_consolidated_entry` resolves regular `norm_canon`; `promote_regular_over_symlink` updates `model_name`; `maybe_enrich_gguf` sets `gguf_invalid`) |
| `36fdd1c` | `src/ops.blood` (`+56/-6`) | `fix(ops): align storage aggregation, malformed list markers, and scan inode counts` (`run_storage` uses `logical_entry_indices`; `run_list` backfills `gguf_invalid` & `[malformed]`; `ScanResult.unique_inodes_hashed`) |
| `e38bc3d` | `tests/hash_dedup_tests.blood` (`+126/-4`) | `test(hash_dedup): make non-UTF-8 test APFS-portable and test logical_entry_indices` (adds unconditional `MockNonUtf8ListFs` test, APFS `EINVAL`/`EILSEQ` handling on `Host`, and `logical_entry_indices` parity tests) |
| `fdd27fe` | `tests/discover_tests.blood` (`+155/-0`) | `test(discover): add symlinked-root REG-1/REG-2/OBS-2 and malformed GGUF tests` |
| `63a14b2` | `tests/cli_e2e_tests.blood` (`+329/-0`) | `test(cli): add symlinked-root parity and malformed GGUF E2E regression tests` |

- **GitHub Status:** `origin` retains the same 2 branches (`agent/dev` at `63a14b2`, `agent/qa` at `75726ff`). Issue #1 and PR #2 remain **Closed** (`4` comments total, none posted after `2026-12-28T15:10:37Z`).

### 10.2 Updated Release Verdict (`63a14b2`)

**Verdict: PASS — Approve `v0.1.0` Read-Only Release** *(conditional only on external macOS `15.8.3` confirmation of `63a14b2` + real Ollama `0.40.17` smoke check)*

- Both prior `v0.1.0` blockers from §9 (**`REG-1` HIGH** and **`REG-2` MEDIUM**) are **Verified Fixed** across both the 10-entry Linux repro (`3837` B) and the 26-entry / `2,144,198,788`-B fixture spec under `sym_root -> real_root`, nested 2-hop symlinks (`sym2 -> sym1 -> real`), and symlinked `blobs/` directories, while preserving `QA-020` escape confinement and `QA-005` hard-link separation.
- **`OBS-2`** (`LlamaCpp -> Custom` backing-file `model_name`), **`OBS-3`** (`gguf_invalid` / `[malformed]` in `list` and cold-scan `unique_inodes_hashed`), and **APFS non-UTF-8 test portability** (`tests/hash_dedup_tests.blood`) are verified fixed/addressed in their primary paths.
- The read-only `v0.1.0` safety boundary remains **100% intact** (`snapshot_unchanged: True` across `38` fixture items over all `7` CLI subcommands).
- **Non-Blocking Follow-Up Backlog (`v0.1.x` / `v0.2.0`):** `5` new findings (`QA-030` Medium, `QA-031`–`QA-033` Low, `PERF-1` Info/Low) plus still-open `OBS-1` (Low) and `agent/qa` test-suite sync (`tests/qa_gguf_cli_tests.blood:443–455`, `Random.Fixed`, `MutateOnRead` `max_len`).

### 10.3 Mandatory Post-Fix Symlinked-Root & Open-Item Verification

#### Symlinked-Root Parity (`real_root` vs `sym_root -> real_root`)

| Check / Subcommand | 10-Entry Repro (`real_root` vs `sym_root`) | 26-Entry / `2,144,198,788`-B Spec (`real26` vs `sym26`) | Status |
|---|---|---|---|
| `scan --hash --sha256 --rebuild --json` (`models_found` / `total_bytes`) | `10` / `3837` vs `10` / `3837` | `26` / `2144198788` vs `26` / `2144198788` | **PASS** |
| `scan` `hashed_count` / `unique_inodes_hashed` | `10` / `9` vs `10` / `9` | `26` / `25` vs `26` / `25` | **PASS** |
| `scan` stderr (`unique physical inodes`) | `hashing 9 file(s)` vs `hashing 9 file(s)` | `hashing 25 file(s)` vs `hashing 25 file(s)` | **PASS** |
| `list --json` (`count` / `total_bytes`) | `10` / `3837` vs `10` / `3837` | `26` / `2144198788` vs `26` / `2144198788` | **PASS** |
| `storage --json` (`logical_bytes` == `by_format[0]` == `sum(by_engine)`) | `3837 == 3837 == 3837` (both) | `2144198788 == 2144198788 == 2144198788` (both) | **PASS** |
| `storage --live --json` (`logical_bytes` / `by_format[0]`) | `3837` / `3837` (both) | Parity verified | **PASS** |
| `duplicates --json` (`total_duplicate_files`, groups) | `2` (`1` dup, `1` HL) vs `2` (`1` dup, `1` HL) | `20` vs `20` | **PASS** |
| `duplicates --live --json` (`total_duplicate_files` / `hl_groups`) | `2` / `1` vs `2` / `1` | Parity verified | **PASS** |
| HF `expected_sha256` non-null matching `sha256` | Both (`org/qwen3-gguf` `2fecd672...`, `org/smollm2-gguf` `f0a4e93f...`) | Both HF models non-null | **PASS** |
| `SmolLM2-135M-Instruct-Q8_0` consolidation | `is_symlink: false`, `engine: "Custom"`, `extra_engines: ["LlamaCpp"]`, `model_name: "SmolLM2-135M-Instruct-Q8_0"` | Same consolidated state (`sym26`) | **PASS** |

- **Additional `REG-1` / `REG-2` Edge Cases Verified Under `sym_root` and Nested 2-Hop `sym2 -> sym1 -> real`:**
  - **`QA-020` Escape Confinement:** HF snapshot symlink pointing outside `<repo>/blobs/` (`../../../../outside/<64-hex>`) under `sym_root` returned `"expected_sha256": null` while sibling valid HF entries remained populated (`list --live --engine huggingface`).
  - **Symlinked `blobs/` Directory (`models--org--symblobs/blobs -> ../../ext_blobs`):** Valid `snapshots/main/m.gguf -> ../../blobs/<hex>` populated `"expected_sha256": "f2b1737f986ee5230f9145450958c5e840f20f4161170ea85c0b57b05a01e34f"`, while escape symlink `esc.gguf -> ../../../../outside/<64-hex>` remained `"expected_sha256": null`.
  - **Hard-Link + Symlink Triples (`Custom`-first & `LlamaCpp`-first):** Under both discovery orderings on `sym2`, `a_hl_1.gguf` consolidated with the symlink (`is_symlink: false`, `extra_engines: ["LlamaCpp"]`), `b_hl_2.gguf` stayed separate (`is_symlink: false`), and `hard_linked_groups` accurately grouped `[a_hl_1.gguf, b_hl_2.gguf]`. *(See `QA-033` for the double-symlink-to-hardlinks edge case.)*
  - **Symlink-Only Physical Groups & Broken Symlinks:** Two symlinks to an unscanned external target consolidated into `1` symlink entry (`is_symlink: true`) with `storage.logical_bytes == by_format[0].logical_bytes == sum(by_engine) == 1536` (`unique_physical_bytes: 1216`); broken symlinks were excluded from entries and emitted `Warning` diagnostic `broken_symlink`.

#### Open-Item Status Table (`1b37248` -> `63a14b2`)

| Item | Prior Status (`1b37248`) | Status at `63a14b2` | Verification Evidence |
|---|---|---|---|
| **`REG-1`** (HIGH) | Open (Blocker) | **Verified Fixed** | `src/discover.blood:844–850` resolves `blobs_dir` via `Fs.resolve`; 10-entry, 26-entry, 2-hop `sym2`, symlinked `blobs/`, and `QA-020` escape checks all pass. |
| **`REG-2`** (MEDIUM) | Open (Blocker) | **Verified Fixed** | `src/discover.blood:358–410`, `src/dedup.blood:95–163`, `src/ops.blood:1180–1190` align regular/symlink canonicalization and `storage` aggregation (`10 == 10`, `26 == 26`, `--live` parity, `3837 == 3837`, `2144198788 == 2144198788`). |
| **`OBS-2`** (Low) | Partial (`linked_q8_from_custom`) | **Fixed (Primary) / Asymmetry Remains (`QA-031`)** | `LlamaCpp -> Custom` promotes `"SmolLM2-135M-Instruct-Q8_0"` (`src/discover.blood:321–323`); cross-adapter `HuggingFace`/`LmStudio -> Custom` asymmetry logged as `QA-031`. |
| **`OBS-3`** (Low) | Open (`[malformed]`, inode count) | **Fixed (Primary) / Warm & Legacy Gaps (`QA-030`, `QA-032`)** | `gguf_invalid: true` + `[malformed]` verified on fresh & raw legacy v1 indices (distinct from unparsed GGUF); cold `unique_inodes_hashed` verified (`9` / `25`). Cached re-scan mismatch logged as `QA-030` and incremental `scan --path` diagnostic drop as `QA-032`. |
| **APFS Non-UTF-8 Test** | Failed on APFS (`35/36`) | **Fixed in `dev` (`e38bc3d`) / Open in `agent/qa`** | `tests/hash_dedup_tests.blood:512–580` adds unconditional `MockNonUtf8ListFs` coverage (`M4`) and tolerates `EINVAL`/`EILSEQ`/`.MacOs` on `Host` (`M1`); `tests/qa_gguf_cli_tests.blood:443–455` on `agent/qa` still requires the same update for APFS. |

### 10.4 Gate, Test, Build & Benchmark Verification (`63a14b2`)

#### Compiler, Lint, Test & Build Gates (`63a14b2`)

| Gate | Command | Result | Details / Counts |
|---|---|---|---|
| **Toolchain Pin** | `blood --version` | **PASS** | `blood 0.0.25 (store vintage #e480e909)` (`clang version 21.1.8`) |
| **Type & Effect Check** | `blood check` | **PASS** | `ok: check` (exit `0`) |
| **Linter** | `blood lint` | **PASS** | Exit `0`; `0` errors, `0` warnings, `7` pre-existing `advice` (`6` `lex_stutter_type`, `1` `large_copy_struct`) |
| **Full Test Suite** | `blood test` | **PASS** | `picked=42 executed=42 passed=42 failed=0 skipped=0 refused=0` (includes `non-UTF-8` `2/2`, `M4` `7/7`, VM `3/3`) |
| **VM Property Suite** | `blood test --engine vm -k "(VM)"` | **PASS** | `picked=3 executed=3 passed=3 failed=0` (`cases=8` each for `M1`, `M2`, `M3`) |
| **Phase 0 Suite** | `(cd phase0 && blood check && blood lint && blood test)` | **PASS** | `ok: check` \| `ok: 0 lint findings` \| `picked=19 executed=19 passed=19 failed=0` (incl. `T4/18` VM `cases=8`) |
| **Release Binary** | `blood build modelvault.main --release --opt 3 -o target/modelvault` | **PASS** | `2,095,496` B (`2.00 MiB`); `./target/modelvault --version` -> `0.1.0` |

#### Microbenchmarks (`blood bench`, `-O3`) vs `1b37248` & `docs/PROGRESS.md`

| Kernel | `63a14b2` Median (`p95`) | `63a14b2` Throughput | `63a14b2` RSS | `1b37248` Median / Throughput | `docs/PROGRESS.md` (§3 / §6) |
|---|---|---|---|---|---|
| `bench_blake3_1mb` | `570,038 ns/iter` (`923,252`) | `1,839.5 MB/s` | `3.0 MiB` | `569,618 ns` (`1,840.8 MB/s`) | `587,385 ns` (`1,785.2 MB/s`) |
| `bench_gguf_parse_header` | `18,657 ns/iter` (`28,019`) | `528.3 MB/s` | `2.2 MiB` | `18,927 ns` (`520.7 MB/s`) | `18,839 ns` (`523.2 MB/s`) |
| `bench_index_json_100` | `1,161,913 ns/iter` (`1,428,943`) | `195.0 MB/s` | `2.8 MiB` | `1,112,787 ns` (`201.0 MB/s`) | `1,120,181 ns` (`194.5 MB/s`) |
| `bench_index_json_1000` | `11,674,455 ns/iter` (`15,378,390`) | `194.1 MB/s` | `8.8 MiB` | `11,295,930 ns` (`198.0 MB/s`) | `10,771,771 ns` (`202.3 MB/s`) |
| `bench_sha256_1mb` | `650,481 ns/iter` (`848,507`) | `1,612.0 MB/s` | `2.9 MiB` | `631,746 ns` (`1,659.8 MB/s`) | `633,961 ns` (`1,654.0 MB/s`) |
| `bench_xxh64_1mb` | `85,961 ns/iter` (`132,428`) | `12,198.2 MB/s` | `2.9 MiB` | `85,831 ns` (`12,216.7 MB/s`) | `85,873 ns` (`12,210.8 MB/s`) |

#### End-to-End 8-Metric Suite (`./scripts/bench.sh`, `2026-12-28T16:30:41Z`) vs `1b37248` & `docs/PROGRESS.md`

| Metric | Sub-Metric | `63a14b2` Measured | `1b37248` Measured | `docs/PROGRESS.md` (§4 / §6) |
|---|---|---|---|---|
| **1. Directory Scan** | `1,000` files cold / warm | `34.29 ms` (`29,164.0/s`) / `28.02 ms` (`35,684.0/s`) | `19.80 ms` (`50,515.9/s`) / `19.51 ms` (`51,243.2/s`) | `22.44 ms` / `16.39 ms` |
| | `5,000` files cold / warm | **`130.22 ms`** (`38,397.7/s`) / **`134.72 ms`** (`37,113.9/s`) | `74.58 ms` (`67,040.8/s`) / `71.89 ms` (`69,547.4/s`) | `72.41 ms` / `77.99 ms` |
| | `5,000`-file Max RSS | `14,516 KiB` (`14.18 MiB`) | `12,684 KiB` (`12.39 MiB`) | `13,988 KiB` (`13.66 MiB`) |
| **2. Streaming Hash (`256 MiB`)** | `scan --hash --no-index` | `330.57 ms` (`774.42 MiB/s`) | `324.59 ms` (`788.69 MiB/s`) | `319.31 ms` (`801.74 MiB/s`) |
| | `duplicates --live` (`2x128 MiB`) | `209.62 ms` (`1,221.25 MiB/s`) | `187.30 ms` (`1,366.79 MiB/s`) | `181.78 ms` (`1,408.33 MiB/s`) |
| **3. Peak RSS** | `512 MiB` streaming hash | `646.44 ms` (`792.03 MiB/s`), `4,664 KiB` (`4.55 MiB`) | `653.23 ms`, `4,588 KiB` (`4.48 MiB`) | `616.28 ms`, `4,468 KiB` (`4.36 MiB`) |
| | `5,000` files scan (no hash) | `131.68 ms`, `12,768 KiB` (`12.47 MiB`) | `69.15 ms`, `14,744 KiB` (`14.40 MiB`) | `76.61 ms`, `14,144 KiB` (`13.81 MiB`) |
| **4. Indexing** | `100` entries | `9.15 ms` write / `3.98 ms` load / `116,122 B` | `7.32 ms` / `4.23 ms` / `113,222 B` | `7.55 ms` / `3.07 ms` / `111,772 B` |
| | `1,000` entries | `37.94 ms` write / `19.80 ms` load / `1,158,807 B` | `27.43 ms` / `21.44 ms` / `1,128,807 B` | `27.21 ms` / `20.30 ms` / `1,114,307 B` |
| | `5,000` entries | **`150.38 ms`** write / `73.38 ms` load / `5,800,029 B` | `89.57 ms` / `73.49 ms` / `5,651,679 B` | `89.16 ms` / `78.85 ms` / `5,580,567 B` |
| **5. Large File (`2 GiB` GGUF)** | `inspect --json` | `3.58 ms`, Max RSS `3,692 KiB` (`3.61 MiB`) | `3.57 ms`, Max RSS `3,744 KiB` (`3.66 MiB`) | `3.34 ms`, `3,556 KiB` (`3.47 MiB`) |
| **6. Concurrency (`16x32 MiB`)** | `--concurrency 1` / `4` / `auto` | `759.97 ms` (`1.00x`) / `299.62 ms` (`2.54x`) / `258.68 ms` (`2.94x`) | `730.85 ms` (`1.00x`) / `280.66 ms` (`2.60x`) / `240.62 ms` (`3.04x`) | `640.76 ms` / `279.55 ms` / `225.60 ms` |
| **7. Binary Size** | `--dev` / `--release` / `--opt 3` / stripped | `6,045,984 B` (`5.77 MiB`) / `2,095,496 B` (`2.00 MiB`, all release) | `5,973,528 B` / `2,075,016 B` | `5,756,368 B` / `1,948,040 B` (§4) |
| **8. Startup (`20` runs)** | `--version` / `list --json (10)` | med `1.63 ms` (`1.34`–`2.20`) / med `2.26 ms` (`1.66`–`3.05`) | med `1.44 ms` / med `2.00 ms` | med `1.75 ms` / med `1.90 ms` |

- **Scan Latency Note (`PERF-1`):** `5,000`-file directory scan latency increased from `74.58 ms` cold / `71.89 ms` warm (`1b37248`) to `130.22 ms` cold / `134.72 ms` warm (`63a14b2`, `+75%`/`+87%`), and `5,000`-entry `scan+write_durable` rose from `89.57 ms` to `150.38 ms` (`~11–12 us/entry` + `~29 B/entry` for `"gguf_invalid": false`). This is directly caused by `f1a788d` invoking `std.sys.Fs.resolve` per regular file inside `add_consolidated_entry`.

#### `agent/qa` (`75726ff`) Test Suite Compatibility Against `63a14b2`

- **As-Is (`blood test -k "QA "`):** `picked=19 executed=15 passed=15 failed=0 skipped=0 refused=4` (`3` definitions in `tests/qa_fs_concurrency_tests.blood:213, 411` and `tests/qa_gguf_cli_tests.blood:90` lack the `std.sys.Random` / `Random.Fixed` effect added to `find_duplicates` and `cli.run_args` after `bd89c66`).
- **With `std.sys.Random.Fixed` Wired in a Disposable Copy:** `blood check` -> `ok: check`; `blood test -k "QA "` -> `picked=19 passed=18 failed=1 refused=0`. The single failure (`tests/qa_fs_concurrency_tests.blood:398` in `QA read_at_exact short-read resilience and MutateOnRead on >192 KiB prefilter`) is the expected `QA-003` `MutateOnRead` clamping delta (`src/fs.blood:572–575, 689` clamps `65_540` injected bytes to `max_len = 65_536`).
- **APFS Note:** `tests/qa_gguf_cli_tests.blood:443–455` passed on Linux `tmpfs`, but still calls `open_mode_os` unconditionally with raw `0xFF`/`0xFE` filename bytes on `Host` and remains non-portable on macOS APFS until updated to match `e38bc3d`.

### 10.5 New & Remaining Findings (`QA-030`–`QA-033`, `PERF-1`, `OBS-1`)

#### `QA-030` — `ScanResult.unique_inodes_hashed` vs `hashed_count` Mismatch on Warm/Cached & Partial-Hit `scan --hash`
- **Reviewed Commit:** `63a14b2` (`36fdd1c`)
- **Severity:** Medium
- **Affected Files & Functions:** `src/ops.blood` (`run_scan_body`, lines `502–503, 554–556, 592–596, 702`)
- **Reproduction Steps:** Scan a directory containing `ok.gguf`, hard-linked `ok_hl.gguf` (shared inode), and `malformed.gguf` (`3` logical entries, `2` unique physical inodes) twice with `modelvault scan --hash --sha256`, then add `new_one.gguf` and scan a third time.
- **Expected Behavior:** `hashed_count` and `unique_inodes_hashed` refer to a consistent population (either both count entries/inodes hashed on disk in the current run, or both count entries/inodes with valid hashes, with cached counts separated explicitly).
- **Actual Behavior:** Cached hits increment `hashed_count += 1` (`src/ops.blood:554–556`) while `unique_inodes_hashed` is only incremented inside the disk-hashing block (`592–596`):
  - Cold (`--rebuild`): `hashed_count: 3, unique_inodes_hashed: 2` (`Hashed: 3 (2 unique on disk)`)
  - Warm / cached second run: **`hashed_count: 3, unique_inodes_hashed: 0`** (`Hashed: 3 (0 unique on disk)`)
  - Partial cache hit (+1 new file `new_one.gguf`): **`hashed_count: 4, unique_inodes_hashed: 1`** (`Hashed: 4 (1 unique on disk)`)
- **Proposed Fix:** Track unique physical inodes for cached-hit entries as well (or separate `newly_hashed_count` / `cached_hash_count` so `hashed_count` and `unique_inodes_hashed` always measure the same set).
- **Verification Status:** Open (Reproduced empirically & by code audit).

#### `QA-031` — `promote_regular_over_symlink` Cross-Adapter `model_name` Asymmetry
- **Reviewed Commit:** `63a14b2` (`f1a788d`)
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`merge_entry`, lines `266–268`; `promote_regular_over_symlink`, lines `321–323`; `resolve_roots`, lines `440–508`)
- **Reproduction Steps:** Configure both `huggingface`/`lmstudio` and `custom_dirs` (or `--path`) so a `HuggingFace` (`org/x`) or `LmStudio` (`org/lms-repo`) symlink resolves to a regular `.gguf` file also discovered under `custom_dirs` (which runs later in `resolve_roots` order: `Ollama -> LmStudio -> HuggingFace -> LlamaCpp -> Custom`).
- **Expected Behavior:** Promoting the regular backing file preserves structured repository `model_name` values (`HuggingFace`, `LmStudio`, `Ollama`), replacing filename-derived names only when `existing.engine` is filename-derived (`LlamaCpp` / `Custom`).
- **Actual Behavior:** `promote_regular_over_symlink` unconditionally replaces `existing.model_name` when `!incoming.model_name.is_empty()` (`src/discover.blood:321–323`), clobbering `"org/x"` with `"5385cf8b..."` / `"arbitrary_backing_name"` and `"org/lms-repo"` with `"lms_backing"` (while `merge_entry` at `266–268` keeps `existing.model_name` when `Custom` runs first).
- **Proposed Fix:** Restrict `existing.model_name = incoming.model_name.clone()` in `promote_regular_over_symlink` to cases where `existing.model_name.is_empty()` or `existing.engine` is filename-derived (`LlamaCpp`, `Custom`).
- **Verification Status:** Open (Reproduced empirically & by code audit).

#### `QA-032` — Incremental `scan --path` Drops Legacy v1 `malformed_gguf` Diagnostics (+ Dead `run_duplicates` Loop & Test Gap)
- **Reviewed Commit:** `63a14b2` (`36fdd1c`, `63a14b2`)
- **Severity:** Low
- **Affected Files & Functions:** `src/ops.blood` (`run_scan_body`, lines `500, 629–658`; `run_duplicates`, lines `897–916`); `tests/cli_e2e_tests.blood:868–909`
- **Reproduction Steps:** On a legacy pre-`5c9976a` v1 JSON index (omitting `"gguf_invalid"` on entries, containing `"malformed_gguf"` in `diagnostics`), run `modelvault scan --path <other_dir>` (without `--rebuild`) followed by `modelvault list --json`.
- **Expected Behavior:** Preserved entries outside the newly scanned `--path` retain their `malformed_gguf` diagnostic / `gguf_invalid: true` state.
- **Actual Behavior:** `run_scan_body` copies `prev_idx.entries` outside `disc.roots` (`src/ops.blood:629–658`, where deserialized `gguf_invalid` defaults to `false`) without backfilling `gguf_invalid` from `prev_idx.diagnostics`, and overwrites `diagnostics` with only the new scan's diagnostics (`[]`). Empirically, `malformed.gguf` flipped back to `gguf_invalid: false` and lost `[malformed]` in human `list`. *(Additionally, `run_duplicates` at `src/ops.blood:897–916` runs the same `malformed_gguf` backfill loop even though `DuplicatesResult` / `DuplicateMember` never consumes `gguf_invalid`, and `tests/cli_e2e_tests.blood:868–909` tests legacy backfill via `save_index` which already emits `"gguf_invalid": false` rather than a raw v1 JSON string omitting the field.)*
- **Proposed Fix:** Backfill `gguf_invalid` from `prev_idx.diagnostics` (and preserve `prev_idx.diagnostics` for unrescanned roots) before merging `prev_idx.entries` in `run_scan_body`; remove the dead `gguf_invalid` loop in `run_duplicates`; test raw pre-`5c9976a` JSON omitting `"gguf_invalid"`.
- **Verification Status:** Open (Reproduced empirically & by code audit).

#### `QA-033` — Double-Symlink-to-Hardlinks (`s1 -> hl1`, `s2 -> hl2`) Omits `extra_engines` on `hl2`
- **Reviewed Commit:** `63a14b2` (`f1a788d`)
- **Severity:** Low
- **Affected Files & Functions:** `src/discover.blood` (`add_consolidated_entry`, lines `374–381`)
- **Reproduction Steps:** Create hard-linked `custom/hl1.gguf` and `custom/hl2.gguf`, plus two earlier-adapter symlinks `llamacpp/s1.gguf -> ../custom/hl1.gguf` and `llamacpp/s2.gguf -> ../custom/hl2.gguf`.
- **Expected Behavior:** Both `hl1.gguf` and `hl2.gguf` reflect `extra_engines: ["LlamaCpp"]` (since distinct `LlamaCpp` symlinks target each hard link), while `HardLinkedGroup` keeps `hl1.gguf` and `hl2.gguf` separate.
- **Actual Behavior:** `HardLinkedGroup` accurately keeps `hl1.gguf` and `hl2.gguf` separate, **but** `by_symlink_inode` (`src/discover.blood:374–381`) matches `s2.gguf` to `s1.gguf`'s target inode before `Custom` is scanned and returns early without inserting `by_canon[real/custom/hl2.gguf]`, leaving `hl1.gguf` with `extra_engines: ["LlamaCpp"]` and `hl2.gguf` with `extra_engines: []`.
- **Proposed Fix:** Record `s2.gguf`'s canonical target path in `by_canon` (or consolidate symlink-to-regular targets by canonical path rather than shared inode across distinct target paths) so `hl2.gguf` receives `extra_engines: ["LlamaCpp"]`.
- **Verification Status:** Open (Reproduced empirically & by code audit).

#### `PERF-1` — `Fs.resolve` Per Regular File in `add_consolidated_entry` Increases 5,000-File Scan Latency by +75%–87%
- **Reviewed Commit:** `63a14b2` (`f1a788d`)
- **Severity:** Info / Low *(Performance)*
- **Affected Files & Functions:** `src/discover.blood` (`add_consolidated_entry`, lines `358–362`); `docs/PROGRESS.md`
- **Observation:** Calling `std.sys.Fs.resolve(entry.path)` (`realpath(3)`) for every regular model file incurs `O(N * path_depth)` syscalls, raising `./scripts/bench.sh` `5,000`-file scan latency from `74.58 ms` cold / `71.89 ms` warm (`1b37248`) to `130.22 ms` / `134.72 ms` (`63a14b2`) and `5,000`-entry `scan+write_durable` from `89.57 ms` to `150.38 ms` (see §10.4).
- **Recommendation:** If optimizing in `v0.1.x`, cache `Fs.resolve(parent_dir)` per directory (since regular files cannot themselves be symlinks, `join(resolved_parent, filename)` avoids redundant per-file `realpath` walks) and refresh `docs/PROGRESS.md` scan baselines.
- **Verification Status:** Open (Measured via `./scripts/bench.sh`).

#### `OBS-1` (Still Open) — `doctor` `disk_space` Path-Only Deduplication vs `storage.disks[]` `st.dev`
- **Reviewed Commit:** `63a14b2` (`src/ops.blood:1789–1793` vs `1127–1148`)
- **Severity:** Low
- **Verification Status:** Confirmed still open at `63a14b2`: `doctor --json` emits `6` `disk_space` checks while `storage --json` deduplicates `disks[]` to `1` disk on `tmpfs`.

### 10.6 Regression & Read-Only Safety Boundary (`63a14b2`)

- **`BUG-4` (Qwen3 KV Cache):** `inspect .../qwen3-4b.gguf --ctx 40960 --json` (`rc=0`) reports `kv_cache_bytes: 4697620480` (`4,697,620,480`) and `kv_cache_exact: true`.
- **SHA-256 Parity:** `10/10` entries in `list --json` matched Python `hashlib.sha256` (`0` mismatches).
- **`verify --all --json` & Tampered HF Blob:**
  - 10-entry fixture with `malformed.gguf`: exits `1`, `checked: 10, ok: 9, gguf_invalid: 1`.
  - After tampering 6 bytes inside HF `qwen3-4b.gguf` blob: `verify .../qwen3-4b.gguf --json` exits `1`, `modified: 1, hash_mismatch: 1`, reporting both BLAKE3 mismatch and `"SHA-256 mismatch against expected digest"`.
- **Read-Only Safety Boundary:** Pre/post `(type, st_ino, st_size, st_mtime_ns, sha256/readlink)` snapshots across all `38` fixture items before and after all `7` CLI subcommands (`scan`, `list`, `duplicates`, `storage`, `inspect`, `verify`, `doctor`) confirmed `snapshot_unchanged: True (items=38)`.

---

## 11. `v0.1.x` Remediation & Performance Audit (`agent/dev` @ `b910a03`, `63a14b2..b910a03`)

**Reviewed Milestone:** ModelVault `v0.1.x` (Read-Only Core — QA Follow-Up Remediation & Discovery Performance, explicitly marked **`ready_for_QA`** in `docs/HANDOFF.md:5` — **NOT release-approved**, pending external **`QA-023`** macOS Sequoia + real Ollama `0.40.17` smoke check).  
**Reviewed Range:** `63a14b2..b910a03` (`6` remediation/doc commits touching `11` files, `+1825/-168`; production code changes strictly in `src/discover.blood` and `src/ops.blood`; fixed target `HEAD` `b910a033b7399028e1130514f8392035c01b794f`).  
**Date (UTC):** `2026-12-29`

### 11.1 Target, Environment, Git & GitHub State (`R1`, `R3`)

- **Host OS & Hardware:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `AMD Ryzen 5 3500U with Radeon Vega Mobile Gfx (8 logical cores)`, `6.73 GiB RAM`, `/tmp` (`tmpfs`, `st.dev=97`), `/dev/shm` (`tmpfs`, `st.dev=94`), `/workspace` (`ext4`).
- **Pinned Compiler & C Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`$HOME/.blood/bin/blood`), `clang version 21.1.8`, `blood-lint.json` (`{"lexicon": true}`).
- **Isolated Target Checkout & Workspaces:**
  - Target checkout: `/tmp/mv-qa-b910a03-fs8V62` (detached `HEAD` at `b910a033b7399028e1130514f8392035c01b794f`).
  - Empirical CLI/adversarial workspace: `/tmp/mv-qa-chal-aDP7lC` (cleaned up on exit) with isolated `HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `--config`, and `--index`.
  - QA archival worktree: `/workspace/modelvault-qa` (`agent/qa` at `e928b0d74528e236c73646aece8da5fec02677da`, branched off `bd89c66`). Real `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, `/workspace/modelvault` (`agent/dev`), and `main` remained completely untouched.
- **Remote Sync (`git fetch --all --prune` & `git ls-remote origin`):**
  - `HEAD` -> `b910a033b7399028e1130514f8392035c01b794f`
  - `refs/heads/agent/dev` -> `b910a033b7399028e1130514f8392035c01b794f`
  - `refs/heads/agent/qa` -> `e928b0d74528e236c73646aece8da5fec02677da`
  - `refs/pull/2/head` -> `540e24aa20c2a2bc140a5183fc7ca7bf70dd8005`
  - Confirmed `docs/HANDOFF.md:5` marks `v0.1.x` `ready_for_QA (NOT release-approved — pending external QA-023 macOS Sequoia + real Ollama 0.40.17 check)`.
- **GitHub REST API State (`curl -4 --connect-timeout 3 --retry 3` against `api.github.com/repos/LegioN2004/ModelVault/...`):**
  - **Branches (`2`):** `agent/dev` (`b910a033b7399028e1130514f8392035c01b794f`, `protected=false`), `agent/qa` (`e928b0d74528e236c73646aece8da5fec02677da`, `protected=false`).
  - **Issues (`0` open; `2` total incl. PR):** Issue `#1` (`'QA Review (bd89c66): v0.1.0 hardening findings & v0.2.0 pre-implementation audit'`) `state=closed` (`created_at=2026-12-28T10:55:53Z`, `closed_at=2026-12-28T15:10:35Z`).
  - **Pull Requests (`0` open; `1` total):** PR `#2` (`'qa: independent verification tests, QA-REPORT, and dev handoff (bd89c66)'`) `state=closed`, `merged_at=null` (`created_at=2026-12-28T10:56:07Z`, `closed_at=2026-12-28T15:10:37Z`).
- **Commits Under Review (`63a14b2..b910a03`):**

| Commit | Files (`diffstat`) | Summary |
|---|---|---|
| `6e468d8` | `src/discover.blood` (`+103` lines changed), `tests/discover_tests.blood` (`+561`) (`2 files, +637/-27`) | `fix(discover): preserve structured names, hardlink extra_engines, and cache parent dir resolve` (`QA-031`, `QA-033`, `PERF-1`) |
| `21927a8` | `src/ops.blood` (`148` lines changed), `tests/cli_e2e_tests.blood` (`+660`) (`2 files, +771/-37`) | `fix(ops): unify scan --hash inode counts, preserve legacy diagnostics, and dedup doctor disk_space` (`QA-030`, `QA-032`, `OBS-1`) |
| `70761ec` | `docs/ROADMAP.md` (`+194/-42`) | `docs(roadmap): audit full spec gaps and record v0.1.x through v0.3.0+ milestones` |
| `5115065` | `AGENTS.md`, `README.md`, `docs/DECISIONS.md`, `docs/REQUIREMENTS.md` (`+60/-24`) | `docs(decisions,requirements,readme,agents): add ADR-007 and sync v0.1.x traceability and test map` |
| `a4803b3` | `docs/PROGRESS.md` (`+70/-1`) | `docs(progress): record v0.1.x QA remediation, verification gates, and benchmarks` |
| `b910a03` | `docs/HANDOFF.md` (`+93/-37`) | `docs(handoff): mark v0.1.x ready_for_QA and preserve pending macOS Ollama QA-023 check` |

### 11.2 Milestone Verdict & Acceptance-Criteria Checklist

- **Milestone Verdict:** **`PASS`** — Linux `v0.1.x` remediation, performance optimization, and canonical/adversarial gates are **verified** at `b910a03` (**NOT release-approved** pending external **`QA-023`** macOS Sequoia `aarch64-apple-darwin` + real Ollama `0.40.17` smoke check; non-blocking **`QA-034` Medium** logged for incremental `scan --path <symlinked_dir>`).

| Criterion / ID | Scope / Contract Verified | Status | Evidence Summary |
|---|---|---|---|
| **`QA-030`** | `record_hashed_entry` + `counted_inodes` across cold/warm/partial-hit/upgrade/non-hash/`MutateOnRead` | **`PASS`** | `src/ops.blood:456-471, 536-641`; CLI cold `3/2`, warm `3/2`, +hardlink `4/2`, +distinct `5/3`, plain `scan` `0/0` preserving digests, `--sha256` upgrade `5/3`, symlink+hardlink `2/1`; `qa_v01x_tests.blood` (`MutateOnRead` & `.None` fallback) `2/2` pass. |
| **`QA-031`** | `has_structured_model_name` & `promote_regular_over_symlink` (`Ollama`/`LmStudio`/`HF` vs `LlamaCpp`/`Custom`) | **`PASS`** | `src/discover.blood:303-305, 358-398`; CLI & `qa_v01x_tests.blood` confirm `Ollama` (`manifests/` & `manifests-v2/`), `LmStudio`, and `HuggingFace` structured names/tags/hashes survive regular promotion, `LlamaCpp -> Custom` updates stem, and 3-way chains consolidate. |
| **`QA-032`** | Incremental `scan --path` legacy diagnostic retention, `gguf_invalid` backfill, prefix-collision safety, dead loop removed | **`PASS`** | `src/ops.blood:439-454, 653-709, 943-956`; raw v1 JSON omitting `"gguf_invalid"` shows `[malformed]` in `list`, preserves `malformed_gguf` across `scan --path root_b` & `root_a_other`, keeps `ScanResult.diagnostics` scoped, and removes dead `run_duplicates` loop. |
| **`QA-033`** | Double-symlink-to-hardlinks (`s1 -> hl1`, `s2 -> hl2`) consolidation & `extra_engines` preservation | **`PASS`** | `src/discover.blood:287-301, 401-460`; `by_symlink_inode` removed; `hl1` & `hl2` both register `is_symlink: false`, `extra_engines: ["LlamaCpp"]`, and collapse into `1` `HardLinkedGroup` (`0` recoverable bytes); chained `s1 -> s2 -> hl1` works. |
| **`PERF-1`** | Scan-scoped `dir_resolve_cache`, `O(dirs)` `Fs.resolve`, `..`/fault/`ENOTSUP` fallbacks, `QA-020` & honest `PROGRESS.md` | **`PASS`** | `src/discover.blood:291, 307-356, 419-424, 877-907`; `QaResolveProbe` confirms `<= 4` `Fs.resolve` calls across `40+` regular files in `2` dirs (`O(dirs)`); `bench.sh` `5,000`-file latency improved `130.22/134.72 ms -> 90.24/91.61 ms`; `docs/PROGRESS.md:204-206` avoids fabricated speedups. |
| **`OBS-1`** | `doctor` `disk_space` `st.dev` deduplication, `NotFound`-only ancestor walk, `FaultFs Denied` halt, `MemFs dev==0` | **`PASS`** | `src/ops.blood:1158-1221, 1861-1909`; `/tmp` (`dev=97`) + 2 roots + non-existent `--index` parent emits `1` `disk_space` check; `/tmp` + `/dev/shm` (`dev=94`) emits `2`; `qa_v01x_tests.blood` verifies `Denied` halt & `MemFs` path retention. |
| **Toolchain, Pure Blood & Zero FFI (`R1`)** | `blood 0.0.25 (#e480e909)`, `caps`, zero `pkg/*`, zero `ffi`/`extern`, `docs/BLOOD-RESEARCH.md` | **`PASS`** | `package.blood` & `phase0/package.blood` pin `0.0.25` with zero external deps/FFI; `blood-lint.json` `{"lexicon": true}`; static audit confirms `100%` pure Blood core. |
| **Read-Only Safety Boundary (`R2`, `R3`)** | Zero deletes/renames/links on model paths; `share`/`rollback`/`move` absent | **`PASS`** | `src/*.blood` writes/unlinks scoped strictly to `index.json`, `index.json.lock`, and sibling temp artifacts (`src/index.blood:231, 283, 293, 369`); pre/post 12-item snapshot across all 7 CLI commands `snapshot_identical=True`. |
| **Disclaimers & Synthetic Isolation (`R3`)** | Pre-alpha `0.0.25` & non-cryptographic digest disclaimers; isolated synthetic test/bench fixtures | **`PASS`** | Verified in `README.md:8-10`, `AGENTS.md:69-73`, `src/ops.blood:1917` (`doctor` `runtime_capabilities`), `tests/*.blood`, `phase0/tests/*.blood`, and `scripts/bench.sh`. |
| **CLI, JSON & Exit Codes (`R2`)** | All 7 subcommands, pre/post global flags, RFC 8259 `stdout` JSON (`schema_version: 1`), `0`/`1`/`2` exit codes, empty-arg rejection | **`PASS`** | Empirical probes across all 7 subcommands, `-q`, `--index ""`, `--config ""`, `scan --path ""`, `verify ""`, `verify <target> --all`, invalid `--ctx`/`--kv-bits`/`--batch`/`--engine`/`--sort`, and `--unknown-flag-xyz` (`rc=2`). |
| **R2 Regressions & Adversarial Matrix** | Shards, multi-engine, XXH64 collision, hardlinks/symlinks/ELOOP/DAG/2 GiB sparse, `storage`, 4-way concurrency, mid-scan mutation, malformed GGUF, Qwen3 KV, `verify` & SHA-256 parity | **`PASS`** | `44/44` live CLI probes + `61/61` workspace tests + `19/19` Phase 0 tests pass (see §11.3 & §11.4). |
| **`docs/ROADMAP.md` Spec Gap Audit (`R4`)** | `v0.1.x` remediation checkpoint vs full spec, deferred `v0.2.0` dedup & `v0.3.0+` inference benchmarks, measurable gates | **`PASS`** | Verified `docs/ROADMAP.md:10, 15-17, 111-118`, `docs/DECISIONS.md` (`ADR-007`), `docs/REQUIREMENTS.md`, `docs/PROGRESS.md`, and `docs/HANDOFF.md` (`ready_for_QA != release-approved`). |
| **External Platform Gate (`QA-023`, `R3`)** | macOS Sequoia `aarch64-apple-darwin` build + smoke test against real Ollama `0.40.17+` `manifests-v2/` | **`BLOCKED` / `NOT TESTED`** | QA executed solely on Linux `x86_64` WSL2; macOS hardware & real Ollama `0.40.17` unavailable in this environment. Blocks final release approval. |
| **Cross-Arch Builds (`R3`)** | `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin`, `x86_64-apple-darwin` builds/tests | **`NOT TESTED`** | Built and tested exclusively on `x86_64-unknown-linux-gnu` (WSL2). |

### 11.3 Canonical Gates, Independent QA Suite (`tests/qa_v01x_tests.blood`) & Benchmark Evidence

All compilation, `blood check`, `blood lint`, `blood test`, and benchmark commands ran strictly inside `/tmp/mv-qa-b910a03-fs8V62` (`b910a03`) on idle hardware (`export PATH="$HOME/.blood/bin:$PATH"`):

| Gate | Exact Command | Exit | Exact Output / Evidence |
|---|---|---|---|
| **Compiler Pin** | `blood --version` | `0` | `blood 0.0.25 (store vintage #e480e909)` |
| **Phase 0 Suite** | `(cd phase0 && blood check && blood lint && blood test)` | `0` | `ok: check` \| `ok: 0 lint findings` \| `phase0.tests.T4/18 property probe on Tape (VM)` `pass cases=8` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` (`18` native + `1` vm) |
| **Package Load** | `blood load .` | `0` | `ok: load` |
| **Type & Effect Check** | `blood check` | `0` | `ok: check` |
| **Linter** | `blood lint` | `0` | `0` errors, `0` warnings, `7` pre-existing `src/` `advice` findings (`DedupReport` `src/dedup.blood:9:1`, `GgufInspectResult` `src/gguf.blood:33:1`, `GgufSource` `src/gguf.blood:38:1`, `HashDigest` `src/hash.blood:12:1`, `MemoryEstimate` `src/model.blood:354:1`, `ModelEntry` `src/model.blood:365:1`, `ModelFormat` `src/model.blood:34:1`); **`0` findings in `tests/qa_v01x_tests.blood`** |
| **Builder Test Suite** | `blood test` / `blood test --list` | `0` | `ok listed=0 picked=54 executed=54 passed=54 failed=0 skipped=0 refused=0` (`50` native + `4` vm) |
| **VM Property Suite** | `blood test --engine vm -k "(VM)"` | `0` | `M1`, `M2`, `M3` `pass cases=8` each; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| **Independent QA Suite** | `blood test -k "QA-v01x"` | `0` | `ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0` (all `7` native tests in `tests/qa_v01x_tests.blood`) |
| **Combined Workspace Suite** | `blood test` *(with `tests/qa_v01x_tests.blood`)* | `0` | `ok listed=0 picked=61 executed=53 passed=61 failed=0 skipped=0 refused=0 cached=8` (`54` builder + `7` `QA-v01x`) |
| **Release Binary** | `blood build modelvault.main --release --opt 3 -o target/modelvault && ./target/modelvault --version` | `0` | `ok: built modelvault.main.main -> target/modelvault` (`2,115,976` B / `2.02 MiB`); `--version` -> `0.1.0` |
| **Microbenchmarks** | `blood bench` | `0` | `bench: 6 benchmarks (-O3)` (all 6 `needs`-free kernels pass; see table below) |
| **End-to-End Suite** | `./scripts/bench.sh` | `0` | All 8 isolated `tmpfs` metrics pass (see table below) |

- **Independent QA Test File (`tests/qa_v01x_tests.blood`) — Archival vs. Execution Boundary:**
  - `tests/qa_v01x_tests.blood` (`1,149` lines, SHA-256 `f7d6078db1c2364d2e95281594921c90f2aa1981bf3231832d1783f9c5a8881d`) uses strictly `priv` helpers (`qa_v01x_*`, `QaResolveProbe`, `QaZeroInodeFs`) on isolated `TempDir`, `MemFs`, `FaultFs`, `Env.Test`/`Env.Empty`, and `StorageInfo.Fixed`/`Host` without copying builder helpers or fixtures.
  - Because `agent/qa` (`/workspace/modelvault-qa`) remains branched off `bd89c66` per `R4`'s no-merge rule while `tests/qa_v01x_tests.blood` exercises `b910a03` APIs, `blood check`/`blood test` were executed strictly inside `/tmp/mv-qa-b910a03-fs8V62` (`b910a03`) and **not** in `/workspace/modelvault-qa` (`bd89c66` base); `/workspace/modelvault-qa/tests/qa_v01x_tests.blood` is archived byte-for-byte (`cmp` exit `0`, identical SHA-256) for `v0.2.0` rebase alongside `tests/qa_fs_concurrency_tests.blood` and `tests/qa_gguf_cli_tests.blood`.
  - **7 Passing `QA-v01x` Tests (`blood test -k "QA-v01x"`):**
    1. `modelvault.tests.QA-v01x QA-030 scan hash cold warm partial-hit non-hash reset and sha256 upgrade`
    2. `modelvault.tests.QA-v01x QA-030 FaultFs MutateOnRead exclusion, symlink+hardlink consolidation, and zero-inode fallback`
    3. `modelvault.tests.QA-v01x QA-031 promote_regular_over_symlink structured names across Ollama, LmStudio, HF, LlamaCpp, and 3-way chain`
    4. `modelvault.tests.QA-v01x QA-032 raw legacy v1 JSON omitting gguf_invalid across list, incremental scan, prefix collision, and duplicates`
    5. `modelvault.tests.QA-v01x QA-033 double-symlink-to-hardlinks, chained symlinks, same-target symlinks, and dedup collapse`
    6. `modelvault.tests.QA-v01x PERF-1 independent resolve probe O(dirs), HF blobs reuse, dotdot fallback, between-scan swap, transient fault, MemFs ENOSYS, and QA-020`
    7. `modelvault.tests.QA-v01x OBS-1 doctor disk_space deduplication, FaultFs Denied ancestor halt, and MemFs dev==0 retention`

#### Microbenchmarks (`blood bench`, `-O3`) vs `docs/PROGRESS.md` & `63a14b2`

| Kernel | `b910a03` Median (`p95`) | `b910a03` Throughput | `b910a03` RSS | `docs/PROGRESS.md` (§8) | `63a14b2` (§10.4) |
|---|---|---|---|---|---|
| `bench_blake3_1mb` | `552,102 ns/iter` (`578,295`) | `1,899.2 MB/s` | `2.9 MiB` | `556,948 ns` (`1,882.7 MB/s`) | `570,038 ns` (`1,839.5 MB/s`) |
| `bench_gguf_parse_header` | `18,021 ns/iter` (`24,625`) | `546.9 MB/s` | `2.2 MiB` | `18,026 ns` (`546.8 MB/s`) | `18,657 ns` (`528.3 MB/s`) |
| `bench_index_json_100` | `1,092,107 ns/iter` (`1,718,753`) | `207.4 MB/s` | `2.7 MiB` | `1,077,058 ns` (`210.3 MB/s`) | `1,161,913 ns` (`195.0 MB/s`) |
| `bench_index_json_1000` | `11,069,179 ns/iter` (`15,400,973`) | `204.7 MB/s` | `8.8 MiB` | `11,207,070 ns` (`202.2 MB/s`) | `11,674,455 ns` (`194.1 MB/s`) |
| `bench_sha256_1mb` | `645,200 ns/iter` (`700,021`) | `1,625.2 MB/s` | `2.9 MiB` | `614,405 ns` (`1,706.7 MB/s`) | `650,481 ns` (`1,612.0 MB/s`) |
| `bench_xxh64_1mb` | `86,151 ns/iter` (`136,461`) | `12,171.3 MB/s` | `2.9 MiB` | `84,462 ns` (`12,414.8 MB/s`) | `85,961 ns` (`12,198.2 MB/s`) |

#### End-to-End 8-Metric Suite (`./scripts/bench.sh`, `tmpfs`) vs `docs/PROGRESS.md` (`2026-12-29T07:10:37Z`) & `63a14b2`

| Metric | Sub-Metric | `b910a03` Measured (QA) | `docs/PROGRESS.md` (§8) | `63a14b2` (§10.4) |
|---|---|---|---|---|
| **1. Directory Scan** | `1,000` files cold / warm | `26.15 ms` (`38,242.1/s`) / `21.50 ms` (`46,509.7/s`) | `25.06 ms` / `21.12 ms` | `34.29 ms` / `28.02 ms` |
| | `5,000` files cold / warm | **`90.24 ms`** (`55,409.6/s`) / **`91.61 ms`** (`54,581.0/s`) | `87.88 ms` / `106.17 ms` | `130.22 ms` / `134.72 ms` |
| | `5,000`-file Max RSS | `14,328 KiB` (`13.99 MiB`) | `15,148 KiB` (`14.79 MiB`) | `14,516 KiB` (`14.18 MiB`) |
| **2. Streaming Hash (`256 MiB`)** | `scan --hash --no-index` | `312.47 ms` (`819.27 MiB/s`) | `305.68 ms` (`837.48 MiB/s`) | `330.57 ms` (`774.42 MiB/s`) |
| | `duplicates --live` (`2x128 MiB`) | `231.49 ms` (`1,105.90 MiB/s`) | `357.91 ms` (`715.26 MiB/s`) | `209.62 ms` (`1,221.25 MiB/s`) |
| **3. Peak RSS** | `512 MiB` streaming hash | `632.48 ms` (`809.51 MiB/s`), `4,552 KiB` (`4.45 MiB`) | `630.04 ms`, `4,628 KiB` (`4.52 MiB`) | `646.44 ms`, `4,664 KiB` (`4.55 MiB`) |
| | `5,000` files scan (no hash) | `93.87 ms`, `15,056 KiB` (`14.70 MiB`) | `92.06 ms`, `15,960 KiB` (`15.59 MiB`) | `131.68 ms`, `12,768 KiB` (`12.47 MiB`) |
| **4. Indexing** | `100` entries | `8.97 ms` write / `3.47 ms` load / `116,122 B` | `9.45 ms` / `3.78 ms` / `116,222 B` | `9.15 ms` / `3.98 ms` / `116,122 B` |
| | `1,000` entries | `31.50 ms` write / `18.86 ms` load / `1,157,807 B` | `29.27 ms` / `16.99 ms` / `1,159,807 B` | `37.94 ms` / `19.80 ms` / `1,158,807 B` |
| | `5,000` entries | `114.14 ms` write / `70.18 ms` load / `5,796,893 B` | `111.53 ms` / `75.84 ms` / `5,805,029 B` | `150.38 ms` / `73.38 ms` / `5,800,029 B` |
| **5. Large File (`2 GiB` GGUF)** | `inspect --json` | `3.23 ms`, Max RSS `3,908 KiB` (`3.82 MiB`) *(1,120 B read)* | `3.49 ms`, `3,776 KiB` (`3.69 MiB`) | `3.58 ms`, `3,692 KiB` (`3.61 MiB`) |
| **6. Concurrency (`16x32 MiB`)** | `--concurrency 1` / `4` / `auto` | `628.56 ms` (`1.00x`) / `256.40 ms` (`2.45x`) / `224.95 ms` (`2.79x`) | `630.76 ms` / `302.15 ms` / `222.56 ms` | `759.97 ms` / `299.62 ms` / `258.68 ms` |
| **7. Binary Size** | `--dev` / `--release` / `--opt 3` / stripped | `6,084,576 B` (`5.80 MiB`) / `2,115,976 B` (`2.02 MiB`, all release) | `6,084,576 B` / `2,115,976 B` | `6,045,984 B` / `2,095,496 B` |
| **8. Startup (`20` runs)** | `--version` / `list --json (10)` | med `1.54 ms` (`1.38`–`2.20`) / med `1.77 ms` (`1.61`–`2.00`) | med `1.48 ms` / med `1.88 ms` | med `1.63 ms` / med `2.26 ms` |

- **`PERF-1` Verification:** `5,000`-file scan latency improved from `130.22 ms` cold / `134.72 ms` warm (`63a14b2`) to `90.24 ms` cold / `91.61 ms` warm (`b910a03`, and `5,000`-entry `scan+write_durable` improved from `150.38 ms` to `114.14 ms`). Independent `QaResolveProbe` confirms `O(dirs)` `Fs.resolve` reuse (`<= 4` calls across `40+` regular files in `2` directories, including symlinked parent dirs and Hugging Face `blobs/`), while `docs/PROGRESS.md:204-206` honestly documents the `tmpfs` comparison without claiming a fixed wall-clock speedup factor.

### 11.4 Empirical CLI & Adversarial Verification (`44/44` Probes + Read-Only Snapshot Parity)

All `44/44` live CLI and adversarial probes against `/tmp/mv-qa-b910a03-fs8V62/target/modelvault` (`0.1.0`) passed inside isolated `/tmp/mv-qa-chal-aDP7lC`:

| Probe Area | Scenarios & Verified Behaviour | Outcome |
|---|---|---|
| **`QA-030` (`scan --hash`/`--sha256`)** | Cold `3/2`, warm `3/2`, +hardlink `4/2`, +distinct `5/3`, plain `scan` `0/0` (preserving digests matching Python `hashlib.sha256`), `--sha256` upgrade `5/3`, symlink+hardlink overlap `2/1`. | **PASS** |
| **`QA-031` (`promote_regular_over_symlink`)** | `Ollama` (`manifests-v2/` & `manifests/`), `LmStudio` (`acme/tiny-llm`), and `HuggingFace` (`orgx/repoy`) preserve structured names, tags, and `expected_sha256` over `Custom`; `LlamaCpp -> Custom` updates stem (`actual_custom_stem`); 3-way `symlink1 -> symlink2 -> regular` & `HF` regular vs `Custom` symlink `merge_entry` consolidate cleanly. | **PASS** |
| **`QA-032` (v1 Legacy Index & Incremental `scan --path`)** | Raw pre-`5c9976a` v1 `index.json` omitting `"gguf_invalid"` shows `[malformed]` (`gguf_invalid: true`) in `list`; incremental `scan --path root_b` scopes `ScanResult.diagnostics` to `root_b` while retaining `root_a/bad.gguf` `malformed_gguf`; `scan --path root_a_other` avoids prefix collision (`retained_root_a_diags=1`); `scan --path root_a` replaces/clears stale diagnostic; `duplicates --json` exits `0`. | **PASS** |
| **`QA-033` (Double-Symlink-to-Hardlinks)** | Promoted (`s1 -> hl1`, `s2 -> hl2` + `Custom`): `2` entries (`is_symlink: false`, `extra_engines: ["LlamaCpp"]`), `1` `HardLinkedGroup`, `0` `DuplicateGroup`, `total_recoverable_bytes=0`, `storage` (`4512` physical / `9024` logical / `4512` saved) consistent; chained (`s1 -> s2 -> hl1`, `s3 -> hl2`) promotes both; unpromoted (`Custom` unscanned) keeps `2` symlinks collapsed into `1` `PhysicalGroup` (`0` `HardLinkedGroup` per `src/dedup.blood:167-168`, `4512 == 4512` bytes). *(Note: `SPEC.md` §3.1 bullet 4 phrased unpromoted `s1`/`s2` as `1 HardLinkedGroup`, whereas `src/dedup.blood:167-168` intentionally excludes symlinks from `HardLinkedGroup` and collapses via `PhysicalGroup`.)* | **PASS** |
| **`PERF-1` (`dir_resolve_cache`)** | 1-hop (`sym1 -> real_hf`) & 2-hop (`sym2 -> sym1 -> real_hf`) HF parity with symlinked `blobs/` + `QA-020` escape confinement (`expected_sha256: null`); POSIX `dir_a/sub_sym/../outside_via_dotdot.gguf` consolidates to `1` entry; between-scan `dir_sym` retargeting (`dir_v1 -> dir_v2`) observes `['v2_model']`. | **PASS** |
| **`OBS-1` (`doctor` `disk_space`)** | Same-FS `/tmp` (`dev=97`) with 2 `--path` roots + missing or existing `--index` parent emits `1` `disk_space` check; cross-FS (`/tmp` `dev=97` + `/dev/shm` `dev=94`) emits `2`; `doctor --path ./-h` (`df -Pk --`) `rc=0`; `doctor --path <file>` `rc=0`. | **PASS** |
| **CLI, JSON, Exit Codes & `R2` Matrix** | Pre/post global flags (`-j`, `-i`, `--config`, `-q`); all 7 subcommands emit valid JSON (`schema_version: 1`) on `stdout` only (`rc=0`); empty args/bad flags (`rc=1`/`rc=2`); shards, `mmproj`, quants, formats, 300 KiB XXH64 collision (`xxh_a` vs `xxh_b`), `recoverable_bytes_mode: "logical_upper_bound"`; Ollama `manifests/`+`manifests-v2/`/`unreferenced_ollama_blob`/path-traversal/`missing_ollama_blob`; malformed GGUFs (`FUGG`, truncated, `alignment=2097152`, `u64.MAX`, overlapping tensors) `rc=1`; Qwen3 KV (`4,697,620,480`, `kv_cache_exact: true`); `verify` (`--all`, extensionless, `--quick`, `blake3:<UPPER>`, tampered HF blob `rc=1`); 4-way concurrent `scan --hash` (`60` entries, `0` stale temps); corrupt index preserved (`rc=1`); 48 MiB mid-scan append (`skipped_changed_files=1`, `file_changed_mid_scan`); `broken_symlink`, `symlink_loop`, DAG (`models_found=1`). | **PASS** |
| **Bounded RSS (`bench.sh` & `posix_spawn`)** | `bench.sh` (`/usr/bin/time -v`): `512 MiB` streaming hash `4,552 KiB` (`4.45 MiB`). `os.posix_spawn` + `os.wait4`: `--version` baseline `13,764 KiB` (`13.44 MiB`), `2 GiB` sparse GGUF `inspect` `13,812 KiB` (`13.49 MiB`, `+48 KiB`), `512 MiB` sparse `scan --no-index --hash` `13,600 KiB` (`13.28 MiB`, `O(CHUNK_SIZE)`). | **PASS** |
| **Read-Only Safety Boundary** | Pre/post `(type, st_ino, st_size, st_mtime_ns, st_nlink, sha256/readlink)` snapshot across 12 fixture items before and after all 7 CLI subcommands: `snapshot_identical=True`. | **PASS** |

### 11.5 Status of Earlier Findings & New Finding (`QA-034`)

#### Prior Finding Status (`63a14b2` -> `b910a03`)

| Finding | Severity | Status at `b910a03` | Notes / Evidence |
|---|---|---|---|
| **`QA-030`** | Medium | **Verified Fixed** | `src/ops.blood:456-471, 536-641`; unified `record_hashed_entry` + `counted_inodes` across cache hits and disk hashes. |
| **`QA-031`** | Low | **Verified Fixed** | `src/discover.blood:303-305, 358-398`; `has_structured_model_name` protects `Ollama`, `LmStudio`, and `HuggingFace` names. |
| **`QA-032`** | Low | **Verified Fixed** | `src/ops.blood:439-454, 653-709, 943-956`; legacy diagnostic retention + `gguf_invalid` backfill + prefix-safe root matching + dead loop removed. |
| **`QA-033`** | Low | **Verified Fixed** | `src/discover.blood:287-301, 401-460`; `by_symlink_inode` removed so `s1 -> hl1`, `s2 -> hl2` both retain `extra_engines`. |
| **`PERF-1`** | Info / Low | **Verified Fixed** | `src/discover.blood:291, 307-356, 877-907`; `dir_resolve_cache` (`O(dirs)` resolves), `docs/DECISIONS.md` `ADR-007`, `docs/PROGRESS.md:204-206`. |
| **`OBS-1`** | Low | **Verified Fixed** | `src/ops.blood:1158-1221, 1861-1909`; `doctor` `disk_space` deduplicates by `st.dev` with `NotFound`-only ancestor walk and `MemFs dev==0` path fallback. |
| **`QA-023`** | Critical | **Open / Pending External macOS Gate (`BLOCKED` on Linux)** | `manifests-v2/` parser verified on Linux synthetic fixtures, but real macOS Sequoia + real Ollama `0.40.17` smoke verification remains **`BLOCKED` / `NOT TESTED`**. |
| **`QA-024`** | High | **Mitigated (`logical_upper_bound`)** | `recoverable_bytes_mode: "logical_upper_bound"` active; native APFS/FIEMAP clone detection deferred to `v0.2.0` / platform FFI. |
| **`tests/qa_gguf_cli_tests.blood:443-455` + `Random.Fixed` QA Sync** | Test Debt | **Explicitly Deferred to `v0.2.0` `agent/qa` Rebase (per `R2`)** | Pre-existing `v0.1.0` QA test files on `agent/qa` (`bd89c66` base) remain untouched during `v0.1.x` review (APFS non-UTF-8 already fixed on `agent/dev` in `e38bc3d`). |

#### New Finding: `QA-034` — Incremental `scan --path <symlinked_dir>` Fails to Evict Deleted Entries & Stale Diagnostics

- **Reviewed Commit:** `b910a03` (`21927a8`, interacting with `src/fs.blood:148-158` and `src/discover.blood:472-480, 1201`)
- **Severity:** **Medium** *(non-blocking for read-only `v0.1.x` full-scan / `--rebuild` paths; directly affects incremental `scan --path <symlink>` and symlink-alias workflows, including macOS `/tmp -> /private/tmp` when scanning via `/tmp/...` vs `/private/tmp/...`)*
- **Affected Files & Functions:** `src/ops.blood:407-450, 673-695` (`path_is_under_root`, `root_in_list`, `entry_covered_by_roots`, `diag_covered_by_roots`, `run_scan_body`), `src/fs.blood:148-158` (`walk_tree` canonicalizing symlinked root directories), `src/discover.blood:472-480, 1201` (`push_unique_root`, `RootRecord.path`).
- **Reproduction Steps:**
  1. Create `real_dir/deleted_later.gguf` (malformed or valid) and symlink `sym_dir -> real_dir` (or `sym_parent -> real_parent` containing `sub/`).
  2. Run `modelvault --index idx.json scan --path sym_dir` (`idx.json` stores `roots: [{path: ".../sym_dir"}]`, while `walk_tree` canonicalizes discovered `entries[0].path` and `diagnostics[0].path` to `".../real_dir/deleted_later.gguf"` with `resolved_path: null`).
  3. Delete `real_dir/deleted_later.gguf` (or retarget `sym_dir -> real_dir_v2`), create `real_dir/kept.gguf`, and run an incremental `modelvault --index idx.json scan --path sym_dir` (without `--rebuild`).
  - *(Variant: run initial `scan --path sym_parent/sub`, then delete an entry and run incremental `scan --path real_parent/sub`, where `root_in_list` also retains both `sym_parent/sub` and `real_parent/sub` in `VaultIndex.roots`.)*
- **Expected Behavior:** Deleted `deleted_later.gguf` and its stale `malformed_gguf` diagnostic are evicted from `index.json` because the directory containing them (`sym_dir` / `real_dir`) was rescanned.
- **Actual Behavior:** `entry_covered_by_roots` (`src/ops.blood:425-437`) and `diag_covered_by_roots` (`src/ops.blood:439-450`) compare canonicalized `".../real_dir/deleted_later.gguf"` lexically against unresolved `roots[0].path` (`".../sym_dir"`), returning `false` (`resolved_path` is `None` for regular files). Consequently, `index.json` retains both the deleted entry (`['kept.gguf', 'deleted_later.gguf']`) and its stale `malformed_gguf` diagnostic (`[('malformed_gguf', 'kept.gguf'), ('malformed_gguf', 'deleted_later.gguf')]`). On macOS, where `/tmp` is a symlink to `/private/tmp`, incremental `scan --path /tmp/...` hits this by default whenever `--path` passes the `/tmp` alias.
- **Recommended Fix:** Canonicalize each root in `disc.roots` via `std.sys.Fs.resolve` (with `std.path.normalize` fallback) when checking `entry_covered_by_roots`, `diag_covered_by_roots`, and `root_in_list` during incremental `run_scan_body` merging (while also keeping lexical normalized root matching so retargeted symlinks cover old unresolved paths if present).
- **Verification Status:** **Open** (Reproduced empirically via CLI probe).

#### Minor Informational Notes

1. **`verify` per-check `failures` vs per-entry counters (Info):** When a single entry fails multiple checks in `verify` (e.g., both BLAKE3 and indexed/expected SHA-256 mismatch), `VerifyResult.hash_mismatch` counts `1` entry while `VerifyResult.failures` emits `2` `VerifyFailure` records (one per failing check). Counters sum cleanly by entry; `failures.len()` reflects per-check diagnostics.

---

## 12. `QA-034` Closure Verification (`agent/dev` @ `3951b94`, `b910a03..3951b94`)

**Milestone:** ModelVault `v0.1.x` Read-Only Core (`ready_for_QA` — `QA-034` closure & doc sync)  
**Reviewed Commit SHA:** `3951b9482b0126d8c19683f96e26de3099d55d70` (`3951b94`, atop `b910a03`: `1094ee7` fix + tests, `3951b94` docs)  
**Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`  
**Isolation:** Detached worktree `/tmp/mv-qa-3951b94` and disposable `/tmp/mv-qa034-*` / `/tmp/mv-2hop-*` fixtures (cleaned up on exit). Zero edits to `src/`, `agent/dev`, `main`, user model directories, or external repositories.

### 12.1 Milestone Verdict & Acceptance-Criteria Checklist

- **Milestone Verdict:** **`PASS`** — `QA-034` is **Verified Fixed** on Linux `x86_64`, and all builder/QA regression gates pass (**NOT release-approved** pending external **`QA-023`** macOS Sequoia `aarch64-apple-darwin` + real Ollama `0.40.17+` smoke check).

| Criterion / ID | Status | Evidence Summary |
|---|---|---|
| **`QA-034` (`src/ops.blood:407-695, 902-944`)** | **`PASS`** | Live CLI battery (11/11) + new independent `tests/qa_qa034_tests.blood` (2/2, combined `6/6` with builder tests) verify `real -> sym`, `sym -> real`, `sym_parent/sub -> real_parent/sub`, 2-hop symlink, relative `./rel_sym`, retargeted symlink (`tgt_a -> tgt_b`), 1-hop dangling symlink, 2-hop dangling symlink (both `real8`-first and `c2`-first), and prefix-collision safety (`/dir_a` vs `/dir_a_other`, `/sym_a` vs `/sym_a_other`). |
| **Toolchain, Build & Existing Tests** | **`PASS`** | `blood check` ok; `blood lint` exit `0` (`0` errors/warnings, `7` pre-existing `src/` advice); `blood test` `58/58` passed; `blood test --engine vm -k "(VM)"` `3/3` (`cases=8`); `phase0` `19/19` (`ok: check`, `ok: 0 lint findings`); `QA-v01x` `7/7`; release binary `2,136,456` B (`2.04 MiB`, `--version` -> `0.1.0`). |
| **Relevant Prior Regressions** | **`PASS`** | Live checks pass for `REG-1`/`REG-2`, `QA-023` (synthetic Linux `manifests-v2/`), `QA-024` (`logical_upper_bound`), `QA-025` (Qwen3 KV `4,697,620,480` B, `kv_cache_exact: true`), `OBS-1` (`doctor` `disk_space` `1`), and read-only pre/post file snapshot (`snap_ok=True`). |
| **`QA-023` (macOS Sequoia + real Ollama `0.40.17+`)** | **`BLOCKED`** | Unavailable in Linux WSL2 environment; required before final `v0.1.x` release sign-off. |
| **Cross-Arch (`aarch64-linux`, `aarch64-darwin`, `x86_64-darwin`, Windows)** | **`NOT TESTED`** | Executed solely on `x86_64-unknown-linux-gnu` (WSL2). |

### 12.2 Exact Commands, Exit Codes & Evidence

| Command | Exit | Key Output |
|---|---|---|
| `blood check` | `0` | `ok: check` |
| `blood lint` | `0` | `0` errors, `0` warnings, `7` pre-existing `src/` advice items (`0` findings in `tests/qa_qa034_tests.blood` after removing 2 `needless_clone` hints) |
| `blood test` | `0` | `ok listed=0 picked=58 executed=58 passed=58 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `M1`, `M2`, `M3` `pass cases=8`; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `blood test -k "QA-v01x"` | `0` | `ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0` |
| `blood test -k "QA-034"` | `0` | `ok listed=0 picked=6 executed=6 passed=6 failed=0 skipped=0 refused=0` (`4` builder + `2` independent `tests/qa_qa034_tests.blood`) |
| `blood build modelvault.main --release --opt 3 -o /tmp/mv-qa-3951b94-bin` | `0` | `2,136,456` B (`2.04 MiB`); `--version` -> `0.1.0` |
| `(cd phase0 && blood check && blood lint && blood test)` | `0` | `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` |
| Live adversarial CLI battery (`/tmp/mv-qa034-*`, `/tmp/mv-2hop-*`) | `0` | `11/11` assertions passed + 2-hop dangling eviction verified (`created_at_ns` preserved, `entries=[]`, `roots=[d2]`) |

### 12.3 New Independent Test File (`tests/qa_qa034_tests.blood`)

- Added self-contained `tests/qa_qa034_tests.blood` (zero copied builder helpers/fixtures; zero edits to builder tests; verified inside `/tmp/mv-qa-3951b94` against `3951b94`; archived on `agent/qa` alongside `tests/qa_v01x_tests.blood` on `bd89c66` base per `R4` no-merge rule):
  1. `QA-034 incremental scan via symlink root and symlinked parent evicts stale entries and diagnostics`
  2. `QA-034 dangling symlink, retargeted symlink, and prefix collision isolation`

### 12.4 Open Findings & Builder Next Actions

- **No new defects found in `b910a03..3951b94`.** All Linux-testable findings through **`QA-034`** are **Verified Fixed** (`QA-024` remains **Mitigated** via `logical_upper_bound`).
- **Required Next Actions:**
  1. Execute external **`QA-023`** smoke check on macOS Sequoia (`aarch64-apple-darwin`) against real Ollama `0.40.17+` (`manifests-v2/`) using `3951b94` before final `v0.1.x` release approval.
  2. Proceed with `v0.2.0` (`share`/`rollback`/`move`) and `agent/qa` test rebase (`tests/qa_gguf_cli_tests.blood:443-455`) only after `QA-023` sign-off.

---

## 13. External `QA-023` macOS Sequoia Gate Closure & Final `v0.1.x` Release Sign-Off (`3951b94`)

**Reviewed Commit SHA:** `3951b9482b0126d8c19683f96e26de3099d55d70` (`3951b94`, `agent/dev`)  
**Evidence Provenance:** User-supplied macOS Sequoia gate output *(not independently executed on macOS hardware by this Linux WSL2 container; combined with independent Linux `x86_64` verification in §12)*  
**macOS Host:** `macOS Sequoia 15.8.3 (24H241)`, `aarch64-apple-darwin` (10 cores, APFS)  
**Toolchain:** `blood 0.0.25 (store vintage #e480e909)` | **Ollama:** `0.40.17` (isolated `manifests-v2/` store; real user dirs untouched)

### 13.1 Final `v0.1.x` Verdict: **`PASS` — Approved for `v0.1.x` Read-Only Release**

*(Approves **`v0.1.x` read-only core** on `x86_64-unknown-linux-gnu` and `aarch64-apple-darwin` only. Does **not** approve unfinished `v0.2.0+` mutating features `share`/`rollback`/`move`, native APFS/FIEMAP CoW clone detection, or untested architectures.)*

### 13.2 User-Supplied macOS Sequoia (`aarch64-apple-darwin`, `3951b94`) Gate Results

| Check | Status | Reported Evidence |
|---|---|---|
| **Build & Lint** | **`PASS`** | `blood check`: `ok: check`; `blood lint`: `0` errors, `0` warnings (`7` expected advice items); `blood build modelvault.main --release --opt 3 -o target/modelvault`: `ok` (`1.8 MiB` Mach-O `arm64`, `0.1.0`) |
| **Automated Tests** | **`PASS`** | `blood test`: **`58/58 PASSED`** (`0` failed/skipped/refused, incl. APFS non-UTF-8 fix from `e38bc3d`); `blood test --engine vm -k "(VM)"`: **`3/3 PASSED`** (`8/8` cases each) |
| **`QA-023` Real Ollama `0.40.17` (`manifests-v2/`)** | **`PASS`** | Isolated `scan --hash --sha256`: `models_found=1`, `total_bytes=105454432`, `hashed=1`, `unique_inodes=1`, `skipped=0`; `list --engine ollama`: `library/smollm2-test` (`Q4_K_M`, `100.56 MiB`, `blobs/sha256-2e8040ce...`); `verify --all`: `checked=1, ok=1, missing=0, modified=0, hash_mismatch=0, gguf_invalid=0`; `storage`: `Logical 100.56 MiB`, `Unique physical 100.56 MiB`, `1` disk; `doctor`: `status=ok` (`10 ok, 0 warn, 0 error`), `1` deduplicated `disk_space`, experimental/unaudited disclaimer present |
| **Full `/tmp/modelvault-macos-test.TerhPG` (`/tmp -> /private/tmp`)** | **`PASS`** | Cold scan `0.67s` real (`15.03 MiB` max RSS), `models_found=26`, `hashed=26`, `unique_inodes=25`, `skipped=0`; warm scan identical counts |
| **`REG-1` (HF `expected_sha256` under `/tmp`)** | **`PASS`** | `bartowski/SmolLM2-135M-Instruct-GGUF`: `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`; `unsloth/Qwen3-0.6B-GGUF`: `ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a` |
| **`REG-2` (Consolidation parity under `/tmp`)** | **`PASS`** | `list.count == 26`; `storage.logical_bytes == sum(by_engine) == sum(by_format) == 2,144,198,788` (`1.99 GiB`); `hard_linked_saved_bytes == 105,454,432`; `disks == 1` |
| **`OBS-2` (Regular-over-symlink promotion)** | **`PASS`** | `linked_q8_from_custom.gguf` consolidated with `custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf` (`engine=Custom`, `extra_engines=["LlamaCpp"]`, `model_name="SmolLM2-135M-Instruct-Q8_0"`, `is_symlink=False`) |
| **`QA-034` (Incremental `scan --path /tmp/...`)** | **`PASS`** | Deleting `remove_me.gguf`, `bad_remove.gguf`, `broken_remove.gguf` evicted stale entry + both stale diagnostics (`models=3->1`, `diags=2->0`, `roots=1`); follow-up scan via `/private/tmp/...` kept `entries=1`, `roots=1`, `diags=0` |
| **Malformed GGUFs, `doctor`, Parity & Safety** | **`PASS`** | `6/6` flagged `gguf_invalid=true`; `verify --all`: `checked=26, ok=20, gguf_invalid=6` (exit `1`); `doctor`: `1` deduplicated `disk_space` line; `/usr/bin/shasum -a 256` parity `26/26` (`0` mismatches), `3/3` dup groups verified; `~/.ollama`, `~/.lmstudio`, `~/.lmstudio/models`, `~/.cache/huggingface/hub` mtimes unchanged |

### 13.3 Remaining Non-Blocking Gaps & Next Actions

- **Untested Platforms (`NOT TESTED`):** `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows.
- **Deferred Scope (`v0.2.0+`):** `modelvault share`, `modelvault rollback`, `modelvault move`, native APFS/FIEMAP CoW clone detection (`QA-024`, currently mitigated via `logical_upper_bound`), and rebasing `agent/qa` QA test files (`tests/qa_gguf_cli_tests.blood:443-455` APFS non-UTF-8 & `std.sys.Random.Fixed` sync).
- **Builder Next Action:** Safe to tag/finalize `v0.1.x` read-only release and open `v0.2.0` development on `agent/dev` (following the hardened `docs/ARCHITECTURE.md` §7 protocol).
2. **Cosmetic documentation wording (`AGENTS.md:73`, Info):** `AGENTS.md:73` reads `"Read-only v0.1.0 boundary"` while `README.md:10` and `docs/*` refer to `v0.1.x`; the read-only safety rule and `v0.2.0` deferral are still accurately conveyed.

### 11.6 Remaining Verification Gaps & Builder Next Actions

1. **External Platform Gate (`QA-023`, Required Before Release Approval):** Run `blood test` + `modelvault scan` / `list` / `verify` smoke check on **macOS Sequoia (`aarch64-apple-darwin`)** against real **Ollama `0.40.17+` (`manifests-v2/`)** and close `QA-023`.
2. **Cross-Architecture Builds (`NOT TESTED`):** Build and run `blood check` / `blood test` on `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin`, and `x86_64-apple-darwin`.
3. **Fix `QA-034` (Medium — `src/ops.blood:407-450, 673-695`):** Canonicalize root paths in `entry_covered_by_roots`, `diag_covered_by_roots`, and `root_in_list` before implementing mutating `v0.2.0` commands (`share` / `rollback` / `move`) so incremental `--path` pruning works reliably under symlinked roots and macOS `/tmp -> /private/tmp`.
4. **Keep `v0.2.0` Mutating Work Gated:** Do not begin mutating `share` / `rollback` / `move` implementation until `QA-023` passes external verification.
5. **`agent/qa` `v0.2.0` Rebase Sync:** When rebasing `agent/qa` onto `agent/dev` for `v0.2.0`, wire `std.sys.Random.Fixed` / `std.sys.Random` into `tests/qa_fs_concurrency_tests.blood` and `tests/qa_gguf_cli_tests.blood`, update `tests/qa_fs_concurrency_tests.blood:398` for `QA-003` `max_len=65536` clamping, update `tests/qa_gguf_cli_tests.blood:443-455` for APFS non-UTF-8 portability (`e38bc3d`), and activate archived `tests/qa_v01x_tests.blood` against the rebased codebase.

---

## 14. `v0.2.0` Independent QA Review (`agent/dev` @ `b3584d6`, `3951b94..b3584d6`)

**Milestone:** ModelVault `v0.2.0` Mutating Core (`ready_for_QA` — `share`, `rollback`, `move`)  
**Reviewed Commit SHA:** `b3584d669b816f53f7f05bbbe42480775d782b54` (`b3584d6`, atop `3951b94`)  
**Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`  
**Isolation:** Detached worktree `/tmp/mv-qa-b3584d6` and disposable `/tmp/mv-qa020-repro-*` fixtures (cleaned up on exit). Zero edits to `src/`, `agent/dev`, `main`, real user model directories, or external repositories.

### 14.1 Reviewed Commit Range (`3951b94..b3584d6`)

| Commit | Summary | Diffstat |
|---|---|---|
| `59b1d3a` | `feat(migrate): implement v0.2.0 safe share, rollback, and move engine` | `7` files, `+2600/-44` (`package.blood`, `src/{cli,discover,fs,index,migrate,model}.blood`; `src/migrate.blood` is `2,279` lines) |
| `1950f7c` | `test(migrate): add FaultFs, SimFs cut-sweep, and CLI E2E tests for v0.2.0` | `2` files, `+972/-1` (`tests/cli_e2e_tests.blood`, `tests/migrate_tests.blood`) |
| `b3584d6` | `docs(v0.2.0): add ADR-008 and sync roadmap, progress, AGENTS, and QA handoff` | `5` files, `+128/-201` (`AGENTS.md`, `docs/{DECISIONS,HANDOFF,PROGRESS,ROADMAP}.md`) |

### 14.2 Milestone Verdict & Acceptance-Criteria Checklist

- **Milestone Verdict:** **`FAIL` — Changes Requested** (`2` High, `3` Medium, `2` Low defects in `src/migrate.blood`).
- Passing automated tests (`65/65` workspace, `3/3` VM property, `19/19` `phase0`) and `12/12` core CLI probes do **not** override reproducible High-severity engine-corruption and guardrail-bypass defects (`QA-035`, `QA-036`), nor the symlink-injection rollback flaw (`QA-041`). `v0.2.0` is **NOT** approved on Linux or macOS until fixes are re-verified on a new fixed commit SHA.

| Criterion / Area | Status | Evidence Summary |
|---|---|---|
| **Compiler, Lint, Build & Existing Tests** | **`PASS`** | `blood check` ok; `blood lint` exit `0` (`0` err, `0` warn, `7` pre-existing `src/` advice); `blood test` `65/65`; VM `(VM)` `3/3` (`cases=8`); `phase0` `19/19` (`ok: check`, `0` lint findings); release build `2,361,736` B (`2.25 MiB`, `--version` -> `0.2.0`). |
| **Core `share`/`rollback`/`move` Safety Defaults & Happy Paths** | **`PASS`** | `12/12` live probes passed: `--version` (`0.2.0`), absolute Ollama blob `move` refused (`rc=1`), `share` dry-run default and `--dry-run --apply` (dry-run wins), `share --apply --keep-backup` + `rollback` (`backup_inode_swap`), double rollback rejected (`rc=1`), `rollback "../../etc/passwd"` traversal rejected (`rc=1`), pruned-backup `rollback` (`canonical_copy`), corrupt backup rejected (`rc=1`), cross-FS `EXDEV` (`/tmp` -> `/dev/shm`) 2-shard move, incomplete shard group refused (`rc=1`), same-FS non-clobbering move refused without `--force` (`rc=1`), hard-linked cross-FS move requires `--break-hardlink` (`rc=1`). |
| **Engine-Managed Path Guardrails (`Ollama` / `HuggingFace`)** | **`FAIL`** | **`QA-035` (High):** `run_move` does not validate destination paths against `is_move_protected_engine_path`, overwriting Ollama blobs, Ollama manifests, HF blobs, and HF snapshot symlinks (`rc=0`). **`QA-036` (High):** relative engine paths bypass all `is_ollama_*`/`is_hf_*` predicates in both `move` and `share` (`rc=0`). |
| **`rollback` Integrity & Symlink Confinement** | **`FAIL`** | **`QA-041` (Medium):** `run_rollback` (`backup_inode_swap`) follows symlinks when hashing `tx.backup_path` and then `link_os` links the symlink itself over `tx.duplicate_path` (`rc=0`, `b_is_symlink=True`). |
| **Multi-Shard `--force` Atomicity & Same-Inode `--force` Handling** | **`FAIL`** | **`QA-037` (Medium, code-audited):** Phase C cross-FS multi-shard `--force` rename loop overwrites `dst[i]` without backup staging; failure on shard `i > 0` leaves torn state. **`QA-038` (Medium):** `move --apply --force` on same-inode hard links reports false success (`mode="same_fs_rename_force"`, `a_still_exists=True`). |
| **Index Refresh & Trailing-Slash UX** | **`FAIL`** | **`QA-039` (Low):** `refresh_index_paths` uses exact string compare `e.path == old_paths[i]` (misses symlinked roots) and swallows index load/save errors. **`QA-040` (Low):** `std.path.normalize` strips trailing `/` before directory detection, creating a regular file instead of a directory. |
| **Prior `v0.1.x` Baseline & `QA-024`** | **`PASS` (no change)** | `QA-001`–`QA-034`, `REG-1`/`REG-2`, `OBS-1`–`OBS-3`, and `QA-023` remain closed at `3951b94`; `QA-024` remains mitigated via `logical_upper_bound` labeling (per `ADR-008`). |
| **`blood bench` Microbenchmarks** | **`NOT TESTED`** | Not re-run in this pass (pure CPU hash/GGUF kernels unchanged from `3951b94`). |
| **`v0.2.0` on macOS (`aarch64-apple-darwin`), `aarch64-linux`, `x86_64-darwin`, Windows** | **`NOT TESTED`** | Executed solely on `x86_64-unknown-linux-gnu` (WSL2); macOS APFS `v0.2.0` mutating commands not yet tested (`BLOCKED` in this container). |

### 14.3 Exact Commands, Exit Codes & Gate Evidence (`b3584d6`)

| Command | Exit | Key Output |
|---|---|---|
| `git -C /tmp/mv-qa-b3584d6 rev-parse HEAD` | `0` | `b3584d669b816f53f7f05bbbe42480775d782b54` |
| `blood check` | `0` | `ok: check` |
| `blood lint` | `0` | `0` errors, `0` warnings, `7` pre-existing `src/` advice items (`DedupReport`, `GgufInspectResult`, `GgufSource`, `HashDigest`, `MemoryEstimate`, `ModelEntry`, `ModelFormat`) |
| `blood test` | `0` | `ok listed=0 picked=65 executed=65 passed=65 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `M1`, `M2`, `M3` `pass cases=8`; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `(cd phase0 && blood check && blood lint && blood test)` | `0` | `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` |
| `blood build modelvault.main --release --opt 3 -o /tmp/mv-qa-b3584d6-bin` | `0` | `2,361,736` bytes (`2.25 MiB`); `/tmp/mv-qa-b3584d6-bin --version` -> `0.2.0` |
| Live adversarial CLI repro (`QA-035`, `QA-036`, `QA-038`–`QA-041`) | `0` | All 6 live defects reproduced verbatim (see §14.4) |

### 14.4 Detailed Findings (`QA-035`–`QA-041`)

#### `QA-035` — HIGH: `run_move` Never Validates Protected Engine Paths on Destinations
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:1641-1647, 1837-1842, 1886-1927` (`is_move_protected_engine_path`, `run_move`)
- **Reproduction Steps:** Create disposable Ollama (`blobs/sha256-<64-hex>`, `manifests-v2/ollama.com/library/m/latest`) and Hugging Face (`models--org--repo/blobs/<64-hex>`, `models--org--repo/snapshots/main/model.gguf` symlink) layouts plus regular files `evil1.gguf`–`evil4.gguf`. Run `modelvault move --apply --force --json --config <cfg> --index <idx> <evil> <target>` against each of the four engine-managed targets.
- **Expected Behavior:** Refuse with exit code `1` (`SafetyRefused`) because destination lies inside an Ollama or Hugging Face managed store.
- **Actual Behavior (all 4 exited `0`):**
  - `QA-035 evil1.gguf: rc=0 is_sym=False has_B=True` (Ollama blob overwritten)
  - `QA-035 evil2.gguf: rc=0 is_sym=False has_B=True` (HF blob overwritten)
  - `QA-035 evil3.gguf: rc=0 is_sym=False has_B=True` (Ollama `manifests-v2` manifest replaced with GGUF payload)
  - `QA-035 evil4.gguf: rc=0 is_sym=False has_B=True` (HF snapshot symlink replaced with regular file)
- **Proposed Fix:** Enforce `is_move_protected_engine_path` on canonicalized `norm_dst` and every `dests[i]` (and refuse symlinked engine destinations) before planning or executing any move.
- **Verification Status:** Open (reproduced live).

#### `QA-036` — HIGH: Relative Engine-Managed Paths Bypass All `is_ollama_*` / `is_hf_*` Guardrails
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:130-166` (`is_ollama_manifest_or_internal`, `is_ollama_blob_path`, `is_hf_lock_path`, `is_hf_blob_path`, `is_hf_snapshot_path`)
- **Root Cause:** All five predicates match substrings containing a leading slash (`"/blobs/sha256-"`, `"/models--"`, `"/manifests/"`, `"/manifests-v2/"`, `"/.locks/"`) against `std.path.normalize(path)` without first resolving relative paths against the current working directory.
- **Reproduction Steps:**
  - (a) `cwd=<ollama>`: `move --apply --json --config <cfg> --index <idx> blobs/sha256-<64-hex> <dst>` (contrast with identical absolute source path).
  - (b) `cwd=<hf>`: `move --apply --json --config <cfg> --index <idx> models--org--repo/blobs/<64-hex> <dst>`.
  - (c) `cwd=<hf2>` (with HF snapshot symlink `models--org--repo/snapshots/main/m.gguf -> ../../blobs/<64-hex>` and duplicate `cust/dup.gguf`, non-existent `--config`): run `scan --rebuild --hash` and `share --apply --allow-symlink-replace --json --config <no_cfg> --index <idx> --path models--org--repo/snapshots/main --path cust`.
- **Expected Behavior:** Refuse all three operations with exit code `1` (`SafetyRefused`), matching the absolute-path control (`rc=1`, `refusing to move individual Ollama/Hugging Face managed file`).
- **Actual Behavior:**
  - `QA-036a ollama_rel_move: rc=0 escaped=True orig_exists=False`
  - `QA-036b hf_rel_move: rc=0 escaped=True orig_exists=False`
  - Control `QA-036 ctrl_abs_ollama: rc=1 err=modelvault: refused unsafe operation on '.../ollama/blobs/sha256-...': refusing to move individual Ollama/Hugging Face managed file; move the entire root/repo directory or update engine config`
  - `QA-036c hf_rel_share: rc=0 applied=1 snap_is_sym=False same_ino=True` (`"duplicate_path": "models--org--repo/snapshots/main/m.gguf"`, `"method": "hardlink"` — replaced HF snapshot symlink with hard link to `cust/dup.gguf`)
- **Proposed Fix:** Resolve/absolutize paths (via `Fs.resolve` with cwd-prepended `std.path.normalize` fallback, and matching leading-segment paths as well as `/segment/`) before applying engine-path guardrail predicates in both `run_share` and `run_move`.
- **Verification Status:** Open (reproduced live).

#### `QA-037` — MEDIUM: Non-Atomic Multi-Shard `--force` Overwrite Without Backup Staging (Code-Audited)
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:1731-1760` (`attempt_same_fs_move`), `src/migrate.blood:2164-2177` (`run_move` Phase C cross-FS `--force`)
- **Analysis:** In Phase C when `options.force` is true, `rename_os(staged[i].tmp_path, staged[i].dst_path)` overwrites each destination shard directly with no backup link saved. If shard `i == 0` succeeds and shard `i > 0` fails, `remove_quiet_list(tmp_paths.view_of())` cleans up only remaining temp files while the original `dst[0]` is permanently lost, leaving a torn multi-shard destination. Similarly, same-FS `attempt_same_fs_move` (`force && sources.len() > 1`, lines `1743-1758`) renames shards sequentially without rolling back prior renames on non-`EXDEV` error.
- **Proposed Fix:** Before committing multi-shard `--force` renames, stage backup hard links for existing `dst[i]` entries and restore them on any partial failure before removing backups.
- **Verification Status:** Open (code-audited; deterministic `FaultFs` regression test recommended alongside fix).

#### `QA-038` — MEDIUM: `move --apply --force` on Same-Inode Hard Links Reports False Success on POSIX No-Op
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:1705-1729` (`attempt_same_fs_move`), `src/migrate.blood:1920-1925` (`run_move`)
- **Reproduction Steps:** Hard-link `ha.gguf` and `hb.gguf` (`nlink=2`, same inode) and run `modelvault move --apply --force --json --config <cfg> --index <idx> ha.gguf hb.gguf`.
- **Expected Behavior:** Refuse or explicitly report a no-op because POSIX `rename(2)` of two hard links to the same file does nothing and leaves `ha.gguf` intact. (Note also lexical `dp == sp` at line `1920` misses symlinked-parent aliases.)
- **Actual Behavior:** `QA-038 hl_force_move: rc=0 a_exists=True nlink=2` with JSON `"mode": "same_fs_rename_force"`, `"method": "same_fs_rename_force"`, `"index_updated": false`.
- **Proposed Fix:** Compare canonicalized paths and `FileIdentity` (`dev`/`ino`) before `--force` rename; refuse or report explicit no-op when source and destination refer to the same directory entry or same inode.
- **Verification Status:** Open (reproduced live).

#### `QA-039` — LOW: `refresh_index_paths` Uses Exact String Equality and Swallows Errors
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:445-512` (`refresh_index_paths`, lines `455`, `511`)
- **Reproduction Steps:** Create `sym_r -> real_r` containing `m.gguf`. Scan `--path real_r`, then run `move --apply --json --config <cfg> --index <idx> sym_r/m.gguf dst_r/m.gguf`.
- **Expected Behavior:** Match the indexed entry canonically and update its path to `dst_r/m.gguf` (`index_updated: true`), or emit a warning if lock/load/save fails.
- **Actual Behavior:** `QA-039 sym_index_refresh: rc=0 index_updated=False`. Load/save errors are silently discarded (`return false` / `.is_ok()`).
- **Proposed Fix:** Match normalized/canonicalized paths (reusing `QA-034` resolution helpers) and record warnings when index lock/load/save fails.
- **Verification Status:** Open (reproduced live).

#### `QA-040` — LOW: Trailing Slash Stripped by `std.path.normalize` Creates Regular File Instead of Directory
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:1834, 1866-1880` (`run_move`)
- **Reproduction Steps:** Run `modelvault move --apply --json --config <cfg> --index <idx> ts_src.gguf <root>/new_dir_trailing/`.
- **Expected Behavior:** Treat a destination ending in `/` as a directory (creating it or refusing if non-existent/invalid for single file).
- **Actual Behavior:** `QA-040 trailing_slash: rc=0 is_file=True is_dir=False` (`std.path.normalize` strips the trailing `/` before `dst_is_dir` is evaluated).
- **Proposed Fix:** Capture `let dst_has_trailing_slash = options.destination.ends_with("/")` prior to `std.path.normalize` and handle directory semantics explicitly.
- **Verification Status:** Open (reproduced live).

#### `QA-041` — MEDIUM: `run_rollback` Follows Symlinked `backup_path` and Replaces Duplicate With External Symlink
- **Reviewed Commit:** `b3584d6` (`59b1d3a`)
- **Affected Code:** `src/migrate.blood:1472-1510` (`run_rollback`, `backup_inode_swap`)
- **Reproduction Steps:** Create `r41/{a_canon.gguf,b_dup.gguf}` (identical `4096`-byte payload) plus `ext_copy.gguf` outside `r41`. Run `scan --rebuild --hash` and `share --apply --keep-backup`. Replace the recorded `backup_path` (`*.mv-bak-*`) with a symlink pointing to `ext_copy.gguf`, then run `modelvault rollback --json --config <no_cfg> --index <idx> <tx_id>`.
- **Expected Behavior:** Reject `backup_path` with `RollbackFailed` (exit `1`) because a backup file must be a regular file, never a symlink.
- **Actual Behavior:** `compute_full_hashes_with_buf` follows the symlink and validates identical bytes, and `link_os` links the symlink itself onto `tx.duplicate_path`:
  `QA-041 rollback: 0 mode= backup_inode_swap status= rolled_back b_is_symlink= True target= .../ext_copy.gguf`.
- **Proposed Fix:** Check `Fs.stat_os` (no-follow) to require `st.kind is .File` (reject `.Symlink`), and verify opened-fd identity/metadata (`stat_fd`) before linking into place.
- **Verification Status:** Open (reproduced live).

### 14.5 Additional Audit Notes & Required Builder Next Actions

- **Other Observations:** `src/migrate.blood:768` honestly warns that `std.sys.Fs` does not expose `fchmod` (matching `ADR-008`); `QA-024` (APFS/FIEMAP CoW clone detection) remains `logical_upper_bound`.
- **Prioritized Builder Fixes (Required Before Re-QA):**
  1. **`QA-035` (High):** Validate canonicalized `norm_dst` and every `dests[i]` with `is_move_protected_engine_path` (and reject symlinked engine destinations).
  2. **`QA-036` (High):** Absolutize/resolve paths before running all `is_ollama_*` / `is_hf_*` guardrails in both `run_share` and `run_move`.
  3. **`QA-041` (Medium):** Use no-follow `Fs.stat_os` + fd identity check to refuse symlinked `backup_path` in `run_rollback`.
  4. **`QA-037` (Medium):** Stage backup links before multi-shard `--force` renames (cross-FS Phase C and same-FS loop) and restore on failure; add `FaultFs` test coverage.
  5. **`QA-038` (Medium):** Detect same-inode / canonical-path identity in `move --apply --force` instead of reporting false `same_fs_rename_force` success.
  6. **`QA-039` (Low):** Canonicalize path matching in `refresh_index_paths` and surface index refresh errors as warnings.
  7. **`QA-040` (Low):** Preserve trailing-slash intent before `std.path.normalize` in `run_move`.
- **Re-QA Requirement:** Once fixed, push a new commit SHA and mark `ready_for_QA` for full Linux re-verification (plus subsequent macOS Sequoia APFS `v0.2.0` smoke verification, which remains `NOT TESTED`).

---

## 15. `v0.2.0` Re-Verification Audit (`agent/dev` @ `116079e`, `b3584d6..116079e`)

**Milestone:** ModelVault `v0.2.0` Mutating Core (`ready_for_QA` — `QA-035`–`QA-041` remediation)  
**Reviewed Commit SHA:** `116079ebfcb88f473a2cdfed095f2fd46d61f477` (`116079e`, atop `b3584d6`)  
**Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`  
**Isolation:** Detached worktree `/tmp/mv-qa-116079e` and disposable `/tmp/mv-qa116079e-*` (incl. `/dev/shm` `EXDEV` fixture), cleaned up on exit. Zero edits to `src/`, `agent/dev`, `main`, real user model directories, or external repositories.

### 15.1 Reviewed Commit Range (`b3584d6..116079e`)

| Commit | Summary | Diffstat |
|---|---|---|
| `d5a14c1` | `fix(migrate): resolve QA-035..QA-041 guardrails, rollback, force backups, and index refresh` | `2` files, `+813/-71` (`src/migrate.blood`, `tests/migrate_tests.blood`) |
| `116079e` | `docs(v0.2.0): record QA-035..QA-041 remediation and mark ready_for_QA` | `3` files, `+53/-39` (`AGENTS.md`, `docs/HANDOFF.md`, `docs/PROGRESS.md`) |

### 15.2 Milestone Verdict & Acceptance-Criteria Checklist

- **Milestone Verdict:** **`PASS` on `x86_64-unknown-linux-gnu`** *(approves `v0.2.0` Linux `x86_64` verification gate; does **not** approve macOS Sequoia APFS, `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, or Windows, which remain `NOT TESTED` / `BLOCKED` in this container)*.
- All **7** prior defects from §14 (**`QA-035`–`QA-041`**) are **Verified Fixed** by code audit, automated tests (`69/69`, VM `3/3`, `phase0` `19/19`), and independent adversarial CLI probes (`49+` probes across 3 runs, all passing).

| Criterion / ID | Status | Evidence Summary |
|---|---|---|
| **Compiler, Lint, Build & Existing Tests** | **`PASS`** | `blood check` ok; `blood lint` exit `0` (`0` err, `0` warn, `7` pre-existing `src/` advice, `0` findings in `src/migrate.blood` & `tests/migrate_tests.blood`); `blood test` `69/69`; VM `(VM)` `3/3` (`cases=8`); `phase0` `19/19` (`ok: check`, `0` lint findings); release build `2,382,216` B (`2.27 MiB`, `--version` -> `0.2.0`). |
| **`QA-035` (High — `move` destination guardrails)** | **`PASS`** | **Verified Fixed.** `13/13` live probes refused (`rc=1`, `SafetyRefused`): Ollama blob, HF blob, Ollama `manifests-v2` & `manifests` v1, HF snapshot symlink, HF `.locks/`, symlinks targeting Ollama/HF blobs, paths via symlinked Ollama/HF parent dirs, file named `sha256-<hex>` moved into `<ollama>/blobs`, `../ollama/blobs/sha256-*` traversal, and relative `blobs/sha256-*` / non-existent `snapshots/newrev/model.gguf`. Originals intact. |
| **`QA-036` (High — relative engine-path guardrails)** | **`PASS`** | **Verified Fixed.** `9/9` live probes refused/skipped: `cwd=<ollama>` relative `blobs/sha256-*`, `cwd=<hf>` relative `models--org--repo/blobs/*`, `cwd=<ollama>/blobs` bare `sha256-*`, `cwd=<hf>/models--org--repo` relative `blobs/*`, `cwd=<ollama>` relative `manifests-v2/...`, `cwd=<hf>/models--org--repo/snapshots/main` bare `m.gguf`, `cwd=<hf>/models--org--repo/blobs` bare `<hex>`, plus `share --apply --allow-symlink-replace` on relative `models--org--repo/snapshots/main` and `cwd=snapshots/main --path .` (`applied=0`, snapshot remained symlink). |
| **`QA-037` (Medium — multi-shard `--force` backups)** | **`PASS`** | **Verified Fixed.** Audited `commit_multi_shard_force_with_backups` (`src/migrate.blood:1853-2020`) + builder `FaultFs` test covering both same-FS and `EXDEV` Phase C shard-2 rename failures + live clean-commit probes (same-FS and `/tmp`→`/dev/shm` `EXDEV` 2-shard `--force` both exited `0` with `leftovers=[]`). *(See minor non-blocking error-path nits in §15.4.)* |
| **`QA-038` (Medium — same-inode `--force` no-op)** | **`PASS`** | **Verified Fixed.** `4/4` live probes refused (`rc=1`): `ha->hb`, `sym/ha->ha`, `sym/ha->hb`, and `hb->sym/ha`; both entries intact. |
| **`QA-039` (Low — canonical index refresh & errors)** | **`PASS`** | **Verified Fixed.** Moving via symlinked root `s39/m.gguf` updated indexed `r39/m.gguf` (`index_updated: true`, path updated to `d39/m.gguf`); corrupt index `{corrupt-json` returned `index_updated: false` with non-empty `warnings` detailing the JSON error. |
| **`QA-040` (Low — trailing-slash directory intent)** | **`PASS`** | **Verified Fixed.** `new_dir/` created dir containing file (`rc=0`), distinct `existing_file/` and `sym_to_file/` refused (`rc=1`, even with `--force`), `sym_to_dir/` moved inside target dir (`rc=0`), multi-shard `ms_out_dir/` created dir with both shards (`rc=0`), and `dangling_sym/` failed cleanly (`rc=1 NotFound`, source untouched). |
| **`QA-041` (Medium — `rollback` symlink/inode checks)** | **`PASS`** | **Verified Fixed.** Symlinked `backup_path`, wrong-inode regular-file swap (matching bytes), FIFO (`mkfifo`, no hang), and directory swap all rejected (`rc=1`, `RollbackFailed`); authentic backup succeeded (`rc=0`, `mode="backup_inode_swap"`, original inode restored). |
| **Core `v0.2.0` & `v0.1.x` Invariants** | **`PASS`** | Double rollback (`rc=1`), traversal rollback (`rc=1`), incomplete shard (`rc=1`), hard-linked cross-FS `--break-hardlink` (`rc=1`), `share --dry-run --apply` (dry-run wins), pruned-backup `rollback` (`canonical_copy`), `ADR-008` `fchmod` warning on writable `0o644` Ollama blob, `QA-024` `logical_upper_bound`, `REG-1` HF `expected_sha256`, and `QA-034` incremental symlink scan all passed. |
| **`blood bench` Microbenchmarks** | **`NOT TESTED`** | Not re-run in this pass (pure CPU kernels unchanged from `3951b94`). |
| **macOS Sequoia (`aarch64-apple-darwin` APFS), `aarch64-linux`, `x86_64-darwin`, Windows** | **`NOT TESTED`** | `v0.2.0` mutating commands have not yet been executed on macOS APFS or other architectures (`BLOCKED` in this Linux WSL2 container). |

### 15.3 Exact Commands, Exit Codes & Evidence (`116079e`)

| Command | Exit | Key Output |
|---|---|---|
| `git -C /tmp/mv-qa-116079e rev-parse HEAD` | `0` | `116079ebfcb88f473a2cdfed095f2fd46d61f477` |
| `blood --version && clang --version \| head -n 1` | `0` | `blood 0.0.25 (store vintage #e480e909)` / `clang version 21.1.8` |
| `blood check` | `0` | `ok: check` |
| `blood lint` | `0` | `0` errors, `0` warnings, `7` pre-existing `src/` advice items (`0` findings in `src/migrate.blood` & `tests/migrate_tests.blood`) |
| `blood test` | `0` | `ok listed=0 picked=69 executed=69 passed=69 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `M1`, `M2`, `M3` `pass cases=8`; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `(cd phase0 && blood check && blood lint && blood test)` | `0` | `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` |
| `blood build modelvault.main --release --opt 3 -o /tmp/mv-qa-116079e-bin` | `0` | `2,382,216` bytes (`2.27 MiB`); `--version` -> `0.2.0` |
| Live adversarial CLI battery (3 scripts) | `0` | `44/45` on script 1 (sole miss was test harness passing `--hf-dir` to `share`, which takes indexed roots only), then verified `ADR-008` `fchmod` warning on writable `0o644` Ollama blob (`warnings` emitted verbatim), plus `QA-035 ../traversal` (`rc=1`), `QA-036` bare HF snap/blob (`rc=1`), `QA-040` multi-shard trailing `/` (`rc=0`), `QA-024`, `REG-1`, and `QA-034` |

### 15.4 Minor Non-Blocking Notes (Info / Low — Future Hardening)

1. **`commit_multi_shard_force_with_backups` error-path edge cases (`src/migrate.blood:1953-1971, 2005-2017`):**
   - If `restore_src` (`Fs.link_os(dests[j], rename_from[j])`) fails during partial-failure rollback, the subsequent `Fs.rename_os(bak_paths[j], dests[j])` still executes and overwrites `dests[j]`, discarding the error. Gate `restore_dst` on `restore_src` succeeding when `restore_sources` is `true` so moved source data is never clobbered under asymmetric `EMLINK`/`ENOSPC`.
   - If `sync_dir_best_effort` fails at lines `2005` or `2009` after all renames succeed, `created_baks` are left behind instead of cleaned up (harmless extra links, minor disk clutter).
2. **`share` HF symlink canonicalization (Info):** When a custom regular file and an HF `snapshots/main/*.gguf` symlink share content (without scanning HF `blobs/` as a regular file), `engine_canonical_priority` ranks the regular file first and then `is_hf_blob_path(dup.path)` safely skips replacing the symlink (`status: "skipped"`). Conservative and safe; no mutation occurs.
3. **`tests/migrate_tests.blood:1239` note (Info):** The builder's `bad_ts` test passes `source: placed, destination: "${placed}/"`; QA independently verified the non-same-path case (`ts_src2` -> `existing_f/` and `sym_to_f/`, both `rc=1` `SafetyRefused`).

### 15.5 Remaining Verification Gaps & Next Actions

1. **External Platform Gate (Required Before Tagging `v0.2.0` Release):** Run macOS Sequoia (`aarch64-apple-darwin`, APFS) smoke testing of `v0.2.0` mutating commands (`share`, `rollback`, `move`, symlinked `/tmp -> /private/tmp` paths, `QA-035`–`QA-041`) against `116079ebfcb88f473a2cdfed095f2fd46d61f477`.
2. **Untested Targets (`NOT TESTED`):** `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows, and `blood bench` microbenchmarks.
3. **Optional Follow-Up:** Address the two minor `commit_multi_shard_force_with_backups` error-path nits (§15.4 #1) during the next `src/migrate.blood` touch, and consider rebasing `agent/qa` QA test files (`tests/qa_gguf_cli_tests.blood:443-455`, `Random.Fixed`) when convenient.

---

## 16. External macOS Sequoia APFS Gate (`v0.2.0` @ `116079e`) — **`FAIL`**

**Reviewed Commit SHA:** `116079ebfcb88f473a2cdfed095f2fd46d61f477` (`116079e`, `agent/dev`)  
**Evidence Provenance:** User-supplied macOS Sequoia gate output *(not independently executed on macOS hardware by this Linux WSL2 container; Findings 2, 3, and 4 independently verified in code & Linux CLI against `c37ce81` in §17)*  
**macOS Host:** `macOS Sequoia 15.8.3 (24H241)`, `aarch64-apple-darwin` (`10` cores, `32 GiB` RAM, case-insensitive APFS `/dev/disk3s5`)  
**Toolchain:** `blood 0.0.25 (store vintage #e480e909)` | `Apple clang version 17.0.0 (clang-1700.4.4.1)` | Release binary `2,062,039` B Mach-O `arm64` (`0.2.0`, native without `BLOOD_CPU=generic`)

### 16.1 Verdict: **`FAIL` — Changes Requested on `v0.2.0` (`aarch64-apple-darwin` / APFS)**

Core build, `blood test` (`69/69`), VM (`3/3`), `blood bench` (6/6), `share`/`rollback`, APFS clones (`cp -c`), `move`/shard atomicity, `QA-038`–`QA-041` (`/tmp -> /private/tmp`, `O_NOFOLLOW`, `mkfifo`), and `v0.1.x` sanity all **passed**. However, macOS/APFS testing uncovered **2 real guardrail bypasses (`QA-042` High, `QA-043` Medium)** and **2 Low issues (`QA-044`, `QA-045`)**.

### 16.2 Supplied macOS Gate & Benchmark Summary (`116079e`)

- **Build/Lint/Test:** `blood load .` (`ok`), `blood check` (`ok`), `blood lint` (`0` err/warn, `7` pre-existing advice, `0` in `src/migrate.blood`/`tests/migrate_tests.blood`), `blood test` (`69/69`), VM (`3/3`, `cases=8`), `blood build --release --opt 3` (`2,062,039` B).
- **`phase0`:** `18/19` (`rc=1`) — `phase0.tests.T2` failed creating invalid UTF-8 (`0xFF`) filename on APFS (**`QA-045`**).
- **`blood bench` (`-O3`, macOS arm64):** `bench_blake3_1mb` `397,708 ns` (`2,636.5 MB/s`, `2.6 MiB`), `bench_gguf_parse_header` `5,033.2 ns` (`1,958.2 MB/s`, `1.7 MiB`), `bench_index_json_100` `503,521 ns` (`449.9 MB/s`, `4.3 MiB`), `bench_index_json_1000` `5,058,625 ns` (`447.9 MB/s`, `21.6 MiB`), `bench_sha256_1mb` `373,906 ns` (`2,804.4 MB/s`, `2.6 MiB`), `bench_xxh64_1mb` `41,009 ns` (`25,569.5 MB/s`, `2.5 MiB`).
- **Passed Live APFS Scenarios:** `share` dry-run defaults & `--dry-run --apply`, `share --apply --keep-backup` (`nlink=2`) + `rollback` (`backup_inode_swap`), double/traversal rollback (`rc=1`), pruned-backup `canonical_copy`, `ADR-008` writable `0644` Ollama warning (perms preserved), APFS `cp -c` clone `duplicates`/`share`/`rollback` (`shasum -a 256` identical), same-FS `move`/multi-shard/incomplete-shard/hard-link warnings, `QA-035` lowercase `manifests*/`/HF `blobs/`/`snapshots/`/`sha256-*`, `QA-036` `cd HF_ROOT/snapshots/abc`, `QA-038` (`/tmp` vs `/private/tmp`), `QA-039`, `QA-040`, `QA-041` (incl. `mkfifo <5s`), `v0.1.x` Ollama `manifests-v2/` + golden fixture read-only (`26` models, `1.99 GiB`, `1` disk).
- **Real cross-volume `EXDEV` `move` on macOS:** **`NOT TESTED`** (no second mounted volume/disk image provisioned).
- **Safety & Cleanup:** `~/.ollama`, `~/.lmstudio`, `~/.lmstudio/models`, `~/.cache/huggingface/hub` timestamps unchanged (`diff -u` exit `0`); `$WORK` cleaned up; golden fixture left untouched.

### 16.3 New Findings from macOS APFS Gate (`QA-042`–`QA-045`)

#### `QA-042` — HIGH: Case-Insensitive APFS Bypasses All `QA-035`/`QA-036` Engine-Store Guardrails
- **Reviewed Commits:** `116079e` *(also verified **STILL OPEN** at `c37ce81`)*
- **Affected Code:** `src/migrate.blood:170-225` (`is_ollama_manifest_or_internal_str`, `is_ollama_blob_path`, `is_hf_lock_path`, `is_hf_blob_path`, `is_hf_snapshot_path`)
- **Root Cause:** All five predicates match case-sensitively (`"/manifests-v2/"`, `"/blobs/sha256-"`, `"/models--"`, `"/blobs/"`, `"/snapshots/"`). On default case-insensitive APFS (`mkdir case_probe/blobs && test -d case_probe/Blobs` succeeded), uppercase variants resolve to the exact same engine directory.
- **Reproduction & Actual Behavior (`116079e` macOS APFS, all 5 exited `0`):**
  - `move --apply --force src.gguf "$OLLAMA_ROOT/Blobs/case_x.gguf"` → `rc=0`
  - `move --apply --force src.gguf "$OLLAMA_ROOT/Manifests-v2/case_x"` → `rc=0`
  - `move --apply --force src.gguf "$HF_REPO/Blobs/case_x.gguf"` → `rc=0`
  - `move --apply --force src.gguf "$HF_REPO/Snapshots/abc/case_x.gguf"` → `rc=0`
  - `move --apply --force src.gguf "$HOME/.ollama/models/Blobs/..."` → `rc=0`
  - *(Linux code-path confirmation on `c37ce81`: `move --apply --force src.gguf ollama/Blobs/sha256-...` exited `0`, confirming no ASCII lowercasing is performed.)*
- **Proposed Fix:** ASCII-lowercase candidate paths via `modelvault.model.to_lower_ascii` inside `guardrail_candidates` / all five `is_ollama_*` and `is_hf_*` predicates (unconditionally or on case-insensitive filesystems), and add regression tests for uppercase/mixed-case variants in `tests/migrate_tests.blood`.
- **Verification Status:** Open.

#### `QA-043` — MEDIUM: `is_ollama_blob_path` Only Protects `/blobs/sha256-`, Allowing Arbitrary Writes Into Ollama `blobs/`
- **Reviewed Commits:** `116079e` *(reproduced **STILL OPEN** live on Linux at `c37ce81`)*
- **Affected Code:** `src/migrate.blood:190-196` (`is_ollama_blob_path`)
- **Reproduction Steps:**
  - `modelvault move --apply --force src.gguf "$OLLAMA_ROOT/blobs/x.gguf"`
  - `(cd "$OLLAMA_ROOT/blobs" && modelvault move --apply src.gguf rel_into_ollama.gguf)`
  - `modelvault move --apply --force src.gguf "$HOME/.ollama/models/blobs/y.gguf"`
- **Expected Behavior:** Refuse with `SafetyRefused` (`rc=1`) because the entire Ollama `blobs/` subtree is engine-managed.
- **Actual Behavior:** Exited `0` on both macOS (`116079e`, all 4 variants incl. symlink) and Linux (`c37ce81`: `INFO QA-043 repro (c37ce81): move into ollama/blobs/x.gguf rc=0 created=True`).
- **Proposed Fix:** Protect the entire Ollama `blobs/` subtree (and configured/canonical `<ollama_dir>/blobs/`, `<ollama_dir>/manifests*/`, `<ollama_dir>/metadata/`), not only filenames prefixed with `sha256-`.
- **Verification Status:** Open.

#### `QA-044` — LOW: Hardcoded Stale Version String in `doctor` (`"modelvault 0.1.0"`)
- **Reviewed Commits:** `116079e` (`src/ops.blood:2164`) → **Updated to `0.3.0` in `c37ce81` (`src/ops.blood:2583`)**
- **Actual Behavior:** Reported `"modelvault 0.1.0 (Blood 0.0.25)"` on `0.2.0` binary (`116079e`). At `c37ce81`, live `doctor --json` reports `"experimental pre-alpha modelvault 0.3.0 (Blood 0.0.25)"`.
- **Proposed Fix (prevent future drift):** Derive `doctor`'s version string from a single shared version constant rather than hardcoding literals.
- **Verification Status:** Fixed by bump at `c37ce81` (recommend single-source-of-truth constant).

#### `QA-045` — LOW: `phase0.tests.T2` Fails on APFS Creating Invalid UTF-8 (`0xFF`) Filename
- **Reviewed Commits:** `116079e` *(still present at `c37ce81`)*
- **Affected Code:** `phase0/tests/phase0_tests.blood:27-48`
- **Actual Behavior:** `phase0` tests exit `1` (`18/19` passed) on macOS APFS because `open_mode_os(bad_path, CreateNew, 420u32)` fails with `std.sys.IoError` (`EINVAL`/`EILSEQ`).
- **Proposed Fix:** Mirror the root suite's `e38bc3d` portability pattern (unconditional mock/MemFs `list_lossless` test + graceful APFS `EINVAL`/`EILSEQ` skip on `Host`).
- **Verification Status:** Open.

- **APFS Clone Accounting Note (Info):** `duplicates` accurately labels `recoverable_bytes_mode: "logical_upper_bound"`, while `share` reports `saved_bytes` as logical size even though `cp -c` clones already share extents on disk (consider qualifying `share` `saved_bytes` as logical upper bound when clone status is unknown).

---

## 17. `v0.3.0` Independent QA Review (`agent/dev` @ `c37ce81`, `116079e..c37ce81`)

**Milestone:** ModelVault `v0.3.0` — Extended Format Inspectors, `config` Subcommand, & `--watch` Mode (atop `2e219a3` `QA-037` hardening)  
**Reviewed Commit SHA:** `c37ce818ce71f008202ca785601b8f885ca5f8de` (`c37ce81`, atop `116079e`)  
**Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`  
**Isolation:** Detached worktree `/tmp/mv-qa-c37ce81` and disposable `/tmp/mv-qa-c37ce81-*` fixtures (cleaned up on exit). Zero edits to `src/`, `agent/dev`, `main`, real user model directories, or external repositories.

### 17.1 Reviewed Commit Range (`116079e..c37ce81`)

| Commit | Summary | Diffstat |
|---|---|---|
| `2e219a3` | `fix(migrate): harden multi-shard force rollback and record v0.2.0 Linux QA PASS` | `4` files, `+93/-10` (`src/migrate.blood`, `tests/migrate_tests.blood`, docs) |
| `d29699b` | `feat(v0.3.0): add Safetensors, ONNX, MLX, split-shard GGUF inspect, config CLI, and watch mode` | `9` files, `+3363/-36` (`src/formats.blood` `1,907` lines, `src/{cli,index,model,ops}.blood`, `tests/`) |
| `c37ce81` | `docs(v0.3.0): add ADR-009 and update roadmap, README, AGENTS, progress, and QA handoff` | `6` files, `+130/-58` (`AGENTS.md`, `README.md`, `docs/`) |

### 17.2 Milestone Verdict & Acceptance-Criteria Checklist

- **Overall Milestone Verdict:** **`FAIL` — Release Hold (Changes Requested)** solely due to **inherited `QA-042` (High) and `QA-043` (Medium)** in `src/migrate.blood` (plus **`QA-045` Low** on APFS), discovered in the macOS APFS gate (§16) and confirmed still open in `c37ce81`.
- **New `v0.3.0` Feature Scope (`d29699b`, `2e219a3`):** **`PASS` on `x86_64-unknown-linux-gnu`** — all `74/74` automated tests, `3/3` VM property tests, `19/19` `phase0` tests, and `38/38` live adversarial CLI probes passed cleanly, with zero new blockers.

| Criterion / Area | Status | Evidence Summary |
|---|---|---|
| **Compiler, Lint, Build & Tests (`c37ce81`)** | **`PASS`** | `blood check` ok; `blood lint` exit `0` (`0` err/warn, `7` pre-existing `src/` advice); `blood test` `74/74`; VM `(VM)` `3/3` (`cases=8`); `phase0` `19/19` (Linux); release build `2,709,896` B (`2.58 MiB`, `--version` → `0.3.0`). |
| **`2e219a3` `QA-037` Hardening (`src/migrate.blood:1951-2038`)** | **`PASS`** | Diff audit verified `src_ok` gates `restore_dst` (`RollbackIncomplete` error reported if partial), and `created_baks` are cleaned up on post-rename `sync_dir_best_effort` errors. |
| **Safetensors Inspector (`src/formats.blood:400-980`)** | **`PASS`** | Valid w/ `--tensors` (`2/2`), huge header (`1<<60`), overlapping spans, `start>end`, past-EOF, `shape*dtype` mismatch, shape overflow (`[1<<32,1<<32]`), trailing garbage, invalid UTF-8 key all rejected (`rc=1`); `2 GiB` sparse streaming `rc=0`. |
| **ONNX Inspector (`src/formats.blood:988-1560`)** | **`PASS`** | Valid protobuf w/ `FLOAT` initializer (`ir_version=9`, `initializer_count=1`), plus deprecated group wire `3`, wire `6`, field `0`, truncated varint, overflowing 10-byte varint, truncated string, and invalid UTF-8 rejected (`rc=1`). |
| **MLX / Safetensors Package Dir (`src/formats.blood:1565-1907`)** | **`PASS`** | Plain `.safetensors` stays `mlx_qualified: false` (`format: "Safetensors"`); `quantization.bits=4` sets `mlx_qualified: true` + reports `missing_shards`; `../`, `/etc/passwd`, and `a\\b` in `weight_map` refused (`rc=1`, `SafetyRefused`). |
| **Split-Shard GGUF `inspect` (`src/ops.blood`)** | **`PASS`** | 2-shard group aggregates `found_shards: 2`, `total_tensors: 3`, `total_size_bytes: 336`, `consistent_architecture: true`; mismatched arch sets `false`; missing shard 2 reports `[2]`; single-file omits `shard_group`. |
| **`modelvault config` CLI (`src/ops.blood:2643-2807`)** | **`PASS`** | `show` absent, `init` creates, overwrite refused (`rc=1`), `--force` overwrites, `add-dir` normalizes & deduplicates trailing `/`, `validate` warns missing dir, corrupt JSON exits `1`. |
| **`scan --watch` / `verify --watch` (`src/ops.blood:2813-2980`)** | **`PASS`** | `--interval-ms 0` refused (`rc=1`), `2`-cycle `scan`/`verify` `rc=0`, unchanged watch prints `watch cycle 3 unchanged`, `SIGTERM` stops cleanly (`rc=0`). |
| **Engine Guardrails (`QA-042` High, `QA-043` Medium)** | **`FAIL`** | Still open in `c37ce81` (see §16.3): case-sensitive matching (`ollama/Blobs/sha256-...` `rc=0`) and `/blobs/sha256-` prefix gap (`ollama/blobs/x.gguf` `rc=0`). |
| **`QA-044` (`doctor` version string)** | **`PASS`** | Reports `"experimental pre-alpha modelvault 0.3.0 (Blood 0.0.25)"` (`src/ops.blood:2583`). |
| **`QA-045` (`phase0.tests.T2` APFS non-UTF-8)** | **`FAIL` (APFS)** | Still unpatched in `c37ce81` (`phase0/tests/phase0_tests.blood:27-48`). |
| **macOS APFS `v0.3.0`, `aarch64-linux`, `x86_64-darwin`, Windows, `blood bench`** | **`NOT TESTED`** | Not executed in this Linux WSL2 pass. |

### 17.3 New Low / Info Findings in `v0.3.0` (`c37ce81`)

1. **`QA-046` (Low — `src/ops.blood:2884, 2917, 2946, 2972`):** `--interval-ms` is not capped; in the `Signals.open` error fallback, `timeout_ns.to_i64()` wraps negative for huge values (e.g. `10_000_000_000_000`). Add a sensible max bound (e.g., `<= 86_400_000`).
2. **`QA-047` (Info/Low — `src/ops.blood:2681-2703`):** `run_config_init --force` writes via `save_config` without acquiring the sibling advisory lock used by `run_config_add_dir`.
3. **Minor Format Notes (Info):** `src/formats.blood:1109-1113` (`read_bounded_str`) uses `into_str_lossy()` without checking UTF-8 validity past `keep` bytes when `len > keep`; `src/formats.blood:1567` (`is_safe_shard_rel_name`) conservatively rejects any filename containing `".."` even without a slash.

### 17.4 Prioritized Builder Next Actions

1. **Fix `QA-042` (High — `src/migrate.blood:170-225`):** ASCII-lowercase candidate paths in `is_ollama_*` / `is_hf_*` guardrail checks so case-insensitive APFS (`Blobs/`, `Manifests-v2/`, `Snapshots/`) cannot bypass `QA-035`/`QA-036`. Add unit/E2E regression tests.
2. **Fix `QA-043` (Medium — `src/migrate.blood:190-196`):** Protect the entire Ollama `blobs/` subtree (and configured/canonical `<ollama_dir>/blobs/`, `manifests*/`, `metadata/`), not just `/blobs/sha256-`.
3. **Fix `QA-045` (Low — `phase0/tests/phase0_tests.blood:27-48`):** Make `T2` APFS-portable (mirror `e38bc3d`).
4. **Tidy Follow-Ups (`QA-044`, `QA-046`, `QA-047`, APFS clone `saved_bytes`):** Derive `doctor`'s version from a shared constant, cap `--interval-ms`, lock `run_config_init --force`, and qualify `share` `saved_bytes` as logical upper bound when clone status is unknown.
5. **Re-QA Gate:** After fixing `QA-042`, `QA-043`, and `QA-045`, mark the new commit SHA `ready_for_QA` for Linux re-verification plus macOS Sequoia APFS verification of `v0.2.0` + `v0.3.0`.

---

## 18. `QA-042`–`QA-047` Closure & `v0.3.0` Re-Verification (`agent/dev` @ `563efee`, `c37ce81..563efee`)

**Milestone:** ModelVault `v0.3.0` (incl. `v0.2.0` `QA-042`–`QA-047` remediation & `share saved_bytes` qualification)  
**Reviewed Commit SHA:** `563efee68a77c07aad2d5281b79ca07849a47ed5` (`563efee`, atop `c37ce81`)  
**Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8`  
**Isolation:** Detached worktree `/tmp/mv-qa-563efee` and disposable `/tmp/mv-qa-563efee-*` fixtures (cleaned up on exit). Zero edits to `src/`, `agent/dev`, `main`, real user model directories, or external repositories.

### 18.1 Reviewed Commit Range (`c37ce81..563efee`)

| Commit | Summary | Diffstat |
|---|---|---|
| `75c331d` | `fix(security,phase0): remediate QA-042..QA-047 and qualify share saved_bytes` | `7` files, `+249/-34` (`src/{cli,migrate,model,ops}.blood`, `phase0/tests/phase0_tests.blood`, `tests/{formats,migrate}_tests.blood`) |
| `563efee` | `docs(qa): record QA-042..QA-047 remediation and mark ready_for_QA` | `2` files, `+52/-30` (`docs/{HANDOFF,PROGRESS}.md`) |

### 18.2 Milestone Verdict & Acceptance-Criteria Checklist

- **Milestone Verdict:** **`PASS` on `x86_64-unknown-linux-gnu`** *(approves `v0.2.0` + `v0.3.0` Linux `x86_64` gate; **macOS Sequoia APFS re-verification of `563efee` remains pending** before final cross-platform `v0.2.0`/`v0.3.0` release sign-off)*.
- All **6** findings (`QA-042`–`QA-047`) plus the APFS clone `saved_bytes` qualification are **Verified Fixed / Addressed** on Linux (`29/29` adversarial live CLI probes passed, `75/75` workspace tests, `3/3` VM, `19/19` `phase0`).

| Criterion / ID | Status | Evidence Summary |
|---|---|---|
| **Compiler, Lint, Build & Tests (`563efee`)** | **`PASS`** | `blood check` ok; `blood lint` exit `0` (`0` err/warn, `7` pre-existing `src/` advice); `blood test` `75/75`; VM `(VM)` `3/3` (`cases=8`); `phase0` `19/19` (`ok: check`, `0` lint findings); release build `2,718,088` B (`2.59 MiB`, `--version` → `0.3.0`). |
| **`QA-042` (High — case-insensitive guardrails)** | **`PASS`** | **Verified Fixed (Linux; APFS confirmation pending).** ASCII-lowercased `guardrail_candidates` (`src/migrate.blood:115-134`); `10/10` live probes refused/skipped (`ollama/Blobs/`, `Blobs/sha256-*`, `Manifests-v2/`, `mAnIfEsTs-V2/`, `Manifests/`, `Metadata/`, `.ollama/models/Blobs/`, HF `Blobs/`, HF `Snapshots/abc/`, and `share` skipping uppercase `Blobs/`). |
| **`QA-043` (Medium — full Ollama `blobs/` & root subtrees)** | **`PASS`** | **Verified Fixed.** `is_ollama_blob_path` protects `/blobs/` (`src/migrate.blood:210-217`), plus `collect_ollama_root_prefixes` protects `blobs/`, `manifests/`, `manifests-*/`, and `metadata/` under configured `ollama_dir`, `$OLLAMA_MODELS`, and `$HOME/.ollama/models`. `8/8` live probes refused (`rc=1`, incl. `cd ollama/blobs` relative move, custom `ollama_dir`, and `OLLAMA_MODELS` `manifests-v3/` + `metadata/`). |
| **`QA-044` (Low — shared version constant)** | **`PASS`** | **Verified Fixed.** `MODELVAULT_VERSION = "0.3.0"` (`src/model.blood:312`) shared by `cli.parse_versioned` (`src/cli.blood:250`) and `doctor` (`src/ops.blood:2583`). |
| **`QA-045` (Low — `phase0.tests.T2` APFS portability)** | **`PASS` (Linux)** | Code audit (`phase0/tests/phase0_tests.blood:27-97`) confirms unconditional `MockNonUtf8ListFs` on `MemFs` + graceful `EINVAL`/`.MacOs` skip on `Host`; Linux `phase0` `19/19`. *(macOS APFS run pending.)* |
| **`QA-046` (Low — `--interval-ms` cap)** | **`PASS`** | **Verified Fixed.** `MAX_WATCH_INTERVAL_MS = 86_400_000`; `scan`/`verify --watch` refuse `10_000_000_000_000`, `86_400_001`, and `0` (`rc=1`), and `50 ms` `2` cycles exits `0`. |
| **`QA-047` (Info/Low — `config init --force` lock)** | **`PASS`** | **Verified Fixed.** Acquires sibling advisory lock across `exists_os` check and `save_config(..., false)` (`src/ops.blood:2687-2697`); live `init` / overwrite refuse / `--force` `(0,1,0)`. |
| **APFS Clone `saved_bytes` Qualification** | **`PASS`** | `ShareResult.saved_bytes_mode == "logical_upper_bound"` in JSON and `(logical upper bound)` in human output. |
| **Regression Sanity (`share`/`rollback`, Safetensors)** | **`PASS`** | `share --apply --keep-backup` (`applied=1`), `rollback` (`backup_inode_swap`), and Safetensors `inspect` (`tensor_count=1`) all passed. |
| **macOS Sequoia APFS re-run (`563efee`), `aarch64-linux`, `x86_64-darwin`, Windows, `blood bench`** | **`NOT TESTED`** | Pending external macOS APFS run (`BLOCKED` in this Linux WSL2 container). |

### 18.3 Exact Commands, Exit Codes & Evidence (`563efee`)

| Command | Exit | Key Output |
|---|---|---|
| `git -C /tmp/mv-qa-563efee rev-parse HEAD` | `0` | `563efee68a77c07aad2d5281b79ca07849a47ed5` |
| `blood check` | `0` | `ok: check` |
| `blood lint` | `0` | `0` errors, `0` warnings, `7` pre-existing `src/` advice items |
| `blood test` | `0` | `ok listed=0 picked=75 executed=75 passed=75 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `M1`, `M2`, `M3` `pass cases=8`; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `(cd phase0 && blood check && blood lint && blood test)` | `0` | `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` |
| `blood build modelvault.main --release --opt 3 -o /tmp/mv-qa-563efee-bin` | `0` | `2,718,088` bytes (`2.59 MiB`); `--version` → `0.3.0` |
| Live adversarial CLI battery (`QA-042`–`QA-047` + sanity) | `0` | `29/29` passed (`0` failed); `1` Info edge note logged below |

### 18.4 Minor Non-Blocking Notes & Next Actions

- **Symlinked `OLLAMA_MODELS` / `cfg.ollama_dir` (Info — `src/migrate.blood:142-170`):** `collect_ollama_root_prefixes` normalizes root strings lexically without also adding `Fs.resolve(...)`. For a custom-named symlinked `OLLAMA_MODELS` (`sym_env_store -> env_store`), targeting `env_store/manifests-v3/via_real.gguf` exited `0` (while `blobs/`, `manifests/`, `manifests-v2/`, and `ollama/metadata/` remain blocked). Consider pushing `Fs.resolve(od)` alongside lexical paths in a future pass (helpful on macOS `/tmp -> /private/tmp`).
- **Over-broad `/blobs/` note (Info — `src/migrate.blood:213`):** `is_ollama_blob_path` now blocks any path containing `/blobs/` regardless of engine (safe and intentional for `QA-043`, minor UX caveat if a user names a custom directory `blobs/`).
- **Next Action:** Run macOS Sequoia (`aarch64-apple-darwin`, case-insensitive APFS) re-verification against `563efee68a77c07aad2d5281b79ca07849a47ed5` covering `QA-042`, `QA-043`, `QA-045` (`phase0` `19/19`), `v0.2.0` mutating commands, and `v0.3.0` inspectors/`config`/`--watch` before tagging `v0.3.0`.

---

## 19. External macOS Sequoia APFS Gate & Final `v0.2.0` + `v0.3.0` Sign-Off (`563efee`)

**Reviewed Commit SHA:** `563efee68a77c07aad2d5281b79ca07849a47ed5` (`563efee`, `agent/dev`; source identical at `da3b399`)  
**Evidence Provenance:** User-supplied macOS Sequoia gate output *(not independently executed on macOS hardware by this Linux WSL2 container; combined with independent Linux `x86_64` verification in §18)*  
**macOS Host:** `macOS Sequoia 15.8.3 (24H241)`, `aarch64-apple-darwin` (`10` cores, `32 GiB` RAM, case-insensitive APFS `/dev/disk3s5`)  
**Toolchain:** `blood 0.0.25 (store vintage #e480e909)` | `Apple clang version 17.0.0 (clang-1700.4.4.1)` | Release binary `2,343,495` B Mach-O `arm64` (`0.3.0`, native without `BLOOD_CPU=generic`)

### 19.1 Final Verdict: **`PASS` — Approved for `v0.2.0` + `v0.3.0` Release**

*(Approved on **`x86_64-unknown-linux-gnu`** and **`aarch64-apple-darwin` (macOS Sequoia APFS)** only. Does **not** claim verification of `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows, or real cross-volume macOS `EXDEV` `move`, which remain `NOT TESTED`.)*

### 19.2 Supplied macOS Sequoia (`563efee`) Gate & Smoke Summary

| Area / Check | RC | Status & Evidence |
|---|---|---|
| **Build, Lint & Tests** | `0` | **`PASS`** — `blood load`/`check`/`lint` (`0` err/warn, `7` pre-existing `src/` advice); `blood test` **`75/75`**; VM **`3/3`** (`cases=8`); `phase0` **`19/19` on APFS (`QA-045` closed)**; release binary `2,343,495` B (`0.3.0`). |
| **`blood bench` (`-O3`, macOS arm64)** | `0` | **`PASS`** — `bench_blake3_1mb` `348,641 ns` (`3,007.6 MB/s`, `2.6 MiB`), `bench_gguf_parse_header` `5,124.8 ns` (`1,923.2 MB/s`, `1.7 MiB`), `bench_index_json_100` `482,982 ns` (`469.1 MB/s`, `2.6 MiB`), `bench_index_json_1000` `5,013,667 ns` (`452.0 MB/s`, `24.4 MiB`), `bench_sha256_1mb` `366,456 ns` (`2,861.4 MB/s`, `2.5 MiB`), `bench_xxh64_1mb` `40,323 ns` (`26,004.3 MB/s`, `2.5 MiB`). |
| **`QA-042` (High — case-insensitive APFS)** | `1` / `0` | **`PASS` (Closed)** — `9/9` uppercase/mixed-case `move --apply --force` targets refused (`SafetyRefused`, absent); `share --apply` with uppercase `Blobs/` skipped (`applied_count=0`). |
| **`QA-043` (Medium — full Ollama `blobs/` & roots)** | `1` | **`PASS` (Closed)** — `3/3` `$OLLAMA_ROOT/blobs/`, `~/.ollama/models/blobs/`, and `cd blobs` refused; `5/5` non-`ollama`-named configured `ollama_dir` & `OLLAMA_MODELS` probes refused. *(Known §18.4 symlinked `OLLAMA_MODELS` info probe still `rc=0`.)* |
| **`QA-044` / `QA-046` / `QA-047` / Clone Label** | `0`/`1` | **`PASS` (Closed)** — `doctor` reports `0.3.0`; `--interval-ms` `0`/`86400001`/`10T` refused (`6/6`), `50 ms` `2` cycles `rc=0` (`2/2`); `config` lifecycle passed; `share` reports `"saved_bytes_mode": "logical_upper_bound"` and `(logical upper bound)`. |
| **`v0.2.0` APFS Smoke Battery** | `0`/`1` | **`PASS`** — `share`/`rollback` (`backup_inode_swap`, `canonical_copy`, double/traversal refused), APFS `cp -c` clones (`shasum -a 256` identical), same-FS `move`/multi-shard/incomplete-shard, `QA-038` (`/tmp` vs `/private/tmp`), `QA-039`, `QA-040`, `QA-041` (incl. `mkfifo <5s`). |
| **Real cross-volume `EXDEV` `move` on macOS** | — | **`NOT TESTED`** (single mounted volume). |
| **`v0.3.0` APFS Smoke Battery** | `0`/`1` | **`PASS`** — Safetensors (`--tensors`, `huge_hdr`, `overlap`, `mismatch`, `bad_utf8`, `sparse_2gib`), ONNX (valid + `4` malformed), MLX/Safetensors package (`mlx_qualified` `false`/`true`, `missing_shards`, `3` traversal refusals), split-shard GGUF (`found_shards: 2`, arch mismatch, `missing_shards: [2]`, single omits `shard_group`), `scan --watch` + `SIGTERM` (`rc=0`), and golden read-only fixture (`26` models, `1.99 GiB`, `doctor` `0.3.0`). |
| **Safety & Cleanup** | `0` | Real host dir timestamps (`~/.ollama`, `~/.lmstudio`, `~/.lmstudio/models`, `~/.cache/huggingface/hub`): `diff -u` exit `0`; `$WORK` and worktree removed; golden fixture untouched. |

### 19.3 Non-Blocking Follow-Up Notes

1. **`QA-048` (Low/Info — `src/formats.blood:707, 785-792`):** Binary payload trailing bytes past the last tensor's `data_offsets` end are accepted (`trailing.safetensors`: `data_offset=142`, `total_tensor_bytes=48`, `size_bytes=206` → `rc=0`). Note that **JSON header** trailing garbage IS already rejected (`!root.at_end()` at line `785`); rejecting trailing binary payload bytes would match the stricter `safetensors` reference spec (`buffer_end == payload_len`) if desired.
2. **Symlinked `OLLAMA_MODELS` / `cfg.ollama_dir` (Info — `src/migrate.blood:142-170`, §18.4):** Still reproduces on macOS (`real_ol/manifests-v3/via_real.gguf` `rc=0`). Optionally push `Fs.resolve(od)` alongside lexical paths in a future hardening pass.
3. **Untested Targets (`NOT TESTED`):** `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows, and real cross-volume macOS `EXDEV` `move`.
   - **`aarch64-unknown-linux-gnu` Cross-Compile Probe (`563efee`, `x86_64` WSL2 Host):** `blood build modelvault.main --release --opt 3 --target aarch64-unknown-linux-gnu` **completed compilation/codegen all the way to the native link step** with zero ModelVault/Blood errors, then failed at link (`RC=1`: `ld.bfd: unrecognised emulation mode: aarch64linux`; `nix`-wrapped `clang` on this `x86_64-unknown-linux-gnu` host has no `aarch64` cross-linker or `qemu-aarch64`). No model files were downloaded onto this `x86_64` host; native `aarch64-unknown-linux-gnu` build + execution remains **`BLOCKED` / `NOT TESTED`** until run on an actual `arm64` Linux host.

### 19.4 Final Recommendation

**Approved to tag/finalize `v0.3.0` (`563efee` / `da3b399`).** All blocking findings across `v0.1.x`, `v0.2.0`, and `v0.3.0` (`QA-001`–`QA-047`, `REG-1`/`REG-2`, `OBS-1`–`OBS-3`, `PERF-1`) are closed on both Linux `x86_64` and macOS Sequoia `arm64` APFS. *(Superseded for Windows `x86_64` by §20 below.)*

---

## 20. Cross-Platform Consolidated Verification (`563efee`) — Linux `arm64` & macOS `EXDEV` `PASS`, Windows `x86_64` **`FAIL`**

**Tested Target Commit:** `563efee68a77c07aad2d5281b79ca07849a47ed5` (`563efee`, `agent/dev`; source identical at `da3b399`, `f604bac`, and `8d686ad`)  
**Evidence Provenance:** User-supplied multi-platform consolidated test output (macOS Sequoia `arm64` incl. real APFS `EXDEV`, native OrbStack Linux `arm64`, Rosetta 2 `x86_64-apple-darwin`, and native Windows `x86_64-pc-windows-msvc` NTFS). Not independently executed on those hosts by this Linux `x86_64` QA VM; **all cited source lines and root causes were independently audited against a detached read-only worktree at `563efee` (`/tmp/mv-qa-563efee`)**.  
**Date:** 2026-12-30  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 20.1 Updated Cross-Platform Verdict Matrix (`563efee`)

| Target Triple | Method | Binary | Suites (`blood test` / VM / `phase0`) | Key Additions / Outcome | Status |
|---|---|---|---|---|---|
| `x86_64-unknown-linux-gnu` | **Independent QA** (WSL2, §18) | `2,718,088` B (`0.3.0`) | `75/75`, `3/3` (`cases=8`), `19/19` | `29/29` adversarial CLI battery | **`PASS`** |
| `aarch64-apple-darwin` | **External Native** (macOS Sequoia `15.8.3`, APFS) | `Mach-O arm64` `2,343,495` B (`0.3.0`) | `75/75`, `3/3` (`cases=8`), `19/19` | Now includes **real APFS `EXDEV` `64 MiB` `.dmg` `move`** (`dev=16777234 -> 16777239`) | **`PASS`** |
| `aarch64-unknown-linux-gnu` | **External Native** (OrbStack Ubuntu `24.04.5` `aarch64`, `clang 18.1.3`) | `ELF aarch64` stripped `2,202,944` B (`0.3.0`) | `75/75`, `3/3` (`cases=8`), `19/19` | `scan`, `share`, `rollback`, Linux `EXDEV` (`/tmp -> /dev/shm`), `verify --all`, `doctor`, `blood bench` `6/6` | **`PASS`** |
| `x86_64-apple-darwin` | **External Cross-Build + Rosetta 2** *(not native Intel)* | `Mach-O x86_64` `2.6M` (`0.3.0`) | `NOT TESTED` natively (no `macos-x86_64` Blood tarball) | Full CLI smoke, `QA-042`, SHA-256 parity under `arch -x86_64` | **`PASS (Rosetta 2)`** |
| `x86_64-pc-windows-msvc` | **External Native** (Win `10.0.26300` `26H2`, NTFS `C:\` & `D:\`, `clang 23.1.7`, MSVC `14.44.35207`) | `2,725,888` B (`0.3.0`) | `46/75` (26 symlink, 3 non-symlink), `3/3` VM, `16/19` `phase0` (`T5` `df`, `T6/T7` & `T9` symlinks), `blood bench` `6/6` | **Release Hold on Windows:** Critical `\` guardrail bypass (`21/23`), `df.exe` `available_bytes: 0`, trailing `\`, open-handle cleanup, `config add-dir` dedup, `C:rel` traversal | **`FAIL`** |

### 20.2 Key Benchmark Parity (`blood bench`, `-O3`, `563efee`)

| Benchmark | macOS `arm64` (median / MB/s / RSS) | Linux `arm64` (median / MB/s / RSS) | Windows `x86_64` (median / MB/s / RSS) |
|---|---:|---:|---:|
| `bench_blake3_1mb` | `348,641 ns` / `3,007.6 MB/s` / `2.6 MiB` | `324,851 ns` / `3,227.9 MB/s` / `2.7 MiB` | `551,825 ns` / `1,900.2 MB/s` / `4.8 MiB` |
| `bench_sha256_1mb` | `366,456 ns` / `2,861.4 MB/s` / `2.5 MiB` | `366,647 ns` / `2,859.9 MB/s` / `2.7 MiB` | `607,750 ns` / `1,725.3 MB/s` / `4.7 MiB` |
| `bench_xxh64_1mb` | `40,323 ns` / `26,004.3 MB/s` / `2.5 MiB` | `40,703 ns` / `25,761.9 MB/s` / `2.7 MiB` | `82,338 ns` / `12,735.1 MB/s` / `4.7 MiB` |
| `bench_gguf_parse_header` | `5,124.8 ns` / `1,923.2 MB/s` / `1.7 MiB` | `4,746.5 ns` / `2,076.5 MB/s` / `1.9 MiB` | `18,180 ns` / `542.1 MB/s` / `3.9 MiB` |
| `bench_index_json_100` | `482,982 ns` / `469.1 MB/s` / `2.6 MiB` | `501,942 ns` / `451.4 MB/s` / `2.5 MiB` | `1,321,825 ns` / `171.4 MB/s` / `4.5 MiB` |
| `bench_index_json_1000` | `5,013,667 ns` / `452.0 MB/s` / `24.4 MiB` | `4,945,377 ns` / `458.2 MB/s` / `6.6 MiB` | `14,149,700 ns` / `160.1 MB/s` / `9.7 MiB` |

*(Observation: `bench_index_json_1000` peaked at `24.4 MiB` RSS on macOS vs `6.6 MiB` on Linux `arm64` and `9.7 MiB` on Windows `x86_64` — likely allocator/RSS accounting differences.)*

### 20.3 Source-Audited New Findings (`QA-049`–`QA-056`, plus Existing `QA-048` & §18.4 Info)

#### Programming Bugs in ModelVault

| ID | Severity | Platform | Source Location (`563efee`) | Verified Root Cause & Observed Evidence |
|---|---|---|---|---|
| **`QA-049`** | **CRITICAL** | Windows `x86_64` *(Release Blocker)* | `src/migrate.blood:130-289` | **`SafetyRefused` guardrail bypass on `\` and drive-letter paths (`21/23` bypassed with `rc=0`).** `with_leading_slash` (`:130-133`), `guardrail_candidates` (`:152-168`), `collect_ollama_root_prefixes` (`:176-204`), `is_ollama_root_internal_str` (`:206-221`), `is_ollama_manifest_or_internal_str` (`:235-244`), `is_ollama_blob_path` (`:255-262`), and `is_hf_*` (`:264-289`) match `/` without normalizing `\` → `/` (and `with_leading_slash` prepends `/` to `C:\...`). Only forward-slash relative paths (`Blobs/rel_x.gguf`, `2/8`) were refused. |
| **`QA-050`** | **HIGH** | Windows `x86_64` *(Release Blocker)* | `src/fs.blood:1017-1035`, `phase0/src/fs_ops.blood:226-250` | **Mixed code + host-tool bug: POSIX `df -Pk` returns `available_bytes: 0` on Windows.** Scoop's `uutils-coreutils` `df.exe` returns `\Device\HarddiskVolume3 98304 35472 0 100%` (96 MiB EFI volume) for both `C:\` and `D:\`. Breaks `storage`, `doctor` (`low free disk space: 0 B available`), cross-drive `C:\ -> D:\` `EXDEV` `move`, `share --prune-backup` (`canonical_copy`) rollback, `M1 StorageInfo`, and `phase0 T5`. |
| **`QA-051`** | **HIGH** | Windows `x86_64` | `src/migrate.blood:2306` | **Trailing backslash omitted in `QA-040` check.** `options.destination.trim().ends_with("/")` does not check `ends_with("\\")`, causing `move a.gguf new_dir\ --apply` to fail `I/O error (NotFound)` (`existing_file\` and `ms_out_dir\` passed). |
| **`QA-052`** | **MEDIUM** | Windows `x86_64` | `src/migrate.blood:2271-2275` | **Same-FS `move` leaves destination hard link behind when `remove_os(source)` fails.** Under a Windows open read handle (`CreateFileW` `GENERIC_READ`, `FILE_SHARE_READ`, no `FILE_SHARE_DELETE`), `link_os` succeeds then `remove_os` fails `Denied` (`rc=1`), but `linked_dsts` is never unlinked (leaving `locked_moved.gguf` behind). |
| **`QA-053`** | **MEDIUM** | Windows `x86_64` | `src/ops.blood:2733-2743` | **`config add-dir` fails to deduplicate Windows trailing `\`.** `std.path.normalize` leaves `C:\dir` and `C:\dir\` distinct, storing duplicate `custom_dirs` entries. |
| **`QA-054`** | **MEDIUM** | Windows `x86_64` | `src/formats.blood:1565-1571` | **`is_safe_shard_rel_name` accepts Windows drive-relative paths (`C:rel.safetensors`).** Rejects `/`, `\`, and `..` but not `:` (allows `C:rel.safetensors` and NTFS alternate data stream names). |
| **`QA-055`** | **LOW** | Cross-Platform (`EXDEV --force`) | `src/migrate.blood:584-650, 2752` | **`move --apply --force` onto an already-indexed destination does not refresh the overwritten destination entry in `VaultIndex`.** `refresh_index_paths` matches only `old_paths` (`sources`). On real macOS APFS `EXDEV` `move --apply --force`, `verify --all` immediately flagged `vol2/m1.gguf` as `modified` (mtime changed by overwrite). |
| **`QA-056`** | **LOW** | Windows Unit Tests | `tests/cli_e2e_tests.blood:1508`, `tests/formats_tests.blood:455` | **Two non-symlink unit test failures on Windows:** (1) `QA-032` (`other_after == 0` failed `1 != 0`, stale `malformed_gguf` eviction mismatch under Windows separators); (2) `v0.3.0 split-shard GGUF inspect aggregation...` (`assert ci_fault is .Err(_)` failed; `FaultFs` `match_prefix: "/cfg/"` mismatch on Windows config path separators). |
| **`QA-048`** | **Low/Info** *(Existing)* | macOS / Linux | `src/formats.blood:707, 785-792` | Binary payload trailing bytes past the last tensor's `data_offsets` end remain accepted on macOS (`trailing.safetensors`: `16` extra bytes → `rc=0`). JSON header trailing garbage *is* already rejected (`!root.at_end()`). *(Note: Windows report logged `rc=1` for trailing garbage — confirm test fixture tested binary payload vs header JSON.)* |
| **§18.4 Info** | **Info** *(Existing)* | macOS / Linux | `src/migrate.blood:176-204` | `collect_ollama_root_prefixes` still does not also push `Fs.resolve(od)`; symlinked non-`ollama`-named `OLLAMA_MODELS -> real_ol` targeting `real_ol/manifests-v3/via_real.gguf` still returned `rc=0` on macOS. |

#### Platform / System Limits & Harness Notes (NOT ModelVault Bugs)

- **Windows symlinks (`SYMLINK_ALLOWED=False`, Developer Mode off, Blood `0.0.25` `ENOSYS`):** Accounts for `26` of `29` root test failures (`IoError (tag 1)`), `2` of `3` `phase0` test failures (`T6/T7`, `T9`), and `2` `BLOCKED` smoke checks (HF cache symlink discovery, `QA-041` symlink backup rejection).
- **Test-harness key notes (confirmed against `563efee`):** `MoveResult` emits `"moved"` (`src/model.blood:588`), not `"files"`; split-shard GGUF JSON emits `"missing_shards"`, not `"missing_shard_indices"`.
- **Existing minor note (unverified in this pass):** macOS report notes `scan` human formatter previously printed `[warn:...]` for `DiagnosticSeverity.Info` (`unreferenced_ollama_blob`).

### 20.4 Safety & Environment Notes (Supplied Runs)

- Real user directories untouched across both macOS (`diff -u` exit `0`) and Windows (`LastWriteTimeUtc` identical on `C:\Users\milin\.ollama`; `.lmstudio` and `.cache\huggingface\hub` remained missing).
- Temporary worktrees, `$WORK` dirs, `.dmg`, and `D:\mv-win-qa-xdev-*` cleaned up; persistent tiny synthetic fixture (`2,817` B) retained at `D:\modelvault-test-models` for manual checks.
- **Unchanged Untested Scope:** Native `x86_64-apple-darwin` hardware & native `blood test`, HTTP/TLS downloads, user-facing inference benchmarking (`ADR-009`), and native APFS `getattrlist` / Linux `FIEMAP` CoW extent detection (`logical_upper_bound` remains in place).

---

## 21. Independent Linux Re-QA of `QA-049`–`QA-056` Remediation (`031eabc` / `5f0adfc`) — **`FAIL` (`QA-057` Extended-Length Bypass + `QA-058` Test Inode Reuse)**

**Reviewed Target Commit:** `031eabcd3359393f6ac65c36ef692bdae0daf7ce` (`031eabc`; source commit `5f0adfc`, range `563efee..031eabc`, `10` files, `+504/-83`)  
**Host / Environment:** `Linux devbox 6.18.65 x86_64` (`overlay` filesystem on `/`, `/tmp`, and `/home/antigravity`; `tmpfs` on `/dev/shm`), `blood 0.0.25 (store vintage #e480e909)` (SHA-256 verified archive `0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84`), `Ubuntu clang version 18.1.3 (1ubuntu1)`  
**Isolation:** Detached read-only worktree `/tmp/mv-qa-031eabc` (removed after verification); synthetic temp fixtures only; real host model directories untouched.  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 21.1 Verdict Summary

- **`x86_64-unknown-linux-gnu` (`031eabc`):** **`FAIL`** — `blood test` exited **`76/77`** due to **`QA-058`** (`tests/migrate_tests.blood:1336`, `overlayfs` same-path inode reuse `10/10`), and live adversarial CLI testing uncovered **`QA-057`** (`\\?\C:\custom_ol\manifests-v3\x.gguf` extended-length path bypasses `cfg.ollama_dir` guardrails with **`rc=0`**).
- **`x86_64-pc-windows-msvc`:** **`FAIL` / Release Hold (unchanged)** — native Windows re-verification of `031eabc` (`DriveInfo`, NTFS open-handle `remove_os` rollback, `QA-056` unit tests) has **not** yet been executed (`NOT TESTED` on this Linux host), and **`QA-057`** directly affects Windows `\\?\` paths emitted by Win32 / `std.sys.Fs.resolve`.
- **`aarch64-apple-darwin`, `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`:** `NOT TESTED` at `031eabc` (prior `PASS` at `563efee` remains in §19–§20).

### 21.2 Canonical Gate Results (`031eabc`, `/tmp/mv-qa-031eabc`)

| Gate | Command | Result | Details |
|---|---|---|---|
| **Toolchain Pin** | `blood --version` | **PASS** | `blood 0.0.25 (store vintage #e480e909)` |
| **Load & Check** | `blood load . && blood check` | **PASS** | `ok: load` \| `ok: check` |
| **Linter** | `blood lint` | **PASS** | Exit `0`; `0` errors, `0` warnings, `7` pre-existing `src/` `advice` findings |
| **Full Test Suite** | `blood test` | **`FAIL`** | `listed=0 picked=77 executed=77 passed=76 failed=1 skipped=0 refused=0` (`tests/migrate_tests.blood:1336`, see `QA-058`) |
| **VM Property Suite** | `blood test --engine vm -k "(VM)"` | **PASS** | `ok listed=0 picked=3 executed=3 passed=3 failed=0` (`cases=8` each) |
| **Phase 0 Suite** | `(cd phase0 && blood load . && blood check && blood lint && blood test)` | **PASS** | `ok: load` \| `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0` |
| **Release Binary** | `blood build modelvault.main --release --opt 3 -o target/modelvault` | **PASS** | `2,718,112` B; `--version` → `0.3.0`; `strings` confirms escaped `$d=[System.IO.DriveInfo]::new('` |
| **Microbenchmarks** | `blood bench` | **`NOT TESTED`** | Skipped (no hashing/parsing/JSON hot-path changes in `5f0adfc`) |

### 21.3 Verification Status of `QA-049`–`QA-056`, §18.4, and `QA-048`

| Item | Status at `031eabc` | Evidence (Source Audit + Live CLI Probes) |
|---|---|---|
| **`QA-049`** (CRITICAL) | **Partially Fixed — `QA-057` Remains** | `24/24` backslash, relative, drive-relative (`C:Blobs\...`, `c:custom_ol\manifests-v3\z.gguf`), UNC (`\\srv\share\...`), `..`-traversal, case-variant, and protected-source probes refused (`rc=1`, `refused unsafe operation`), plus `\\?\C:\Users\u\.ollama\models\Blobs\x.gguf` refused via `/blobs/`. **Bypass:** `\\?\C:\custom_ol\manifests-v3\x.gguf` returned **`rc=0`** (`src_exists=False, moved_exists=True`), and `//?/C:/custom_ol/manifests-v3/y.gguf` bypassed guardrails (failing later `Permission denied` at `/?/C:/...`) — logged as **`QA-057`**. |
| **`QA-050`** (HIGH) | **Code Audited (`NOT TESTED` on Windows)** | `src/fs.blood:1019-1097` and `phase0/src/fs_ops.blood:230-262` add zero-FFI PowerShell `[System.IO.DriveInfo]` fallback (`strings` confirms literal `$d=[System.IO.DriveInfo]::new('`). Gaps noted in `QA-057` (`win_drive_letter` misses `\\?\` / `//?/`, and `phase0/src/fs_ops.blood:246` parses single trimmed line instead of iterating `lines`). |
| **`QA-051`** (HIGH) | **Verified Fixed (Linux)** | `src/migrate.blood:2378-2381`; `new_tb_dir\` creates directory with `tb.gguf` (`rc=0`), multi-shard `ms_out_bs\` creates directory with both shards (`rc=0`), and existing file `existing_f\` refuses `SafetyRefused` (`rc=1`). *(Cosmetic wording at `:2430`: says `"ends with '/'"` even for `\`.)* |
| **`QA-052`** (MEDIUM) | **Verified by Audit & Unit Test (`NOT TESTED` on Windows NTFS)** | `src/migrate.blood:2329-2345` rolls back both already-unlinked shards (`link_os(dests[j], sources[j])` then `remove_quiet_one(dests[j])`) and still-linked shards (`linked_dsts[k]`) when `remove_os(sources[i])` fails. |
| **`QA-053`** (MEDIUM) | **Verified Fixed (Linux)** | `src/ops.blood:2733-2743`; `config add-dir` deduplicates `C:\dir`, `C:\dir\`, and `C:/dir/` (`dirs=['C:\\dir']`). *(Minor Info: `c:\dir` vs `C:\dir` drive-letter case is not folded.)* |
| **`QA-054`** (MEDIUM) | **Verified Fixed (Linux)** | `src/formats.blood:1565-1576`; `is_safe_shard_rel_name` rejects `C:rel.safetensors`, `model.safetensors:stream`, and `sub\m.safetensors` (`rc=1`, `refused unsafe operation`). |
| **`QA-055`** (LOW) | **Verified Fixed (Linux, same-FS & `EXDEV`)** | `src/migrate.blood:619-745, 2590, 2825`; `move --apply --force` onto already-indexed destination passes `verify --all` (`checked: 1, ok: 1`, `rc=0`) on both same-FS and `/tmp -> /dev/shm` `EXDEV`. *(Minor Info: stale `malformed_gguf` diagnostic for overwritten destination remains in `idx.diagnostics` at `:738`.)* |
| **`QA-056`** (LOW) | **Code Audited (`NOT TESTED` on Windows)** | `src/ops.blood:695-696, 783` (`path_is_under_root`, `diag_dedup_key`) and `src/fs.blood:489-491` (`FaultFs.rule_matches`) normalize `\` → `/`. *(Minor Info: `src/ops.blood:722-740` `root_in_list` and `src/migrate.blood:654-675` `refresh_index_paths_inner` still omit `normalize_slashes`.)* |
| **§18.4 Info** | **Verified Fixed (Linux)** | `src/migrate.blood:192-230` (`push_ollama_root_with_resolved`); symlinked non-`ollama`-named `OLLAMA_MODELS` refuses both `real_ol/manifests-v3/via_real.gguf` and `real_ol/blobs/via_real_blob.gguf` (`rc=1`). |
| **Overlayfs `st_dev`** | **Code Audited** | `src/migrate.blood:2262-2267` compares `src_parent` vs `dst_parent` instead of `sources[0]` vs `dst_parent` in `attempt_same_fs_move`. |
| **`QA-048`** (Low/Info) | **Still Open / Deferred** | `trailing.safetensors` with 16 binary trailing bytes still returns `rc=0`. |

### 21.4 New Findings (`QA-057`, `QA-058`)

#### `QA-057` — Windows Extended-Length Prefix (`\\?\` / `//?/`) Bypasses Custom Ollama Root Guardrails & `win_drive_letter`
- **Severity:** **Medium** (Windows Release Blocker alongside `QA-050` native re-test — `std.sys.Fs.resolve` / Win32 APIs routinely return `\\?\C:\...`)
- **Locations:** `src/migrate.blood:134-150` (`with_leading_slash`), `src/fs.blood:1019-1032` (`win_drive_letter`), `phase0/src/fs_ops.blood:231-235`
- **Reproduced Evidence (Linux CLI against `031eabc` with `cfg.ollama_dir = "C:\\custom_ol"`):**
  - `move src.gguf '\\?\C:\custom_ol\manifests-v3\x.gguf' --apply --force` → **`rc=0`** (`src_exists=False`, `moved_exists=True`).
  - `move src2.gguf '//?/C:/custom_ol/manifests-v3/y.gguf' --apply --force` → bypassed `SafetyRefused` (failed later `I/O error (Denied)` at `/?/C:/custom_ol/manifests-v3`).
  - Root cause: `with_leading_slash` normalizes `\\?\C:\...` to `/?/C:/...`, which does not prefix-match `c:/custom_ol/`. Similarly, `win_drive_letter` checks `path.byte(1) == ':'` and returns `.None` on `\\?\C:\...` (falling back to `df.exe` on Windows).
- **Recommended Fix:** Strip an optional leading `\\?\` / `//?/` (and `/?/` after `std.path.normalize`) in `with_leading_slash`, `win_drive_letter`, and `phase0/src/fs_ops.blood:231` when followed by a drive letter (`X:/` or `X:\`). Also iterate lines in `phase0/src/fs_ops.blood:246` matching `src/fs.blood:1071`. Add regression tests for `\\?\C:\custom_ol\manifests-v3\x.gguf` and `win_drive_letter("\\\\?\\C:\\...")`.

#### `QA-058` — `tests/migrate_tests.blood:1330-1336` Fails on `overlayfs` Due to Same-Path Inode Reuse (`76/77`)
- **Severity:** **Low** (Test Bug — production `run_rollback` behavior verified correct)
- **Location:** `tests/migrate_tests.blood:1330-1336` (`QA-041` regular-file swap check)
- **Reproduced Evidence:**
  - `blood test` on Linux `overlay` (`/tmp`) fails at `tests/migrate_tests.blood:1336` (`assert rb_ino is .Err(ModelVaultError.RollbackFailed { .. })`).
  - Controlled probe on `/tmp` (`overlay`): `unlink` + immediate `create` at the same path reused the exact same `st_ino` **`10/10` times** (`orig_ino=657276 == new_ino=657276` → `run_rollback` returned `rc=0`).
  - Distinct-inode swap via CLI (`copy` to sibling temp → `unlink` → `rename`, `orig_ino=657269 != new_ino=657271`) was properly rejected (`rc=1`, `rollback failed`).
- **Recommended Fix:** Create the replacement file at a sibling temp path *before* removing `bak41`, then `rename_os` it over `bak41` (guaranteeing a distinct inode on `overlayfs`, `ext4`, and `tmpfs`).

### 21.5 Minor Informational Notes (Non-Blocking)
1. **`QA-055` stale diagnostic (`src/migrate.blood:738`):** Overwriting an already-indexed malformed GGUF via `move --apply --force` drops its stale `entries` record but retains its old `malformed_gguf` entry in `diagnostics` (`count: 1`).
2. **`root_in_list` & `refresh_index_paths_inner` slash consistency (`src/ops.blood:722-740`, `src/migrate.blood:654-675`):** Use `normalize_slashes` alongside `std.path.normalize` for parity with `path_is_under_root` / `diag_dedup_key`.
3. **`config add-dir` drive-letter case (`src/ops.blood:2733-2743`):** `C:\dir` and `c:\dir` are not deduplicated.
4. **`QA-051` error wording (`src/migrate.blood:2430`):** Message reads `"destination ends with '/' but exists as a non-directory"` even when input ended with `\`.
5. **Cleanup:** Detached worktree `/tmp/mv-qa-031eabc` and all temporary probe directories removed after verification.

---

## 22. Independent Linux Re-QA of `QA-057`, `QA-058` & §21.5 Fixes (`afa89c2` / `7cb68f9`) — **`PASS` on Linux `x86_64`** *(Windows Re-Test Ready)*

**Reviewed Target Commit:** `afa89c25852a0bf20391b661d5bf28804b72f8eb` (`afa89c2`; source commit `7cb68f9`, range `031eabc..afa89c2`)  
**Host / Environment:** `Linux devbox 6.18.65 x86_64` (`overlay` on `/`, `/tmp`, `/home/antigravity`; `tmpfs` on `/dev/shm`), `blood 0.0.25 (store vintage #e480e909)`, `Ubuntu clang version 18.1.3 (1ubuntu1)`  
**Isolation:** Detached read-only worktree `/tmp/mv-qa-afa89c2` (removed after verification); synthetic temp fixtures only; real host model directories untouched.  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 22.1 Verdict Summary

- **`x86_64-unknown-linux-gnu` (`afa89c2`):** **`PASS`** — zero Linux-reproducible blockers remain (`blood load`/`check`/`lint`, **`77/77`** unit tests on `overlay`, **`3/3`** VM, **`19/19`** `phase0`, release **`2,722,208` B / `0.3.0`**, **`40/40`** live adversarial CLI probes).
- **`x86_64-pc-windows-msvc`:** **`GO` for Native Windows Re-Test (Release Hold Active Until Confirmed)** — `QA-049`–`QA-058` are all addressed in source and verified on Linux where runnable; native Windows execution is required to confirm `QA-050` (`DriveInfo`), `QA-052` (NTFS open-handle rollback), and `QA-056` (non-symlink tests) and lift the Windows Release Hold.
- **`aarch64-apple-darwin` (APFS) / `aarch64-unknown-linux-gnu` / `x86_64-apple-darwin`:** `NOT TESTED` at `afa89c2` (prior `PASS` at `563efee` remains in §19–§20; optional quick smoke for `QA-055` stale diagnostic drop and §18.4 symlinked `OLLAMA_MODELS` before any release tag).

### 22.2 Canonical Gate Results (`afa89c2`, `/tmp/mv-qa-afa89c2`)

| Gate | Command | Result | Details |
|---|---|---|---|
| **Toolchain Pin** | `blood --version` | **PASS** | `blood 0.0.25 (store vintage #e480e909)` |
| **Load & Check** | `blood load . && blood check` | **PASS** | `ok: load` \| `ok: check` |
| **Linter** | `blood lint` | **PASS** | Exit `0`; `0` errors, `0` warnings, `7` pre-existing `src/` `advice` findings |
| **Full Test Suite** | `blood test` | **PASS** | `ok listed=0 picked=77 executed=77 passed=77 failed=0 skipped=0 refused=0` (`QA-058` closed on `overlay`) |
| **VM Property Suite** | `blood test --engine vm -k "(VM)"` | **PASS** | `ok listed=0 picked=3 executed=3 passed=3 failed=0` (`cases=8` each) |
| **Phase 0 Suite** | `(cd phase0 && blood load . && blood check && blood lint && blood test)` | **PASS** | `ok: load` \| `ok: check` \| `ok: 0 lint findings` \| `ok listed=0 picked=19 executed=19 passed=19 failed=0` |
| **Release Binary** | `blood build modelvault.main --release --opt 3 -o target/modelvault` | **PASS** | `2,722,208` B; `--version` → `0.3.0` |
| **Adversarial CLI Battery** | Live Python probe harness (`40` assertions) | **PASS** | **`40/40` passed, `0` failed** |
| **Microbenchmarks** | `blood bench` | **`NOT TESTED`** | No hashing/parsing/JSON hot-path changes in `7cb68f9` |

### 22.3 Closure Matrix (`031eabc` → `afa89c2`)

| Item | Status at `afa89c2` | Evidence |
|---|---|---|
| **`QA-057`** (Medium — `\\?\` / `//?/` / `\\?\UNC\`) | **Verified Fixed (Linux CLI + Audit)** | `src/model.blood:737-765` (`strip_win_extended_prefix`), `src/migrate.blood:135-136`, `src/fs.blood:1020-1031` (`win_drive_letter`), `phase0/src/fs_ops.blood:231-271` (also iterates `pout.stdout.lines()`). Live CLI refused `\\?\C:\custom_ol\manifests-v3\x.gguf`, `//?/C:/custom_ol/manifests-v3/y.gguf`, `\\?\c:\custom_ol\blobs\z.gguf`, `\\?\UNC\srv\share\ollama\metadata\m.json`, `\\?\UNC\srv\share\.ollama\models\blobs\b.gguf`, and extended-length protected source (`rc=1`, `refused unsafe operation`). |
| **`QA-058`** (Low — `overlayfs` inode reuse test) | **Verified Fixed (`77/77`)** | `tests/migrate_tests.blood:1319-1346` allocates `bak41_swap` before removing `bak41`, asserts distinct `FileIdKey`, and renames it into place. |
| **`§21.5 #1`** (`QA-055` stale diagnostic) | **Verified Fixed (Linux, same-FS & `EXDEV`)** | `src/migrate.blood:729-759`; overwriting an indexed malformed `FUGG` file via `move --apply --force` dropped both stale entry and stale `malformed_gguf` diagnostic (`before=1 stale=0 entries=1 verify_ok=1`) on both same-FS and `/tmp -> /dev/shm` `EXDEV`. |
| **`§21.5 #2`** (`normalize_slashes` consistency) | **Verified by Audit** | `src/ops.blood:722-740` (`root_in_list`) and `src/migrate.blood:654-675` (`refresh_index_paths_inner`) now apply `normalize_slashes`. |
| **`§21.5 #3`** (`config add-dir` drive-letter case) | **Verified Fixed (Linux CLI)** | `src/ops.blood:2725-2759` (`canonical_dir_cmp`); `C:\dir`, `C:\dir\`, `C:/dir/`, and `c:\dir` deduplicate to `['C:\\dir']`. |
| **`§21.5 #4`** (`QA-051` error wording) | **Verified Fixed (Linux CLI)** | `src/migrate.blood:2451`; `existing_f\` emits `"destination ends with a path separator ('/' or '\\') but exists as a non-directory"`. |
| **`QA-049` / `QA-051` / `QA-053` / `QA-054` / `QA-055` / `§18.4`** | **All Pass (`40/40` CLI)** | `30/30` target guardrail probes + protected source + `trailing \` + `add-dir` + `C:` / `:` shards + same-FS & `EXDEV` `move --force` all passed. |
| **`QA-050` / `QA-052` / `QA-056`** | **Ready for Native Windows Check** | Audited and unit-tested where portable; runtime Windows NTFS/PowerShell behavior remains `NOT TESTED` on Linux. |
| **`QA-048`** (Low/Info) | **Still Open / Deferred** | `trailing.safetensors` with 16 binary trailing bytes still returns `rc=0`. |

### 22.4 Cleanup
Detached worktree `/tmp/mv-qa-afa89c2` and all temporary probe directories removed after verification.

---

## 23. External Native Windows `x86_64` Gate (`afa89c2`) — **`PASS` (Windows Release Hold Lifted)**

**Tested Target Commit:** `afa89c25852a0bf20391b661d5bf28804b72f8eb` (`afa89c2`, `agent/dev`; includes `5f0adfc` and `7cb68f9`)  
**Evidence Provenance:** User-supplied native Windows (`x86_64-pc-windows-msvc`, NTFS) gate summary *(not independently executed on Windows hardware by this Linux `x86_64` QA VM; note that the pasted `Before vs After` markdown table was empty in transit, so only explicitly reported numbers are recorded here).*  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 23.1 Verdict: **`PASS` (with documented Windows symlink `BLOCKED` platform limits)**

- **Windows Release Hold:** **LIFTED** at `afa89c25852a0bf20391b661d5bf28804b72f8eb`. All non-symlink ModelVault defects from `563efee` (`QA-049`–`QA-056`) and `031eabc` (`QA-057`, `QA-058`) are closed across Linux `x86_64` (§22) and Windows `x86_64` (§23).
- **Remaining Windows Failures (Platform / Toolchain Limit Only):** `26/77` root `blood test` failures (`std.sys.IoError (tag 1)`), `2/19` `phase0` failures (`T6/T7`, `T9`), and `2` `BLOCKED` smoke checks (`HF cache symlink discovery`, `QA-041 symlink backup rejected`) are all symlink-only tests blocked by Windows Developer Mode off (`SYMLINK_ALLOWED=False`) and Blood `0.0.25` returning `ENOSYS` for `Fs.symlink` on Windows.

### 23.2 Supplied Native Windows (`afa89c2`) Gate & Benchmark Summary

| Gate / Check | Result (`563efee` → `afa89c2`) | Details |
|---|---|---|
| **`blood load .`** | **`PASS`** | `EXIT=0` |
| **`blood check`** | **`PASS`** | `EXIT=0` |
| **`blood lint`** | **`PASS`** | `EXIT=0`, `0` errors, `0` warnings, `7` pre-existing `src/` `advice` items |
| **`blood test --engine vm -k "(VM)"`** | **`PASS`** | `3/3` (`cases=8` each, `EXIT=0`) |
| **Release Build (`--release --opt 3`)** | **`PASS`** | `2,732,544` B (`--version` → `0.3.0`, `EXIT=0`) |
| **`blood test`** | **`51/77` pass** *(was `46/75`)* | All `26` failures are `std.sys.IoError (tag 1)` symlink tests; **`0` non-symlink failures** (`QA-056`, `QA-058` closed) |
| **`phase0`** | **`17/19` pass** *(was `16/19`)* | `check` `PASS`, `lint` `0` findings; **`T5` closed**; only `T6/T7` and `T9` symlink tests failed |
| **§4 NTFS Smoke & Adversarial Battery** | **`88 PASS`, `0 FAIL`, `2 BLOCKED`** | Zero failures across all runnable checks; `2` symlink checks `BLOCKED` (Developer Mode off) |
| **`blood bench` (`-O3`)** | **`PASS`** (`EXIT=0`) | `BLAKE3` `1791.5 MB/s` (`4.8 MiB`), `SHA-256` `1730.4 MB/s` (`4.7 MiB`), `XXH64` `12934.4 MB/s` (`4.7 MiB`), `GGUF parse` `544.5 MB/s` (`3.9 MiB`), `index 100` `172.3 MB/s` (`4.8 MiB`), `index 1000` `162.1 MB/s` (`9.7 MiB`) |

### 23.3 Safety & Cleanup (Supplied)
- Real host directories unchanged: `C:\Users\milin\.ollama` (`2026-12-28T04:00:36.5070065Z`); `.lmstudio`, `.lmstudio\models`, `.cache\huggingface\hub` (`MISSING`).
- Temp worktree `mv-win-qa-777bbecf612644f58173640863f1fd8b` removed (`WORK_EXISTS=False`); persistent tiny synthetic fixture intact at `D:\modelvault-test-models`.

### 23.4 Cross-Platform Release Status (`v0.3.0`)
- **`x86_64-unknown-linux-gnu`:** **`PASS`** at `afa89c2` (§22, independent QA).
- **`x86_64-pc-windows-msvc`:** **`PASS`** *(with documented Windows symlink `BLOCKED` limit)* at `afa89c2` (§23, external native).
- **`aarch64-apple-darwin` (APFS) / `aarch64-unknown-linux-gnu` / `x86_64-apple-darwin`:** Prior **`PASS`** at `563efee` (§19–§20); `NOT TESTED` at `afa89c2` (optional final batched smoke check on macOS `arm64` / Linux `arm64` — or via the new free GitHub Actions workflow `.github/workflows/ci.yml` committed on `agent/qa` @ `8a17610` once cherry-picked onto `agent/dev`).
- **Deferred (unchanged):** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), native APFS/`FIEMAP` CoW extent accounting (`logical_upper_bound`).

---

## 24. Final `v0.3.0` QA Check & 4-Platform CI Verification (`fe36b1e` / `63b264d`) — **`PASS` (Approved to Tag `v0.3.0`)**

**Reviewed Target Range:** `afa89c2..fe36b1e` (`902a7f9`, `63b264d`, `fe36b1e` — **zero `src/`, `phase0/`, or `tests/` changes** since QA-passed `afa89c2`)  
**Changed Files (`4`):** `.github/workflows/ci.yml`, `README.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 24.1 Final Verdict: **`PASS` — Ready to Tag `v0.3.0`**

All 4 primary platforms are now verified green on identical application source (`afa89c2` / `63b264d` / `fe36b1e`) via independent QA, external native Windows runs, and the zero-bill public-repo GitHub Actions matrix ([run `52696770825`](https://github.com/LegioN2004/ModelVault/actions/runs/52696770825)):

| Platform | Runner / Evidence | Status | Duration | Verified Results |
|---|---|---|---|---|
| **Linux `x86_64`** | `ubuntu-24.04` (CI `52696770825` @ `63b264d`) + Section 22 | **`PASS`** | `43s` | `load`/`check`/`lint`, `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Linux `arm64`** | `ubuntu-24.04-arm` (CI `52696770825` @ `63b264d`) | **`PASS`** | `39s` | `load`/`check`/`lint`, `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **macOS `arm64` (APFS)** | `macos-15` (CI `52696770825` @ `63b264d`) | **`PASS`** | `1m33s` | `load`/`check`/`lint`, `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Windows `x86_64` (NTFS)** | `windows-latest` (CI `52696770825` @ `63b264d`) + Section 23 | **`PASS`** | `2m16s` | `load`/`check`/`lint`, VM `3/3`, `QA-050` (`1/1`), release `0.3.0`, `DriveInfo` (`available_bytes=157511204864` on `D:\a\_temp\mv-win-smoke`), full Windows guardrail CLI smoke battery; informational `51/77` & `17/19` (`26` + `2` symlink-only `ENOSYS` / Dev Mode off) |

### 24.2 Diff & CI Audit (`afa89c2..fe36b1e`)
- **`902a7f9`:** Cherry-picked `.github/workflows/ci.yml` from `agent/qa` @ `8a17610`. All zero-bill safeguards intact (`if: github.event.repository.private == false`, standard free runners, `permissions: contents: read`, `timeout-minutes: 20`, no artifact/cache uploads, SHA-256-pinned Blood `0.0.25`).
- **`63b264d`:** Clean CI-only fix creating isolated `cfg`/`state`/`models`, running `scan --path` before `doctor`, and passing `--path "$work"` to `storage` in the Unix job (resolving run `52695889609`'s missing-index `doctor` failure). Zero `src/` changes.
- **`fe36b1e`:** Docs sync across `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` matches verified QA state and preserves honest deferrals (`QA-048`, `ADR-009`, `QA-024`, Win32 symlinks, Intel macOS native tests). *(Minor note: `docs/HANDOFF.md` cited run `52695889609`'s `available_bytes=157510152192`; run `52696770825` reported `157511204864` — expected ephemeral-runner variance. Run `52697448295` on docs-only `fe36b1e` had `3/4` green with `windows-latest` still `in_progress` at snapshot time.)*

### 24.3 Release Sign-Off
- **Approved to tag `v0.3.0`** (tagging itself remains gated on explicit user approval).
- **Optional final local check:** One quick **read-only** smoke check against real `~/.ollama` / `~/.lmstudio` / HF cache (with isolated temp `--index` / `--config`) on your Mac/desktop right before tagging, if desired.
- **Unchanged Deferrals:** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), native APFS/`FIEMAP` CoW extent accounting (`logical_upper_bound`), Windows symlink tests (upstream Blood `0.0.25` `ENOSYS` + Dev Mode), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).

---

## 25. Pre-Release Policy, CI & Documentation Reconciliation Audit (`fe36b1e`) — **Tag `v0.3.0` Held Pending 3 Reconciliations**

**Audited Target:** `agent/dev` @ `fe36b1e49b70a6ddd21f5a17704c2787d65c6f64` (`fe36b1e`) + `agent/qa` docs  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 25.1 Revised Pre-Tag Verdict: **`CONDITIONAL PASS` — Hold `v0.3.0` Tag Until 3 Items Are Reconciled**

Functional tests across Linux `x86_64`, Linux `arm64`, macOS `arm64`, and Windows `x86_64` remain valid (`afa89c2` / `63b264d` / `fe36b1e`, no runtime regressions found). However, a pre-release audit confirmed **3 real policy/CI/documentation gaps** that should be resolved before tagging `v0.3.0` (superseding the unconditional "Approved to Tag `v0.3.0`" wording in Section 24.1/24.3):

| ID | Severity | Area | Confirmed Evidence (`fe36b1e`) | Required Action |
|---|---|---|---|---|
| **`QA-059`** | **Policy / Medium** | External OS subprocesses (`src/fs.blood:1059-1103`, `phase0/src/fs_ops.blood:247-279`, `docs/DECISIONS.md:20, 28`) | Blood `0.0.25` `std` exposes **no** native `statvfs` / `GetDiskFreeSpaceExW` API. ModelVault is **zero-FFI, pure Blood source**, **not** zero-external-OS-tools at runtime: it runs `df -Pk --` on Unix and `powershell.exe` / `pwsh` (`[System.IO.DriveInfo]`) on Windows. `ADR-001` (`docs/DECISIONS.md:20, 28`) explicitly approved `df -Pk`, **but** PowerShell (`QA-050`, `5f0adfc`) was added without updating `ADR-001` or adding a new ADR. | **User policy decision:** (A, recommended) accept `df` + `powershell.exe`/`pwsh` in `ADR-001` / new ADR and state "zero FFI; OS subprocesses only for disk-space queries" accurately; (B) approve a minimal native FFI ADR (`statvfs`/`GetDiskFreeSpaceExW`); or (C) drop subprocesses and return `available: false`. |
| **`QA-060`** | **CI / Medium** | Windows test masking (`.github/workflows/ci.yml:317-329`) | Full Windows `blood test` (`51/77`, `26` symlink failures) and `phase0` (`17/19`, `2` symlink failures) run under `continue-on-error: true`, which would silently mask any *new* non-symlink Windows regression as a green CI run. | Replace `continue-on-error: true` with an explicit PowerShell verifier that asserts **every** failing test name matches the documented Win32 symlink `ENOSYS` allowlist (`26` root + `2` `phase0`) and fails CI immediately on any unexpected failure. |
| **`QA-061`** | **Docs / Low–Medium** | Contradictory status text (`README.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`, `docs/QA-REPORT.md`, `docs/QA-HANDOFF.md`) | (1) Multiple docs (including prior Section 24 of `agent/qa`!) state `"QA-001–QA-058 closed"` while also listing **`QA-048`** as open/deferred. (2) `docs/ROADMAP.md:14` and `:120-122` still retain obsolete *"pending `QA-023` macOS Sequoia + real Ollama `0.40.17`"* release-gate text beneath line 10's completion summary. (3) `README.md:267` still says `"deferred share/move design"`. (4) `docs/ROADMAP.md:38` blurs Blood `0.0.25` Win32 symlink `ENOSYS` with pending work. | **Reconciled on `agent/qa` here:** accurate summary is **`QA-001`–`QA-047` and `QA-049`–`QA-058` closed; `QA-048` open/deferred (Low/Info)**. On `agent/dev`, update `README.md:10, 267`, `docs/HANDOFF.md:4, 21`, `docs/ROADMAP.md:10, 14, 38, 120-122`, and `docs/DECISIONS.md` (`ADR-001`). |

### 25.2 Hardware Testing Guidance
- **Do NOT re-run synthetic cross-platform tests now** while `QA-059`–`QA-061` are being reconciled.
- **Once reconciled before tagging `v0.3.0`:**
  - If **Option A** (accept `df` + PowerShell): run at most **one quick read-only check** on your Mac/PC against real `~/.ollama` / `~/.lmstudio` / HF cache (isolated temp `--index` / `--config`).
  - If **Option B** (native FFI) or **Option C** (remove subprocesses): wait for CI green, then run a quick `storage` / `doctor` / `move` smoke check on real **macOS + Windows** hardware because `StorageInfo.Host` code changed.

### 25.3 Decision Recorded (`QA-059` — Option A Approved)
- **User Decision (`2026-12-30`):** Approved **Option A** for `v0.3.0` — keep zero-FFI pure Blood source and accept `df -Pk --` (Unix) + `powershell.exe`/`pwsh` (`[System.IO.DriveInfo]`, Windows) explicitly as the disk-space query exception in `ADR-001` (or a new ADR), updating all docs to state *"zero FFI; OS subprocesses used only for disk-space queries"*.
- **Future Work Tracked in GitHub UI:** Created **[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)** (`enhancement`) — *`v0.4.0+: Replace df/PowerShell disk-space subprocesses with native std API or scoped FFI`* (`statvfs` / `GetDiskFreeSpaceExW`).

---

## 26. Final Closure of `QA-059`–`QA-061` & `v0.3.0` Release Sign-Off (`a238f7c`) — **`PASS` (Approved to Tag `v0.3.0`)**

**Reviewed Target Range:** `fe36b1e..a238f7c` (`3b24156`, `a238f7c` — `5` files, `+154/-58`; **zero `src/`, `phase0/`, or `tests/` changes** since QA-passed `afa89c2`)  
**Changed Files:** `.github/workflows/ci.yml`, `README.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 26.1 Final Verdict: **`PASS` — Approved to Tag `v0.3.0`**

All three pre-tag reconciliation items (`QA-059`, `QA-060`, `QA-061`) are **verified closed**, zero source drift exists from `afa89c2`, and GitHub Actions **[run `52699703921`](https://github.com/LegioN2004/ModelVault/actions/runs/52699703921)** passed **`completed/success`** across all 4 platforms **with the strict Windows symlink allowlist active (no `continue-on-error: true`)**:

| Platform | Runner | Result | Duration | Verified Output |
|---|---|---|---|---|
| **Linux `x86_64`** | `ubuntu-24.04` | **`PASS`** | `52s` | `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke |
| **Linux `arm64`** | `ubuntu-24.04-arm` | **`PASS`** | `52s` | `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke |
| **macOS `arm64` (APFS)** | `macos-15` | **`PASS`** | `1m30s` | `77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke |
| **Windows `x86_64` (NTFS)** | `windows-latest` | **`PASS`** | `1m55s` | VM `3/3`, `QA-050`, `DriveInfo` (`available_bytes=235742334976`), release `0.3.0`, Windows CLI smoke battery, **`root blood test: OK (passed=51, allowlisted_symlink_enosys=26, picked=77)`**, **`phase0 blood test: OK (passed=17, allowlisted_symlink_enosys=2, picked=19)`** |

### 26.2 Reconciliation Closure Table
- **`QA-059` (Closed — Option A):** `docs/DECISIONS.md` (`ADR-001`), `README.md:3`, `docs/ROADMAP.md:3`, and `docs/HANDOFF.md` explicitly document *"zero FFI; OS subprocesses used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows)"* and link **[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)** (`v0.4.0+`).
- **`QA-060` (Closed — Strict Allowlist CI):** `.github/workflows/ci.yml` removed `continue-on-error: true` and enforces `Assert-SymlinkOnlyFailures` (requires valid summary, `executed == picked`, `skipped == 0`, `refused == 0`, exact `std.sys.IoError (tag 1)` failure signature, and membership in the exact `26` root / `2` `phase0` allowlist; `a238f7c` adds explicit `exit 0` after assertions pass).
- **`QA-061` (Closed — Docs Reconciled):** `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` consistently report **`QA-001`–`QA-047`, `QA-049`–`QA-061` closed; `QA-048` open/deferred (Low/Info)**, archive `QA-023` as historical `PASS`, fix `README.md:267`, and label Win32 symlink `ENOSYS` / Dev Mode limits accurately.
- **Minor Non-Blocking Info:** `README.md:5` still says `"or external runtime dependencies"` two lines beneath line 3's disk-space subprocess clarification (safe to tighten in a future docs polish).

### 26.3 Tagging & Unchanged Deferrals
- **Approved to tag `v0.3.0`** at **`a238f7c3e486810a587d205b4ac854cb1fb6c0f2`** (explicit user approval gates tagging/publishing).
- **Open / Deferred (Non-Blocking):** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), native disk-space API / scoped FFI (**[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)**), Windows symlink tests (Blood `0.0.25` `ENOSYS` + Dev Mode), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).

---

## 27. Post-Rename `Clot` (`eb31dc7`) Cross-Platform Adversarial QA — **`PASS` (macOS / Linux `arm64` / Rosetta 2) | `FAIL` (`QA-062` Critical NTFS Bypass, `v0.3.1` Needed)**

**Tested Target Commit:** `eb31dc7c65c5d268e84416661ddfa1994ed59332` (`eb31dc7`; includes `10b4991` `ModelVault` → **`Clot`** rename and `eb31dc7` README sync; tag `v0.3.0` points to `a238f7c`)  
**Evidence Provenance:** User-supplied native macOS `arm64` (dual APFS DMGs), Rosetta 2 `x86_64-apple-darwin`, native OrbStack Linux `arm64`, and expanded native Windows `x86_64` NTFS adversarial runs, **plus independent Linux `x86_64` source audit and CLI reproduction in detached `/tmp/clot-qa-eb31dc7`** (removed after verification).  
**GitHub Actions CI (`eb31dc7`):** [run `52728030330`](https://github.com/LegioN2004/ModelVault/actions/runs/52728030330) (`completed/success`, `2m2s`) and tag `v0.3.0` [run `52716552771`](https://github.com/LegioN2004/ModelVault/actions/runs/52716552771) (`completed/success`, `1m55s`).  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 27.1 Cross-Platform Matrix (`eb31dc7`, `clot 0.3.0`)

| Target | Mode | Binary | Suites (`test` / VM / `phase0`) | Key Additions / Status |
|---|---|---|---|---|
| **`aarch64-apple-darwin`** (macOS `15.8.3`, APFS) | External Native | `Mach-O arm64` `2,360,097` B | `77/77`, `3/3`, `19/19` | **PASS** — 3-way digest & `inspect` parity (`15/15`), case-insensitive `EXDEV` `move --force`, **case-sensitive APFS DMG** (`blobs/` vs `Blobs/` distinct inodes refused), rename & XDG (`$XDG_CONFIG_HOME/clot/config.json`), concurrency stress (`12/12`), `bench` `BLAKE3 3,156.6 MB/s` (`JSON-1000` `35.5 MiB` RSS). |
| **`aarch64-unknown-linux-gnu`** (OrbStack Ubuntu `24.04.5`) | External Native | `ELF aarch64` stripped `2,224,640` B | `77/77`, `3/3`, `19/19` | **PASS** — 3-way parity (`15/15`), `/tmp -> /dev/shm` `EXDEV` `move --force`, concurrency stress (`15/15`), `bench` `BLAKE3 3,225.7 MB/s` (`JSON-1000` `6.6 MiB` RSS). |
| **`x86_64-apple-darwin`** (Rosetta 2) | Cross-Build + Rosetta 2 | `Mach-O x86_64` `2,723,776` B | `NOT TESTED` natively | **PASS (Rosetta 2)** — full 3-way digest & `inspect` parity (`15/15`). |
| **`x86_64-pc-windows-msvc`** (NTFS `C:\` & `D:\`) | External Native | `clot.exe` `2,739,712` B | `51/77` (`26` symlink), `3/3`, `17/19` (`2` symlink) | **Prior fixes confirmed** (`QA-049`–`QA-058`), **BUT `FAIL` on expanded NTFS probes** due to **`QA-062` (CRITICAL trailing-dot bypass)** and `QA-063`–`QA-068`. `bench` `BLAKE3 1,851.1 MB/s`. |

*(Rename audit clean: zero `modelvault` leftovers in `src/`, `tests/`, `.github/`, `package.blood`, or `scripts/`.)*

### 27.2 New Findings (`QA-062`–`QA-068`, Recommend `v0.3.1` Patch Release)

*(Note: Because `10b4991` / `eb31dc7` only renamed `ModelVault` → `Clot` and updated docs on top of `a238f7c`, these findings also apply to tag `v0.3.0`.)*

| ID | Severity | Scope | Exact Location (`eb31dc7`) | Verified Root Cause & Live Evidence |
|---|---|---|---|---|
| **`QA-062`** | **CRITICAL** | Windows NTFS *(Patch Blocker)* | `src/migrate.blood:134-186, 232-247` (`with_leading_slash`, `guardrail_candidates`, `is_ollama_root_internal_str`) | **NTFS trailing-dot / trailing-space directory guardrail bypass.** `with_leading_slash` does not strip trailing `.` and `' '` bytes from each Win32 path segment (while preserving `.` / `..`) before matching `blobs/`, `manifests/`, `manifests-`, `metadata/`, `snapshots/`, `.locks/`. **Windows NTFS:** `clot move src.gguf C:\...\ollama_root\blobs.\tdot.gguf --apply --force` returned **`rc=0`** (**actually created `ollama_root\blobs\tdot.gguf`**); `...\Manifests.\tdot` → **`rc=0`**; `...\blobs \tspace.gguf` → `rc=1 NotFound` (reached OS). **Linux CLI repro:** `clot move src.gguf 'C:\ollama_root\blobs.\tdot.gguf' --apply --force` → **`rc=0`**. |
| **`QA-063`** | **HIGH** | Windows | `src/index.blood:39, 60`, `src/discover.blood:486`, `src/migrate.blood:226` | **Stock Windows `USERPROFILE` ignored when `HOME` is unset.** All 4 call sites check only `HOME` / `XDG_*` (never `USERPROFILE`, `APPDATA`, or `LOCALAPPDATA`). On Windows with `HOME`/`XDG_*` unset and `USERPROFILE` set, `clot doctor` resolved config to relative `.config/clot/config.json` and index to `.local/state/clot/index.json` (and skips default `~/.ollama/models` discovery/guardrail prefix). |
| **`QA-064`** | **MEDIUM** | Windows | `src/ops.blood:2725-2740, 2754` (`canonical_dir_cmp`, `run_config_add_dir`) | **`config add-dir` dedup misses `\\?\` prefix & non-drive path case.** `canonical_dir_cmp` lowercases only the drive letter `A`–`Z` and does not call `clot.model.strip_win_extended_prefix`. **Windows & Linux CLI repro:** `C:\dedup_dir`, `\\?\C:\dedup_dir`, and `C:\DEDUP_DIR` stored **3 entries** (`['C:\\dedup_dir', '\\\\?\\C:\\dedup_dir', 'C:\\DEDUP_DIR']`). |
| **`QA-065`** | **MEDIUM** | Cross-Platform | `src/ops.blood:2351-2357` (`run_doctor`); also `src/migrate.blood:812, 1664, 2597` | **`clot -i "" doctor` silently falls back instead of rejecting empty flags.** `run_doctor` omits `validate_non_empty_global(global)?` (called by `scan`/`list`/`duplicates`/`inspect`/`storage`/`verify`/`config`). **macOS, Linux `arm64`, & Linux `x86_64` repro:** `clot -i "" doctor` returned **`rc=0`** (`Doctor status: warn (9 ok, 1 warn, 0 error)`). *(Audit note: `run_share`, `run_rollback`, and `run_move` at `src/migrate.blood:812, 1664, 2597` also omit empty `--config`/`--index` validation.)* |
| **`QA-066`** | **LOW** | Windows | `src/formats.blood:1565-1576` (`is_safe_shard_rel_name`) | **Allows trailing dot/space & Win32 reserved device names.** `model.safetensors.` and `CON.safetensors` returned **`rc=0`** (`missing_shards`) on both **Windows** and **Linux `x86_64` repro** instead of `rc=1` `SafetyRefused`. Reject trailing `.`/`' '` and case-insensitive `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9` stems (before first `.`). |
| **`QA-067`** | **LOW** | Cross-Platform | `src/ops.blood:1096` (`format_scan_human`) | **Hardcodes `[warn:${d.code}]` for `DiagnosticSeverity.Info`.** Prints `[warn:unreferenced_ollama_blob]` instead of `[info:unreferenced_ollama_blob]`. Match `d.severity` (`info` / `warn` / `error`). |
| **`QA-068`** | **LOW / UX** | Windows | `src/ops.blood:1892-1908` (`run_storage`) | **`clot storage --path C:\` times out (>30s).** Full recursive walk across drive root `C:\` (scoped dirs finish immediately). Clarify `--path` help text and/or consider root-walk warning/guard. |
| **`QA-048`** | **Low/Info** *(Existing)* | Cross-Platform | `src/formats.blood:707, 785-792` | Binary payload trailing bytes past tensor `data_offsets` end still accepted (`rc=0` on macOS `arm64` & Linux `arm64`). |

### 27.3 Cleanup & Baseline Notes
- Real user directories untouched across macOS (`diff -u` exit `0`) and Windows (`C:\Users\milin\.ollama` unchanged, `.lmstudio`/`.cache\huggingface\hub` missing); persistent tiny fixture intact at `D:\modelvault-test-models`.
- Detached worktree `/tmp/clot-qa-eb31dc7` and all temporary probe directories removed.
- Non-bug Windows note: `locked duplicate share --apply --yes` exited `rc=1` cleanly with `nlink=(1,1)` and zero leaked temp/backup files.
- OrbStack container `modelvault-linux-arm64` (`modelvault-blood:0.0.25-arm64`) stopped and preserved by user.

---

## 28. Independent Re-QA of `QA-062`–`QA-068` (`4cefe41` / `25f9119`) — **`PASS` on Linux `x86_64` & 4-Platform CI** *(Ready for `v0.3.1` Bump After Optional Native NTFS Spot Check)*

**Reviewed Target Commit:** `4cefe414174564c60a5565385eae9ad32392461f` (`4cefe41`; source commit `25f9119`, range `eb31dc7..4cefe41`, `12` files, `+238/-63`)  
**Host / Environment:** `Linux devbox 6.18.65 x86_64` (`overlay` on `/tmp`), `blood 0.0.25 (store vintage #e480e909)`, `Ubuntu clang version 18.1.3`  
**Isolation:** Detached read-only worktree `/tmp/clot-qa-4cefe41` (removed after verification); synthetic temp fixtures only.  
**Date (UTC):** `2026-12-30`  
**Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 28.1 Verdict Summary

- **`x86_64-unknown-linux-gnu` (`4cefe41`, independent QA):** **`PASS`** — `blood load`/`check`/`lint` (`0` err/warn, `7` pre-existing `src/` advice), **`77/77`** unit tests, **`3/3`** VM, **`19/19`** `phase0`, release `target/clot` (`0.3.0`), and **`35/35`** live adversarial CLI probes (`9/9` `QA-062` + `26/26` `QA-063`–`QA-068`).
- **4-Platform Zero-Bill CI ([run `52731952693`](https://github.com/LegioN2004/Clot/actions/runs/52731952693) @ `4cefe41`):** **`completed/success`** across all 4 platforms:
  - `ubuntu-24.04` (`59s`): **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - `ubuntu-24.04-arm` (`56s`): **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - `macos-15` APFS (`1m19s`): **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - `windows-latest` NTFS (`1m51s`): **`PASS`** (VM `3/3`, `QA-050`, `DriveInfo` `235742322688` B free, Windows CLI smoke battery, strict allowlist **`51/77` + `26` symlink `ENOSYS`** & **`17/19` + `2` symlink `ENOSYS`**)
- **Version Note:** `package.blood` / `MODELVAULT_VERSION` intentionally remain **`0.3.0`** pending explicit user approval to bump to **`0.3.1`** and tag `v0.3.1` (tag `v0.3.0` stays immutable at `a238f7c`).

### 28.2 Closure Matrix (`eb31dc7` → `4cefe41`)

| ID | Status at `4cefe41` | Evidence (Source Audit + Live CLI Probes) |
|---|---|---|
| **`QA-062`** (CRITICAL) | **Verified Fixed (Linux CLI + Audit)** | `src/model.blood:770-792` (`strip_win_segment_dots_spaces`), `src/migrate.blood:134-136`. **`9/9` live CLI probes refused (`rc=1`, `refused unsafe operation`):** `blobs.\tdot.gguf`, `Manifests .\tdot`, `blobs \tspace.gguf`, `blobs. .\x.gguf`, `\\?\C:\ollama_root\manifests-v3.\x.gguf`, `.ollama.\models.\Blobs.\sha256-abc`, `models--a--b.\Snapshots.\rev\m.gguf`, `.locks.\x.lock`, `metadata.\m.json`. |
| **`QA-063`** (HIGH) | **Verified Fixed (Linux CLI + Audit)** | `src/index.blood:25-84` (`resolve_home_dir`, `LOCALAPPDATA`/`APPDATA`/`USERPROFILE` fallbacks), `src/discover.blood:486-493`, `src/migrate.blood:226-228`. Live `doctor` & `move` verified `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, and `USERPROFILE\.ollama\models` guardrail (`rc=1`). |
| **`QA-064`** (MEDIUM) | **Verified Fixed (Linux CLI + Audit)** | `src/ops.blood:2731-2747` (`canonical_dir_cmp`). `7/7` Windows variants (`C:\dedup_dir\`, `C:/dedup_dir/`, `c:\dedup_dir`, `\\?\C:\dedup_dir`, `C:\DEDUP_DIR`, `//?/C:/dedup_dir.`, `C:\DEDUP_DIR `) deduped (`added=false`); POSIX `/tmp/ClotCaseA` vs `/tmp/clotcasea` stayed distinct. |
| **`QA-065`** (MEDIUM) | **Verified Fixed (Linux CLI + Audit)** | `src/ops.blood:371-374, 2356-2360`, `src/cli.blood:447`, `src/migrate.blood:800, 1665, 2395`. **`8/8` empty `-i ""` / `-c ""` probes** across `doctor`, `share`, `rollback`, and `move` returned **`rc=1` `invalid config`**. |
| **`QA-066`** (LOW) | **Verified Fixed (Linux CLI + Audit)** | `src/formats.blood:1565-1597` (`is_safe_shard_rel_name`). **`9/9` probes refused (`rc=1`, `refused unsafe operation`):** `model.safetensors.`, `model.safetensors `, `CON.safetensors`, `con .safetensors`, `PRN`, `AUX.safetensors`, `NUL.a.b.safetensors`, `COM1.safetensors`, `LPT9.safetensors`. |
| **`QA-067`** (LOW) | **Verified Fixed (Linux CLI + Audit)** | `src/ops.blood:1096-1101` (`format_scan_human`). Live Ollama scan printed **`[info:unreferenced_ollama_blob]`** (`has_info=True, has_warn=False`). |
| **`QA-068`** (LOW / UX) | **Verified Fixed** | `src/cli.blood:102`, `README.md:196`. `clot storage --help` warns to avoid drive/filesystem roots (`/` or `C:\`). |

### 28.3 Remaining Optional Checks & Unchanged Deferrals
- **Optional native Windows spot check (`~10s`):** CI's Windows runner doesn't yet explicitly probe `blobs.\tdot.gguf`, `Manifests .\tdot`, `blobs \tspace.gguf`, `USERPROFILE`-only (no `HOME`), or `CON.safetensors` on real NTFS. Confirming those on Windows (or adding them to `.github/workflows/ci.yml` during the `v0.3.1` bump commit) closes native NTFS verification cleanly. *(No Mac or Linux `arm64` manual re-run needed — CI already passed both.)*
- **Unchanged Deferrals:** `QA-048` (binary trailing bytes, Low/Info), `ADR-009` downloads/inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3) (native disk-space API / scoped FFI), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Cleanup:** Detached worktree `/tmp/clot-qa-4cefe41` and temp probe dirs removed.

---

## 29. `Clot` `v0.3.1` (`b27d13b`) Tag, 4-Platform CI & Native Windows NTFS Verification — **`PASS`**

- **Date:** `2026-12-30`
- **Target:** Annotated tag `v0.3.1` (`62fc3bd01364a1236e5beddacbf6df3a8cecd1a8`) -> `b27d13b4857c73607539076349f080ab04f4b1f3` (`agent/dev`; commits `85f49bc` and `b27d13b` since `4cefe41`, touching `.github/workflows/ci.yml` only: `+68/-12`). Prior `v0.3.0` tag confirmed immutable at `a238f7c3e486810a587d205b4ac854cb1fb6c0f2`.
- **Provenance:**
  - **Independently verified on QA host:** Git refs/tags, `4cefe41..b27d13b` diff (CI-only, zero `src/` changes since Section 28's `4cefe41` Linux `x86_64` verification), `package.blood` / `src/model.blood` version metadata, GitHub Releases (`Clot v0.3.1` Latest), open issues ([Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)), and GitHub Actions CI runs `52737074727` (`agent/dev`) and `52737574032` (`v0.3.1`).
  - **External user-supplied run:** Native Windows `x86_64-pc-windows-msvc` NTFS full suite + Round 3 adversarial battery (below).
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 29.1 4-Platform CI Verification (Independently Checked via `gh`)

| Run | Ref | Status | Jobs |
|---|---|---|---|
| [`52737074727`](https://github.com/LegioN2004/Clot/actions/runs/52737074727) | `agent/dev` (`b27d13b`) | **`success`** (`1m56s`) | `ubuntu-24.04` `57s`, `ubuntu-24.04-arm` `53s`, `macos-15` `1m38s`, `windows-latest` `1m51s` |
| [`52737574032`](https://github.com/LegioN2004/Clot/actions/runs/52737574032) | `v0.3.1` tag (`b27d13b`) | **`success`** (`2m12s`) | `ubuntu-24.04` `55s`, `ubuntu-24.04-arm` `55s`, `macos-15` `1m1s`, `windows-latest` `2m8s` |

- `85f49bc` + `b27d13b` added live Windows NTFS smoke probes directly to `.github/workflows/ci.yml` covering `QA-062` (including real NTFS `blobs.\tdot.gguf` non-creation check), `QA-063` (`USERPROFILE`-only `config` + `index_integrity` + `.ollama\models` guardrail), `QA-064` (`\\?\C:\dir` & `C:\DIR` dedup), `QA-065` (empty `-i ""` on `doctor`), and `QA-066` (`model.safetensors.`, `CON.safetensors`).
- **Minor CI maintenance annotation (non-blocking):** `actions/checkout@v4` targets Node.js 20 and is currently forced onto Node.js 24 by GitHub Actions runners.

### 29.2 External User-Supplied Native Windows `x86_64-pc-windows-msvc` (NTFS) Results at `b27d13b`

- **Gates:**
  - `blood load .` / `blood check` / `blood lint`: **`PASS`** (`0` errors, `0` warnings, `7` pre-existing `src/` advice items)
  - `blood test --engine vm -k "(VM)"`: **`PASS`** (`3/3`, `cases=8` each)
  - `blood build clot.main --release --opt 3`: **`PASS`** (`2,748,928` bytes; `clot.exe --version` -> `0.3.0`)
  - `blood test`: **`PASS*`** (`51/77` passed; all `26` failures are allowlisted symlink `IoError (tag 1)` — Developer Mode off / Blood `0.0.25` `ENOSYS`)
  - `phase0`: `check`/`lint` `PASS`; `test` **`17/19`** (`T6/T7` & `T9` symlink tests only)
  - `blood bench` (`-O3`): **`PASS`** (`BLAKE3` `1920.1 MB/s`, `SHA-256` `1750.0 MB/s`, `XXH64` `12353.0 MB/s`, `GGUF parse` `525.6 MB/s`, `index 100` `170.2 MB/s`, `index 1000` `158.3 MB/s`, RSS `3.9–9.6 MiB`)
- **Runtime & Round 3 Adversarial NTFS Battery:** **`101 PASS`, `0 FAIL`, `2 BLOCKED`** (Developer Mode off: `HF cache symlink discovery`, `QA-041 symlink backup rejected`):
  - **`QA-062` (Closed on real NTFS):** `blobs.\`, `blobs...\`, `blobs \`, `blobs. \`, `blobs . \`, `Manifests.\`, `Manifests-v2.\`, `Metadata.\`, `hf_repo\Blobs.\`, `hf_repo\Snapshots.\`, `\\?\C:\...\blobs.\`, `\\?\C:\...\blobs \`, `blobs.\tdotf.gguf.`, ADS `::$DATA` / `:evil` all refused `rc=1` with real non-creation verified (`created=[]`).
  - **`QA-063` (Closed on real Windows):** `USERPROFILE`-only resolves under `USERPROFILE/.config/clot/config.json` and `USERPROFILE/.local/state/clot/index.json`; `APPDATA`/`LOCALAPPDATA` take precedence; `USERPROFILE\.ollama\models\Blobs\x.gguf` refused `rc=1`.
  - **`QA-064` (Closed on real Windows):** 8 Windows `config add-dir` variants (`\`, `/`, lower, upper, `\\?\`, `//?/`, trailing `.`, `sub\..`) deduped to `count=1`.
  - **`QA-065` (Closed on real Windows):** Empty `-i ""` / `-c ""` rejected (`rc=1`) across `doctor`, `share`, `rollback`, `move`, `list`, and `config show`.
  - **`QA-066` (Closed on real Windows):** All `19` shard rejections (including `model.safetensors.`, `model.safetensors `, `CON`/`con`/`CON `/`PRN`/`AUX`/`NUL`/`COM1`/`COM9`/`LPT1`/`LPT9`) refused `rc=1`.
  - **`QA-068` (Closed on real Windows):** `storage --help` warns against scanning drive roots; distinct `C:\` vs `D:\` NTFS capacity confirmed; `doctor` `11/11 ok` (`0` warn, `0` error).
  - **Round 3 extra NTFS probes:** 8.3 short path (`OLLAMA~1\blobs\short83.gguf` refused `rc=1`, `leaked=False`), spaces in paths (`scan`/`inspect`/`share`/`rollback` `rc=0`), and Unicode/CJK paths (`scan`/`inspect`/`move` `rc=0`) all passed.
  - **Host baseline & cleanup (reported by user):** `C:\Users\milin\.ollama` timestamp unchanged (`2026-12-28T04:00:36.5070065Z`), `.lmstudio` / `.cache\huggingface\hub` missing, temp worktree removed, `D:\modelvault-test-models` intact.

### 29.3 Verdict, Minor Release-Hygiene Note & Unchanged Deferrals

- **Verdict for `Clot v0.3.1` (`b27d13b`):** **`PASS`** across Linux `x86_64`, Linux `arm64`, macOS `arm64` (APFS), and native Windows `x86_64` (NTFS). All tracked findings `QA-001`–`QA-047` and `QA-049`–`QA-068` are closed; **zero new bugs found**.
- **Minor version-metadata note (non-blocking):** Both `package.blood` (`version: "0.3.0"`) and `CLOT_VERSION` (`src/model.blood:4`, `"0.3.0"`) intentionally stayed at `0.3.0` on tag `v0.3.1` (documented in the annotated tag message). Do not rewrite the published `v0.3.1` tag; align `package.blood` and `CLOT_VERSION` with the next release tag (`v0.3.2` / `v0.4.0`).
- **Unchanged Deferrals:** `QA-048` (Safetensors binary trailing bytes, Low/Info), `ADR-009` downloads/inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3) (native disk-space API / scoped FFI), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Cross-Platform Manual Check Status:** No further manual hardware runs needed for `v0.3.1`; batch next manual runs for a future milestone (`v0.4.0` / Issue #3).

---

## 30. Post-`v0.3.1` Hygiene & `0.3.2` Alignment (`agent/dev` @ `f33d291`) — **`PASS`**

- **Date:** `2026-12-30`
- **Target:** `agent/dev` @ `f33d29110f2677e721d0a46986aa1c93d6441af7` (`b27d13b..f33d291`, 1 commit, 10 files, `+60/-66`). No new git tag yet (`v0.3.1` remains at `b27d13b`; `v0.3.0` remains at `a238f7c`).
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

### 30.1 Checklist Audit (`b27d13b..f33d291`)

| Item | Status | Evidence |
|---|---|---|
| **Version metadata aligned to `0.3.2`** | **`PASS`** | Updated `package.blood:3`, `src/model.blood:4` (`CLOT_VERSION`), `src/cli.blood:8` (`@cli.Command`), and `tests/cli_e2e_tests.blood:193`; `git grep` confirmed zero stale `0.3.0`/`0.3.1` version literals in `package.blood`/`src/`/`tests/` (only historical `v0.3.0` test titles). Both `cli.parse_versioned` (`src/cli.blood:250`) and `doctor` (`src/ops.blood:2592`) consume `CLOT_VERSION`. |
| **`actions/checkout@v7` CI upgrade** | **`PASS`** | `.github/workflows/ci.yml:48,147` bumped `v4` -> `v7` (verified latest official release `actions/checkout` `v7.0.1`). Zero Node.js 20 deprecation annotations remain in CI run `52785099378`. |
| **`QA-048` formally resolved (accepted/ignored)** | **`PASS`** | Comment in `src/formats.blood:821-823` matches actual parser code (`!root.at_end()` at lines `785-792` still strictly rejects trailing garbage in header JSON, while binary payload bytes past the highest tensor `data_offsets` end are intentionally accepted/ignored for padded/sparse files). Documented in `docs/DECISIONS.md` (`ADR-009`), `docs/ROADMAP.md`, and `README.md`. |
| **Docs & disclaimer sync** | **`PASS`** | `README.md:11` clearly states zero FFI does not mean zero OS tools (citing `df -Pk --` / PowerShell `[System.IO.DriveInfo]`, `ADR-001`, and [Issue #3](https://github.com/LegioN2004/Clot/issues/3)); `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` now accurately reflect shipped `v0.3.1` (`b27d13b`, Section 29 **`PASS`**) and `agent/dev` `0.3.2` polish. |

### 30.2 Independent Verification Gates (`f33d291`)

- **Local Linux `x86_64` (detached `/tmp/clot-qa-f33d291`, removed cleanly):**
  - `blood check`: **`PASS`** (`ok: check`)
  - `blood lint`: **`PASS`** (`0` errors, `0` warnings, `7` pre-existing `src/` advice items)
  - `blood test --timeout 120`: **`PASS`** (`77/77`, `executed=77 passed=77 failed=0 skipped=0 refused=0`)
  - `blood test --engine vm -k "(VM)"`: **`PASS`** (`3/3`, `cases=8` each)
  - `blood build clot.main --release --opt 3`: **`PASS`**; `./target/clot --version` -> **`0.3.2`**
  - *(Note: `phase0` was untouched by `f33d291` and passed in CI run `52785099378`; `doctor` JSON jq selector used wrong check name `"runtime"` in the ad-hoc probe, so `doctor`'s `CLOT_VERSION` usage was verified via source inspection at `src/ops.blood:2592`.)*
- **4-Platform CI ([run `52785099378`](https://github.com/LegioN2004/Clot/actions/runs/52785099378), `2m16s`):** **`success`** across `ubuntu-24.04` (`43s`), `ubuntu-24.04-arm` (`39s`), `macos-15` APFS (`1m19s`), and `windows-latest` NTFS (`2m11s`, strict symlink allowlist + live `QA-062`–`QA-066` probes). Zero Node.js 20 deprecation warnings.

### 30.3 Verdict & Remaining Items

- **Verdict (`f33d291`):** **`PASS`** — clean polish commit, ready to tag **`v0.3.2`** anytime (optional) or hold as the clean base for **`v0.4.0`** ([Issue #3](https://github.com/LegioN2004/Clot/issues/3) / `ADR-009` workstreams).
- **Finding status:** `QA-001`–`QA-047`, `QA-049`–`QA-068` **verified fixed**; `QA-048` **formally resolved (accepted/ignored per `ADR-009`)**.
- **Unchanged Deferrals:** [Issue #3](https://github.com/LegioN2004/Clot/issues/3) (native disk-space API / scoped FFI), `ADR-009` HTTP/TLS downloads & user-facing inference benchmarking, `QA-024` CoW extent accounting (`logical_upper_bound`), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Cross-Platform Manual Check Status:** **`SKIP`** — no manual hardware runs needed for `f33d291` (only version strings, comment, workflow checkout version, and docs changed).

---

## 31. `v0.4.0` Milestone Baseline — "Native Desktop GUI — Blood UI" (`NO CANDIDATE AVAILABLE`)

- **Date:** `2026-12-30`
- **Role / Constraint Check:** Independent QA on `agent/qa` only (`src/`, `agent/dev`, `feature/desktop-gui`, and `main` untouched; no background polling per Section 12).
- **Status:** **`NO CANDIDATE AVAILABLE`** — no `feature/desktop-gui` branch, GUI PR, or Blood UI prototype/checkpoint commit exists yet.
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` (and upstream `v0.0.28`) are pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib modules used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 31.1 Verified Repository & Release Baseline

| Ref / Artifact | Exact SHA / Value | Status |
|---|---|---|
| `refs/heads/agent/dev` | `e69bea5533fa5dc7e3240780894a0f38e5882f11` (`docs(adr): draft ADR-010 for Issue #3 and record released v0.3.2`) | CI run `52790955249` queued/in progress at check time (not polled) |
| `refs/tags/v0.3.2` | `60a53fd4d89392344025ca13d807059ea9dbac1f` -> `f33d29110f2677e721d0a46986aa1c93d6441af7` | Released (`Clot v0.3.2`, Latest); CI run `52790512101` **`success`** (`1m57s`) |
| `refs/tags/v0.3.1` | `62fc3bd01364a1236e5beddacbf6df3a8cecd1a8` -> `b27d13b4857c73607539076349f080ab04f4b1f3` | Immutable (`Clot v0.3.1`) |
| `refs/tags/v0.3.0` | `fefd55b2d3b73da28e78b81060d33bde410ca0a0` -> `a238f7c3e486810a587d205b4ac854cb1fb6c0f2` | Immutable (`ModelVault v0.3.0`) |
| `refs/heads/feature/desktop-gui` | **Absent** | Awaiting builder Phase A checkpoint |
| `refs/tags/v0.4.0` | **Absent (available)** | Recommended version for **"Native Desktop GUI — Blood UI"** |
| Open Issues / PRs | Issue `#3` open (`enhancement`); `0` open PRs | `ADR-010` (`e69bea5`) proposes Issue `#3` C11 shim — now **deferred behind GUI** (preserve, do not delete) |

### 31.2 Upstream `anomalyco/blood` `pkg/ui` Compatibility Snapshot (Read-Only)

- **Local pinned toolchain:** `blood 0.0.25 (store vintage #e480e909)`.
- **Upstream latest release:** `v0.0.28` (`2026-12-30T09:29:24Z`); upstream HEAD `3739253c4e24476e3cc0126ac0bd5be2f3865176` (`feat(ui): add SharedDocument read getters (#12928)`).
- **`pkg/ui` availability:** Present in `v0.0.25`, `v0.0.28`, and HEAD (`3739253`). Note `v0.0.28`/HEAD added `blood_android_*` to `ffi.symbols` vs `v0.0.25`.
- **Required manifest grant (`v0.0.25` `pkg/ui/README.md`):** `Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }` (plus first-party companions `abi`, `color`, `gpu`, `motion`, `ui.authority`, `ui.doc`, `ui.handoff`, `ui.render_plan`, `ui.tokens`).
- **Documented platform prerequisites (`v0.0.25` `pkg/ui/README.md`):**
  - **macOS:** Xcode Command Line Tools `16.3+` (AppKit, Metal, CoreText, UTType, etc.).
  - **Linux:** Clang `19+`, Vulkan driver, `wgpu-native` v29 (official builds reserve ~128 MiB device + ~64 MiB host blocks), Wayland, XCB, xkbcommon, FreeType, HarfBuzz, Fontconfig (`dbus-1` optional in `package.blood`). Headless tests work without dev libs; `ui.run` returns `2` without the renderer.
  - **Windows:** Marked **Experimental** (Win32, Direct3D 12, DirectWrite, DirectComposition, IMM32, UIA — zero external DLLs).
- **Current QA Linux `x86_64` VM environment gaps (upfront honesty):**
  - Present: `DISPLAY=:99`, `/usr/bin/Xvfb`, `/usr/bin/xdotool`, `xcb/xcb.h`, `freetype2/ft2build.h`, `fontconfig/fontconfig.h`.
  - Missing / below spec: `wayland-client.h`, `xkbcommon/xkbcommon.h`, `harfbuzz/hb.h`, `dbus-1`, `wgpu.h` / `libwgpu_native.so`, and local `clang` is `18.1.3` (< `19` listed in `pkg/ui/README.md`).

### 31.3 Independent QA Acceptance Matrix (Ready for First Fixed `feature/desktop-gui` Checkpoint)

When a fixed `feature/desktop-gui` SHA is delivered, QA will verify independently (separate fixtures, zero edits to production code):
1. **Baseline & dependency policy:** Exact SHA, `feature/desktop-gui` branch origin, narrowly scoped `AGENTS.md` + ADR dependency exception (`pkg/ui` + companions + required FFI/callbacks only), pinned compiler & package versions (no floating `HEAD` ref), `ADR-010` / Issue `#3` / `ADR-009` / `QA-024` preserved in backlog.
2. **Standalone CLI preservation:** `clot` builds and runs cleanly without GUI packages, graphics libs, or a display server; `clot` and `clot-desktop` share one core (no duplicated algorithms, no scraping human-readable CLI output); existing core/CLI gates (`load`/`check`/`lint`/`test`/VM/`phase0`) pass.
3. **Phase A (Feasibility):** Native window creation & clean shutdown, layout/buttons/text input/scrollable list, folder picker, non-blocking background scan of disposable synthetic fixtures, worker result/error delivery, safe cancellation/stop boundary, `docs/BLOOD-RESEARCH.md` notes.
4. **Phase B (Read-Only):** Models (roots, add/select dir, scan progress, search/filter/sort, logical/shard/physical distinction, empty/loading/partial/failure states), Model Details (GGUF/Safetensors/ONNX/MLX/shards, missing/malformed/verify, memory assumptions, copyable paths), Duplicates (verified groups, hard-link vs copy, canonical/copies, `logical_upper_bound`, no name/quant conflation), Storage & Health (`storage`/`doctor`/`verify`, honest unavailable values vs `0`, copyable diagnostics), Settings (validated atomic edits, add/remove dirs without deleting files, whole-drive scan warning), visible refresh.
5. **Phase C (Mutating & Lifecycle):** Dry-run-first `share`/`move` preview with exact paths/shards/overwrite/backup/limitations, explicit confirm required (no mutation on row select or preview open), execution-time revalidation (stale preview invalidated when file/dest changes), Ollama/HF/hard-link/symlink/`EXDEV`/overwrite guardrails intact, `rollback` list/status/confirm/failure recovery, safe cancel/window-close (never kills worker mid-transaction).
6. **Usability, A11y & Adversarial:** Keyboard nav, visible focus, accessible labels, contrast/scaling, resizable layout, long paths, duplicate-submit guard, large-list/long-scan responsiveness, concurrent CLI+GUI index/config locks, Unicode/spaces/symlinks/hard links/external drive, failure injection & crash recovery, packaging & runtime dep declarations.
7. **Per-Platform Reporting Fields (recorded separately, never inferred across OSes or from headless renders):**

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| Linux `x86_64` | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Awaiting candidate; note `clang 18.1.3` + missing `wgpu-native`/Wayland/xkbcommon/HarfBuzz in current VM |
| Linux `arm64` | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Awaiting candidate |
| macOS `arm64` | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Awaiting candidate (requires Xcode CLT `16.3+` + real desktop run) |
| Windows `x86_64` | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Awaiting candidate (`pkg/ui` marked Experimental; requires real Win32/D3D12 run) |
| macOS `x86_64` | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

### 31.4 Cross-Platform Manual Check & Stop Condition
- **Status:** **`WAIT`** — no `feature/desktop-gui` checkpoint available yet. Ending this QA run cleanly without polling per Section 12.

---

## 32. `v0.4.0` "Native Desktop GUI — Blood UI" Review (`feature/desktop-gui` @ `9e302e9`) — **`FAIL`**

- **Date:** `2026-12-30`
- **Target:** `origin/feature/desktop-gui` @ `9e302e99f683d31a660738b90408649608e8e222` (4 commits on top of `e69bea5`: `1fb2a17`, `3f32757`, `ca7d072`, `9e302e9`; 21 files, `+3,230/-59`). Also verified `agent/dev` @ `e69bea5` CI run `52790955249` **`success`** (`2m6s`) and `v0.3.2` CI run `52790512101` **`success`** (`1m57s`, matching `README.md` benchmark table job totals: `46s` / `51s` / `1m21s` / `1m53s`). Open Issue `#4` noted (local benchmark TODO, non-blocking).
- **Method:** Detached temp worktree `/tmp/clot-qa-9e302e9` (removed cleanly afterward), zero edits to `src/`, `desktop/`, `feature/desktop-gui`, `agent/dev`, or `main`.
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib modules used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 32.1 Build, Test & Standalone CLI Gates (`x86_64-unknown-linux-gnu`, `clang 18.1.3`)

| Gate | Command | Status | Exact Output |
|---|---|---|---|
| Fetch locked Blood UI deps | `blood pkg fetch` | **`PASS`** | `12 verified dependencies` (`ui`, `ui.app`, `ui.desktop` FFI; pinned rev `427981f4d5a5` / `v0.0.25`) |
| Workspace load & check | `blood load . && blood check` | **`PASS`** | `ok: load`, `ok: check` *(Note: fresh checkout requires `blood pkg fetch` before `blood load .`)* |
| Core lint | `blood lint clot` | **`PASS`** | `0` err/warn, `7` pre-existing `src/` advice items |
| Desktop lint | `blood lint clot_desktop` | **`PASS`** | `ok: 0 lint findings` |
| Full workspace tests | `blood test --timeout 120` | **`PASS`** | `82/82` (`77` core + `5` desktop; `failed=0 skipped=0 refused=0`) |
| VM property tests | `blood test --engine vm -k "(VM)"` | **`PASS`** | `3/3` (`cases=8` each) |
| Phase 0 suite | `(cd phase0 && blood load . && blood check && blood lint && blood test)` | **`PASS`** | `19/19`, `0` lint findings |
| Standalone `clot` CLI (`-O3`) | `blood build clot.main --release --opt 3 -o target/clot` | **`PASS`** | `2,726,304` B; `ldd`: `libc.so.6` only; `--version` -> `0.3.2` |
| Standalone CLI smoke (`DISPLAY`/`WAYLAND_DISPLAY` unset) | Synthetic `mktemp -d` (spaces, Unicode CJK, hardlink, duplicate, bad GGUF) | **`PASS`** | `scan`: `3` models / `3` hashed / `1824` B; `duplicates`: `1` dup / `1` hardlink (`logical_upper_bound`); `verify`: `3/3 ok`; `doctor`: `ok` (`11/0/0`); `inspect bad.gguf`: `rc=1` |
| `clot_desktop` build | `blood build clot_desktop.main -o target/clot-desktop` | **`BUILD PASS`** | `3,344,840` B with `clang 18.1.3` (`ldd`: `libc.so.6` only; missing `wayland-client`/`xkbcommon`/`harfbuzz`/`dbus-1`/`wgpu-native`) |
| `clot_desktop` launch (`--config`/`--index`, `DISPLAY` unset, `--headless-render`, `--version`, `--help`) | `timeout 5s ./target/clot-desktop ...` | **`FAIL` (`QA-070`)** | **Infinite spin-loop** (hung 10 min in initial run; `timeout 5s` hit on probes; stderr spammed `ui linux: built without Wayland/XCB/xkbcommon headers; native window host unavailable` thousands of times — `48,677` truncated lines on `--help`) |

### 32.2 Per-Platform GUI Coverage Matrix

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `clang 18.1.3`, no `wgpu-native`/Wayland/xkbcommon/HarfBuzz) | **`BUILD PASS`** | **`FAIL` (`QA-070`)** | **`BLOCKED`** | Built `3,344,840` B, but launch enters infinite retry spin-loop instead of exiting `rc=2` |
| **Linux `x86_64`/`arm64`** (with `clang-19` + `/usr/local` `wgpu-native` v29) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Requires external host/CI with `/usr/local` write access |
| **macOS `arm64`** (Xcode CLT `16.3+`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Requires external macOS desktop run |
| **Windows `x86_64`** (Experimental Blood UI) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Requires external Windows Win32/D3D12 run |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

### 32.3 Findings (`QA-069`–`QA-081` on `9e302e9`)

| ID | Severity | Location | Finding & Required Fix |
|---|---|---|---|
| **`QA-069`** | **CRITICAL** | `desktop/src/state.blood:476-482`, `desktop/src/worker.blood:80-105` | **Stale `move_preview` cross-file safety bug:** `SelectModel` overwrites `s.move_src_input` without clearing `s.move_preview`, and `build_job_request` rebuilds `ApplyMove`/`ApplyShare` options from live UI fields instead of `mp.options`/`sp.options`. Previewing `move A -> dst`, selecting `B` in Models, and clicking Apply Move executes `move B -> dst` against `A`'s snapshot. **Fix:** Clear `s.move_preview` in `SelectModel` and execute `sp.options`/`mp.options` directly for Apply jobs. Add regression test. |
| **`QA-070`** | **HIGH** | `desktop/src/main.blood:239-339` | **Launch infinite spin-loop when native window host is unavailable:** On Linux without Wayland/XCB/xkbcommon headers, `clot-desktop` spins at 100% CPU printing `ui linux: built without Wayland/XCB/xkbcommon headers; native window host unavailable` instead of exiting `rc=2` once (contradicts `README.md` / `docs/BLOOD-RESEARCH.md` Section 5.2). **Fix:** Break immediately when `runner.open_error_count() > 0` and return `2`. |
| **`QA-071`** | **HIGH** | `desktop/src/worker.blood:167-176`, `desktop/src/state.blood:693-731` | **`PreviewMove` does not fingerprint `dest_path`:** `collect_move_paths` only snapshots `m.source_path`, and `PreviewFingerprint` has no `existed` flag. A destination file created or replaced between Preview and Apply (especially with Force overwrite) bypasses stale-preview checks. **Fix:** Snapshot `m.dest_path` (including absent-file state) and reject ApplyMove if destination state changes. |
| **`QA-072`** | **HIGH** | `desktop/src/state.blood:476-482`, `desktop/src/main.blood:304` | **UI-thread block on busy `SelectModel`:** `SelectModel` returns `.Some(.Inspect)` without checking `is_busy(s)`, causing `main.blood:304` to synchronously call `join_active_tasks` on the UI thread until a long scan/hash/move finishes. **Fix:** Guard `SelectModel` with `is_busy(s)` and never block the UI thread joining active workers during normal interaction. |
| **`QA-073`** | **MEDIUM** | `desktop/src/main.blood:265-274` | **Auto-quit hides failed job/rollback errors:** `.PollWorker` calls `cmds.quit()` whenever `!s.close_blocked_msg.is_empty() && !is_busy(s)` — even when `outcome.error.is_some()`. **Fix:** Keep the window open and clear `close_blocked_msg` when `s.job_status is .Failed` so errors and recovery steps stay visible. |
| **`QA-074`** | **MEDIUM** | `desktop/src/main.blood:117-146` | **Settings read-modify-write lost-update race:** `handle_save_settings` builds `next_cfg` from stale in-memory `s.config.custom_dirs` before `save_config(..., true)` acquires the lock (and skips `validate_non_empty_global`). Concurrent CLI `config add-dir`/`remove-dir` edits are silently dropped on Save. **Fix:** Add a locked reload-merge-save helper in `src/ops.blood`. *(Note: `save_config(..., true)` itself does acquire the advisory lock at `src/index.blood:334`.)* |
| **`QA-075`** | **MEDIUM** | `desktop/src/views.blood:204` | **`inspect_path` fires `.InspectPath` on every keystroke:** `v.field` invokes its callback on each edit (`pkg/ui` README), spawning background `Inspect` jobs per character when idle and dropping edits when busy. **Fix:** Add `Msg.SetInspectTarget(str)` and trigger `.Inspect` only from the Inspect button (or Enter). |
| **`QA-076`** | **MEDIUM** | `desktop/src/main.blood:287-292`, `desktop/src/worker.blood:185-200` | **Cancel only checked before job starts:** `cancel_before` is never re-read inside `execute_job` during `Scan`, `Duplicates`, or `Verify`, so clicking Cancel on a running read-only job leaves it running to completion. **Fix:** Thread cooperative cancel checks into long loops or honestly label cancellation as "pending next boundary". |
| **`QA-077`** | **MEDIUM** | `desktop/src/views.blood:422-429, 450-456` | **Dry-run preview hides warning messages:** `PreviewShare` and `PreviewMove` show warning count in `summary` without rendering `plan.warnings` strings. **Fix:** Render each warning line in the preview card before Apply. |
| **`QA-078`** | **LOW** | `desktop/src/worker.blood:235-246, 269-276, 313-316, 380-381, 456-457` | **Silent sub-call errors in worker:** Failures from `run_doctor`, `run_storage`, and `list_rollback_txs` are ignored (`if ... is .Ok(...)`), potentially displaying `"No recorded rollback transactions"` on error. |
| **`QA-079`** | **LOW** | `desktop/src/main.blood:7-24`, `desktop/src/state.blood:679-686`, `desktop/src/views.blood:39` | **Arg handling, `QuitRequested`, and header version mismatch:** `parse_desktop_args` ignores `--help`/`--version`, dangling/unknown flags, and empty `--config ""`/`--index ""`; `QuitRequested` skips read-only cancel/wait; header displays `v0.3.2` (`CLOT_VERSION`) while `desktop/package.blood` is `0.4.0`. |
| **`QA-080`** | **LOW** | `desktop/src/views.blood:6, 91-96, 163-189`, `desktop/src/state.blood:651-655` | **250-row cap & manual copy field:** `Models` uses `v.scroll` capped at `250` rows instead of virtualized `ui.VList`; `CopyText` shows a manual copy field instead of native clipboard where supported. |
| **`QA-081`** | **LOW** | `README.md:109-121`, `docs/REQUIREMENTS.md`, `docs/DECISIONS.md`, `.github/workflows/ci.yml` | **Docs/CI drift:** `README.md` omits `blood pkg fetch` before build/check/test; `REQUIREMENTS.md` R5 cites `desktop/package.lock`, `.Path { path: ".." }`, `desktop/src/app.blood`, and `ui.lint_layout`; `ADR-011` cites `Shared<Mutex<bool>>` and `ui.lint_layout` (not called in `desktop_tests.blood`); `ci.yml` does not yet build/test `feature/desktop-gui` or `clot_desktop`. |

### 32.4 Positive Verification Summary & Cleanup
- Clean workspace isolation: `target/clot` links `libc.so.6` only (`2,726,304` B) and passed headless CLI smoke with `DISPLAY`/`WAYLAND_DISPLAY` unset.
- Pure Blood UI stack pinned cleanly (`package.lock` rev `427981f4d5a5`, `ADR-011` scope honored, zero foreign frameworks); `ADR-010`/Issue `#3`, `ADR-009`, and `QA-024` preserved in backlog.
- Detached worktree `/tmp/clot-qa-9e302e9` and temp fixtures removed cleanly.











---

## 33. `v0.4.0` Round 1 Re-QA of `QA-069`–`QA-081` (`feature/desktop-gui` @ `9b972f0`) — **`FAIL`** *(0 Critical/High Data-Safety Bugs; 3 Medium `QA-082`/`QA-083`/`QA-085` + 2 Low `QA-084`/`QA-086`)*

- **Date:** `2026-12-31`
- **Candidate Reviewed (frozen):** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (parent candidate `9e302e99f683d31a660738b90408649608e8e222`; diff `12` files, `+818/-186`)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `9b972f06f681566ec7bbf4b58f9266697c968fb1`; cleaned back to zero modified/untracked files afterward)
- **Isolated Blood Store:** `BLOOD_DB="$HOME/.cache/blood-qa"` (`blood 0.0.25`, store vintage `#e480e909`; `clang` **`Ubuntu clang version 18.1.3 (1ubuntu1)`** start-to-end — unchanged throughout this run)
- **Independent QA Test Overlay:** `qa/sec33_desktop_probes_tests.blood` on `agent/qa` (executed temporarily inside `clot-review/desktop/tests/qa_sec33_tests.blood` with zero edits to candidate production or builder test files; removed from `clot-review` afterward)
- **CI Run Reviewed:** `52898187012` for `9b972f06` — Linux `x86_64` / Linux `arm64` / macOS `arm64`: `success` (per Coordinator dispatch summary; Windows log independently audited from saved file `win-ci-52898187012.log`, see §33.4)
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib modules used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 33.1 Candidate Gates (`x86_64-unknown-linux-gnu`, `clang 18.1.3`)

| Gate | Command | RC | Status | Exact Output / Notes |
|---|---|---:|---|---|
| Fetch locked deps | `blood pkg fetch` | `0` | **`PASS`** | `12 verified dependencies` (`ui`, `ui.app`, `ui.desktop` FFI; pinned rev `427981f4d5a5`) |
| Workspace load | `blood load .` | `0` | **`PASS`** | `ok: load` |
| Type & effect check | `blood check` | `0` | **`PASS`** | `ok: check` |
| Core lint | `blood lint clot` | `0` | **`PASS`** | `0` err/warn, `7` pre-existing `src/` advice items |
| Desktop lint | `blood lint clot_desktop` | `0` | **`PASS`** | `ok: 0 lint findings` |
| Full workspace tests | `blood test --timeout 120` | `0` | **`PASS`** | `listed=0 picked=83 executed=83 passed=83 failed=0 skipped=0 refused=0` *(note: verdict cache disabled for `desktop`: native link inputs could not be proved)* |
| VM property tests | `blood test --engine vm -k "(VM)"` | `0` | **`PASS`** | `listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` (`cases=8` each) |
| Phase 0 suite | `env -C phase0` (`load`, `check`, `lint`, `test`) | `0` | **`PASS`** | `ok: load`, `ok: check`, `ok: 0 lint findings`, `19/19` (`failed=0 skipped=0 refused=0`) |
| Standalone `clot` CLI (`-O3`) | `blood build clot.main --release --opt 3 -o target/clot` | `0` | **`PASS`** | `2,726,304` B; `ldd`: `libc.so.6` only; `--version` -> `0.3.2` |
| Headless CLI smoke (`DISPLAY="" WAYLAND_DISPLAY=""`) | Synthetic `mktemp -d` (spaces, Unicode `日本語 dir`, hardlink, duplicate, `bad.gguf`) | `0` (`verify`/`inspect bad` = `1` expected) | **`PASS`** | `scan`: `5` found / `5` hashed / `2951` B / `1` diag; `list`: `5`; `dup`: `1` dup / `1` hl / `logical_upper_bound` / `608` B; `verify`: `5` checked / `4` ok / `1` bad (`rc=1`); `doctor`: `ok` (`11/0/0`); `storage`: `2951/2343/608/608`; `inspect ok`: `rc=0`; `inspect bad`: `rc=1` |
| `clot_desktop` build (`clang 18.1.3`) | `blood build clot_desktop.main -o target/clot-desktop` | `0` | **`BUILD PASS`** | `3,475,144` B; `ldd` linked `libwayland-client`, `libxkbcommon`, `libxcb`, `libxcb-randr`, `libharfbuzz`, `libfontconfig`, `libfreetype` (no `wgpu-native` v29 renderer) |
| QA Section 33 overlay | `blood test -k "QA-SEC33" --show-output --timeout 120` | `0` | **`PASS`** | `4/4` (`failed=0 skipped=0 refused=0`); surfaced `QA-082`, `QA-083`, `QA-084`, `QA-086` |

### 33.2 `clot-desktop` CLI Argument & Headless Exit Probes (`clang 18.1.3`, `DISPLAY="" WAYLAND_DISPLAY=""`, `timeout 10s`)

| Probe | Args | RC | Wall | Lines (out/err) | Exact Summary |
|---|---|---:|---:|---:|---|
| `version` / `V` | `--version`, `-V` | `0` | `6–7 ms` | `1 / 0` | `0.4.0` (no window opened) |
| `help` / `h` | `--help`, `-h` | `0` | `7 ms` | `2 / 0` | `Clot Desktop v0.4.0 (shared core v0.3.2)` / `Usage: clot-desktop [--config PATH] [--index PATH] [--help] [--version]` |
| `unknown` / `cfg_ok_bogus` | `--bogus`, `--config c.json --bogus` | `2` | `6–7 ms` | `0 / 1` | `clot-desktop: error: unknown argument '--bogus' (run with --help for usage)` |
| `cfg_empty` / `cfg_ws` / `idx_empty` / `idx_ws` | `--config ""`, `--config "   "`, `--index ""`, `--index "   "` | `2` | `7 ms` | `0 / 1` | `clot-desktop: error: --config|--index path must not be empty` |
| `cfg_dangling` / `idx_dangling` / `c_dangling` / `i_dangling` | `--config`, `--index`, `-c`, `-i` | `2` | `7 ms` | `0 / 1` | `clot-desktop: error: missing value for ...` |
| `cfg_eq` | `--config=/tmp/c.json` | `2` | `8 ms` | `0 / 1` | `unknown argument '--config=/tmp/c.json'` *(UX note: `=` form unsupported)* |
| `cfg_empty_ver` | `--config "" --version` | `2` | `15 ms` | `0 / 1` | `--config path must not be empty` |
| `cfg_ok_ver` | `--config c.json --version` | `0` | `8 ms` | `1 / 0` | `0.4.0` |
| `cfg_dashdash_ver` | `--config --version` | `2` | `70 ms` | `0 / 2` | Treated `--version` as config path value, then hit missing renderer `rc=2` *(minor UX note)* |
| `headless_launch_with_idx` | `--config c.json --index i.json` | `2` | `71 ms` | `0 / 2` | `ui linux: built without the wgpu-native v29 renderer; ...` + `clot-desktop: unable to open native window host ...` (zero spin-loop!) |
| `headless_launch_fresh` | `--config fresh.json --index fresh-index.json` | `2` | `72 ms` | `0 / 2` | Same 2 stderr lines, zero spin-loop |

### 33.3 Per-Platform GUI Coverage Matrix

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `clang 18.1.3`, Wayland/XCB/xkb/HB/FT/FC libs present, no `/usr/local` `wgpu-native` v29) | **`BUILD PASS`** | **`BLOCKED`** *(clean `rc=2` in `71 ms`, 2 stderr lines; NOT a GUI LAUNCH PASS)* | **`BLOCKED`** | `QA-070` spin-loop fixed; interactive window still blocked by missing `/usr/local` `wgpu-native` v29 |
| **Linux `x86_64`/`arm64`** (with `clang-19` + `/usr/local` `wgpu-native` v29) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | Requires external host/CI with `/usr/local` write access |
| **macOS `arm64`** (Xcode CLT `16.3+`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | CI run `52898187012` passed headless checks (not interactive desktop launch) |
| **Windows `x86_64`** (Blood `0.0.25`, MSVC x86) | **`BLOCKED` (`QA-085`)** | `NOT TESTED` | `NOT TESTED` | `win-ci-52898187012.log`: Blood `0.0.25` rejects `ui.desktop/win/desktop_win.c` (`__asm__` disallowed on MSVC x86 targets) — `refused=6` (`clot_desktop.tests.*`). Standalone `clot.exe` CLI **passed**. |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

### 33.4 Independent Verification of Saved Windows CI Log (`win-ci-52898187012.log`)

- Exact counts verified via `grep`:
  - `blood load .`, `blood check`, `blood lint clot`, `blood lint clot_desktop` (`ok: 0 lint findings`), VM `3/3`, `QA-050` (`1/1`), `blood build clot.main --release --opt 3 -o target/clot.exe` (`0.3.2`), `DriveInfo` (`235741900800` B), and full Windows CLI/NTFS smoke battery (incl. `QA-049`/`051`/`053`/`054`/`057`/`062`/`063`/`064`/`065`/`066`) all **`PASS`**.
  - `blood test` summary: **`listed=0 picked=83 executed=77 passed=51 failed=26 skipped=0 refused=6`**.
  - **`26 / 26`** `fail cases=1:` lines match exact allowlisted `std.sys.IoError (tag 1)` symlink failures (`0` non-`IoError` failures).
  - **`6 / 6`** `refused` lines are `clot_desktop.tests.*` failing with: `[lower] rejected emit: native link refused external package 'ui.desktop' (.../win/desktop_win.c): inline assembly keyword '__asm__' is not allowed on MSVC x86 targets: I/O errno 1 (Operation not permitted)`.
  - `Assert-SymlinkOnlyFailures` exited `1` specifically because `refused=6` != `0`.

### 33.5 Finding-by-Finding Status (`QA-069`–`QA-081` + New `QA-082`–`QA-086`)

| ID | Priority | Status | Evidence & Notes |
|---|---|---|---|
| **`QA-069`** | CRITICAL | **`CLOSED`** | `SelectModel` clears `move_preview` on source change (incl. trailing-space `"$a "` -> `a`); all 5 move & 5 share toggles/inputs clear previews; `build_job_request` strictly freezes `sp.options`/`mp.options` even when live fields are mutated directly (`QA-SEC33-069` `PASS`). |
| **`QA-070`** | HIGH | **`CLOSED`** | `run_desktop` breaks on `runner.open_error_count() > 0` and exits cleanly `rc=2` in `71–72 ms` with `2` stderr lines (zero spin-loop). |
| **`QA-071`** | HIGH | **`CLOSED`** *(see `QA-084`)* | Verified absent->regular file, absent->dangling symlink, existing file (`force: true`) modified, trailing-slash dir resolved dst created, src inode swap (same bytes), and share regular->symlink-to-hardlink all rejected as stale (`QA-SEC33-071` `PASS`). Residual edge cases filed as `QA-084`. |
| **`QA-072`** | HIGH | **`CLOSED`** | `SelectModel` while `.Running` and `.Canceling` returns `.None` leaving active job untouched; `main.blood:317,359` guards `join_active_tasks` with `!is_slot_active(slot)` (verified no unguarded UI-thread joins in `desktop/src/`). |
| **`QA-073`** | MEDIUM | **`CLOSED`** *(see `QA-083`)* | `.PollWorker` keeps window open and clears `close_blocked_msg` when `s.job_status is .Failed` (incl. failed rollback). Separate `cancelled && error.is_some()` branch filed as `QA-083`. |
| **`QA-074`** | MEDIUM | **`CLOSED`** *(see `QA-086`)* | `run_config_update_settings` holds `<config>.lock`, reloads from disk, merges all 5 fields, preserves `custom_dirs` `[d1, d2, d3]` in order, rejects empty `--config ""` and empty `ollama_dir`, and leaves corrupt JSON untouched (`QA-SEC33-072-073-075-076-078` `PASS`). Whitespace `--config "   "` in core helper filed as `QA-086`. |
| **`QA-075`** | MEDIUM | **`CLOSED`** | `views.blood:224` binds `inspect_path` to `.SetInspectTarget` (audited all 12 `v.field(` calls — none spawn heavy jobs per keystroke); `Inspect` button triggers `.StartInspectSelected`. *(Minor UX: Enter-key submit not bound in `ui.FieldSpec {}`.)* |
| **`QA-076`** | MEDIUM | **`CLOSED`** | `execute_job_with_slot` polls `slot.cancel_requested` pre-start and between `.RefreshAll`/`.Scan`/`.Verify` post-phases; all 3 mutating jobs ignore cancel and all 8 read-only jobs honor pre-cancel; Cancel button honestly reads `"Cancel (Next Safe Step)"` / `"Cancel (After Atomic Step)"`. *(Note: inner `run_scan`/`run_duplicates`/`run_verify` loops do not yet poll cancel mid-phase.)* |
| **`QA-077`** | MEDIUM | **`CLOSED`** | Verified in separate `ui.Scene` instances that `sh_pw_0`, `sh_pw_1`, `mv_pw_0`, `mv_pw_1` mount with `.Some` rects in `Operations` (`134` vs `116` nodes, `.None` when cleared). *(Note: builder test only checked `wo.node_count() > 10`.)* |
| **`QA-078`** | LOW | **`CLOSED`** *(caused `QA-082`)* | Corrupt `index.json` surfaces `Index error` + `Storage error`; corrupt rollback file surfaces `tx: .None` + `error: .Some`; unreadable `rollbacks/` sets `rollbacks_error` and mounts `rb_err_row`. *(Minor note: prior `s.rollbacks` rows remain below `rb_err_row` on refresh error.)* Caused fresh-launch regression `QA-082`. |
| **`QA-079`** | LOW | **`CLOSED`** | `--version`/`-V` -> `0.4.0` (`rc=0`), `--help`/`-h` (`rc=0`), unknown/empty/whitespace/dangling/`--config=/...` -> `rc=2`, `QuitRequested` matches `CloseRequested`, header badge `v0.4.0 · core v0.3.2`. *(Minor note: `--config --version` treats `--version` as path value.)* |
| **`QA-080`** | LOW | **`CLOSED`** | `ui.VList` virtualizes 450 rows (`156` nodes, no 250-row cap), scroll clamps cleanly even after index shrinks from 450->2 rows without clearing `model_scroll_y`, `selected_entry` finds row 399. Real `ui.lint_layout` returned **`0` default findings** on all 6 tabs at `1140x760` and `780x520`, **`0` strict findings** on `Operations` with long warnings, and `1` strict informational finding (`viewport_read`) on `Models` (`v.list`). Confirmed no public text clipboard API in `ui`/`ui.desktop` `0.0.25` (`host_clipboard_write` requires private `host: u64`). *(Minor: builder test discarded `let _ = ui.lint_layout(...)`; `model_scroll_y` stays stale numerically until next scroll/filter; `64pt` vs `58pt` row height spacing should be eyeballed live.)* |
| **`QA-081`** | LOW | **`CLOSED`** *(superseded for Windows CI by `QA-085`)* | `blood pkg fetch` documented in `README.md` & `ci.yml`; zero stale refs to `app.blood`, `desktop/package.lock`, `Shared<Mutex<bool>>`, or `.Path { path: ".." }`; `feature/desktop-gui` & Linux `x86_64` `clot_desktop` wired into `ci.yml`. *(Update Windows status from `NOT TESTED` to `BUILD BLOCKED` under `QA-085`.)* |
| **`QA-082`** | **MEDIUM** | **`OPEN` (NEW)** | **Fresh first-time launch displays red `ERROR` banner hiding onboarding notice** (`desktop/src/worker.blood:288-292`, `src/ops.blood:1946-1953`). When `index.json` does not exist yet, `RefreshAll` still calls `run_storage`, which fails `NotFound` (`"index '...' — run 'clot scan' first"`). Repro: `QA-SEC33-072-073-075-076-078` -> `QA82_fresh_refresh_error=Storage error: not found: ...`, hiding `"No index yet — add a model folder in Settings and click Scan."` in `views.blood:80`. **Fix:** Skip `run_storage` in `RefreshAll` when `o.index.is_none()` (and `idx_res` was `.Ok(.None)`). |
| **`QA-083`** | **MEDIUM** | **`OPEN` (NEW)** | **`apply_worker_outcome` drops errors when `o.cancelled && o.error.is_some()`** (`desktop/src/worker.blood:651-653`, `desktop/src/main.blood:323`). If `RefreshAll` hits `Config error` or `Index error` and user cancels/closes before the next phase, `if o.cancelled` sets `job_status = .Cancelled`, skips setting `job_error`/`tech_detail`, and allows `.PollWorker` auto-quit to hide the error. Repro: `QA73_cancelled_plus_err_status=Cancelled job_error=DROPPED`. **Fix:** Preserve `o.error`/`o.tech_detail` (and prevent auto-quit when `o.error.is_some()` even if `o.cancelled` is true). |
| **`QA-084`** | **LOW** | **`OPEN` (NEW)** | **Preview snapshot defense-in-depth gaps** (`desktop/src/state.blood:814-826`, `desktop/src/worker.blood:499-504`). (a) Non-`NotFound` stat errors (`ENOTDIR`, `Denied`) are silently skipped (`QA71_enotdir_snaps_len=0`) instead of failing preview. (b) `PreviewMove` to an absent file inside a symlinked parent dir misses retargeting `plink -> pa` to `plink -> pb` when both target files are absent (`QA71_retargeted_parent_symlink=MISSED_RETARGET`). **Fix:** Propagate non-`NotFound` errors during snapshot capture and optionally record parent dir identity for absent move destinations. |
| **`QA-085`** | **MEDIUM** | **`OPEN` (NEW)** | **Windows CI red & Windows GUI `BUILD BLOCKED` under Blood `0.0.25`** (`win-ci-52898187012.log`, `.github/workflows/ci.yml:495`, `ui.desktop/win/desktop_win.c`). Blood `0.0.25` refuses all `6` `clot_desktop.tests.*` with `__asm__ is not allowed on MSVC x86 targets` (`listed=0 picked=83 executed=77 passed=51 failed=26 skipped=0 refused=6`). **Fix:** Scope Windows CI's `blood test` explicitly to `clot` core (keeping strict symlink allowlist + explicitly noting `clot_desktop` is `BLOCKED` on Windows under Blood `0.0.25`, never masking unexpected failures), and update `README.md`/`docs/HANDOFF.md`/`docs/BLOOD-RESEARCH.md` Windows status from `NOT TESTED` to `BUILD BLOCKED`. |
| **`QA-086`** | **LOW** | **`OPEN` (NEW)** | **`validate_non_empty_opt` accepts whitespace-only `--config "   "` / `--index "   "`** (`src/ops.blood:392-400`). Direct `clot.ops` callers (e.g. `run_config_update_settings` with `config: .Some("   ")`) return `Ok` and create literal `"   "` and `".   .lock"` files in CWD (`QA74_ws_config_is_err=false`). *(CLI `clot-desktop` `parse_desktop_args` already trims and rejects whitespace.)* **Fix:** Use `v.trim_view().is_empty()` in `validate_non_empty_opt` (and `validate_non_empty_paths`). |

### 33.6 Untested Coverage & Cleanup
- **Untested:** Live interactive GUI rendering/input/resize/DPI/IME/a11y on Linux (with `/usr/local` `wgpu-native` v29), macOS `arm64`, and Windows `x86_64`; real multi-thread contention between concurrent CLI & GUI processes on live `config.json.lock` (only sequential lock reload-merge-save verified); mid-phase cancel inside long multi-GiB `run_scan`/`run_duplicates`/`run_verify`.
- **Cleanup verified:** Removed `clot-review/desktop/tests/qa_sec33_tests.blood`, `clot-review/target/`, and the `QA-086` artifacts `"   "` / `".   .lock"`; confirmed `git -C clot-review status --short --ignored` is empty at `9b972f06f681566ec7bbf4b58f9266697c968fb1`; no stray `clot` processes running.

---

## 34. `v0.4.0` Round 2 Re-QA & Live `Xvfb :99` / Vulkan (`llvmpipe`) Interactive GUI Audit (`f4caf02` / `22e9244`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-085` Windows CI Pending Push)**

- **Date:** `2026-12-31`
- **Code Candidate Reviewed (frozen):** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` (atop `9b972f06f681566ec7bbf4b58f9266697c968fb1`, plus Round 1 docs `70cfe7c`/`17f2d89`)
- **Docs / Coordination SHA (HEAD of review worktree):** `22e92441259233aa408be9f676a51006e6c0d57a`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `22e92441259233aa408be9f676a51006e6c0d57a`, cleaned spotless afterward)
- **Toolchain & Isolation:** `blood 0.0.25 (store vintage #e480e909)`, `BLOOD_DB="$HOME/.cache/blood-qa"` (workspace) and `BLOOD_DB="$HOME/.cache/blood-qa-p0"` (`phase0`), `clang-19` (`Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)`), rootless `wgpu-native v29.0.1.1` wrapper `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`), `/usr/bin/xdotool`, Python `ctypes` `libX11.so.6` + `PIL`.
- **Independent QA Artifacts on `agent/qa`:** `qa/sec34_round2_probes_tests.blood` (adapted for `QA-084` `fails { ClotError }` signature; original `qa/sec33_desktop_probes_tests.blood` retained for history) and `qa/x11_gui_probe.py`.
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib modules used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 34.1 Automated Candidate Gates (`x86_64-unknown-linux-gnu`)

| Gate | Command | RC | Status | Exact Summary |
|---|---|---:|---|---|
| Fetch locked deps | `blood pkg fetch` | `0` | **`PASS`** | `12 verified dependencies` (`11` @ `427981f4d5a5` + `ui.desktop` `.Git` @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`) |
| `ui.desktop/win/desktop_win.c` check | `diff` + `grep` vs `427981f4d5a5` | `0` | **`PASS`** | `<wchar.h>` removed (`wmemchr` replaced by explicit loop); **`0` direct `__asm__` tokens** |
| Workspace load / check | `blood load .` / `blood check` | `0` | **`PASS`** | `ok: load`, `ok: check` |
| Core & Desktop lint | `blood lint clot` / `blood lint clot_desktop` | `0` | **`PASS`** | `clot`: `0` err/warn (`7` pre-existing advice); `clot_desktop`: **`ok: 0 lint findings`** |
| Full workspace tests | `blood test --timeout 120` | `0` | **`PASS`** | `listed=0 picked=85 executed=85 passed=85 failed=0 skipped=0 refused=0` |
| VM property tests | `blood test --engine vm -k "(VM)"` | `0` | **`PASS`** | `listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` (`cases=8` each) |
| Phase 0 suite (`blood-qa-p0`) | `env -C phase0` (`load`, `check`, `lint`, `test`) | `0` | **`PASS`** | `ok: load`, `ok: check`, `ok: 0 lint findings`, `19/19` |
| Standalone `clot` CLI (`-O3`) | `blood build clot.main --release --opt 3 -o target/clot` | `0` | **`PASS`** | `2,726,304` B; `ldd`: `libc.so.6` only; `--version` -> `0.3.2` |
| Headless CLI smoke (`DISPLAY="" WAYLAND_DISPLAY=""`) | Synthetic `mktemp -d` (`my models/日本語 dir`, dup, hardlink, split-shard, `corrupt header.gguf`) | `0` (`verify`/`inspect bad` = `1`) | **`PASS`** | `scan`: `6` / `6` hashed / `25063` B / `1` diag; `dup`: `1` dup / `1` hl / `logical_upper_bound` / `4192` B; `verify`: `6` / `5` ok / `1` bad (`rc=1`); `doctor`: `ok` (`11/0/0`); `storage`: `25063/20871/4192/4192`; `inspect bad`: `rc=1` |
| `clot_desktop` (`wgpu-clang`) | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | **`BUILD PASS`** | `3,520,216` B; `ldd` resolves `libwgpu_native.so => /home/antigravity/.local/wgpu-native/lib/libwgpu_native.so` (baked rpath; works with `LD_LIBRARY_PATH` unset) |
| `clot-desktop` arg & headless probes | `env -u LD_LIBRARY_PATH DISPLAY="" WAYLAND_DISPLAY=""` | `0` / `2` | **`PASS`** | `--version`/`-V`/`--help`/`-h` `rc=0` (`8–9 ms`); `--bogus`/`--config ""`/`--config "   "`/literal `--index $' \t '`/`--config` `rc=2` (`8–9 ms`); headless no-display `rc=2` (`74 ms`, `2` stderr lines, zero spin) |
| QA Section 34 overlay | `blood test -k "QA-SEC34" --show-output --timeout 120` | `0` | **`PASS`** | `2/2` (`failed=0 skipped=0 refused=0`) |

### 34.2 Live `Xvfb :99` + Vulkan (`llvmpipe`) Interactive GUI Audit

All launches used `env -u LD_LIBRARY_PATH DISPLAY=:99 WAYLAND_DISPLAY="" XDG_RUNTIME_DIR=<tmp>` against strictly isolated `mktemp -d` fixtures (no real host model dirs touched). Screenshots saved under coordinator scratch (`.../scratch/qa-r2-*.png`) and inspected visually via `view_file`:

| Flow / Screenshot | Live Outcome | Visual Inspection Notes |
|---|---|---|
| Fresh empty launch (`qa-r2-fresh.png`) | **`PASS`** (`1140x760`, `887` colors, RSS `156.8 MiB`) | Shows friendly `INFO  No index yet — add a model folder in Settings and click Scan.` (NO red `Storage error` — **live proof of `QA-082`!**). Note: `search_input` field lacks inset border on `t.bg`. |
| Live `Scan + Hash` (`qa-r2-models.png`) | **`PASS`** (`1,307` colors; GUI index `6` / `6` hashed / `1` diag — matches CLI) | Crisp badges (`custom`, `gguf`, `shard 1/2`, `shard 2/2`, `physical`, `malformed`, `PARTIAL`). **Minor visual findings:** 3-line wrapped paths slightly clip descenders inside `58pt` row (`QA-087`); CJK `日本語` renders as tofu `□□□` (VM lacks CJK font). |
| Click model row -> Details (`qa-r2-details.png`) | **`PASS`** (`811` colors) | Shows `qwen2-7b-00001-of-00002`, `shard 1/2`, full `BLAKE3`, shard group summary (`2/2 shard(s), arch=consistent, total=12.18 KiB`), explicit memory assumptions, `Copy Path` / `Copy Report`. |
| Duplicates tab + Find (`qa-r2-dups.png`) | **`PASS`** (`1,028` colors) | Matches CLI (`1` dup group, `1` hard-linked group, `logical_upper_bound`, `4.09 KiB`, `0 reclaimable bytes` on hard-link card). |
| Storage & Health + Verify (`qa-r2-storage.png`) | **`PASS`** (`832` colors) | `24.47 KiB` logical / `20.38 KiB` unique / `4.09 KiB` hl / `4.09 KiB` reclaimable / `82.26 GiB free / 97.87 GiB`, Verify `6` / `5 OK` / `1 invalid header`. `Doctor status` sits scrolled inside `380pt` container (`QA-088`). |
| Share / Move tab (`qa-r2-ops.png`) | **`PASS`** (`1,071` colors) | Dry-run switches & `Apply Share` disabled prior to preview. Bottom buttons `Preview Move`/`Apply Move` sliced vertically by hardcoded `420pt` `ops_scroll` (`QA-088`). |
| Live `Preview Share (Dry-Run)` (`qa-r2-ops-preview-live.png`) | **`PASS` (no mutation)** (`920` colors) | `Apply Share` enabled + `Clear Preview` shown; verified on disk that `alpha model` & `alpha hardlink` keep shared inode and `alpha duplicate` remains distinct. **Caught `QA-089`:** reports `potential savings 8.18 KiB` instead of `4.09 KiB` (sums hard-linked pair's same inode twice); `reason` leaks CLI flag wording `(pass --apply or --yes to execute)`. |
| Settings tab + `Browse...` (`qa-r2-settings.png`, `qa-r2-settings-browse.png`) | **`PASS`** (`872` / `893` colors) | Exact config/index paths, `Remove` listed; clicking `Browse...` prints `Native folder picker is unavailable on this platform (ui.desktop stub on Linux). Enter or paste a path and click Add Folder.` |
| Empty filter & Sort (`qa-r2-models-filtered-empty.png`, `qa-r2-models-sorted.png`) | **`PASS`** (`996` / `1,362` colors) | `Engine: Ollama` -> `No models match the current search/filter (6 total indexed).`; `Sort: Name` reorders `alpha duplicate` -> `qwen2-7b-00002-of-00002`. |
| Light theme & `800x540` resize (`qa-r2-light.png`, `qa-r2-narrow.png`) | **`PASS`** (`2,090` / `1,863` colors) | Crisp light contrast & responsive horizontal reflow; `58pt` row clipping (`QA-087`) more pronounced at `800x540`. |
| Clean close (`WM_DELETE_WINDOW` vs `xdotool windowclose`) | **`PASS` on `WM_DELETE_WINDOW`** | `XSendEvent(WM_DELETE_WINDOW)` exited **`rc=0` in `107 ms`**, `0` stdout, `0` stderr (all 3 live sessions!). Note: `xdotool windowclose` under WM-less `Xvfb` destroyed the X11 window (`BadWindow`) leaving the process sleeping in `do_sys_poll` until `SIGTERM` (`rc=143`). |

### 34.3 Per-Platform GUI Coverage Matrix

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native` `v29.0.1.1`) | **`BUILD PASS`** (`3,520,216` B) | **`LAUNCH PASS`** (`1140x760`, `rc=0` close in `107 ms`, `0` stderr) | **`INTERACTIVE TEST PASS`** *(with non-blocking Low `QA-087`–`QA-089`)* | Real interactive flows & 14 live screenshots audited; CJK font absent on VM (`□□□`). Real desktop GPU/WM/Wayland remain untested. |
| **Linux `x86_64`/`arm64`** (native desktop GPU / Wayland / `/usr/local` `wgpu-native`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External desktop run pending |
| **macOS `arm64`** (Xcode CLT `16.3+`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External macOS desktop run pending |
| **Windows `x86_64`** (`ui.desktop` `.Git` @ `e6c42ddbd582`) | **`BLOCKED`** *(fix landed, awaiting CI)* | `NOT TESTED` | `NOT TESTED` | `QA-085` Option 1 verified statically (zero `<wchar.h>`/`__asm__`), but **`windows-latest` CI has NOT run yet** due to HTTP `403` push block. |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

### 34.4 Finding-by-Finding Status (`QA-069`–`QA-089`)

| ID | Priority | Status | Evidence & Notes |
|---|---|---|---|
| **`QA-069`–`QA-081`** | CRIT–LOW | **`CLOSED`** | Verified in Round 1 (§33) and non-regressed in Round 2 (`85/85`, `QA-SEC34`, live GUI). |
| **`QA-082`** | MEDIUM | **`CLOSED`** | Fresh `RefreshAll` has `error.is_none()`, `storage.is_none()`, onboarding notice; `IndexCorrupt` surfaces `Index error` without duplicate `Storage error`; verified live in `qa-r2-fresh.png`. |
| **`QA-083`** | MEDIUM | **`CLOSED`** | `o.cancelled && o.error.is_some()` preserves error/tech_detail/`.Failed` and blocks `should_auto_quit`; clean cancel clears stale `tech_detail` and permits auto-quit (`QA-SEC34` + `desktop_tests`). |
| **`QA-084`** | LOW | **`CLOSED`** | `ENOTDIR` fails `capture_preview_snapshots_mode` explicitly; retargeted symlinked parent invalidates absent move dst preview; unrelated sibling file inside shared parent does NOT cause false staleness (`QA-SEC34` `PASS`). |
| **`QA-085`** | MEDIUM | **`BLOCKED (AWAITING WINDOWS CI)`** | Only `ui.desktop` switched to `.Git` `e6c42ddbd582` (`11` other deps @ `427981f4d5a5`); `ci.yml` untouched; `win/desktop_win.c` has `0` `<wchar.h>` and `0` `__asm__`. Cannot close until push HTTP `403` resolves and live `windows-latest` CI passes. |
| **`QA-086`** | LOW | **`CLOSED`** | `validate_non_empty_opt` & `validate_non_empty_paths` use `trim_view().is_empty()`; whitespace `--config "   "`, `--index " \t "`, `--path "   "` fail `InvalidConfig` with zero CWD artifacts (`QA-SEC34` + `cli_e2e_tests`; literal `$' \t '` rejected by `clot-desktop` `rc=2`). |
| **`QA-087`** | LOW | **`OPEN` (NEW — Visual)** | `desktop/src/views.blood:187`: Fixed `58pt` row height clips wrapped 2-line paths (3 lines total) inside `Models` rows (`qa-r2-models.png`, `qa-r2-light.png`, `qa-r2-narrow.png`). **Fix:** Increase row height (e.g., `74–80pt`) or middle-truncate long paths to single line. |
| **`QA-088`** | LOW | **`OPEN` (NEW — UX Polish)** | `desktop/src/views.blood:164,258,298,347,422,549`: Hardcoded `h: .Fixed(260..420)` scroll containers waste ~150–180pt at `1140x760` and slice `Preview Move`/`Apply Move` in `qa-r2-ops.png`, `Doctor status` in `qa-r2-storage.png`, and `Save Settings` in `qa-r2-settings.png`. Also: add inset border/surface style to `search_input`/`inspect_path` (`qa-r2-fresh.png`), and replace CLI flag text `(pass --apply or --yes to execute)` in GUI preview actions. |
| **`QA-089`** | LOW | **`OPEN` (NEW — Pre-existing Core)** | `src/migrate.blood` (`run_share` dry-run): `Preview Share` reports `potential savings 8.18 KiB` for 2 planned actions targeting the **same** `4.09 KiB` hard-linked inode (`alpha hardlink.gguf` + `alpha model.gguf` -> `alpha duplicate.gguf`), whereas `Duplicates` correctly reports `4.09 KiB` (`logical_upper_bound`). **Fix:** Deduplicate `total_saved_bytes` by source `FileIdKey` in `run_share`. |

*(Tiny doc nit: `docs/coordination/BUILDER-STATE.md` and `SESSION-HANDOFF.md` cite `origin/agent/qa @ 03849db`, whereas `03849db` is currently local-only due to HTTP `403`. Also polish nits in `desktop_tests.blood` — `lint_layout == 0`, `rect_of`, `model_scroll_y` clamp, `rollbacks` clear — are all verified clean!)*

### 34.5 Untested Coverage & Cleanup
- **Untested:** Native Windows `x86_64` build & CI (`QA-085` pending push), native macOS `arm64` desktop launch/interactive/folder picker, Linux real GPU/Wayland/window-manager chrome, live typing into `v.field` inputs, `Apply Share`/`Apply Move`/`Rollback` clicks in live X11 UI (covered headlessly in `TempDir` tests), IME/screen-reader/a11y, CJK font rendering (VM lacks CJK font).
- **Cleanup verified:** Removed `clot-review/desktop/tests/qa_sec34_tests.blood` and `clot-review/target/`; `git -C clot-review status --short --ignored` is empty at `22e92441259233aa408be9f676a51006e6c0d57a`; zero stray `clot`/`clot-desktop` processes running.

---

## 35. `v0.4.0` Round 3 Final Verification (`340d902` / `f220469`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-085` Windows CI Pending Push)**

- **Date:** `2026-12-31`
- **Code Candidate Reviewed (frozen):** `340d9024b92b31096301f663f0fbb633dc5f7efe` (parent `22e92441259233aa408be9f676a51006e6c0d57a`; `5` files `+170/-34`)
- **Docs / Coordination SHA (review HEAD):** `f220469ad21d5b46e0cbb55b95de362dc7b79d2f` (`5` files `+73/-65`; `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml` verified **0 diff lines**)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `f220469ad21d5b46e0cbb55b95de362dc7b79d2f`, cleaned spotless; `target/` removed, `git status --short --ignored` empty)
- **Toolchain & Environment:** `blood 0.0.25 (store vintage #e480e909)`, `BLOOD_DB="$HOME/.cache/blood-qa"` (`phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`), `clang-19` (`19.1.1`) + rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`).
- **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib modules used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 35.1 Automated Gates (`x86_64-unknown-linux-gnu`)

| Gate | Command | RC | Status | Exact Summary |
|---|---|---:|---|---|
| Untouched manifest/lock/CI | `git diff --stat 22e9244..f220469 -- package.lock desktop/package.blood workspace.blood .github/workflows/ci.yml` | `0` | **`PASS`** | Empty (`0` changes) |
| Workspace load / check | `blood load .` / `blood check` | `0` | **`PASS`** | `ok: load`, `ok: check` |
| Core & Desktop lint | `blood lint clot` / `blood lint clot_desktop` | `0` | **`PASS`** | `clot`: `0` err/warn (`7` pre-existing advice); `clot_desktop`: **`ok: 0 lint findings`** |
| Full workspace tests | `blood test --timeout 120` | `0` | **`PASS`** | `listed=0 picked=86 executed=77 passed=86 failed=0 skipped=0 refused=0 cached=9` |
| VM property tests | `blood test --engine vm -k "(VM)"` | `0` | **`PASS`** | `listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` (`cases=8` each) |
| Phase 0 suite (`blood-qa-p0`) | `env -C phase0` (`check`, `lint`, `test`) | `0` | **`PASS`** | `ok: check`, `ok: 0 lint findings`, `listed=0 picked=19 executed=16 passed=19 failed=0 skipped=0 refused=0 cached=3` |
| Standalone `clot` CLI (`-O3`) | `blood build clot.main --release --opt 3 -o target/clot` | `0` | **`PASS`** | `2,730,400` B; `ldd`: `libc.so.6` only; `--version` -> `0.3.2` |
| CLI `share --json` (`QA-089`) | Synthetic `mktemp -d` (`alpha hardlink` + `alpha model` -> `alpha duplicate`, `4192` B) | `0` | **`PASS`** | `planned=2`, `total_saved_bytes=4192`, `actions=[('alpha hardlink.gguf', 4192), ('alpha model.gguf', 0)]` |
| `clot_desktop` (`wgpu-clang`) | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | **`BUILD PASS`** | `3,528,408` B; `--version` `rc=0` (`0.4.0`), `--help` `rc=0`, no-display `rc=2` (`2` stderr lines) |

### 35.2 Live `Xvfb :99` + Vulkan (`llvmpipe`) Visual Audit (8 PNGs Visually Inspected via `view_file`)

All 8 screenshots under `.../scratch/qa-r3-*.png` were captured with `env -u LD_LIBRARY_PATH DISPLAY=:99 WAYLAND_DISPLAY="" XDG_RUNTIME_DIR=<tmp>` against isolated `mktemp -d` fixtures (`my models/日本語 dir`, dup, hardlink, split-shard `qwen2-7b`, `corrupt header.gguf`), with zero disk mutation verified (`R3_NO_MUTATION_CHECK: OK`) and clean `WM_DELETE_WINDOW` exit (`rc=0`, **`107 ms`**, `0` stdout, `0` stderr on all sessions):

| Screenshot | Outcome | Visual Findings |
|---|---|---|
| `qa-r3-fresh.png` (`1140x760`, `889` colors) | **`PASS`** | Bordered `Search models by name, path, or format` box on `t.surface`; friendly `INFO  No index yet — add a model folder in Settings and click Scan.` (`QA-082` + `QA-088`). |
| `qa-r3-models.png` (`1140x760`, `1,186` colors) | **`PASS`** | `76pt` rows (`MODEL_ROW_HEIGHT_PT = 82.0`, `h: .Fill`) give generous room; **zero descender clipping** on `qwen2-7b-00001-of-00002` and `qwen2-7b-00002-of-00002` (`QA-087`). |
| `qa-r3-storage.png` (`1140x760`, `878` colors) | **`PASS`** | `Storage Summary` + all `11` `Doctor status: ok (ok=11, warn=0, error=0)` rows + `Scan Diagnostics (1)` header fit cleanly without clipping (`QA-088`). *(Tiny cosmetic note: `[DiagnosticSeverity.Warning:malformed_gguf]` shows enum debug prefix.)* |
| `qa-r3-ops-preview.png` (`1140x760`, `1,137` colors) | **`PASS`** | `Safe Share` + `Safe Move` + `Rollback Transactions (0)` all fit on screen with bordered inputs; zero sliced buttons (`QA-088`). |
| `qa-r3-ops-preview-live.png` (`1140x760`, `1,105` colors) | **`PASS`** | **`Dry-run: 2 action(s), potential savings 4.09 KiB (logical_upper_bound). Warnings: 0.`** (**live proof of `QA-089`**, matching `Duplicates` and CLI `share --json` `4192` B!) and **`(dry-run (preview — click Apply Share to execute))`** (**live proof of `QA-088`**, zero `--apply`/`--yes` leaks!). `Safe Move` buttons fit cleanly below! |
| `qa-r3-settings.png` (`1140x760`, `997` colors) | **`PASS`** | All override fields bordered and **`Save Settings Atomically`** completely visible on screen (`QA-088`). |
| `qa-r3-light.png` (`1140x760`, `1,336` colors) | **`PASS`** | Crisp Light theme contrast, bordered search input, zero row clipping at `1140x760` (`QA-087` + `QA-088`). |
| `qa-r3-narrow.png` (`800x540`, `1,330` colors) | **`PASS`** *(minor cosmetic wrap)* | Responsive reflow with bordered inputs; note 1 very long path (`qwen2-7b-00001-of-00002`) wraps to 3 path lines (`4` total) touching bottom row border at `800px` (minor non-blocking cosmetic note for future `v0.4.x` polish). |

### 35.3 Finding-by-Finding Status (`QA-069`–`QA-089`)

| ID | Priority | Status | Evidence |
|---|---|---|---|
| **`QA-069`–`QA-084`, `QA-086`** | CRIT–LOW | **`CLOSED`** | Verified in Rounds 1–2 (§33–§34) and non-regressed (`86/86`, `3/3` VM, `19/19` `phase0`, live GUI). |
| **`QA-085`** | MEDIUM | **`BLOCKED (AWAITING WINDOWS CI)`** | `ui.desktop` `.Git` pin `e6c42ddbd582` unchanged & intact (`ci.yml` untouched). Live `windows-latest` CI has **not** run yet because `git push` is blocked by HTTP `403`. |
| **`QA-087`** | LOW | **`CLOSED`** | `MODEL_ROW_HEIGHT_PT = 82.0`, row `h: .Fixed(76.0)`, UTF-8-safe `middle_truncate_path` using `floor_char_boundary` for both head & tail (`desktop/src/state.blood:465-480`). Zero clipping at `1140x760` dark & light (`qa-r3-models.png`, `qa-r3-light.png`). *(Minor cosmetic wrap touch on `qwen2-7b` at `800x540`, non-blocking.)* |
| **`QA-088`** | LOW | **`CLOSED`** | `h: .Fill` across all 6 tab scroll/list containers (`models_vlist`, `inspect_scroll`, `dups_scroll`, `storage_scroll`, `ops_scroll`, `settings_scroll`), `draw_bordered_field` styling on all input fields, and `format_share_reason_gui` replacing `--apply or --yes` with `preview — click Apply Share to execute`. Verified live in all 8 `qa-r3-*.png` screenshots. |
| **`QA-089`** | LOW | **`CLOSED`** | `charge_saved_bytes` (`src/migrate.blood:790-799`) deduplicates `total_saved_bytes` by source `FileIdKey` strictly inside `if is_dry_run` (after skips) and after `applied_count += 1` (after errors/failures), so skipped/failed actions do not consume inode credit. Verified in `migrate_tests` (`dry` + `apply`), CLI `share --json` (`4192` B across `[4192, 0]`), and live `qa-r3-ops-preview-live.png` (`4.09 KiB`). |

- **Docs nit resolved:** `BUILDER-STATE.md` and `SESSION-HANDOFF.md` now accurately cite `local agent/qa @ 84d6cc2055f48fecf5386296d68ebe165cadad8b` and keep `QA-085` honestly labeled `FIX IMPLEMENTED — AWAITING WINDOWS CI`.
- **Minor non-blocking cosmetic backlog (`v0.4.x`):** Format `DiagnosticSeverity` as `"warn"`/`"error"` instead of `"DiagnosticSeverity.Warning"` in `Scan Diagnostics`; tighten `middle_truncate_path` byte budget or widen row padding slightly if `800x540` long-path wrapping matters visually.

### 35.4 Per-Platform GUI Coverage Matrix & Untested Coverage

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`) | **`BUILD PASS`** (`3,528,408` B) | **`LAUNCH PASS`** (`rc=0`, `107 ms`, `0` stderr) | **`INTERACTIVE TEST PASS`** | All Linux-verifiable findings `QA-069`–`QA-084` & `QA-086`–`QA-089` **`CLOSED`**. |
| **Linux `x86_64`/`arm64`** (native desktop GPU / Wayland / `/usr/local`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External desktop run pending |
| **macOS `arm64`** (Xcode CLT `16.3+`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External macOS desktop run pending |
| **Windows `x86_64`** (`ui.desktop` `.Git` @ `e6c42ddbd582`) | **`BLOCKED`** *(awaiting push + CI)* | `NOT TESTED` | `NOT TESTED` | `QA-085` Option 1 pending HTTP `403` push resolution + live `windows-latest` CI |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

- **Untested:** Live `windows-latest` CI/build, macOS `arm64` native GUI/folder picker, native Linux GPU/Wayland/WM chrome, live X11 typing into `v.field` inputs, live X11 `Apply Share`/`Apply Move`/`Rollback` clicks (covered headlessly), IME/screen-reader/a11y, CJK font rendering (VM lacks CJK font).
- **Cleanup verified:** `clot-review` spotless at `f220469ad21d5b46e0cbb55b95de362dc7b79d2f` (`target/` removed, zero untracked/modified files), zero stray `clot`/`clot-desktop` processes.

---

## 36. `v0.4.0` Round 4 Final Verification & Live X11 Interactive Suite (`e3a6b3d` / `0690aa1`, 2026-12-31)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Reviewed Code Candidate (frozen):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` (parent `5c906eb94ddab53c2c03c3c63d1c822d8e845d51`; `desktop/src/state.blood`, `desktop/src/views.blood`, `desktop/tests/desktop_tests.blood` `+117/-6`)
- **Reviewed Docs/Coordination HEAD:** `0690aa115c26185f5b1a9d1c9cc43944f8da3353` (`docs/PROGRESS.md`, `docs/coordination/BUILDER-STATE.md`, `docs/coordination/SESSION-HANDOFF.md` `+74/-44`)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD, verified spotless after cleanup)
- **Toolchain & Environment:** `blood 0.0.25 (store vintage #e480e909)`, `BLOOD_DB="$HOME/.cache/blood-qa"` (`phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`), `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang"` (`wgpu-native v29.0.1.1`, `clang-19`), `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`), `xdotool`, Python `ctypes` `libX11.so.6` + `PIL 13.0.0`, `XDG_RUNTIME_DIR="$(mktemp -d)"` (`chmod 700`).
- **QA Interactive Script:** `qa/x11_interactive_r4.py` (added on `agent/qa` in this round; closes the live X11 typing, `Ctrl+R`, `Escape`, `Apply Share`, `Rollback`, and `WM_DELETE_WINDOW` gap identified in Section 35).

### 36.1 Candidate Gates & Static Audits

| Gate | Command | `rc` | Verdict | Evidence |
|---|---|---|---|---|
| Untouched lock/manifest/CI | `git diff --stat 5c906eb..0690aa1 -- package.lock desktop/package.blood workspace.blood .github/workflows/ci.yml` | `0` | **`PASS`** | Empty (`0` changes) |
| Workspace check | `blood check` | `0` | **`PASS`** | `ok: check` |
| Core & Desktop lint | `blood lint clot` / `blood lint clot_desktop` | `0` | **`PASS`** | `clot`: `0` err/warn (`7` pre-existing advice); `clot_desktop`: **`ok: 0 lint findings`** |
| Full workspace tests | `blood test --timeout 120` | `0` | **`PASS`** | `ok listed=0 picked=87 executed=78 passed=87 failed=0 skipped=0 refused=0 cached=9` |
| VM property tests | `blood test --engine vm -k "(VM)"` | `0` | **`PASS`** | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` (`cases=8` each) |
| Phase 0 suite (`blood-qa-p0`) | `env -C phase0` (`check`, `lint`, `test`) | `0` | **`PASS`** | `ok: check`, `ok: 0 lint findings`, `ok listed=0 picked=19 executed=16 passed=19 failed=0 skipped=0 refused=0 cached=3` |
| Standalone `clot` CLI (`-O3`) | `blood build clot.main --release --opt 3 -o target/clot` | `0` | **`PASS`** | `2,730,400` B; `ldd`: `libc.so.6` only; `--version` -> `0.3.2` |
| `clot_desktop` (`wgpu-clang`) | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | **`BUILD PASS`** | `3,528,408` B; `--version` `rc=0` (`0.4.0`), `--help` `rc=0`, no-display `rc=2` (`0` stdout, `2` stderr lines) |
| Bench spot check (`-O3`) | `blood bench -k bench_gguf_parse_header` | `0` | **`PASS`** | `9,716.5 ns/iter` median, `10,062 ns/iter` p95, `1,014.4 MB/s`, `2.1 MiB` peak RSS (corroborates Builder's `9,422.3 ns/iter` / `1,046.0 MB/s` / `2.3 MiB`) |
| `views.blood` interpolation audit | `grep -n '\${' desktop/src/views.blood` | `0` | **`PASS`** | Confirmed `sd.severity` was the sole raw enum interpolation (`dr.status`, `a.status`, `a.method`, `m.method`, `recoverable_bytes_mode` are `str`). |

- **Mathematical audit of `middle_truncate_path` (`desktop/src/state.blood:484-506`):** For valid UTF-8 and `max_bytes >= 16` with `path.len() > max_bytes`, `head_target = max_bytes / 3 >= 5`, `tail_keep = max_bytes - head_target - 3 >= 8`, `head_b <= head_target` (`floor_char_boundary`), and `tail_b >= path.len() - tail_keep` (UTF-8 ceil advancing at most 3 bytes). Therefore `out.len() <= max_bytes`, `head_b < tail_b`, and both slices stay on valid UTF-8 char boundaries in `<= 3` iterations. Zero panic/underflow/unbounded-loop risk.

### 36.2 Full Live `Xvfb :99` + Vulkan (`llvmpipe`) Interactive Suite (`qa/x11_interactive_r4.py`)

Executed against isolated `mktemp -d` fixtures (`/tmp/clot-qa-r4-xaaqie7k`, cleaned automatically) with `HOME`, `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_RUNTIME_DIR` (`0700`), `WAYLAND_DISPLAY=""`, and `LD_LIBRARY_PATH` stripped. Final run **exited `rc=0`** (`PASS` across all 9 steps). Note: Initial script calibration runs aligned PIL detectors to Blood UI's `#dc2626` crimson accent palette (bright enabled `r>=185` vs dimmed disabled `r~155`), outlined `ui.kit` `Danger` buttons (`rgb(151, 92, 88)`), exact tab text band (`y=87`), `rows_box = (14, 340, 1126, 740)` (excluding `search_input` focus highlight), and modal button vertical band (`y=450..740`); zero app failures were masked.

| Step | Screenshot(s) Visually Verified (`view_file`) | Outcome | Verified Evidence |
|---|---|---|---|
| **1. Fresh Launch** | `qa-r4-fresh.png` (`1140x760`, `889` colors) | **`PASS`** | `config.json`/`index.json` absent; zero red `ERROR` banner; `INFO  No index yet — add a model folder in Settings and click Scan.` (`QA-082`). |
| **2. Live X11 Settings Typing + `Add Folder`** | `qa-r4-settings-before.png`, `qa-r4-settings-typed.png`, `qa-r4-settings-after.png` (`1140x760`, `997`/`921`/`997` colors) | **`PASS`** | Live `xdotool type` into `Directory path to scan` `v.field` entered `/tmp/clot-qa-r4-xaaqie7k/typed models dir` (with spaces!); `Add Folder` enabled bright crimson; clicking it wrote `config.json` on disk with `custom_dirs: ["/tmp/clot-qa-r4-xaaqie7k/typed models dir"]`, cleared input, and displayed `Remove` row. |
| **3. Live X11 `Ctrl+R` + `Scan`** | — | **`PASS`** | Sent `ctrl+r` (`RefreshAll`) cleanly with zero errors; clicked `Scan`; `index.json` populated on disk with `entries=7` (hardlink, duplicate, 2-shard `qwen2-7b`, long path, `日本語 dir`, `corrupt header.gguf`) and `diagnostics=1` (`malformed_gguf`). |
| **4. Live X11 `Models` Dark + Search Typing & Clear** | `qa-r4-models.png` (`1,185`), `qa-r4-search.png` (`1,116`), `qa-r4-search-cleared.png` (`1,223`) | **`PASS`** | Typed `"qwen2"` live into `search_input` -> filtered to `Virtualized rows 1-2 of 2 matching (7 total entries)` (`rows_box` diff `0.1032`). Sent `ctrl+a` + `BackSpace` -> restored all 7 rows (`rows_box` diff **`0.0000`**!). Generous `82pt` row padding, truncated paths clean. |
| **5. Light Theme + Narrow `800x540`** | `qa-r4-light.png` (`1140x760`, `1,336`), `qa-r4-narrow.png` (`800x540`, `1,178`) | **`PASS`** | `dark_lum=25.7` -> `light_lum=243.5`. At `800x540`, `qwen2-7b-00001-of-00002` wraps to **2** path lines (`3` total) with **generous bottom margin** — **zero bottom-border touch or descender clipping!** |
| **6. `Storage & Health` Diagnostics** | `qa-r4-storage.png`, `qa-r4-storage-diags.png` (`1140x760`, `878`) | **`PASS`** | Scrolled cleanly to reveal complete row: **`[warn:malformed_gguf] /tmp/clot-qa-r4-04gigeu3/typed models dir/corrupt header.gguf — malformed GGUF ... file too short (7 bytes) for GGUF header`**. **Zero raw `DiagnosticSeverity.Warning`!** |
| **7. Live `Share / Move` Full Mutation Round-Trip** | `qa-r4-ops-before.png` (`1,068`), `qa-r4-ops-preview.png` (`1,105`), `qa-r4-ops-applied.png` (`1,300`), `qa-r4-ops-rb-dialog.png` (`1,164`), `qa-r4-ops-rb-after-esc.png` (`1,311`), `qa-r4-ops-rollback.png` (`1,073`) | **`PASS`** | (a) `Preview Share (Dry-Run)` -> `Dry-run: 2 action(s), potential savings 4.09 KiB (logical_upper_bound)`, `preview — click Apply Share to execute`, **zero disk mutation**, `0` WALs. (b) `Apply Share` -> real disk hard-link (`shared inode=2230032 nlink=3`), `2` committed WAL JSONs (`statuses=['committed', 'committed']`), `INFO  Share applied: 2 tx(s), saved 4.09 KiB`. (c) `Rollback...` -> `Cancel`: dialog closed, hard-link & WAL unchanged. (d) `Rollback...` -> **`Confirm Rollback`**: tx `share-18f65a0d9c1133e3-eb72b566af4c226a-0000000000000002` transitioned to `status='rolled_back'`, **restored distinct inode `2230031 != 2230032` with identical SHA-256 bytes**, banner `mode=backup_inode_swap. restored original inode atomically from backup hard link`! *(Note minor cosmetic items `QA-090` and post-rollback label below.)* |
| **8. `Escape` Key Dialog Dismiss** | `qa-r4-ops-rb-dialog-esc.png`, `qa-r4-ops-rb-after-esc.png` | **`PASS`** | `Escape` closed `Confirm Rollback` dialog cleanly with focus returning to `Rollback...`; hard-link & WAL remained **unchanged**. |
| **9. Clean Exit (`WM_DELETE_WINDOW`)** | — | **`PASS`** | `XSendEvent(WM_DELETE_WINDOW)` exited **`rc=0` in `33 ms`**, **`0` stdout**, **`0` stderr**, zero stray processes. |

### 36.3 Finding-by-Finding Status (`QA-069`–`QA-090`)

| ID | Priority | Status | Evidence |
|---|---|---|---|
| **`QA-069`–`QA-084`, `QA-086`–`QA-089`** | CRIT–LOW | **`CLOSED`** | Verified in Rounds 1–3 (§33–§35) and non-regressed in Round 4 (`87/87`, `3/3` VM, `19/19` `phase0`, live X11 end-to-end suite). |
| **`QA-085`** | MEDIUM | **`BLOCKED (AWAITING WINDOWS CI)`** | `ui.desktop` `.Git` pin `e6c42ddbd582` intact (`ci.yml` untouched). Live `windows-latest` CI pending HTTP `403` push resolution. |
| **`QA-090`** | LOW | **`OPEN` (NEW — Visual Polish, Non-Blocking)** | **`ui.kit.dialog` partial scrim on `Confirm Rollback` (`qa-r4-ops-rb-dialog.png`):** When the confirmation modal opens (`desktop/src/views.blood:645`, placed inside `v.col("root", ...)`), the dark modal backdrop covers only the bottom ~45% of the `1140x760` window (`y ≈ 446..760`), leaving the header, tabs, `INFO` banner, and `Safe Share` card undimmed above a sharp horizontal seam across `"Source path"`. Functionally, `Cancel`, `Escape`, and `Confirm Rollback` all work cleanly. **Fix (optional `v0.4.x` / upstream `ui.kit`):** Render modal overlay at full viewport bounds (`v.stack` / root overlay). |

- **Additional tiny non-blocking cosmetic note (`v0.4.x`):** In `qa-r4-ops-rollback.png`, after rollback completes and deletes the backup hard link, `views.blood:535` checks `if tx.backup_removed { "canonical_copy (verified)" }`, so a `backup_inode_swap` transaction switches its displayed list label to `(canonical_copy (verified))` even though the banner correctly reports `mode=backup_inode_swap`.

### 36.4 Per-Platform GUI Coverage Matrix & Cleanup

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`) | **`BUILD PASS`** (`3,528,408` B) | **`LAUNCH PASS`** (`rc=0`, `33 ms`, `0` stderr) | **`INTERACTIVE TEST PASS`** | Full live X11 typing, `Ctrl+R`, `Escape`, `Apply Share`, `Rollback` Cancel/Confirm round-trip verified! |
| **Linux `x86_64`/`arm64`** (native desktop GPU / Wayland / `/usr/local`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External desktop run pending |
| **macOS `arm64`** (Xcode CLT `16.3+`) | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | External macOS desktop run pending |
| **Windows `x86_64`** (`ui.desktop` `.Git` @ `e6c42ddbd582`) | **`BLOCKED`** *(awaiting push + CI)* | `NOT TESTED` | `NOT TESTED` | `QA-085` pending HTTP `403` push resolution + live `windows-latest` CI |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

- **Untested:** Live `windows-latest` CI/build, macOS `arm64` native GUI/folder picker, native Linux GPU/Wayland/WM chrome, live X11 `Apply Move` click (covered headlessly in `TempDir` / `SimFs` tests), IME/screen-reader/a11y, CJK glyph rendering (VM lacks CJK font; UTF-8 path preservation verified in `index.json` and `middle_truncate_path` tests).
- **Cleanup verified:** `clot-review` spotless at `0690aa115c26185f5b1a9d1c9cc43944f8da3353` (`target/` deleted, `git status --short --ignored` empty), temp fixture `/tmp/clot-qa-r4-xaaqie7k` deleted, zero stray `clot`/`clot-desktop` processes.

---

## 37. `v0.4.0` Round 5 Final Verification (`27250cc` / `641ce42`, 2026-12-31)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Code Candidate Reviewed (frozen):** `27250cc978938a368bfb54efb5714284f045fbb5` (parent `8c51b41ed5655f02746fadb836a1bc0101c8ff82`; `4` files `+378/-82`)
- **Docs/Coordination SHA (review HEAD):** `641ce429368da0b38bc27f719bd43c0471564096` (`5` files `+94/-109`)
- **Protected Files Check (`8c51b41..641ce42`):** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml` — **`0` diff lines**
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (spotless after cleanup)
- **Independent QA Test Script:** `qa/x11_interactive_r5.py` (adapted from `qa/x11_interactive_r4.py`: `qa-r5-*` outputs, pre-typing Settings Dark + Light captures, widened Settings & modal vertical bounds, explicit `QA-090` header/top/bottom scrim luminance verification)
- **Verdict:** **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`): `PASS`** (**`BUILD PASS`**, **`LAUNCH PASS`**, **`INTERACTIVE TEST PASS`**) | **Overall `v0.4.0`: `BLOCKED`** *(solely awaiting push + `windows-latest` CI re-run for `QA-084` (`desktop_tests.blood:736,744`) + live macOS screenshot confirming traffic-light chrome + external platform matrix)*

### 37.1 Independent Audit of GitHub Actions Run `52978958793` (`8c51b41ed5655f02746fadb836a1bc0101c8ff82`)

Independently inspected via `gh run view 52978958793 -R LegioN2004/Clot`:
- **Linux `x86_64` (`164033111550`):** `success` — root `87/87`, VM `3/3`, `phase0` `19/19`, built `clot` `0.3.2` + `clot-desktop` `0.4.0` (headless no-display exit `rc=2`, not a GUI launch).
- **Linux `arm64` (`164033111657`):** `success` — root `87/87`, VM `3/3`, `phase0` `19/19`, built `clot` `0.3.2` *(did not build `clot-desktop`)*.
- **macOS `arm64` (`164033111662`):** `success` — root `87/87`, VM `3/3`, `phase0` `19/19`, built `clot` `0.3.2` *(did not build `clot-desktop`)*.
- **Windows `x86_64` (`164033111263`):** `failure` — VM `3/3` passed, bench `1/1` passed, root **`listed=0 picked=87 executed=87 passed=60 failed=27 skipped=0 refused=0`** (`phase0` skipped after root step threw). Exact set comparison confirmed **`26/26`** `$rootAllow` entries failed with `std.sys.IoError (tag 1)` (`0` stale allowlist entries) + **`1`** non-allowlisted failure: `clot_desktop.tests.GUI QA-082..QA-084 regressions...` at `desktop/tests/desktop_tests.blood:736` (`assert bad_snap is .Err(_)` on `regular.gguf/child.gguf`; line `744` also uses `Fs.symlink`).

### 37.2 Fresh Gate Verification (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

| Gate | Command (`BLOOD_DB="$HOME/.cache/blood-qa"`) | Result | Exit |
|---|---|---|---|
| Type & effect check | `blood check` | `ok: check` | **`0`** |
| Lint (`clot`) | `blood lint clot` | `0` err/warn (`7` pre-existing advice) | **`0`** |
| Lint (`clot_desktop`) | `blood lint clot_desktop` | **`ok: 0 lint findings`** | **`0`** |
| Full test suite | `blood test --timeout 120` | **`88/88`** (`79` executed, `9` cached, `failed=0 skipped=0 refused=0`) | **`0`** |
| VM property tests | `blood test --engine vm -k "(VM)"` | **`3/3`** (`cases=8` each) | **`0`** |
| Phase 0 (`blood-qa-p0`) | `blood check && blood lint && blood test` | `0` lint, **`19/19`** (`16` executed, `3` cached) | **`0`** |
| Release CLI binary | `blood build clot.main --release --opt 3 -o target/clot` | `2,730,400` B, `ldd`: `libc.so.6` only, `--version` = `0.3.2` | **`0`** |
| Native Desktop GUI | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `3,548,888` B, `--version` = `0.4.0`, `--help` `rc=0`, no-display `rc=2` (`0` stdout, `2` stderr lines) | **`0`** |

### 37.3 Code Audit of Round 5 Fixes (`8c51b41..27250cc`)

1. **macOS Traffic Lights (`desktop/src/main.blood`, `desktop/src/views.blood`):** `WindowKind.Standard` enables `ui.app.Toolbar.Unified { sidebar_w: 0.0 }` strictly when `std.os.target() is .MacOs`; `draw_app_with_chrome(..., mac_chrome)` renders a flush `52pt` borderless header at `y=0` with `pad.left = 84.0`, `1pt` `header_sep`, and `body` padding `{ left: 14, top: 10, right: 14, bottom: 14 }`. `Scene` tests pass at `1140x760` and `800x540` with `app_title.x >= 80.0` and `header_sep.y >= 51.0`. Linux/Windows keep `mac_chrome == false` with zero regression. *(Live macOS screenshot still pending.)*
2. **Full-Window Dialog Scrim (`QA-090`, `desktop/src/views.blood`):** `v.stack("win_root", ui.Box.fill())` wraps both `root` and `ui.kit.dialog("rb_confirm_dialog", ...)`, expanding the modal backdrop to `0,0 1140x760`.
3. **Honest Post-Rollback Label (`desktop/src/state.blood`, `desktop/src/views.blood`):** `rollback_mode_label(tx)` returns `"restored"` when `tx.status == "rolled_back"` instead of mislabeling completed `backup_inode_swap` transactions as `"canonical_copy (verified)"`.
4. **Cross-Platform `QA-084` Test (`desktop/tests/desktop_tests.blood`):** Non-`NotFound` stat error propagation is exercised on **all OSes** via `clot.fs.FaultFs` (`op: .Stat, kind: .Denied`), and parent-dir identity mismatch invalidation is exercised on **all OSes** via synthetic `PreviewFingerprint { identity_only: true, identity: FileIdKey { dev: 1, inode_low: 999999, inode_high: 0 } }`. Real POSIX `regular.gguf/child.gguf` `ENOTDIR` and `std.sys.Fs.symlink` parent-dir retargeting remain strictly active under `if !(std.os.target() is .Windows)`. Zero allowlist broadening; zero skipped POSIX coverage.
5. **Windows Screenshot Polish (`desktop/src/state.blood`, `desktop/src/views.blood`):** `normalize_display_path` and `split_display_path_parts` normalize mixed separators and render directory + intact basename on separate lines (preventing mid-filename wraps at `800x540`); `primary_btn_kind(disabled)` switches disabled `Primary` buttons to `.Secondary`; tightened `Settings` and `Storage & Health` spacing fits all `11` doctor checks (`runtime_capabilities` included) and `Save Settings Atomically` cleanly inside `1140x760`.

### 37.4 Full Live `Xvfb :99` + Vulkan (`llvmpipe`) Interactive Suite (`qa/x11_interactive_r5.py`)

Executed against isolated `mktemp -d` fixtures (`/tmp/clot-qa-r5-fy9hde6h`, cleaned automatically). Initial run calibrated `settings_add_dir_field` / `add_btn_candidates` bounds to `y=265..340` after tightened Round 5 `Settings` padding caused `y_min=220` to catch the gap between `cfg_paths_card` and `cfg_dirs_card`; re-run **exited `rc=0`** (`PASS` across every step, zero app defects masked).

| Step | Screenshot(s) Visually Inspected (`view_file`) | Outcome | Verified Evidence |
|---|---|---|---|
| **1. Fresh Launch** | `qa-r5-fresh.png` (`1140x760`, `889` colors) | **`PASS`** | Zero red `ERROR` banner; `INFO  No index yet — add a model folder in Settings and click Scan.` |
| **2. Settings Dark + Light + Live Typing** | `qa-r5-settings.png` (`878`), `qa-r5-settings-light.png` (`1,008`), `qa-r5-settings-typed.png` (`922`), `qa-r5-settings-after.png` (`878`) | **`PASS`** | **`Save Settings Atomically` unclipped** with generous bottom margin in **both** Dark and Light themes! Disabled `Add Folder` renders as `.Secondary` (clean grey in Dark; legible though soft contrast in Light). Live `xdotool type` entered `/tmp/clot-qa-r5-fy9hde6h/typed models dir` (with spaces); `Add Folder` wrote `config.json` on disk. |
| **3. `Ctrl+R` + `Scan`** | — | **`PASS`** | `index.json` populated (`entries=7`, `diagnostics=1` `malformed_gguf`, incl. `日本語 dir`). |
| **4. Models Dark + Search Filter/Clear** | `qa-r5-models.png` (`1,185`), `qa-r5-search.png` (`1,116`), `qa-r5-search-cleared.png` (`1,223`) | **`PASS`** | Separate `dir_part` + intact `base_name` rows; `"qwen2"` search diff `0.1052`, `ctrl+a`+`BackSpace` restore diff **`0.0000`**. |
| **5. Light Theme + Narrow `800x540`** | `qa-r5-light.png` (`1,335`), `qa-r5-narrow.png` (`800x540`, `1,178`) | **`PASS`** | `dark_lum=25.7` -> `light_lum=243.5`. At `800x540`, `qwen2-7b-00001-of-00002.gguf` and `alpha duplicate.gguf` sit on **one intact line with zero mid-filename wrap** and clean margins. |
| **6. `Storage & Health`** | `qa-r5-storage.png` (`1140x760`, `878`) | **`PASS`** | **Zero scrolling required:** all **`11` doctor checks** including **`runtime_capabilities`** AND the full `[warn:malformed_gguf]` `Scan Diagnostics (1)` card fit unclipped inside `1140x760`. |
| **7. `Share / Move` + `QA-090` Full-Window Scrim + `Rollback` Label** | `qa-r5-ops-before.png`, `qa-r5-ops-preview.png`, `qa-r5-ops-applied.png`, **`qa-r5-ops-rb-dialog.png`** (`1,254`), `qa-r5-ops-rb-after-esc.png`, **`qa-r5-ops-rollback.png`** (`875`) | **`PASS`** | `Preview Share` zero mutation; `Apply Share` real hard-link (`inode=2228823 nlink=3`, `2` committed WALs); **`QA-090` full-window scrim verified visually & programmatically:** `header 27.8->15.6 (diff=1.000)`, `top 26.3->14.6 (diff=1.000)`, `bottom 29.4->16.8 (diff=1.000)`; `Cancel` & `Escape` dismiss cleanly with WAL/hard-link unchanged; `Confirm Rollback` restored distinct inode `2228822 != 2228823` (SHA-256 verified) and displays **`(restored)`** (no false `canonical_copy (verified)`!). |
| **9. Clean Exit (`WM_DELETE_WINDOW`)** | — | **`PASS`** | Exited **`rc=0` in `33 ms`**, **`0` stdout**, **`0` stderr**, zero stray processes. |

### 37.5 Finding-by-Finding Status (`QA-069`–`QA-090`)

| ID | Priority | Status | Evidence |
|---|---|---|---|
| **`QA-069`–`QA-083`, `QA-086`–`QA-089`** | CRIT–LOW | **`CLOSED`** | Verified in §33–§36; non-regressed in Round 5 (`88/88`, `3/3` VM, `19/19` `phase0`, live X11 suite). |
| **`QA-084`** | LOW | **`CODE VERIFIED / AWAITING WINDOWS CI RE-RUN`** | Cross-platform `FaultFs` (`Stat`, `Denied`) + synthetic `identity_only: true` parent check pass on Linux while POSIX `ENOTDIR` + `Fs.symlink` remain active; awaiting push + `windows-latest` CI re-run on `27250cc+`. |
| **`QA-085`** | MEDIUM | **`VERIFIED PASS / CLOSED`** | Independently confirmed in `windows-latest` CI run `52978958793` (`0` refused tests, `60/87` with zero `ui.desktop` build errors); Builder/user native Windows Clang `23.1.7` report confirms `clot-desktop.exe` (`3,657,216` B) `BUILD PASS` + `LAUNCH PASS`. |
| **`QA-090`** | LOW | **`CLOSED`** | `v.stack("win_root", ...)` full-window scrim verified both visually (`qa-r5-ops-rb-dialog.png`) and programmatically (`diff=1.000` across header, top, and bottom bands). |
| Post-rollback label (`rollback_mode_label`) | LOW (Note) | **`CLOSED`** | Displays **`(restored)`** in `qa-r5-ops-rollback.png` after `backup_inode_swap` rollback completes. |
| macOS traffic-light chrome | Polish | **`CODE & SCENE VERIFIED / PENDING LIVE macOS SCREENSHOT`** | `Toolbar.Unified { sidebar_w: 0.0 }` + `draw_app_with_chrome(..., true)` verified in `Scene` tests (`app_title.x >= 80.0`, `header_sep.y >= 51.0`). |

- **Minor Non-Blocking Observations (`v0.4.x` Backlog):**
  1. Light-theme disabled `Add Folder` button (`.Secondary`) is much cleaner than Round 4 dimmed pink-on-crimson, though text contrast remains fairly soft.
  2. `Confirm Rollback` dialog wraps the long `tx_id` mid-hex zeros due to `ui.kit.dialog` inner width.
  3. Cross-platform `QA-084 (b)` synthetic snapshot uses `dev: 1, inode_low: 999999` (negligible collision risk with a real temp dir).
  4. **Real native macOS Sequoia `15.8.3` (Apple M4 10-core) note** (from Builder/user docs): `clot-desktop` logged `LAUNCH PASS` + AX E2E `PASS` on Metal 3; local test run reported `85/87` with `937.3% CPU` spin in 2 concurrent `PoolTasks` tests (whereas `macos-15` CI `52978958793` passed `87/87`). Repro if investigating upstream: `BLOOD_THREADS=1 blood test --timeout 120` + `sample <pid> 2`.

### 37.6 Per-Platform GUI Coverage Matrix & Cleanup

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** (this VM, `Xvfb :99` + `llvmpipe`, `wgpu-native v29.0.1.1`) | **`BUILD PASS`** (`3,548,888` B) | **`LAUNCH PASS`** (`rc=0`, `33 ms`, `0` stderr) | **`INTERACTIVE TEST PASS`** | Full live X11 suite `qa/x11_interactive_r5.py` `rc=0`! |
| **Linux `x86_64`/`arm64`** (CI `52978958793` headless) | `x86_64`: `BUILD PASS` (`clot-desktop` `rc=2` headless); `arm64`: `clot` only | `NOT TESTED` (native GPU/Wayland) | `NOT TESTED` | External native desktop Linux run pending |
| **Windows `x86_64`** (CI `52978958793` + user report) | **`BUILD PASS`** (`QA-085` verified; `QA-084` fix awaiting CI re-run) | Reported `LAUNCH PASS` (user native Clang 23.1.7; not directly run by QA) | `NOT TESTED` by QA | Re-run `windows-latest` CI after pushing `27250cc+` to clear `QA-084` |
| **macOS `arm64`** (CI `52978958793` + user M4 report) | CI `clot` `0.3.2` only (`87/87`); native M4 GUI reported `BUILD PASS` | Reported `LAUNCH PASS` (user M4 Metal 3; not directly run by QA) | `NOT TESTED` by QA | Live macOS screenshot pending for Round 5 unified toolbar traffic lights; M4 `85/87` spin noted |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

- **Cleanup verified:** `clot-review` spotless at `641ce429368da0b38bc27f719bd43c0471564096` (`target/` deleted, `git status --short --ignored` empty), temp fixture `/tmp/clot-qa-r5-fy9hde6h` deleted, zero stray `clot`/`clot-desktop` processes.

---

## 38. Final Pre-PR Independent Review (`cce5bffb936430863e7a9d09cccbf133166836f3`) — **CI 4/4 GREEN | `QA-084` CLOSED | `DO NOT MERGE YET` (2 Native macOS Blockers)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Frozen Candidate Reviewed:** `feature/desktop-gui` @ `cce5bffb936430863e7a9d09cccbf133166836f3` (detached HEAD in `/home/antigravity/LegioN2004/clot-review`, clean before & after)
- **Prior Code Candidate:** `27250cc978938a368bfb54efb5714284f045fbb5` (docs checkpoint `641ce429368da0b38bc27f719bd43c0471564096`, `43f99a3aab060aa0cd5780aacbbc18fd2b41fbdf`)
- **QA Branch:** `agent/qa` (prior HEAD `6254d4e3488e8f0ff70de09bab877e01b19cf6be`)
- **Overall Pre-PR Verdict:** **`DO NOT MERGE YET (RECOMMEND DRAFT PR / BLOCKED ON 2 NATIVE macOS CHECKS)`**

### 38.1 Delta Audit (`27250cc..cce5bff` and `641ce42..cce5bff`) & `content_root_key()` Verdict

- **Zero production edits** between `27250cc` and `cce5bff`: `git diff --stat 27250cc..cce5bff` shows only `desktop/tests/desktop_tests.blood` (`+14/-6`) and docs (`docs/BLOOD-RESEARCH.md`, `docs/HANDOFF.md`, `docs/PROGRESS.md`, `docs/coordination/BUILDER-STATE.md`, `docs/coordination/SESSION-HANDOFF.md`). Between `641ce42` and `cce5bff`, only `desktop/tests/desktop_tests.blood` and the two coordination markdown files changed.
- **`content_root_key()` (`desktop/tests/desktop_tests.blood:66-72`) — `PASS` (Strict, NOT Weakened):**
  - Matches `draw_app_with_chrome` (`desktop/src/views.blood:663-687`) exactly:
    - `std.os.target() is .MacOs` (`mac_chrome = true`): `ui.key("win_root").child("root").child("body")`
    - All other targets (`mac_chrome = false`): `ui.key("win_root").child("root")`
  - All 6 updated assertions use `content_root_key()` strictly:
    1. `ops_scroll/share_card/sh_pw_0` (line 681)
    2. `ops_scroll/move_card/mv_pw_0` (line 682)
    3. `ops_scroll/rb_card/rb_err_row` (line 683)
    4. `storage_tab/storage_scroll/scan_diags_card/sdd_0` (line 864)
    5. `storage_tab/storage_scroll/doc_card/dc_10` (line 1052)
    6. `settings_scroll/cfg_overrides_card/btn_save_cfg` (line 1067)
  - All remaining `.child("root")` / `win_root` lookups are verified **correctly placed**:
    - Line 145: `win_root/root/header/btn_theme` (`header` is a direct child of `root` on both platforms)
    - Line 937: `win_root/root/header/app_title` (direct child of `root` on both platforms)
    - Line 940: `win_root/root/header_sep` (direct child of `root` on macOS)
    - Line 959: `win_root/rb_confirm_dialog` (direct child of `win_root` for full-window scrim on both platforms)
- **Local Verification in `clot-review` (`BLOOD_DB="$HOME/.cache/blood-qa"`, unmasked exit codes):**
  - `blood check` -> `rc=0` (`ok: check`)
  - `blood lint clot_desktop` -> `rc=0` (`ok: 0 lint findings`)
  - `blood test --timeout 120 -k "clot_desktop"` -> `rc=0` (`ok listed=0 picked=9 executed=9 passed=9 failed=0 skipped=0 refused=0`; note: test verdict cache disabled for desktop)
  - `clot-review` confirmed spotless afterward (`no target/`, empty `git status --short --ignored`).

### 38.2 Independent Audit of GitHub Actions CI Run `53087395841`

- **Run:** `https://github.com/LegioN2004/Clot/actions/runs/53087395841`
- **Trigger / Head:** `push` on `feature/desktop-gui` @ `cce5bffb936430863e7a9d09cccbf133166836f3` (`completed` / **`success`**)
- **Newer runs check:** Confirmed via `gh run list -R LegioN2004/Clot --branch feature/desktop-gui` — `53087395841` is the latest run (prior runs: `52984396339` @ `43f99a3` fail, `52978958793` @ `8c51b41` fail, `52898187012` @ `9b972f0` fail).

| Job ID | Runner | Duration | Conclusion | Verified Summary |
|---|---|---|---|---|
| `164390843027` | Linux `x86_64` (`ubuntu-24.04`) | `1m 29s` | **`success`** | `blood lint clot_desktop` clean; **`88/88`** root tests, `3/3` VM, `19/19` `phase0`; built `clot-desktop` `0.4.0` (headless `DISPLAY="" WAYLAND_DISPLAY=""` exited **`rc=2`** without window host — **NOT** a live GUI launch!) |
| `164390843084` | Linux `arm64` (`ubuntu-24.04-arm`) | `1m 37s` | **`success`** | `blood lint clot_desktop` clean; **`88/88`** root tests, `3/3` VM, `19/19` `phase0`; **skips `clot-desktop` build** (`.github/workflows/ci.yml:146` checks `linux-x86_64`) |
| `164390843270` | macOS `arm64` (`macos-15 APFS`) | `2m 17s` | **`success`** | `blood lint clot_desktop` clean; **`88/88`** root tests, `3/3` VM, `19/19` `phase0`; built `clot` `0.3.2` only; **skips `clot-desktop` build** |
| `164390842910` | Windows `x86_64` (`windows-latest`) | `2m 11s` | **`success`** | `blood lint clot_desktop` clean; VM `3/3`, non-symlink regression `1/1`; built `target/clot.exe` (`0.3.2`), `QA-050` (`available_bytes=235741790208`), `Windows CLI smoke battery passed`; root **`62/88`** (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, `0` unexpected, `0` refused); `phase0` **`17/19`** (`2/2` exact symlink `std.sys.IoError (tag 1)`: `T6 and T7` & `T9`). **Skips `clot-desktop.exe` build.** |

- **Windows failure line audit:** Counted exactly `28` `fail cases=` lines across `164390842910` (`26` root + `2` `phase0`), every single one returning `std.sys.IoError (tag 1)` on Win32 symlink tests — **0 unexpected failures, 0 refused tests**.
- **Explicit CI coverage limitations:**
  1. Run `53087395841` does **not** build or launch `clot-desktop` on Linux `arm64`, macOS `arm64`, or Windows `x86_64` (`ci.yml:146` restricts GUI build/smoke strictly to `linux-x86_64`).
  2. Linux `x86_64` CI only runs `clot-desktop` headlessly without `wgpu-native` (`rc=2` graceful exit — **not** a `LAUNCH PASS`!). Interactive Linux `x86_64` GUI evidence comes from QA's Round 5 `Xvfb :99` + `llvmpipe` run (`qa/x11_interactive_r5.py` against `27250cc`, Section 37).

### 38.3 Finding Reconciliation (`QA-069`–`QA-090`) & Unresolved Native Blockers

- **`QA-084` (LOW):** **`CLOSED`** — independently verified by `windows-latest` CI run `53087395841` (`62/88`, `26/26` exact `$rootAllow` symlink `ENOSYS`, `0` non-allowlisted failures, `phase0` `17/19` with `2/2` exact symlink `ENOSYS`).
- **`QA-069`–`QA-083`, `QA-085`–`QA-090`:** **`CLOSED`** (zero open Critical, High, Medium, or automated-test Low defects; `QA-090` full-window scrim closed in Round 5 §37).
- **Two Remaining Merge / Release Blockers (NOT Dismissed):**
  1. **Live macOS `arm64` visual evidence missing for `27250cc`/`cce5bff`:** No screenshot/artifact confirms the new `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header clears the macOS traffic lights at normal (`1140x760`) and minimum (`780x520` / `800x540`) window sizes. Prior `image.png` was captured against older `8c51b41`.
  2. **Apple M4 `10`-core `PoolTasks` concurrency stall unresolved:** Earlier native M4 runs at `9b972f0` and `8c51b41` stalled at `831.7%–937.3% CPU` (`85/87`, cited as `desktop_tests.blood:207, 318`). Even though `macos-15` CI `53087395841` passed `88/88`, **do not dismiss this as harmless** — it remains an unresolved native M4 concurrency blocker/investigation requiring `BLOOD_THREADS=1` + `sample <pid> 2` on real M4 hardware to determine whether normal scanning, cancellation, or shutdown can stall.

### 38.4 Concise Concurrency Code Audit (`src/hash.blood`, `desktop/src/{main,worker}.blood`, `desktop/tests/desktop_tests.blood`)

- **No lock-ordering deadlock or un-released mutex found in Clot code:**
  - `src/hash.blood:292-324`: `cursor` mutex is held solely to read/increment a `u64` index; all file I/O and hashing run outside the lock, and `defer std.sync.Shared.release_mutex(move c)` executes on every worker exit. Workers are joined sequentially via `std.Vec.drain_with(move tasks) { move t => collected.push(t.join_ok()) }` before outer `cursor` release.
  - `desktop/src/main.blood:258-405` & `desktop/src/worker.blood:218-223`: `slot` mutex is held only for short field swaps/reads (`pending_req`, `pending_env`, `pending`, `active`, `cancel_requested`); `execute_job_with_slot` runs outside `slot.with_mutex` and only borrows `slot`.
  - `desktop/tests/desktop_tests.blood:304-326`: Line 318 calls `run_job_sync(req, false)` inside `fork { ... }`; `run_job_sync` (`:79-91`) creates a *separate* inner `WorkerSlot` mutex, so there is no mutex aliasing/self-deadlock with the outer `slot`. *(Note: line 207 in `9b972f0`/`8c51b41`/`cce5bff` is inside the pure `GUI state guards` test — `state.job_status = .Running` — immediately preceding the `PoolTasks` test at `:219`.)*
- **Key architectural hypothesis for M4 spin (upstream / scheduler-level):**
  - `desktop/src/main.blood:268,366` spawns background work via `PoolTasks` `fork { ... }`, and `execute_job_with_slot` invokes `run_scan` / `run_duplicates` / `run_share` -> `clot.hash.hash_candidates_parallel` (`src/hash.blood:293-323`), which creates **nested `scope { fork { ... } }` inside a `PoolTasks` worker**. Additionally, `desktop/tests/desktop_tests.blood` enters `provide { ..., std.tasks.PoolTasks, ... }` sequentially in 5+ tests (`:220, 331, 411, 570, 722`). Under pre-alpha Blood `0.0.25`, nested `scope { fork }` or repeated `PoolTasks` pool teardown on a 10-core Apple M4 is a plausible spin trigger that **requires real M4 `sample <pid> 2` + `BLOOD_THREADS=1` evidence** to confirm or rule out.

### 38.5 Per-Platform Status & Merge Recommendation

| Platform | BUILD | LAUNCH | INTERACTIVE TEST | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** | **`BUILD PASS`** (`27250cc` + `cce5bff` tests `9/9`) | **`LAUNCH PASS`** (`27250cc`, `Xvfb :99` + `llvmpipe`) | **`INTERACTIVE TEST PASS`** (`qa/x11_interactive_r5.py`, §37) | CI `53087395841`: `88/88`, headless `clot-desktop` `rc=2` |
| **Linux `arm64`** | `clot` only (CI `53087395841`: `88/88`) | `NOT TESTED` | `NOT TESTED` | CI skips `clot-desktop` build |
| **Windows `x86_64`** | **`BUILD PASS`** (`QA-085` closed; `QA-084` closed via CI `53087395841` `62/88` / `26` symlink `ENOSYS`) | Reported `LAUNCH PASS` (user Clang 23.1.7; not run by QA) | `NOT TESTED` by QA | CI skips `clot-desktop.exe` build |
| **macOS `arm64`** | CI `clot` only (`88/88`); native M4 GUI reported `BUILD PASS` | Reported `LAUNCH PASS` on older `8c51b41` (not verified on `27250cc`/`cce5bff`) | `NOT TESTED` by QA | **2 BLOCKERS:** missing Round 5 screenshot + unresolved M4 `PoolTasks` spin |
| **macOS `x86_64`** | `NOT TESTED` | `NOT TESTED` | `NOT TESTED` | No `macos-x86_64` Blood `0.0.25` tarball |

- **Merge Recommendation:** **`DO NOT MERGE YET (RECOMMEND DRAFT PR / BLOCKED ON 2 NATIVE macOS CHECKS)`**. All automated gates and Linux `x86_64` interactive QA pass, CI run `53087395841` is **4/4 green**, and zero automated-test defects remain open — **but** both native macOS verification gates remain unsatisfied.

---

## 39. Round 6 Independent QA Review (`fde4b48` Code/Tests & `2c99959` Docs) — **`PASS` | `QA-091` `CLOSED` | CI `4/4` GREEN | READY TO MERGE DRAFT PR #5**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Frozen Candidate Reviewed:**
  - Code/Tests SHA: `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent: `f5401f3d170e579be8307cab6c4528fe52261461`)
  - Docs HEAD SHA: `2c9995916ef9c8996cf196df68abfb086c53b486` (`git diff fde4b48..2c99959 -- '*.blood' '*.lock' '*.yml' '*.yaml'` = **empty**; docs-only delta across 5 markdown files)
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `2c9995916ef9c8996cf196df68abfb086c53b486`, spotless after `target/` cleanup)
- **QA Branch:** `agent/qa` (prior HEAD `4760884`)
- **Independent QA Script:** `qa/x11_interactive_r6.py` (reuses `qa/x11_interactive_r5.py` helpers)
- **CI Runs Audited (`2c9995916ef9c8996cf196df68abfb086c53b486`):**
  - Push: [`53133852302`](https://github.com/LegioN2004/Clot/actions/runs/53133852302) — **`success` `4/4`**
  - Pull Request (#5): [`53133857545`](https://github.com/LegioN2004/Clot/actions/runs/53133857545) — **`success` `4/4`**
- **Overall Verdict:** **`PASS` — Ready to merge Draft PR #5** (with honest untested-platform caveats documented below; no release tag created by QA).

### 39.1 Exact Diff Audit (`f5401f3..2c99959`)

1. **`QA-091` (`desktop/tests/desktop_tests.blood`) — `CLOSED` (`PASS`):**
   - All `5` pre-existing `std.sys.Host` test blocks (`:220`, `:334`, `:417`, `:579`, `:734`) wrap their bodies in `provide { std.sys.Env.Empty }` **after** `std.r#test.TempDir.with_prefix(...)` so `TEMP`/`TMP` work on Windows and POSIX while blocking all host env vars (`HOME`, `OLLAMA_MODELS`, `LMSTUDIO_MODELS_DIR`, `HF_HOME`, `HUGGINGFACE_HUB_CACHE`, `LLAMA_CACHE`, `XDG_*`).
   - New Round 6 test (`:1088`) creates synthetic sentinel `HOME` stores and asserts they are ignored under both `Env.Empty` and isolated `Env.Test`.
   - Independent multi-line brace-scoped static audit across **all** files in `tests/*.blood` and `desktop/tests/*.blood`: **zero** unisolated `std.sys.Host` calls to `resolve_roots`, `discover_models`, `run_scan`, `run_verify`, `run_doctor`, `run_storage`, `run_config_*`, `resolve_*_path`, `resolve_rollback_dir`, `run_share`, `run_move`, `run_rollback`, `run_job_sync`, `execute_job`, `Env.var`, or `std.os.env`.
   - `desktop_tests.blood` root-cause confirmation: accurately resolves the apparent Apple M4 `PoolTasks` spin (`blood$std.hash.g8` was hashing real user `~/.ollama`/`~/.lmstudio`/`~/.cache/huggingface/hub` stores).
2. **Stale Preview Banner Clearing (`desktop/src/state.blood:612-626`) — `PASS`:**
   - `clear_share_preview_state` and `clear_move_preview_state` unconditionally set `share_preview`/`move_preview = .None` and replace `s.notice` **only** when `had_preview && s.notice.starts_with("Share dry-run preview ready")` / `("Move dry-run preview ready")`. Unrelated errors, warnings, and notices (e.g., `"Scan complete..."`) are preserved untouched.
3. **Duplicates Hard-Link Role Badge (`desktop/src/state.blood:488-503`, `desktop/src/views.blood:362-364`) — `PASS`:**
   - `duplicate_member_role` compares `FileIdentity.key()` (`Option<FileIdKey>`), which returns `.None` when `inode_low == 0 && inode_high == 0` (`src/model.blood:137-146`), so zeroed inodes never falsely label `[hard-linked]`. Strictly display-only; `src/dedup.blood` and savings math are untouched.
4. **Non-Models Tab Path Separators (`desktop/src/state.blood:475-484`, `desktop/src/views.blood`) — `PASS`:**
   - `normalize_display_path` applied across `Duplicates` (`g.entries[pi].path`, `h.paths[pi]`), `Storage & Health` (`d.path`, `format_scan_diagnostic(sd)` via `format_scan_diagnostic_for`), `Share / Move` (`duplicate_path`, `canonical_path`, `source_path`, `dest_path`), and `Rollback` (`tx.duplicate_path`).
5. **Docs Audit (`HANDOFF.md`, `PROGRESS.md`, `ROADMAP.md`, `BUILDER-STATE.md`, `SESSION-HANDOFF.md`) — `PASS` (1 tiny stale-link nit):**
   - Accurately records the disproved M4 `PoolTasks` spin, native macOS Sequoia `15.8.3` (M4) and Windows `x86_64` (NTFS) `f5401f3` evidence, macOS `1512x944` initial-size/resize quirk (upstream `ui.desktop`), and honest Linux GUI scope (virtualized `Xvfb :99` + `llvmpipe` only; bare-metal GPU/Wayland Linux `x86_64` and live Linux `arm64` GUI honestly marked `NOT TESTED`).
   - *Tiny non-blocking doc nit:* `BUILDER-STATE.md` / `SESSION-HANDOFF.md` cite latest prior QA SHA `6254d4e` (§37) rather than `4760884` (§38).

### 39.2 Local Candidate Verification (`clot-review`, `BLOOD_DB="$HOME/.cache/blood-qa"`, Unmasked Exit Codes)

| Gate | Command | Exit Code | Result |
|---|---|---|---|
| Type & Effect Check | `blood check` | **`0`** | `ok: check` |
| Core Lint | `blood lint clot` | **`0`** | `0` err/warn (`7` pre-existing advice) |
| Desktop Lint | `blood lint clot_desktop` | **`0`** | `ok: 0 lint findings` |
| Full Workspace Tests | `blood test --timeout 120` | **`0`** | `picked=89 executed=80 passed=89 failed=0 skipped=0 refused=0 cached=9` |
| VM Property Tests | `blood test --engine vm -k "(VM)"` | **`0`** | `picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| Independent Sentinel-`HOME` Test | Populated `mktemp -d` (`.ollama/models/blobs/sha256-1111...`, `.lmstudio/models/s.gguf`, `.cache/huggingface/hub/models--test/s.gguf`, `.cache/llama.cpp/s.gguf`), `HOME` & all engine env vars pointed at sentinel (`XDG_CACHE_HOME` at real Blood cache), `blood test --timeout 120 -k "clot_desktop"` | **`0`** | `picked=10 executed=10 passed=10 failed=0 skipped=0 refused=0`, **`SENTINEL_ATIME_DIFF=0`** |
| GUI Build | `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | **`0`** | `3,536,600` bytes (`0.4.0`) |
| Headless No-Display Exit | `DISPLAY="" WAYLAND_DISPLAY="" timeout 10 ./target/clot-desktop` | **`2`** | `0` stdout bytes, `2` clean stderr lines *(graceful exit — NOT a `LAUNCH PASS`)* |
| Round 6 Live X11 (`Xvfb :99` + `llvmpipe`) | `python3 qa/x11_interactive_r6.py --binary target/clot-desktop --out-dir .../qa-r6-shots --display :99` | **`0`** | **`INTERACTIVE TEST PASS`** (details below) |

### 39.3 Live `Xvfb :99` + `llvmpipe` Interactive Evidence (`qa/x11_interactive_r6.py`)

Screenshots captured and visually inspected:
- **`qa-r6-duplicates.png`:** Verified `[canonical (proposed)] .../alpha duplicate.gguf`, `[duplicate copy] .../alpha hardlink.gguf`, **`[hard-linked] .../alpha model.gguf`**, `save up to 4.09 KiB` (math untouched), `HARD-LINKED 2 paths sharing 1 inode · 0 reclaimable bytes`, and normalized POSIX `/` separators.
- **`qa-r6-move-preview.png`:** Verified `INFO Move dry-run preview ready. Review source/destination and warnings, then click Apply Move.`, enabled crimson **`Apply Move`**, `Clear Preview`, `Dry-run: 1 file(s), mode=dry_run_cross_fs, total=4.09 KiB. Warnings: 0.`, and POSIX separators. *(Bonus safety check during script calibration: attempting `Preview Move` on hard-linked `alpha model.gguf` refused cleanly with `source is hard-linked (nlink > 1) and moving across devices requires --break-hardlink`.)*
- **`qa-r6-move-invalidated.png`:** Editing Destination (`"2"`) cleared the preview, replaced the stale ready banner with **`INFO Move inputs changed — dry-run preview cleared. Run Preview Move again.`** (`banner_diff=0.0545`), disabled **`Apply Move`**, and hid `Clear Preview`.
- **`qa-r6-rb-dialog.png`:** **`QA-090` full-window scrim** uniformly darkens header (`27.8 -> 15.6`), top (`26.3 -> 14.6`), and bottom (`29.4 -> 16.8`) bands.
- **`qa-r6-rb-restored.png`:** `rolled_back` badge + **`(restored)`** label (`share-18f6a2f2a9a24156-e80195f56049ddc3-0000000000000002 (restored)`), distinct restored inode, SHA-256 verified.
- **`WM_DELETE_WINDOW` exit:** Clean **`rc=0` in `32 ms`**, `0` stdout, `0` stderr, zero stray processes.

*(Minor non-blocking UX note: core `Move` hard-link refusal error text still mentions CLI flag `--break-hardlink`, matching `QA-088`'s style; acceptable as `v0.4.x` polish.)*

### 39.4 Independent Audit of GitHub Actions CI Runs `53133852302` (push) & `53133857545` (PR #5)

Both runs executed on `2c9995916ef9c8996cf196df68abfb086c53b486` and completed **`4/4` `success`**. Exact job details from push run `53133852302`:

| Job ID | Runner | Duration | Conclusion | Verified Summary |
|---|---|---|---|---|
| `164536178557` | Linux `x86_64` (`ubuntu-24.04`) | `2m 4s` | **`success`** | `89/89` root, `3/3` VM, `19/19` `phase0`, `0` lint findings; built `clot` & `clot-desktop` `0.4.0` (headless `rc=2`) |
| `164536178201` | Linux `arm64` (`ubuntu-24.04-arm`) | `1m 17s` | **`success`** | `89/89` root, `3/3` VM, `19/19` `phase0`, `0` lint findings (`clot-desktop` skipped) |
| `164536178680` | macOS `arm64` (`macos-15 APFS`) | `2m 16s` | **`success`** | `89/89` root, `3/3` VM, `19/19` `phase0`, `0` lint findings (`clot-desktop` skipped) |
| `164536178451` | Windows `x86_64` (`windows-latest`) | `3m 24s` | **`success`** | `blood lint clot_desktop` `0` findings; VM `3/3`, reg `1/1`, `QA-050` (`available_bytes=157510602752`), `Windows CLI smoke battery passed`; root **`63/89`** (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, **`0` `clot_desktop`/`QA-091` failures**, `0` unexpected, `0` refused); `phase0` **`17/19`** (`2/2` exact symlink `std.sys.IoError (tag 1)`). `TempDir.with_prefix` before `Env.Empty` passed cleanly on Windows! |

### 39.5 Per-Platform Matrix & Merge Recommendation

| Platform | Status | Evidence |
|---|---|---|
| **Linux `x86_64` (`Xvfb :99` + `llvmpipe`)** | **`BUILD PASS` / `LAUNCH PASS` / `INTERACTIVE TEST PASS`** | Local `fde4b48` (`89/89`, sentinel `10/10`, `qa/x11_interactive_r6.py` `rc=0`) + CI `53133852302` (`89/89`, headless `rc=2`). *Bare-metal GPU/Wayland Linux `x86_64`: `NOT TESTED`.* |
| **Linux `arm64`** | **CLI `PASS`; GUI `NOT TESTED`** | CI `53133852302` (`89/89`, `clot_desktop` lint only; no GUI build/launch) |
| **macOS `arm64` (Sequoia `15.8.3` M4)** | **CI `89/89` `PASS`; User native GUI `PASS` on `f5401f3`** | `QA-091` root-caused & `CLOSED` (`fde4b48`); `Toolbar.Unified` cleared traffic lights at `1512x944`. *Untested quirk: `1512x944` launch size & ignored scripted resize API (manual `800x540` resize not verified).* |
| **Windows `x86_64` (NTFS)** | **CI `63/89` (`26/26` allowlist) `PASS`; User native GUI `PASS` on `f5401f3`** | `TempDir.with_prefix` before `Env.Empty` verified on `windows-latest` (`0` `clot_desktop`/`QA-091` failures); CI skips `clot-desktop.exe` build |
| **macOS `x86_64`** | **`NOT TESTED`** | No `macos-x86_64` Blood `0.0.25` tarball |

- **Findings Summary:** **`QA-069`–`QA-091` all `CLOSED`**. Zero open Critical, High, Medium, or blocking Low defects.
- **Merge Recommendation:** **`PASS` — Ready to merge Draft PR #5** once the Coordinator/User chooses to mark PR #5 ready and merge (noting accepted/untested limitations: bare-metal Linux GPU/Wayland, live Linux `arm64` GUI, `x86_64-apple-darwin`, macOS `1512x944` / manual `800x540` resize quirk, CI skipping desktop binaries on `arm64`/`macos`/`windows`, `QA-024`, `QA-048`, and core `--break-hardlink` error wording).

---

## 40. Round 6 Addendum: Bare-Metal Linux `x86_64` Hardware Verification (`2c99959`) — **`PASS` | Upstream `pkg/ui` `0.0.25` Limitations Documented**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

> **Evidence Provenance:** This addendum records user-supplied real bare-metal Linux `x86_64` hardware verification of the frozen Round 6 candidate (`2c9995916ef9c8996cf196df68abfb086c53b486`; code/tests unchanged from `fde4b4898e9996d821f051fd74eca4eba63a1358`). This is a docs-only update on `agent/qa` (no code or test changes; prior QA commit `62f113cf100c405d9e9ed75b760dd6db5986b5f5`).

### 40.1 Bare-Metal Hardware & Toolchain Environment

- **Candidate Verified:** `2c9995916ef9c8996cf196df68abfb086c53b486` (`feature/desktop-gui`, PR #5)
- **OS / Kernel / Arch:** EndeavourOS (`2026.08.15`), Linux `6.18.67-1-lts`, `x86_64`
- **Desktop / Display Server:** KDE Plasma (KWin Wayland `1366x768@60.06`, scale `1x`)
- **GPU / Vulkan Driver:** **Hardware AMD Radeon Vega 8** (`RADV RAVEN`, Mesa `26.3.1-arch1.3`, Vulkan `1.4.363`)
- **Native Build & Windowing Stack:** `clang 23.1.7`, `wayland-client 1.26.0`, `xcb 1.17.0`, `xkbcommon 1.13.3`
- **Renderer Setup:** Rootless `wgpu-native v29.0.1.1` + `wgpu-clang` wrapper (*note: `WGPU_NATIVE_DIR` alone is insufficient on Blood `0.0.25`*)
- **Fonts Installed:** `Noto Sans CJK JP/HK/KR/SC`

### 40.2 Per-Gate Verification Results (Bare-Metal Linux `x86_64`)

| Gate | Status | Verified Details |
|---|---|---|
| **Build & Test** | **`BUILD PASS`** | `89/89` root tests, `3/3` VM property tests, `19/19` `phase0`; `clot` `0.3.2` linked against `libc.so.6` only; `clot-desktop` `0.4.0` (`3.5M`) linked to `libwgpu_native.so` |
| **Native Wayland Launch** | **`LAUNCH PASS`** | `0` stdout / `0` stderr; `1140x740` default size; `780px` minimum width clean; fresh onboarding rendered cleanly; `broken.gguf` `malformed` badge; `PARTIAL 1 scan diagnostic(s)`; descenders (`gjpqy`) crisp |
| **X11 / XWayland Fallback Launch** | **`LAUNCH PASS`** | `0` stdout / `0` stderr; `1140x740` default size; `780px` minimum width clean; fresh onboarding rendered cleanly; `broken.gguf` `malformed` badge; `PARTIAL 1 scan diagnostic(s)`; descenders (`gjpqy`) crisp |
| **KDE Wayland Interactive Clicks** | **`BLOCKED` (OS Permission Gate — Not Bypassed)** | KDE Wayland Remote Control permission dialog blocked synthetic `xdotool` clicks; **not bypassed**. Click-driven Linux interactive flows remain covered by §39 `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r6.py`, `rc=0`) |

### 40.3 Verified Upstream Blood `pkg/ui` `0.0.25` Limitations (Non-Blocking)

All three observations below are upstream Blood `pkg/ui` `0.0.25` / packaging limitations, **not** Clot application regressions. They are classified accurately as **non-blocking upstream limitations**; **`QA-069`–`QA-091` remain `CLOSED`**:

1. **Linux CJK Tofu (`□□□`):** Despite `Noto Sans CJK JP/HK/KR/SC` being installed, `pkg/ui` `linux/text_linux.c:207-209` hardcodes a single fallback face (`DejaVu Sans` / `Noto Sans` / `faces[0]`) without per-glyph `FC_CHARSET` / `FcFontSort` fallback.
2. **X11 Legacy `WM_NAME(STRING)` Mojibake:** `pkg/ui` `linux/x11_linux.c:1203,1692` writes raw UTF-8 bytes into Latin-1 `XCB_ATOM_WM_NAME` instead of restricting `WM_NAME` to Latin-1 / relying on UTF-8 `_NET_WM_NAME`.
3. **Generic `W`/`X` Window Icon:** No `.desktop` entry or application icon is bundled in `v0.4.0`.

### 40.4 Updated Per-Platform Matrix & Final Merge Recommendation

| Platform | Status | Evidence |
|---|---|---|
| **Linux `x86_64` (Bare-Metal AMD Vega 8, KWin Wayland & XWayland)** | **`BUILD PASS` / `LAUNCH PASS` (Wayland + X11/XWayland)**; KDE Wayland synthetic clicks **`BLOCKED`** | §40 user hardware run on `2c99959` (`89/89`, `3/3` VM, `19/19` `phase0`, `RADV RAVEN` Vulkan `1.4.363`, `0` stdout/stderr; KDE Remote Control dialog blocked `xdotool`, not bypassed) |
| **Linux `x86_64` (`Xvfb :99` + `llvmpipe`)** | **`BUILD PASS` / `LAUNCH PASS` / `INTERACTIVE TEST PASS`** | §39 local `fde4b48` (`89/89`, sentinel `10/10`, `qa/x11_interactive_r6.py` `rc=0`) + CI `53133852302` (`89/89`, headless `rc=2`) |
| **Linux `arm64`** | **CLI `PASS`; GUI `NOT TESTED`** | CI `53133852302` (`89/89`, `clot_desktop` lint only; no GUI build/launch) |
| **macOS `arm64` (Sequoia `15.8.3` M4)** | **CI `89/89` `PASS`; User native GUI `PASS` on `f5401f3`** | `QA-091` root-caused & `CLOSED` (`fde4b48`); `Toolbar.Unified` cleared traffic lights at `1512x944`. *Untested: manual `800x540` resize (scripted resize API ignored at `1512x944`).* |
| **Windows `x86_64` (NTFS)** | **CI `63/89` (`26/26` allowlist) `PASS`; User native GUI `PASS` on `f5401f3`** | `TempDir.with_prefix` before `Env.Empty` verified on `windows-latest` (`0` `clot_desktop`/`QA-091` failures); CI skips `clot-desktop.exe` build |
| **macOS `x86_64`** | **`NOT TESTED`** | No `macos-x86_64` Blood `0.0.25` tarball |

- **Findings Status:** **`QA-069`–`QA-091` all `CLOSED`** (zero open Critical, High, Medium, or blocking Low defects; 3 non-blocking upstream `pkg/ui` `0.0.25` / packaging limitations documented above).
- **Remaining Untested Items:**
  - Live Linux `arm64` GUI
  - `x86_64-apple-darwin`
  - Manual macOS `800x540` resize
  - Interactive KDE Wayland synthetic clicks (blocked by KDE Remote Control permission dialog; not bypassed)
- **Overall Merge Recommendation:** **`PASS` — Ready to merge PR #5 into `agent/dev`; NOT ready for release tag until separately decided.**

---

## 41. `v0.5.0` Slice 1: Blood `v0.0.30` Toolchain Migration (`c60f792`) — **`PASS` (Windows CI `164889306988` In Progress)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Candidate Reviewed (frozen, detached HEAD in `/home/antigravity/LegioN2004/clot-review`):** `feature/v0.5.0` @ `c60f792f0bcb899ab378bf64f1e11748cc71d423` (base: `02d8ab8ac0f1096f3c314bb19c7c66d6cdc61b94`)
- **Toolchain Used:** Side-by-side `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`); `$HOME/.blood` (`blood 0.0.25 (store vintage #e480e909)`) verified untouched.
- **Reviewer Verdict:** **`PASS`** — zero regressions from `0.0.25` → `0.0.30`, zero `.Git` overrides, all 4 CI SHA-256 checksums match official `anomalyco/blood` `v0.0.30` `SHA256SUMS.txt`. Confirm Windows CI job `164889306988` completes green before merging or opening Slice 2.

### 41.1 Diff Audit (`02d8ab8..c60f792`, 15 files, `+176 / -103`)

| Check | Status | Details |
|---|---|---|
| `workspace.blood` & `phase0/package.blood` | **PASS** | Both pin `toolchain: "0.0.30"` |
| `desktop/package.blood` | **PASS** | Dropped `ui.desktop` `.Git` override cleanly → `Dep { name: "ui.desktop", source: .Blood, allow_ffi: true }` |
| `package.lock` | **PASS** | `12` `LockedDep` entries uniformly pinned to `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`), **0** `.Git` overrides |
| Root `package.blood` | **PASS** | Untouched (`version: "0.3.2"`, zero `pkg/*`, zero FFI; `ADR-010` / Issue `#3` respected) |
| Release versions | **PASS** | Unchanged: CLI `0.3.2` (`CLOT_VERSION`), Desktop `0.4.0` (`desktop/package.blood`) |
| `.github/workflows/ci.yml` SHA-256s | **PASS** | All 4 digests match official `anomalyco/blood` `v0.0.30` `SHA256SUMS.txt` byte-for-byte (`linux-x86_64`: `634709a5...1ab`, `linux-arm64`: `db755c91...387`, `macos-arm64`: `302e8fa1...7ed`, `windows-x86_64`: `cd2afe5a...bec`) |
| `.github/workflows/ci.yml` Clang floor | **PASS** | Strict fail-closed check on `linux-arm64` (`>= 18`) and `macos-arm64` (`>= 17` Apple clang / `>= 18` upstream Clang); exits `1` if unparseable or below minimum |
| Minimal code diffs | **PASS** | `desktop/src/main.blood:297-298` (`ui.app.Size.new` → `ui.Size.new`), `src/discover.blood:433,442` & `src/ops.blood:936` (dropped obsolete `.to_owned()` on `u64` from `Map.get_view`), `src/ops.blood:2623` & `desktop/src/state.blood:856` (`Blood 0.0.25` → `Blood 0.0.30`) |
| `ADR-012` & `docs/BLOOD-RESEARCH.md` §5.6 | **PASS** | Accurate and aligned with observed `0.0.30` toolchain behavior and preserved boundaries |

### 41.2 Local Verification (`clot-review`, exact exit codes)

| Command | Exit | Result |
|---|---|---|
| `blood --version` | `0` | `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` |
| `blood pkg fetch` | `0` | `pkg: 12 verified dependencies` (`ui`, `ui.app`, `ui.desktop` FFI) |
| `blood load .` | `0` | `ok: load` |
| `blood check` | `0` | `ok: check` |
| `blood lint clot` | `0` | `0` errors/warnings (`11` advice diagnostics) |
| `blood lint clot_desktop` | `0` | `0` errors/warnings (`2` advice diagnostics) |
| `blood test --timeout 120` | `0` | `ok listed=0 picked=89 executed=89 passed=89 failed=0 skipped=0 refused=0` (cold run) |
| `blood test --engine vm -k "(VM)"` | `0` | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `phase0`: `blood load . && blood check && blood lint && blood test` | `0` | `0 lint findings`, `executed=19 passed=19 failed=0 skipped=0 refused=0` |
| `blood build clot.main --release --opt 3 -o target/clot` | `0` | `2,574,752` B; `--version` `0.3.2`; `ldd` `libc.so.6` only; `doctor --json` `runtime_capabilities` reports `clot 0.3.2 (Blood 0.0.30)` |
| `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | `3,688,240` B; `--version` `0.4.0`; `ldd` includes `libwgpu_native.so`, Wayland, XCB, xkbcommon, HarfBuzz, Fontconfig, FreeType |
| `DISPLAY="" WAYLAND_DISPLAY="" timeout 10 ./target/clot-desktop` | `2` | Clean missing-display exit (`ui linux: no Wayland ... or X11 ... display`) — **not** counted as a GUI launch pass |

### 41.3 Live `Xvfb :99` + Vulkan `llvmpipe` Smoke Test (`qa/x11_interactive_r6.py`)

- **Command:** `python3 qa/x11_interactive_r6.py --binary /home/antigravity/LegioN2004/clot-review/target/clot-desktop --out-dir .../scratch/qa-r7-030 --display :99`
- **Status:** **`BUILD PASS` / `LAUNCH PASS` / `INTERACTIVE TEST PASS` (`rc=0`)**
- **Verified Visual & Behavioral Parity (`0.0.25` → `0.0.30`):**
  - Clean `1140x760` dark layout, `v0.4.0 · core v0.3.2` badge, zero clipping/overlap.
  - `Duplicates` (`qa-r6-duplicates.png`): `[canonical (proposed)]`, `[duplicate copy]`, and `[hard-linked]` labels rendered with POSIX separators.
  - `Move` invalidation (`qa-r6-move-invalidated.png`): `INFO Move inputs changed — dry-run preview cleared. Run Preview Move again.`, `apply_disabled_after_edit=true`, `banner_diff=0.0545`.
  - `QA-090` scrim (`qa-r6-rb-dialog.png`): full-window dim (`header 27.8->15.6`, `top 26.3->14.6`, `bottom 29.4->16.8`).
  - `Rollback` (`qa-r6-rb-restored.png`): `rolled_back` badge + `(restored)` label rendered cleanly.
  - Clean `WM_DELETE_WINDOW` exit: `rc=0` in `32 ms`, `0` stdout, `0` stderr.
- **Cleanup:** `target/` removed inside `clot-review` (`git status` clean at `c60f792f0bcb899ab378bf64f1e11748cc71d423`).

### 41.4 CI Run `53245144314` (`feature/v0.5.0` @ `c60f792`)

| Job ID | Platform | Duration | Status | Notes |
|---|---|---|---|---|
| `164889306780` | macOS `arm64` (`macos-15 APFS`) | `2m 11s` | **`success`** | Logs unavailable until overall run completes |
| `164889306966` | Linux `x86_64` (`ubuntu-24.04`) | `2m 4s` | **`success`** | Logs unavailable until overall run completes |
| `164889306990` | Linux `arm64` (`ubuntu-24.04-arm`) | `1m 22s` | **`success`** | Logs unavailable until overall run completes |
| `164889306988` | Windows `x86_64` (`windows-latest`) | `~3m+` | **`in_progress`** | Still executing at review close (no polling loop) |

### 41.5 Non-Blocking Informational Notes & Untested Coverage

- **Defects Opened:** **None** (`QA-069`–`QA-091` remain `CLOSED`).
- **Informational (non-blocking follow-ups):**
  1. `README.md` still references `Blood 0.0.25` (lines 11, 17, 52, 62, 84, 87, 90, 119, 120, 143, 388) — refresh in a docs/release slice.
  2. `.agents/skills/blood/SKILL.md` (lines 16, 158) still cites `0.0.25` — refresh in a follow-up slice.
  3. `src/fs.blood:419` doc comment still says `not exported by Blood 0.0.25 std.os` (intentionally untouched for minimal diff; noted in `docs/BLOOD-RESEARCH.md` §5.6).
  4. Blood `0.0.30` `blood lint` emits `11` advice items on `clot` and `2` on `clot_desktop` (`rc=0`, non-blocking).
  5. QA session hygiene note: the `clot doctor --json` probe omitted `HOME="$HOME_TMP"`, so `root:*` checks stat'd absent default dirs under `/home/antigravity` (zero files read/created).
- **Untested on `0.0.30`:** Windows `x86_64` CI completion (`164889306988` still `in_progress`), live macOS `arm64` GUI (`0.0.30` build), live Windows `x86_64` GUI (`0.0.30` build), live bare-metal Linux Wayland/GPU GUI (`0.0.30` build), live Linux `arm64` GUI, `x86_64-apple-darwin`.

---

## 42. `v0.5.0` Slice 2: `ADR-010` / Issue `#3` `clot_disk_space` C11 Shim (`d6b35ab`) — **`PASS` (CI `53263989944` `4/4` Green)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Candidate Reviewed (frozen, detached HEAD in `/home/antigravity/LegioN2004/clot-review`):** `feature/v0.5.0` @ `d6b35ab422173461d707fa9cacca8fe69d451ac9` (parent merge `f692e9b` over `c60f792` + `82c1595`)
- **Toolchain Used:** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Reviewer Verdict:** **`PASS`** — zero Critical, High, Medium, or blocking Low defects. Clean single-symbol C11 shim (`statvfs` / `GetDiskFreeSpaceExW`), zero dynamic allocation/globals/process execution, exact `0 B` parity against `df -Pk` on Linux `overlay` and `tmpfs`, standalone offline CLI builds with `libc.so.6` only, and GitHub Actions CI run **`53263989944`** passed **`4/4`** (including `windows-latest` `GetDiskFreeSpaceExW` live smoke and strict `26`/`2` symlink allowlist).

### 42.1 Security, Correctness & Scope Audit (`c60f792..d6b35ab`)

| Area | Status | Verified Details |
|---|---|---|
| `native/clot_fs_space.c` (171 lines) | **PASS** | Compiles cleanly with `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion` (`rc=0`). Checks all 4 pointers for `NULL`, zeroes outputs before further validation, rejects `path_len == 0` and embedded NUL (`memchr`), enforces bounded stack buffers (`4096` `wchar_t` Win32 / `max(PATH_MAX, 4096)` POSIX), terminates output strings explicitly, retries `statvfs` on `EINTR`, falls back `f_frsize -> f_bsize` (rejects `0` with `EIO`), uses overflow-checked `clot_mul_u64` (returns `EOVERFLOW`). Windows defines `WIN32_LEAN_AND_MEAN`/`NOMINMAX`/`UNICODE`/`_UNICODE`, omits `<wchar.h>` (avoids Clang `<intrin.h>` `__asm__` per Blood PR `#13413`), uses `MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, ...)` and exact `GetDiskFreeSpaceExW(wpath, &avail, &total, &free_space)` order. Zero heap allocation, zero global mutable state, zero process/shell execution (`nm -u` on object: only `__errno_location`, `memchr`, `memcpy`, `statvfs`). |
| `src/fs.blood` (`DiskSpaceSys`, `StorageInfo.Host`, `find_existing_ancestor`) | **PASS** | Single extern symbol `DiskSpaceSys.clot_disk_space([u8], mut u64, mut u64, mut u64) -> i32` (zero `std.os.Libc`, zero `std.Unsafe`, zero raw pointer arithmetic). Rejects empty and embedded-NUL paths before `find_existing_ancestor`; fast-path preserves exact existing paths (including `\\?\`, UNC, and valid symlinked dirs); walks up max `256` steps with Windows drive-root fallback (`C:/`), UNC fail-closed (`""`), and Unix `/` fallback. Zero `std.sys.Process`, `df -Pk`, `powershell`, `DriveInfo`, `parse_df_pk`, or `parse_win_driveinfo` references remain in `src/`, `desktop/`, or `tests/`. |
| `package.blood`, `desktop/package.blood`, `phase0/package.blood` | **PASS** | Root `package.blood` declares strictly `symbols: ["clot_disk_space"]`, `c_sources: ["native/clot_fs_space.c"]`, `c_flags: ["-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-command-line-argument"]`, zero `pkg/*` deps. `desktop/package.blood` adds `allow_ffi: true` on workspace dep `clot` only. `phase0/package.blood` remains strictly zero-FFI. Verified in `$HOME/.blood-0.0.30/share/skill/std.sig:6391`: `layer std.sys.Signals.Live: std.sys.Signals needs { std.sys.Process }` confirms `.Process` is genuinely required until upstream Blood adds a `.Signals` `Cap` variant. |
| `.github/workflows/ci.yml` | **PASS** | Strict 1:1 `rootAllow` rename (`df -Pk parser` → `clot_disk_space shim`) at line `482`; zero broadening of the Windows symlink allowlist. |

### 42.2 Local Verification (`clot-review`, exact exit codes)

| Command / Check | Exit | Result |
|---|---|---|
| `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion -c native/clot_fs_space.c -o /dev/null` | `0` | Zero warnings, zero errors |
| `blood check` | `0` | `ok: check` |
| `blood lint clot` | `0` | `0` errors/warnings (`11` pre-existing advice items; `0` new in `src/fs.blood`) |
| `blood lint clot_desktop` | `0` | `0` errors/warnings (`2` pre-existing advice items) |
| `blood test --timeout 120` | `0` | `ok listed=0 picked=90 executed=90 passed=90 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `phase0`: `blood check && blood lint && blood test` | `0` | `ok: 0 lint findings`, `ok listed=0 picked=19 executed=16 passed=19 failed=0 skipped=0 refused=0 cached=3` |
| `blood build clot.main --release --opt 3 -o target/clot` | `0` | `2,517,456` B; `--version` → `0.3.2`; `ldd`: `libc.so.6` only; `nm -D` dynamic symbols: only `statvfs@GLIBC_2.2.5` (and standard glibc `__register_atfork@GLIBC_2.3.2`), zero `popen`/`system`/`exec`/`posix_spawn`/`fork`/`vfork`; object `nm -u`: `__errno_location`, `memchr`, `memcpy`, `statvfs` |
| Standalone offline CLI build (`BLOOD_OFFLINE=1`, without `desktop/` or `workspace.blood`) | `0` | `2,517,456` B; `--version` → `0.3.2`; `ldd`: `libc.so.6` only |
| `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | `3,614,512` B; `--version` → `0.4.0` |
| `DISPLAY="" WAYLAND_DISPLAY="" timeout 10 ./target/clot-desktop` | `2` | Clean missing-display exit (`0` stdout bytes; **not** counted as a GUI launch pass) |

### 42.3 Live `storage --json` & `doctor --json` Parity vs `df -Pk`

| Probe | Filesystem | `clot` Bytes (`total` / `free` / `avail`) | `df -Pk` Drift | Result |
|---|---|---|---|---|
| `storage --json` on `-dir` | `overlay` (`/tmp`) | `105089261568` / `92009025536` / `86623539200` | **`0 B`** | **PASS** |
| `storage --json` on `models 日本語 dir` | `overlay` (`/tmp`) | `105089261568` / `92009017344` / `86623531008` | **`0 B`** | **PASS** |
| `storage --json` on `/dev/shm/.../models` | `tmpfs` (`/dev/shm`) | `8393658368` / `8393650176` / `8393650176` | **`0 B`** | **PASS** |
| `doctor --json` nonexistent nested `--index` (`.../no_such_dir/deep/index.json`) | `overlay` (`/tmp`) | `80.67 GiB available / 97.87 GiB total` (`rc=0`) | exact match | **PASS** |
| `doctor --json` nonexistent nested `--index` (`/dev/shm/.../no_such_dir/deep/index.json`) | `tmpfs` (`/dev/shm`) | `7.81 GiB available / 7.81 GiB total` (`rc=0`) | exact match | **PASS** |

- `doctor --json` `runtime_capabilities`: `experimental pre-alpha clot 0.3.2 (Blood 0.0.30), scheduler_width=4, hashes=unaudited BLAKE3/SHA256 (integrity-only, non-cryptographic)`.
- Cleanup: `target/` removed inside `clot-review` (`git status` spotless at `d6b35ab422173461d707fa9cacca8fe69d451ac9`); `/tmp/clot-qa-offline-s2` and temp DB removed.

### 42.4 CI Run `53263989944` (`feature/v0.5.0` @ `d6b35ab`) — **`4/4` `success`**

| Job ID | Platform | Duration | Status | Verified Output |
|---|---|---|---|---|
| `164949149094` | Linux `arm64` (`ubuntu-24.04-arm`) | `1m 1s` | **`success`** | `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2` |
| `164949149322` | Linux `x86_64` (`ubuntu-24.04`) | `1m 42s` | **`success`** | `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2`, `clot-desktop` built (headless `rc=2`) |
| `164949149339` | Windows `x86_64` (`windows-latest`) | `2m 41s` | **`success`** | `clot.exe` `0.3.2`, `QA-050 D:\a\_temp\mv-win-smoke available_bytes=235766702080`, `Windows CLI smoke battery passed`, root **`64/90`** (`allowlisted_symlink_enosys=26`), `phase0` **`17/19`** (`allowlisted_symlink_enosys=2`) |
| `164949149512` | macOS `arm64` (`macos-15 APFS`) | `1m 53s` | **`success`** | `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2` |

### 42.5 Non-Blocking Informational Notes & Untested Coverage

- **Defects Opened:** **None** (`QA-069`–`QA-091` remain `CLOSED`).
- **Informational (non-blocking):**
  1. `native/clot_fs_space.c:89-93`: Comment says "UTF-8 -> UTF-16 expansion is 3 UTF-8 bytes per UTF-16 code unit"; mathematically `(4095 * 3 = 12285)` is a sound upper bound on UTF-8 bytes fitting in `4095` UTF-16 code units (BMP 3:1, supplementary 2:1, ASCII 1:1), so overflow/truncation is impossible. ASCII paths of `4096..12285` bytes return `ERROR_INSUFFICIENT_BUFFER` instead of `ERROR_FILENAME_EXCED_RANGE` (both fail safely).
  2. Windows `GetDiskFreeSpaceExW` edge semantics (`native/clot_fs_space.c:116`, `src/fs.blood:955-963`):
     - Passing a regular file directly succeeds on POSIX (`statvfs`) but fails with `ERROR_DIRECTORY` on Windows (mapped cleanly to `available: false`; all 4 production call sites pass directories: `src/migrate.blood:1905,2654`, `src/ops.blood:1995,2576`).
     - Bare UNC share roots (`\\server\share`) require a trailing backslash (`\\server\share\`) for `GetDiskFreeSpaceExW`; missing backslash safely falls back to `available: false`.
     - For nonexistent children under a `\\?\C:\...` path whose existing ancestor is still `> 260` chars, `find_existing_ancestor` strips `\\?\` (`src/fs.blood:959`), so Windows without `LongPathsEnabled` may return `available: false` (existing paths keep `\\?\` via `:955`).
  3. Blood `0.0.30` prints `note: test verdict cache disabled for desktop: native link inputs could not be proved` now that `clot` compiles `native/clot_fs_space.c`.
- **Untested Coverage at `d6b35ab`:** Live `clot-desktop` GUI launch/interactive runs on Linux/macOS/Windows (`desktop/` source untouched except `desktop/package.blood` `allow_ffi: true`; headless `rc=2` only), bare-metal Linux Wayland/GPU (`0.0.30`), `x86_64-apple-darwin`, and live Windows `\\?\` / UNC share root calls beyond CI's `D:\a\_temp\mv-win-smoke` check.

---

## 43. `v0.5.0` Slice 3 (`#1`): Linux Freedesktop Packaging & Polish (`73bddb8`) — **`PASS` (CI `53264796849` `4/4` Green)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Candidate Reviewed (frozen, detached HEAD in `/home/antigravity/LegioN2004/clot-review`):** `feature/v0.5.0` @ `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5` (parent `d6b35ab422173461d707fa9cacca8fe69d451ac9`)
- **Toolchain Used:** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Reviewer Verdict:** **`PASS`** — zero Critical, High, Medium, or blocking Low defects. Clean Freedesktop v1.5 `.desktop` entry and standalone XML SVG icon, accurate `format_move_error_gui` banner polish preserving CLI strings and `tech_detail`, synced `README.md`, clean `clot_fs_space.c` / `EMLINK_ERRNO` comments, `91/91` local tests + live `Xvfb :99` `r6` and hard-linked Move refusal probes `PASS`, and CI run **`53264796849`** **`4/4` `success`**.

### 43.1 Diff Audit (`d6b35ab..73bddb8`, 11 files, +151/-42)

| File / Area | Status | Verified Details |
|---|---|---|
| `packaging/linux/clot-desktop.desktop` | **PASS** | `desktop-file-validate` unavailable on host; strict Python Freedesktop Desktop Entry v1.5 validator passed (`11` keys, LF line endings, trailing newline, no duplicates, `Version=1.5`, `Type=Application`, `Exec=clot-desktop`, `Icon=clot`, `Terminal=false`, `Categories=Utility;System;`, `Keywords` = `9` entries ending in `;`, `StartupWMClass=clot-desktop`). Live X11 `XGetClassHint` returned `res_name=b'clot-desktop'`, `res_class=b'Clot-desktop'`, confirming exact `res_name` match. |
| `packaging/linux/clot.svg` | **PASS** | Valid standalone XML SVG (`<?xml version="1.0" encoding="UTF-8"?>`, `xmlns="http://www.w3.org/2000/svg"`, `viewBox="0 0 128 128"`, `width="128"`, `height="128"`, `role="img"`, `aria-label="Clot"`). Zero `<script>`, `<foreignObject>`, `<image>`, `<a>`, event handlers, `http(s)://`, `javascript:`, or `data:` URIs. Internal gradient refs `url(#bg)` and `url(#drop)` resolve cleanly. |
| `desktop/src/state.blood`, `desktop/src/worker.blood`, `desktop/tests/desktop_tests.blood` (`format_move_error_gui`) | **PASS** | Rewrites **only** the two exact `src/migrate.blood` hard-link refusal phrases (`:2571` `"requires --break-hardlink"` and `:2649` `"pass --break-hardlink to copy and unlink this link"`) to point to the exact `"Break hard-link"` toggle label verified at `desktop/src/views.blood:520` (with CLI `--break-hardlink` noted as alternative). Both `PreviewMove` (`:543-544`) and `ApplyMove` (`:572-573`) preserve raw `ClotError.message(e)` in `WorkerOutcome.tech_detail` (`move m`). `src/migrate.blood` CLI strings are untouched; unrelated errors pass through unchanged (confirmed by pure unit test). |
| `README.md` | **PASS** | Zero `Zero-Bill` / `zero bill` phrasing (`docs/ROADMAP.md:193` retains historical `"Zero-bill public-repo GitHub Actions matrix"`, untouched in Slice 3). Live `feature/v0.5.0` text accurately reflects Blood `0.0.30` + `ADR-010` `clot_disk_space` shim (zero runtime subprocesses); historical `v0.4.0`/`v0.3.2` notes and tables remain accurate. Linux Desktop Entry install snippet paths match `packaging/linux/{clot-desktop.desktop,clot.svg}` → `$HOME/.local/share/{applications/clot-desktop.desktop,icons/hicolor/scalable/apps/clot.svg}`. *(Minor typo noted below in §43.5.)* |
| `.agents/skills/blood/SKILL.md` | **PASS** | Intentionally untouched; lines `16` and `158` describe the vendored `v0.0.25` skill snapshot, not Clot's active pin. |
| `src/fs.blood:419-421` (`EMLINK_ERRNO = 31`) | **PASS** | Doc comment accurately notes Blood `0.0.30` exports `std.os.EMLINK = os_errno(52)` and keeps `31` pending Windows raw-errno verification. |
| `native/clot_fs_space.c:89-90` | **PASS** | Clarified BMP 3:1 vs. supplementary-plane 2:1 UTF-8 → UTF-16 code-unit bound comment; strict C11 compile passes cleanly. |

### 43.2 Local Verification (`clot-review`, exact exit codes)

| Command / Check | Exit | Result |
|---|---|---|
| Python Desktop Entry v1.5 + SVG XML validation | `0` | `DESKTOP OK: 11 keys, categories=['Utility', 'System'], keywords=9`; `SVG OK: standalone XML, viewBox=0 0 128 128, 0 external refs/scripts`; `SVG REFS OK: defined ids=['bg', 'drop']` |
| `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion -c native/clot_fs_space.c -o /dev/null` | `0` | Zero warnings, zero errors |
| `blood load . && blood check` | `0` | `ok: load`, `ok: check` |
| `blood lint clot` | `0` | `0` errors/warnings (`11` pre-existing advice items) |
| `blood lint clot_desktop` | `0` | `0` errors/warnings (`2` pre-existing advice items) |
| `blood test --timeout 120` | `0` | `ok listed=0 picked=91 executed=91 passed=91 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `phase0`: `blood check && blood lint && blood test` | `0` | `ok: 0 lint findings`, `ok listed=0 picked=19 executed=16 passed=19 failed=0 skipped=0 refused=0 cached=3` |
| `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | `3,618,608` B; `--version` → `0.4.0` |
| `DISPLAY="" WAYLAND_DISPLAY="" timeout 10 ./target/clot-desktop` | `2` | Clean missing-display exit (**not** counted as a GUI launch pass) |

### 43.3 Live `Xvfb :99` + Vulkan `llvmpipe` Verification

- **`qa/x11_interactive_r6.py` (`rc=0` — `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`):**
  - Fresh launch, Settings `Add Folder` + `Scan`, `Duplicates` tab visually inspected (`[canonical (proposed)]`, `[duplicate copy]`, `[hard-linked]`, POSIX separators), `Move` invalidation (`banner_diff=0.0545`, `apply_disabled_after_edit=true`, screenshot verified), `Share` → `Apply` → `QA-090` scrim (`header 27.8->15.6`, `top 26.3->14.6`, `bottom 29.4->16.8`) → `Confirm Rollback` (distinct inode, SHA-256 match, `(restored)`), clean `WM_DELETE_WINDOW` exit (`rc=0` in `32 ms`, `0` stdout / `0` stderr).
- **Targeted Slice 3 Live Probe (`WM_CLASS` + Cross-FS Hard-Linked Move Preview Refusal, `rc=0`):**
  - `XGetClassHint` confirmed `res_name=b'clot-desktop'`, `res_class=b'Clot-desktop'`.
  - Cross-FS `/tmp/.../hl_a.gguf` (`nlink=2`) → `/dev/shm/.../moved_hl.gguf` preview showed the red `ERROR` banner visually: `Move preview failed: refused unsafe operation on '.../hl_a.gguf': source is hard-linked (nlink > 1) and moving across devices requires enabling the "Break hard-link" toggle (or running \`clot move --break-hardlink\` in the CLI)` directly above the `Break hard-link` switch, with `DST_EXISTS=False` and clean `WM_DELETE_WINDOW` `rc=0` (`0` stdout / `0` stderr).
- **Cleanup:** `target/` removed inside `clot-review` (`git status` spotless at `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`); temporary screenshot dirs and Xvfb log removed.

### 43.4 CI Run `53264796849` (`feature/v0.5.0` @ `73bddb8`) — **`4/4` `success`**

| Job ID | Platform | Duration | Status | Verified Output |
|---|---|---|---|---|
| `164951701871` | Linux `arm64` (`ubuntu-24.04-arm`) | `1m 12s` | **`success`** | `91/91`, VM `3/3`, `phase0` `19/19` |
| `164951701840` | Linux `x86_64` (`ubuntu-24.04`) | `2m 3s` | **`success`** | `91/91`, VM `3/3`, `phase0` `19/19`, `clot-desktop` built (headless `rc=2`) |
| `164951701528` | Windows `x86_64` (`windows-latest`) | `2m 24s` | **`success`** | `QA-050 D:\a\_temp\mv-win-smoke available_bytes=235766685696`, `Windows CLI smoke battery passed`, root **`65/91`** (`allowlisted_symlink_enosys=26`), `phase0` **`17/19`** (`allowlisted_symlink_enosys=2`) |
| `164951701901` | macOS `arm64` (`macos-15 APFS`) | `2m 37s` | **`success`** | `91/91`, VM `3/3`, `phase0` `19/19` |

### 43.5 Non-Blocking Informational Notes & Untested Coverage

- **Defects Opened:** **None** (`QA-069`–`QA-091` remain `CLOSED`).
- **Informational (non-blocking):**
  1. `README.md:19` says `(ADR-010 Accepted, Slice 2 d6b35ab, both QA §42 PASS)` — Slice 1 `c60f792` was QA **§41** `PASS` and Slice 2 `d6b35ab` was QA **§42** `PASS` (tiny doc reference typo).
  2. `format_move_error_gui` includes literal Markdown backticks around `` `clot move --break-hardlink` `` in the plain-text GUI error banner (renders cleanly and accurately as ASCII backticks).
  3. `desktop-file-validate` is not installed on this host (strict Python v1.5 spec validator used instead); installing `clot-desktop.desktop` and `clot.svg` into a live KDE/GNOME launcher was not tested here.
- **Untested Coverage at `73bddb8`:** Live KDE/GNOME launcher icon/entry integration (`.desktop` + `clot.svg` rendering in a real DE menu/taskbar), `desktop-file-validate` CLI, bare-metal Linux Wayland/GPU (`0.0.30`), live Linux `arm64` / macOS `arm64` / Windows `x86_64` GUI runs on `0.0.30`, `x86_64-apple-darwin`, and live `EXDEV` `ApplyMove` hard-link refusal banner (only `PreviewMove` refusal was probed live; `ApplyMove` path covered by unit test + code audit).

---

## 44. `v0.5.0` Slice 4 (`ADR-013`): `clot download`, `clot bench-model`, `QA-024` Docs & QA §43 Nits (`8a35d56`) — **`FAIL` (`QA-092`–`QA-094`; CI `53268264708` `4/4` Green)**

**Reviewed Candidate (frozen):** `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb` (parent `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`)  
**Toolchain:** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` (`$HOME/.blood-0.0.30/bin/blood`, `BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)  
**Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD, `target/` cleaned, spotless)  
**Verdict:** **`FAIL`** — **do NOT merge `feature/v0.5.0` into `agent/dev` yet.** `src/download.blood`, `ADR-013`, `QA-024` docs, QA §43 nits, standalone offline CLI build, `clot-desktop` build, and 4-platform CI (`53268264708` `4/4` `success`) all pass cleanly; however, adversarial probes uncovered **2 Medium** (`QA-092`, `QA-093`) and **1 Low** (`QA-094`) defects in `src/bench_model.blood` that should be fixed (~20 lines + tests) before merge.

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` and `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity checksums, not production cryptographic guarantees.

### 44.1 Security & Correctness Diff Audit (`73bddb8..8a35d56`)

- **Protected Manifests & C11 Shim (`ZERO_DIFF` verified):** `package.blood`, `workspace.blood`, `package.lock`, and `native/clot_fs_space.c` all have **zero diff** — zero new `pkg/*` dependencies, zero new FFI symbols (strictly `["clot_disk_space"]`), zero new `caps` (reuses existing `.Process`).
- **`src/download.blood` (926 lines) — `PASS`:**
  - **Path validation:** Rejects empty, NUL, trailing `/` or `\`, `..` segments, protected Ollama/HF cache roots (reusing `clot.migrate.{collect_protected_ollama_roots, is_protected_engine_path}`), symlink/dir destinations, symlink/dir `.clot-part` staging paths (`OpenHow.ReadWriteCreateNoFollow`), and existing destinations without `--force`.
  - **Sidecar & corrupt/tampered recovery:** Invalid JSON or wrong `schema_version` resets `resume_from` to `0` and truncates `.clot-part`. Forged sidecar matching `source`/`etag`/`total_bytes`/`bytes_written` is caught by mandatory full streaming `compute_full_hashes(part_path, want_sha256)` **before** atomic `rename_os` commit (deletes `.clot-part` + `.meta.json` unless `--keep-part`). Symlinked `.clot-part.meta.json` is safely replaced atomically by `write_durable` without modifying the symlink target (verified live).
  - **Resume math & transport:** Correctly handles `206` partial resume (`resumed_from`), `200` full restart (`restarted = true`, `resumed_from = 0`), `416` already-complete, mid-stream ETag/`total_bytes` change reset, and `file://` URL parsing (POSIX, `localhost`, Windows drive letters; rejects `%00`, invalid hex/UTF-8, non-localhost authorities). `http://`/`https://` (case-insensitive) honestly refused (`rc=1`, `SafetyRefused`, cites `ADR-013`, `pkg/http`, `pkg/tls`).
  - **Pre-flight space check:** `StorageInfo.disk_space(parent_dir)` checks `remaining_bytes + reserve_bytes` with `saturating_add_u64` and walks up to an existing ancestor when parent dirs do not exist yet (verified live).
  - **JSON output:** RFC 8259 valid (`schema_version`, `source`, `destination`, `bytes_written`, `resumed_from`, `blake3`, `sha256`, `verified`, `dry_run`, `status`).
- **`src/bench_model.blood` (597 lines) — `FAIL` (`QA-092`, `QA-093`, `QA-094`):**
  - **Process safety:** Uses strict argv `Vec<str>` via `std.sys.Process.run` with **zero shell interpolation** (verified live: `--model "tiny;touch PWNED"` and `--prompt "hi $(touch PWNED)"` passed verbatim, `PWNED` absent).
  - **No fabricated metrics:** `peak_rss_bytes` is strictly `null` (`None`); `ttft_ms` is `null` when prompt eval line is absent.
  - **`--tokens` bounds:** Validates `1..=4096` (verified `0` and `4097` return `rc=1`).
  - **Defects found:** See §44.4 (`QA-092`, `QA-093`, `QA-094`).
- **QA §43 Nits & `ADR-013` / `QA-024` Docs — `PASS`:**
  - `README.md:19`: fixed to `Slice 1 QA §41 / Slice 2 QA §42 PASS` (verified).
  - `desktop/src/state.blood:599-609`: `format_move_error_gui` contains **zero** literal ASCII backticks (verified; unit test asserts `!contains("`")`).
  - `docs/DECISIONS.md` (`ADR-013`): accurately documents zero-dep `file://` staging, honest HTTP/HTTPS refusal, strict-argv opt-in `bench-model`, and `QA-024` retaining `logical_upper_bound` because Blood `0.0.30` `std.sys.Stat` still lacks `st_blocks`.

### 44.2 Local Verification & Smoke Probes (`8a35d56`)

| Command / Probe | Exit Code | Result |
|---|---|---|
| `blood load .` / `blood check` | `0` / `0` | `ok: load`, `ok: check` |
| `blood lint clot` / `blood lint clot_desktop` | `0` / `0` | `40` `clot` advice (up from `11`: `+20 needless_clone` in `tests/v050_tests.blood`, `+4 default_boilerplate` + `+1 banned_knob_name` in `src/bench_model.blood`, `+3 lex_stutter_type` + `+1 banned_knob_name` in `src/download.blood`) / `2` `clot_desktop` advice |
| `blood test --timeout 120` | `0` | `ok listed=0 picked=99 executed=90 passed=99 failed=0 skipped=0 refused=0 cached=9` |
| `blood test --engine vm -k "(VM)"` | `0` | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `phase0`: `blood check && blood lint && blood test --timeout 120` | `0` | `ok: 0 lint findings`, `ok listed=0 picked=19 executed=19 passed=19 failed=0 skipped=0 refused=0` |
| `blood build clot.main --release --opt 3 -o target/clot` | `0` | `2,718,160` B; `--version` → `0.3.2`; `ldd`: `linux-vdso.so.1`, `libc.so.6`, `ld-linux-x86-64.so.2` only |
| Standalone offline CLI build w/o `desktop/` (`BLOOD_OFFLINE=1 --offline`) | `0` | `2,718,160` B; `--version` → `0.3.2`; `ldd`: `libc.so.6` only |
| `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` | `0` | `3,618,608` B; `--version` → `0.4.0`; `env -u DISPLAY -u WAYLAND_DISPLAY timeout 10 ./target/clot-desktop` → `rc=2` (**not** counted as GUI launch pass) |
| `clot download --help` / `clot bench-model --help` | `0` / `0` | Clean usage output |
| `clot download https://example.com/m.gguf <dst> --allow-unverified` | `1` | Honest `ADR-013` / `pkg/http` / `pkg/tls` refusal; no file written (`HTTP://` uppercase also `rc=1`) |
| `clot download file://<synth> <dst> --sha256 <valid> --json` | `0` | Valid RFC 8259 JSON, byte-exact 4096 B copy, `verified: true`, staging cleaned up |
| `clot download file://<synth> <dst2> --sha256 <0*64> --json` | `1` | `HashMismatch`, `<dst2>` absent, `.clot-part` & `.meta.json` removed (`--keep-part` retains both) |
| Corrupt `.clot-part` + invalid JSON meta / forged valid meta | `0` / `1` | Invalid JSON resets `resumed_from: 0` & commits valid copy; forged meta caught by SHA-256 (`HashMismatch`), zero corrupt output committed |
| Nested missing parent / empty file / dir src / symlink dst / symlink `.clot-part` / symlink `.meta.json` / `--dry-run` / huge `--reserve-bytes` / protected Ollama & HF paths | expected | All passed (`DL_NESTED_PARENT rc=0`, `DL_EMPTY rc=0`, `DL_DIR_SRC rc=1`, `DL_SYM_DST rc=1`, `DL_SYM_PART rc=1`, `DL_SYM_META rc=0` victim untouched, `DL_DRY_RUN rc=0` no writes, `DL_RESERVE_HUGE rc=1`, `DL_HF_PROTECTED rc=1`, `DL_OLLAMA_PROTECTED rc=1`) |
| `clot bench-model --runtime ollama --model test --bin /nonexistent/ollama --json` | `1` | Clean `not found` error |
| `clot bench-model` fake scripts: shell metachars, `--runtime foo`, `--tokens 0`/`4097` | `0` / `1` / `1` | Strict argv verified (`PWNED` absent, `peak_rss_bytes: null`, valid JSON); bounds enforced |
| `clot bench-model` adversarial probes: negative llama timings, `9`*400 overflow, `--model=-h` on `ollama` | `0` / `0` / `0` | **Exposed `QA-092` & `QA-093`** (see §44.4) |

### 44.3 CI Run `53268264708` (`feature/v0.5.0` @ `8a35d56`) — **`4/4` `success`**

| Job ID | Platform | Duration | Status | Verified Output |
|---|---|---|---|---|
| `164962655183` | Linux `arm64` (`ubuntu-24.04-arm`) | `57s` | **`success`** | `99/99`, VM `3/3`, `phase0` `19/19` |
| `164962655146` | Linux `x86_64` (`ubuntu-24.04`) | `1m 50s` | **`success`** | `99/99`, VM `3/3`, `phase0` `19/19`, `clot-desktop` built (headless `rc=2`) |
| `164962655174` | Windows `x86_64` (`windows-latest`) | `2m 4s` | **`success`** | VM `3/3`, `QA-050` `1/1`, `D:\a\_temp\mv-win-smoke available_bytes=235766321152`, `Windows CLI smoke battery passed`, root **`73/99`** (`allowlisted_symlink_enosys=26`), `phase0` **`17/19`** (`allowlisted_symlink_enosys=2`) |
| `164962654865` | macOS `arm64` (`macos-15 APFS`) | `2m 16s` | **`success`** | `99/99`, VM `3/3`, `phase0` `19/19` |

### 44.4 New Findings Opened (`QA-092`–`QA-094`)

- **`QA-092` (`Medium`, `OPEN` — `src/bench_model.blood:190-204,329-337,409-417`):** `bench-model` parsers accept negative timings/rates and silently emit `"eval_tps": null` with `rc=0` on `f64` overflow (`+inf`).
  - *Repro 1 (negative):* Fake `llama-cli` emitting `prompt eval time = -12.5 ms / 10 tokens ( -1.25 ms per token, -800.0 tokens per second)` and `eval time = 500.0 ms / 20 runs ( 25.0 ms per token, -40.0 tokens per second)` exits `rc=0` with `"prompt_eval_tps": -800.0`, `"eval_tps": -40.0`, `"ttft_ms": -12.5`, `"total_ms": 487.5`.
  - *Repro 2 (overflow → schema violation):* Fake `ollama` emitting `eval rate: <400×'9'> tokens/s` exits `rc=0` with `"eval_tps": null` (Blood's `std.json.encode_pretty` encodes non-finite `f64` as `null` despite `BenchModelResult.eval_tps: f64`).
  - *Fix:* Reject non-finite values (`x - x != 0.0`) and negative values (`< 0.0`, and `<= 0.0` for `eval_tps`) in `parse_leading_f64` / `parse_llama_cpp_output` / `parse_ollama_output`, failing with `ClotError.InvalidConfig` (`rc=1`). Add unit tests for negative and overflowing values.
- **`QA-093` (`Medium`, `OPEN` — `src/bench_model.blood:481-485,529-536`):** Leading-`-` option injection for `ollama` positional `--model` (and `--prompt`).
  - *Repro:* `clot bench-model --runtime ollama --model=-h --bin <fake_ollama> --json` invokes `['run', '-h', 'Write a single short sentence about local AI models.', '--verbose']` (`rc=0`).
  - *Fix:* Reject `opts.model.starts_with("-")` for `ollama` (and reject or guard leading-`-` `opts.prompt` since `--verbose` follows positional arguments). Add unit test coverage.
- **`QA-094` (`Low`, `OPEN` — `src/bench_model.blood:491-495,529-536`, `src/cli.blood:221`):** `--tokens` is validated (`1..=4096`) for `ollama` but silently ignored (never passed to `ollama run` and undocumented as `llama-cpp`-only).
  - *Fix:* Document `--tokens` as `llama-cpp`-only in `--help` / `README.md` and emit an explicit stderr warning (or reject non-default `--tokens`) when `--runtime ollama`.

### 44.5 Non-Blocking Informational Notes & Untested Coverage

- **Informational:**
  1. `clot` lint advice rose from `11` (`73bddb8`) to `40` (`8a35d56`), mostly `20` `needless_clone` items in `tests/v050_tests.blood` (all non-blocking `advice lint[...]`).
  2. `src/download.blood:586-591`: `can_resume_meta` permits resume when `head.total_bytes` is `.Some(rt)` and `meta.total_bytes` is `.None` (if `meta.bytes_written <= rt`); full pre-commit digest verification still prevents corrupt commits.
  3. `src/download.blood:872-875`: POSIX `rename_os` remains theoretically subject to TOCTOU with `check_dest_clobber` without `RENAME_NOREPLACE` (consistent with existing Clot modules).
- **Untested Coverage at `8a35d56`:** Live `clot-desktop` GUI on `8a35d56` (`desktop/src/state.blood` had only a 2-line backtick removal, verified by code audit + unit test + build), live real `llama-cli` / `ollama` binary execution (not installed on host; tested via fake argv scripts + `BenchRunner.Fake`), real LAN/Windows `file://` download, and cross-platform live GUI runs (`Linux arm64`, `macOS arm64`, `Windows x86_64`, `x86_64-apple-darwin`).


---

## 45. Independent Re-QA Verification of `QA-092`, `QA-093` & `QA-094` (`b7ef6d6`) — **`PASS`**

- **Candidate Reviewed (frozen):** `feature/v0.5.0` @ `b7ef6d661c70041052c64843a2bfde686c9dc53e` (parent `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`)
- **Toolchain & Store:** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood`, `BLOOD_DB="$HOME/.cache/blood-qa-030"`, `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang"`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `b7ef6d661c70041052c64843a2bfde686c9dc53e`, `target/` cleaned, spotless)
- **Overall Verdict:** **`PASS`** — **`QA-092`, `QA-093`, and `QA-094` are `CLOSED`.** `feature/v0.5.0` is **ready to merge into `agent/dev` once CI run `53268974855` finishes green across all 4 platforms** (at check time: `1/4` completed `success`, `3/4` `in_progress`).

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

### 45.1 Delta & Scope Verification (`8a35d56..b7ef6d6`)

- **Exact changed files (`4 files changed, 258 insertions(+), 35 deletions(-)`):**
  - `README.md` (`+1/-1`)
  - `src/bench_model.blood`
  - `src/cli.blood`
  - `tests/v050_tests.blood` (`+140`)
- **Confirmed untouched:** `package.blood`, `workspace.blood`, `package.lock`, `native/clot_fs_space.c`, `src/download.blood`, and all `desktop/` files.

### 45.2 Local Verification Matrix (`b7ef6d6`)

| Command | Exit Code | Result |
|---|---|---|
| `blood load .` | `0` | `LOAD_OK` |
| `blood check` | `0` | `CHECK_OK` |
| `blood lint clot` | `0` | `LINT_CLOT_OK` (`40` non-blocking advice, unchanged from `8a35d56`) |
| `blood lint clot_desktop` | `0` | `LINT_DESKTOP_OK` (`2` non-blocking advice, unchanged from `8a35d56`) |
| `blood test --timeout 120` | `0` | `ok listed=0 picked=100 executed=100 passed=100 failed=0 skipped=0 refused=0` |
| `blood test --engine vm -k "(VM)"` | `0` | `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` |
| `blood build clot.main --release --opt 3 -o target/clot` | `0` | `2,726,352` B; `--version` → `0.3.2` |

### 45.3 Finding Verification & Adversarial Release CLI Probes (`b7ef6d6`)

All probes ran against the release `target/clot` binary in an isolated `mktemp -d` directory with synthetic fake runtime shell scripts (zero real models, zero host state touched).

- **`QA-092` (`Medium` → `CLOSED`):**
  - `parse_leading_nonneg_f64` (`src/bench_model.blood:215-252`), `parse_duration_ms` (`:272-327`), `require_nonneg_finite` (`:193-200`), `is_finite_f64` (`:189-191`), `is_special_nonfinite_prefix` (`:202-211`), and derived arithmetic guards in `parse_llama_cpp_output` / `parse_ollama_output` (`prompt_eval_tps`, `eval_tps`, `total_ms`) verified:
    - `QA092_llama_neg_prompt` (`-12.5 ms`, `-800.0 tps`): `rc=1` (`parsed prompt eval time must be finite and non-negative`)
    - `QA092_llama_neg_eval_tps` (`-40.0 tps`): `rc=1` (`parsed eval_tps must be finite and non-negative`)
    - `QA092_llama_zero_eval_tps` (`0.0 tps`): `rc=1` (`parsed eval_tps must be finite and greater than 0`)
    - `QA092_llama_neg_ttft_only` (`prompt eval time = -5.0 ms`): `rc=1`
    - `QA092_llama_neg_total` (`total time = -1.0 ms`): `rc=1`
    - `QA092_llama_big400` (`9`*400): `rc=1`
    - `QA092_llama_inf` / `neginf` / `nan` / `1e309`: all `rc=1`
    - `QA092_llama_1e309_ttft`: `rc=1`
    - `QA092_llama_1e308_sum_ovf` (`1e308 ms + 1e308 ms`): `rc=1` (`parsed total_ms must be finite and non-negative`)
    - `QA092_llama_derived_tiny_ms` (`1e-308 ms / 10 runs`): `rc=1` (`parsed eval_tps must be finite and greater than 0`)
    - `QA092_llama_sci_valid` (`1.5e2 ms`, `6.6e1`, `2.0e2 ms`, `5.0e1`): `rc=0`, `ttft_ms: 150.0`, `prompt_eval_tps: 66.0`, `eval_tps: 50.0`, `total_ms: 350.0`
    - `QA092_llama_unit_word_e` (`200.0eval`, `50.0eval`): `rc=0`, `eval_tps: 50.0`, `total_ms: 200.0` (scientific notation does **not** consume unit words starting with `e`)
    - `QA092_ollama_big400` / `QA092_OLLAMA_NEG1E309` / `QA092_ollama_prompt_1e309` / `QA092_ollama_dur_308h` / `QA092_OLLAMA_NEG_DUR`: all `rc=1`
    - `QA092_OLLAMA_ZERO_DUR` (`0s`): `rc=1` (missing/unparseable eval rate)
    - `QA092_ollama_unit_word_e` (`42.5eval/s`): `rc=0`, `eval_tps: 42.5`
    - `QA092_ollama_prompt_derived_ns` (`10^19` tokens / `1ns`): `rc=0`, valid finite `prompt_eval_tps: 1e+28`, `ttft_ms: 1e-6`
  - **Code check:** `ollama` derived `prompt_eval_tps` (`cnt.to_f64() * 1000.0 / ms`) IS wrapped in `require_nonneg_finite` (`:468`), and `ttft_ms` comes directly from validated `prompt_eval_ms` (`:440`).
- **`QA-093` (`Medium` → `CLOSED`):**
  - `run_bench_model` (`src/bench_model.blood:564-575`) rejects `opts.model.trim().starts_with("-")` and `opts.prompt.trim().starts_with("-")` for `ollama` before invoking `BenchRunner`.
  - Release CLI probes: `--model=-h` (`rc=1`), `--model " -h"` (`rc=1`), `--prompt=-x` (`rc=1`), `--prompt " -x"` (`rc=1`).
  - Marker-file probes (`QA093_NO_EXEC_MODEL`, `QA093_NO_EXEC_PROMPT`): `marker_exists=NO` on both (binary never executed).
- **`QA-094` (`Low` → `CLOSED`):**
  - `--help` (`src/cli.blood:221`): documents `--tokens <N>` as `llama-cpp only (1..=4096, default 64; ignored for ollama)`.
  - `README.md:401`: documents `--tokens N` as `` `llama-cpp` only — ignored with a warning on `stderr` for `ollama` ``.
  - `--json bench-model --runtime ollama --model tiny --tokens 128`: `rc=0`, stderr `clot: warning: --tokens is ignored for --runtime ollama (llama-cpp only)`, stdout strictly valid RFC 8259 JSON (`python3 json.load` → `ollama 50.0`).
  - `--json --quiet bench-model --runtime ollama --model tiny --tokens 128`: `rc=0`, warning suppressed, stdout strictly valid RFC 8259 JSON (`ollama 50.0`).
  - `--json bench-model --runtime ollama --model tiny --tokens 64` (default): `rc=0`, no warning.
  - Non-JSON `bench-model --runtime ollama --model tiny --tokens 128`: `rc=0`, warning emitted on stderr.

### 45.4 CI Run `53268974855` (`feature/v0.5.0` @ `b7ef6d6`) — Status Snapshot

At QA completion time (not polled indefinitely): **`in_progress`** (`1/4` completed `success`, `3/4` `in_progress`).

| Job ID | Platform | Status | Conclusion |
|---|---|---|---|
| `164964906462` | Linux `arm64` (`ubuntu-24.04-arm`) | `completed` | **`success`** |
| `164964906723` | macOS `arm64` (`macos-15 APFS`) | `in_progress` | — |
| `164964906758` | Linux `x86_64` (`ubuntu-24.04`) | `in_progress` | — |
| `164964906772` | Windows `x86_64` (`windows-latest`) | `in_progress` | — |

### 45.5 Non-Blocking Informational Notes & Untested Coverage

- **Informational (non-blocking):**
  1. `QA092_llama_neg_zero_ttft`: `prompt eval time = -0.0 ms` emits valid finite IEEE 754 `"ttft_ms": -0.0` (`rc=0`; `eval_tps` of `0.0`/`-0.0` is properly rejected by `<= 0.0`).
  2. `QA092_ollama_prompt_derived_1e-308s` & `QA092_ollama_dur_1e309s`: `parse_duration_ms` intentionally parses Go duration syntax (non-scientific), so `1e-308s`/`1e309s` fall back to `.None` (`null` optional field) while `eval_tps` remains valid finite `50.0`.
  3. `QA-094` warning is emitted in `src/cli.blood:611` after `run_bench_model` succeeds and checks `tokens != DEFAULT_TOKENS`, so an explicit `--tokens 64` is indistinguishable from the default.
- **Untested Coverage at `b7ef6d6`:** Completion of the 3 still-running CI jobs in `53268974855` (macOS `arm64`, Linux `x86_64`, Windows `x86_64`), real `llama-cli`/`ollama` binaries (not installed on host), live `clot-desktop` GUI (unchanged since `8a35d56` / `73bddb8`), and `x86_64-apple-darwin`.
