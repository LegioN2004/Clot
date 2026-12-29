# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.2.0` — Linux `PASS` Recorded + Non-Blocking Hardening (`QA-REPORT.md` §15.4)  
**Handoff Status:** **`PASS` on `x86_64-unknown-linux-gnu` (`116079e`, `origin/agent/qa` @ `b4970fa`); macOS Sequoia APFS `v0.2.0` smoke check pending before tagging `v0.2.0` release**  
**Date:** 2026-12-29

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `/workspace/modelvault` (`agent/dev`; `agent/qa` and `main` untouched)
- **Latest QA Verdict:** `origin/agent/qa` @ `b4970fa` (`d0f6efd` + `b4970fa`, reviewing `116079e` — **`PASS` on `x86_64-unknown-linux-gnu`**, closing `QA-035`–`QA-041`; macOS APFS `v0.2.0` pending)
- **Intact `v0.1.x` Release Sign-Off:** `agent/dev` @ `3951b94` (`origin/agent/qa` @ `2f318e5`)
- **Post-PASS Hardening:** `commit_multi_shard_force_with_backups` gates `restore_dst` on `restore_src` succeeding when `restore_sources` is `true` (surfacing `RollbackIncomplete` warnings instead of overwriting moved source data) and cleans up `created_baks` on post-rename `sync_dir_best_effort` errors; `tests/migrate_tests.blood` adds non-same-path `bad_ts` (regular file + symlink-to-file) and asymmetric `restore_src` `FaultFs` regression coverage.
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. `QA-035`–`QA-041` Fix Summary (`src/migrate.blood`, `tests/migrate_tests.blood`)

| ID | Severity | Fix | Regression Test |
|---|---|---|---|
| **`QA-035`** | High | `run_move` validates `is_move_protected_engine_path` on `norm_dst` and every `dests[i]` (including symlinks resolving into Ollama/HF stores), even with `--force`. | `v0.2.0 QA-035 and QA-036 ...` |
| **`QA-036`** | High | Added `with_leading_slash`, `resolve_parent_plus_leaf`, and `guardrail_candidates` across all `is_ollama_*`/`is_hf_*` predicates in both `run_move` and `run_share` (relative paths, symlinked parents, snapshot symlinks, and symlinks into managed blobs). | `v0.2.0 QA-035 and QA-036 ...` (`MemFs` relative paths) |
| **`QA-037`** | Medium | Added `commit_multi_shard_force_with_backups` staging `.mv-dstbak-*` hard links (and recording symlink targets) before multi-shard `--force` renames in both `attempt_same_fs_move` and cross-FS Phase C, restoring overwritten destinations (and same-FS sources) on partial failure; returns `CrossDevice` on index-0 `EXDEV`. | `v0.2.0 QA-037 multi-shard --force backup rollback under FaultFs (same-FS and EXDEV Phase C)` |
| **`QA-038`** | Medium | `run_move` refuses canonical-path aliases (`resolve_parent_plus_leaf`) and same-inode hard links (`FileIdKey`) on `--force` rename instead of reporting false `same_fs_rename_force` success. | `v0.2.0 QA-038 same-inode hardlink and symlinked-parent alias refused by move --force` |
| **`QA-039`** | Low | `refresh_index_paths` matches normalized and canonical `resolve_parent_plus_leaf` paths (handles symlinked roots even after unlink/move) and emits warnings on index lock/load/save errors. | `v0.2.0 QA-039, QA-040, and QA-041 ...` |
| **`QA-040`** | Low | `run_move` captures `options.destination.trim().ends_with("/")` before `std.path.normalize`, creating directories for trailing slashes and refusing trailing slashes on existing non-directories. | `v0.2.0 QA-039, QA-040, and QA-041 ...` |
| **`QA-041`** | Medium | `run_rollback` (`backup_inode_swap`) checks no-follow `Fs.stat_os`, opens via `OpenHow.ReadNonBlockNoFollow`, validates `stat_fd` kind + `FileIdKey` vs `bak_lstat` and `tx.duplicate_id`, stream-hashes the open `bak_fd` (`hash_open_fd_blake3`), and re-verifies no-follow `stat_os` before `link_os`. | `v0.2.0 QA-039, QA-040, and QA-041 ...` (symlink + wrong-inode regular swap) |

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check          # PASS: ok: check
blood lint           # PASS: exit 0 (0 errors, 0 warnings, 0 findings in src/migrate.blood & tests/migrate_tests.blood; 7 pre-existing advice)
blood test           # PASS: 69/69 (65 prior + 4 new QA-035..QA-041 tests)
blood test --engine vm -k "(VM)"   # PASS: 3/3 (cases=8 each)
blood bench          # PASS: 6/6 kernels (-O3)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS (0.2.0)
(cd phase0 && blood check && blood lint && blood test)               # PASS: 19/19, 0 lint findings
```

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu` (WSL2):** Built & tested.
- **`aarch64-apple-darwin` (macOS Sequoia / APFS), `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows:** **Not tested for `v0.2.0` mutating commands.**

---

## 4. Re-Verification Checklist (`agent/qa`)

- [ ] Re-run live CLI repros for `QA-035` (all 4 `--apply --force` targets + symlink to Ollama blob -> `rc=1` `SafetyRefused`), `QA-036` (`cwd` relative Ollama/HF `move` and relative HF snapshot `share --allow-symlink-replace` -> refused / snapshot remains symlink), `QA-038` (same-inode hard-link and symlinked-parent alias `move --apply --force` -> `rc=1`), `QA-039` (move via symlinked root -> `index_updated: true`, corrupt index -> warning emitted), `QA-040` (`move src new_dir/` -> creates directory containing `src`, `move src file/` -> `rc=1`), and `QA-041` (symlinked backup and wrong-inode regular backup -> `rc=1` `RollbackFailed`, duplicate untouched).
- [ ] Review `commit_multi_shard_force_with_backups` (`src/migrate.blood`) and `QA-037` `FaultFs` test (`tests/migrate_tests.blood`).
- [ ] Confirm `QA-024` (`logical_upper_bound`) and `fchmod` disclosure (`ADR-008`) remain accurate and `v0.1.x` (`3951b94`) remains intact.
- [ ] Subsequent gate: macOS Sequoia APFS `v0.2.0` smoke verification once Linux re-QA passes.
