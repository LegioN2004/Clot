# ModelVault System Architecture (`docs/ARCHITECTURE.md`)

**Version:** `0.1.0` (Read-Only Core) + Deferred `v0.2.0` Migration Architecture  
**Language & Runtime:** Blood `0.0.25` (`std`-only, zero FFI, single native executable)

---

## 1. High-Level Architecture & Module Graph

ModelVault is structured as a layered, single-binary CLI with strict separation between pure domain models, effect-polymorphic systems primitives, format/engine adapters, command orchestration, and host effect wiring:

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
                        | QuantKind, ModelVaultError  |
                        +-----------------------------+
```

Every module below `src/main.blood` is independent of `std.sys.Host`, allowing the entire CLI, discovery engine, GGUF parser, deduplicator, and index persistence stack to execute identically against real filesystems and virtual/fault-injected filesystems.

---

## 2. Typed Effects & Replaceable Layers

Blood's typed effect system (`needs { ... }` / `provide { ... }`) is the backbone of ModelVault's testability and safety isolation:

| Effect / Service | Production Layer (`src/main.blood`) | Test / Simulation Layers (`tests/*.blood`) |
|---|---|---|
| `std.sys.Fs` | `std.sys.Host` (`SystemFs`) | `std.sys.MemFs`, `std.sys.SimFs` (`SimDisk()`), `modelvault.fs.FaultFs` |
| `std.sys.Env` | `std.sys.Host` | `std.sys.Env.Test`, `std.sys.Env.Empty` |
| `std.sys.Stdio` | `std.sys.Host` | `std.sys.Stdio.Capture` |
| `std.sys.Clock` | `std.sys.Host` | `std.sys.Clock.Fixed` |
| `std.tasks.Tasks` | `std.tasks.PoolTasks` (work-stealing) | `std.tasks.Tasks.Deterministic` (single-fiber VM/native) |
| `modelvault.fs.StorageInfo` | `StorageInfo.Host` (`df -Pk` via `Process`) | `StorageInfo.Fixed(space: DiskSpace)` |
| `modelvault.gguf.GgufSource` | `FileGgufSource(move fd, path)` | `DummyGgufSource` (for pure slice `parse_gguf_bytes`) |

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

### 3.1 Symlink-Safe Iterative Traversal (`modelvault.fs.walk_tree`)

Blood `v0.0.25` does not guarantee tail-call elimination, so `walk_tree` replaces OS stack recursion with an explicit `Vec<WalkFrame>` work stack bounded by `WalkOptions { max_depth: 64, max_entries: 1_000_000 }`:

1. **Cycle vs. DAG separation:**
   - `ancestor_ids: Vec<FileIdKey>` tracks only the active path from the root to the current directory (pushed on directory entry; popped when an `is_exit: true` sentinel frame is popped). Encountering a directory `FileIdKey` already in `ancestor_ids` emits `ScanDiagnostic { code: "symlink_loop" }` and skips recursion.
   - `visited_dirs: Set<FileIdKey>` records every directory entered across the walk. Encountering a `FileIdKey` in `visited_dirs` (but not `ancestor_ids`) indicates a valid symlink DAG alias and is silently skipped without a false loop warning.
2. **Non-UTF-8 & error resilience:**
   - Calls `Fs.list_lossless` to inspect `DirListing { entries, invalid }`. Non-UTF-8 entries in `listing.invalid` emit `ScanDiagnostic { code: "non_utf8_filename" }` while valid siblings continue normally.
   - `classify_io_diagnostic` maps `Denied`/`NotPermitted` -> `"permission_denied"`, `NotFound`/`NotDir` -> `"broken_symlink"`, and `std.os.ELOOP` -> `"symlink_loop"` without aborting the traversal.
   - Pushes directory children in reverse order onto `stack` via `pending` so LIFO popping preserves lexicographical directory order.

### 3.2 Engine Discovery & Overlap Consolidation (`modelvault.discover`)

`resolve_roots` computes candidate roots per `EngineKind` using explicit override precedence (`VaultConfig` -> engine env var -> `$HOME` default, disabled when `use_env_defaults: false` or when explicit `--path` targets are supplied).

| Adapter | Root Resolution | Discovery & Metadata Extraction |
|---|---|---|
| **Ollama** | `config.ollama_dir` -> `OLLAMA_MODELS` -> `$HOME/.ollama/models` | Walks `manifests/**`, parses JSON via `std.json.Cursor` for layer `mediaType == "application/vnd.ollama.image.model"`, resolves `blobs/sha256-<hex>`, sets `expected_sha256`, probes GGUF magic (`probe_gguf_magic`), and emits `Info` diagnostics for unreferenced `blobs/sha256-*`. |
| **LM Studio** | `config.lmstudio_dir` -> `LMSTUDIO_MODELS_DIR` -> `$HOME/.lmstudio/models` (or `.cache/lm-studio/models`) | Walks `.gguf`, `.safetensors`, `.bin`/`.pt`/`.pth`, `.mlx`, extracting `<publisher>/<repo>` as `model_name`. |
| **Hugging Face** | `config.hf_cache_dir` -> `HF_HOME/hub` -> `HUGGINGFACE_HUB_CACHE` -> `$HOME/.cache/huggingface/hub` | Walks `models--<org>--<repo>/snapshots/<rev>/**`, resolves relative snapshot symlinks (`../../blobs/<hash>`), extracts `expected_sha256` when the blob leaf is 64-hex. |
| **llama.cpp** | `config.llamacpp_dir` -> `LLAMA_CACHE` -> `$HOME/.cache/llama.cpp` | Walks `.gguf` files, recognizing split shards (`*-NNNNN-of-MMMMM.gguf`) and multimodal projectors (`mmproj-*.gguf`). |
| **Custom** | `config.custom_dirs` + CLI `--path` | Walks recognized model extensions (plus direct single-file GGUF magic probing). |

`EntryRegistry` (`add_consolidated_entry`) deduplicates entries discovered by multiple adapters:
- Exact normalized paths or symlink-to-canonical-target overlaps merge into `extra_engines` (preserving primary metadata and preventing double-counting).
- Distinct regular hard-linked paths (`is_symlink == false` with different paths sharing an inode) are intentionally kept as separate `ModelEntry` records so `modelvault.dedup` can identify and account for `HardLinkedGroup` savings.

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

1. **Magic & version:** Accepts `b"GGUF"` versions `1`, `2`, `3`; rejects `b"FUGG"` and other versions with `ModelVaultError.UnsupportedGguf`. Version `1` uses `u32` for counts, string/array lengths, and tensor dims (with `u64` tensor data offsets); versions `2` and `3` use `u64`.
2. **Adversarial limits:** Enforces `MAX_TENSOR_COUNT = 262_144`, `MAX_KV_COUNT = 65_536`, `MAX_STRING_LEN = 16 MiB`, `MAX_NESTED_DEPTH = 16`, `MAX_ARRAY_SKIP_BYTES = 64 MiB`, `MAX_METADATA_BYTES = 128 MiB`, `GGML_MAX_DIMS = 4`, checked arithmetic (`std.u64.checked_add` / `checked_mul`), and EOF/alignment bounds (`data_offset + max_tensor_end <= file_size`).
3. **HashDoS-safe direct matching:** Matches target keys directly during streaming (`general.architecture`, `general.name`, `general.file_type`, `general.alignment`, `<arch>.context_length`, `<arch>.embedding_length`, `<arch>.block_count`, `<arch>.attention.head_count`, `<arch>.attention.head_count_kv`, `tokenizer.ggml.tokens`) without inserting untrusted keys into an unseeded `Map`. Architecture-prefixed keys seen before `general.architecture` are buffered in `pending_arch: Vec<PendingArchKv>` (capped at 32) and resolved once the KV loop finishes.
4. **Zero-buffering array skipping:** Fixed-width scalar arrays advance `r.pos` in `O(1)`. `STRING` and nested `ARRAY` values are skipped iteratively with an explicit `Vec<SkipFrame>` stack (`StringSeq` / `ArraySeq`) bounded by `MAX_NESTED_DEPTH = 16`.
5. **Quantization accounting:** `QuantKind` supports 32 GGML types (`F32` through `MXFP4`), validating `dims[0] % block_elements == 0` for block-quantized tensors and aggregating `QuantBucket` breakdowns.

### 4.3 Memory Estimator (`estimate_memory`, `estimate_memory_with_file_size`)

- **Weights (`weights_bytes`):** `data_offset + total_tensor_bytes` (or `max(total_tensor_bytes, file_size)` when on-disk size differs).
- **KV cache (`kv_cache_bytes`):**
  - *Exact GQA formula* (`kv_cache_exact = true`) when `block_count` ($L$), `embedding_length` ($D$), and `head_count` ($H > 0$) are present:
    $$\text{kv\_cache\_bytes} = 2 \cdot L \cdot n_{kv} \cdot \left(\frac{D}{H}\right) \cdot \text{kv\_dtype\_bytes} \cdot \text{context\_len}$$
    where $n_{kv} = \text{head\_count\_kv} \text{ ?? } H$ and `kv_dtype_bytes` defaults to `2` (F16; `1` for `--kv-bits 8`, `4` for `--kv-bits 32`).
  - *Conservative fallback* (`kv_cache_exact = false`) when attention metadata is absent:
    $$\text{kv\_cache\_bytes} = \frac{\lfloor \text{weights\_bytes} / 8 \rfloor \cdot \text{context\_len}}{4096}$$
- **Runtime overhead (`runtime_overhead_bytes`):**
  $$\text{runtime\_overhead\_bytes} = \text{overhead\_base\_bytes} + \left\lfloor \frac{\text{weights\_bytes} \cdot \text{overhead\_pct}}{100} \right\rfloor$$
  Defaults: `overhead_base_bytes = 256 MiB`, `overhead_pct = 10%`, `batch_size = 512`, `context_len = summary.context_length ?? 4096`. Every `MemoryEstimate` embeds `MemoryAssumptions` verbatim.

---

## 5. Persistent Atomic Index & Crash Consistency (`src/index.blood`)

- **Path precedence:** `--index` -> `$MODELVAULT_INDEX` -> `$XDG_STATE_HOME/modelvault/index.json` -> `$HOME/.local/state/modelvault/index.json` (and analogous config precedence for `config.json`).
- **Write path (`save_index`):**
  1. Validates `idx.schema_version == 1`.
  2. Ensures parent directory via `Fs.make_dir_all`.
  3. Encodes pretty JSON (`std.json.encode_pretty`) + trailing `\n`.
  4. Acquires an exclusive advisory lock on `<index_path>.lock` via `Fs.with_lock(..., FlockMode.Exclusive)` (falling back gracefully only if the FS layer returns `ENOTSUP`, `ENOSYS`, or `Invalid`, e.g., on `MemFs`/`SimFs`).
  5. Persists via `Fs.write_durable(norm, bytes, SyncMode.Ordered)`, which creates an `O_EXCL` sibling temporary file, writes all bytes, flushes file data, closes, atomically renames over `index.json`, and flushes the parent directory.
- **Recovery & diagnostics:**
  - `load_index` validates non-emptiness, UTF-8, `Cursor.field("schema_version")`, full `std.json.decode`, and `schema_version == 1`, failing cleanly with `ModelVaultError.IndexCorrupt` (recommending `modelvault scan --rebuild`) rather than silently overwriting user state.
  - `find_stale_temp_files` / `cleanup_stale_temp_files` detect leftover `.*.blood-tmp-*`, `*.tmp`, `*.tmp.*`, `*.tmp-*`, and `tmp-*` sibling artifacts from interrupted runs while preserving `index.json` and `index.json.lock`.
  - Verified under `SimFs` `sim_fs_cut_sweep` (`VaultIndexCutTarget` in `tests/index_crash_tests.blood`): across power-loss cuts before and after every mutating/sync edge, either the prior committed index or the new index survives intact.

---

## 6. CLI & Machine-Readable Output Contract (`src/cli.blood`, `src/ops.blood`)

- `@derive(cli.Command)` on `RootCli { json, config, index, quiet, verbose, cmd: SubCmd }` omits `flag: true` on `bool` fields so global flags parse symmetrically both before and after any subcommand.
- **Stream discipline:** `--json` writes strictly valid RFC 8259 JSON (`schema_version: 1` on all 7 result structs) to `stdout`; all human progress and diagnostic messages go to `stderr` (suppressed by `--quiet`).
- **Exit codes:** `0` success (or `doctor` `ok`/`warn`), `1` operational/verification/`doctor` error, `2` CLI usage error (`cli.report`).

---

## 7. Interoperability & Migration Readiness Architecture (Deferred to Post-QA `v0.2.0`)

Per `ORIGINAL_REQUEST.md` (`R2`) and `SPEC.md` §7, mutating `modelvault share` and `modelvault move` commands are **deferred until after v0.1.0 passes external QA**, but their safety boundaries and protocols are specified here for `v0.2.0` implementation.

### 7.1 Engine-Specific Safety Boundaries

| Engine | Storage Invariant | `share` Policy | `move` Policy |
|---|---|---|---|
| **Ollama** | Manifest JSON (`manifests/**`) points by `sha256:<hex>` to content-addressed `blobs/sha256-<hex>`. Internal state/manifests expect exact SHA-256 filenames and immutable blob content. | **Read-only source or exact-SHA-256 hard-link target only.** Never mutate Ollama manifests, SQLite/internal state, or link non-matching bytes into `blobs/sha256-*`. | Moving an entire Ollama root requires updating `OLLAMA_MODELS` / config; never relocate individual blobs out from under active manifests without updating root configuration. |
| **Hugging Face Cache** | `snapshots/<rev>/<file>` are relative symlinks (`../../blobs/<hash>`) into `blobs/<hash>`, coordinated with `.locks/`. | **Never mutate `.locks/` or rewrite `blobs/*` in-place.** Flat engines may hard-link or symlink *to* an immutable HF blob after full BLAKE3 + SHA-256 verification. | Move entire `models--<org>--<repo>` cache directory atomically (or cross-FS copy preserving relative snapshot symlinks); never break relative `../../blobs/` targets. |
| **LM Studio** | Hierarchical `<publisher>/<repo>/<file>.gguf`; expects regular files or transparent symlinks/hard links without `.part` download siblings. | Safe for same-FS hard linking or symlink consolidation across duplicate GGUF weights after full BLAKE3 verification (skip if `.part`/`.tmp` sibling exists). | Safe for same-FS `rename_os` or cross-FS `EXDEV` copy+verify+commit of `<publisher>/<repo>/` or individual weight files. |
| **llama.cpp / Custom** | Flat `.gguf` files, split shards (`*-NNNNN-of-MMMMM.gguf`), and `mmproj-*.gguf` projectors. | Safe for same-FS hard linking or symlink consolidation when BLAKE3 matches. | Split shards (`*-NNNNN-of-MMMMM.gguf`) MUST be moved together as a shard group so partial splits are not stranded. |

### 7.2 `modelvault share` Safe Deduplication Protocol (`v0.2.0`)

`modelvault share` replaces byte-identical physical duplicates (`DuplicateGroup`) with shared storage without breaking engine expectations:

1. **Dry-run by default / explicit confirmation:** Require `--apply` (or `--yes`) to mutate; default or `--dry-run` emits the planned link graph and recoverable bytes.
2. **Same-filesystem check (`FileIdentity.dev`):** Hard links (`Fs.link_os`) require `canonical.identity.dev == duplicate.identity.dev`. Cross-device duplicates are rejected for hard linking unless `--symlink` is explicitly enabled and compatible with the target engine.
3. **Pre-link full verification:** Re-stat both files (`stat_follow_os`), stream-verify full **BLAKE3** equality (and **SHA-256** when either entry has `expected_sha256`), and abort if either file changed (`FileChangedMidScan`).
4. **Atomic staging & rollback token:**
   - Stage a rollback backup link (`<dup>.mv-bak-<nonce>`) via `Fs.link_os` to preserve the original duplicate inode before unlinking/replacing.
   - Create a temporary link (`<dup>.mv-link-<nonce>`) pointing to the canonical inode (or symlink), `Fs.sync_dir_os`, and atomically `Fs.rename_os` onto `<dup>`.
   - Record a rollback token in `$XDG_STATE_HOME/modelvault/rollback/<tx_id>.json` via `write_durable`, then remove `<dup>.mv-bak-<nonce>` only after verifying `stat_follow_os(dup).file_id() == canonical.file_id()`.

### 7.3 `modelvault move` Cross-Filesystem Migration Protocol (`v0.2.0`)

Phase 0 Topic 10 (`phase0/src/fs_ops.blood` `move_with_exdev_fallback`) verified `Fs.rename_os` and `std.os.EXDEV` handling. For production large-model migration in `v0.2.0`:

1. **Pre-flight checks:**
   - Reject overwriting an existing destination unless `--force` is specified.
   - Reject moving a shard in isolation without its sibling shards unless `--allow-partial-shard` is set.
   - If `source.identity.dev == dest_parent.dev`, execute atomic `Fs.rename_os` + `Fs.sync_dir_os`.
2. **Cross-FS (`EXDEV`) copy + verify + atomic commit protocol:**
   - **Capacity gate:** Query `StorageInfo.disk_space(dest_parent)` and abort cleanly if `available && available_bytes < source.size_bytes + reserve_bytes`.
   - **Source lock/snapshot:** Open source `ReadNonBlock`, capture `pre_stat = Fs.stat_fd(src_fd)`, and compute/stream source `Blake3`.
   - **Exclusive destination staging:** Open destination sibling temp file (`OpenHow.CreateNew`, `O_EXCL`) using a `1 MiB` reusable `Bytes` buffer, streaming chunks while computing destination `Blake3` over bytes actually read/written.
   - **Durability & verification:** `Fs.sync(dst_fd, SyncMode.Ordered)`, close `dst_fd`, re-read destination (or verify written digest == source `Blake3` and `dst_len == pre_stat.len`), atomically `Fs.rename_os(tmp_dst, final_dst)`, and `Fs.sync_dir_os(dest_parent)`.
   - **Source stability gate:** Re-check `post_stat = Fs.stat_fd(src_fd)` and `Fs.stat_follow_os(src_path)` against `pre_stat`. If the source changed mid-transfer (`FileChangedMidScan`), preserve the source, unlink the staged/committed destination if unsafe, and fail cleanly without data loss.
   - **Final unlink & index update:** Only after all checks succeed, unlink source (`Fs.remove_os(src_path)`), sync source parent dir, and atomically update `VaultIndex` via `save_index`.
