# ModelVault External QA & Security Handoff (`docs/HANDOFF.md`)

**Prepared For:** External QA & Security Review Team  
**Release Scope:** ModelVault `v0.3.0` — Extended Format Inspectors, `config` Subcommand, & `--watch` Mode (atop hardened `v0.2.0` @ `2e219a3`)  
**Handoff Status:** **`ready_for_QA` on `x86_64-unknown-linux-gnu` (`v0.1.x` @ `3951b94` approved; `v0.2.0` @ `116079e` Linux `PASS` @ `origin/agent/qa` `b4970fa`; macOS Sequoia APFS `v0.2.0`/`v0.3.0` pending)**  
**Date:** 2026-12-29

---

## 1. Git Identity & Reviewed Baselines

- **Repository:** `/workspace/modelvault` (`agent/dev`; `agent/qa` and `main` untouched)
- **Prior QA Verdicts:**
  - `v0.1.x` read-only core: `agent/dev` @ `3951b94` — Final sign-off (`origin/agent/qa` @ `2f318e5`, Linux + macOS Sequoia `QA-023` `PASS`).
  - `v0.2.0` mutating core (`share`, `rollback`, `move`): `agent/dev` @ `116079e` — **`PASS` on `x86_64-unknown-linux-gnu`** (`origin/agent/qa` @ `b4970fa`, closing `QA-035`–`QA-041`; macOS APFS pending).
- **New Commits Atop `116079e`:**
  1. `2e219a3` — `v0.2.0` non-blocking hardening (`docs/QA-REPORT.md` §15.4: gate `restore_dst` on `restore_src` in `commit_multi_shard_force_with_backups`, clean up `created_baks` on post-rename `sync_dir_best_effort` errors, non-same-path + symlink `bad_ts` and asymmetric `restore_src` `FaultFs` test) + Linux `PASS` sync.
  2. `v0.3.0` feature + docs commits immediately following `2e219a3` (`git log --oneline 116079e..HEAD`).
- **Disclaimers:** Blood `0.0.25 (store vintage #e480e909)` is pre-alpha; `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity checks, not production cryptographic guarantees.

---

## 2. `v0.3.0` Scope Summary (`ADR-009`)

| Feature | Files | Key Guarantees |
|---|---|---|
| **Safetensors inspector** | `src/formats.blood`, `src/ops.blood`, `src/cli.blood` | `<= 64 MiB` JSON header via zero-copy `std.json.Cursor` (no HashDoS `Map`), zero-alloc `std.bytes.validate_utf8`, overflow-checked `shape * dtype`, overlapping span rejection, `<= 64 KiB` fast path via `parse_safetensors_bytes`, sparse 2 GiB streaming verified. |
| **ONNX inspector** | `src/formats.blood`, `src/ops.blood`, `src/cli.blood` | Bounded iterative protobuf wire header decoder (`OnnxSource` `64 KiB` `read_at` window + offset skipping, `<= 64 KiB` fast path via `parse_onnx_bytes`), rejects deprecated groups / field 0 / truncated varints / bad UTF-8. |
| **MLX / Safetensors package dir** | `src/formats.blood`, `src/ops.blood`, `src/cli.blood` | Parses `config.json` and `model.safetensors.index.json` (traversal guard `SafetyRefused`), detects missing shards, reuses `gguf.estimate_memory_with_file_size` for exact GQA KV cache when dims exist, sets `mlx_qualified = true` only on `.mlx` files / `quantization.bits` / explicit MLX metadata. |
| **Split-shard GGUF `inspect`** | `src/ops.blood` | Aggregates `*-NNNNN-of-MMMMM.gguf` groups (missing indices, arch consistency, combined size/tensors/params/memory estimate) via `@std.Json(omit_empty) shard_group`, preserving backward-compatible `InspectResult.gguf`. |
| **`modelvault config`** | `src/index.blood`, `src/ops.blood`, `src/cli.blood` | `init` (refuses overwrite without `--force`), `show`, `add-dir` (normalized + deduplicated), `validate` (strict `schema_version = 1`, warns on missing dirs), durable `write_durable` under sibling advisory lock. |
| **`scan --watch` / `verify --watch`** | `src/ops.blood`, `src/cli.blood` | Bounded cross-platform polling (`--interval-ms`, `--max-cycles`) using `std.sys.Signals` (`SIGINT`/`SIGTERM`), 10 ms early-wakeup safeguard, metadata fingerprint skip to avoid redundant index writes/hashes. |

---

## 3. Verification Gates (`x86_64-unknown-linux-gnu`, `blood 0.0.25 #e480e909`)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check          # PASS: ok: check
blood lint           # PASS: exit 0 (0 errors, 0 warnings, 0 new advice; 7 pre-existing src/ advice items)
blood test           # PASS: 74/74 (executed=66 cached=8 failed=0 skipped=0 refused=0)
blood test --engine vm -k "(VM)"   # PASS: 3/3 (cases=8 each)
blood build modelvault.main --release --opt 3 -o target/modelvault   # PASS: 2,709,896 B (2.58 MiB), 0.3.0
blood bench          # PASS: 6/6 kernels (-O3; run prior to lint-only cleanup)
(cd phase0 && blood check && blood lint && blood test)               # PASS: 19/19, 0 lint findings
```

**Platform Coverage:**
- **`x86_64-unknown-linux-gnu` (WSL2):** Built & tested.
- **`aarch64-apple-darwin` (macOS Sequoia / APFS), `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows:** **Not tested for `v0.2.0` mutating commands or `v0.3.0` features.**

---

## 4. QA Verification Checklist (`agent/qa`)

- [ ] **Hardened `v0.2.0` (`2e219a3`):** Audit `commit_multi_shard_force_with_backups` (`restore_src` gate + `created_baks` cleanup on `sync_dir_best_effort` error) and `QA-037`/`QA-040` regression tests in `tests/migrate_tests.blood`.
- [ ] **Format inspectors (`src/formats.blood`):** Fuzz/adversarially test Safetensors (huge header, overlaps, dtype mismatches, sparse file), ONNX (bad wire types, field 0, truncated varints/lengths), MLX/Safetensors package dirs (missing shards, `../` traversal in `weight_map`, plain `.safetensors` staying `mlx_qualified: false`), and split-shard GGUF aggregation (`missing_shards`, arch mismatch, backward-compatible single-file `InspectResult` JSON).
- [ ] **`modelvault config`:** Verify `init`, overwrite refusal, `--force`, `add-dir` normalization/dedup, `validate` warnings vs corrupt schema errors, and `FaultFs` atomicity.
- [ ] **`scan --watch` / `verify --watch`:** Verify `--interval-ms 0` rejection, `--max-cycles 2`, clean `SIGINT`/`SIGTERM` shutdown (`0` exit code on `scan --watch`), and unchanged-index skip behavior.
- [ ] **Honest deferrals (`ADR-009`):** Confirm HTTP/TLS downloads and user-facing inference benchmarks remain explicitly deferred, `QA-024` stays `logical_upper_bound`, and `v0.1.x` (`3951b94`) sign-off remains intact.
- [ ] **External platform gate:** macOS Sequoia APFS smoke testing of `v0.2.0` mutating commands (`share`, `rollback`, `move`, `/tmp -> /private/tmp`) + `v0.3.0` inspectors/config/watch.
