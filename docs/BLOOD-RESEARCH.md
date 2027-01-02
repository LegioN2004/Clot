# Blood v0.0.25 Phase 0 Research & Feasibility Report

**Date:** 2026-12-28  
**Pinned Compiler:** `blood 0.0.25 (store vintage #e480e909)` (`/home/dev/.blood/bin/blood`)  
**Host Hardware / OS:** Linux `5.15.167.4-microsoft-standard-WSL2` `x86_64`, AMD Ryzen 5 3500U (8 CPUs), `clang 21.1.8`, `ld.bfd 2.46` (no `github.com` DNS; zero external `pkg/*` dependencies)  
**Experiment Package:** `/workspace/clot/phase0` (`phase0/package.blood`, `phase0/src/*.blood`, `phase0/tests/phase0_tests.blood`)

---

## 1. Executive Summary & Critical Findings for M1–M3

All **19 feasibility topics** in `SPEC.md` §4 were implemented as real, executable Blood `v0.0.25` code under `phase0/` and verified against `blood check`, `blood lint`, `blood test`, `blood test --engine vm`, `blood run`, and `blood build`.

### Key Architectural Decisions Confirmed by Phase 0

1. **Zero-FFI `package.blood` (`StorageInfo.Host` via `df -Pk`):**
   - A probe of `ffi: Ffi { symbols: ["statvfs"] }` with an `extern service` compiled and passed `blood check`, `blood lint`, and native `blood test` on Linux `x86_64`.
   - However, `struct statvfs` has platform-dependent field widths (`sizeof = 112`, `fsblkcnt_t` is 8 bytes on Linux `x86_64` vs 4 bytes on Darwin, and absent on Windows). Keeping root `package.blood` **zero-FFI** (`caps: [.Fs, .Env, .Stdio, .Clock, .Random, .Process, .Scheduler]`) and querying disk space in `StorageInfo.Host` via `std.sys.Process.run` (`df -Pk <path>`) with graceful fallback avoids C struct ABI fragility while keeping Clot 100% pure Blood.
2. **Forwarding `FaultFs` Layer Semantics:**
   - `pub layer FaultFs(move state: Shared<Mutex<FaultState>>): std.sys.Fs needs { std.sys.Fs } { ... .. }` compiles and forwards unimplemented operations cleanly via `..`.
   - **Rule 1 (Omit `from {}`):** Layer operation signatures MUST omit `from {}` even when `std.sys.Fs` declares `from {}` (`open`, `open_mode_os`, `mmap_ro_os`, `mmap_ro_fd`).
   - **Rule 2 (`*_os` Interception):** `Fs.write_atomic`, `Fs.write_durable`, and `Fs.copy_file` delegate to `AtomicFile`, calling `open_mode_os`, `rename_os`, `remove_os`, `stat_os`, and `sync_dir_os` rather than `open`/`rename`/`remove`. Any `FaultFs` layer must intercept both string-path and `*_os`/fd operations.
   - **Rule 3 (Temp-file path behavior on `write_durable`):** `write_durable("/vault/index.json", ...)` opens a sibling temp file (not `"/vault/index.json"`), writes via `write_all(fd, ...)` (no path), syncs via `sync(fd, ...)`, and renames onto `to = "/vault/index.json"` (`rename_os`). Prefix rules on `Open` see the directory prefix (`"/vault/"`), while `Rename` sees the final destination path.
   - **Rule 4 (`MutateOnRead` isolation):** `maybe_fail` must ignore `MutateOnRead` rules (`allow_mutate = false`) so path/metadata reads do not consume a `MutateOnRead` rule meant for `read_some_max`/`read_at`.
3. **Zero-Allocation Streaming I/O & Release Speedup:**
   - Reusing `std.bytes.Bytes` with `.clear()` inside `Fs.read_some_max` loops yields `loop_heap_allocs == 0` (`std.perf.heap_allocs()` delta).
   - `--release --opt 3` increases BLAKE3 throughput by **14x** (`54 MiB/s` in `--dev` -> `758 MiB/s` in `--release --opt 3`) and shrinks the binary from `4.8M` (`--dev`) to `1.5M`.
4. **VM Engine (`--engine vm`) Boundaries:**
   - Pure tests (`T4`, `T18`), `std.Tape` property tests (`T4/18`), and `MemFs + Tasks.Deterministic` (`T13/15`) pass under `--engine vm`.
   - Tests using `Shared.new_mutex` (`FaultFs`), `SimDisk()`/`SimFs`, `Stdio.Capture`, `std.r#test.MemFs.new()`, or `Host` report `refused: host effects require native execution` when forced to `--engine vm`. Default `blood test` auto-routes `Tape` tests to `vm` and native/mutex/`SimFs` tests to `native`, passing **19/19**.
   - `--engine vm` rejects `--show-output` (`--engine vm cannot capture output`).
5. **Typed Effect Boundaries in Tests:**
   - Unlike `main()`, `test "..." { ... }` blocks do not auto-wire `std.sys.Host` layers. Host filesystem tests must explicitly wrap bodies in `provide { std.sys.Host } { ... }`.

---

## 2. Verification Gate Commands & Actual Outputs

### `phase0` Gate (`check`, `lint`, `test`, `run`)

```sh
cd /workspace/clot/phase0
blood check
blood lint
blood test
```

Actual output:
```text
ok: check
ok: 0 lint findings
query-v2 test scope=workspace
phase0.tests.T4/18 property probe on Tape (VM) (depth 0, Direct) vm
  pass cases=8
ok listed=0 picked=19 executed=16 passed=19 failed=0 skipped=0 refused=0 cached=3
```

Actual `blood run` (`--dev`) output:
```text
T1 creation: make_dir_all=true create_dir_exists=true create_new_exists=true trunc=true rwc=true
T2 walk: files=1 dirs=3 symlinks=0 invalid=0 max_depth=3
T3 stream: written=262144 read=262144 read_at=64 loop_allocs=0 cap=65536
T4 binary: magic=GGUF ver=3 tensors=42 load_u64=true trunc=true bad_utf8=true
T5 meta: len=262144 dev=97 ino=1391 nlink=1 mode=33188 df_avail=2004029440
T6/7 links: sym=true follow=true broken=true eloop=true id_match=true nlink=2
T8 hash(8MiB): b3=54MiB/s sha256=1155MiB/s xxh64=2306MiB/s allocs=0
T9 atomic: replace=true durable=true af=true abort=true sym=true
T10 move: same_fs_used_fallback=false
T11 temp: pid=4736 n1=10220570036401616237 n2=5041527445041839980 clean=true
T12 mmap: fd_len=16 os_len=16 empty_ok=true
T13 conc: width=8 par_files=true par_sum=204 flock=true mutex=2
T14 typed: typed-ok
T18 json: rt=true cname=true csize=true bad_off=30
Phase 0 native runner complete.
```

Actual `--release --opt 3` binary output (`phase0-rel`, 1.5M):
```text
T8 hash(8MiB): b3=758MiB/s sha256=878MiB/s xxh64=3006MiB/s allocs=0
T15 memfs: nlink=1 dev=0 mode=0 hl_nlink=2
T17 cli: before=true after=true ctx=true exit=2
```

---

## 3. Detailed Experiments (Topics 1–19)

### Topic 1: File & Directory Creation
- **Module / Test:** `phase0.fs_ops.probe_creation` (`phase0/src/fs_ops.blood`), `T1 creation on SystemFs and MemFs` (`phase0/tests/phase0_tests.blood`)
- **APIs Probed:** `Fs.make_dir_all`, `Fs.create_dir`, `Fs.open` with `OpenHow.{CreateNew, Truncate, ReadWriteCreate}`, `Fs.exists`, `Fs.stat`, `Fs.size`
- **Observed Behavior:**
  - `Fs.make_dir_all` is idempotent on existing directories on both `SystemFs` and `MemFs`.
  - `Fs.create_dir` fails with `IoKind.Exists` when the directory already exists.
  - `OpenHow.CreateNew` enforces `O_CREAT | O_EXCL` and fails `IoKind.Exists` on collision.
  - `OpenHow.Truncate` resets file length to `0` before writing.
  - `OpenHow.ReadWriteCreate` opens an existing file without truncating (`sz == 2`).
- **Limitations:** None. `Fd` is `linear`, requiring `defer Fs.close_quiet(move fd)` when early `?` returns exist.

### Topic 2: Recursive Directory Traversal
- **Module / Test:** `phase0.fs_ops.walk_iterative` (`phase0/src/fs_ops.blood`), `T2 iterative traversal and non-UTF-8 entry via list_lossless`
- **APIs Probed:** `Fs.list_lossless` (`DirListing { entries, invalid }`), `Fs.open_mode_os(OsPath.from_bytes(...))`, iterative `Vec<WalkItem>` stack (`loop`/`while` + `max_depth`)
- **Observed Behavior:**
  - Blood has no guaranteed tail-call elimination (`traps.md`), so an explicit `Vec<WalkItem>` stack avoids stack overflow on deep trees.
  - `SystemFs` returns entries sorted by name; pushing children in reverse onto the LIFO stack preserves lexicographical visit order.
  - Creating a file with raw invalid UTF-8 bytes `[0x62, 0x61, 0x64, 0xFF, 0x2E, 0x67, 0x67, 0x75, 0x66]` via `OsPath` on `SystemFs` yielded `listing.invalid.len() == 1` while `listing.entries` cleanly listed all valid UTF-8 siblings.
- **Limitations:** `MemFs` and `SimFs` are UTF-8-only and inherit empty `invalid` via `list`.

### Topic 3: Streaming Reads & Writes
- **Module / Test:** `phase0.fs_ops.probe_streaming` (`phase0/src/fs_ops.blood`), `T3 streaming reads and writes with zero-alloc buffer reuse`
- **APIs Probed:** `Fs.open`, `Fs.write_all(fd, buf.view_range(0, to_write))`, `Fs.read_some_max(fd, mut rbuf, chunk_size)`, `Fs.read_at`, `std.bytes.Bytes.with_capacity`, `Bytes.clear()`, `std.perf.heap_allocs()`
- **Observed Behavior:**
  - Pre-allocating `rbuf = Bytes.with_capacity(65_536)` and calling `rbuf.clear()` before each `read_some_max` read all `262_144` bytes with `loop_heap_allocs == 0` and final capacity unchanged at `65_536`.
  - `Fs.read_at(fd, mid, 64, mut pbuf)` performs positional `pread` without altering the descriptor cursor.
- **Limitations:** `std.sys.Fs.read_some_max` defaults to `ENOTSUP` on custom layers that do not override it, so `FaultFs` must override `read_some_max` explicitly. Also, `MemFs` / `SimFs` cap a single `read_some_max` read at `min(max_bytes, std.sys.READ_SPARE)`.

### Topic 4: Binary File Parsing
- **Module / Test:** `phase0.parse_hash.probe_binary_reader` (`phase0/src/parse_hash.blood`), `T4 binary reader and UTF-8 validation`, `T4/18 property probe on Tape (VM)`
- **APIs Probed:** `std.bytes.Reader` (`new`, `take`, `u32_le`, `u64_le`, `skip`, `pos`), `std.bytes.load_u64_le`, `std.bytes.to_str`, `std.bytes.validate_utf8`
- **Observed Behavior:**
  - `Reader` methods return `Option<T>`, yielding `.None` cleanly on truncated input (`r.u64_le().is_none()`) without trapping.
  - `std.bytes.validate_utf8` / `std.bytes.to_str` fail cleanly with `std.Malformed` on `[0xFF, 0xFE, 0xFD]`.
  - Note: `blood lint` flags discarding the owned `str` returned by `std.bytes.to_str` (`discarded_allocating_call`); use `std.bytes.validate_utf8` for validation-only checks.

### Topic 5: File Size & Filesystem Metadata (`Stat` + `statvfs` vs `df`)
- **Module / Test:** `phase0.fs_ops.probe_metadata` (`phase0/src/fs_ops.blood`), `T5 metadata and df fallback` + scratch `statvfs` FFI probe
- **APIs Probed:** `Fs.stat` (`lstat`), `Fs.stat_follow_os(OsPath.from_str(...))`, `Fs.stat_fd`, `Stat.{kind, len, dev, inode, inode_hi, nlink, mode, modified, changed}`, `std.sys.Process.run` (`df -Pk`), and scratch `ffi: Ffi { symbols: ["statvfs"] }`
- **Observed Behavior:**
  - On `SystemFs` (`TempDir`): `len=262144 dev=97 ino=1391 nlink=1 mode=33188` (`0100644`).
  - `df -Pk <dir>` returned `df_avail=2004029440` with zero FFI.
  - `statvfs` FFI probe also passed `blood check`/`blood lint`/`blood test` natively on Linux `x86_64` (`sizeof(struct statvfs) == 112`, `f_bsize/f_frsize/f_blocks/f_bfree/f_bavail` at 8-byte offsets `0..32`), but `struct statvfs` differs on Darwin (`fsblkcnt_t` is 4 bytes) and does not exist on Windows.
- **Decision for M1–M3:** Keep root `package.blood` **zero-FFI** and implement `StorageInfo.Host` using `df -Pk` via `std.sys.Process` with graceful `available: false` fallback.

### Topic 6: Symlinks & Hard Links
- **Module / Test:** `phase0.fs_ops.probe_links_and_identity`, `T6 and T7 symlinks, ELOOP, hard links, and FileId on SystemFs and MemFs`
- **APIs Probed:** `Fs.symlink`, `Fs.read_link`, `Fs.link_os`, `Fs.stat` (`lstat`), `Fs.stat_follow_os`
- **Observed Behavior:**
  - Both `SystemFs` and `MemFs` exhibit full parity for:
    - `Fs.stat(sym)` returning `FileKind.Symlink` and `Fs.stat_follow_os(sym)` returning `FileKind.File`.
    - Broken symlinks: `stat` succeeds with `FileKind.Symlink`; `stat_follow_os` fails `IoKind.NotFound`.
    - Symlink loops (`loop_a -> loop_b`, `loop_b -> loop_a`): `stat_follow_os` fails `IoKind.Other { code: std.os.ELOOP }` (`40` on Linux).
    - `Fs.link_os`: creates a hard link; both paths have `nlink == 2`.
- **Limitations:** `Fs.symlink` fails `ENOSYS` on Windows and WASM.

### Topic 7: File Identity & Shared Physical Storage
- **Module / Test:** `phase0.fs_ops.probe_links_and_identity`, `T6 and T7 ...`
- **APIs Probed:** `Stat.file_id()` -> `Option<FileId>`, `FileId.{dev, low, high}`, `Stat.nlink`
- **Observed Behavior:**
  - Hard-linked files share identical `FileId` (`hardlink_id_match == true`) and `nlink == 2` on **both** `SystemFs` (`dev > 0`) and `MemFs` (`dev == 0`, `inode > 0`).
  - `Stat.file_id()` returns `.Some(FileId)` even when `dev == 0` on `MemFs`, enabling hard-link deduplication tests directly inside `MemFs`!

### Topic 8: File Hashing (Streaming Throughput & Memory)
- **Module / Test:** `phase0.parse_hash.probe_streaming_hashing`, `T8 streaming hashing Blake3 Sha256 Xxh64 constant memory`
- **APIs Probed:** `std.hash.Blake3`, `std.crypto.Sha256`, `std.hash.Xxh64`, `std.perf.now_ns()`, `std.perf.heap_allocs()`
- **Observed Behavior (8 MiB file, 1 MiB chunk buffer):**
  - `--dev` (`-O0`): `BLAKE3 = 54 MiB/s`, `SHA-256 = 1155 MiB/s` (warm cache), `XXH64 = 2306 MiB/s`, `stream_heap_allocs = 0`.
  - `--release --opt 3`: `BLAKE3 = 758 MiB/s` (14x faster than `--dev`), `SHA-256 = 878 MiB/s`, `XXH64 = 3006 MiB/s`, `stream_heap_allocs = 0`.
  - Note: `std.hash.Blake3` and `std.crypto.Sha256` are pre-alpha unaudited stdlib implementations, suitable for content identification/integrity checksums only (not production cryptographic guarantees).

### Topic 9: Atomic Rename & Durability
- **Module / Test:** `phase0.fs_ops.probe_atomic`, `T9 atomic rename and symlink replacement`
- **APIs Probed:** `Fs.write_atomic`, `Fs.write_durable(..., SyncMode.Ordered)`, `AtomicFile.{create, write_all, commit_durable, abort}`
- **Observed Behavior:**
  - `write_atomic` and `write_durable` atomically replace existing files and replace existing symlinks (`stat(sym).kind is .File`) **without** following or mutating the symlink target.
  - `AtomicFile.abort(move af)` cleanly unlinks the temp file and leaves no destination file; `AtomicFile` is `linear`, so failure paths from `write_all` must explicitly consume it via `abort` before propagating errors.

### Topic 10: Cross-Filesystem Movement (`EXDEV`)
- **Module / Test:** `phase0.fs_ops.move_with_exdev_fallback`, `T10 cross-FS EXDEV fallback via FaultFs`
- **APIs Probed:** `Fs.rename_os`, `Fs.copy_file`, `Fs.remove_os`, `std.os.EXDEV`
- **Observed Behavior:**
  - Same-FS `rename_os` succeeds directly (`used_fallback=false`).
  - When `FaultFs` injects `IoKind.Other { code: std.os.EXDEV }` on `rename_os`, `move_with_exdev_fallback` catches `EXDEV`, copies atomically via `Fs.copy_file`, and removes the source (`used_fallback=true`, destination verified intact, source absent).

### Topic 11: Temporary Files
- **Module / Test:** `phase0.fs_ops.probe_tempfiles`, `T11 TempDir and temp_seed`
- **APIs Probed:** `std.r#test.TempDir.with_prefix`, `TempDir.join`, `TempDir.close` / `close_quiet`, `Fs.temp_seed`, `OpenHow.CreateNew`
- **Observed Behavior:**
  - `TempDir` is `linear`; `defer std.r#test.TempDir.close_quiet(move tmp)` guarantees cleanup on exit/failure. When calling fallible `TempDir.close(move t)?`, inner errors must first run `close_quiet` via `try`/`match` so `t` is consumed once on all paths.
  - `Fs.temp_seed` returns `(pid, monotonic_nonce)` on `SystemFs` (`pid=4736`, distinct nonces) and deterministic `(0, 0)` on `MemFs`.

### Topic 12: Memory-Mapped Files
- **Module / Test:** `phase0.fs_ops.probe_mmap`, `T12 mmap_ro_fd and mmap_ro_os on SystemFs and MemFs`
- **APIs Probed:** `Fs.mmap_ro_fd`, `Fs.mmap_ro_os`, `std.ReadMap.{len, read_le, close}`
- **Observed Behavior:**
  - Both `mmap_ro_fd` and `mmap_ro_os` map the 16-byte GGUF fixture on `SystemFs` and `MemFs` (`MemFs` returns an owned point-in-time `Bytes` snapshot).
  - **Empty-file edge case (0 bytes):** Both `SystemFs` and `MemFs` handle `mmap_ro_fd` on a 0-byte file cleanly (`empty_len == 0` or clean `IoError` without trapping).
  - `std.ReadMap` is `linear` and must be closed via `std.ReadMap.close(move m)?` (which `fails { std.os.Errno }`).

### Topic 13: Concurrent File Operations
- **Module / Test:** `phase0.effects_faults.probe_concurrency`, `T13 concurrent file ops under PoolTasks`, `T13/15 deterministic concurrency under Tasks.Deterministic and MemFs (VM-safe)`
- **APIs Probed:** `std.tasks.{PoolTasks, Tasks.Deterministic, Tasks.width, par_map_dynamic}`, `scope` + `fork` + `Task.join`, `Shared.new_mutex`, `with_mutex`, `Shared.release_mutex`, `Fs.with_lock(path, FlockMode.Exclusive)`
- **Observed Behavior:**
  - `PoolTasks`: `Tasks.width() == 8` on this 8-CPU host; concurrent `fork` tasks sharing `std.sys.Fs` and `Shared<Mutex<u64>>` (cloned via `counter.share()` **inside** the `fork` block with `defer Shared.release_mutex(move c)`) completed without data races.
  - `par_map_dynamic`: takes `f: |T| -> U from {}` (no `needs { Fs }` in its closure), suitable for CPU-bound work-stealing; `scope` + `fork` is used when workers need `shareable` `std.sys.Fs`.
  - `Tasks.Deterministic`: `Tasks.width() == 1`; runs fibers deterministically in `--engine vm` and inline natively.
  - `Fs.with_lock` succeeds on `SystemFs` and `MemFs`.

### Topic 14: Typed Filesystem Effects
- **Module / Test:** `phase0.effects_faults.write_and_read_typed`, `T14 and T15 ...`
- **APIs Probed:** `needs { std.sys.Fs }`, `provide { std.sys.MemFs }`, `provide { std.sys.Host }`
- **Observed Behavior:**
  - Functions declaring `needs { std.sys.Fs }` run identically under `Host` (`SystemFs`), `MemFs`, `SimFs`, and `FaultFs`.
  - Compiler enforces capability boundaries at compile time (`service_wiring` if a `test` calls `TempDir` or `Fs` without `provide { std.sys.Host }` or `MemFs`).

### Topic 15: In-Memory Filesystem Testing (`MemFs`, `Fs.Empty`, `SimFs`)
- **Module / Test:** `phase0.effects_faults.probe_memfs_gaps`, `T14 and T15 ...`, `T16 SimFsFaults and sim_fs_cut_sweep`
- **APIs Probed:** `std.sys.MemFs`, `std.r#test.MemFs.new()`, `std.sys.Fs.Empty`, `std.sys.SimFs` + `std.sim.SimDisk()`
- **Observed Feature Matrix:**
  - `std.sys.MemFs`: `nlink=1` (2 after `link_os`), `dev=0`, `mode=0`, `changed.ns=0`, `temp_seed=(0,0)`, UTF-8-only filenames, snapshot `ReadMap`, full symlink/hardlink/`FileId` support.
  - `std.sys.Fs.Empty`: `list("/")` returns empty `[]` (NOT an error!), reads of other paths fail `NotFound`, all mutations fail `Denied`.
  - `std.r#test.MemFs.new()`: standalone non-service handle for pure unit helpers (`make_dir_all`, `write`, `read_text`, `list`).
  - `std.sys.SimFs` + `std.sim.SimDisk()`: full simulated block/file disk with configurable faults and crash-consistency sweeps.

### Topic 16: Error Handling & Fault Injection (`FaultFs`, `SimFsFaults`, `sim_fs_cut_sweep`)
- **Module / Test:** `phase0.effects_faults.{FaultFs, DurableIndexCutTarget}`, `T16 FaultFs ...`, `T16 SimFsFaults and sim_fs_cut_sweep`
- **APIs Probed:** Forwarding `layer FaultFs(move state: Shared<Mutex<FaultState>>): std.sys.Fs needs { std.sys.Fs } { ... .. }`, `std.sim.SimFsFaults`, `std.sim.Env.disk_faults`, `std.sim.CutSweepTarget`, `std.sim.sim_fs_cut_sweep`
- **Observed Behavior:**
  - `FaultFs` successfully intercepted `Denied` on `list`, `ENOSPC` on `write_all` inside `write_durable` (preserving prior valid `index.json`), `EXDEV` on `rename_os`, and `MutateOnRead` on `read_some_max` (mutating returned buffer bytes to simulate mid-scan file tampering).
  - `SimFsFaults { eio_at: 0, space: 16 }` rejected an over-quota `write_durable` with `ENOSPC` while keeping the prior valid file intact.
  - `sim_fs_cut_sweep()` with `DurableIndexCutTarget` swept crash cuts before and after every mutating/sync edge across `CUT_CRASH_SEEDS` and passed (`sweep.baseline() && sweep.passed() && sweep.edges() > 0 && sweep.checks() > 0`).

### Topic 17: CLI Argument Parsing
- **Module / Test:** `phase0.parse_hash.{ProbeCli, ProbeSubCmd, probe_cli}`, `T17 CLI derive and Stdio.Capture`
- **APIs Probed:** `@derive(cli.Command)` on root struct wrapping global flags + subcommand enum (omitting `flag: true` on `bool`), `cli.parse_versioned`, `cli.show`, `cli.report`, `std.sys.Stdio.Capture`
- **Observed Behavior:**
  - Global flags (`--json`, `--quiet`) parse cleanly both **before** (`--json scan --path /tmp/a`) and **after** (`inspect model.gguf --ctx 8192 --quiet`) the subcommand.
  - Invalid flags return `cli.Usage`; `cli.report(move u)` writes diagnostics to stderr and returns exit code `2`, verified deterministically in memory via `provide { std.sys.Stdio.Capture }`.

### Topic 18: Persistent Storage & JSON
- **Module / Test:** `phase0.parse_hash.{ProbeRecord, probe_json}`, `T18 JSON roundtrip, Cursor, and std.json.Bad`
- **APIs Probed:** `@derive(std.Json)`, `std.json.encode_pretty`, `std.json.decode`, `std.json.Cursor`, `std.json.Bad.{offset, format_in}`
- **Observed Behavior:**
  - `encode_pretty` -> `decode` round-trips `ProbeRecord` with exact equality (`rt=true`).
  - `Cursor` extracts typed fields zero-copy (`cname=true`, `csize=true`).
  - Malformed JSON (`{"schema_version": 1, "name": }`) reports `bad_off=30` and formatted context via `b.format_in(src)`.

### Topic 19: Native Compilation & Cross-Architecture Targets
All builds were executed on `phase0.main` from `/workspace/clot/phase0`:

| Command / Target | Compile / IR Status | Link / Run Outcome | Exact Observed Output / Constraint |
|---|---|---|---|
| `blood build phase0.main --dev` | Ok | **Ok** (`4.8M`) | `ok: built phase0.main.main` |
| `blood build phase0.main --release --opt 3` | Ok | **Ok** (`1.5M`) | `ok: built phase0.main.main`; 14x BLAKE3 speedup |
| `blood build phase0.main --release --opt 3 --lto thin` | Ok | **Ok** (`1.5M`) | `ok: built phase0.main.main` |
| `--target x86_64-unknown-linux-gnu` | Ok | **Ok** | Links and executes natively on host |
| `--target aarch64-unknown-linux-gnu` (`--emit ir` + link) | **IR Ok** (`56 shards`, `32M`) | **Link blocked** (no cross-linker/sysroot) | `ld.bfd: unrecognised emulation mode: aarch64linux` (nix-wrapped host `clang` lacks arm64 sysroot/lld) |
| `--target wasm32-wasip1` (`--emit ir` + link) | **IR Ok** (`56 shards`, `27M`) | **Link blocked** (`wasm-ld` missing) | `could not start wasm-ld` (`$BLOOD_WASM_LD` unset; WASI also restricts I/O to `Stdio` and single-threaded `Tasks`) |
| `--target x86_64-apple-darwin` | Codegen targeted `x86_64-apple-macosx15.0` | **Link blocked** (no Apple SDK/ld64) | `ld.bfd: unrecognised emulation mode: llvm` (macOS targets require Darwin SDK / `ld64` on macOS host) |

---

## 4. Language & Lint Pitfalls Cataloged for M1–M3

1. **No imports (`use`), no `let mut`, no `/* */`, no `;`:** Always use qualified paths (`std.sys.Fs`), `let` (mutable until borrowed), `//` or `///` comments, and `std.r#test` (`test` is a keyword).
2. **`blood-lint.json` (`{"lexicon": true}`) strictness:**
   - Structs with all-`Copy` fields must derive `@derive(Copy)` (`unmarked_copy`).
   - Binary packages flag `pub fn` reached only by tests as `unwired_export`; keep test-only helpers `priv fn` (sibling `*_tests.blood` files in the same namespace resolve free `priv fn` directly).
   - Never use `catch { _ => () }` or `catch { _ => "" }` (`silent_catch` / `empty_catch_swallow`) or discard `try` (`silent_try_discard`); name concrete error types or propagate with `?`.
3. **Linear resource hygiene:** `std.os.Fd`, `std.ReadMap`, `std.sys.AtomicFile`, `std.r#test.TempDir`, `std.tasks.Task`, and `std.sync.Shared<Mutex<T>>` must be consumed once on every branch (including error `?` exits) using `defer` / `errdefer` or explicit `try` + `match`.
4. **Concurrency & `fork`:** Borrow `Shared<Mutex<T>>` into `fork { ... }` and call `.share()` inside the `fork`, releasing with `defer std.sync.Shared.release_mutex(move c)`. Avoid `return` inside `with_mutex` closures; bind a local flag and `break`.
5. **Non-`Copy` `match move`:** Even with `match move`, some enum payloads behave as borrows (`view_escapes`); `.clone()` owned payloads like `Vec<u8>` when returning out of `match`.

---

## 5. Phase A (`v0.4.0`) — Native Desktop GUI Feasibility (`pkg/ui` @ `blood 0.0.25`)

**Date:** `2026-12-30` | **Branch:** `feature/desktop-gui` (from `e69bea5`) | **Locked UI Rev:** `427981f4d5a5` (`package.lock`, `12` verified deps)

### 5.1 Workspace & CLI Isolation Experiment
- `blood pkg add clot --path ..` fails (`invalid --path '..'`), so live shared source uses root `workspace.blood` (`members: [".", "desktop"]`, `toolchain: "0.0.25"`). Moving `toolchain` out of root `package.blood` is required by Blood (`field 'toolchain' is root-only`).
- `ui` must be a **direct** dependency of `desktop/package.blood` (`allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"]`), not solely transitive via `ui.app`, so `clot_desktop.main()` can `provide { ui.WindowHost }`.
- **Verified CLI isolation:** `blood build clot.main --release --opt 3 -o target/clot` succeeds with **no** `BLOOD_CC` wrapper and `ldd target/clot` links **only** `libc.so.6` (`linux-vdso`, `libc.so.6`, `ld-linux-x86-64.so.2`) — zero GUI, Wayland, X11, HarfBuzz, FreeType, DBus, or `wgpu` dependencies.

### 5.2 Linux Build & `wgpu-native` v29 Discovery (`x86_64-unknown-linux-gnu`, Ubuntu 24.04)
- Installed build deps via `apt-get`: `clang-19` (`19.1.1`), `libwayland-dev`, `libxkbcommon-dev`, `libxcb1-dev`, `libxcb-randr0-dev`, `libharfbuzz-dev`, `libfontconfig1-dev`, `libfreetype-dev`, `libdbus-1-dev`, `mesa-vulkan-drivers` (`lvp_icd.json`), `vulkan-tools`.
- Downloaded `wgpu-native` `v29.0.1.1` (`wgpu-linux-x86_64-release.zip`, SHA-256 `95a4d90c071005a98d03eab348beaa6b07e16eb00d1dcdb9f8348f75eb97ec5a`) to `$HOME/.local/wgpu-native`.
- **Initial wrapper trap (now RESOLVED):** Passing `-I"$HOME/.local/wgpu-native/include"` via a wrapper outside `<prefix>/bin/` (e.g. `$PWD/wgpu-cc`, per `v0.0.25`'s outdated `pkg/ui/README.md`) is refused by Blood `0.0.25`'s external-package C include checker (`outside package root`).
- **Resolved rootless build (`PR #13452` / `paths.blood` `np_push_cc_prefix_headers`):** Placing the wrapper at **`$HOME/.local/wgpu-native/bin/wgpu-clang`** (no `.sh` suffix) lets **unmodified `blood 0.0.25`** trust `$HOME/.local/wgpu-native/include` with zero `/usr/local` writes!
  - `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang" blood build clot_desktop.main -o target/clot-desktop` -> **`ok`** (`3,520,216` B on Round 2 candidate `f4caf02`); `ldd` resolves `libwgpu_native.so => /home/antigravity/.local/wgpu-native/lib/libwgpu_native.so` (rpath baked in — works without `LD_LIBRARY_PATH`).
  - **Headless (`DISPLAY="" WAYLAND_DISPLAY=""`):** exits cleanly once with `rc=2` (`2` stderr lines: `ui linux: no Wayland (WAYLAND_DISPLAY) or X11 (DISPLAY) display to open a window on` + `clot-desktop: unable to open native window host...`).
  - **Live `Xvfb :99` + Vulkan `llvmpipe` (`Mesa 25.2.8`):** opens real visible **`1140x760`** X11 window `'Clot — Universal Local AI Model Manager'` (verified via `xdotool`), `RSS ≈ 156 MiB` (official `wgpu-native` v29 default memory block sizes), **`0` stdout, `0` stderr**, exits `rc=124` cleanly on `timeout`.
- **Plain `BLOOD_CC=clang-19` build (without `wgpu-native`):** still succeeds (`3,434,184` B) and exits `rc=2` headless (`ui linux: built without the wgpu-native v29 renderer...`).
- **Round 2 `ui.desktop` `.Git` pin (`QA-085`, Option 1) — VERIFIED PASS (Round 5, 2026-12-31):** Because `source: .Blood` enforces `refs/tags/v0.0.25` for `toolchain: "0.0.25"`, `desktop/package.blood` switches **only** `ui.desktop` to `source: .Git { url: "https://github.com/anomalyco/blood.git", rev: "e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3", path: "pkg/ui/desktop" }` (`package.lock` hash `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`). All 11 other deps remain locked to `v0.0.25` (`427981f4d5a5`). **Verified PASS on BOTH `windows-latest` CI run `52978958793` AND user's real native Windows `x86_64` (Clang 23.1.7, MSVC, Win11 SDK):** `clot-desktop.exe` (`3,657,216` B), `BUILD PASS`, `LAUNCH PASS`, `0` `refused` tests. Across all 4 CI runners in `52978958793`: Linux `x86_64` `87/87`, Linux `arm64` `87/87`, macOS `arm64` `87/87`, Windows `x86_64` `60/87` (`26` exact `$rootAllow` symlink ENOSYS + `1` non-allowlisted failure at `desktop_tests.blood:736`, fixed in Round 5 `27250cc`).
- **Real Native macOS Sequoia `15.8.3` (Apple M4 10-core, Metal 3) Empirical Note (2026-12-31):** `clot-desktop` achieved **`LAUNCH PASS` + AX E2E `PASS`** on Metal 3. Local macOS test execution reported `85/87` with `937.3% CPU` spin in 2 concurrent `PoolTasks` tests (whereas `macos-15` CI `52978958793` passed `87/87`). Exact diagnostic repro if investigating upstream `PoolTasks` contention on Apple M4 10-core: `BLOOD_THREADS=1 blood test --timeout 120` and `sample <pid> 2` against any spinning test binary.

### 5.3 Companion Package & Platform Matrix (`pkg/ui` @ `v0.0.25`)
| Capability | Linux | macOS | Windows |
|---|---|---|---|
| Rendering & shell | Wayland/XCB + `wgpu-native` v29 (Vulkan) + HarfBuzz/FreeType/Fontconfig (`clang-19+`) | AppKit + Metal + CoreText (Xcode CLT 16.3+) | Experimental: Win32/DComp + D3D12 + DirectWrite |
| Native folder picker (`ui.desktop.open_files`) | **`Error.Unsupported`** (`desktop_stub.c`) — fallback path input | Supported (`desktop_mac.m`) | Supported (`desktop_win.c`) |
| Screen reader / IME / horizontal scroll | No screen reader, no Wayland IME, no horizontal scroll (`pkg/ui/README.md`) | Supported | UIA / IMM32 |
| Clipboard | No text clipboard API in `ui` `0.0.25` (`ui.desktop` exposes file/PNG clipboard only, `Unsupported` on Linux); manual selectable copy field provided | `ui.desktop` file/PNG only (no text clipboard API) | `ui.desktop` file/PNG only (no text clipboard API, no notifications/credentials) |
| Headless UI testing | **`ui.Scene.open` + `ui.FakeShell` + `ui.OutlineText` + `ui.lint_layout` works 100% natively without GPU/display** | Supported | Supported |
| Safe close & worker wakes | `ui.app.Runner` (`ClosePolicy.Ask`, `QuitPolicy.Ask`, `Shell.on_close`, `Shell.on_quit`, `Shell.every`, `Shell.fd`) | Supported | Supported |
| Long lists | Virtualized `v.list` (`ui.VList`, 1/64-pt units via `ui.engine.units(pt)`) + `v.scroll` | Supported | Supported |
| Packaging / runtime deps | Ship or declare `libwgpu_native.so` + system Wayland/XCB/xkb/HarfBuzz/FT/FC + Vulkan ICD | System frameworks only | System Win32/D3D12/DWrite DLLs only |

### 5.4 Round 1 Upstream Investigation (`2026-12-31`, `anomalyco/blood` `v0.0.25`–`v0.0.28` & `HEAD`)

- **Windows CI (`52898187012`) root cause (`anomalyco/blood#214` / PR `#13413`):**
  - Fetched `ui.desktop` (`2e40b7a18d05...`) `win/desktop_win.c` has **zero** `__asm__` tokens of its own; line 36 `#include <wchar.h>` (used solely for `wmemchr` at line 222) transitively pulls in Clang's `<intrin.h>` `__asm__` statements on Windows SDK `10.0.26100.0`.
  - Blood's external-package MSVC x86 C scan (`compiler/emit/native/probe/external.blood`, `AsmScanPolicy.Strict`) rejects `__asm__` under `-fno-gnu-inline-asm`.
  - Upstream `v0.0.25`, `v0.0.26`, `v0.0.27`, and `v0.0.28` all ship the **identical** unpatched `pkg/ui/desktop/win/desktop_win.c` (blob `2339ff2ea18ad733c6a7fd8cf5ccf7ab9a8f61f2`, `49,961` B).
  - Fixed on `HEAD` in commit `e6c42ddbd582` (`2026-12-31T04:13:01Z`, PR `#13413`): drops `#include <wchar.h>` and replaces `wmemchr` with a bounded `for` loop (blob `a1edfef707392ffd98c4a17e2f73898cda1c9635`, `50,070` B). Between `v0.0.25` and `e6c42ddbd582`, `pkg/ui/desktop` also carries `4` intervening commits (`c8ef7be9f2b4`, `8ee43ab72da6`, `37a623f68404`, `83674cf1be3b`).
  - `external.blood` still uses `AsmScanPolicy.Strict` at `HEAD` (general system-header inline assembly remains follow-up under `#214`).
- **Correction to §5.2 rootless `wgpu-native` note (`efc41ecefd78` / PR `#13452`):**
  - `pkg/ui/package.blood` (`v0.0.26–HEAD` vs `v0.0.25`) only adds `"blood_android_*"` and drops `batches`; Linux `c_flags` / `ld_flags` still hardcode `-I/usr/local/include` and `-L/usr/local/lib -Wl,-rpath,/usr/local/lib`, and `pkg/ui/linux/wayland_stubs.c` is unchanged across `v0.0.25–HEAD` (`f78a450791d90ac6d248778d06c34d2f183f7188`). `pkg/ui/linux/AGENTS.md` (`v0.0.26+`) notes `pkg-config` (`wgpu-native`) or default compiler search paths for tests.
  - However, upstream docs commit `efc41ecefd78` (`PR #13452`) clarifies that placing the `wgpu-clang` wrapper inside **`$prefix/bin/wgpu-clang`** (instead of `$PWD/wgpu-cc`) allows external builds to include `$prefix/include` via `np_push_cc_prefix_headers` in `compiler/emit/native/probe/paths.blood`. Inspection of `v0.0.25`'s `paths.blood` (lines `1085–1093`, `1337–1340`) confirms `np_push_cc_prefix_headers` is **already present in `blood 0.0.25`**.
- **Notable `v0.0.26`–`v0.0.28` breaking changes (if upgrading past `0.0.25`):**
  - `v0.0.26`: `{ CONST }` in patterns always binds a local; `std.Storable` required on 13 generic fns; `ui.FieldLine` sealed, `ui.doc.Change` `priv`; `blood daemon` dropped; `bytes.Writer` dropped; rejects undeclared pkg refs; `CACHE_FORMAT` `43`.
  - `v0.0.27` (release notes also carry `0.0.26->0.0.27` TLS/crypto migration): `tls.Tls`/`crypto.Crypto` required across net/JWT/PG/HTTP; `CACHE_FORMAT` `47`, `HOT_LEASE_UNWIND_ABI` `2`.
  - `v0.0.28`: `crypto.awslc`/`tls.awslc` replace `openssl`; `ui.Input.Wheel` adds defaulted `notch`/`page` and `ui.engine.{Ephemera,ScrollAt}` add wheel fields; `blood lint` extends `banned_knob_name` (`{"lexicon": true}`) to `Ctx`, `Ctrl`, and `Err` suffixes on types/services/traits; `std.cli.report` exits `1` on non-`BrokenPipe` stdout errors.
- **Standalone CLI `toolchain` caveat:** Root `package.blood` omits `toolchain` (workspace requires `toolchain` at root `workspace.blood` only). Offline clean-directory build (`package.blood`, `blood-lint.json`, `src/`, `tests/` only; `BLOOD_OFFLINE=1 --frozen`, `DISPLAY="" WAYLAND_DISPLAY=""`) succeeds cleanly and links only `libc.so.6`, though without `workspace.blood` the standalone copy does not declare a compiler version pin.

### 5.5 Bare-Metal Linux `x86_64` Hardware Verification & Upstream `pkg/ui` `0.0.25` Limitations (`2027-01-01`, `2c99959`)

- **Hardware / Software Environment:** EndeavourOS (`2026.08.15`), Linux `6.18.67-1-lts`, `x86_64`, 8 vCPUs, 13 GiB RAM, KDE Plasma (KWin Wayland `1366x768@60.06`, scale `1x`), **hardware AMD Radeon Vega 8 Graphics (`RADV RAVEN`, Mesa `26.3.1-arch1.3`, Vulkan `1.4.363`)**, `clang 23.1.7`, `wayland-client 1.26.0`, `xcb 1.17.0`, `xkbcommon 1.13.3`, rootless `wgpu-native v29.0.1.1` + `wgpu-clang` wrapper, `Noto Sans CJK JP/HK/KR/SC` installed.
- **`WGPU_NATIVE_DIR` Empirical Check:** Confirmed `WGPU_NATIVE_DIR` alone does not suffice on unmodified Blood `0.0.25`; the `$prefix/bin/wgpu-clang` wrapper (`BLOOD_CC`) remains required (consistent with §5.2 / §5.4).
- **Build & Runtime Results (`2c9995916ef9c8996cf196df68abfb086c53b486`):**
  - **`BUILD PASS`:** `blood pkg fetch` (12 deps), `load`, `check`, `lint`, `89/89`, `3/3` VM, `19/19` `phase0`, `clot` `0.3.2` (`libc.so.6` only), `clot-desktop` `0.4.0` (`3.5M`, linked to `libwgpu_native.so`/Wayland/XCB/xkbcommon).
  - **`LAUNCH PASS` (Native Wayland, `WAYLAND_DISPLAY=wayland-1`):** `0` stdout/stderr, `5.9–10.9%` CPU, `187–197 MiB` RSS.
  - **`LAUNCH PASS` (X11/XWayland fallback, `WAYLAND_DISPLAY="" DISPLAY=:1`):** `1140x740`, min hints `780x520`, `0` stdout/stderr, `9.3%` CPU, `187 MiB` RSS.
  - **Visuals `PASS`:** fresh onboarding, CLI-populated library (`broken.gguf` `malformed` badge, `PARTIAL 1 scan diagnostic(s)`), descenders `gjpqy`, and `780px` min width.
  - **Interactive boundary:** synthetic `xdotool` clicks blocked by KDE Plasma Wayland Remote Control permission dialog (not bypassed); click-driven Linux flows covered by `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r6.py` `rc=0`).
- **Verified Upstream Blood `pkg/ui` `0.0.25` Limitations (not Clot bugs):**
  1. **Linux CJK tofu (`□□□`):** `linux/text_linux.c:207-209` hardcodes a single fallback face (`"DejaVu Sans"`, else `"Noto Sans"`, else `faces[0]`) with no per-glyph `FC_CHARSET`/`FcFontSort` fallback, so CJK glyphs render as `□□□` even with `Noto Sans CJK JP` installed.
  2. **X11 legacy `WM_NAME(STRING)` mojibake:** `linux/x11_linux.c:1203,1692` writes raw UTF-8 bytes into Latin-1 `XCB_ATOM_WM_NAME` (`XCB_ATOM_STRING`). Modern WMs display `—` properly via `_NET_WM_NAME`.
  3. **Generic `W`/`X` window icon:** No `.desktop` entry / app icon packaged in `v0.4.0`.

### 5.6 Blood `v0.0.30` Migration & Upstream Audit (`2027-01-02`, `feature/v0.5.0`)

- **Toolchain Installed Side-by-Side:** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30` (SHA-256 `634709a5df3dcea0b6922ad6d48c426cfe92987f1457c4a13e678ab4915cf1ab` verified; `0.0.25` kept intact at `$HOME/.blood`).
- **Locked Deps (`package.lock`, ZERO `.Git` overrides):** All `12` deps locked cleanly to `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`):
  - `ui`: `blake3:c34e02f4634a8549b322a9b78ea69443089e67f3179f0afd1a7b05e53458feb2`
  - `ui.app`: `blake3:5611d5683b675b9d852eef67b7c073dbe9d0b7192db7c93cefd9fc70b743ee60`
  - `ui.desktop`: `blake3:860c53fcf1c6d9332ecdb584763234eeeaf6b59433b9febf2c7c9cd6fe4ead40`
- **Read-Only Audit of `v0.0.30` `pkg/ui`, `ui.app`, `ui.desktop`, and `std.sig`:**

| Item | Status in `v0.0.30` | Exact Evidence |
|---|---|---|
| `ui.desktop` PR `#13413` (`<wchar.h>`) | **Included** | `win/desktop_win.c:36` & `desktop_url.h:5` omit `<wchar.h>` (explicit MSVC x86 `<intrin.h>` `__asm__` comment) |
| Linux CJK fallback (`#2861`) | **Not fixed** | `linux/text_linux.c:203-205` still hardcodes `"DejaVu Sans"` / `"Noto Sans"` / `faces[0]`; no `FcFontSort`/`FC_CHARSET` fallback *(color emoji atlas `EMOJI_SLOT` added at lines `49, 207-208`)* |
| X11 legacy `WM_NAME(STRING)` | **Not fixed** | `linux/x11_linux.c:1427, 2092` still writes raw UTF-8 into `XCB_ATOM_WM_NAME` (`XCB_ATOM_STRING`) *(X11 peer clipboard `x11_clip_copy_peer` + XKB `XkbStateNotifyWire` added)* |
| `FieldSpec` Enter submit | **Not added** | `view.blood:2699-2715` has no `on_submit` field |
| Text clipboard API (`ui.app`) | **Not exposed** | `ui.WindowHost.clipboard_{read,write}` exists in `pkg/ui`, but `ui.app/runner.blood` only calls `sync_field_clipboard_out` internally; `ui.desktop` remains file/PNG only (`Unsupported` on Linux) |
| Linux folder picker (`ui.desktop`) | **Not added** | `ui.desktop/package.blood` still compiles `desktop_stub.c` on Linux (`BLOOD_DESKTOP_ERR_UNSUPPORTED`) |
| macOS `initial_size` | **Unchanged** | `mac/shell_mac.m:3249, 3264` unchanged (`initWithContentRect:rect` + `[win setContentSize:rect.size]` under `unified_toolbar`; diff vs `0.0.25` only adjusts traffic-light clamping) |
| `std.sys` disk-space (`statvfs` / `GetDiskFreeSpaceExW`) | **Not present** | Zero matches in `std.sig` (`ADR-010` / Issue `#3` still requires approval or upstream `std`) |
| `std.sys` CoW / `st_blocks` / `FIEMAP` (`QA-024`) | **Not in zero-FFI `std.sys.Fs`** | `std.sys.Stat` still lacks `blocks`; `std.os.StatxBuf` (`blocks: u64`, `STATX_BLOCKS`) + `DirFd.statx_{self,in}` + `Libc.ioctl` require `std.os.Libc` (FFI); `fclonefileat` is macOS clone only; zero `FIEMAP` helpers |
| `std.os.EMLINK` | **Now exported** | `const std.os.EMLINK: i32 = os_errno(52)` in `std.sig` (Clot `src/fs.blood:419` left untouched for minimal migration diff) |
| `WGPU_NATIVE_DIR` on Linux | **Still insufficient** | `WGPU_NATIVE_DIR="$HOME/.local/wgpu-native" blood build clot_desktop.main` exits `0` (`0.4.0`) with **no `libwgpu_native.so` linked**; `BLOOD_CC="$HOME/.local/wgpu-native/bin/wgpu-clang"` remains required (`3,688,240` B, links `libwgpu_native.so`, headless exits `2`) |
- **API / Rewrite Notes (`0.0.25` → `0.0.30`):**
  - `blood rewrite --to 0.0.30 --from 0.0.25` flagged `ui.app.Size.new` → `ui.Size.new` (`desktop/src/main.blood:297-298`) and `workspace.blood` `toolchain: "0.0.30"`.
  - `blood check` rejected `.to_owned()` on `u64` values from `Map.get_view` (`src/discover.blood:433,442`, `src/ops.blood:936`).
