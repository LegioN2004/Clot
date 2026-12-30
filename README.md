# ModelVault

**ModelVault** is an open-source, single-binary universal local AI model management CLI written 100% in the [Blood](https://blood-lang.org/) programming language (`blood 0.0.25`) using only Blood's standard library (`std`), zero FFI, and OS subprocesses solely for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows; see [ADR-001](docs/DECISIONS.md) / [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)).

ModelVault discovers, inventories, deduplicates, inspects, and verifies local AI model weights across **Ollama**, **LM Studio**, **Hugging Face Hub caches**, **llama.cpp caches**, and **custom directories** without running background daemons, servers, or external runtime dependencies.

> **Pre-Alpha Language & Integrity Disclaimer:**
> - ModelVault (`v0.3.0`) is built with **Blood `0.0.25`**, an experimental pre-alpha systems programming language.
> - Blood's `std.hash.Blake3` and `std.crypto.Sha256` implementations are **unaudited pre-alpha standard library modules**. ModelVault uses them strictly for **content identification and integrity checksums**, not for production cryptographic security guarantees.
> - **Mutation Safety & Release Status (`v0.3.0`):** Read-only commands (`scan`, `list`, `duplicates`, `inspect`, `storage`, `verify`, `doctor`) never alter or delete model files. Mutating commands (`share`, `move`) default to `--dry-run` and require explicit `--apply`/`--yes`, with Ollama/HF guardrails (including Windows `\`, drive-letter, UNC, and `\\?\` extended-length paths) and pre-mutation rollback WALs (`rollback`). `v0.1.x` (`3951b94`) passed full Linux + macOS QA; `v0.2.0` + `v0.3.0` (`afa89c2`, `fe36b1e`) closed **`QA-001`–`QA-047` and `QA-049`–`QA-058`** (**`QA-048`** remains open/deferred Low/Info) with **`PASS`** across Linux `x86_64`, Linux `arm64`, macOS `arm64` APFS, and Windows `x86_64` NTFS (Release Hold lifted; documented Win32 symlink `ENOSYS` / Dev Mode limit enforced by CI allowlist). Automated 4-platform CI (`.github/workflows/ci.yml`) passed at `63b264d` (run `52696770825`) and `fe36b1e` (run `52697448295`); awaiting final `v0.3.0` reconciliation sign-off before tagging.

---

## Features (`v0.1.x`–`v0.3.0`)

- **Multi-Engine Model Discovery (`scan`, `list`):**
  - **Ollama:** Parses `manifests/**` JSON layers (`application/vnd.ollama.image.model`) and resolves `blobs/sha256-<hex>` with expected SHA-256 digests and GGUF magic probing.
  - **LM Studio:** Discovers `.gguf`, `.safetensors`, `.bin`/`.pt`/`.pth`, and `.mlx` weights under `<publisher>/<repo>/`.
  - **Hugging Face Cache:** Walks `models--<org>--<repo>/snapshots/<rev>/**`, resolves relative symlinks into `blobs/<hash>`, and captures 64-hex expected SHA-256 digests.
  - **llama.cpp:** Discovers `.gguf` files, recognizing split shards (`*-NNNNN-of-MMMMM.gguf`) and multimodal projectors (`mmproj-*.gguf`).
  - **Custom Directories:** Scans `custom_dirs` and explicit `--path` targets, consolidating cross-adapter symlink overlaps without double-counting storage or collapsing distinct hard links.
- **Two-Phase Streaming Deduplication (`duplicates`):**
  - Collapses existing hard links via `FileIdentity` (`dev`, `inode_low`, `inode_high`) so shared storage is accurately accounted as `0` recoverable bytes.
  - Groups remaining physical files by exact byte size, prefilters size collisions with partial **XXH64** (64 KiB head/mid/tail windows), and **mandates full streaming BLAKE3** (`1 MiB` reusable buffer, constant heap memory) before declaring duplicates.
  - Verifies pre/post `stat_fd` and `stat_follow_os` to catch files modified mid-scan (`FileChangedMidScan`), excluding volatile files per-entry rather than aborting or recording stale hashes.
- **Streaming GGUF v1/v2/v3 Inspection & Memory Estimation (`inspect`):**
  - Reads headers, key-value metadata, and tensor descriptors through a bounded `64 KiB` read-ahead window (`Fs.open(ReadNonBlock)` + `Fs.stat_fd` + `Fs.read_at`) — never loads model payloads into memory.
  - Hardened against malformed or adversarial GGUF inputs (bounds checks, checked arithmetic, UTF-8 validation, iterative array skipping).
  - Computes explicit-assumption RAM/VRAM estimates (weights + exact GQA KV cache or `weights / 8` heuristic + runtime scratch overhead).
- **Storage Accounting, Integrity Verification & Health Diagnostics (`storage`, `verify`, `doctor`):**
  - Reports logical vs unique physical bytes, hard-link savings, recoverable duplicate bytes, and filesystem capacity (`StorageInfo`).
  - Verifies indexed baselines, live metadata, streaming BLAKE3/SHA-256 digests (including Ollama/HF `expected_sha256`), and GGUF headers.
  - Runs environment, index integrity, stale temp-file, symlink/permission traversal, and disk-space checks.
- **Crash-Consistent Atomic Index:**
  - Persists `VaultIndex` via advisory sibling locking (`index.json.lock`) and `std.sys.Fs.write_durable(..., SyncMode.Ordered)` (`O_EXCL` temp file -> write -> flush -> atomic rename -> dir sync).
- **Safe Deduplication Sharing, Rollback & Migration (`v0.2.0`: `share`, `rollback`, `move`):**
  - `share` and `move` default to `--dry-run` and require explicit `--apply`/`--yes`, with Ollama/HF immutability guardrails (including Windows `\`, drive-letter, drive-relative, UNC, and `\\?\` extended-length paths), `EXDEV` 2-phase copy+re-read-verify+commit, atomic llama.cpp split-shard group moves, and pre-mutation rollback WALs (`rollback <tx_id>`).
- **Extended Formats, Config & Watch Workflows (`v0.3.0`):**
  - Bounded read-only inspection for `.safetensors`, `.onnx`, MLX/Safetensors package directories, and split-shard GGUF groups; atomic `config <init|show|add-dir|validate>` management; signal-safe `scan --watch` and `verify --watch`.
- **Zero-Bill 4-Platform CI (`.github/workflows/ci.yml`):**
  - Public-repo GitHub Actions matrix (`ubuntu-24.04`, `ubuntu-24.04-arm`, `macos-15` APFS, `windows-latest` NTFS) running SHA-256-verified Blood `0.0.25` builds, checks, lint, tests, and isolated CLI smoke checks (all green on run `52696770825` @ `63b264d`).

---

## Prerequisites & Build Instructions

ModelVault pins **Blood `0.0.25`** (`toolchain: "0.0.25"` in `package.blood`) and requires **Clang 16+** (for Blood native linking). No external `blood pkg` dependencies or internet access are required.

```sh
# Ensure Blood 0.0.25 is on PATH
export PATH="$HOME/.blood/bin:$PATH"
blood --version
# Expected: blood 0.0.25 (store vintage #e480e909)

# Bind/verify the package, run static checks, and run the test suite
blood load .
blood check
blood lint
blood test

# Build optimized native release binary
blood build modelvault.main --release --opt 3 -o target/modelvault

# Verify binary
./target/modelvault --version
./target/modelvault --help
```

*(Optionally place `./target/modelvault` on your `PATH`, e.g. `~/.local/bin/modelvault`.)*

---

## CLI Command Reference

### Global Flags

Accepted both **before** and **after** the subcommand:

| Flag | Description |
|---|---|
| `-j, --json` | Emit strictly valid RFC 8259 JSON on `stdout` only |
| `-c, --config PATH` | Override config JSON file path |
| `-i, --index PATH` | Override persistent index JSON file path |
| `-q, --quiet` | Suppress non-error progress and warnings on `stderr` |
| `-v, --verbose` | Emit verbose diagnostics on `stderr` |
| `-V, --version` | Print version and exit `0` |
| `-h, --help` | Print help and exit `0` |

### Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success (including `doctor` with `status: "ok"` or `"warn"`) |
| `1` | Operational error, corrupt index, verification failure (`verify`), or `doctor` error |
| `2` | CLI usage / argument parsing error |

---

### `modelvault scan`

Discover local AI models across configured/default engine roots (or explicit `--path` targets) and atomically update the persistent index.

```sh
# Discover all default/configured engines and parse GGUF headers
modelvault scan

# Also compute streaming BLAKE3 and SHA-256 digests in parallel
modelvault scan --hash --sha256 --concurrency 4

# Scan an isolated directory without touching default $HOME roots or writing the index
modelvault scan --path /path/to/models --no-index --json

# Rebuild a corrupt or stale index from scratch
modelvault scan --rebuild
```

Flags: `-p, --path DIR` (repeatable), `--ollama-dir DIR`, `--lmstudio-dir DIR`, `--hf-dir DIR`, `--llamacpp-dir DIR`, `--hash`, `--sha256`, `--no-index`, `--rebuild`, `--concurrency N`, `--watch`, `--interval-ms MS`, `--max-cycles N`.

---

### `modelvault list`

List indexed models (or live-scan with `--live` / `--path`) with filtering and sorting.

```sh
# List indexed models sorted by size descending
modelvault list --sort size

# Filter by engine and format as JSON
modelvault list --engine lmstudio --format gguf --min-size 1073741824 --json

# Live-scan a directory without a pre-existing index
modelvault list --path /path/to/models
```

Flags: `-p, --path DIR`, `--live`, `-e, --engine ENGINE` (`ollama|lmstudio|huggingface|llamacpp|custom`), `-f, --format FORMAT` (`gguf|safetensors|pytorch|onnx|mlx|unknown`), `--min-size BYTES`, `-s, --sort KEY` (`size|name|modified|engine`).

---

### `modelvault duplicates`

Detect byte-identical duplicate models (via size -> XXH64 prefilter -> full streaming BLAKE3) separately from existing hard-linked files. Never deletes or modifies files.

```sh
modelvault duplicates
modelvault duplicates --live --concurrency 4 --json
modelvault duplicates --path /path/to/models
```

Flags: `-p, --path DIR`, `--live`, `--concurrency N`.

---

### `modelvault inspect <PATH_OR_ID>`

Inspect a GGUF v1/v2/v3 file (single or split-shard `*-NNNNN-of-MMMMM.gguf` group), `.safetensors` file, `.onnx` file, or MLX/Safetensors package directory (or `config.json` / `model.safetensors.index.json`), or a `blake3:<hex>` ID resolved via index. Reports metadata, quantization/dtype breakdown, missing shards, optional tensor/initializer table, and explicit-assumption memory requirements.

```sh
# Inspect a GGUF file (or split-shard group) with default assumptions (metadata ctx or 4096, F16 KV, batch 512)
modelvault inspect /path/to/model.gguf

# Override context length, KV precision (8-bit Q8_0 KV), batch size, and include tensors
modelvault inspect /path/to/model.gguf --ctx 8192 --kv-bits 8 --batch 256 --tensors --json

# Inspect Safetensors, ONNX, or an MLX/Safetensors package directory
modelvault inspect /path/to/model.safetensors --tensors
modelvault inspect /path/to/model.onnx
modelvault inspect /path/to/mlx-model-dir --json

# Inspect an indexed model by BLAKE3 ID
modelvault inspect blake3:<64-hex>
```

Flags: `--ctx N`, `--kv-bits 8|16|32`, `--batch N`, `--tensors`.

---

### `modelvault storage`

Summarize logical storage vs unique physical storage, hard-link savings, recoverable duplicate bytes, per-engine/per-format breakdowns, and disk capacity.

```sh
modelvault storage
modelvault storage --live --json
modelvault storage --path /path/to/models
```

Flags: `-p, --path DIR`, `--live`, `--concurrency N`.

---

### `modelvault verify [PATH_OR_ID]`

Verify indexed models (or a single path / `blake3:<hex>` ID) against live filesystem metadata, streaming BLAKE3/SHA-256 digests (including Ollama manifest and HF blob `expected_sha256`), and GGUF header validity. Exits with code `1` if any file is missing, modified, hash-mismatched, or has an invalid GGUF header.

```sh
# Full verification of all indexed models
modelvault verify --all

# Fast metadata-only check (size, mtime, dev/inode)
modelvault verify --quick

# Direct file verification (works without an index)
modelvault verify /path/to/model.gguf --json
```

Flags: `--all`, `--quick`, `--watch`, `--interval-ms MS`, `--max-cycles N`.

---

### `modelvault config <init|show|add-dir|validate>`

Manage the `schema_version: 1` configuration file atomically via sibling advisory locking and `write_durable`.

```sh
modelvault config init              # create default config (refuses overwrite without --force)
modelvault config show --json       # print resolved config path and active settings
modelvault config add-dir /models   # normalize and append a custom directory (deduplicated)
modelvault config validate --json   # validate JSON, schema_version, and directory existence
```

---

### `modelvault doctor`

Run health diagnostics across configuration, index schema integrity, stale temp files from interrupted writes, engine root permissions, traversal health (broken symlinks, symlink loops, non-UTF-8 filenames), disk capacity thresholds, and runtime capabilities.

```sh
modelvault doctor
modelvault doctor --min-free-bytes 10737418240 --json
modelvault doctor --path /path/to/custom_models
```

Flags: `-p, --path DIR`, `--min-free-bytes BYTES` (default `1073741824` = 1 GiB).

---

## Configuration & Index Paths

Precedence order:

1. **Config file:** `--config PATH` -> `$MODELVAULT_CONFIG` -> `$XDG_CONFIG_HOME/modelvault/config.json` -> `$HOME/.config/modelvault/config.json`
2. **Index file:** `--index PATH` -> `$MODELVAULT_INDEX` -> `$XDG_STATE_HOME/modelvault/index.json` -> `$HOME/.local/state/modelvault/index.json`

Example `config.json` (`schema_version: 1`):

```json
{
  "schema_version": 1,
  "custom_dirs": ["/mnt/models/gguf"],
  "ollama_dir": null,
  "lmstudio_dir": null,
  "hf_cache_dir": null,
  "llamacpp_dir": null,
  "ignore_patterns": ["*.tmp*", "*.part"]
}
```

---

## Documentation Index

| Document | Purpose |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Contributor/agent workflow, pinned Blood `0.0.25` rules, safety boundaries, and module map |
| [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | Traceability matrix mapping requirements (`R1`–`R4`) and acceptance criteria to code and tests |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Typed effects, replaceable FS layers, GGUF streaming parser, index durability, and `share`/`rollback`/`move` protocol design |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Phased release plan & gap audit: `v0.1.0`–`v0.1.x` Read-Only Core, `v0.2.0` (`share`/`rollback`/`move`), `v0.3.0` extended formats & 4-platform CI, and `v0.3.0+` |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Architectural Decision Records (`ADR-001` through `ADR-009`) |
| [`docs/BLOOD-RESEARCH.md`](docs/BLOOD-RESEARCH.md) | Phase 0 feasibility experiments (Topics 1–19) and cross-architecture target findings |
| [`docs/LEARNING.md`](docs/LEARNING.md) | Educational Blood & systems-programming guide grounded in ModelVault's implementation |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | Milestone & baseline benchmark log |
| [`docs/HANDOFF.md`](docs/HANDOFF.md) | External QA & security handoff checklist (latest: `v0.3.0` Windows hold lifted, 4-platform CI green) |
