# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Cross-Platform Windows `x86_64` Hold Remediation (`QA-049`–`QA-056`, §18.4, overlayfs `st_dev`; code @ `5f0adfc`)  
**Handoff Status:** **`ready_for_QA` — `QA-049`–`QA-056` + §18.4 Remediated on Linux `x86_64` (`origin/agent/qa` @ `219a481` §20)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/ModelVault` (`agent/dev`; `agent/qa` and `main` untouched)
- **Prior QA Verdicts:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`).
  - `v0.2.0` + `v0.3.0` (`563efee`): **`PASS`** on `x86_64-unknown-linux-gnu` (§18), `aarch64-apple-darwin` APFS incl. real `EXDEV` (§19–§20), `aarch64-unknown-linux-gnu` (§20), and `x86_64-apple-darwin` Rosetta 2 (§20); **`FAIL` (Release Hold)** on `x86_64-pc-windows-msvc` (`origin/agent/qa` @ `219a481`, §20: `QA-049`–`QA-056`).
- **Remediation Commit Atop `8d686ad`:** `5f0adfc` (code + regression tests), plus this `ready_for_QA` docs sync.
- **Unchanged Non-Blocking Notes:** `QA-048` (`src/formats.blood`: trailing binary bytes past tensor `data_offsets` end) remains intentionally non-blocking because the existing sparse 2 GiB Safetensors test relies on payload > `max_span_end`; JSON header trailing garbage is already rejected.
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. `QA-049`–`QA-056` & §18.4 Remediation Summary (`5f0adfc`)

| Finding | Severity | Files | Fix |
|---|---|---|---|
| **`QA-049`** | **CRITICAL** | `src/model.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | Added `normalize_slashes`; updated `with_leading_slash` and `guardrail_candidates` to normalize `\` → `/`, handle UNC/drive-letter/drive-relative (`C:blobs/x`) paths, protecting both `move` and `share`. |
| **`QA-050`** | **HIGH** | `src/fs.blood`, `phase0/src/fs_ops.blood`, `tests/formats_tests.blood` | Added zero-FFI PowerShell `[System.IO.DriveInfo]` query (`parse_win_driveinfo_line`, strictly `[A-Z]` validated drive letter, `powershell.exe` then `pwsh` fallback) on Windows drive paths before POSIX `df -Pk`. |
| **`QA-051`** | **HIGH** | `src/migrate.blood`, `tests/migrate_tests.blood` | Recognized trailing `\` alongside `/` in `run_move` and stripped trailing separators via `strip_trailing_slashes` before `norm_dst` join. |
| **`QA-052`** | **MEDIUM** | `src/migrate.blood`, `tests/migrate_tests.blood` | Rolled back created destination hard links (and best-effort restored already-unlinked earlier shards) via `remove_quiet_one` when `remove_os(source)` fails in same-FS move. |
| **`QA-053`** | **MEDIUM** | `src/ops.blood`, `tests/formats_tests.blood` | Deduplicated `config add-dir` across trailing `/` and `\` and mixed separators. |
| **`QA-054`** | **MEDIUM** | `src/formats.blood`, `tests/formats_tests.blood` | Rejected `:` (drive-relative paths and NTFS ADS) in `is_safe_shard_rel_name`. |
| **`QA-055`** | **LOW** | `src/migrate.blood`, `tests/migrate_tests.blood` | Dropped stale overwritten destination entries from `VaultIndex` during `move --force` (`refresh_index_paths_inner(..., options.force, ...)`). |
| **`QA-056`** | **LOW** | `src/ops.blood`, `src/fs.blood`, `tests/formats_tests.blood` | Normalized slashes in `ops.path_is_under_root`, `ops.diag_dedup_key`, and `fs.rule_matches` (`FaultFs` `match_prefix`). |
| **§18.4 Info** | **Info** | `src/migrate.blood`, `tests/migrate_tests.blood` | Pushed `Fs.resolve(dir)` targets alongside lexical Ollama root prefixes in `collect_ollama_root_prefixes`. |
| **Overlayfs Fix** | **Bug** | `src/migrate.blood` | Compared `src_parent` vs `dst_parent` `st_dev` (instead of `sources[0]` file vs `dst_parent` dir) in `attempt_same_fs_move` so Linux overlayfs file/dir `dev` differences do not falsely skip same-FS multi-shard moves (`QA-037`). |

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu` overlayfs, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.local/blood:$PATH"
blood check                                                          # PASS: ok: check
blood lint                                                           # PASS: exit 0 (0 errors, 0 warnings, 0 new advice; 7 pre-existing src/ advice items)
blood test                                                           # PASS: 77/77 (executed=68 cached=9 failed=0 skipped=0 refused=0)
blood test --engine vm -k "(VM)"                                     # PASS: 3/3 (cases=8 each)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS: 2,718,112 B, 0.3.0
(cd phase0 && blood load . && blood check && blood lint && blood test) # PASS: 19/19, 0 lint findings
```

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu`:** Built & verified on `5f0adfc` (`77/77`).
- **`aarch64-apple-darwin` (APFS) & `aarch64-unknown-linux-gnu`:** Previously `PASS` on `563efee` (§19–§20); quick smoke re-check recommended for `QA-055` and §18.4.
- **`x86_64-pc-windows-msvc`:** **Re-verification required** (cannot execute PowerShell `DriveInfo` or NTFS handle locks from Linux).

---

## 4. QA Re-Verification Checklist (`agent/qa`)

- [ ] **`QA-049` (Windows):** Confirm `move --apply --force` and `share` refuse all `\` / drive-letter / drive-relative / UNC Ollama & HF paths (`23/23`).
- [ ] **`QA-050` (Windows):** Confirm PowerShell `DriveInfo` returns real `C:\` and `D:\` sizes in `storage`, `doctor`, cross-drive `EXDEV` `move`, `share --prune-backup`, and `phase0 T5`.
- [ ] **`QA-051` (Windows):** Confirm `move a.gguf new_dir\ --apply` creates `new_dir\a.gguf`.
- [ ] **`QA-052` (Windows):** Confirm same-FS `move` leaves no stray destination hard link when `source` has an open read handle without `FILE_SHARE_DELETE`.
- [ ] **`QA-053` / `QA-054` / `QA-056` (Windows):** Confirm `config add-dir` deduplicates `C:\dir` vs `C:\dir\`, `C:rel.safetensors` / ADS `:` are rejected, and non-symlink unit tests pass on Windows.
- [ ] **`QA-055` / §18.4 (macOS/Linux):** Confirm `move --apply --force` onto an already-indexed destination passes `verify --all` cleanly and symlinked `OLLAMA_MODELS` blocks `manifests-v3/`.
- [ ] **Honest deferrals (`ADR-009` / `QA-048`):** HTTP/TLS downloads, inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), and `QA-048` trailing binary bytes remain deferred.
