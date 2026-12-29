# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Extended Format Inspectors, `config` Subcommand, `--watch` Mode, & `QA-042`–`QA-047` Remediation (code @ `563efee`)  
**Handoff Status:** **`PASS` — Final `v0.2.0` + `v0.3.0` Sign-Off on `x86_64-unknown-linux-gnu` & `aarch64-apple-darwin` APFS (`origin/agent/qa` @ `2250103`)**  
**Date:** 2026-12-29

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `/workspace/modelvault` (`agent/dev`; `agent/qa` and `main` untouched)
- **Prior QA Verdicts:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`, Linux + macOS Sequoia `QA-023` `PASS`).
  - `v0.2.0` mutating core (`share`, `rollback`, `move`): `agent/dev` @ `116079e` — Linux `PASS` (`origin/agent/qa` @ `b4970fa`), macOS Sequoia APFS `FAIL` (`origin/agent/qa` @ `d4f5354`, §16: `QA-042`–`QA-045`).
  - `v0.3.0` extended formats/config/watch + `QA-042`–`QA-047`: `agent/dev` @ `563efee` — **`PASS` Final Sign-Off** on **`x86_64-unknown-linux-gnu`** (`origin/agent/qa` @ `b3cb5db`, §18) and **`aarch64-apple-darwin` macOS Sequoia `15.8.3` APFS** (`origin/agent/qa` @ `2250103`, §19, user-supplied gate: `75/75`, VM `3/3`, `phase0` `19/19`, `blood bench` `6/6`, Mach-O `arm64` `2,343,495` B, `QA-001`–`QA-047` closed; approved to tag/finalize `v0.3.0`).
- **New Commits Atop `c37ce81`:** `75c331d` (code + tests), `563efee` (`ready_for_QA` docs — QA-passed SHA), `da3b399` (Linux `PASS` sync), plus this docs-only final sign-off sync (`2250103`).
- **Queued Non-Blocking Notes (§18.4, §19.3):** `collect_ollama_root_prefixes` (`src/migrate.blood`) does not yet push `Fs.resolve(...)` for symlinked custom-named `cfg.ollama_dir`/`$OLLAMA_MODELS`; `QA-048` (`src/formats.blood`) notes trailing binary bytes past tensor `data_offsets` end are accepted (JSON header trailing garbage is already rejected). Left untouched here to preserve exact code parity with QA-passed `563efee`.
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. `QA-042`–`QA-047` Remediation Summary (Atop `c37ce81`)

| Finding | Severity | Files | Fix |
|---|---|---|---|
| **`QA-042`** | **High** | `src/migrate.blood`, `tests/migrate_tests.blood` | ASCII-lowercased all `guardrail_candidates` via `modelvault.model.to_lower_ascii` so case-insensitive APFS/NTFS paths (`Blobs/`, `Manifests-v2/`, `Snapshots/`, `Metadata/`) cannot bypass `QA-035`/`QA-036`. |
| **`QA-043`** | **Medium** | `src/migrate.blood`, `tests/migrate_tests.blood` | Protected the entire `/blobs/` subtree (not just `/blobs/sha256-`), `/ollama/metadata/` and `/.ollama/metadata/`, plus `blobs/`, `manifests/`, `manifests-*/`, and `metadata/` under configured `ollama_dir`, `$OLLAMA_MODELS`, and `$HOME/.ollama/models` in both `run_move` and `run_share`. |
| **`QA-045`** | **Low** | `phase0/tests/phase0_tests.blood` | Mirrored `e38bc3d` portability pattern in `phase0.tests.T2` (`MockNonUtf8ListFs` on `MemFs` + graceful `Host` skip on APFS `0xFF` rejection). |
| **`QA-044`** | **Low** | `src/model.blood`, `src/cli.blood`, `src/ops.blood` | Added `MODELVAULT_VERSION = "0.3.0"` shared by `cli.parse_versioned` and `doctor` (note: `@cli.Command(version: "0.3.0")` stays a literal attribute). |
| **`QA-046`** | **Low** | `src/ops.blood`, `tests/formats_tests.blood` | Added `MAX_WATCH_INTERVAL_MS = 86_400_000` and `validate_watch_interval_ms`, rejecting `0` and huge intervals so `timeout_ns.to_i64()` cannot wrap negative. |
| **`QA-047`** | **Info/Low** | `src/ops.blood` | Acquired sibling advisory lock in `run_config_init` across `exists_os` check and `save_config(..., false)` (preventing self-lock while matching `run_config_add_dir`). |
| **APFS Clone Note** | **Info** | `src/model.blood`, `src/migrate.blood`, `tests/migrate_tests.blood` | Added `saved_bytes_mode: "logical_upper_bound"` to `ShareResult` and qualified `format_share_human` output as `(logical upper bound)`. |

*(Info-level `src/formats.blood` notes — `read_bounded_str` truncation UTF-8 check and conservative `contains("..")` in `is_safe_shard_rel_name` — were left unchanged to keep this remediation tightly scoped.)*

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check                                                          # PASS: ok: check
blood lint                                                           # PASS: exit 0 (0 errors, 0 warnings, 0 new advice; 7 pre-existing src/ advice items)
blood test                                                           # PASS: 75/75 (executed=66 cached=9 failed=0 skipped=0 refused=0)
blood test --engine vm -k "(VM)"                                     # PASS: 3/3 (cases=8 each)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS: 2,718,088 B (2.59 MiB), 0.3.0
(cd phase0 && blood check && blood lint && blood test)               # PASS: 19/19 (cached=3), 0 lint findings
```

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu` (WSL2):** Built & tested.
- **`aarch64-apple-darwin` (macOS Sequoia / APFS):** Re-verification required for `v0.2.0` (`QA-042`, `QA-043`, `QA-045`) and `v0.3.0`.
- **`aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows:** **Not tested.** *(Note: `origin/agent/qa` @ `80e1e7c` confirmed `--target aarch64-unknown-linux-gnu` compiles/codegens cleanly on `563efee` and stops only at linking due to missing `aarch64` cross-linker / `qemu-aarch64` on WSL2 `x86_64`; native `arm64` Linux remains `BLOCKED` / `NOT TESTED`.)*

---

## 4. QA Re-Verification Checklist (`agent/qa`)

- [ ] **`QA-042`:** Confirm `move --apply --force` refuses `Blobs/`, `Blobs/sha256-*`, `Manifests-v2/`, `Manifests/`, `Metadata/`, `.ollama/models/Blobs/`, HF `Blobs/`, and HF `Snapshots/` (Linux + macOS case-insensitive APFS), and `share` skips uppercase `Blobs/` duplicates.
- [ ] **`QA-043`:** Confirm `move --apply --force` refuses `$OLLAMA_ROOT/blobs/x.gguf`, `cd $OLLAMA_ROOT/blobs && move src rel.gguf`, `$HOME/.ollama/models/blobs/y.gguf`, and custom configured `ollama_dir` (`blobs/`, `manifests-v3/`, `metadata/`).
- [ ] **`QA-045`:** Confirm `cd phase0 && blood test` passes `19/19` on macOS Sequoia APFS as well as Linux `x86_64`.
- [ ] **`QA-044` / `QA-046` / `QA-047` / Clone Note:** Confirm `doctor --json` reports `0.3.0`, `scan`/`verify --watch --interval-ms 10000000000000` exits `1`, `config init --force` succeeds under advisory lock, and `share --json` includes `"saved_bytes_mode": "logical_upper_bound"` with `(logical upper bound)` in human output.
- [ ] **macOS Sequoia APFS Gate:** Smoke-test `v0.2.0` mutating commands + `v0.3.0` inspectors/`config`/`--watch` on case-insensitive APFS (real user model dirs untouched).
- [ ] **Honest deferrals (`ADR-009`):** HTTP/TLS downloads and user-facing inference benchmarks remain deferred; `QA-024` stays `logical_upper_bound`; `v0.1.x` (`3951b94`) sign-off remains intact.
