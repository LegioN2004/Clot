# ModelVault QA Handoff to Development Team (`docs/QA-HANDOFF.md`)

**From:** Independent QA, Security & Performance Review Team (`agent/qa`)  
**To:** ModelVault Development Team (`agent/dev`)  
**Reviewed Baseline:** `agent/dev` @ `bd89c664f6c30061a8277204c1bcdd58df9be064` (`bd89c66`) → **Re-Verified:** `agent/dev` @ `52566df42212c16e1477edf7a27652a655ab3b85` (`52566df`, baseline `a598ccb`)  
**Full Report:** `docs/QA-REPORT.md` (§8 Re-Verification Audit)  
**Date:** 2026-12-28 (re-verification complete)

---

## 0. Re-Verification Verdict (`agent/dev` @ `52566df`)

- **Release Decision: PASS — Approve `v0.1.0` Read-Only Release** *(conditional on one real-Ollama `0.40.17` macOS Sequoia smoke check for `QA-023`)*.
- **Remediation Coverage:** **27/28** findings (`QA-001`–`QA-028`) **Verified Fixed**; **`QA-024`** **Mitigated** via explicit `recoverable_bytes_mode: "logical_upper_bound"` labeling (native APFS/FIEMAP clone detection deferred to `v0.2.0` / platform FFI); all **6** `docs/ARCHITECTURE.md` §7 pre-`v0.2.0` protocol flaws **Verified Resolved**.
- **Independent Verification Results:**
  - `blood check` (`ok`), `blood lint` (exit `0`, `0` errors/warnings, `7` pre-existing advice items), `blood test` (`36/36`, incl. `3/3` VM `Tape` tests), release build (`2,070,920` B exact match with `docs/PROGRESS.md`).
  - `blood bench -k bench_gguf_parse_header`: `18,633 ns/iter`, `p95=19,369 ns/iter`, `529.0 MB/s`, `2.0 MiB` peak RSS (verified vs `docs/PROGRESS.md`).
  - **18/18** live adversarial CLI assertions passed (incl. `QA-023`, `QA-001` 4-way concurrent RMW, `QA-004` `df -Pk --`, `QA-005`–`QA-008`, `QA-010`, `QA-013`, `QA-014`, `QA-016`, `QA-018`, `QA-024`–`QA-028`).
  - Independent QA test suite (adapted with `std.sys.Random.Fixed` in detached worktree): `18/19` passed; the single failure confirmed `QA-003`'s `max_len=65536` clamping on `FaultFs.read_at` now works as specified.
- **Remaining Non-Blocking Backlog (Low / Follow-up):**
  1. **`QA-029` (Low — `src/fs.blood:495-523, 631-668`):** Restrict `FaultFs.apply_mutate_if_any` to match only `.MutateOnRead` rules (without double-incrementing `call_count`/`intercepted_ops`) so `after_calls > 0` on non-mutate `FaultOp.Read` rules does not decrement twice per read.
  2. **QA Suite Sync:** When `agent/qa` rebases/merges for `v0.2.0`, add `std.sys.Random.Fixed` to `tests/qa_fs_concurrency_tests.blood` and `tests/qa_gguf_cli_tests.blood` and replace the oversized-`MutateOnRead` assertion with a dedicated oversized-read mock layer.
  3. **Minor Nits:** `docs/ARCHITECTURE.md:121` (`Walks manifests/**` -> `manifests/** and manifests-v2/**`); `verify blake3:` syntax check before index existence lookup (`src/ops.blood:1417`); `MAX_TENSOR_TABLE_BYTES` post-entry check (`src/gguf.blood:743`).
  4. **macOS Re-Check:** Smoke-test `52566df` against real Ollama `0.40.17` on macOS Sequoia (`QA-023`).

---

## 1. Original Summary of QA Outcome (`bd89c66` Baseline)

- **What Passes Today (`bd89c66`):**
  - Read-only `v0.1.0` safety boundary is **verified intact** on both Linux and macOS Sequoia (`arm64`, APFS): zero user model files are modified, unlinked, or moved across all 7 CLI commands.
  - All Phase 0 (`19/19`), dev (`31/31`), VM (`3/3`), and independent QA (`13/13`) tests pass (`44/44` total root tests), with `blood check` and `blood lint` exiting `0`.
  - All 8 baseline benchmark claims in `docs/PROGRESS.md` reproduced accurately via `blood bench` and `./scripts/bench.sh`. On macOS Sequoia (`arm64`, APFS), `26/26` indexed entries matched `/usr/bin/shasum -a 256`, tamper detection exited `1`, all `6` malformed GGUFs were rejected, and BLAKE3-only reached `8.58 GB/s` warm-cache.
- **Recommendation:**
  - Do **not** begin mutating `v0.2.0` (`share`/`move`) implementation until the **1 Critical**, **6 High**, and **11 Medium** findings in `docs/QA-REPORT.md` (plus the 6 architectural protocol flaws in `docs/ARCHITECTURE.md` §7) are resolved on `agent/dev`.

---

## 2. Prioritized Remediation Checklist for `agent/dev`

### Priority 0 — Critical Severity (`v0.1.0` Blocker)
0. **`QA-023` (`src/discover.blood`):** Scan `<root>/manifests-v2` alongside legacy `<root>/manifests` in `discover_ollama_root` (real Ollama `0.40.17` writes manifests to `manifests-v2/ollama.com/library/<name>/<tag>`), sharing a single `referenced_blobs` set across both trees so live blobs are not reported `files_found: 0` / `unreferenced_ollama_blob`.

### Priority 1 — High Severity (`v0.1.0` Hardening)
1. **`QA-001` (`src/ops.blood`, `src/index.blood`):** Acquire `<index>.lock` inside `cleanup_stale_temp_files` (or move cleanup inside `save_index` under the lock) and guard `run_scan` read-modify-write under `<index>.lock` so concurrent `scan` invocations cannot delete active `write_durable` temp files or lose updates. Also avoid running `cleanup_stale_temp_files` before `try_load_index` fails `IndexCorrupt`.
2. **`QA-002` (`src/dedup.blood`, `src/ops.blood`):** Verify `HashDigest.{size_bytes, modified_ns, changed_ns, identity}` matches the discovery-time `ModelEntry` before inserting into `digest_buckets` or updating `VaultIndex`; reject mismatches as `file_changed_mid_scan`.
3. **`QA-003` (`src/fs.blood`):** Complete `FaultFs` interception for all 14 remaining `std.sys.Fs` methods (`stat_fd`, `exists`, `read_link`, `resolve`, `make_dir_all`, `create_dir`, `with_lock`, `write_at`, `link_os`, `symlink`, `mmap_ro_*`, `copy_file`), check non-`MutateOnRead` faults before performing real I/O in `read_some`/`read_some_max`/`read_at`, track `fd -> path` for `match_prefix`, and handle `MutateOnRead` in `read_text`.
4. **`QA-004` (`src/fs.blood`):** Fix `StorageInfo.Host.disk_space`: invoke `df -Pk -- <target>`, split on spaces/tabs, anchor numeric columns from the `Capacity%` column rather than collecting any `u64` token, use `checked_mul(1024)`, and normalize `path` in `find_existing_ancestor` without falling back to `"."` on deep missing absolute paths.
5. **`QA-006` *(escalated to High)* (`src/discover.blood`, `src/dedup.blood`, `src/fs.blood`):** Consolidate same-engine symlinks pointing to already-discovered targets (not just cross-engine), canonicalize symlinked directories in `walk_tree`, and restrict `HardLinkedGroup` in `dedup.find_duplicates` to `!entry.is_symlink` entries with `nlink >= 2` (fixes `+100.56 MiB` inflation on macOS and false `nlink: 1` hard-link groups on Linux).
6. **`QA-024` (`src/model.blood`, `src/fs.blood`, `src/dedup.blood`):** Detect CoW clones / reflinks (APFS `getattrlist` `EF_MAY_SHARE_BLOCKS` / `ATTR_FILE_CLONEID`, Linux `FIEMAP_EXTENT_SHARED`) or explicitly qualify `recoverable_duplicate_bytes` as a logical upper bound when extent-sharing metadata is unavailable.

### Priority 2 — Medium Severity (`v0.1.0` Correctness & Security)
7. **`QA-005` (`src/discover.blood`):** Remove the `by_symlink_inode` collapse in the `!entry.is_symlink` branch of `add_consolidated_entry` so symlink+hardlink across adapters does not hide regular hard-linked files.
8. **`QA-025` (`src/gguf.blood`, `src/model.blood`):** Parse `<arch>.attention.key_length` and `<arch>.attention.value_length` into `GgufSummary` and compute `(key_dim + value_dim) * layers * n_kv * kv_dtype_bytes * ctx` (fixes 2× Qwen3 KV cache underestimate: `2.18 GiB` vs `4.375 GiB`).
9. **`QA-007` & `QA-008` (`src/ops.blood`):**
   - Fix `verify_single_entry` counter increments (`modified`, `hash_mismatch`, `gguf_invalid`) so they match `failures`; reject `target + --all` and `verify ""`; probe GGUF magic on direct extensionless targets; skip/flag unhashed entries instead of computing and discarding BLAKE3.
   - Validate `blake3:<64-hex>` case-insensitively (`InvalidConfig` on `"blake3:"` / bad hex) and verify *all* matching duplicates in `run_verify`.
10. **`QA-009` & `QA-010` (`src/index.blood`, `src/ops.blood`):**
    - Require `"schema_version"` via `Cursor.field` and `.File` kind check in `load_config_or_default`; narrow `is_lock_unsupported` away from `IoKind.Invalid`.
    - Reject explicit empty `--index ""`, `--config ""`, and `--path ""` CLI overrides instead of silently falling back to `$HOME`/XDG or scanning 0 roots.
11. **`QA-011` & `QA-012` (`src/fs.blood`, `src/dedup.blood`, `src/discover.blood`, `src/ops.blood`):**
    - Fix `walk_tree` `max_entries` outer-loop termination and `cst.kind is .Dir` check on `readdir`->`stat` races.
    - Replace unseeded `std.Map`/`std.Set` keyed on untrusted paths/sizes/XXH64 strings with `std.SecureMap`.
12. **`QA-013`, `QA-014`, `QA-015` (`src/gguf.blood`, `src/hash.blood`):**
    - Cap `general.alignment` (`<= 1_048_576`), validate non-overlapping / bounded tensor totals, check `MAX_METADATA_BYTES` after every KV read, and cap tensor-table bytes.
    - Guard exact GQA KV cache (`layers > 0 && n_kv > 0 && head_dim > 0`) and saturate-before-division in `estimate_memory_with_weights`.
    - Raise `PendingArchKv` cap above `32` and fail `FileChangedMidScan` immediately when `total_read > pre_stat.len` in streaming loops.

### Priority 3 — Low/Info & Pre-`v0.2.0` Design Fixes
13. Address `QA-016`–`QA-022` (`doctor --path <file>`, `doctor` `"pre-alpha"`/`"unaudited"` text, Ollama multi-manifest counts, `matches_ignore` path scoping, HF `blobs/` confinement, `dedup.blood` saturating arithmetic, doc alignment).
14. Address `QA-026`–`QA-028` from macOS/Linux verification: deduplicate `storage` `disks[]` by volume/device (`st_dev` or mount point), prefer regular backing files over earlier-adapter symlinks in `merge_entry`/`add_consolidated_entry`, and deduplicate `run_scan` `need_hash_paths` by `(dev, ino)` (`FileIdKey`).
15. Revise `docs/ARCHITECTURE.md` §7 (`QA` §5) before coding `v0.2.0` `share`/`move` (pre-rename source stability gate, `link_os` same-FS `--force` safety, post-sync re-read digest check, two-phase multi-shard `move`, symlink/`nlink > 1` rules, and pre-mutation rollback WAL).

---

## 3. Running the Independent QA Tests

From `/workspace/modelvault-qa` (on branch `agent/qa`) with `blood 0.0.25`:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood lint
blood test
blood test -k "QA "
```
