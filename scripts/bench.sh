#!/usr/bin/env bash
set -euo pipefail

# ModelVault M4a End-to-End Baseline Benchmark Harness (8 Metrics)
# Safety invariants:
# - Uses mktemp -d ONLY; cleans up all temp files and binaries via trap.
# - Isolates HOME, XDG_STATE_HOME, XDG_CONFIG_HOME, --index, and --config inside TMP_DIR.
# - Never reads ~/.ollama, ~/.lmstudio, ~/.cache/huggingface, ~/.cache/llama.cpp, or target/.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
export PATH="${HOME}/.blood/bin:${PATH}"

if ! command -v blood >/dev/null 2>&1; then
    echo "error: blood compiler not found on PATH" >&2
    exit 1
fi
if ! command -v python3 >/dev/null 2>&1; then
    echo "error: python3 is required for benchmark timing and synthetic fixture generation" >&2
    exit 1
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/modelvault-bench.XXXXXX")"
cleanup() {
    local rc=$?
    rm -rf "${TMP_DIR}" || true
    return "${rc}"
}
trap cleanup EXIT INT TERM

# Isolate all environment paths inside TMP_DIR
export HOME="${TMP_DIR}/fake_home"
export XDG_STATE_HOME="${TMP_DIR}/xdg_state"
export XDG_CONFIG_HOME="${TMP_DIR}/xdg_config"
export MODELVAULT_CONFIG="${TMP_DIR}/empty_config.json"
export MODELVAULT_INDEX="${TMP_DIR}/default_index.json"
mkdir -p "${HOME}" "${XDG_STATE_HOME}" "${XDG_CONFIG_HOME}" "${TMP_DIR}/bin"

cat > "${MODELVAULT_CONFIG}" <<'EOF'
{
  "schema_version": 1,
  "custom_dirs": [],
  "ignore_patterns": []
}
EOF

echo "========================================================================"
echo "ModelVault Baseline Benchmarks (scripts/bench.sh)"
echo "========================================================================"
echo "Date (UTC):      $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "OS / Kernel:     $(uname -srm)"
CPU_MODEL="$(awk -F: '/model name/{gsub(/^[ \t]+/, "", $2); print $2; exit}' /proc/cpuinfo || echo "unknown")"
CPU_CORES="$(nproc 2>/dev/null || echo "unknown")"
MEM_TOTAL_KB="$(awk '/MemTotal/{print $2; exit}' /proc/meminfo || echo "0")"
MEM_TOTAL_GIB="$(python3 -c "print(f'{int(${MEM_TOTAL_KB}) / (1024*1024):.2f} GiB')")"
FS_INFO="$(df -T "${TMP_DIR}" | awk 'NR==2{print $2 " (" $7 ", avail " $5 " KiB)"}')"
BLOOD_VER="$(blood --version)"
CLANG_VER="$(clang --version | head -n 1)"
echo "CPU:             ${CPU_MODEL} (${CPU_CORES} logical cores)"
echo "Total RAM:       ${MEM_TOTAL_GIB}"
echo "Temp Dir FS:     ${FS_INFO}"
echo "Blood Toolchain: ${BLOOD_VER}"
echo "C Compiler:      ${CLANG_VER}"
echo "Temp Root:       ${TMP_DIR} (synthetic isolated fixtures only)"
echo ""

# ----------------------------------------------------------------------------
# Metric 7: Build Variants & Binary Sizes
# ----------------------------------------------------------------------------
echo "--- Metric 7: Binary Size ---"
cd "${REPO_ROOT}"

BIN_DEV="${TMP_DIR}/bin/modelvault-dev"
BIN_REL="${TMP_DIR}/bin/modelvault-release"
BIN_OPT3="${TMP_DIR}/bin/modelvault-release-opt3"
BIN_STRIP="${TMP_DIR}/bin/modelvault-release-opt3-stripped"

blood build modelvault.main --dev -o "${BIN_DEV}" >/dev/null
blood build modelvault.main --release -o "${BIN_REL}" >/dev/null
blood build modelvault.main --release --opt 3 -o "${BIN_OPT3}" >/dev/null
cp "${BIN_OPT3}" "${BIN_STRIP}"
strip "${BIN_STRIP}"

python3 - "${BIN_DEV}" "${BIN_REL}" "${BIN_OPT3}" "${BIN_STRIP}" <<'PY'
import os, sys
labels = [
    ("--dev", sys.argv[1]),
    ("--release", sys.argv[2]),
    ("--release --opt 3", sys.argv[3]),
    ("--release --opt 3 (stripped)", sys.argv[4]),
]
for label, path in labels:
    sz = os.path.getsize(path)
    print(f"  {label:<32s} {sz:>12,d} bytes ({sz / (1024*1024):.2f} MiB)")
PY
echo ""

BIN="${BIN_OPT3}"

# Python helper script for timing, RSS measurement, stats, and synthetic fixtures
HELPER="${TMP_DIR}/bench_helper.py"
cat > "${HELPER}" <<'PY'
import json
import os
import re
import statistics
import struct
import subprocess
import sys
import time

def make_minimal_gguf_v3(tensor_count=2, data_bytes_pad=64, declare_tensor_bytes=None):
    # Builds a valid GGUF v3 header with 9 KV pairs and `tensor_count` tensors.
    buf = bytearray()
    buf += b"GGUF"
    buf += struct.pack("<IQQ", 3, tensor_count, 9)

    def push_str(s):
        b = s.encode("utf-8")
        buf.extend(struct.pack("<Q", len(b)))
        buf.extend(b)

    def push_kv_str(k, v):
        push_str(k)
        buf.extend(struct.pack("<I", 8))
        push_str(v)

    def push_kv_u32(k, v):
        push_str(k)
        buf.extend(struct.pack("<II", 4, v))

    push_kv_str("general.architecture", "llama")
    push_kv_str("general.name", "bench-synthetic-llama")
    push_kv_u32("general.file_type", 15)
    push_kv_u32("general.alignment", 32)
    push_kv_u32("llama.context_length", 8192)
    push_kv_u32("llama.embedding_length", 4096)
    push_kv_u32("llama.block_count", 32)
    push_kv_u32("llama.attention.head_count", 32)
    push_kv_u32("llama.attention.head_count_kv", 8)

    # Tensor infos
    cur_off = 0
    for i in range(tensor_count):
        push_str(f"blk.{i}.weight")
        if declare_tensor_bytes is not None and i == 0:
            # 1D F32 tensor of declare_tensor_bytes // 4 elements
            elems = declare_tensor_bytes // 4
            buf.extend(struct.pack("<IQIQ", 1, elems, 0, cur_off))
            cur_off += elems * 4
        else:
            # 1D F32 tensor of 16 elements = 64 bytes
            buf.extend(struct.pack("<IQIQ", 1, 16, 0, cur_off))
            cur_off += 64
        rem = cur_off % 32
        if rem != 0:
            cur_off += 32 - rem

    rem = len(buf) % 32
    if rem != 0:
        buf.extend(b"\x00" * (32 - rem))
    if declare_tensor_bytes is None:
        buf.extend(b"\x11" * max(cur_off, data_bytes_pad))
    return bytes(buf)

def create_multi_engine_tree(root, total_files):
    # Distributes `total_files` across simulated Ollama, LM Studio, HF, llama.cpp, and Custom trees.
    ollama_dir = os.path.join(root, "ollama")
    lms_dir = os.path.join(root, "lmstudio")
    hf_dir = os.path.join(root, "hf")
    llama_dir = os.path.join(root, "llamacpp")
    custom_dir = os.path.join(root, "custom")
    for d in (
        os.path.join(ollama_dir, "manifests", "registry.ollama.ai", "library"),
        os.path.join(ollama_dir, "blobs"),
        lms_dir,
        hf_dir,
        llama_dir,
        custom_dir,
    ):
        os.makedirs(d, exist_ok=True)

    tiny_gguf = make_minimal_gguf_v3(tensor_count=2)
    dummy_st = b'{"__metadata__": {"format": "pt"}}' + b"\x00" * 96

    n_ollama = total_files // 10
    n_lms = (total_files * 3) // 10
    n_hf = (total_files * 3) // 10
    n_llama = (total_files * 15) // 100
    n_custom = total_files - (n_ollama + n_lms + n_hf + n_llama)

    for i in range(n_ollama):
        digest_hex = f"{i:064x}"
        blob_path = os.path.join(ollama_dir, "blobs", f"sha256-{digest_hex}")
        with open(blob_path, "wb") as f:
            f.write(tiny_gguf)
        man_dir = os.path.join(ollama_dir, "manifests", "registry.ollama.ai", "library", f"model_{i % 50}")
        os.makedirs(man_dir, exist_ok=True)
        man_path = os.path.join(man_dir, f"tag_{i}")
        manifest = {
            "schemaVersion": 2,
            "layers": [
                {
                    "mediaType": "application/vnd.ollama.image.model",
                    "digest": f"sha256:{digest_hex}",
                    "size": len(tiny_gguf),
                }
            ],
        }
        with open(man_path, "w") as f:
            json.dump(manifest, f)

    for i in range(n_lms):
        d = os.path.join(lms_dir, f"pub_{i % 20}", f"repo_{i % 50}")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"weights_{i}.safetensors"), "wb") as f:
            f.write(dummy_st)

    for i in range(n_hf):
        snap_dir = os.path.join(hf_dir, f"models--org_{i % 20}--model_{i % 50}", "snapshots", f"rev_{i}")
        os.makedirs(snap_dir, exist_ok=True)
        with open(os.path.join(snap_dir, f"shard_{i}.safetensors"), "wb") as f:
            f.write(dummy_st)

    for i in range(n_llama):
        sub = os.path.join(llama_dir, f"bucket_{i % 25}")
        os.makedirs(sub, exist_ok=True)
        with open(os.path.join(sub, f"llama_{i}.gguf"), "wb") as f:
            f.write(tiny_gguf)

    for i in range(n_custom):
        sub = os.path.join(custom_dir, f"dir_{i % 25}")
        os.makedirs(sub, exist_ok=True)
        with open(os.path.join(sub, f"custom_{i}.safetensors"), "wb") as f:
            f.write(dummy_st)

    return ollama_dir, lms_dir, hf_dir, llama_dir, custom_dir

def run_timed(cmd, measure_rss=False):
    if measure_rss:
        full_cmd = ["/usr/bin/time", "-v"] + cmd
    else:
        full_cmd = cmd
    t0 = time.perf_counter_ns()
    proc = subprocess.run(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    t1 = time.perf_counter_ns()
    elapsed_ms = (t1 - t0) / 1_000_000.0
    if proc.returncode != 0:
        sys.stderr.write(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n")
        sys.stderr.write(proc.stderr + "\n")
        sys.exit(proc.returncode)
    max_rss_kb = None
    if measure_rss:
        m = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", proc.stderr)
        if m:
            max_rss_kb = int(m.group(1))
    return elapsed_ms, proc.stdout, max_rss_kb

def write_pattern_file(path, size_mb, seed_byte):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    chunk_1mb = bytes([((i * 31 + seed_byte) & 0xFF) for i in range(65536)]) * 16
    with open(path, "wb") as f:
        for _ in range(size_mb):
            f.write(chunk_1mb)

def percentile_sorted(xs, p):
    idx = (len(xs) - 1) * p
    lo = int(idx)
    hi = min(lo + 1, len(xs) - 1)
    frac = idx - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac

def main():
    action = sys.argv[1]
    bin_path = sys.argv[2]
    tmp_dir = sys.argv[3]

    if action == "metric1_scan":
        print("--- Metric 1: Directory Scanning Performance ---")
        drop_note = "no root drop_caches; first-pass vs immediate repeat warm pass"
        for count in (1000, 5000):
            tree_dir = os.path.join(tmp_dir, f"scan_{count}")
            od, ld, hd, cd, cust = create_multi_engine_tree(tree_dir, count)
            cmd = [
                bin_path, "--json", "--quiet", "scan", "--no-index",
                "--ollama-dir", od, "--lmstudio-dir", ld, "--hf-dir", hd,
                "--llamacpp-dir", cd, "--path", cust,
            ]
            t_cold, out1, _ = run_timed(cmd)
            res1 = json.loads(out1)
            assert res1["models_found"] == count, f"expected {count}, got {res1['models_found']}"
            t_warm, out2, rss_kb = run_timed(cmd, measure_rss=(count == 5000))
            rate_cold = count / (t_cold / 1000.0)
            rate_warm = count / (t_warm / 1000.0)
            print(f"  {count} files (multi-engine, cold/first-pass): {t_cold:8.2f} ms ({rate_cold:9.1f} files/s)")
            print(f"  {count} files (multi-engine, warm/cached):     {t_warm:8.2f} ms ({rate_warm:9.1f} files/s)")
            if rss_kb is not None:
                print(f"  5000-file scan Max RSS:                      {rss_kb:8d} KiB ({rss_kb/1024:.2f} MiB)")
        print(f"  Note: {drop_note}")
        print("")

    elif action == "metric2_hash":
        print("--- Metric 2: End-to-End Streaming File Hashing (256 MiB) ---")
        d1 = os.path.join(tmp_dir, "hash_256m")
        f1 = os.path.join(d1, "model_256m.safetensors")
        write_pattern_file(f1, 256, 17)
        t_scan, out1, _ = run_timed([bin_path, "--json", "--quiet", "scan", "--hash", "--no-index", "--path", d1])
        r1 = json.loads(out1)
        assert r1["hashed_count"] == 1
        assert r1["total_bytes"] == 256 * 1024 * 1024
        mbps1 = 256.0 / (t_scan / 1000.0)
        print(f"  scan --hash --no-index (256 MiB):            {t_scan:8.2f} ms ({mbps1:8.2f} MiB/s)")

        # Duplicate pair of 128 MiB each (256 MiB total hashed by duplicates --live)
        d2 = os.path.join(tmp_dir, "hash_dup_256m")
        write_pattern_file(os.path.join(d2, "a.safetensors"), 128, 42)
        write_pattern_file(os.path.join(d2, "b.safetensors"), 128, 42)
        t_dup, out2, _ = run_timed([bin_path, "--json", "--quiet", "duplicates", "--live", "--path", d2])
        r2 = json.loads(out2)
        assert r2["total_duplicate_files"] == 2
        mbps2 = 256.0 / (t_dup / 1000.0)
        print(f"  duplicates --live (2x128 MiB = 256 MiB):     {t_dup:8.2f} ms ({mbps2:8.2f} MiB/s)")

        # Clean up large fixtures immediately
        subprocess.run(["rm", "-rf", d1, d2], check=True)
        print("")

    elif action == "metric3_rss":
        print("--- Metric 3: Peak Memory Usage (Max RSS via /usr/bin/time -v) ---")
        d512 = os.path.join(tmp_dir, "rss_512m")
        f512 = os.path.join(d512, "model_512m.safetensors")
        write_pattern_file(f512, 512, 99)
        t_512, out512, rss_512 = run_timed(
            [bin_path, "--json", "--quiet", "scan", "--hash", "--no-index", "--path", d512],
            measure_rss=True,
        )
        r512 = json.loads(out512)
        assert r512["hashed_count"] == 1
        assert r512["total_bytes"] == 512 * 1024 * 1024
        mbps_512 = 512.0 / (t_512 / 1000.0)
        print(f"  Streaming hash 512 MiB file:                 {t_512:8.2f} ms ({mbps_512:8.2f} MiB/s), Max RSS = {rss_512} KiB ({rss_512/1024:.2f} MiB)")
        subprocess.run(["rm", "-rf", d512], check=True)

        # Reuse scan_5000 tree if present
        tree_5000 = os.path.join(tmp_dir, "scan_5000")
        od = os.path.join(tree_5000, "ollama")
        ld = os.path.join(tree_5000, "lmstudio")
        hd = os.path.join(tree_5000, "hf")
        cd = os.path.join(tree_5000, "llamacpp")
        cust = os.path.join(tree_5000, "custom")
        t_s5k, _, rss_s5k = run_timed(
            [bin_path, "--json", "--quiet", "scan", "--no-index",
             "--ollama-dir", od, "--lmstudio-dir", ld, "--hf-dir", hd,
             "--llamacpp-dir", cd, "--path", cust],
            measure_rss=True,
        )
        print(f"  Scanning 5,000 files (no hash):              {t_s5k:8.2f} ms, Max RSS = {rss_s5k} KiB ({rss_s5k/1024:.2f} MiB)")
        print("")

    elif action == "metric4_index":
        print("--- Metric 4: Indexing Performance (Write Durable + Load JSON) ---")
        for count in (100, 1000, 5000):
            tree_dir = os.path.join(tmp_dir, f"scan_{count}")
            if not os.path.exists(tree_dir):
                od, ld, hd, cd, cust = create_multi_engine_tree(tree_dir, count)
            else:
                od = os.path.join(tree_dir, "ollama")
                ld = os.path.join(tree_dir, "lmstudio")
                hd = os.path.join(tree_dir, "hf")
                cd = os.path.join(tree_dir, "llamacpp")
                cust = os.path.join(tree_dir, "custom")
            idx_path = os.path.join(tmp_dir, f"idx_{count}.json")
            t_write, out_w, _ = run_timed([
                bin_path, "--json", "--quiet", "--index", idx_path, "scan", "--rebuild",
                "--ollama-dir", od, "--lmstudio-dir", ld, "--hf-dir", hd,
                "--llamacpp-dir", cd, "--path", cust,
            ])
            rw = json.loads(out_w)
            assert rw["models_found"] == count
            idx_bytes = os.path.getsize(idx_path)

            t_load, out_l, _ = run_timed([
                bin_path, "--json", "--quiet", "--index", idx_path, "list",
            ])
            rl = json.loads(out_l)
            assert rl["count"] == count
            print(f"  {count:4d} entries: scan+write_durable = {t_write:8.2f} ms | list load = {t_load:7.2f} ms | index size = {idx_bytes:9,d} B ({idx_bytes/1024:.1f} KiB)")

        # Clean up large scan trees before next phases
        for count in (100, 1000, 5000):
            subprocess.run(["rm", "-rf", os.path.join(tmp_dir, f"scan_{count}")], check=True)
        print("")

    elif action == "metric5_large_file":
        print("--- Metric 5: Large-File Handling (Sparse 2 GiB GGUF Inspect) ---")
        d2g = os.path.join(tmp_dir, "sparse_2g")
        os.makedirs(d2g, exist_ok=True)
        f2g = os.path.join(d2g, "sparse_2gb.gguf")
        # Declare tensor payload of 1 GiB inside a 2 GiB sparse file
        hdr = make_minimal_gguf_v3(tensor_count=16, declare_tensor_bytes=1024 * 1024 * 1024)
        with open(f2g, "wb") as f:
            f.write(hdr)
        os.truncate(f2g, 2 * 1024 * 1024 * 1024)

        t_ins, out_ins, rss_ins = run_timed(
            [bin_path, "--json", "--quiet", "inspect", f2g],
            measure_rss=True,
        )
        r_ins = json.loads(out_ins)
        assert r_ins["size_bytes"] == 2 * 1024 * 1024 * 1024
        assert r_ins["gguf"]["version"] == 3
        assert r_ins["gguf"]["tensor_count"] == 16
        print(f"  inspect --json (2 GiB sparse GGUF):          {t_ins:8.2f} ms, Max RSS = {rss_ins} KiB ({rss_ins/1024:.2f} MiB)")
        print(f"  Verified header-only read (header {len(hdr)} B vs file size {r_ins['size_bytes']:,d} B)")
        subprocess.run(["rm", "-rf", d2g], check=True)
        print("")

    elif action == "metric6_concurrency":
        print("--- Metric 6: Sequential vs Concurrent Hashing (16 x 32 MiB = 512 MiB) ---")
        dup_dir = os.path.join(tmp_dir, "dup_512m")
        os.makedirs(dup_dir, exist_ok=True)
        # 8 distinct duplicate pairs => 16 files x 32 MiB = 512 MiB; each pair collides on prefilter so all 16 must full-hash
        for pair in range(8):
            seed = 10 + pair * 13
            write_pattern_file(os.path.join(dup_dir, f"pair_{pair}_a.safetensors"), 32, seed)
            write_pattern_file(os.path.join(dup_dir, f"pair_{pair}_b.safetensors"), 32, seed)

        t_seq = None
        for conc in (1, 4, 0):
            label = "auto (0)" if conc == 0 else f"{conc}"
            t_ms, out_c, _ = run_timed([
                bin_path, "--json", "--quiet", "duplicates", "--live",
                "--concurrency", str(conc), "--path", dup_dir,
            ])
            rc = json.loads(out_c)
            assert rc["total_duplicate_files"] == 16
            assert rc["total_recoverable_bytes"] == 8 * 32 * 1024 * 1024
            mbps = 512.0 / (t_ms / 1000.0)
            if conc == 1:
                t_seq = t_ms
                speedup = 1.00
            else:
                speedup = t_seq / t_ms if t_ms > 0 else 0.0
            print(f"  --concurrency {label:<10s}                     {t_ms:8.2f} ms ({mbps:8.2f} MiB/s, {speedup:.2f}x vs c=1)")

        subprocess.run(["rm", "-rf", dup_dir], check=True)
        print("")

    elif action == "metric8_startup":
        print("--- Metric 8: Startup Time (20 runs each) ---")
        small_idx = os.path.join(tmp_dir, "small_idx.json")
        small_dir = os.path.join(tmp_dir, "small_10")
        od, ld, hd, cd, cust = create_multi_engine_tree(small_dir, 10)
        run_timed([
            bin_path, "--json", "--quiet", "--index", small_idx, "scan", "--rebuild",
            "--ollama-dir", od, "--lmstudio-dir", ld, "--hf-dir", hd,
            "--llamacpp-dir", cd, "--path", cust,
        ])

        for label, cmd in (
            ("modelvault --version", [bin_path, "--version"]),
            ("modelvault list --json (10 entries)", [bin_path, "--json", "--quiet", "--index", small_idx, "list"]),
        ):
            # 1 warmup invocation
            run_timed(cmd)
            samples = []
            for _ in range(20):
                ms, _, _ = run_timed(cmd)
                samples.append(ms)
            samples.sort()
            med = statistics.median(samples)
            q1 = percentile_sorted(samples, 0.25)
            q3 = percentile_sorted(samples, 0.75)
            iqr = q3 - q1
            print(f"  {label:<36s} min={samples[0]:.2f} ms  median={med:.2f} ms  IQR={iqr:.2f} ms  max={samples[-1]:.2f} ms")
        print("")

if __name__ == "__main__":
    main()
PY

python3 "${HELPER}" metric1_scan "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric2_hash "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric3_rss "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric4_index "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric5_large_file "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric6_concurrency "${BIN}" "${TMP_DIR}"
python3 "${HELPER}" metric8_startup "${BIN}" "${TMP_DIR}"

echo "========================================================================"
echo "Benchmark suite completed cleanly."
echo "========================================================================"
