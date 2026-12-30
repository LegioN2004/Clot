# Clot System Architecture (`docs/ARCHITECTURE.md`)

**Version:** `0.1.0` (Read-Only Core) + Deferred `v0.2.0` Migration Architecture  
**Language & Runtime:** Blood `0.0.25` (`std`-only, zero FFI, single native executable)

---

## 1. High-Level Architecture & Module Graph

Clot is structured as a layered, single-binary CLI with strict separation between pure domain models, effect-polymorphic systems primitives, format/engine adapters, command orchestration, and host effect wiring:

```text
                        +-----------------------------+
                        |       src/main.blood        |
                        | provide { Host, PoolTasks,  |
                        |   StorageInfo.Host }        |
                        +--------------+--------------+
                                       |
                                       v
                        +-----------------------------+
                        |        src/cli.blood        |
                        |  @derive(cli.Command)       |
                        |  RootCli / SubCmd / run_args|
                        +--------------+--------------+
                                       |
                                       v
                        +-----------------------------+
                        |        src/ops.blood        |
                        | scan / list / duplicates /  |
                        | inspect / storage / verify /|
                        | doctor + JSON/human output  |
                        +----+----+----+----+----+----+
                             |    |    |    |    |
            +----------------+    |    |    |    +----------------+
            v                     v    |    v                     v
+-------------------+   +-------------+v+-------------+   +---------------+
|  src/index.blood  |   | src/dedup.b | | src/gguf.b  |   |src/discover.b |
| XDG paths, lock,  |   | hard-link   | | streaming   |   | Ollama, LMS,  |
| write_durable JSON|   | collapse,   | | GGUF v1-v3  |   | HF, llama.cpp,|
+---------+---------+   | size->XXH64 | | + mem est.  |   | custom + merge|
          |             | ->BLAKE3    | +------+------+   +-------+-------+
          |             +------+------+        |                  |
          |                    |               |                  |
          |                    v               |                  |
          |             +-------------+        |                  |
          |             | src/hash.b  |        |                  |
          |             | 1 MiB chunk |        |                  |
          |             | PoolTasks   |        |                  |
          |             +------+------+        |                  |
          |                    |               |                  |
          +--------------------+---------------+------------------+
                               |
                               v
                        +-----------------------------+
                        |        src/fs.blood         |
                        | walk_tree, FaultFs layer,   |
                        | StorageInfo.{Host, Fixed}   |
                        +--------------+--------------+
                                       |
                                       v
                        +-----------------------------+
                        |       src/model.blood       |
                        | Pure domain types, FileId,  |
                        | QuantKind, ClotError  |
                        +-----------------------------+
```

Every module below `src/main.blood` is independent of `std.sys.Host`, allowing the entire CLI, discovery engine, GGUF parser, deduplicator, and index persistence stack to execute identically against real filesystems and virtual/fault-injected filesystems.

---

## 2. Typed Effects & Replaceable Layers

Blood's typed effect system (`needs { ... }` / `provide { ... }`) is the backbone of Clot's testability and safety isolation:

| Effect / Service | Production Layer (`src/main.blood`) | Test / Simulation Layers (`tests/*.blood`) |
|---|---|---|
| `std.sys.Fs` | `std.sys.Host` (`SystemFs`) | `std.sys.MemFs`, `std.sys.SimFs` (`SimDisk()`), `clot.fs.FaultFs` |
| `std.sys.Env` | `std.sys.Host` | `std.sys.Env.Test`, `std.sys.Env.Empty` |
| `std.sys.Stdio` | `std.sys.Host` | `std.sys.Stdio.Capture` |
| `std.sys.Clock` | `std.sys.Host` | `std.sys.Clock.Fixed` |
| `std.tasks.Tasks` | `std.tasks.PoolTasks` (work-stealing) | `std.tasks.Tasks.Deterministic` (single-fiber VM/native) |
| `clot.fs.StorageInfo` | `StorageInfo.Host` (`df -Pk` via `Process`) | `StorageInfo.Fixed(space: DiskSpace)` |
| `clot.gguf.GgufSource` | `FileGgufSource(move fd, path)` | `DummyGgufSource` (for pure slice `parse_gguf_bytes`) |

### `FaultFs` Forwarding Layer (`src/fs.blood`)

`FaultFs` wraps an existing `std.sys.Fs` provider using Blood's `..` delegation syntax:

```text
pub layer FaultFs(move state: Shared<Mutex<FaultState>>): std.sys.Fs needs { std.sys.Fs } { ... .. }
```

Key design invariants verified in Phase 0 (`docs/BLOOD-RESEARCH.md`):
1. **Both high-level and `*_os`/fd operations are intercepted:** `std.sys.Fs.write_durable`, `write_atomic`, and `copy_file` delegate internally to `AtomicFile`, calling `open_mode_os`, `rename_os`, `remove_os`, `stat_os`, `stat_follow_os`, `write_all`, `sync`, and `sync_dir_os`. `FaultFs` intercepts all of them before forwarding via `..`.
2. **`MutateOnRead` isolation:** `check_fault(..., allow_mutate = false)` prevents path/metadata operations from accidentally consuming a `MutateOnRead` rule intended for `read_some_max` / `read_at`.
3. **Zero `from {}` on layer methods:** Layer `fn` signatures omit `from {}` to satisfy Blood `v0.0.25` layer semantics.

---

## 3. Core Subsystem Data Flows

### 3.1 Symlink-Safe Iterative Traversal (`clot.fs.walk_tree`)

Blood `v0.0.25` does not guarantee tail-call elimination, so `walk_tree` replaces OS stack recursion with an explicit `Vec<WalkFrame>` work stack bounded by `WalkOptions { max_depth: 64, max_entries: 1_000_000 }`:

1. **Cycle vs. DAG separation:**
   - `ancestor_ids: Vec<FileIdKey>` tracks only the active path from the root to the current directory (pushed on directory entry; popped when an `is_exit: true` sentinel frame is popped). Encountering a directory `FileIdKey` already in `ancestor_ids` emits `ScanDiagnostic { code: "symlink_loop" }` and skips recursion.
   - `visited_dirs: Set<FileIdKey>` records every directory entered across the walk. Encountering a `FileIdKey` in `visited_dirs` (but not `ancestor_ids`) indicates a valid symlink DAG alias and is silently skipped without a false loop warning.
2. **Non-UTF-8 & error resilience:**
   - Calls `Fs.list_lossless` to inspect `DirListing { entries, invalid }`. Non-UTF-8 entries in `listing.invalid` emit `ScanDiagnostic { code: "non_utf8_filename" }` while valid siblings continue normally.
   - `classify_io_diagnostic` maps `Denied`/`NotPermitted` -> `"permission_denied"`, `NotFound`/`NotDir` -> `"broken_symlink"`, and `std.os.ELOOP` -> `"symlink_loop"` without aborting the traversal.
   - Pushes directory children in reverse order onto `stack` via `pending` so LIFO popping preserves lexicographical directory order.

### 3.2 Engine Discovery & Overlap Consolidation (`clot.discover`)

`resolve_roots` computes candidate roots per `EngineKind` using explicit override precedence (`VaultConfig` -> engine env var -> `$HOME` default, disabled when `use_env_defaults: false` or when explicit `--path` targets are supplied).

| Adapter | Root Resolution | Discovery & Metadata Extraction |
|---|---|---|
| **Ollama** | `config.ollama_dir` -> `OLLAMA_MODELS` -> `$HOME/.ollama/models` | Walks `manifests/**` and `manifests-v2/**` (Ollama `0.40.17+`), parses JSON via `std.json.Cursor` for layer `mediaType == "application/vnd.ollama.image.model"`, resolves `blobs/sha256-<hex>`, sets `expected_sha256`, probes GGUF magic (`probe_gguf_magic`), and emits `Info` diagnostics for unreferenced `blobs/sha256-*`. |
| **LM Studio** | `config.lmstudio_dir` -> `LMSTUDIO_MODELS_DIR` -> `$HOME/.lmstudio/models` (or `.cache/lm-studio/models`) | Walks `.gguf`, `.safetensors`, `.bin`/`.pt`/`.pth`, `.mlx`, extracting `<publisher>/<repo>` as `model_name`. |
| **Hugging Face** | `config.hf_cache_dir` -> `HF_HOME/hub` -> `HUGGINGFACE_HUB_CACHE` -> `$HOME/.cache/huggingface/hub` | Walks `models--<org>--<repo>/snapshots/<rev>/**`, resolves relative snapshot symlinks (`../../blobs/<hash>`), extracts `expected_sha256` when the blob leaf is 64-hex. |
| **llama.cpp** | `config.llamacpp_dir` -> `LLAMA_CACHE` -> `$HOME/.cache/llama.cpp` | Walks `.gguf` files, recognizing split shards (`*-NNNNN-of-MMMMM.gguf`) and multimodal projectors (`mmproj-*.gguf`). |
| **Custom** | `config.custom_dirs` + CLI `--path` | Walks recognized model extensions (plus direct single-file GGUF magic probing). |

`EntryRegistry` (`add_consolidated_entry`) deduplicates entries discovered by multiple adapters:
- Exact normalized paths or symlink-to-canonical-target overlaps merge into `extra_engines` (preserving primary metadata and preventing double-counting).
- Distinct regular hard-linked paths (`is_symlink == false` with different paths sharing an inode) are intentionally kept as separate `ModelEntry` records so `clot.dedup` can identify and account for `HardLinkedGroup` savings.

### 3.3 Two-Phase Streaming Hashing & Deduplication (`src/hash.blood`, `src/dedup.blood`)

```text
Entries
  │
  ├─► Step 1: Hard-link identity collapse (FileIdentity.key() = dev + inode_high + inode_low)
  │           └─► >= 2 paths on same inode => HardLinkedGroup (0 recoverable bytes)
  │
  ├─► Step 2: Size grouping on unique physical files (size_bytes > 0)
  │           └─► Singletons skipped (0 bytes read)
  │
  ├─► Step 3: Partial XXH64 prefilter (compute_prefilter_xxh64)
  │           ├─ <= 192 KiB: full file + u64 len
  │           └─ >  192 KiB: three 64 KiB windows (head, mid, tail) via Fs.read_at + u64 len
  │           └─► Unique prefilters dropped
  │
  ├─► Step 4: Mandatory full streaming verification (compute_full_hashes_with_buf)
  │           ├─ Reuse indexed blake3 ONLY if live stat_follow_os matches (size, mtime, ctime, FileIdKey)
  │           ├─ Otherwise stream 1 MiB chunks (CHUNK_SIZE) via PoolTasks (hash_candidates_parallel)
  │           └─ Pre/post stat_fd + stat_follow_os mismatch => FileChangedMidScan (skipped per-file)
  │
  └─► Step 5: Group by (size_bytes, blake3) => DuplicateGroup, recoverable = (k - 1) * size_bytes
```

**Memory invariant:** Each worker allocates a single `std.bytes.Bytes.with_capacity(CHUNK_SIZE)` (`1 MiB`) and calls `.clear()` between `Fs.read_some_max` calls, maintaining `0` heap allocations inside the streaming read loop regardless of file size.

---

## 4. Streaming GGUF v1/v2/v3 Parser & Memory Estimator (`src/gguf.blood`)

### 4.1 Bounded Windowed Reader

`inspect_gguf_file` opens the target with `OpenHow.ReadNonBlock`, immediately verifies `stat_fd(fd).kind is .File` (preventing hangs on FIFOs or device nodes), and never reads the weight payload:
- Files `<= 64 KiB` (`READ_WINDOW_BYTES`) are bounded-read into memory and parsed via `parse_gguf_bytes`.
- Larger files (including multi-GiB models) provide `FileGgufSource(move fd, path)` and read sequentially through a single `64 KiB` `StreamReader` window backed by `Fs.read_at`.

### 4.2 Hardening & Parsing Pipeline

1. **Magic & version:** Accepts `b"GGUF"` versions `1`, `2`, `3`; rejects `b"FUGG"` and other versions with `ClotError.UnsupportedGguf`. Version `1` uses `u32` for counts, string/array lengths, and tensor dims (with `u64` tensor data offsets); versions `2` and `3` use `u64`.
2. **Adversarial limits:** Enforces `MAX_TENSOR_COUNT = 262_144`, `MAX_KV_COUNT = 65_536`, `MAX_STRING_LEN = 16 MiB`, `MAX_NESTED_DEPTH = 16`, `MAX_ARRAY_SKIP_BYTES = 64 MiB`, `MAX_METADATA_BYTES = 128 MiB` (checked after every KV entry), `MAX_TENSOR_TABLE_BYTES = 128 MiB`, `MAX_ALIGNMENT = 1_048_576` (non-negative power of two), `GGML_MAX_DIMS = 4`, checked arithmetic (`std.u64.checked_add` / `checked_mul`), EOF/alignment bounds (`data_offset + max_tensor_end <= file_size` and `total_tensor_bytes <= file_size - data_offset`), and non-overlapping tensor range validation.
3. **HashDoS-safe direct matching:** Matches target keys directly during streaming (`general.architecture`, `general.name`, `general.file_type`, `general.alignment`, `<arch>.context_length`, `<arch>.embedding_length`, `<arch>.block_count`, `<arch>.attention.head_count`, `<arch>.attention.head_count_kv`, `<arch>.attention.key_length`, `<arch>.attention.value_length`, `tokenizer.ggml.tokens`) without inserting untrusted keys into an unseeded `Map`. Architecture-prefixed keys seen before `general.architecture` are buffered in `pending_arch: Vec<PendingArchKv>` (capped at `1024`) and resolved once the KV loop finishes.
4. **Zero-buffering array skipping:** Fixed-width scalar arrays advance `r.pos` in `O(1)`. `STRING` and nested `ARRAY` values are skipped iteratively with an explicit `Vec<SkipFrame>` stack (`StringSeq` / `ArraySeq`) bounded by `MAX_NESTED_DEPTH = 16`.
5. **Quantization accounting:** `QuantKind` supports 32 GGML types (`F32` through `MXFP4`), validating `dims[0] % block_elements == 0` for block-quantized tensors and aggregating `QuantBucket` breakdowns.

### 4.3 Memory Estimator (`estimate_memory`, `estimate_memory_with_file_size`)

- **Weights (`weights_bytes`):** `data_offset + total_tensor_bytes` (or `max(total_tensor_bytes, file_size)` when on-disk size differs).
- **KV cache (`kv_cache_bytes`):**
  - *Exact GQA formula* (`kv_cache_exact = true`) when `block_count` ($L > 0$), `head_count` ($H > 0$ or explicit key/value dims), `n_kv > 0`, `key_dim > 0`, `val_dim > 0`, and `kv_dtype_bytes > 0`:
    $$\text{kv\_cache\_bytes} = (\text{key\_dim} + \text{val\_dim}) \cdot L \cdot n_{kv} \cdot \text{kv\_dtype\_bytes} \cdot \text{context\_len}$$
    where $n_{kv} = \text{head\_count\_kv} \text{ ?? } H$, $\text{key\_dim} = \text{key\_length} \text{ ?? } \lfloor D / H \rfloor$, $\text{val\_dim} = \text{value\_length} \text{ ?? } \lfloor D / H \rfloor$, and `kv_dtype_bytes` defaults to `2` (F16; `1` for `--kv-bits 8`, `4` for `--kv-bits 32`).
  - *Conservative fallback* (`kv_cache_exact = false`) when attention metadata is absent or zero:
    $$\text{kv\_cache\_bytes} = \frac{\lfloor \text{weights\_bytes} / 8 \rfloor \cdot \text{context\_len}}{4096}$$
    (overflow saturates directly to `u64.MAX` before division).
- **Runtime overhead (`runtime_overhead_bytes`):**
  $$\text{runtime\_overhead\_bytes} = \text{overhead\_base\_bytes} + \left\lfloor \frac{\text{weights\_bytes} \cdot \text{overhead\_pct}}{100} \right\rfloor$$
  (overflow saturates to `u64.MAX` before division). Defaults: `overhead_base_bytes = 256 MiB`, `overhead_pct = 10%`, `batch_size = 512` (validated & recorded for forward compatibility; `v0.1.0` KV cache scales strictly with `context_len`), `context_len = summary.context_length ?? 4096`. Every `MemoryEstimate` embeds `MemoryAssumptions` verbatim.

---

## 5. Persistent Atomic Index & Crash Consistency (`src/index.blood`)

- **Path precedence:** `--index` -> `$CLOT_INDEX` -> `$XDG_STATE_HOME/clot/index.json` -> `$HOME/.local/state/clot/index.json` (and analogous config precedence for `config.json`).
- **Write path (`save_index`):**
  1. Validates `idx.schema_version == 1`.
  2. Ensures parent directory via `Fs.make_dir_all`.
  3. Encodes pretty JSON (`std.json.encode_pretty`) + trailing `\n`.
  4. Acquires an exclusive advisory lock on `<index_path>.lock` via `Fs.lock_path` (`acquire_index_lock` / `release_index_lock`, falling back gracefully only if the FS layer returns `ENOTSUP` or `ENOSYS`). `run_scan` holds this lock across `try_load_index`, stale temp cleanup, discovery, hashing, non-overlapping `--path` merge, and `save_index_unlocked`.
  5. Persists via `Fs.write_durable(norm, bytes, SyncMode.Ordered)`, which creates an `O_EXCL` sibling temporary file, writes all bytes, flushes file data, closes, atomically renames over `index.json`, and flushes the parent directory.
- **Recovery & diagnostics:**
  - `load_index` validates non-emptiness, UTF-8, `Cursor.field("schema_version")`, full `std.json.decode`, and `schema_version == 1`, failing cleanly with `ClotError.IndexCorrupt` (recommending `clot scan --rebuild`) rather than silently overwriting user state or deleting temp artifacts before validation.
  - `find_stale_temp_files` / `cleanup_stale_temp_files` detect leftover `.<index_leaf>.blood-tmp-*`, `<index_leaf>.tmp*`, and `clot-tmp-*` sibling artifacts from interrupted runs while preserving `index.json`, `index.json.lock`, and unrelated user temp files. `cleanup_stale_temp_files` acquires `<index_path>.lock` before unlinking.
  - Verified under `SimFs` `sim_fs_cut_sweep` (`VaultIndexCutTarget` in `tests/index_crash_tests.blood`): across power-loss cuts before and after every mutating/sync edge, either the prior committed index or the new index survives intact.

---

## 6. CLI & Machine-Readable Output Contract (`src/cli.blood`, `src/ops.blood`)

- `@derive(cli.Command)` on `RootCli { json, config, index, quiet, verbose, cmd: SubCmd }` omits `flag: true` on `bool` fields so global flags parse symmetrically both before and after any subcommand.
- **Stream discipline:** `--json` writes strictly valid RFC 8259 JSON (`schema_version: 1` on all 7 result structs) to `stdout`; all human progress and diagnostic messages go to `stderr` (suppressed by `--quiet`).
- **Exit codes:** `0` success (or `doctor` `ok`/`warn`), `1` operational/verification/`doctor` error, `2` CLI usage error (`cli.report`).

---

## 7. Interoperability & Migration Readiness Architecture (Deferred to Post-QA `v0.2.0`)

Per `ORIGINAL_REQUEST.md` (`R2`) and `SPEC.md` §7, mutating `clot share` and `clot move` commands are **deferred until after v0.1.0 passes external QA**, but their safety boundaries and protocols are specified here for `v0.2.0` implementation.

### 7.1 Engine-Specific Safety Boundaries

| Engine | Storage Invariant | `share` Policy | `move` Policy |
|---|---|---|---|
| **Ollama** | Manifest JSON (`manifests/**`) points by `sha256:<hex>` to content-addressed `blobs/sha256-<hex>`. Internal state/manifests expect exact SHA-256 filenames and immutable blob content. | **Read-only source or exact-SHA-256 hard-link target only.** Never mutate Ollama manifests, SQLite/internal state, or link non-matching bytes into `blobs/sha256-*`. | Moving an entire Ollama root requires updating `OLLAMA_MODELS` / config; never relocate individual blobs out from under active manifests without updating root configuration. |
| **Hugging Face Cache** | `snapshots/<rev>/<file>` are relative symlinks (`../../blobs/<hash>`) into `blobs/<hash>`, coordinated with `.locks/`. | **Never mutate `.locks/` or rewrite `blobs/*` in-place.** Flat engines may hard-link or symlink *to* an immutable HF blob after full BLAKE3 + SHA-256 verification. | Move entire `models--<org>--<repo>` cache directory atomically (or cross-FS copy preserving relative snapshot symlinks); never break relative `../../blobs/` targets. |
| **LM Studio** | Hierarchical `<publisher>/<repo>/<file>.gguf`; expects regular files or transparent symlinks/hard links without `.part` download siblings. | Safe for same-FS hard linking or symlink consolidation across duplicate GGUF weights after full BLAKE3 verification (skip if `.part`/`.tmp` sibling exists). | Safe for same-FS `rename_os` or cross-FS `EXDEV` copy+verify+commit of `<publisher>/<repo>/` or individual weight files. |
| **llama.cpp / Custom** | Flat `.gguf` files, split shards (`*-NNNNN-of-MMMMM.gguf`), and `mmproj-*.gguf` projectors. | Safe for same-FS hard linking or symlink consolidation when BLAKE3 matches. | Split shards (`*-NNNNN-of-MMMMM.gguf`) MUST be moved together as a shard group so partial splits are not stranded. |

### 7.2 `clot share` Safe Deduplication Protocol (`v0.2.0`, QA-Hardened)

`clot share` replaces byte-identical physical duplicates (`DuplicateGroup`) with shared storage without breaking engine expectations:

1. **Dry-run by default / explicit confirmation:** Require `--apply` (or `--yes`) to mutate; default or `--dry-run` emits the planned link graph and recoverable bytes.
2. **Symlink, hard-link & `EMLINK` semantics:**
   - Reject symlink targets unless explicitly resolved/opted in (never replace an HF `snapshots/<rev>/...` symlink with a hard link, preserving relative `../../blobs/<hash>` invariants).
   - Check `fs.protected_hardlinks` / `EMLINK` (`EPERM` / `EACCES` / `EMLINK`) errors cleanly and fail without altering either path.
   - Linking immutable Ollama/HF blobs into writable engines MUST warn and enforce read-only permissions (or require `--allow-mutable-alias`) to prevent silent cross-engine corruption.
3. **Same-filesystem check (`FileIdentity.dev`):** Hard links (`Fs.link_os`) require `canonical.identity.dev == duplicate.identity.dev` (and handle `EXDEV` even when `dev` matches on Linux bind mounts/subvolumes). Cross-device duplicates are rejected for hard linking unless `--symlink` is explicitly enabled and compatible with the target engine.
4. **Pre-link full verification:** Re-stat both files (`stat_follow_os`), stream-verify full **BLAKE3** equality (and **SHA-256** when either entry has `expected_sha256`), and abort if either file changed (`FileChangedMidScan`).
5. **Pre-mutation rollback WAL & atomic staging:**
   - **Before mutating `<dup>`:** stage backup link `<dup>.clot-bak-<nonce>` via `Fs.link_os`, `Fs.sync_dir_os`, and durably persist `$XDG_STATE_HOME/clot/rollback/<tx_id>.json` (`status: "prepared"`, original path, canonical path, expected BLAKE3, backup link path) via `write_durable`.
   - Create temporary link `<dup>.clot-link-<nonce>` pointing to the canonical inode (or symlink), `Fs.sync_dir_os`, and atomically `Fs.rename_os` onto `<dup>`, then `Fs.sync_dir_os`.
   - Verify `stat_follow_os(dup).file_id() == canonical.file_id()`, then mark WAL `status: "committed"`.
   - Keep `<dup>.clot-bak-<nonce>` only while `--keep-backup` is requested (for instant inode-swap `clot rollback <tx_id>`); when backup is unlinked during `--prune-backup`/finalization, record `backup_removed: true` so `rollback` transparently falls back to copying from `canonical` after BLAKE3 verification.

### 7.3 `clot move` Cross-Filesystem Migration Protocol (`v0.2.0`, QA-Hardened)

Phase 0 Topic 10 (`phase0/src/fs_ops.blood` `move_with_exdev_fallback`) verified `Fs.rename_os` and `std.os.EXDEV` handling. For production large-model migration in `v0.2.0`:

1. **Pre-flight & symlink/`nlink` checks:**
   - Never silently clobber an existing destination: without `--force`, same-FS moves MUST use `Fs.link_os(src, final_dst)` + `Fs.remove_os(src)` (avoiding `exists` -> `rename_os` TOCTOU races). Only `--force` may use `Fs.rename_os` overwrite.
   - Always handle `std.os.EXDEV` on `link_os`/`rename_os` even when `source.identity.dev == dest_parent.dev` (Linux bind mounts/subvolumes).
   - Explicitly handle symlinks (move link target vs relink vs refuse) and `nlink > 1` hard-linked sources (cross-FS move unlinks one name and duplicates storage unless `--break-hardlink` is confirmed).
   - Group llama.cpp split shards (`*-NNNNN-of-MMMMM.gguf`) into a two-phase multi-shard transaction (unless `--allow-partial-shard` is explicitly set).
2. **Two-phase cross-FS (`EXDEV`) copy + verify + commit protocol:**
   - **Capacity gate:** Query `StorageInfo.disk_space(dest_parent)` and abort cleanly if `available && available_bytes < total_group_bytes + reserve_bytes` (summing all $N$ shards for multi-shard moves).
   - **Phase A — Stage & sync all $N$ files:** For each source file $i \in 1..N$, open `ReadNonBlock`, capture `pre_stat[i] = Fs.stat_fd(src_fd[i])`, stream-copy via a `1 MiB` reusable buffer into an exclusive sibling temp file (`OpenHow.CreateNew`, `O_EXCL`) computing `src_blake3[i]`, flush with `Fs.sync(dst_fd[i], SyncMode.Ordered)`, close `dst_fd[i]`, and **re-read `tmp_dst[i]` from disk** to verify on-disk `dst_blake3[i] == src_blake3[i]` and `dst_len[i] == pre_stat[i].len`.
   - **Phase B — Source stability gate BEFORE any destination rename:** Re-check `post_stat[i] = Fs.stat_fd(src_fd[i])` and `Fs.stat_follow_os(src_path[i])` against `pre_stat[i]` for **all** $N$ files. If ANY source changed mid-transfer (`FileChangedMidScan`), remove all `tmp_dst[i]` staging files, preserve all sources and any existing `final_dst[i]` untouched, and fail cleanly.
   - **Phase C — Commit renames:** Only after Phases A and B pass for all $N$ files, atomically commit each `tmp_dst[i]` -> `final_dst[i]` via `Fs.link_os` (non-`--force`) or `Fs.rename_os` (`--force`), then `Fs.sync_dir_os(dest_parent)`.
   - **Phase D — Final unlink & index update:** Only after Phase C succeeds, unlink each `src_path[i]` (`Fs.remove_os`), sync each source parent dir, and atomically update `VaultIndex` via `save_index`.

---

## 8. Native Desktop GUI Architecture (`v0.4.0`, `desktop/` -> `clot-desktop`, `ADR-011`)

```text
workspace.blood (toolchain: "0.0.25")
  ├── package.blood (clot core + clot CLI — zero pkg/* deps, zero FFI)
  │     └── src/{model,fs,hash,dedup,gguf,formats,discover,index,ops,migrate,cli,main}.blood
  └── desktop/package.blood (clot_desktop -> clot-desktop — Blood UI packages only)
        ├── dep: clot (workspace sibling — direct typed Blood calls, zero stdout parsing)
        ├── deps: ui, ui.app, ui.desktop, ui.tokens, motion (pinned in package.lock)
        └── desktop/src/{main,state,worker,views}.blood
```

### Key Architectural Invariants
1. **CLI independence:** `blood build clot.main --release --opt 3 -o target/clot` links zero GUI or graphics libraries (`libc.so.6` only on Linux) and runs with no display server.
2. **One shared core:** Both `clot` and `clot-desktop` call `clot.{index,discover,dedup,gguf,formats,ops,migrate}` directly and share the exact same config/index paths, sibling advisory locks, Ollama/HF guardrails, rollback WALs, and `logical_upper_bound` reporting.
3. **Non-blocking worker thread (`desktop/src/worker.blood`):**
   - Long operations (scan, verify, duplicates, inspect, share, move, rollback) run on a `std.tasks.PoolTasks` background task holding a `Shared<Mutex<JobChannel>>`.
   - The UI thread polls via `Shell.every("worker_poll", ...)` only while a job is active (zero busy-wait when idle), never blocking frame rendering or interaction.
   - Read-only jobs check a cooperative `cancel_requested` flag between roots/files/chunks; mutating jobs (`share`, `move`, `rollback`) never abort mid-atomic-step or kill a worker thread, instead showing "cancellation pending / finishing safe step".
4. **Mutation safety & stale-preview defense:**
   - Every `share` and `move` starts with a dry-run preview (`dry_run: true`) recording the exact source/destination paths and `FileIdentity` snapshots shown to the user.
   - Applying requires an explicit button click (never row selection or preview open), re-validates paths, file identities, and hashes at execution time through `clot.migrate`, and refuses stale previews when source/destination state changed.
5. **Safe shutdown (`ClosePolicy.Ask` + `Shell.on_close`):**
   - Under `ui.app.Runner` with `QuitPolicy.Ask`, closing the window while idle exits cleanly; closing while a read-only scan runs cancels cooperatively and exits; closing while a mutation is in flight keeps the window open with an explicit warning until the atomic step completes.
6. **Headless testability:** `desktop/tests/*_tests.blood` exercises `draw`/`update` through `ui.Scene` + `ui.FakeShell` + `ui.OutlineText`, plus isolated `TempDir` worker tests, without requiring a display server or touching host model directories.

