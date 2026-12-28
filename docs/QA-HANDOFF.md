# ModelVault QA Handoff to Development Team (`docs/QA-HANDOFF.md`)

**From:** Independent QA, Security & Performance Review Team (`agent/qa`)  
**To:** ModelVault Development Team (`agent/dev`)  
**Reviewed Baseline:** `agent/dev` @ `bd89c664f6c30061a8277204c1bcdd58df9be064` (`bd89c66`)  
**Full Report:** `docs/QA-REPORT.md`  
**Date:** 2026-12-28

---

## 1. Summary of QA Outcome

- **What Passes Today (`bd89c66`):**
  - Read-only `v0.1.0` safety boundary is **verified intact**: zero user model files are modified, unlinked, or moved across all 7 CLI commands.
  - All Phase 0 (`19/19`), dev (`31/31`), VM (`3/3`), and new independent QA (`13/13`) tests pass (`44/44` total root tests), with `blood check` and `blood lint` exiting `0`.
  - All 8 baseline benchmark claims in `docs/PROGRESS.md` reproduced accurately via `blood bench` and `./scripts/bench.sh`.
- **Recommendation:**
  - Do **not** begin mutating `v0.2.0` (`share`/`move`) implementation until the **4 High** and **11 Medium** findings in `docs/QA-REPORT.md` (plus the 6 architectural protocol flaws in `docs/ARCHITECTURE.md` §7) are resolved on `agent/dev`.

---

## 2. Prioritized Remediation Checklist for `agent/dev`

### Priority 1 — High Severity (`v0.1.0` Hardening)
1. **`QA-001` (`src/ops.blood`, `src/index.blood`):** Acquire `<index>.lock` inside `cleanup_stale_temp_files` (or move cleanup inside `save_index` under the lock) and guard `run_scan` read-modify-write under `<index>.lock` so concurrent `scan` invocations cannot delete active `write_durable` temp files or lose updates. Also avoid running `cleanup_stale_temp_files` before `try_load_index` fails `IndexCorrupt`.
2. **`QA-002` (`src/dedup.blood`, `src/ops.blood`):** Verify `HashDigest.{size_bytes, modified_ns, changed_ns, identity}` matches the discovery-time `ModelEntry` before inserting into `digest_buckets` or updating `VaultIndex`; reject mismatches as `file_changed_mid_scan`.
3. **`QA-003` (`src/fs.blood`):** Complete `FaultFs` interception for all 14 remaining `std.sys.Fs` methods (`stat_fd`, `exists`, `read_link`, `resolve`, `make_dir_all`, `create_dir`, `with_lock`, `write_at`, `link_os`, `symlink`, `mmap_ro_*`, `copy_file`), check non-`MutateOnRead` faults before performing real I/O in `read_some`/`read_some_max`/`read_at`, track `fd -> path` for `match_prefix`, and handle `MutateOnRead` in `read_text`.
4. **`QA-004` (`src/fs.blood`):** Fix `StorageInfo.Host.disk_space`: invoke `df -Pk -- <target>`, split on spaces/tabs, anchor numeric columns from the `Capacity%` column rather than collecting any `u64` token, use `checked_mul(1024)`, and normalize `path` in `find_existing_ancestor` without falling back to `"."` on deep missing absolute paths.

### Priority 2 — Medium Severity (`v0.1.0` Correctness & Security)
5. **`QA-005` & `QA-006` (`src/discover.blood`, `src/dedup.blood`, `src/fs.blood`):**
   - Remove the `by_symlink_inode` collapse in the `!entry.is_symlink` branch of `add_consolidated_entry` so symlink+hardlink across adapters does not hide regular hard-linked files.
   - Resolve symlinked directory roots/hops so cross-adapter directory symlinks consolidate without double-counting, and stop classifying symlink aliases (`is_symlink: true`, `nlink == 1`) as `HardLinkedGroup`.
6. **`QA-007` & `QA-008` (`src/ops.blood`):**
   - Fix `verify_single_entry` counter increments (`modified`, `hash_mismatch`, `gguf_invalid`) so they match `failures`; reject `target + --all` and `verify ""`; probe GGUF magic on direct extensionless targets; skip/flag unhashed entries instead of computing and discarding BLAKE3.
   - Validate `blake3:<64-hex>` case-insensitively (`InvalidConfig` on `"blake3:"` / bad hex) and verify *all* matching duplicates in `run_verify`.
7. **`QA-009` & `QA-010` (`src/index.blood`, `src/ops.blood`):**
   - Require `"schema_version"` via `Cursor.field` and `.File` kind check in `load_config_or_default`; narrow `is_lock_unsupported` away from `IoKind.Invalid`.
   - Reject explicit empty `--index ""`, `--config ""`, and `--path ""` CLI overrides instead of silently falling back to `$HOME`/XDG or scanning 0 roots.
8. **`QA-011` & `QA-012` (`src/fs.blood`, `src/dedup.blood`, `src/discover.blood`, `src/ops.blood`):**
   - Fix `walk_tree` `max_entries` outer-loop termination and `cst.kind is .Dir` check on `readdir`->`stat` races.
   - Replace unseeded `std.Map`/`std.Set` keyed on untrusted paths/sizes/XXH64 strings with `std.SecureMap`.
9. **`QA-013`, `QA-014`, `QA-015` (`src/gguf.blood`, `src/hash.blood`):**
   - Cap `general.alignment` (`<= 1_048_576`), validate non-overlapping / bounded tensor totals, check `MAX_METADATA_BYTES` after every KV read, and cap tensor-table bytes.
   - Guard exact GQA KV cache (`layers > 0 && n_kv > 0 && head_dim > 0`) and saturate-before-division in `estimate_memory_with_weights`.
   - Raise `PendingArchKv` cap above `32` and fail `FileChangedMidScan` immediately when `total_read > pre_stat.len` in streaming loops.

### Priority 3 — Low/Info & Pre-`v0.2.0` Design Fixes
10. Address `QA-016`–`QA-022` (`doctor --path <file>`, `doctor` `"pre-alpha"`/`"unaudited"` text, Ollama multi-manifest counts, `matches_ignore` path scoping, HF `blobs/` confinement, `dedup.blood` saturating arithmetic, doc alignment).
11. Revise `docs/ARCHITECTURE.md` §7 (`QA` §5) before coding `v0.2.0` `share`/`move` (pre-rename source stability gate, `link_os` same-FS `--force` safety, post-sync re-read digest check, two-phase multi-shard `move`, symlink/`nlink > 1` rules, and pre-mutation rollback WAL).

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
