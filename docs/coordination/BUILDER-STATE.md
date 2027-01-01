# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin/feature/desktop-gui`; Draft PR #5 updated — **do NOT merge PR #5 or tag a release** until CI & QA verify `fde4b48`)
- **State:** **`READY_FOR_QA`** (Round 6 `QA-091` env-isolation fix + cosmetic polish committed at `fde4b48`; prior macOS blockers resolved on `f5401f3`)
- **Exact Identities (kept strictly separate):**
  - **Round 6 code/test candidate (`fde4b48`):** `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent `f5401f3d170e579be8307cab6c4528fe52261461`)
  - **Native hardware-verified Round 5 baseline:** `f5401f3d170e579be8307cab6c4528fe52261461` (docs over `cce5bffb936430863e7a9d09cccbf133166836f3` / code `27250cc978938a368bfb54efb5714284f045fbb5`; CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) **`SUCCESS 4/4`**)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **Latest prior committed QA SHA:** `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (Round 5 §37 on `origin/agent/qa`, parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`)
- **Toolchain & Lock Revisions (untouched):**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
  - `package.lock`: `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)
  - Rootless `wgpu-native v29.0.1.1`: `$HOME/.local/wgpu-native` + `$HOME/.local/wgpu-native/bin/wgpu-clang`
- **Last Completed Task:** Fixed `QA-091` (wrapped all 5 `std.sys.Host` test blocks in `desktop/tests/desktop_tests.blood` with `std.sys.Env.Empty` + added sentinel fake-`HOME` regression test), applied 3 LOW Round 6 cosmetic polish fixes (stale Share/Move ready banner clearing, `duplicate_member_role` `[hard-linked]` badge, `normalize_display_path` on non-Models tabs + `format_scan_diagnostic_for`), verified `desktop/src/main.blood` `initial_size: 1140x760`, passed full local suite (`89/89`, VM `3/3`, sentinel `10/10` w/ `0` `atime` changes, `phase0` `19/19`, CLI `0.3.2` `2.7M` `libc.so.6` only, desktop `0.4.0` `3.4M` headless `rc=2`).
- **Next Action:** Push Round 6 commits to `origin feature/desktop-gui` (Draft PR #5), wait for CI & QA verification of `fde4b48`. Never modify `agent/dev`, `main`, `agent/qa`, `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, or release tags.

## Findings Tracker (`QA-069`–`QA-091`)

- **`QA-069`–`QA-090`:** **`CLOSED`** (verified prior rounds, QA §37 `6254d4e`, CI `53087395841`, and native `f5401f3` hardware runs).
- **`QA-091` (HIGH — `AGENTS.md` §3.3 test host-env isolation):** **`FIXED IN fde4b48`** — `sample` on Apple M4 proved the apparent `PoolTasks` spin was **NOT** a concurrency bug: 2 `desktop_tests.blood` tests (`GUI worker...` ~line 219, `GUI Phase C...` ~line 330) called `run_scan(hash: true)` under `std.sys.Host` without isolating `HOME`/`OLLAMA_MODELS`/`HF_HOME`, hashing real `~/.ollama`/`~/.lmstudio`/`~/.cache/huggingface/hub` stores (`blood$std.hash.g8`: `12,725/12,918` samples). Re-running `f5401f3` isolated passed `88/88` in `13.77s` (`RC=0`). Fixed in `fde4b48` via `std.sys.Env.Empty` on all 5 `Host` tests + sentinel test (root `tests/` audited clean).
- **Round 6 LOW Cosmetic Polish:** **`FIXED IN fde4b48`** — stale Share/Move ready banner clearing, `[hard-linked]` duplicate role badge (display only), and `normalize_display_path` on `Duplicates`, `Storage & Health`, `Share / Move`, and `Rollback` tabs.

## Per-Platform Verification Matrix

| Platform | Status | Notes |
|---|---|---|
| **macOS `arm64` (Sequoia `15.8.3` M4)** | **`PASS` on `f5401f3`** | `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left pad) cleared traffic lights (`PASS` at `1512x944`); `QA-090` scrim, `(restored)` label, all 6 tabs/Light/Dark/CJK/Share/Rollback/Move `PASS`; isolated `88/88` in `13.77s` (`RC=0`). Quirk: launched at `1512x944` instead of `1140x760` and ignored scripted resize APIs (upstream `ui.desktop`; `main.blood` passes `initial_size: 1140x760`). |
| **Windows `x86_64` (NTFS)** | **`PASS` on `f5401f3`** | `QA-084` `PASS` (`clot_desktop` `9/9` on NTFS); full suite `62/88` + `17/19` `phase0` (exact symlink allowlist only, `0` unexpected/refused); all Round 5 visual checks `PASS`; `WM_CLOSE` `RC=0`. |
| **Linux `x86_64` (`Xvfb :99` + `llvmpipe`)** | **`PASS` (virtualized)** | QA §37 (`6254d4e` on `27250cc`) interactive `PASS`; Round 6 `fde4b48` `89/89` + `clot-desktop` `0.4.0` headless `rc=2`. Bare-metal GPU/Wayland Linux `x86_64`: **`NOT TESTED`**. |
| **Linux `arm64`** | **CLI `PASS`; GUI `NOT TESTED`** | CI `53087395841` `88/88` (`clot_desktop` lint only). Live Linux `arm64` GUI `NOT TESTED` (OrbStack/Kiri runs were headless containers only). |

## Unsupported / Untested / Accepted Limitations
- Linux `ui.desktop` folder picker returns `Unsupported` (path-input fallback provided).
- Blood UI `0.0.25` has no text clipboard API (manual selectable copy field provided).
- `ui.FieldSpec` has no Enter/submit callback (`inspect_path` uses the Inspect button).
- macOS `1512x944` initial-size / resize API quirk (upstream `ui.desktop` behavior; lock untouched).
- `QA-024` (`logical_upper_bound`), `QA-048` (`ADR-009` Safetensors trailing bytes), soft Light-theme disabled `Add Folder` contrast, `Confirm Rollback` long `tx_id` wrap.
- CI does not build/launch `clot-desktop` on `ubuntu-24.04-arm`, `macos-15`, or `windows-latest`; `x86_64-apple-darwin` `NOT TESTED`.

## Workspace Hygiene
- **Untouched protected files:** `package.lock`, `desktop/package.blood`, `workspace.blood`, `.github/workflows/ci.yml`, `agent/qa`, `agent/dev`, `main`, release tags.
- **Background processes:** None left running. `target/` removed cleanly.

