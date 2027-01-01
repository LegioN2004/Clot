# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** **`READY_TO_MERGE`** (**Draft PR #5 `PASS` — ready to merge into `agent/dev` as directed by user; NOT yet merged inside this commit, no release tag created**)
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui` (latest published release remains `v0.3.2`)
- **Exact Identities (kept strictly separate):**
  - **QA-passed & bare-metal Linux-verified Round 6 docs HEAD (`2c99959`):** `2c9995916ef9c8996cf196df68abfb086c53b486` (CI push [`53133852302`](https://github.com/LegioN2004/Clot/actions/runs/53133852302) & PR #5 [`53133857545`](https://github.com/LegioN2004/Clot/actions/runs/53133857545) both **`success` `4/4`**; this commit is docs-only atop `2c99959`, zero `.blood`/`.lock`/`.yml` diffs vs `fde4b48`)
  - **Round 6 code/test candidate (`fde4b48`):** `fde4b4898e9996d821f051fd74eca4eba63a1358` (parent `f5401f3d170e579be8307cab6c4528fe52261461`)
  - **Native macOS/Windows hardware-verified Round 5 baseline:** `f5401f3d170e579be8307cab6c4528fe52261461` (docs over `cce5bffb936430863e7a9d09cccbf133166836f3` / code `27250cc978938a368bfb54efb5714284f045fbb5`; CI run [`53087395841`](https://github.com/LegioN2004/Clot/actions/runs/53087395841) **`SUCCESS 4/4`**)
  - **Merged `agent/dev` base:** `ec43416eaecf5ec09db688a1e77420adb8f59c55` (merge commit `522e366adf106d59221e92ed7428581ad1f9a8b2`, `README.md` only)
  - **Latest committed QA SHA:** `62f113cf100c405d9e9ed75b760dd6db5986b5f5` (Round 6 §39 **`PASS`** on `origin/agent/qa`; lineage: `4760884` §38, `6254d4e` §37)
- **Overall `v0.4.0` Status:** **QA Round 6 §39 `PASS` (`QA-069`–`QA-091` all `CLOSED`)**; CI `53133852302`/`53133857545` **`4/4` green**; bare-metal Linux `x86_64` AMD Vega 8 (Wayland + X11/XWayland), `Xvfb :99` + `llvmpipe` interactive, macOS Sequoia M4, and Windows `x86_64` NTFS all verified.
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps (unchanged):** `11` deps @ `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (PR `#13413`, `blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Verified Evidence vs. Accepted Limitations vs. `NOT TESTED`

- **QA §39 (`62f113c`) & CI (`53133852302`, `53133857545`):** Both CI runs `success` `4/4`: Windows `x86_64` `63/89` + `17/19` `phase0` exact symlink allowlist, `0` `clot_desktop`/`QA-091` failures; Linux `x86_64`/`arm64`/macOS `arm64` `89/89`. `QA-069`–`QA-091` all `CLOSED`.
- **Bare-Metal Linux `x86_64` (`2c99959`):** EndeavourOS `2026.08.15`, Linux `6.18.67-1-lts`, 8 vCPUs, 13 GiB RAM, KDE Plasma (KWin Wayland `1366x768@60.06` `1x`), **AMD Radeon Vega 8 (`RADV RAVEN`, Mesa `26.3.1-arch1.3`, Vulkan `1.4.363`)**, `clang 23.1.7`, `wayland-client 1.26.0`, `xcb 1.17.0`, `xkbcommon 1.13.3`, rootless `wgpu-native v29.0.1.1` + `wgpu-clang` (`WGPU_NATIVE_DIR` alone insufficient on Blood `0.0.25`), `Noto Sans CJK JP/HK/KR/SC`. `BUILD PASS` (`89/89`, `3/3` VM, `19/19` `phase0`, `clot` `0.3.2` `libc.so.6` only, `clot-desktop` `0.4.0` `3.5M`). `LAUNCH PASS` on **BOTH** native Wayland (`0` stdout/stderr, `5.9–10.9%` CPU, `187–197 MiB` RSS) and X11/XWayland fallback (`1140x740`, min `780x520`, `0` stdout/stderr, `9.3%` CPU, `187 MiB` RSS); onboarding, `broken.gguf` `malformed`, `PARTIAL 1 scan diagnostic(s)`, descenders `gjpqy`, `780px` min width `PASS`. Interactive click-driven Linux flows covered by `Xvfb :99` + `llvmpipe` (`qa/x11_interactive_r6.py` `rc=0`).
- **Native macOS Sequoia `15.8.3` (`f5401f3` + CI `2c99959`):** **`PASS`** — traffic-light clearance at `1512x944`, `QA-090` scrim, `(restored)` label, all 6 tabs/Light/Dark/CJK/Share/Rollback/Move `PASS`; `QA-091` closed.
- **Native Windows `x86_64` (`f5401f3` NTFS + CI `2c99959`):** **`PASS`** — `QA-084` `PASS` (`clot_desktop` `9/9` on NTFS), all Round 5 visual checks `PASS`, `WM_CLOSE` `RC=0`.
- **Accepted Upstream Blood `pkg/ui` `0.0.25` Limitations (not Clot bugs):**
  1. Linux CJK tofu `□□□` (`linux/text_linux.c:207-209`: single hardcoded fallback face, no per-glyph `FC_CHARSET`/`FcFontSort`).
  2. X11 legacy `WM_NAME(STRING)` mojibake (`linux/x11_linux.c:1203,1692`; modern WMs display `—` via `_NET_WM_NAME`).
  3. Generic `W`/`X` window icon (no `.desktop` entry / app icon packaged in `v0.4.0`).
  4. Linux folder picker `Unsupported` (fallback path input), no text clipboard API, no `FieldSpec` Enter submit, macOS `1512x944` initial-size / resize quirk (`main.blood` passes `1140x760`).
- **Non-Blocking Accepted Notes:** `QA-024` (`logical_upper_bound`), `QA-048` (`ADR-009`), soft Light-theme disabled `Add Folder` contrast, `Confirm Rollback` long `tx_id` wrap, CI builds desktop binary only on `ubuntu-24.04`.
- **Remaining `NOT TESTED`:** live Linux `arm64` GUI (OrbStack/Kiri runs were headless containers only), `x86_64-apple-darwin`, manual macOS `800x540` resize, interactive KDE Wayland clicks (`xdotool` blocked by KDE Wayland Remote Control permission dialog, not bypassed).

## Next Role Actions

- **Coordinator / User:** Merge PR #5 into `agent/dev` (ready; **NOT yet merged inside this commit**). Do not tag a release inside Builder scope (latest release remains `v0.3.2`).
- **Builder:** Standing by on `feature/desktop-gui` (`origin/feature/desktop-gui` synced).

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Roadmap: [`docs/ROADMAP.md`](../ROADMAP.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4, §5.5)
- QA branch artifacts (external read-only): `origin/agent/qa` (`62f113cf100c405d9e9ed75b760dd6db5986b5f5` §39; lineage `4760884` §38, `6254d4e` §37)

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` resumable downloads & user-facing inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`


