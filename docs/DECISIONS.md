# Clot Architectural Decision Records (`docs/DECISIONS.md`)

This document captures the foundational architectural decisions made during Phase 0 research and `v0.1.0` implementation, along with their trade-offs and codebase references.

---

## ADR-001: Pin Blood `0.0.25` and Zero External Package Dependencies (`std`-Only Offline Resilience)

**Status:** Accepted *(superseded in part by `ADR-010` for `StorageInfo.Host` disk-space queries and by `ADR-012` for Blood `0.0.30`)*  
**Date:** 2026-12-28

### Context
- `ORIGINAL_REQUEST.md` (`R1`) requires writing Clot entirely in Blood with a pinned compiler version and no silent language substitution.
- In the development and build environment, `github.com` DNS is unreachable, and Blood's precompiled `std-store` (`~/.blood/toolchains/v0.0.25/std-store`) bundles `std` modules (`std.sys`, `std.hash`, `std.crypto`, `std.bytes`, `std.json`, `cli`, `std.tasks`, `std.sim`, `std.r#test`, `std.Tape`, `std.perf`) without external `pkg/*` packages (`gguf`, `walk`, `verify`, etc.).
- Phase 0 Topic 5 also evaluated `ffi: Ffi { symbols: ["statvfs"] }` for disk capacity queries: while `statvfs` compiled on Linux `x86_64`, `struct statvfs` has ABI-fragile field widths across OSes (`fsblkcnt_t` is 8 bytes on Linux `x86_64` vs 4 bytes on Darwin, absent on Windows).

### Decision
1. Pin `toolchain: "0.0.25"` (`store vintage #e480e909`) in `package.blood` and `phase0/package.blood`.
2. Build Clot with **zero external `pkg/*` dependencies** and **zero FFI symbols** (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`), implementing GGUF parsing, iterative directory walking, fault injection, and discovery directly over `std`.
3. Implement `StorageInfo.Host` (`src/fs.blood`, mirrored in `phase0/src/fs_ops.blood`) using `std.sys.Process.run` with **zero FFI**: `df -Pk --` on Unix and `powershell.exe` / `pwsh` (`[System.IO.DriveInfo]` with a strictly ASCII-validated `'A'..'Z'` drive letter) on Windows (`QA-050`, `QA-059` Option A), with a graceful `available: false` fallback instead of `statvfs` / `GetDiskFreeSpaceExW` C-struct FFI. Replacing these subprocesses with a native `std` API or scoped FFI is tracked in GitHub Issue #3 (`v0.4.0+`).

### Alternatives Considered
- *Adding external `pkg/*` via `blood pkg add`:* Impossible in offline builds and introduces external supply-chain surface.
- *Adding `statvfs` / `GetDiskFreeSpaceExW` FFI in `package.blood`:* Couples the build to OS-specific C struct offsets / ABI linkage and breaks zero-FFI pure-Blood source portability (deferred for evaluation in `v0.4.0+` via Issue #3).
- *Removing disk-space subprocesses and returning `available: false`:* Breaks pre-flight capacity checks for `move`, `storage`, and `doctor`.

### Consequences
- **Positive:** 100% offline reproducible builds; single self-contained zero-FFI Blood codebase; accurate disk capacity on both Unix and Windows (no Scoop `df.exe` EFI-volume bug).
- **Negative:** We maintain our own GGUF parser (`src/gguf.blood`) and traversal (`src/fs.blood`), and Clot is **zero FFI, not zero external OS tools at runtime**: `StorageInfo.Host` invokes `df -Pk --` on Unix or `powershell.exe`/`pwsh` on Windows solely for disk-space queries (mitigated by `StorageInfo.Fixed` in tests and `available: false` fallback).

---

## ADR-002: Typed `std.sys.Fs` Effects + `FaultFs` Forwarding Layer + `SimFs` Crash Simulation

**Status:** Accepted  
**Date:** 2026-12-28

### Context
Clot must test permission errors, broken symlinks, symlink loops, `ENOSPC`, `EIO`, `EXDEV`, mid-scan file mutation, and unexpected process termination deterministically without corrupting host filesystems or relying on fragile `chmod 000` / root-only tricks.

### Decision
1. Require **every** filesystem operation below `src/main.blood` to declare `needs { std.sys.Fs }` (never calling raw `std.os` filesystem paths directly).
2. Implement `FaultFs` (`src/fs.blood`) as a forwarding layer over `std.sys.Fs` (`pub layer FaultFs(move state: Shared<Mutex<FaultState>>): std.sys.Fs needs { std.sys.Fs } { ... .. }`) that intercepts both high-level path ops and low-level `*_os`/fd ops (`open_mode_os`, `rename_os`, `remove_os`, `stat_os`, `stat_follow_os`, `read_some_max`, `read_at`, `write_all`, `sync`, `sync_dir_os`), plus `FaultKind.MutateOnRead` for mid-scan race injection.
3. Combine `std.sys.MemFs` for fast in-memory parity tests, `std.sys.SimFs` (`SimDisk()`, `SimFsFaults`) + `std.sim.sim_fs_cut_sweep` (`VaultIndexCutTarget` in `tests/index_crash_tests.blood`) for exhaustive crash-cut testing, and `std.r#test.TempDir` (`Host`) for real POSIX behavior (non-UTF-8 entries, sparse 2 GiB files, `PoolTasks`).

### Alternatives Considered
- *Mocking filesystem traits via ad-hoc wrapper structs:* Would bypass `std.sys.Fs.write_durable`, `write_atomic`, and `copy_file` unless all stdlib helpers were reimplemented.
- *Host-only temp-dir tests:* Cannot deterministically inject `EIO`/`ENOSPC` inside `write_durable` or sweep every power-loss edge.

### Consequences
- **Positive:** 100% of `std.sys.Fs` calls — including stdlib `AtomicFile` internals — pass through `FaultFs` and `SimFs`.
- **Negative:** Layer implementations must carefully intercept all `*_os` variants used by `AtomicFile` and omit `from {}` on layer method signatures (documented in `docs/BLOOD-RESEARCH.md`).

---

## ADR-003: Two-Phase Deduplication (Identity Collapse -> Size -> Partial XXH64 Prefilter -> Mandatory Streaming BLAKE3 + Live `stat` Freshness)

**Status:** Accepted  
**Date:** 2026-12-28

### Context
AI model files routinely span gigabytes. Reading every file twice or loading entire files into memory is prohibitively slow and risks OOM, yet relying on file size or partial hashes alone risks catastrophic false-positive duplicate claims (especially across quantized variants or files that differ only in middle tensor blocks). Additionally, files may be modified concurrently while a scan or dedup runs.

### Decision
Implement a 5-stage pipeline in `src/dedup.blood` (`find_duplicates`) and `src/hash.blood`:
1. **Identity Collapse:** Collapse paths sharing `FileIdentity.key()` (`dev`, `inode_high`, `inode_low`) into `HardLinkedGroup` (`0` recoverable bytes) so existing hard links are never double-counted or misclassified as duplicates.
2. **Size Grouping:** Skip `0`-byte files and unique-size singletons without reading file contents.
3. **XXH64 Partial Prefilter (`compute_prefilter_xxh64`):** Hash full file if `<= 192 KiB`, or three `64 KiB` windows (head, mid, tail) via `Fs.read_at` plus `u64` length tag. Prefilters **only** eliminate non-matching candidates and **never** declare files identical.
4. **Mandatory Full Streaming BLAKE3 + Live `stat` Freshness:** Candidates surviving prefiltering must have a verified full streaming BLAKE3 digest (`1 MiB` reusable `Bytes` buffer, `0` loop allocations, parallelized via `hash_candidates_parallel`). Cached `blake3` entries in `VaultIndex` are reused **only** if a live `Fs.stat_follow_os` check matches `size_bytes`, `modified_ns`, `changed_ns`, and `FileIdKey`.
5. **Mid-Scan Mutation Guard:** `compute_full_hashes_with_buf` compares `pre_stat` (`stat_fd`), `post_stat` (`stat_fd`), and `stat_follow_os` before/after streaming. Any mismatch fails with `ClotError.FileChangedMidScan`, which `find_duplicates` and `run_scan` record per-file in `diagnostics` (`skipped_changed_files`) without aborting sibling files or caching stale hashes.

### Alternatives Considered
- *Full-file hashing of every discovered file:* Wastes I/O on unique-size models.
- *Declaring duplicates from head/mid/tail partial hashes alone:* Unsafe; explicitly refuted by `tests/hash_dedup_tests.blood` (`M1 negative control: identical XXH64 prefilter windows rejected by full BLAKE3`).

### Consequences
- **Positive:** `O(CHUNK_SIZE)` (`1 MiB`) RAM per worker, near-zero I/O on unique models, zero false positives, and TOCTOU resilience.
- **Negative:** Requires two passes over prefilter-colliding files (`192 KiB` prefilter + full BLAKE3) when no cached index digest exists, and relies on Blood's pre-alpha unaudited `std.hash.Blake3` (integrity/content-ID only, not cryptographic guarantees).

---

## ADR-004: Streaming GGUF v1/v2/v3 Parser with Direct Key Matching (Avoiding HashDoS & Viral `Random` Effect)

**Status:** Accepted  
**Date:** 2026-12-28

### Context
GGUF files contain arbitrary untrusted metadata keys and huge token arrays (`tokenizer.ggml.tokens` with 32K–256K+ strings) followed by multi-gigabyte tensor payloads. Blood's `std.Map` and `std.Set` use an unseeded hash function (vulnerable to HashDoS on untrusted keys), whereas `std.SecureMap.new` introduces a viral `needs { std.sys.Random }` effect across parsing functions (which would also disqualify pure slice parsing from `needs`-free `blood bench` and pure VM tests).

### Decision
In `src/gguf.blood`:
1. Stream headers, KV metadata, and tensor tables through a bounded `64 KiB` `StreamReader` window (`Fs.open(ReadNonBlock)` + `Fs.stat_fd` regular-file check + `Fs.read_at`), never calling `Fs.read` on the file.
2. Match the ~10 target metadata keys directly during streaming (`general.architecture`, `general.name`, `general.file_type`, `general.alignment`, `<arch>.{context_length,embedding_length,block_count,attention.head_count,attention.head_count_kv}`, `tokenizer.ggml.tokens`) using a small bounded `PendingArchKv` `Vec` (max 32) for out-of-order keys — **avoiding inserting untrusted keys into any `Map`**.
3. Skip fixed-width scalar arrays in `O(1)` and stream-skip `STRING`/nested `ARRAY` payloads iteratively (`SkipFrame` stack bounded by `MAX_NESTED_DEPTH = 16`, `MAX_ARRAY_SKIP_BYTES = 64 MiB`, `MAX_METADATA_BYTES = 128 MiB`) without allocating token strings.
4. Separate the core parser over a `GgufSource` service (`FileGgufSource` for files; `DummyGgufSource` for pure `[u8]` `parse_gguf_bytes`), keeping `parse_gguf_bytes` `needs`-free.

### Alternatives Considered
- *Materializing all GGUF KVs into `std.SecureMap`:* Wastes memory on unused metadata, exposes `Random` effect virally, and blocks `needs`-free `blood bench` microbenchmarks.
- *Materializing all KVs into unseeded `std.Map`:* Vulnerable to collision-flooding HashDoS on crafted GGUF files.

### Consequences
- **Positive:** Immune to KV HashDoS, constant-bounded memory even on multi-GiB GGUF files, pure `parse_gguf_bytes` benchmarkable and fuzzable under `std.Tape` (VM).
- **Negative:** Inspecting arbitrary non-standard GGUF KV keys beyond Clot's target schema requires extending the direct key matcher in `src/gguf.blood`.

---

## ADR-005: Atomic Durable JSON Index (`O_EXCL` Temp + Ordered Sync + Advisory Sibling Lock with Virtual-FS Fallback)

**Status:** Accepted  
**Date:** 2026-12-28

### Context
Clot's index (`index.json`) caches discovered roots, model identities, GGUF summaries, and hashes. An interrupted write or concurrent `scan` must never leave a truncated or partially overwritten `index.json`, and corrupt indexes must be surfaced explicitly rather than silently discarded.

### Decision
In `src/index.blood`:
1. Persist `VaultIndex` (`schema_version = 1`) as pretty-printed RFC 8259 JSON (`std.json.encode_pretty`) for human inspectability and straightforward external QA auditing.
2. Wrap writes in an exclusive sibling advisory lock (`<index_path>.lock` via `Fs.with_lock(..., FlockMode.Exclusive)`), falling back cleanly **only** when the underlying FS layer reports `ENOTSUP`, `ENOSYS`, or `Invalid` (e.g., `MemFs` / `SimFs`).
3. Write via `std.sys.Fs.write_durable(..., SyncMode.Ordered)` (`O_EXCL` sibling temp file -> write -> flush -> atomic rename -> parent dir sync).
4. On load (`load_index`), fail with `ClotError.IndexCorrupt` on empty/truncated/bad-UTF-8/wrong-schema files (directing users to `clot scan --rebuild`) and provide `find_stale_temp_files` / `cleanup_stale_temp_files` to detect and clean interrupted write artifacts.

### Alternatives Considered
- *SQLite or custom binary index:* Adds FFI/C dependency (`bsqlite`) or obscures index state from manual inspection, violating `ADR-001`.
- *Unordered `write_atomic` without `SyncMode.Ordered` or locking:* Risks torn visibility across crashes or concurrent writer races.

### Consequences
- **Positive:** Crash-safe atomic updates proven via `sim_fs_cut_sweep` (`VaultIndexCutTarget`), human-auditable state, and explicit corruption diagnostics in `doctor`.
- **Negative:** JSON encoding/decoding scales linearly with total indexed entries (sufficient for thousands of local models; benchmarked in `tests/bench_tests.blood` and `scripts/bench.sh`).

---

## ADR-006: Deferring Mutating `share` and `move` Until Post-QA `v0.2.0`

**Status:** Accepted  
**Date:** 2026-12-28

### Context
Model weights are multi-gigabyte user assets often managed by external runtimes (Ollama manifests/blobs, Hugging Face snapshot symlinks/locks, LM Studio folders, llama.cpp split shards). Mutating user directories before the core discovery, hashing, GGUF, and crash-recovery primitives undergo external QA and security review poses unacceptable data-loss risk — especially on a pre-alpha `0.0.25` language runtime.

### Decision
1. Restrict `v0.1.0` strictly to read-only and analytical commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`), writing only Clot's own config/index/lock files.
2. Research and document the full safety boundaries (`FileIdentity.dev` checks, Ollama/HF immutability rules, `EXDEV` copy+verify+atomic-commit protocol, and rollback tokens) in `docs/ARCHITECTURE.md` §7 and `docs/ROADMAP.md` §2, deferring implementation of `share` and `move` to `v0.2.0` after external QA sign-off.

### Alternatives Considered
- *Shipping `share` and `move` in `v0.1.0`:* Violates `ORIGINAL_REQUEST.md` (`R2`) and increases blast radius prior to QA review.

### Consequences
- **Positive:** Zero risk of `v0.1.0` corrupting or deleting user model files; simpler security audit surface for initial release.
- **Negative:** Storage reclamation (`duplicates`) is advisory-only in `v0.1.0` until `v0.2.0` ships.

---

## ADR-007: Per-Scan Directory `Fs.resolve` Caching and Canonical-Path Consolidation (`v0.1.x`)

**Status:** Accepted  
**Date:** 2026-12-29

### Context
During `v0.1.x` QA follow-up and performance analysis on `agent/dev` (`63a14b2` / `origin/agent/qa` `e928b0d`), three related defects and bottlenecks surfaced in `src/discover.blood`:
1. **`PERF-1` (`realpath` syscall overhead):** `add_consolidated_entry` called `std.sys.Fs.resolve(entry.path)` for every regular file (`resolved_path: .None`), and `extract_hf_blob_sha256` called `std.sys.Fs.resolve(raw_blobs_dir)` for every Hugging Face snapshot symlink, causing `O(files)` `realpath` syscalls during multi-thousand-file scans.
2. **`QA-033` (Double-symlink-to-hardlinks consolidation loss):** `EntryRegistry.by_symlink_inode` collapsed distinct symlinks `s1 -> hl1` and `s2 -> hl2` (where `hl1` and `hl2` are distinct hard-linked paths sharing an inode) into `s1` before `hl2` was registered, dropping `extra_engines` (e.g., `["LlamaCpp"]`) when `hl2` was later discovered under a regular root.
3. **`QA-031` (Structured `model_name` clobbering):** `promote_regular_over_symlink` unconditionally overwrote `existing.model_name` whenever `incoming.model_name` was non-empty, replacing structured `Ollama` (`ns/model`), `LmStudio` (`publisher/repo`), and `HuggingFace` (`org/repo`) names with a raw filename stem when `Custom` or `LlamaCpp` later discovered the regular backing file.

### Decision
In `src/discover.blood`:
1. **Per-scan directory `Fs.resolve` caching (`PERF-1`):**
   - Add `dir_resolve_cache: std.SecureMap<str, str>` to `EntryRegistry`, strictly scoped to a single `discover_models` invocation (never persisted globally or reused across scans).
   - `resolve_dir_cached(mut reg, dir_path)` returns cached resolutions from `reg.dir_resolve_cache` and inserts **only** `.Ok(resolved)` outcomes (never caching transient `Fs.resolve` errors).
   - `resolve_regular_path_cached(mut reg, path)` falls back directly to `std.sys.Fs.resolve(path)` when `path` is empty, `"/"`, contains `".."`, or has an empty/`"."`/`".."` leaf (preserving exact POSIX `symlink/..` semantics). Otherwise it resolves `parent` via `resolve_dir_cached` and joins `leaf`. When `resolve_dir_cached` fails with `ENOTSUP` or `ENOSYS` (`is_resolve_unsupported`, e.g., `MemFs`), it returns `path.clone()` directly rather than issuing a redundant second `Fs.resolve(path)` per file; on other errors it falls back to `std.sys.Fs.resolve(path)`.
   - `extract_hf_blob_sha256` calls `resolve_dir_cached(mut reg, raw_blobs_dir)` so `<repo>/blobs` is resolved at most once per Hugging Face repository instead of once per snapshot symlink.
2. **Strict `(by_path, by_canon)` consolidation (`QA-033`):**
   - Remove `by_symlink_inode` from `EntryRegistry` and `add_consolidated_entry`.
   - Consolidate entries strictly by normalized path (`by_path`) and canonical resolved path (`by_canon`). Symlinks reaching the same canonical target (including through symlinked directories) still consolidate via `by_canon`, while symlinks targeting distinct hard-linked regular files (`s1 -> hl1`, `s2 -> hl2`) register separate `by_canon` entries and preserve `extra_engines` on both `hl1` and `hl2`. Physical inode deduplication remains the responsibility of `dedup.find_duplicates` (`HardLinkedGroup`, `0` recoverable bytes).
3. **Structured `model_name` preservation (`QA-031`):**
   - Add `has_structured_model_name(eng)` (`Ollama | LmStudio | HuggingFace`).
   - In `promote_regular_over_symlink`, preserve `existing.model_name` when `!existing.model_name.is_empty() && has_structured_model_name(old_engine) && !has_structured_model_name(incoming.engine)`, while keeping regular filename-stem promotion when a `LlamaCpp` symlink is promoted over by a `Custom` regular file.

### Alternatives Considered
- *Global or cross-scan `Fs.resolve` cache:* Rejected because directory symlinks can change between scans, creating stale canonicalization hazards.
- *Skipping `Fs.resolve` completely for regular files:* Rejected because regular files inside a symlinked parent directory must still resolve to the same `norm_canon` as symlinks or direct scans of the canonical directory.
- *Retaining `by_symlink_inode` with multi-index lists:* Unnecessary complexity; canonical path consolidation `(by_path, by_canon)` matches actual symlink target identity directly and keeps hard-link accounting in `dedup.find_duplicates`.

### Consequences
- **Positive:** Reduces regular-file canonicalization from `O(files)` to `O(dirs)` `Fs.resolve` calls without sacrificing symlinked-parent correctness or cross-scan freshness; preserves structured engine names and `extra_engines` across double-symlink-to-hardlink topologies.
- **Negative:** Within a single `discover_models` call, mid-scan external replacement of a directory symlink already resolved in `dir_resolve_cache` uses the scan-start directory resolution; `..` paths intentionally bypass the cache to preserve POSIX traversal semantics.

---

## ADR-008: Pure-`std.sys.Fs` Mutating Protocol (`v0.2.0`), Rollback WAL Isolation, and `QA-024` CoW Extent Findings

**Status:** Accepted  
**Date:** 2026-12-29

### Context
With `v0.1.x` approved for release (`agent/dev` `3951b94`, `origin/agent/qa` `2f318e5` including external macOS Sequoia `QA-023` sign-off), Phase 2 (`v0.2.0`) implements `clot share`, `clot rollback`, and `clot move` per `docs/ARCHITECTURE.md` §7. Checking Blood `0.0.25` `std` APIs surfaced four concrete design constraints:
1. `std.sys.Fs` omits `fchmod`/`chmod` (`std.os.fchmod` requires `std.os.Libc`, which is not granted in `package.blood` `caps` and would bypass `FaultFs`/`SimFs`).
2. `std.os` omits `EMLINK` (standard errno `31` on both Linux and Darwin).
3. `std.sys.Stat` and `std.sys.Fs` expose no `st_blocks`, APFS `getattrlist`, or Linux `FIEMAP` extent-sharing metadata (`QA-024`).
4. On POSIX, staging/unlinking a hard link (`<dup>.clot-bak-*` or `<dup>.clot-link-*`) bumps `ctime` (`changed_ns`) on **both** `dup` and `canon`, which would cause subsequent `dedup.find_duplicates` runs against the index to report `file_changed_mid_scan` if `index.json` were not refreshed.

### Decision
1. **100% `std.sys.Fs` mutation path:** All `share`, `rollback`, and `move` mutations run strictly through `std.sys.Fs` (`open_mode_os`, `write_all`, `sync`, `sync_dir_os`, `link_os`, `symlink`, `rename_os`, `remove_os`, `write_durable`), keeping `FaultFs` and `SimFs` `sim_fs_cut_sweep` airtight. When aliasing an immutable Ollama/HF blob into a writable engine (`--allow-mutable-alias`), Clot checks `Stat.mode` and warns explicitly if writable bits (`0o222`) are set instead of calling raw `std.os.fchmod`.
2. **`FaultOp.Link` & `EMLINK_ERRNO = 31`:** Add `EMLINK_ERRNO = 31` and `FaultKind.{Emlink, Exists}` plus `FaultOp.Link` (still matched by `FaultOp.Write` for backward compatibility) in `src/fs.blood` so Phase C `link_os` faults can be injected without colliding with Phase A temp-file writes.
3. **Preview-by-default & isolated rollback WAL:** Both `share` and `move` default to `--dry-run` and require explicit `--apply` or `--yes`. Rollback WAL records (`rollback/<tx_id>.json`, `schema_version = 1`) are stored adjacent to the active index path (`resolve_rollback_dir`), ensuring `--index`, `CLOT_INDEX`, `XDG_STATE_HOME`, and `Env.Test` never touch real host state. Transaction IDs are restricted to 1..128 ASCII `[A-Za-z0-9_-]` characters.
4. **Refresh both `canon` and `dup` metadata after hard-link staging:** `run_share` and `run_rollback` pass both `canon.path` and `dup.path` to `refresh_index_paths` after commit, rollback, and any post-`link_os` cleanup failure so `index.json` stays consistent with kernel `ctime`/`nlink`.
5. **Keep `QA-024` as `logical_upper_bound`:** Without C-struct FFI or upstream Blood `std` support for `st_blocks`/APFS/FIEMAP, exact CoW clone extent accounting remains unimplemented; `recoverable_bytes_mode: "logical_upper_bound"` remains honestly reported.

### Consequences
- **Positive:** Zero FFI or `Libc` escape hatches; deterministic `FaultFs` + `SimFs` cut-sweep coverage for every mutating path; safe retries after transient `EXDEV`/`EMLINK`/`EPERM`/`EIO` failures without rescanning.
- **Negative:** Clot warns rather than `chmod`-locking writable Ollama/HF blobs on `--allow-mutable-alias`, and `logical_upper_bound` remains an upper bound on CoW filesystems (APFS/Btrfs/ZFS).

---

## ADR-009: `v0.3.0` Pure-Blood Format Inspectors, `config` Subcommand, Bounded Polling `--watch`, and Deferred Downloads / Inference Runner

**Status:** Accepted  
**Date:** 2026-12-29

### Context
With `v0.2.0` (`share`, `rollback`, `move`) passing independent QA on `x86_64-unknown-linux-gnu` (`origin/agent/qa` @ `b4970fa`, `QA-035`–`QA-041` closed; macOS Sequoia APFS smoke test still pending before tagging `v0.2.0`), Phase 3 (`v0.3.0`) expands format inspection and workflow ergonomics strictly within Blood `0.0.25` `std` (zero external `pkg/*` deps, zero FFI).

### Decision
1. **Bounded zero-copy format inspectors (`src/formats.blood`):**
   - **Safetensors:** Read only the 8-byte LE prefix and JSON header (`<= 64 MiB`), validate strict UTF-8 and RFC 8259 via `std.json.Cursor` (no HashDoS `Map`), check `shape * dtype` byte sizes with overflow-checked math, reject overlapping tensor spans and header JSON trailing bytes, and report dtype breakdown + params + memory estimate. *(Resolved `QA-048`, `2026-12-30`: binary trailing bytes past the highest tensor `data_offsets` end are intentionally accepted/ignored so padded and sparse Safetensors files continue to inspect cleanly without false rejections.)*
   - **ONNX:** Implement a bounded iterative protobuf wire decoder over an `OnnxSource` service (`FileOnnxSource` using `64 KiB` `read_at` windows + offset skipping; `DummyOnnxSource` for pure slice `parse_onnx_bytes`), extracting IR/model version, producer, opsets, graph counts, and initializer metadata without loading tensor payloads into RAM.
   - **MLX / Safetensors package directories:** Parse `config.json` and `model.safetensors.index.json` (rejecting traversal filenames in `weight_map` with `SafetyRefused`), detect missing shards, reuse `gguf.estimate_memory_with_file_size` for exact GQA KV cache when architecture metadata is present, and set `mlx_qualified = true` **only** when `.mlx` files, `quantization.bits`, or explicit MLX metadata are present (never from `.safetensors` alone).
   - **Backward-compatible `inspect` dispatch:** Keep `InspectResult.gguf` non-optional for existing callers/QA scripts (adding optional `@std.Json(omit_empty) shard_group` for split-shard GGUF aggregation), while `run_inspect_any` in `src/ops.blood` dispatches `.safetensors`, `.onnx`, and package directories to their own clean JSON structs.
2. **Atomic `clot config` (`init`, `show`, `add-dir`, `validate`):** Reuse `acquire_index_lock` and `Fs.write_durable(..., SyncMode.Ordered)` via `index.save_config`, enforcing `schema_version = 1`, overwrite refusal without `--force`, normalized path deduplication, and explicit validation warnings/errors.
3. **Cross-platform bounded polling `--watch` (`scan --watch`, `verify --watch`):** Use `std.sys.Signals` (`SIGINT`/`SIGTERM` via `Signals.open` + `Signals.wait`) with configurable `--interval-ms` and `--max-cycles` instead of platform-specific `std.sys.pal_watch_*` bindings. `scan --watch` compares a lightweight metadata fingerprint before re-scanning/rewriting `index.json`, keeping unmodified inodes un-hashed and avoiding lock churn.
4. **Honest deferral of downloads, inference runner, and cross-arch CI:**
   - **Resumable verified HTTP/TLS downloads:** Although `std.sys.Net.Live`, `std.sys.Dns.Live`, and `std.sys.TlsRoots.Live` exist inside `std.sys.Host`, building an audited HTTP/1.1 + TLS 1.3 client over raw sockets with unaudited `std.crypto` exceeds the pure-`std` `v0.3.0` scope and requires a dedicated ADR. Remains deferred.
   - **User-facing inference benchmarks:** Requires a dedicated runtime-adapter ADR (`llama.cpp` / Ollama process runner boundary). Dev microbenchmarks (`blood bench`, `scripts/bench.sh`) remain active.
   - **Cross-arch CI:** `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin`, `x86_64-apple-darwin`, and Windows runners / Apple SDK sysroots remain external dependencies.

### Consequences
- **Positive:** Broad format inspection (GGUF single & split-shard, Safetensors, ONNX, MLX packages), atomic config management, and signal-safe watch mode — all 100% pure Blood `0.0.25` `std`, testable under `MemFs`, `FaultFs`, and `Signals.Test`.
- **Negative:** Polling `--watch` uses bounded interval wakeups rather than kernel push notifications (`inotify`/`FSEvents`); HTTP/TLS downloads and inference benchmarking remain deferred to a future ADR.

---

## ADR-010: Replace Disk-Space Subprocesses (`df` / PowerShell) with Scoped C11 Shim FFI vs. Native `std` (Issue #3)

**Status:** Accepted (`feature/v0.5.0` Slice 2 — explicit user approval `2027-01-02`, Blood `v0.0.30`; `phase0/` remains zero-FFI archive)  
**Date:** 2026-12-30 *(approved & implemented `2027-01-02`)*  
**Tracks:** [Issue #3](https://github.com/LegioN2004/Clot/issues/3) (`v0.5.0` Slice 2)

### Context
- Under `ADR-001`, Clot `v0.1.0`–`v0.3.2` uses zero FFI and invokes OS subprocesses exclusively inside `StorageInfo.Host` (`src/fs.blood:1059-1111`, mirrored in `phase0/src/fs_ops.blood:247-279`):
  - `df -Pk -- <target>` on Unix (`~2–10 ms` per unique volume).
  - `powershell.exe` / `pwsh` (`[System.IO.DriveInfo]::new('<L>:\')`) on Windows (`~150–400 ms` startup per unique volume; avoids Scoop `uutils-coreutils` `df.exe` EFI-volume bug from `QA-050`).
- **Source audit (`rg` across `src/`):** `std.sys.Process` is **not used anywhere else** in the root Clot application — `StorageInfo.Host` is its sole consumer.
- **Current limitations of the subprocess approach:**
  1. **Latency & ergonomics:** `150–400 ms` PowerShell cold start per unique Windows volume on `storage`, `doctor`, and `move`.
  2. **Enterprise policy sensitivity:** Restricted Windows environments (AppLocker, WDAC, Constrained Language Mode) can block or slow `powershell.exe` / `pwsh`, forcing `available: false` and degrading `move` pre-flight capacity checks.
  3. **Incomplete Windows path coverage:** `win_drive_letter` (`src/fs.blood:1020-1034`) only extracts ASCII `'A'..'Z'` drive roots, so UNC shares (`\\srv\share\...`) and NTFS mounted-folder / junction volumes (e.g., `C:\mnt\vol2`) cannot resolve accurately via `[System.IO.DriveInfo]` and fall through to `df.exe`.
  4. **Over-broad capability grant:** `package.blood` must keep `caps: [..., .Process, ...]` solely for disk-space queries.
- **Upstream Blood check (`v0.0.25`–`v0.0.28`):** Release notes for `anomalyco/blood` `v0.0.26`, `v0.0.27`, and `v0.0.28` (`2026-12-30`) show **no** native cross-platform disk-space / `statvfs` / `GetDiskFreeSpaceExW` API added to `std.sys.Fs` or `std.sys.Stat`.
- **Blood FFI capability (`blood guide ffi`):** `package.blood` supports `ffi: Ffi { symbols: ["clot_disk_space"], common: Link { c_sources: ["native/clot_fs_space.c"], ... } }`. Clang 16+ is already a mandatory build prerequisite for native Blood binaries (`lld-link` + Clang on Windows), so compiling a tiny C11 source file requires **zero external libraries**, **zero network fetches**, **zero `Ffi.archives`**, and **zero `std.os.Libc`**.

### Options Evaluated

| Option | Summary | FFI / `caps` Impact | Key Trade-Offs |
|---|---|---|---|
| **A. Wait for native Blood `std` API** | Keep `df -Pk --` and PowerShell `DriveInfo` until upstream Blood adds volume capacity to `std.sys.Fs`. | Zero FFI; keeps `.Process`. | Cleanest long-term purity, but no upstream ETA as of `v0.0.28`; keeps Windows latency, AppLocker sensitivity, and UNC/mount-point gaps. |
| **B. Direct Blood FFI to `statvfs` / `GetDiskFreeSpaceExW`** | Bind raw OS symbols directly in Blood via `extern service`. | Adds FFI (`symbols: ["statvfs", "GetDiskFreeSpaceExW"]`); drops `.Process`. | **Rejected** (same rationale as `ADR-001` / `docs/BLOOD-RESEARCH.md` Topic 5): `struct statvfs` ABI offsets differ across Linux `x86_64` / `arm64` / Darwin (`fsblkcnt_t` width), and Windows requires UTF-16 `LPCWSTR` conversion in Blood. |
| **C. Single-symbol C11 shim (`native/clot_fs_space.c`)** *(Recommended if approving FFI)* | Wrap `statvfs` (POSIX) and `GetDiskFreeSpaceExW` (Win32) behind one flat, overflow-checked C11 function compiled directly via `Ffi.common.c_sources`. | Tightly scoped FFI (`1` symbol: `clot_disk_space`); **drops `.Process`** from `package.blood` `caps`. | `< 0.01 ms` per query, zero C struct layout exposure in Blood, full UNC/`\\?\`/NTFS mount-point support, removes subprocess spawning entirely, offline-reproducible. Costs ~45 lines of audited C11 and relaxes the strict zero-FFI rule. |

### Decision (Option C — Accepted & Implemented)
Replace subprocess execution inside `StorageInfo.Host` with a single-symbol C11 shim while keeping `StorageInfo.Fixed` unchanged:

1. **Minimal C ABI (`native/clot_fs_space.c`, C11):**
   ```c
   // Returns 0 on success (writes total/free/available byte counts).
   // Returns non-zero errno / Win32 error code on failure (never allocates, never spawns processes).
   int32_t clot_disk_space(
       const uint8_t *path_utf8,
       size_t path_len,
       uint64_t *total_bytes,
       uint64_t *free_bytes,
       uint64_t *available_bytes
   );
   ```
   - **POSIX (`#if !defined(_WIN32)`):** Rejects NULL, zero-length, embedded NULs, and paths `>= PATH_MAX` (floor `4096`); calls `statvfs(buf, &st)` with `EINTR` retry; selects `unit = st.f_frsize ? st.f_frsize : st.f_bsize`; computes `total = st.f_blocks * unit`, `free = st.f_bfree * unit`, `available = st.f_bavail * unit` using overflow-checked multiplication (`clot_mul_u64`).
   - **Windows (`#if defined(_WIN32)`):** Defines `WIN32_LEAN_AND_MEAN`, `NOMINMAX`, `UNICODE`, `_UNICODE`, omits `<wchar.h>` (avoids Clang `<intrin.h>` `__asm__` on MSVC x86 per Blood PR `#13413`); rejects NULL, zero-length, embedded NULs, and length overflows; converts UTF-8 to UTF-16 via `MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, ...)` into a bounded `4096`-`wchar_t` stack buffer; calls `GetDiskFreeSpaceExW(wpath, &avail, &total, &free)` (`kernel32.dll`, already linked on Win32); handles drive paths, `\\?\` extended-length paths, UNC shares, and NTFS mounted folders / junctions natively.
   - **Security guarantees:** Zero shell/process execution, zero dynamic memory allocation, zero global mutable state (thread-safe), strict NUL-byte rejection (both Blood pre-check and C `memchr`), strict overflow checks, and `WIN32_LEAN_AND_MEAN`.
2. **Manifest & Blood boundary:**
   - Added `ffi: Ffi { symbols: ["clot_disk_space"], common: Link { c_sources: ["native/clot_fs_space.c"], c_flags: ["-std=c11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-command-line-argument"] } }` to root `package.blood` (zero external libraries, zero `Ffi.archives`, zero `std.os.Libc`; `-Wno-unused-command-line-argument` keeps `-Werror` strict on C code while tolerating wrapper scripts like `wgpu-clang` that inject `-L`/`-Wl,-rpath` during `-c` compiles).
   - Added `allow_ffi: true` on `Dep { name: "clot", ... }` in `desktop/package.blood`.
   - **`.Process` capability finding on Blood `v0.0.30`:** Although zero `std.sys.Process` calls remain anywhere in `src/`, `desktop/`, or `tests/`, Blood `0.0.30`'s `std.sys.Signals.Live` (used by `scan --watch` / `verify --watch`) carries `needs { std.sys.Process }` because the `Cap` enum has no `.Signals` variant yet. Root `package.blood` and `desktop/package.blood` therefore retain `.Process` **solely** for `std.sys.Signals.Live` until upstream Blood introduces a `.Signals` capability variant.
   - Declared `pub shareable extern service DiskSpaceSys { fn clot_disk_space(...) -> i32 = "clot_disk_space" }` in `src/fs.blood` (zero `std.os.Libc`, zero `std.Unsafe`, zero raw pointer arithmetic — `[u8]` slice + scalar `mut u64` outputs).
   - Kept `pub shareable service StorageInfo` and `StorageInfo.Fixed` **unchanged** so `MemFs`, `FaultFs`, `SimFs`, and all existing tests remain isolated and deterministic.
   - Updated `find_existing_ancestor` to fast-path existing paths verbatim (preserving Win32 `\\?\` and UNC prefixes), reject embedded NULs before walking up, and handle Windows drive roots (`C:/`) and UNC roots without falling through to `/`.
   - Retained `win_drive_letter` (used by `find_existing_ancestor` and `QA-057` tests); removed dead `run_powershell_driveinfo`, `parse_df_pk_line`, `parse_win_driveinfo_line`, `split_ws_tokens`, and `is_capacity_pct_token`.
3. **Explicit non-goals & scope boundaries:**
   - **Keep `phase0/` zero-FFI:** Leave `phase0/package.blood` unchanged as the historical zero-FFI feasibility archive.
   - **Do not bundle `QA-024` CoW extent accounting:** `st_blocks` / APFS `getattrlist` / Linux `FIEMAP` belong in a separate ADR if ever requested, keeping `clot_disk_space` strictly single-purpose and easy to audit.
   - **Release versions unchanged (`0.3.2` CLI / `0.4.0` desktop)** until the `v0.5.0` release decision.

### Implementation & Verification Gates (If Approved)
1. **Verify VM compatibility:** Confirm `blood test --engine vm -k "(VM)"` still passes with `ffi:` declared in `package.blood` (no VM test calls `StorageInfo.Host`).
2. **Verify `blood check` / `blood lint` / `caps`:** Confirm zero `std.sys.Process` references remain and `.Process` is removed from `package.blood`.
3. **Cross-platform CI proof (all 4 runners):**
   - Linux `x86_64` & `arm64`, macOS `arm64` (APFS): positive `total`/`free`/`available` matching `df -Pk` within rounding, plus nonexistent-child ancestor fallback, dash-prefixed directory (`-dir`), spaces, Unicode, and embedded-NUL rejection (`available: false`).
   - Windows `x86_64` (NTFS): positive `total`/`free`/`available` matching `DriveInfo` on `C:\`, `\\?\C:\...`, spaces/Unicode, and nonexistent nested path under `C:\`; confirm **zero** `powershell.exe` / `df.exe` invocations and measure latency improvement (`< 1 ms` vs `150–400 ms`).
4. **Docs update:** Revise `ADR-001` status note (superseded in part by `ADR-010`), update `AGENTS.md` §1.3, `README.md`, `docs/ROADMAP.md`, and close [Issue #3](https://github.com/LegioN2004/Clot/issues/3) after QA sign-off.
5. **Fallback if CI reveals toolchain friction:** If Blood `0.0.25` Windows `c_sources` compilation hits a compiler bug, hold Option C until Blood `v0.0.28+` evaluation and keep Option A intact with zero regressions.

### Consequences (If Option C Approved)
- **Positive:** Eliminates all runtime subprocess spawning (`df`, `powershell.exe`, `pwsh`); drops `.Process` capability (stronger least-privilege security posture); cuts Windows capacity query latency by ~1000×; fixes UNC, `\\?\`, and NTFS mounted-folder volume reporting; preserves 100% offline reproducible builds and `StorageInfo.Fixed` test isolation.
- **Negative:** Relaxes the strict zero-FFI rule with one ~45-line C11 source file (`native/clot_fs_space.c`) requiring C-level audit on review (mitigated by single-symbol scope, zero heap allocation, strict `-Wall -Wextra -Werror`, and zero third-party deps).

---

## ADR-011: Native Desktop GUI Using Blood First-Party UI Library (`v0.4.0`) — Narrowly Scoped Frontend Dependency & FFI Exception

**Status:** Accepted (`feature/desktop-gui`, superseding planning-only GUI notes; defers `ADR-010` / Issue #3 after `v0.4.0`)  
**Date:** 2026-12-30  
**Target Milestone:** `v0.4.0` — "Native Desktop GUI — Blood UI"

### Context
- Clot `v0.3.2` (`e69bea5`) delivers a verified single-binary CLI (`clot`) across Linux `x86_64`/`arm64`, macOS `arm64`, and Windows `x86_64`.
- The user authorized native desktop GUI implementation using Blood's own first-party UI library (`pkg/ui` and companions) and explicitly prohibited Electron, Tauri, web apps, local servers, terminal UIs, or foreign-language GUI rewrites.
- `blood pkg add` dry-run checks on Blood `0.0.25` confirmed `ui`, `ui.app`, and `ui.desktop` resolve directly at pinned revision `427981f4d5a5` (`package.lock` verified `12` dependencies) — **no compiler upgrade required**.
- Blood's `pkg add --path` forbids `..` references outside a package root, so sharing live source between `clot` and `clot-desktop` uses a root `workspace.blood` (`members: [".", "desktop"]`, `toolchain: "0.0.25"`).

### Decision
1. **Separate workspace member (`desktop/` -> `clot-desktop`):**
   - Root `package.blood` (`clot` CLI) retains **zero `pkg/*` dependencies and zero FFI**, and its compiled binary links **zero** graphics, Wayland, X11, HarfBuzz, FreeType, DBus, or `wgpu-native` libraries (`ldd target/clot` shows only `libc.so.6`).
   - `desktop/package.blood` (`clot_desktop`, entry `clot_desktop.main`) depends on workspace sibling `clot` (shared core) plus only Blood's first-party UI packages: `ui` (`allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"]`), `ui.app` (`allow_ffi: true`), `ui.desktop` (`allow_ffi: true`), `ui.tokens`, and `motion` — all pinned via `workspace.blood` (`toolchain: "0.0.25"`) and `package.lock`.
2. **Narrowly scoped exception boundary:**
   - Authorizes only the packages listed above, their documented native platform/rendering dependencies (`wgpu-native` v29, Wayland, XCB, xkbcommon, FreeType, HarfBuzz, Fontconfig, DBus on Linux; AppKit/Metal/CoreText on macOS; Win32/D3D12/DirectWrite on Windows), and their required FFI/callbacks.
   - Does **not** authorize unrelated `pkg/*` packages, foreign-language GUI code, or relaxing `clot` core restrictions.
3. **Shared core, zero CLI scraping:**
   - `clot-desktop` invokes typed functions from `clot.{index,discover,dedup,gguf,formats,ops,migrate,fs,model}` directly in background worker tasks and never parses human-readable CLI stdout.
4. **Platform-honest desktop integration (`ui.desktop`):**
   - `ui.desktop` provides native folder pickers on macOS and Windows, and returns `Error.Unsupported` on Linux (`desktop_stub.c`). `clot-desktop` degrades gracefully on Linux with an explicit path input + status note rather than faking a native dialog or bundling external dialog binaries.
5. **Safe shutdown & mutation protocol:**
   - Uses `ui.app.Runner` (`ClosePolicy.Ask` + `QuitPolicy.Ask` + `Shell.on_close` + `Shell.on_quit`) so closing or quitting during a running mutation never abandons unsafe partial work; read-only operations poll cooperative cancellation flags (`Shared<Mutex<WorkerSlot>>`) between worker phases, and the event loop breaks immediately returning `2` when `runner.open_error_count() > 0`.
6. **Headless testing + native verification:**
   - UI state transitions, action dispatch, worker integration, virtualization (`ui.VList`), keyboard/focus, and `ui.lint_layout` run natively in `blood test` via `ui.Scene` + `ui.FakeShell` + `ui.OutlineText`, complemented by Linux `clang-19` build/exit verification. Note: `ui` `0.0.25` exposes file/PNG clipboard helpers only (no text clipboard API), so copy actions show a manual selectable field. Real interactive Linux (with `/usr/local` `wgpu-native` v29), macOS, and Windows desktop testing must be recorded separately without inferring cross-OS pass status.

### Consequences
- **Positive:** 100% Blood application and GUI code; shared safety/guardrail/WAL core; `clot` CLI stays strictly zero-FFI and headless-buildable; exact reproducible dependency lock (`package.lock`).
- **Negative:** Root `workspace.blood` requires `toolchain` moved out of root `package.blood`, and Linux native GUI builds require `clang-19`, `wgpu-native` v29, and X11/Wayland/text dev packages (macOS/Windows interactive verification remains external).

---

## ADR-012: Controlled Blood `0.0.25` → `0.0.30` Toolchain Migration & Dependency Cleanup (`v0.5.0` Slice 1)

**Status:** Accepted (`feature/v0.5.0`, Slice 1)  
**Date:** `2027-01-02`  
**Target Milestone:** `v0.5.0`

### Context
- On `v0.4.0` (`5da310d`), `workspace.blood` and `phase0/package.blood` pinned Blood `0.0.25` (`store vintage #e480e909`), requiring a `.Git` override solely on `ui.desktop` (`e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`) to pull upstream PR `#13413` (dropping `<wchar.h>` in `win/desktop_win.c`).
- Upstream `anomalyco/blood` released `v0.0.30` (`#b47e811c`, `store vintage #0a10e4f8`), which includes PR `#13413` (166 commits behind `v0.0.30`), raises `OLDEST_CHECKOUT_PIN` to `0.0.30`, enforces Clang 18+ / Apple Clang 17+ on non-Windows AArch64, and tightens lent-local / `view_escapes` checks.

### Decision
1. **Migrate workspace & CI to Blood `0.0.30`:**
   - Update `workspace.blood` and `phase0/package.blood` `toolchain: "0.0.25"` → `"0.0.30"`.
   - Update `.github/workflows/ci.yml` `BLOOD_VERSION: "0.0.30"`, pin all 4 verified `SHA256SUMS.txt` digests, and add an explicit Clang major-version floor check (`>= 18` on `linux-arm64`, `>= 17` Apple Clang / `>= 18` upstream Clang on `macos-arm64`).
2. **Drop `ui.desktop` `.Git` override:**
   - Change `desktop/package.blood` `ui.desktop` dependency back to `Dep { name: "ui.desktop", source: .Blood, allow_ffi: true }`.
   - Regenerate `package.lock` with `blood pkg update` so all `12` first-party dependencies lock uniformly to `commit: "c28f09053cb2fdabfd3bd6ee6aa8222ad3614309"` (`refs/tags/v0.0.30`) with zero `.Git` overrides.
3. **Minimal source compatibility fixes:**
   - `desktop/src/main.blood`: migrate `ui.app.Size.new` → `ui.Size.new` (per `blood rewrite --to 0.0.30 --from 0.0.25`).
   - `src/discover.blood` & `src/ops.blood`: drop obsolete `.to_owned()` calls on `u64` scalars returned by `Map.get_view`.
4. **Strict scope boundaries preserved:**
   - Root `package.blood` remains strictly zero-`pkg/*` and zero-FFI (`ADR-010` / Issue `#3` still awaits explicit approval).
   - Release versions (`0.3.2` CLI / `0.4.0` desktop) remain unchanged until the `v0.5.0` release decision.

### Consequences
- **Positive:** Eliminates the last `.Git` dependency override, moves onto the supported `OLDEST_CHECKOUT_PIN` (`0.0.30`), gains `ui` color-emoji fallback and XKB `StateNotify` fixes, and preserves full test/VM/Phase-0/CLI-isolation green status.
- **Negative:** Raises non-Windows AArch64 build requirements to Clang 18+ / Apple Clang 17+. Key `v0.0.25` UI gaps (Linux CJK fallback, X11 legacy `WM_NAME(STRING)`, Linux folder picker, `ui.app` text clipboard, `FieldSpec` Enter submit, macOS `initial_size`) and `std.sys` disk-space / `FIEMAP` gaps remain unchanged in `v0.0.30` (see `docs/BLOOD-RESEARCH.md` §5.6).

---

## ADR-013: Resumable Verified Downloads (`clot download`), Opt-In Inference Benchmarking Adapter (`clot bench-model`), and `QA-024` CoW Status (`v0.5.0` Slice 4)

**Status:** Accepted (`feature/v0.5.0`, Slice 4)  
**Date:** `2027-01-02`  
**Target Milestone:** `v0.5.0`

### Context
- Root `clot` (`package.blood`) deliberately ships **zero external `pkg/*` dependencies** and exactly **one scoped C11 FFI symbol** (`clot_disk_space` in `native/clot_fs_space.c` per `ADR-010`).
- Blood's `pkg/http` and `pkg/tls` packages are explicitly marked **unaudited / pre-alpha** in Blood's skill documentation, and bundling them directly into root `clot` would expand root's supply-chain/security surface and break offline standalone builds.
- Clot retains `.Process` in root `package.blood` `caps` because Blood `0.0.30`'s `std.sys.Signals.Live` requires `needs { std.sys.Process }`.
- Re-checking `std.sys.Stat` on Blood `0.0.30` (`blood show std.sys.Stat`) confirms fields remain `{ kind, len, modified, inode, inode_hi, mode, dev, changed, nlink }` with **no `st_blocks`**, and Linux `FIEMAP`/`statx` or macOS `getattrlist` still require `std.os.Libc` / C FFI outside `ADR-010`.

### Decision
1. **`clot download <SOURCE> <DEST>` (`src/download.blood`):**
   - Implement a crash-consistent staging, resume, capacity-gate, and mandatory pre-commit verification engine behind replaceable service `DownloadTransport`:
     - Staging file `<dest>.clot-part` + durable sidecar `<dest>.clot-part.meta.json` (`source`, `expected_sha256`, `expected_blake3`, `total_bytes`, `etag`, `bytes_written`).
     - Automatic `.clot-part` reset on ETag, `total_bytes`, or expected-digest mismatch, plus `200` mid-resume restart and `416` already-complete handling.
     - Pre-flight capacity gate via `StorageInfo.disk_space` (`remaining_bytes + reserve_bytes`).
     - Mandatory full streaming BLAKE3/SHA-256 check (reusing `clot.hash.compute_full_hashes`, `1 MiB` constant memory) **before** non-clobbering atomic `rename_os` commit (refuses overwrite unless `--force`; refuses missing digest unless `--allow-unverified`; removes staging files on mismatch unless `--keep-part`).
     - Reuses `clot.migrate.{collect_protected_ollama_roots, is_protected_engine_path}` to refuse writes into protected Ollama/HF cache roots, and rejects empty, NUL, `..` traversal, symlink, and directory destinations.
     - `DownloadTransport.Local` supports `file://` URLs directly (airgapped, LAN, mounted storage) and **honestly refuses `http://` / `https://` URLs** (`SafetyRefused`, `rc=1`) explaining root `clot` ships zero unaudited `pkg/http`/`pkg/tls` dependencies — users may fetch `.part` via `curl`/`wget` or wait for a future opt-in TLS adapter ADR.
     - `DownloadTransport.Fake` enables deterministic unit/E2E testing of interruptions, `206` resume, `200` restart, `416` complete, and errors without network access.
   - Zero new `pkg/*` dependencies and zero raw-socket HTTP/TLS implementations.
2. **`clot bench-model` (`src/bench_model.blood`):**
   - Implement an **opt-in external inference benchmarking adapter** (explicitly distinct from developer `blood bench` / `scripts/bench.sh`) behind replaceable service `BenchRunner`:
     - `BenchRunner.Host` executes external `llama-cli` or `ollama` via `std.sys.Process.run` using strict argv `Vec<str>` — **zero shell string interpolation**.
     - `BenchRunner.Fake` (plus `BenchRunner.Disabled` for non-process test harnesses) enables deterministic tests without invoking real runtimes.
     - Pure parsers for `llama.cpp` (`llama_perf_context_print` / `llama_print_timings` / `common_perf_print`) and `ollama run --verbose` emit structured JSON + human text (`runtime`, `runtime_version`, `model`, `prompt_tokens`, `eval_tokens`, `prompt_eval_tps`, `eval_tps`, `ttft_ms`, `total_ms`, `peak_rss_bytes`, `os`, `arch`). `peak_rss_bytes` is strictly `null` (`None`) when not emitted by the runner — never fabricated.
   - Requires zero new `caps` (reuses existing `.Process`) and zero new FFI symbols.
3. **`QA-024` CoW Extent Accounting Status (Retained `logical_upper_bound`):**
   - Re-verified on Blood `0.0.30`: `std.sys.Stat` still lacks `st_blocks`, and `statx`/`FIEMAP`/`getattrlist` require `std.os.Libc` or new C FFI symbols not authorized by `ADR-010`.
   - `native/clot_fs_space.c` and `package.blood` `ffi.symbols` stay strictly `["clot_disk_space"]`. Clot continues reporting `recoverable_bytes_mode: "logical_upper_bound"` until upstream Blood `std` adds block/extent APIs or a dedicated CoW FFI ADR is approved.

### Consequences
- **Positive:** Users gain real crash-consistent, resumable, digest-verified `file://` staging and an opt-in, shell-injection-free `llama-cpp`/`ollama` benchmarking adapter with zero new `pkg/*` deps, zero new FFI symbols, zero new `caps`, and honest zero-fabrication behavior.
- **Negative:** Direct `http://`/`https://` model fetching awaits a future opt-in TLS/HTTP adapter ADR (after `pkg/http`/`pkg/tls` audit or explicit user opt-in); `peak_rss_bytes` stays `null` unless a future runtime reports it; `QA-024` remains `logical_upper_bound` on Blood `0.0.30`.
