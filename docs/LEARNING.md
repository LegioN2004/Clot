# Systems Programming & Blood Guide (`docs/LEARNING.md`)

This guide uses **ModelVault** (`blood 0.0.25`) as a worked systems-programming case study. Every concept below maps directly to real modules, functions, and tests in `/workspace/modelvault` so you can read the code, run the tests, and experiment safely against synthetic fixtures.

---

## 1. Ownership, Borrowing (`view`), and `linear` Types in Blood

Unlike garbage-collected languages or Rust's lifetime-annotated references, Blood `v0.0.25` uses **mode-directed ownership** paired with **linear types** for resources that must never leak silently.

### 1.1 Borrow, `mut`, and `move` Modes
In Blood, function parameters **borrow by default**, while exclusive mutation (`mut`) and ownership transfer (`move`) must be written at **both** the parameter declaration and the call site:

- In `src/hash.blood`:
  ```blood
  pub fn compute_full_hashes_with_buf(
      path: str,
      want_sha256: bool,
      mut buf: std.bytes.Bytes,
  ) -> HashDigest needs { std.sys.Fs } fails { modelvault.model.ModelVaultError }
  ```
  `path` is borrowed (`str`), while `buf` is exclusively borrowed (`mut buf`) so the caller's pre-allocated buffer can be cleared and refilled in place (`compute_full_hashes_with_buf(path, want_sha256, mut buf)?`).
- In `src/discover.blood` (`add_consolidated_entry(mut reg, move entry)`), `move entry` transfers ownership into `reg.entries.push(move entry)` without cloning the struct's strings or vectors.

### 1.2 Zero-Allocation Views (`view str`, `[T]`, `get_view`)
Indexing a collection directly (`v[i]`) traps on out-of-bounds, and `v.get(i)` clones the element. ModelVault avoids unnecessary clones in hot loops using views:
- `src/dedup.blood` (`find_duplicates`): extracts the BLAKE3 hex suffix from `"<size>:<hex>"` as a zero-allocation `view str`:
  ```blood
  let tail: view str = dkey[(colon_idx + 1)..dkey.len()]
  b3_hex = tail.to_owned()
  ```
- `src/fs.blood` (`walk_tree`) and `src/ops.blood`: iterate collections with `listing.entries.get_view(i)` and `idx.entries.get_view(i)`, returning `Option<view T>` without cloning `ModelEntry` structs until needed.

### 1.3 Linear Types: Enforcing Cleanup at Compile Time
A `linear` value in Blood **must be consumed exactly once** along every control-flow path (normal return, early `return`, or `?` error propagation). It cannot be implicitly dropped.

ModelVault handles five linear standard-library types:
1. **`std.os.Fd` (`src/hash.blood`, `src/gguf.blood`):**
   - In `compute_full_hashes_with_buf` (`src/hash.blood`), opening a descriptor is immediately paired with:
     ```blood
     defer std.sys.Fs.close_quiet(move fd)
     ```
     Even if `stat_fd` or `read_some_max` fails via `?`, `defer` executes on exit and consumes `fd`.
   - In `inspect_gguf_file` (`src/gguf.blood`), `fd` is conditionally moved into either `read_bounded_gguf_bytes(move fd, ...)` or `FileGgufSource(move fd, ...)`. Because `fd` cannot be both `defer`-closed *and* moved into a layer, error branches *before* the move (`stat_fd` failure or `!(st.kind is .File)`) explicitly call `std.sys.Fs.close_quiet(move fd)` before failing.
2. **`std.r#test.TempDir` (`tests/*.blood`):**
   - Every host test creates an isolated directory with `TempDir.with_prefix(...)` and schedules `defer std.r#test.TempDir.close_quiet(move tmp)` (using `r#test` because `test` is a keyword in Blood).
3. **`std.sync.Shared<Mutex<T>>` and `std.tasks.Task` (`src/hash.blood`):**
   - In `hash_candidates_parallel`, `cursor = std.sync.Shared.new_mutex<u64>(0)` is an atomically reference-counted linear handle.
   - Each worker `fork { ... }` borrows `cursor`, calls `let c = cursor.share()` **inside** the `fork`, registers `defer std.sync.Shared.release_mutex(move c)`, and pushes each `Task` into a linear vector (`Vec.new_linear`, `push_linear`, `drain_with { move t => t.join_ok() }`).
   - Outside `scope { ... }`, the parent releases its original handle with `std.sync.Shared.release_mutex(move cursor)`.

---

## 2. Typed Effects (`needs` / `fails` / `provide`) and Forwarding Layers

In traditional languages, calling `open()` or `stat()` binds your code directly to the OS kernel. Testing disk-full (`ENOSPC`), permission errors (`EACCES`), or cross-device moves (`EXDEV`) requires mocking wrappers or root setup.

In Blood, capabilities are **first-class typed effects**:
- `needs { std.sys.Fs }` declares that a function performs filesystem I/O without naming a concrete implementation.
- `fails { modelvault.model.ModelVaultError }` declares checked, non-panicking domain errors.
- `provide { ... } { ... }` binds concrete **layers** at the call boundary.

### 2.1 One Codebase, Four Filesystem Backends
In `src/main.blood`, `main()` wires production layers once:
```blood
provide { std.sys.Host, std.tasks.PoolTasks, modelvault.fs.StorageInfo.Host } {
    let args = std.os.args()
    modelvault.cli.run_args(args)
}
```
In `tests/*.blood`, the exact same production functions (`walk_tree`, `find_duplicates`, `inspect_gguf_file`, `save_index`, `modelvault.cli.run_args`) run unchanged under:
- `std.sys.MemFs`: fast in-memory POSIX-like filesystem (even supporting `link_os`, `symlink`, and `FileId`).
- `std.sys.SimFs` + `std.sim.SimDisk()`: simulated block/file disk with fault injection and power-loss cut sweeps.
- `modelvault.fs.FaultFs(move state)`: ModelVault's custom forwarding layer stacked over `MemFs` or `Host`.

### 2.2 Anatomy of a Forwarding Layer (`FaultFs` in `src/fs.blood`)
Look at `FaultFs` in `src/fs.blood`:
```blood
pub layer FaultFs(move state: std.sync.Shared<std.sync.Mutex<FaultState>>): std.sys.Fs needs { std.sys.Fs } {
    fn open(path: str, how: std.sys.OpenHow) -> std.os.Fd fails { std.sys.IoError } {
        maybe_fail(state, path, FaultOp.Open)?
        std.sys.Fs.open(path, how)?
    }
    ...
    ..
}
```
Three critical systems lessons discovered in Phase 0 (`docs/BLOOD-RESEARCH.md`):
1. **`..` forwards unoverridden operations:** Any operation not listed delegates transparently to the outer `std.sys.Fs` provider.
2. **Intercept `*_os` and fd ops, not just string-path ops:** Stdlib helpers like `Fs.write_durable` and `Fs.write_atomic` call `open_mode_os`, `rename_os`, `remove_os`, `stat_os`, `stat_follow_os`, `write_all`, `sync`, and `sync_dir_os`. If `FaultFs` only overrode `open` and `rename`, `write_durable` would bypass fault injection!
3. **Separate metadata ops from `MutateOnRead`:** `check_fault(..., allow_mutate = false)` prevents `stat` or `open` from consuming a `MutateOnRead` rule meant to corrupt payload bytes during `read_some_max` / `read_at`.

### 2.3 Pure Services for Dual Execution (`StorageInfo` & `GgufSource`)
- `StorageInfo` (`src/fs.blood`) is a `pub shareable service`: `StorageInfo.Host` runs `df -Pk` via `std.sys.Process` (zero C FFI), while `StorageInfo.Fixed(space)` returns deterministic capacity in tests (`tests/cli_e2e_tests.blood` tests both healthy and low-disk `doctor` thresholds).
- `GgufSource` (`src/gguf.blood`) decouples byte reading (`FileGgufSource` using `Fs.read_at`) from parsing (`parse_gguf_core`), allowing `parse_gguf_bytes` to provide `DummyGgufSource` and remain completely `needs`-free for `blood bench` and `std.Tape` VM tests.

---

## 3. Bounded Streaming I/O vs. OOM (`Bytes` Reuse, `CHUNK_SIZE`, `READ_WINDOW_BYTES`)

AI model weights range from hundreds of MiB to >100 GiB. Calling `std.sys.Fs.read(path)` allocates a `Vec<u8>` equal to the entire file size — an immediate OOM hazard.

### 3.1 Zero-Allocation Loop Buffer Reuse (`src/hash.blood`)
In `compute_full_hashes_with_buf`:
```blood
loop {
    buf.clear()
    let got = std.sys.Fs.read_some_max(fd, mut buf, CHUNK_SIZE) catch { ... }
    if got == 0 { break }
    b3.update(buf.view_of())
    if want_sha256 {
        s256.update(buf.view_of())
    }
    total_read += got
}
```
Why does `buf.clear()` keep memory `O(CHUNK_SIZE)` (`1 MiB`)?
- `std.bytes.Bytes.with_capacity(CHUNK_SIZE)` allocates one `1 MiB` backing buffer.
- `buf.clear()` resets `len` to `0` while **preserving `capacity`**.
- `tests/hash_dedup_tests.blood` (`M1 concurrent PoolTasks hashing...`) asserts `std.perf.heap_allocs()` delta == `0` across the entire `read_some_max` loop!

### 3.2 Bounded Windowed Random Access (`src/gguf.blood`)
`StreamReader` maintains a `64 KiB` window (`READ_WINDOW_BYTES = 65_536`). When `ensure_window(mut r, needed)` sees `[r.pos, r.pos + needed)` inside `[r.win_start, r.win_start + r.win.len())`, it serves primitives (`read_u32_le`, `read_u64_le`) directly from memory with zero syscalls; when advancing past the window, it clears `r.win` and refills up to `64 KiB` via `Fs.read_at`.

To verify this on multi-gigabyte models without allocating 2 GiB on disk, `tests/gguf_tests.blood` (`M2 sparse multi-GiB GGUF file performs header-only bounded read via FaultFs`) writes a GGUF header, seeks to `2 GiB - 1` with `Fs.write_at`, wraps the call in `FaultFs`, and asserts `intercepted_ops <= 10` — proving the tensor payload is never read.

---

## 4. Filesystem Identity, Symlink Graphs, and TOCTOU Races

### 4.1 `lstat` vs. `stat` and Hard-Link Identity (`FileIdentity`)
- `Fs.stat(path)` performs `lstat` (does **not** follow symlinks: a symlink reports `FileKind.Symlink`).
- `Fs.stat_follow_os(OsPath.from_str(path))` performs `stat` (follows symlinks to the target).
- `FileIdentity` (`src/model.blood`) captures `(dev, inode_low, inode_high, nlink)`. Two directory entries pointing to the same `(dev, inode_low, inode_high)` are **hard links** to the same physical file (`HardLinkedGroup`, `0` recoverable bytes). Notice `FileIdKey` intentionally omits `nlink` because `nlink` can change independently of physical identity and is excluded from map/set keys.
- In `std.sys.MemFs`, `dev == 0` while `inode > 0`, and `Stat.file_id()` still returns `.Some(FileId)`, allowing `tests/hash_dedup_tests.blood` to verify hard-link parity identically on both `MemFs` and `SystemFs`.

### 4.2 Separating Symlink Loops from Symlink DAGs (`walk_tree` in `src/fs.blood`)
A common traversal bug is using a single `visited: Set<FileIdKey>` and emitting a "symlink loop" warning whenever a directory `FileIdKey` is seen twice. That misclassifies valid diamond DAGs (`link_a -> shared/`, `link_b -> shared/`) as loops!

`walk_tree` separates the two concepts cleanly using an explicit stack (`Vec<WalkFrame>`):
- `ancestor_ids: Vec<FileIdKey>` holds **only** the directories on the active path from the root to the current directory (pushed when entering a directory, and popped when its sentinel `WalkFrame { is_exit: true }` is popped). Seeing an `id_key` in `ancestor_ids` (or getting `std.os.ELOOP` from `stat_follow_os`) is a **true cycle** -> emit `symlink_loop` diagnostic.
- `visited_dirs: Set<FileIdKey>` holds **all** directories entered anywhere in the walk. Seeing an `id_key` in `visited_dirs` (but not `ancestor_ids`) is a **DAG alias** -> silently skip without emitting a spurious warning.
- Meanwhile, `Fs.list_lossless` separates valid UTF-8 filenames (`entries`) from invalid byte sequences (`invalid`), so a single malformed filename emits `non_utf8_filename` instead of aborting traversal of healthy siblings.

### 4.3 TOCTOU Defense & Why Partial Hashes Are Never Enough
Files on disk can change *between* directory discovery and hashing, or *during* a multi-chunk read (a Time-Of-Check to Time-Of-Use race):
1. **Prefilter negative control:** `compute_prefilter_xxh64` reads only three `64 KiB` windows (head, middle, tail) on files `> 192 KiB`. As `tests/hash_dedup_tests.blood` (`M1 negative control...`) demonstrates by flipping 1 byte at offset `70_000` (between head and middle windows), two distinct files can share an identical size and identical XXH64 prefilter! Therefore `find_duplicates` uses XXH64 **only to rule out** non-duplicates and requires full streaming BLAKE3 before grouping duplicates.
2. **Mid-scan mutation check:** `compute_full_hashes_with_buf` opens `OpenHow.ReadNonBlock`, records `pre_stat = Fs.stat_fd(fd)` and `pre_follow = Fs.stat_follow_os(path)` before reading, verifies `total_read == pre_stat.len`, and re-checks `post_stat` and `post_follow` after EOF. If the file was truncated, extended, modified, or atomically replaced (`file_id()` changed), it fails with `ModelVaultError.FileChangedMidScan`, which `find_duplicates` isolates per-file (`skipped_changed_files`) so sibling models still process cleanly.
3. **Cache freshness check:** `live_stat_matches_entry` (`src/dedup.blood`) never trusts an indexed `blake3` digest without first verifying live `stat_follow_os` matches `(size_bytes, modified_ns, changed_ns, FileIdKey)`.

---

## 5. Binary Format Hardening & Memory Estimation Trade-Offs (`src/gguf.blood`)

Parsing untrusted binary headers in systems code requires assuming every length prefix, count, string, and offset could be adversarial:

- **Format version nuance:** GGUF v1 encodes `tensor_count`, `kv_count`, string/array lengths, and tensor `dims` as `u32`, whereas v2/v3 encode them as `u64` (while `tensor.offset` is `u64` in all three versions). `read_len` handles this uniformly.
- **Overflow & bounds guards:** Before reading or skipping, `parse_gguf_core` checks `MAX_TENSOR_COUNT` (`262_144`), `MAX_KV_COUNT` (`65_536`), `MAX_STRING_LEN` (`16 MiB`), `MAX_METADATA_BYTES` (`128 MiB`), `GGML_MAX_DIMS` (`4`), `dims[0] % block_elements == 0` for block-quantized `QuantKind`s, and `std.u64.checked_add` / `checked_mul` against `file_size`.
- **Avoiding HashDoS without viral `Random` effects:** Blood's `std.Map` is unseeded, and `std.SecureMap` requires `needs { std.sys.Random }`. By matching the ~10 target keys directly during streaming (with a 32-slot `PendingArchKv` buffer for keys appearing before `general.architecture`) and skipping non-target arrays iteratively (`SkipFrame` bounded by `MAX_NESTED_DEPTH = 16`), `src/gguf.blood` is immune to HashDoS, uses bounded stack/heap, and keeps `parse_gguf_bytes` pure (`needs`-free) for `std.Tape` property fuzzing!
- **Memory estimation transparency (`estimate_memory`):** Computing exact runtime RAM/VRAM requires knowing context length, KV cache dtype, and runtime scratch overhead. When `block_count`, `embedding_length`, and `head_count` are present in GGUF metadata, ModelVault computes the exact GQA-aware KV cache footprint (`2 * L * n_kv * head_dim * kv_dtype_bytes * context_len`); when absent, it falls back to `(weights_bytes / 8) * context_len / 4096` and records `kv_cache_exact: false` alongside `MemoryAssumptions` so downstream tools never mistake a heuristic for exact metadata.

---

## 6. Crash Consistency (`write_durable`, `SimFs`, and Advisory Locks)

Updating `index.json` by opening with `OpenHow.Truncate` and calling `write_all` risks leaving an empty or half-written JSON file if the process is killed (`SIGKILL`) or power is lost mid-write.

### 6.1 Ordered Durable Write (`src/index.blood`)
`save_index` protects `index.json` with two mechanisms:
1. **Concurrency control (`Fs.with_lock`):** Acquires `<index_path>.lock` with `FlockMode.Exclusive` so two concurrent `modelvault scan` processes serialize index updates (falling back cleanly only when virtual layers return `ENOTSUP`, `ENOSYS`, or `Invalid`).
2. **Crash atomicity (`Fs.write_durable(..., SyncMode.Ordered)`):**
   - Creates an exclusive (`O_EXCL`) sibling temp file (`.*.blood-tmp-*`).
   - Writes the complete JSON payload and syncs the file descriptor (`fsync`).
   - Atomically `rename`s the temp file over `index.json`.
   - Syncs the parent directory (`sync_dir_os`) so the directory entry update is durable.

### 6.2 Exhaustive Power-Loss Verification (`SimFs` + `sim_fs_cut_sweep`)
Testing crash recovery on a real disk only checks the lucky non-crash path. In `tests/index_crash_tests.blood`, `VaultIndexCutTarget` implements `std.sim.CutSweepTarget` (`setup` writes `v1`, `run` saves `v2`, `verify` loads `index.json` and asserts `loaded == v1 || loaded == v2`). Calling `std.sim.sim_fs_cut_sweep()` replays `save_index` on `SimDisk()`, cutting power before and after every mutating/sync operation across crash seeds and proving `index.json` is never torn or missing.

---

## 7. Practical Student Exercises

All exercises below can be tested safely using `MemFs`, `FaultFs`, and `std.r#test.TempDir` without touching real host directories:

1. **Exercise 1 — Extend GGUF Metadata Extraction (`src/gguf.blood`, `src/model.blood`, `tests/gguf_tests.blood`):**
   - *Task:* Extract `general.quantization_version` and `tokenizer.ggml.model` (e.g., `"llama"`, `"gpt2"`) during the streaming KV loop in `parse_gguf_core` and expose them on `GgufSummary`.
   - *Verify:* Add assertions to `M2 GGUF v1, v2, and v3...` and verify `M2 property test: Tape random GGUF byte mutations never trap (VM)` still passes under `blood test --engine vm -k "(VM)"`.
2. **Exercise 2 — Mid-Scan Atomic Replacement Test (`src/hash.blood`, `tests/hash_dedup_tests.blood`):**
   - *Task:* Look at how `compute_full_hashes_with_buf` compares `post_follow.file_id()` against `pre_stat.file_id()`. Write a `FaultFs` test or multi-task test where a file is atomically replaced (`write_atomic`) with a **different** payload of the **exact same byte length** between `open` and EOF, confirming `FileChangedMidScan` is raised even when `len` matches.
3. **Exercise 3 — Custom Prefilter Window Experiment (`src/hash.blood`, `tests/hash_dedup_tests.blood`):**
   - *Task:* Explain why `compute_prefilter_xxh64` hashes the `u64` length at the end of the stream. What happens if two files share identical 64 KiB head/mid/tail bytes? Verify via `M1 negative control: identical XXH64 prefilter windows rejected by full BLAKE3` and test a 192 KiB boundary file (`PREFILTER_FULL_THRESHOLD = 196_608` vs `196_609`).
4. **Exercise 4 — Implement a `FaultFs` `EIO` Injection on `sync_dir_os` (`src/fs.blood`, `tests/index_crash_tests.blood`):**
   - *Task:* Add a test in `tests/index_crash_tests.blood` injecting `FaultOp.Sync` -> `FaultKind.Io` after `rename_os` or during `sync`, and observe what `save_index` returns and whether `load_index` still recovers the prior valid `v1` index.
5. **Exercise 5 — Prototype Safe `v0.2.0` `move` with `EXDEV` Fallback (`src/fs.blood`, `phase0/src/fs_ops.blood`):**
   - *Task:* Study `phase0.fs_ops.move_with_exdev_fallback` and `docs/ARCHITECTURE.md` §7.3. Implement a prototype helper in a scratch test that moves a synthetic file across a `FaultFs`-injected `FaultKind.Exdev` on `Rename`, streaming chunks with a `1 MiB` `Bytes` buffer while computing `Blake3` on the fly and verifying source stability (`stat_fd` pre/post) before unlinking the source.
