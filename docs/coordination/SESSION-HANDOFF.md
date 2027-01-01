# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`READY_FOR_QA`** (**Draft PR #5 updated on `feature/desktop-gui` — do NOT merge PR #5 or tag a release yet**)
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Exact Identities (kept strictly separate):**
  - **Round 6 code/test candidate (`fde4b48`):** `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent `f5401f3d170e579be8307cab6c4528fe52261461`)
  - **Native hardware-verified Round 5 baseline:** `f5401f3d170e579be8307cab6c4528fe52261461` (docs over `cce5bffb936430863e7a9d09cccbf133166836f3` / code `27250cc978938a368bfb54efb5714284f045fbb5`; CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) **`SUCCESS 4/4`**)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **Latest prior committed QA SHA:** `6254d4e3488e8f0ff70de09bab877e01b19cf6be` (Round 5 §37 on `origin/agent/qa`, parent `3dd4323705587320f255f95fb3b0bcee9f7ca877`)
- **Overall `v0.4.0` Status:** Prior macOS gates cleared on `f5401f3` (`QA-091` disproved the M4 `PoolTasks` spin); Windows `x86_64` NTFS live checks **`PASS`**; Linux `x86_64` `Xvfb :99` + `llvmpipe` **`PASS`**. Round 6 `fde4b48` fixes `QA-091` structurally and adds 3 LOW cosmetic polish fixes — awaiting CI & QA verification.
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Verified Status & Findings Summary

- **`QA-091` Root Cause (Disproves M4 `PoolTasks` Spin):**
  - `sample` on Apple M4 proved the 2 timing-out `clot_desktop` tests (`GUI worker...` ~line 219, `GUI Phase C...` ~line 330) called `run_scan(hash: true)` under `std.sys.Host` without isolating `HOME`/`OLLAMA_MODELS`/`HF_HOME`, hashing real `~/.ollama`/`~/.lmstudio`/`~/.cache/huggingface/hub` stores (`blood$std.hash.g8`: `12,725/12,918` samples). Re-running `f5401f3` isolated passed `88/88` in `13.77s` (`RC=0`).
  - Fixed structurally in `fde4b48`: all 5 `Host` tests in `desktop/tests/desktop_tests.blood` wrapped in `provide { std.sys.Env.Empty }` + Round 6 sentinel regression test (`10/10`, `0` sentinel `atime` changes). All root `tests/` audited clean.
- **Native macOS Sequoia `15.8.3` (`f5401f3`):** **`PASS`** — `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header (`84pt` left pad) cleanly cleared traffic lights (`PASS` at `1512x944`), `QA-090` scrim `PASS`, `(restored)` label `PASS`, all 6 tabs/Light/Dark/CJK/Share/Rollback/Move `PASS`, isolated `88/88` in `13.77s`. Quirk: window launched at `1512x944` instead of `1140x760` and ignored scripted resize APIs (upstream `ui.desktop`; `desktop/src/main.blood` passes `initial_size: 1140x760`).
- **Native Windows `x86_64` (`f5401f3`, NTFS):** **`PASS`** — `QA-084` `PASS` (`clot_desktop` `9/9` on NTFS), full suite `62/88` + `17/19` `phase0` (exact symlink allowlist only, `0` unexpected/refused), all Round 5 visual checks `PASS` (`800x540` intact basenames, `Storage` 11 doctor checks + `runtime_capabilities` + `[warn:malformed_gguf]`, `Settings` `Save Settings Atomically`, `QA-090` scrim, `(restored)` label, Move invalidation + Apply, `WM_CLOSE` `RC=0`).
- **Honest Linux GUI Matrix:**
  - Linux `x86_64` GUI = **`PASS`** under virtualized `Xvfb :99` + software Vulkan (`llvmpipe`).
  - Bare-metal GPU/Wayland Linux `x86_64` and live Linux `arm64` GUI = **`NOT TESTED`** (OrbStack/Kiri runs were headless containers only).
- **Round 6 Polish (`fde4b48`):** Stale Share/Move ready banner clearing, `[hard-linked]` duplicate role badge (display only), and `normalize_display_path` on `Duplicates`, `Storage & Health`, `Share / Move`, and `Rollback` tabs (plus `format_scan_diagnostic_for`).
- **Non-Blocking / Unsupported Limitations:** Linux folder picker `Unsupported` (fallback input), no clipboard API in Blood UI `0.0.25`, no Enter submit in `ui.FieldSpec`, macOS `1512x944` initial-size quirk, `QA-024` (`logical_upper_bound`), `QA-048` (`ADR-009`), CI does not build desktop binary on `ubuntu-24.04-arm`/`macos-15`/`windows-latest`, `x86_64-apple-darwin` `NOT TESTED`.

## Next Role Actions

- **Coordinator / QA:** Verify pushed Round 6 candidate `fde4b48` (CI matrix + diff review) on Draft PR #5. Do **NOT** merge PR #5, tag a release, or touch `main`/`agent/dev`/`agent/qa` until approved.
- **Builder:** Standing by on `feature/desktop-gui` (`origin/feature/desktop-gui` synced).

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Roadmap: [`docs/ROADMAP.md`](../ROADMAP.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `origin/agent/qa` (`6254d4e3488e8f0ff70de09bab877e01b19cf6be` §37)

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` resumable downloads & user-facing inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`

