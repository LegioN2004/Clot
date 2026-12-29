# ModelVault Roadmap (`docs/ROADMAP.md`)

ModelVault follows a strict **safety-first, QA-gated release progression**. Core logic is implemented 100% in **Blood `0.0.25`** (`std`-only, zero external `pkg/*` dependencies, zero FFI). Mutating operations against user model directories are strictly withheld until the read-only core, crash-consistency primitives, and QA remediation backlog pass external QA and platform verification.

---

## Release & Scope Governance

> **Active Milestone:** **`v0.1.x` — QA Follow-Up Remediation & Discovery Performance**  
> This milestone addresses the `origin/agent/qa` (`e928b0d`) follow-up findings atop `agent/dev` (`63a14b2`). **Completing `v0.1.x` is a QA remediation checkpoint, NOT completion of the full ModelVault product specification.**

1. **`ready_for_QA` Does Not Mean Release-Approved:**
   - Passing all automated Linux `x86_64` checks moves `v0.1.x` to `ready_for_QA`.
   - Full release approval for `v0.1.x` remains explicitly conditioned on completing the **pending `QA-023` macOS Sequoia (`aarch64-apple-darwin`) + real Ollama `0.40.17` (`manifests-v2/`)** external verification check (blocked in the Linux WSL2 container; see reproduction steps in Phase 1.5 below).
2. **Scope Clarifications ("Deferred Deduplication" & "Deferred Benchmarks"):**
   - **"Deferred deduplication"** refers strictly to **mutating storage-reclamation operations** that modify, unlink, hard-link, or symlink duplicate files (`v0.2.0` `modelvault share` and `modelvault rollback`). **Read-only duplicate detection** (`modelvault duplicates`, hard-link collapse via `FileIdentity`, XXH64 prefilter, and full streaming BLAKE3 verification) remains **active and in scope** in `v0.1.0` / `v0.1.x`.
   - **"Deferred benchmarks"** refers strictly to future **user-facing model inference-benchmarking features** (`v0.3.0+`). **Development performance benchmarks** (`blood bench` over `tests/bench_tests.blood` and `./scripts/bench.sh`) remain **active and required** for `v0.1.x` and all subsequent releases.
3. **Hard Gate on Mutating `v0.2.0+` Features:**
   - All mutating `v0.2.0+` features (`modelvault share`, `modelvault rollback`, `modelvault move`, resumable downloads, and user-facing inference benchmarks) remain **blocked and unimplemented** until `v0.1.x` passes both automated QA re-verification and the external `QA-023` macOS/Ollama sign-off.

---

## Specification Gap Audit Summary (`agent/dev` `63a14b2` vs. Full Product Specification)

Audited against `agent/dev` (`63a14b2`), `origin/agent/qa` (`e928b0d`), `docs/REQUIREMENTS.md`, and `docs/ARCHITECTURE.md`:

| Category | Capability / Item | Status at `agent/dev` (`63a14b2`) | Target Phase | Release Gate / Dependency |
|---|---|---|---|---|
| **Core read-only engine** | 5-engine discovery, GGUF v1–v3 parser + memory estimator, 5-stage read-only dedup (`duplicates`), atomic `write_durable` index, 7 CLI commands, `FaultFs`/`SimFs`/`Tape` | Implemented (`v0.1.0`, `QA-001`–`QA-029` + `5c9976a`–`63a14b2`) | **Phase 1: `v0.1.0`** | Complete |
| **`v0.1.x` QA follow-up** | `QA-030` (`scan --hash` inode counts), `QA-031` (`promote_regular_over_symlink` name preservation), `QA-032` (v1 `malformed_gguf` merge + dead loop removal + raw-JSON test), `QA-033` (double-symlink-to-hardlinks), `PERF-1` (dir-level `Fs.resolve` cache), `OBS-1` (`doctor` `st.dev` dedup) | Open (active remediation target) | **Phase 1.5: `v0.1.x`** | All 6 fixes + regression tests + Blood gates |
| **Real-host macOS check** | `QA-023` smoke check on macOS Sequoia (`aarch64-apple-darwin`) against a real Ollama `0.40.17` (`manifests-v2/`) installation | Pending external run (unrunnable in Linux WSL2 container) | **Phase 1.5: `v0.1.x`** | External QA Gate (`ready_for_QA` != release-approved) |
| **CoW extent accounting** | Exact APFS/Btrfs/XFS clone extent savings vs. `recoverable_bytes_mode: "logical_upper_bound"` (`QA-024`) | Mitigated via explicit `logical_upper_bound` mode reporting | **Phase 2: `v0.2.0`** | Post-`v0.1.x`; requires pure-Blood probe or approved ADR |
| **Mutating deduplication** | `modelvault share` (`--dry-run` default, `--apply`/`--yes`, `FileIdentity.dev` + `EXDEV`/`EMLINK`/`protected_hardlinks`, Ollama/HF read-only guardrails, BLAKE3/SHA-256 verification, pre-mutation rollback WAL + `--keep-backup`/`--prune-backup`) and `modelvault rollback <tx_id>` | Architected in `docs/ARCHITECTURE.md` §7; unimplemented | **Phase 2: `v0.2.0`** | Gated on `v0.1.x` QA sign-off + `QA-023` |
| **Model migration** | `modelvault move` (same-FS non-clobbering `link_os`+`remove_os`, `--force`, `EXDEV` 2-phase copy+re-read-verify+commit, `StorageInfo` capacity gate, `FileChangedMidScan` gate, atomic llama.cpp split-shard group moves) | Architected in `docs/ARCHITECTURE.md` §7; unimplemented | **Phase 2: `v0.2.0`** | Gated on `v0.1.x` QA sign-off + `QA-023` |
| **Extended format inspectors** | Read-only Safetensors JSON header parser (dtype/shape/params/BF16/FP16/FP8), ONNX protobuf header summary, MLX config/weight inspection, and split-shard GGUF aggregation in `inspect` | Extension-only inventory in `discover`/`list`; `inspect` supports single-file GGUF only | **Phase 3: `v0.3.0+`** | Post-`v0.2.0` (pure-Blood bounded parsers) |
| **Config & watch ergonomics** | `modelvault config` (`init`, `show`, `add-dir`, `validate` via `write_durable`); `scan --watch` / `verify --watch` incremental refresh | Manual JSON editing only; no watch mode | **Phase 3: `v0.3.0+`** | `watch` depends on Blood `std` FS-watch or bounded polling |
| **Downloads & inference benchmarks** | Resumable verified model downloads (`write_durable` + digest verification); optional user-facing inference benchmarking command | Deferred (dev perf benchmarks in `tests/bench_tests.blood` and `scripts/bench.sh` remain active) | **Phase 3: `v0.3.0+`** | Downloads depend on Blood `std` HTTP/TLS + crypto status; inference depends on runner interface |
| **Cross-arch CI & Blood `1.0`** | Automated CI for `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin` (`BLOOD_CPU=generic`), `x86_64-apple-darwin`, optional `wasm32-wasip1`/Windows; Blood `1.0` & `std.hash.Blake3` / `std.crypto.Sha256` audit re-evaluation | Linux `x86_64` verified; cross-links blocked locally without target sysroots / Apple SDK | **Phase 3: `v0.3.0+`** | External runners / target SDKs + upstream Blood `1.0` milestones |

---

## Phase 1: `v0.1.0` — Read-Only Core (`Complete`)

**Dependencies:** None (greenfield `phase0/` research -> `src/` & `tests/` implementation).  
**Goal:** Deliver a single-binary, read-only local AI model manager written 100% in Blood `0.0.25` (`std`-only, zero FFI), validated via synthetic fixtures, fault injection, crash-cut simulation, and `Tape` property tests.

- [x] **Phase 0 Blood Feasibility (`phase0/` -> `docs/BLOOD-RESEARCH.md`):**
  - Validated all 19 systems-programming topics (`19/19` Phase 0 tests passing).
- [x] **Core Engine & Read-Only Deduplication (`src/model.blood`, `src/fs.blood`, `src/hash.blood`, `src/dedup.blood`):**
  - Iterative symlink-safe traversal (`walk_tree`) separating ancestor cycles from valid DAG aliases and reporting broken symlinks, permission errors, and non-UTF-8 entries as non-fatal diagnostics.
  - `FaultFs` forwarding layer and `StorageInfo.{Host, Fixed}` service.
  - 5-stage read-only dedup: hard-link collapse via `FileIdentity`, size grouping, partial XXH64 prefilter, mandatory parallel streaming BLAKE3 (`1 MiB` reusable buffer), and pre/post `stat` `FileChangedMidScan` protection.
- [x] **GGUF Parser & Discovery (`src/gguf.blood`, `src/discover.blood`):**
  - Bounded `64 KiB` streaming GGUF v1/v2/v3 parser hardened against crafted headers, integer overflow, deep nested arrays, and invalid UTF-8, plus explicit-assumption memory estimator.
  - Discovery adapters for Ollama (`manifests/**` + `manifests-v2/**`), LM Studio, Hugging Face cache, llama.cpp, and custom directories with overlap consolidation.
- [x] **Durable Index & CLI (`src/index.blood`, `src/ops.blood`, `src/cli.blood`, `src/main.blood`):**
  - Atomic durable JSON index (`Fs.with_lock` + `Fs.write_durable(..., SyncMode.Ordered)`) with `IndexCorrupt` detection, stale temp-file recovery, and `sim_fs_cut_sweep` verification.
  - All 7 read-only CLI commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) with RFC 8259 `--json` output (`schema_version: 1`) and `0`/`1`/`2` exit codes.
- [x] **Baseline Benchmarks & Initial External QA Closure (`QA-001`–`QA-029`):**
  - Completed 8-metric isolated benchmarks (`tests/bench_tests.blood` + `scripts/bench.sh`) and remediated `QA-001`–`QA-029` + minor nits from `origin/agent/qa` (`540e24a`).

**Acceptance Verification:** `blood check`, `blood lint` (`0` errors/warnings), `blood test` (`36/36` passing at `c8d96c0`), `blood test --engine vm -k "(VM)"` (`3/3`), `blood build modelvault.main --release --opt 3`, and `(cd phase0 && blood check && blood lint && blood test)` (`19/19`).

---

## Phase 1.5: `v0.1.x` — QA Follow-Up Remediation & Discovery Performance (`Active / Ready for QA upon gate pass`)

**Dependencies:** Phase 1 (`v0.1.0` at `agent/dev` `63a14b2`) and reviewed `origin/agent/qa` follow-up report (`e928b0d`).  
**Goal:** Close every open `v0.1.x` functional, observability, and discovery-performance finding without breaking completed `v0.1.0` read-only guarantees or touching real host model stores.

### Remediation & Performance Deliverables with Measurable Acceptance Criteria

1. **`QA-030` — Consistent `scan --hash` `hashed_count` & `unique_inodes_hashed` (`src/ops.blood`, `tests/cli_e2e_tests.blood`):**
   - **Dependency:** `FileIdKey` identity tracking in `src/model.blood`.
   - **Acceptance Criteria:**
     - `run_scan_body` tracks unique physical inodes across **both** cached hash hits and freshly hashed entries whenever `want_hashes` (`--hash` or `--sha256`) is enabled, maintaining `0 <= unique_inodes_hashed <= hashed_count <= models_found` (and `0`/`0` when `want_hashes == false`).
     - Regression test in `tests/cli_e2e_tests.blood` verifies: cold `scan --hash` (`3` models across `2` inodes -> `hashed_count == 3, unique_inodes_hashed == 2`), warm repeat `scan --hash` (`3 / 2`), partial-hit new hardlink `hl_3` to cached `hl_1` (`4 / 2`), and partial-hit new distinct file `m4` (`5 / 3`).
2. **`QA-031` — Preserve Structured `model_name` on Regular-File Promotion (`src/discover.blood`, `tests/discover_tests.blood`):**
   - **Dependency:** `EntryRegistry` consolidation (`promote_regular_over_symlink`).
   - **Acceptance Criteria:**
     - When an entry discovered via `HuggingFace` (`org/repo`), `LmStudio` (`publisher/repo`), or `Ollama` (`ns/model`) is a symlink later promoted over by a `Custom` or `LlamaCpp` regular backing file, the structured `model_name` is preserved rather than overwritten with the raw filename stem.
     - Existing `LlamaCpp` symlink -> `Custom` regular file promotion continues updating `model_name` to the regular file's stem.
     - Regression test in `tests/discover_tests.blood` exercises all three structured engines (`HuggingFace`, `LmStudio`, `Ollama`) promoted by `custom_dirs` and asserts structured `model_name`, `!is_symlink`, and `extra_engines` preservation.
3. **`QA-032` — Legacy v1 `malformed_gguf` Preservation, Dead Loop Removal & Raw-JSON Test (`src/ops.blood`, `tests/cli_e2e_tests.blood`):**
   - **Dependency:** `VaultIndex` v1 JSON schema compatibility (`src/index.blood`, `src/ops.blood`).
   - **Acceptance Criteria:**
     - Incremental `scan --path` merges non-covered `prev_idx.diagnostics` (preserving legacy pre-`5c9976a` v1 `malformed_gguf` diagnostics and marking retained `gguf.is_none()` entries as `gguf_invalid = true` when matching a retained `malformed_gguf` diagnostic), while keeping `ScanResult.diagnostics` scoped to the current scan.
     - Dead `malformed_paths` / `gguf_invalid` backfill loop in `run_duplicates` is removed completely.
     - Regression test in `tests/cli_e2e_tests.blood` writes raw JSON v1 `index.json` **omitting `"gguf_invalid"`** on entries, verifies `list` and `list --json` distinguish `malformed_gguf` from unparsed entries, runs incremental `scan --path <other_dir>`, and verifies `malformed_gguf` and `gguf_invalid == true` survive and `duplicates` runs cleanly.
4. **`QA-033` — Double-Symlink-to-Hardlinks Preserves `extra_engines` (`src/discover.blood`, `tests/discover_tests.blood`):**
   - **Dependency:** `EntryRegistry` canonical-path consolidation + `dedup.find_duplicates` `HardLinkedGroup` collapse.
   - **Acceptance Criteria:**
     - Removing `by_symlink_inode` ensures `s1 -> hl1` and `s2 -> hl2` (where `hl1` and `hl2` are distinct paths sharing an inode) register separate `by_canon` entries and both promote cleanly when `hl1`/`hl2` are scanned, preserving `extra_engines` (e.g., `["LlamaCpp"]`) on **both** `hl1` and `hl2`.
     - `dedup.find_duplicates` continues collapsing `hl1`/`hl2` (and unpromoted `s1`/`s2`) into 1 `HardLinkedGroup` with `0` recoverable bytes and no physical double-counting.
     - Regression test in `tests/discover_tests.blood` verifies `entries.len() == 2`, `extra_engines == [EngineKind.LlamaCpp]` on both `hl1` and `hl2`, and 1 `HardLinkedGroup` with `0` recoverable bytes.
5. **`PERF-1` — Directory-Level Caching of `Fs.resolve(parent_dir)` (`src/discover.blood`, `tests/discover_tests.blood`, `docs/PROGRESS.md`):**
   - **Dependency:** Scan-scoped `EntryRegistry` in `discover_models` (`needs { std.sys.Fs }`).
   - **Acceptance Criteria:**
     - `EntryRegistry` caches successful `Fs.resolve(parent_dir)` lookups per `discover_models` invocation (never globally across scans and never caching transient errors), preserving exact POSIX resolution for symlinked parent directories, `".."` segments (direct `Fs.resolve(path)` fallback), and `MemFs` `ENOTSUP`/`ENOSYS` fallback without double-resolving files.
     - `extract_hf_blob_sha256` reuses the directory resolve cache so `blobs/` is resolved at most once per HF repository rather than once per snapshot file.
     - `ResolveCountFs` integration test on `TempDir` (`Host`) in `tests/discover_tests.blood` proves `Fs.resolve` call count across `40` regular files in `2` directories (including a symlinked parent dir case) is `O(dirs)` (`<= 4` calls) and yields identical canonical paths to direct `Fs.resolve`.
     - Updated `./scripts/bench.sh` measurements (including 1,000- and 5,000-file scans) are recorded honestly in `docs/PROGRESS.md` with real before/after observations.
6. **`OBS-1` — `doctor` `disk_space` Deduplicates Volumes by `st.dev` (`src/ops.blood`, `tests/cli_e2e_tests.blood`):**
   - **Dependency:** `push_unique_disk_target` (`src/ops.blood`) + `StorageInfo`.
   - **Acceptance Criteria:**
     - `run_doctor` deduplicates `space_targets` by `st.dev` (walking up existing ancestors up to 256 steps only on `IoKind.NotFound` when an index parent does not yet exist, while keeping path-based fallback when `st.dev == 0` on `MemFs`).
     - Regression test in `tests/cli_e2e_tests.blood` runs `doctor --json` over multiple `--path` roots and a non-existent index subdir on the same `TempDir` filesystem and asserts `checks` contains **exactly 1** `"disk_space"` entry.

### Mandatory Quality & Verification Gates (`v0.1.x`)

- [ ] `blood check` passes cleanly.
- [ ] `blood lint` exits `0` with `0` errors and `0` warnings.
- [ ] `blood test` passes 100% (all existing tests + `QA-030`, `QA-031`, `QA-032`, `QA-033`, `PERF-1`, `OBS-1` regression tests).
- [ ] `blood test --engine vm -k "(VM)"` passes all `Tape` VM property tests.
- [ ] `blood bench` and `./scripts/bench.sh` run cleanly against isolated `TempDir`/`mktemp -d` fixtures and real numbers are recorded in `docs/PROGRESS.md`.
- [ ] `blood build modelvault.main --release --opt 3 -o target/modelvault` succeeds.
- [ ] `(cd phase0 && blood check && blood lint && blood test)` passes `19/19`.
- [ ] Zero tests or benchmarks access `~/.ollama`, `~/.lmstudio`, `~/.cache/huggingface`, `~/.cache/llama.cpp`, or download large real models.

### Pending External Release Gate: `QA-023` macOS Sequoia + Real Ollama `0.40.17`

> **Status:** **Pending External Verification** (blocked in Linux WSL2 build environment). `v0.1.x` `ready_for_QA` status does **not** constitute release approval until an external tester on `aarch64-apple-darwin` (macOS Sequoia) signs off on this check.

**Reproduction Steps (`aarch64-apple-darwin` / macOS Sequoia):**
1. Install Blood `0.0.25` (`store vintage #e480e909`) and Xcode Command Line Tools on macOS Sequoia (`aarch64-apple-darwin`), setting `BLOOD_CPU=generic` if Armv8.2 compatibility is needed (see `.agents/skills/blood/SKILL.md` and `docs/BLOOD-RESEARCH.md` Topic 19).
2. Checkout `agent/dev` at the `ready_for_QA` commit and build:
   ```sh
   blood load . && blood check && blood lint && blood test
   blood build modelvault.main --release --opt 3 -o target/modelvault
   ```
3. Using a macOS host with real Ollama `0.40.17+` (populated via `manifests-v2/` + `blobs/sha256-*`), run read-only verification against an isolated index path:
   ```sh
   TMP_IDX="$(mktemp -d)/index.json"
   ./target/modelvault --index "$TMP_IDX" scan --ollama-dir "${OLLAMA_MODELS:-$HOME/.ollama/models}" --json
   ./target/modelvault --index "$TMP_IDX" list --engine ollama --json
   ./target/modelvault --index "$TMP_IDX" verify --all --json
   ./target/modelvault --index "$TMP_IDX" storage --json
   ./target/modelvault --index "$TMP_IDX" doctor --json
   ```
4. **Pass Criteria:**
   - All `manifests-v2/` models appear with `engine: "Ollama"`, non-empty `model_name`, valid `expected_sha256`, and resolved `blobs/sha256-*` regular paths.
   - `verify --all` exits `0` with `expected_sha256` digest matches; `storage` reports macOS `df -Pk` capacity (`available: true`); `doctor` exits `0` with no false `broken_symlink` or `unreferenced_blob` errors for `manifests-v2/` models.

---

## Phase 2: `v0.2.0` — Safe Interoperability & Migration (`Gated on v0.1.x QA Sign-Off + QA-023`)

**Entry Criteria / Dependencies:**
- `v0.1.x` passes external QA re-verification **and** external `QA-023` macOS Sequoia + real Ollama `0.40.17` sign-off.
- Reuses `v0.1.x` safety primitives: `FileIdentity`, `StorageInfo.{Host, Fixed}`, streaming `1 MiB` `BLAKE3`/`SHA-256` verification + `FileChangedMidScan`, `write_durable`, `FaultFs`, and `SimFs` `sim_fs_cut_sweep`.
- Must conform strictly to every protocol invariant in `docs/ARCHITECTURE.md` §7.

**Goal:** Enable opt-in mutating storage reclamation (`modelvault share`, `modelvault rollback`) and safe model relocation (`modelvault move`) without violating external engine invariants or losing user data on crash/interrupt.

1. **`modelvault share` (Cross-Engine Weight Deduplication):**
   - **Dependencies:** `v0.1.x` `dedup.find_duplicates`, `FileIdentity`, `write_durable`, `docs/ARCHITECTURE.md` §7.1–§7.2.
   - **Acceptance Criteria:**
     - Defaults to `--dry-run` (zero filesystem mutations); requires explicit `--apply` or `--yes` to link/replace files.
     - Enforces same-filesystem `FileIdentity.dev` checks for hard links and handles `EXDEV`, `EMLINK`, and `fs.protected_hardlinks` (`EPERM`/`EACCES`) cleanly without altering source or target.
     - Enforces engine guardrails: never mutates Ollama manifests/DBs or Hugging Face `.locks/`/`blobs/*` in-place, refuses replacing HF `snapshots/<rev>/*` symlinks with hard links unless explicitly opted in, and enforces read-only permissions (or requires `--allow-mutable-alias`) when aliasing immutable Ollama/HF blobs into writable engines.
     - Re-stats both files (`stat_follow_os`) and stream-verifies full **BLAKE3** equality (plus **SHA-256** when `expected_sha256` is present) immediately before staging; aborts per-group on `FileChangedMidScan`.
     - Stages sibling backup hard link `<dup>.mv-bak-<nonce>`, persists pre-mutation rollback WAL (`$XDG_STATE_HOME/modelvault/rollback/<tx_id>.json`, `status: "prepared"`) via `write_durable`, atomically swaps `<dup>.mv-link-<nonce>` -> `<dup>` (`Fs.rename_os` + `Fs.sync_dir_os`), verifies matching `FileIdKey`, and marks WAL `status: "committed"`. Supports `--keep-backup` / `--prune-backup` (recording `backup_removed: true`).
2. **`modelvault rollback <tx_id>` (Transaction Recovery):**
   - **Dependencies:** `modelvault share` rollback WAL (`rollback/<tx_id>.json`), `write_durable`.
   - **Acceptance Criteria:**
     - Restores `<dup>` atomically via inode swap when `<dup>.mv-bak-<nonce>` exists (`backup_removed: false`).
     - Falls back to verified chunked copy + `write_durable`-style `SyncMode.Ordered` flush + BLAKE3 match from `canonical` when `backup_removed: true`.
     - Updates transaction WAL state cleanly and exits `1` with actionable diagnostics if neither backup nor matching canonical source exists.
3. **`modelvault move` (Same-FS & Cross-FS Migration):**
   - **Dependencies:** `StorageInfo.disk_space`, streaming `BLAKE3` (`1 MiB` reusable buffer), `SyncMode.Ordered`, `docs/ARCHITECTURE.md` §7.3.
   - **Acceptance Criteria:**
     - Same-FS moves default to non-clobbering `Fs.link_os(src, final_dst)` + `Fs.remove_os(src)` (never `exists`->`rename_os` TOCTOU races); `--force` explicitly enables `Fs.rename_os` overwrite. Handles `EXDEV` even when `source.dev == dest_parent.dev` (bind mounts/subvolumes).
     - Explicitly checks and handles symlinks and `nlink > 1` hard-linked sources (`--break-hardlink` required for cross-FS unlinking of one link).
     - Cross-FS (`EXDEV`) 2-phase protocol passes: (A) `StorageInfo.disk_space` pre-flight check (`available_bytes >= total_group_bytes + reserve_bytes`) -> `O_EXCL` sibling temp copy + `SyncMode.Ordered` -> **on-disk re-read BLAKE3 verification**; (B) source stability re-check (`pre_stat == post_stat` and `stat_follow_os`) across **all** files in the group before any destination commit (`FileChangedMidScan` aborts and cleans temps); (C) atomic destination commit + `sync_dir_os`; (D) source unlink + `sync_dir_os` + atomic `VaultIndex` update.
     - Groups llama.cpp split shards (`*-NNNNN-of-MMMMM.gguf`) as an atomic multi-file transaction unless `--allow-partial-shard` is specified.
4. **`FaultFs` & `SimFs` Cut-Sweep Verification (`v0.2.0`):**
   - **Dependencies:** `src/fs.blood` (`FaultFs`), `std.sim.sim_fs_cut_sweep`.
   - **Acceptance Criteria:**
     - Automated `FaultFs` (`ENOSPC`, `EIO`, `EXDEV`, `EMLINK`, `EPERM`, `MutateOnRead`) and `SimFs` `sim_fs_cut_sweep` suites cover every mutating/sync step of `share`, `rollback`, and `move` (single-file and multi-shard), proving zero silent data loss, zero partial-shard stranding, and deterministic recovery.
5. **CoW Extent Accounting Investigation (`QA-024`):**
   - **Dependencies:** `StorageInfo`, `DedupReport` / `StorageResult` schemas (`recoverable_bytes_mode`).
   - **Acceptance Criteria:**
     - Evaluate whether pure-Blood `std` primitives (or an explicit, user-approved ADR for platform queries) can measure APFS/Btrfs/XFS clone extent sharing accurately without C-struct ABI fragility (`ADR-001`), upgrading beyond `"logical_upper_bound"` only if cross-platform safety and accuracy are proven.

---

## Phase 3: `v0.3.0+` — Extended Formats, Workflow Ergonomics, Downloads, Inference Benchmarks & Cross-Arch CI (`Planned`)

**Entry Criteria / Dependencies:** Phase 2 (`v0.2.0`) stability, plus explicit Blood `std` / compiler / CI runner capabilities noted per workstream below.  
**Goal:** Broaden model format inspection, add interactive config and watch workflows, evaluate verified downloads and inference benchmarking, and establish multi-architecture CI as Blood progresses toward `1.0`.

1. **Extended Read-Only Format Inspectors (`inspect`):**
   - **Dependencies:** Streaming `StreamReader` patterns (`src/gguf.blood`), `ModelFormat` (`src/model.blood`).
   - **Acceptance Criteria:**
     - **Safetensors:** Bounded JSON header length & UTF-8 check (`64 KiB` / bounded cap), tensor count, dtype breakdown (`BF16`/`FP16`/`FP8`/`F32`), parameter count, and weight/memory estimation with adversarial truncation/JSON-depth tests.
     - **ONNX:** Bounded protobuf wire header parser extracting IR version, opset imports, producer metadata, and tensor/initializer summary without loading full weights into RAM.
     - **MLX:** Directory/config (`config.json`, `tokenizer_config.json`, `model.safetensors.index.json` / `.mlx`) inspection reporting architecture, quantization bits/group size, and total shard weight size.
     - **Split-Shard GGUF Aggregation:** `modelvault inspect` detects `*-NNNNN-of-MMMMM.gguf` shard sets, validates consistent architecture/shard completeness, aggregates parameter counts, tensor counts, and total weight bytes, and computes combined memory estimates (verified by multi-shard synthetic tests).
2. **Workflow Ergonomics (`config` & `--watch`):**
   - **Dependencies:** `VaultConfig` + `write_durable` (`src/index.blood`); `--watch` additionally depends on Blood `std` filesystem-event APIs (or an ADR-approved bounded incremental polling fallback).
   - **Acceptance Criteria:**
     - **`modelvault config` (`init`, `show`, `add-dir`, `validate`):** Atomic `write_durable` config updates with `--json` output, schema validation (`schema_version: 1`), and path normalization, covered by `FaultFs` and CLI E2E tests.
     - **`scan --watch` / `verify --watch`:** Incrementally updates `VaultIndex` on filesystem changes without re-hashing unmodified inodes, preserving advisory locking and clean signal shutdown.
3. **Resumable Verified Model Downloads:**
   - **Dependencies:** Blood `std` HTTP/TLS networking support (absent in `0.0.25` offline `std`) + audited digest verification status (or explicit ADR).
   - **Acceptance Criteria:**
     - Supports resumable partial staging (`.mv-part`), `write_durable` finalization, mandatory streaming SHA-256 / BLAKE3 verification before promoting to target directory, `StorageInfo.disk_space` pre-flight check, and `FaultFs`/simulated transport interruption tests.
4. **Optional User-Facing Inference Benchmarking:**
   - **Dependencies:** Distinct from dev `blood bench` / `./scripts/bench.sh`; requires explicit runtime integration boundary (local `llama.cpp` / Ollama process adapter or future pure-Blood inference crate) approved via ADR.
   - **Acceptance Criteria:**
     - Reports structured prompt-eval / token-gen throughput (`tok/s`), TTFT, and peak RSS with explicit runtime version and hardware metadata (`--json` + human output), strictly isolated to opt-in user invocation.
5. **Cross-Architecture CI & Blood `1.0` Readiness:**
   - **Dependencies:** Target sysroots, Apple SDK linker (`ld64.lld` + SDK for `aarch64-apple-darwin` / `x86_64-apple-darwin` per `docs/BLOOD-RESEARCH.md` Topic 19), native/emulated runners, and upstream Blood releases beyond `0.0.25`.
   - **Acceptance Criteria:**
     - Automated CI builds and executes tests on `x86_64-unknown-linux-gnu`, `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin` (verifying `BLOOD_CPU=generic` for Armv8.2 compatibility per `.agents/skills/blood/SKILL.md`), and `x86_64-apple-darwin` (plus evaluating `wasm32-wasip1` / Windows feasibility).
     - Re-evaluate Blood compiler upgrades beyond `0.0.25` and the security audit status of `std.hash.Blake3` / `std.crypto.Sha256` before removing pre-alpha / non-cryptographic disclaimers.
