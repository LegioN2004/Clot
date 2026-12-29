# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.2.0` — Safe Interoperability & Migration (`share`, `rollback`, `move`)  
**Handoff Status:** **`ready_for_QA` on `x86_64-unknown-linux-gnu` (NOT release-approved for `v0.2.0` until QA review & macOS/APFS testing complete)**  
**Date:** 2026-12-29

---

## 1. Git Identity, Baseline & Scope

- **Repository:** `/workspace/modelvault`
- **Active Branch:** `agent/dev` (never `main` or `agent/qa`)
- **Approved `v0.1.x` Baseline:** `agent/dev` @ `3951b94` (`origin/agent/qa` @ `2f318e5` — final `PASS` sign-off including external macOS Sequoia `15.8.3` + real Ollama `0.40.17` `QA-023` check).
- **`v0.2.0` Commits:** Follow directly atop `3951b94` on `agent/dev` (`git log --oneline 3951b94..HEAD`).
- **Pre-alpha & Non-Cryptographic Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` and `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification (not production cryptographic security).

---

## 2. Summary of `v0.2.0` Changes

| File | Summary |
|---|---|
| `package.blood` | Bumped package version `0.1.0` -> `0.2.0` (`toolchain: "0.0.25"`, zero external `pkg/*`, zero FFI). |
| `src/model.blood` | Added `ShareAction`, `ShareResult`, `RollbackTx`, `RollbackResult`, `MoveFileOutcome`, `MoveResult`, and `ModelVaultError.{CrossDevice, SafetyRefused, InsufficientSpace, HashMismatch, RollbackFailed}`. |
| `src/fs.blood` | Added `EMLINK_ERRNO = 31`, `FaultKind.{Emlink, Exists}`, and `FaultOp.Link` (matched by `FaultOp.Write` for backward compatibility). |
| `src/discover.blood` | Exported `ShardInfo` and `parse_shard_info`, reused by both `parse_llamacpp_name_tag` and `src/migrate.blood`. |
| `src/index.blood` | Updated exhaustive `ModelVaultError` match in `cleanup_stale_temp_files`. |
| `src/migrate.blood` | New pure-`std.sys.Fs` module implementing `run_share`, `run_rollback`, `run_move`, human formatters, rollback WAL persistence (`rollback/<tx_id>.json` adjacent to `--index`), engine guardrails, 2-phase cross-FS (`EXDEV`) copy+sync+re-read-BLAKE3+stability-gate+commit, split-shard atomicity, and `canon`/`dup` index refresh (`ADR-008`). |
| `src/cli.blood` | Bumped CLI version to `0.2.0` and wired `share`, `rollback`, and `move` subcommands (`--json`, `--dry-run` default, `--apply`/`--yes`). |
| `tests/migrate_tests.blood` | New `7`-test suite covering `share`/`rollback`/`move` semantics, engine guardrails, `FaultFs` (`EXDEV`, `EMLINK`, `NotPermitted`, `NoSpace`, `Io`, `Exists`, `MutateOnRead`), `StorageInfo.Fixed`, split-shard atomicity, `SimFs` `sim_fs_cut_sweep` (`ShareCutTarget`, `MoveCutTarget`), and CLI E2E. |
| `tests/cli_e2e_tests.blood` | Updated `--version` check (`0.2.0`) and asserted `share`/`rollback`/`move` in `--help`. |
| `docs/{DECISIONS,ROADMAP,PROGRESS,HANDOFF}.md`, `AGENTS.md` | Added `ADR-008`, marked `v0.1.x` complete and `v0.2.0` `ready_for_QA`, recorded real test/bench outputs and platform coverage. |

---

## 3. Verification Results (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check          # PASS: ok: check
blood lint           # PASS: exit 0 (0 errors, 0 warnings, 0 findings in new/modified files; 7 pre-existing advice items)
blood test           # PASS: 65/65 (58 baseline + 7 new v0.2.0 tests; cached=8)
blood test --engine vm -k "(VM)"   # PASS: 3/3 (cases=8 each)
blood bench          # PASS: 6/6 kernels (-O3)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS: 2,361,736 B (2.25 MiB), --version -> 0.2.0
(cd phase0 && blood check && blood lint && blood test)               # PASS: ok: check, 0 lint findings, 19/19
```

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu` (WSL2):** Built & tested (`v0.2.0`).
- **`aarch64-apple-darwin` (macOS Sequoia / APFS):** Approved for `v0.1.x` (`3951b94`); **NOT yet tested for `v0.2.0` mutating commands (`share`, `rollback`, `move`).**
- **`aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows:** **Not built / not tested.**

---

## 4. QA Review Checklist for `v0.2.0`

- [ ] **Dry-run safety default:** Confirm both `modelvault share` and `modelvault move` perform zero mutations without `--apply` or `--yes`.
- [ ] **Engine guardrails (`share` & `move`):** Verify HF `snapshots/<rev>/*` symlinks are never replaced (even with `--allow-symlink-replace`), Ollama `manifests*`/`blobs/sha256-*` and HF `.locks/`/`blobs/*` are never overwritten or moved individually, LM Studio `.part`/`.tmp` targets are skipped, and immutable-to-writable aliasing requires `--allow-mutable-alias`.
- [ ] **Pre-link / pre-commit verification:** Verify full BLAKE3 (+ expected SHA-256) re-check on `share`, on-disk re-read BLAKE3 check + `stat_fd`/`stat_follow_os` stability gate on cross-FS `move`, and zero partial-shard stranding across `*-NNNNN-of-MMMMM.gguf`.
- [ ] **Rollback WAL isolation & recovery:** Confirm `rollback/<tx_id>.json` stays isolated beside `--index`, rejects path traversal (`../`), supports `backup_inode_swap` (`--keep-backup`), `canonical_copy` fallback (`backup_removed: true`), `symlink_restore`, and fails cleanly when backup is corrupt and canonical is unavailable.
- [ ] **Fault injection & crash cuts:** Re-verify `EXDEV` (including same-`dev` bind-mount simulation), `EMLINK` (`31`), `NotPermitted`, `NoSpace`, `Io`, `Exists`, `MutateOnRead`, and `SimFs` `sim_fs_cut_sweep` (`ShareCutTarget`, `MoveCutTarget`), plus retry after transient `share` failure (`canon`/`dup` `ctime` index refresh).
- [ ] **Known limitations disclosure (`ADR-008`):** Confirm `QA-024` remains honestly labeled `logical_upper_bound` and `std.sys.Fs` lack of `fchmod` (warning on writable mode bits) is documented accurately.
- [ ] **Independent QA suite rebase:** Rebase `agent/qa`'s `tests/qa_*.blood` onto `agent/dev` (`std.sys.Random.Fixed`, APFS non-UTF-8 portability, `QA-v01x`, `QA-034`, plus independent `v0.2.0` adversarial tests).
