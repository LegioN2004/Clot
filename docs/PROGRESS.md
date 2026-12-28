# ModelVault Progress & Baseline Benchmark Log (`docs/PROGRESS.md`)

**Branch:** `agent/dev`  
**Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)`  
**Scope:** Read-Only Core `v0.1.0` (M0–M4)

---

## 1. Milestone Summary

| Milestone | Scope | Key Commits (`agent/dev`) | Status |
|---|---|---|---|
| **M0: Phase 0 & Scaffolding** | Installed Blood skill, `package.blood`, `blood-lint.json`, standalone `phase0/` package, 19-topic feasibility & cross-arch research (`docs/BLOOD-RESEARCH.md`) | `e4bcd00`–`5409330` | Complete (`19/19` Phase 0 tests pass) |
| **M1: Core Model, FS/FaultFs, Hashing & Dedup** | Domain types (`src/model.blood`), iterative symlink-safe traversal + `FaultFs` + `StorageInfo` (`src/fs.blood`), streaming XXH64/BLAKE3/SHA-256 + `PoolTasks` (`src/hash.blood`), 5-stage dedup (`src/dedup.blood`), M1 + `Tape` property tests | `71068e7`–`3b36b50`, `ce47f7e`, `e39ad8e` | Complete (`9` M1 tests pass) |
| **M2: GGUF Parser, Memory Estimator & Discovery** | Bounded 64 KiB streaming GGUF v1/v2/v3 parser + explicit-assumption memory estimator (`src/gguf.blood`), Ollama/LM Studio/HF/llama.cpp/custom adapters + overlap merge (`src/discover.blood`), M2 + `Tape` property tests | `43a8d7d`–`2adc2d8`, `d46f9fa`, `d717879` | Complete (`7` GGUF + `5` discover tests pass) |
| **M3: Atomic Index, Crash Recovery, Ops & CLI** | Atomic durable JSON index + sibling lock + stale temp cleanup (`src/index.blood`), all 7 read-only CLI operations (`src/ops.blood`), `@derive(cli.Command)` dispatcher (`src/cli.blood`), `Host`/`PoolTasks`/`StorageInfo.Host` entrypoint (`src/main.blood`), `FaultFs`/`SimFs`/`sim_fs_cut_sweep`/`Tape` + CLI E2E tests | `9b98e90`–`4e12eb5` | Complete (`7` index/crash + `2` CLI E2E tests pass) |
| **M4a: Baseline Benchmarks** | `needs`-free CPU/in-memory kernels (`tests/bench_tests.blood`, `blood bench`) and 8-metric isolated end-to-end release CLI harness (`scripts/bench.sh`) | `efe2e10`, `5c3a6e5` | Complete (all 8 metrics recorded below) |
| **M4b: Documentation & Learning Guide** | `AGENTS.md`, `README.md`, `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/LEARNING.md`, `docs/PROGRESS.md` | `2752e4a`–`925e2fb` + this commit | Complete |

---

## 2. Environment, Hardware & Toolchain Metadata

All baseline measurements below were collected from a single verified run on `agent/dev`:

- **Date (UTC):** `2026-12-28T09:37:45Z`
- **OS / Kernel:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`
- **CPU:** `AMD Ryzen 5 3500U with Radeon Vega Mobile Gfx (8 logical cores)`
- **Total RAM:** `6.73 GiB`
- **Temp Dir FS:** `tmpfs (/tmp, avail 1957316 KiB)`
- **Blood Toolchain:** `blood 0.0.25 (store vintage #e480e909)`
- **C Compiler:** `clang version 21.1.8`

---

## 3. Microbenchmarks (`blood bench`, `-O3`)

Executed via `blood bench` over `needs`-free CPU and in-memory kernels in `tests/bench_tests.blood` (`efe2e10`):

```text
name                                      median ns/iter  p95 ns/iter     MB/s  peak RSS
----------------------------------------------------------------------------------------
modelvault.tests.bench_blake3_1mb                 587385       839694   1785.2   2.8 MiB
modelvault.tests.bench_gguf_parse_header           16827        17529   1103.0   2.1 MiB
modelvault.tests.bench_index_json_100            1120181      1934343    194.5   2.8 MiB
modelvault.tests.bench_index_json_1000          10771771     15188068    202.3   8.9 MiB
modelvault.tests.bench_sha256_1mb                 633961       639610   1654.0   3.0 MiB
modelvault.tests.bench_xxh64_1mb                   85873        99793  12210.8   2.9 MiB
```

---

## 4. End-to-End Baseline Benchmarks (`./scripts/bench.sh`)

Executed against a fresh `blood build modelvault.main --release --opt 3` binary over isolated `mktemp -d` synthetic fixtures on `tmpfs` (`HOME`, `XDG_STATE_HOME`, `XDG_CONFIG_HOME`, `MODELVAULT_CONFIG`, and `MODELVAULT_INDEX` redirected inside the temp directory; real host model directories never touched):

### Metric 1 — Directory Scanning Performance
- **1,000 files** (multi-engine, cold/first-pass): `22.44 ms` (`44,554.2 files/s`)
- **1,000 files** (multi-engine, warm/cached): `16.39 ms` (`60,999.2 files/s`)
- **5,000 files** (multi-engine, cold/first-pass): `72.41 ms` (`69,049.1 files/s`)
- **5,000 files** (multi-engine, warm/cached): `77.99 ms` (`64,107.0 files/s`)
- **5,000-file scan Max RSS:** `13,988 KiB` (`13.66 MiB`)
- *Methodology note:* No root `drop_caches`; compares first-pass scan against immediate repeat warm pass on `tmpfs`.

### Metric 2 — End-to-End Streaming File Hashing (`256 MiB`)
- `scan --hash --no-index` (`256 MiB` single synthetic file): `319.31 ms` (`801.74 MiB/s`)
- `duplicates --live` (`2 x 128 MiB = 256 MiB` synthetic duplicates): `181.78 ms` (`1,408.33 MiB/s`)

### Metric 3 — Peak Memory Usage (Max RSS via `/usr/bin/time -v`)
- Streaming hash `512 MiB` file: `616.28 ms` (`830.79 MiB/s`), **Max RSS = `4,468 KiB` (`4.36 MiB`)** — confirms `O(CHUNK_SIZE)` (`1 MiB` buffer) constant memory independent of file size.
- Scanning `5,000` files (no hash): `76.61 ms`, **Max RSS = `14,144 KiB` (`13.81 MiB`)**.

### Metric 4 — Indexing Performance (`write_durable` + JSON Load)
- **100 entries:** `scan+write_durable = 7.55 ms`, `list load = 3.07 ms`, index size = `111,772 B` (`109.2 KiB`)
- **1,000 entries:** `scan+write_durable = 27.21 ms`, `list load = 20.30 ms`, index size = `1,114,307 B` (`1,088.2 KiB`)
- **5,000 entries:** `scan+write_durable = 89.16 ms`, `list load = 78.85 ms`, index size = `5,580,567 B` (`5,449.8 KiB`)

### Metric 5 — Large-File Handling (Sparse `2 GiB` GGUF `inspect`)
- `inspect --json` (`2 GiB` sparse GGUF): `3.34 ms`, **Max RSS = `3,556 KiB` (`3.47 MiB`)**
- Verified header-only bounded read (`1,120 B` parsed vs `2,147,483,648 B` file size).

### Metric 6 — Sequential vs. Concurrent Hashing (`16 x 32 MiB = 512 MiB`)
- `--concurrency 1`: `640.76 ms` (`799.05 MiB/s`, `1.00x` vs `c=1`)
- `--concurrency 4`: `279.55 ms` (`1,831.53 MiB/s`, `2.29x` vs `c=1`)
- `--concurrency auto (0)`: `225.60 ms` (`2,269.50 MiB/s`, `2.84x` vs `c=1`)

### Metric 7 — Binary Size (`modelvault.main`)
- `--dev`: `5,756,368 bytes` (`5.49 MiB`)
- `--release`: `1,948,040 bytes` (`1.86 MiB`)
- `--release --opt 3`: `1,948,040 bytes` (`1.86 MiB`)
- `--release --opt 3 (stripped)`: `1,948,040 bytes` (`1.86 MiB`)

### Metric 8 — Startup Time (`20` runs each)
- `modelvault --version`: `min=1.38 ms`, `median=1.75 ms`, `IQR=0.27 ms`, `max=2.22 ms`
- `modelvault list --json` (`10` entries): `min=1.56 ms`, `median=1.90 ms`, `IQR=0.34 ms`, `max=2.45 ms`

---

## 5. Methodological Limitations

1. **In-memory `tmpfs` backing:** End-to-end fixtures ran on `tmpfs` (`/tmp`) in WSL2; physical NVMe/SATA/HDD storage will exhibit higher cold-scan seek latency and real `fsync` overhead in `write_durable`.
2. **No root `drop_caches`:** Without root privileges, cold vs. warm scan comparisons reflect first-pass vs. immediate repeat execution on `tmpfs` rather than a cold kernel page-cache flush.
3. **Sparse 2 GiB GGUF fixture:** Metric 5 validates header-only GGUF parsing latency and RSS without reading 2 GiB of weight bytes (full streaming read throughput is measured separately in Metrics 2, 3, and 6).
