# Clot Architectural Decision Records (`docs/DECISIONS.md`)

This document captures the foundational architectural decisions made during Phase 0 research and `v0.1.0` implementation, along with their trade-offs and codebase references.

---

## ADR-001: Pin Blood `0.0.25` and Zero External Package Dependencies (`std`-Only Offline Resilience)

**Status:** Accepted  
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
