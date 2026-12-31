# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (Round 4 Final Verification)
- **Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI")
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior local HEAD `43bd108ee249835bb043f7b7ceab1e7c869d52b5`)
- **Peer Branch:** `feature/desktop-gui`
- **Code Candidate Reviewed (frozen):** `e3a6b3dde1cd7c53e47ef107b4b583fd2d86f654` (parent `5c906eb94ddab53c2c03c3c63d1c822d8e845d51`)
- **Docs/Coordination SHA (review HEAD):** `0690aa115c26185f5b1a9d1c9cc43944f8da3353`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `0690aa115c26185f5b1a9d1c9cc43944f8da3353`, spotless)
- **QA Test Artifacts:** `qa/sec33_desktop_probes_tests.blood` (R1), `qa/sec34_round2_probes_tests.blood` (R2), `qa/x11_gui_probe.py` (R2–R3), `qa/x11_interactive_r4.py` (R4)
- **Verdict:** **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`): `PASS`** | **Overall `v0.4.0`: `BLOCKED`** (solely `QA-085` Windows CI pending HTTP `403` push resolution + external desktop OS runs)

## Toolchain & Lock Revisions
- **Blood:** `blood 0.0.25 (store vintage #e480e909)` (`BLOOD_DB="$HOME/.cache/blood-qa"`, `phase0`: `BLOOD_DB="$HOME/.cache/blood-qa-p0"`)
- **C Compiler & Renderer:** `clang-19` (`19.1.1`), rootless `$HOME/.local/wgpu-native` (`v29.0.1.1`) via `$HOME/.local/wgpu-native/bin/wgpu-clang`, `Xvfb :99` (`1280x1024x24`), Vulkan `llvmpipe` (`Mesa 25.2.8`)
- **Locked Deps (unchanged from R2/R3):** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3`

## Finding Status
- **Closed:** `QA-069`–`QA-084`, `QA-086`–`QA-089` (100% of Linux-verifiable Critical/High/Medium/Low items; both Round 3 polish notes verified resolved in Round 4!)
- **Blocked (Awaiting Windows CI):** `QA-085` (MEDIUM — `ui.desktop` `.Git` @ `e6c42ddbd582`, awaiting HTTP `403` push resolution + live `windows-latest` CI)
- **Open (Non-Blocking Cosmetic):** `QA-090` (LOW — `ui.kit.dialog` partial scrim covers bottom ~45% of `1140x760` window in `qa-r4-ops-rb-dialog.png`; `Cancel`/`Escape`/`Confirm Rollback` work cleanly). *(Plus tiny post-rollback label note: `views.blood:535` shows `(canonical_copy (verified))` after backup removal even for `backup_inode_swap` txs.)*

## Evidence Summary (Fresh Round 4 Runs)
- Untouched check: `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml` — `0` diff lines
- `blood check` / `blood lint clot` (`0` err/warn, `7` advice) / `blood lint clot_desktop` (`0` findings) — all `rc=0`
- `blood test --timeout 120`: **`87/87`** (`78` executed, `9` cached, `failed=0 skipped=0 refused=0`, `rc=0`)
- `blood test --engine vm -k "(VM)"`: **`3/3`** (`cases=8` each, `rc=0`)
- `env -C phase0` (`blood-qa-p0`): `check`/`lint`/`test` — **`19/19`** (`16` executed, `3` cached, `0` lint, `rc=0`)
- `blood bench -k bench_gguf_parse_header`: `9,716.5 ns/iter` median, `10,062 ns/iter` p95, `1,014.4 MB/s`, `2.1 MiB` peak RSS
- `clot` release CLI (`2,730,400` B, `libc.so.6` only, `0.3.2`), `clot-desktop` (`3,528,408` B, `0.4.0`, `--help` `rc=0`, no-display `rc=2`, `2` stderr lines)
- Live `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r4.py`, **`rc=0`**): fresh onboarding (`QA-082`), live X11 typing into Settings `v.field` **with spaces** -> `config.json` on disk, `Ctrl+R` + `Scan` -> `index.json` (`7` entries incl. `日本語 dir`, `1` `malformed_gguf`), live `"qwen2"` search typing (`diff=0.1032`) & `Ctrl+A`+`BackSpace` clear (`diff=0.0000`), Light theme (`lum 25.7 -> 243.5`), `800x540` narrow wrap (clean bottom margin), scrolled `[warn:malformed_gguf]` (no raw enum), full Share/Move round-trip (`Preview` zero mutation + `4.09 KiB`, `Apply` real `nlink=3` + `2` committed WALs, `Rollback` Cancel unchanged, **`Escape` closes dialog** unchanged, Confirm restored distinct inode `2230031 != 2230032` + SHA-256 verified), clean `WM_DELETE_WINDOW` exit (`rc=0` in `33 ms`, `0` stdout / `0` stderr)

## Platform Coverage & Blockers
- **Linux `x86_64` (`Xvfb :99` + `llvmpipe`):** `BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`
- **Linux `x86_64`/`arm64` (native desktop GPU / Wayland):** `NOT TESTED`
- **macOS `arm64`:** `NOT TESTED`
- **Windows `x86_64`:** `BLOCKED` (`QA-085` awaiting push + live `windows-latest` CI), `LAUNCH`/`INTERACTIVE`: `NOT TESTED`
- **macOS `x86_64`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (spotless at `0690aa115c26185f5b1a9d1c9cc43944f8da3353`)
- **Stray Processes:** none
- **Push Status:** Local-only commit on `agent/qa` (skipping repeated HTTP `403` push retries per Coordinator instruction)
