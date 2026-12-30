# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Cross-Platform Release Verification (`QA-001`–`QA-058` closed; Windows Release Hold lifted; 4-platform CI green @ `63b264d`)  
**Handoff Status:** **`ready_for_QA` — Final `v0.3.0` Docs/CI Check (`origin/agent/qa` @ `a4c3199` §22–§23; CI run `52696770825` all green)**  
**Date:** 2026-12-30

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `LegioN2004/ModelVault` (`agent/dev`; `agent/qa` and `main` untouched)
- **QA Sign-Offs Recorded:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`).
  - `v0.2.0` + `v0.3.0` (`563efee`): **`PASS`** on `x86_64-unknown-linux-gnu` (§18), `aarch64-apple-darwin` APFS incl. real `EXDEV` (§19–§20), `aarch64-unknown-linux-gnu` (§20), and `x86_64-apple-darwin` Rosetta 2 (§20).
  - `v0.3.0` (`afa89c2` / `7cb68f9`, `origin/agent/qa` @ `a4c3199`, §22–§23): **`PASS`** on **`x86_64-unknown-linux-gnu`** (`77/77`, `3/3` VM, `19/19` `phase0`, `40/40` CLI) and **`PASS` (Windows Release Hold LIFTED)** on **`x86_64-pc-windows-msvc`** (`51/77` unit w/ `0` non-symlink failures, `17/19` `phase0`, `88 PASS / 0 FAIL / 2 BLOCKED` NTFS battery, `blood bench` `PASS`).
- **Commits Atop `afa89c2`:**
  - `902a7f9`: cherry-picked zero-bill public-repo `.github/workflows/ci.yml` from `agent/qa` (`8a17610`).
  - `63b264d`: initialized isolated `cfg`/`state`/`models` index via `scan --path` before `doctor` and passed `--path` to `storage` in Unix CI smoke step (fixed run `52695889609`).
  - Docs sync updating `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md`.
- **Tags:** None (`v0.3.0` tag held pending final QA confirmation and explicit user approval).
- **Unchanged Non-Blocking / Deferred Items:** `QA-048` (binary trailing bytes past tensor `data_offsets`, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), Windows Developer Mode / Blood `0.0.25` `ENOSYS` symlink tests (`26` root / `2` `phase0`), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. 4-Platform GitHub Actions CI Verification (`63b264d` — Run `52696770825`)

- **URL:** `https://github.com/LegioN2004/ModelVault/actions/runs/52696770825` (`PUBLIC` repo, `if: github.event.repository.private == false` on every job, `permissions: contents: read`, SHA-256 double-verified Blood `0.0.25`)

| Platform | Runner | Result | Duration | Notes |
|---|---|---|---|---|
| **Linux `x86_64`** | `ubuntu-24.04` | **PASS** | `43s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Linux `arm64`** | `ubuntu-24.04-arm` | **PASS** | `39s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **macOS `arm64` (APFS)** | `macos-15` | **PASS** | `1m33s` | `load`/`check`/`lint`, `test` (`77/77`), VM (`3/3`), `phase0` (`19/19`), release `0.3.0` + isolated `scan`/`doctor`/`storage` smoke |
| **Windows `x86_64`** | `windows-latest` | **PASS** | `2m16s` | `load`/`check`/`lint`, VM (`3/3`), `QA-050`, release `0.3.0` + full Windows guardrail/`DriveInfo` CLI smoke battery; full `test`/`phase0` informational (symlink `ENOSYS` / Dev Mode off; verified `51/77` & `17/19` in run `52695889609`) |

*(Informational annotation only: `actions/checkout@v4` emitted a Node.js 20 deprecation notice, auto-running on Node.js 24.)*

---

## 3. Remediation History (`5f0adfc` + `7cb68f9`, Closed at `a4c3199`)

| Finding | Severity | Resolution |
|---|---|---|
| **`QA-049`** | **CRITICAL** | Closed (`5f0adfc`): `normalize_slashes`, `with_leading_slash`, `guardrail_candidates` protecting both `move` and `share` across `\`, UNC, drive-letter, and drive-relative (`C:blobs/x`) paths. |
| **`QA-050`** | **HIGH** | Closed (`5f0adfc` + `7cb68f9`): zero-FFI PowerShell `[System.IO.DriveInfo]` fallback (`powershell.exe` then `pwsh`), extended-length prefix stripping, and line-by-line parsing in `phase0`. Verified live on GitHub-hosted Windows (`D:\a\_temp\mv-win-smoke available_bytes=157510152192` in run `52695889609`). |
| **`QA-051`** | **HIGH** | Closed (`5f0adfc` + `7cb68f9`): trailing `\` directory intent and `'/' or '\\'` error wording (§21.5 #4). |
| **`QA-052`** | **MEDIUM** | Closed (`5f0adfc`): rollback of created destination hard links (and best-effort restore of already-unlinked shards) on `remove_os(source)` failure. |
| **`QA-053`** | **MEDIUM** | Closed (`5f0adfc` + `7cb68f9`): `config add-dir` dedup across `/`, `\`, and Windows drive-letter case (§21.5 #3). |
| **`QA-054`** | **MEDIUM** | Closed (`5f0adfc`): rejected `:` (drive-relative paths and NTFS ADS) in `is_safe_shard_rel_name`. |
| **`QA-055`** | **LOW** | Closed (`5f0adfc` + `7cb68f9`): dropped stale overwritten destination entries and diagnostics on `move --force` (§21.5 #1). |
| **`QA-056`** | **LOW** | Closed (`5f0adfc` + `7cb68f9`): normalized slashes across `ops.path_is_under_root`, `ops.diag_dedup_key`, `ops.root_in_list`, `fs.rule_matches`, and `migrate.refresh_index_paths_inner` (§21.5 #2). |
| **`QA-057`** | **MEDIUM** | Closed (`7cb68f9`): `model.strip_win_extended_prefix` strips `\\?\`, `//?/`, and post-normalize `/?/` for drive and `UNC/` paths across guardrails and `win_drive_letter`. |
| **`QA-058`** | **LOW** | Closed (`7cb68f9`): allocated `bak41_swap` before unlinking `bak41` (with `FileIdKey` inequality assert) to prevent `overlayfs` inode reuse. |
| **§18.4 / Overlayfs** | **Info / Bug** | Closed (`5f0adfc`): pushed `Fs.resolve(dir)` targets into `collect_ollama_root_prefixes`; compared `src_parent` vs `dst_parent` `st_dev` in `attempt_same_fs_move`. |

---

## 4. Final QA Check Checklist (`agent/qa`)

- [ ] Confirm `902a7f9` + `63b264d` (`.github/workflows/ci.yml`) and green [CI Run 52696770825](https://github.com/LegioN2004/ModelVault/actions/runs/52696770825) satisfy `v0.3.0` cross-platform verification across `ubuntu-24.04`, `ubuntu-24.04-arm`, `macos-15`, and `windows-latest`.
- [ ] Confirm docs sync (`README.md`, `docs/ROADMAP.md`, `docs/HANDOFF.md`) accurately reflects the lifted Windows hold, green CI, and unchanged deferrals (`QA-048`, `ADR-009`, `QA-024`, Win32 symlinks, Intel macOS native tests).
- [ ] Sign off **`v0.3.0` release tag readiness** (tagging itself remains gated on explicit user approval).
