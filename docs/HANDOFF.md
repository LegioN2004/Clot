# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Cross-Platform Windows `x86_64` Hold Remediation (`QA-049`–`QA-058`, §18.4, §21.5; latest code @ `7cb68f9`)  
**Handoff Status:** **`ready_for_QA` — `QA-057`, `QA-058`, and §21.5 Notes Remediated on Linux `x86_64` (`origin/agent/qa` @ `57e2cf4` §21)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/ModelVault` (`agent/dev`; `agent/qa` and `main` untouched)
- **Prior QA Verdicts:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`).
  - `v0.2.0` + `v0.3.0` (`563efee`): **`PASS`** on `x86_64-unknown-linux-gnu` (§18), `aarch64-apple-darwin` APFS incl. real `EXDEV` (§19–§20), `aarch64-unknown-linux-gnu` (§20), and `x86_64-apple-darwin` Rosetta 2 (§20); **`FAIL` (Release Hold)** on `x86_64-pc-windows-msvc` (`origin/agent/qa` @ `219a481`, §20: `QA-049`–`QA-056`).
  - Linux re-QA of `031eabc` / `5f0adfc` (`origin/agent/qa` @ `57e2cf4`, §21): **`FAIL`** (`QA-057` extended-length `\\?\` / `//?/` bypass + `QA-058` `overlayfs` test inode reuse `76/77`); `QA-051`, `QA-053`, `QA-054`, `QA-055`, and §18.4 verified fixed on Linux.
- **Remediation Commits Atop `8d686ad`:** `5f0adfc` (`QA-049`–`QA-056`, §18.4, overlayfs `st_dev`), `031eabc` (docs sync), `7cb68f9` (`QA-057`, `QA-058`, §21.5 #1–#4), plus this `ready_for_QA` docs sync.
- **Unchanged Non-Blocking Notes:** `QA-048` (`src/formats.blood`: trailing binary bytes past tensor `data_offsets` end) remains intentionally non-blocking because the existing sparse 2 GiB Safetensors test relies on payload > `max_span_end`; JSON header trailing garbage is already rejected.
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. Remediation Summary (`5f0adfc` + `7cb68f9`)

| Finding | Severity | Files | Fix |
|---|---|---|---|
| **`QA-049`** | **CRITICAL** | `src/model.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | `5f0adfc`: `normalize_slashes`, `with_leading_slash`, `guardrail_candidates` protecting both `move` and `share` across `\`, UNC, drive-letter, and drive-relative (`C:blobs/x`) paths. |
| **`QA-050`** | **HIGH** | `src/fs.blood`, `phase0/src/fs_ops.blood`, `tests/formats_tests.blood` | `5f0adfc`: zero-FFI PowerShell `[System.IO.DriveInfo]` fallback (`powershell.exe` then `pwsh`); `7cb68f9`: extended-length prefix stripping + line-by-line parsing in `phase0/src/fs_ops.blood`. |
| **`QA-051`** | **HIGH** | `src/migrate.blood`, `tests/migrate_tests.blood` | `5f0adfc`: recognized trailing `\` alongside `/` in `run_move`; `7cb68f9`: updated error wording to mention `'/' or '\\'` (§21.5 #4). |
| **`QA-052`** | **MEDIUM** | `src/migrate.blood`, `tests/migrate_tests.blood` | `5f0adfc`: rolled back created destination hard links (and best-effort restored already-unlinked shards) via `remove_quiet_one` on `remove_os(source)` failure. |
| **`QA-053`** | **MEDIUM** | `src/ops.blood`, `tests/formats_tests.blood` | `5f0adfc`: deduplicated trailing `/` and `\` and mixed separators; `7cb68f9`: folded Windows drive-letter case via `canonical_dir_cmp` (`C:\dir` == `c:\dir`, §21.5 #3). |
| **`QA-054`** | **MEDIUM** | `src/formats.blood`, `tests/formats_tests.blood` | `5f0adfc`: rejected `:` (drive-relative paths and NTFS ADS) in `is_safe_shard_rel_name`. |
| **`QA-055`** | **LOW** | `src/migrate.blood`, `tests/migrate_tests.blood` | `5f0adfc`: dropped stale overwritten destination entries on `move --force`; `7cb68f9`: also dropped stale diagnostics for overwritten destination paths (§21.5 #1). |
| **`QA-056`** | **LOW** | `src/ops.blood`, `src/fs.blood`, `src/migrate.blood`, `tests/formats_tests.blood` | `5f0adfc`: normalized slashes in `ops.path_is_under_root`, `ops.diag_dedup_key`, `fs.rule_matches`; `7cb68f9`: also normalized slashes in `ops.root_in_list` and `migrate.refresh_index_paths_inner` (§21.5 #2). |
| **`QA-057`** | **MEDIUM** | `src/model.blood`, `src/migrate.blood`, `src/fs.blood`, `phase0/src/fs_ops.blood`, `tests/migrate_tests.blood`, `tests/formats_tests.blood` | `7cb68f9`: added `model.strip_win_extended_prefix` (strips `\\?\`, `//?/`, and post-normalize `/?/` before drive `X:`/`X:/` and `UNC/`), applied before and after `std.path.normalize` in `with_leading_slash`, exposed & applied in `fs.win_drive_letter`, and mirrored inline in `phase0/src/fs_ops.blood` with line-by-line stdout parsing. |
| **`QA-058`** | **LOW** | `tests/migrate_tests.blood` | `7cb68f9`: allocated `bak41_swap` *before* unlinking `bak41` (with explicit `FileIdKey` inequality assert) so `overlayfs` cannot reuse the original inode during the `QA-041` rollback check. |
| **§18.4 Info** | **Info** | `src/migrate.blood`, `tests/migrate_tests.blood` | `5f0adfc`: pushed `Fs.resolve(dir)` targets alongside lexical Ollama root prefixes in `collect_ollama_root_prefixes`. |
| **Overlayfs Fix** | **Bug** | `src/migrate.blood` | `5f0adfc`: compared `src_parent` vs `dst_parent` `st_dev` in `attempt_same_fs_move`. |

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu` overlayfs, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.local/blood:$PATH"
blood check                                                          # PASS: ok: check
blood lint                                                           # PASS: exit 0 (0 errors, 0 warnings, 0 new advice; 7 pre-existing src/ advice items)
blood test                                                           # PASS: 77/77 (executed=68 cached=9 failed=0 skipped=0 refused=0)
blood test --engine vm -k "(VM)"                                     # PASS: 3/3 (cases=8 each)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS: 2,722,208 B, 0.3.0
(cd phase0 && blood load . && blood check && blood lint && blood test) # PASS: 19/19, 0 lint findings
```

**Live `QA-057` CLI Probes (`./target/modelvault` @ `7cb68f9`, `cfg.ollama_dir = "C:\\custom_ol"`):**
- `\\?\C:\custom_ol\manifests-v3\x.gguf` → `rc=1` (`refused unsafe operation`)
- `//?/C:/custom_ol/manifests-v3/y.gguf` → `rc=1` (`refused unsafe operation`)
- `\\?\c:\custom_ol\blobs\z.gguf` → `rc=1` (`refused unsafe operation`)
- `\\?\UNC\srv\share\ollama\metadata\m.json` → `rc=1` (`refused unsafe operation`)

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu`:** Built & verified on `7cb68f9` (`77/77`, `3/3` VM, `19/19` `phase0`, 4/4 `QA-057` CLI probes).
- **`aarch64-apple-darwin` (APFS) & `aarch64-unknown-linux-gnu`:** Previously `PASS` on `563efee` (§19–§20); quick smoke re-check recommended for `QA-055` and §18.4.
- **`x86_64-pc-windows-msvc`:** **Re-verification required** (cannot execute PowerShell `DriveInfo` or NTFS handle locks from Linux).

---

## 4. QA Re-Verification Checklist (`agent/qa`)

- [ ] **`QA-049` & `QA-057` (Windows + Linux):** Confirm `move --apply --force` and `share` refuse all `\`, drive-letter, drive-relative, UNC, `\\?\C:\...`, `//?/C:/...`, `\\?\c:\...`, and `\\?\UNC\...` Ollama/HF paths, and `win_drive_letter` returns `.Some('C')` for `\\?\C:\...`.
- [ ] **`QA-050` (Windows):** Confirm PowerShell `DriveInfo` returns real `C:\` and `D:\` sizes (including `\\?\` paths and multi-line output in `phase0 T5`) in `storage`, `doctor`, cross-drive `EXDEV` `move`, and `share --prune-backup`.
- [ ] **`QA-051` (Windows):** Confirm `move a.gguf new_dir\ --apply` creates `new_dir\a.gguf` and existing file `existing_f\` reports `'/' or '\\'`.
- [ ] **`QA-052` (Windows):** Confirm same-FS `move` leaves no stray destination hard link when `source` has an open read handle without `FILE_SHARE_DELETE`.
- [ ] **`QA-053` / `QA-054` / `QA-056` (Windows):** Confirm `config add-dir` deduplicates `C:\dir`, `C:\dir\`, `C:/dir/`, and `c:\dir`; `C:rel.safetensors` / ADS `:` are rejected; non-symlink unit tests pass on Windows.
- [ ] **`QA-055` / `QA-058` / §18.4 (Linux/macOS):** Confirm `blood test` passes `77/77` on `overlayfs`, `move --apply --force` onto an indexed malformed destination drops both stale entry and diagnostic, and symlinked `OLLAMA_MODELS` blocks `manifests-v3/`.
- [ ] **Honest deferrals (`ADR-009` / `QA-048`):** HTTP/TLS downloads, inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), and `QA-048` trailing binary bytes remain deferred.
