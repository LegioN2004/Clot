# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** `QA_RUNNING`
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `9b972f06f681566ec7bbf4b58f9266697c968fb1`
- **Current SHA Under Active QA Review:** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (frozen code candidate; Round 1 Builder commit is docs-only)
- **Previous SHA Reviewed by QA:** `9e302e99f683d31a660738b90408649608e8e222` (`FAIL` — Section 32 `QA-069`..`QA-081`)
- **Latest QA Report / Test SHA:** `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398`
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `package.lock` @ `anomalyco/blood` commit `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`, `12` verified deps)

## Windows CI Run `52898187012` Root Cause

- **Status:** Linux `x86_64` (`163766280073`, clang `18.1.3`), Linux `arm64` (`163766280378`, clang `18.1.3`), and macOS `arm64` (`163766280344`, Apple clang `17.0.0`) all **succeeded** (`83/83` tests, `3/3` VM, `19/19` phase0, `clot` `0.3.2`; Linux `x86_64` also built `clot-desktop` without Wayland/XCB/xkbcommon headers and confirmed `rc=2` headless).
- **Windows `x86_64` (`163766280301`, clang `20.1.8` / LLD `20.1.8`) failed** at `root blood test` (`listed=0 picked=83 executed=77 passed=51 failed=26 skipped=0 refused=6`).
  - All `26` `fail cases=1` lines match `$rootAllow` in `.github/workflows/ci.yml` byte-for-byte and in order (`0` unexpected failures).
  - All `6` `refused` tests are `clot_desktop.tests.*` failing native link on external package `ui.desktop` (`win/desktop_win.c`): `inline assembly keyword __asm__ is not allowed on MSVC x86 targets`.
  - `win/desktop_win.c` has **zero** `__asm__` tokens of its own; line 36 `#include <wchar.h>` (used only for `wmemchr` at line 222) pulls in Clang's `<intrin.h>` `__asm__` statements on Windows SDK `10.0.26100.0`, rejected by `compiler/emit/native/probe/external.blood` (`AsmScanPolicy.Strict`).
  - Upstream `anomalyco/blood` Issue `#214` (open) tracks this; PR `#13413` (`e6c42ddbd582`, merged `2026-12-31T04:13:01Z`, **after** `v0.0.28`) drops `<wchar.h>` and replaces `wmemchr` with a loop. Tags `v0.0.25`–`v0.0.28` are all affected.

## Notable Round 1 Discovery

- **Rootless Linux `wgpu-native` v29:** Blood `0.0.25`'s `compiler/emit/native/probe/paths.blood` (`np_push_cc_prefix_headers`, lines `1085–1093`, `1337–1340`) already trusts `<prefix>/include` whenever `BLOOD_CC` lives inside `<prefix>/bin/` (documented upstream in `efc41ecefd78` / PR `#13452`). Previously `docs/BLOOD-RESEARCH.md` §5.2 saved the wrapper at `$PWD/wgpu-cc`, triggering the rejection.
- **Standalone CLI verified offline:** Building from a clean temp directory with only `package.blood`, `blood-lint.json`, `src/`, and `tests/` (`BLOOD_OFFLINE=1 --frozen`, isolated `BLOOD_DB`, no display) succeeded and linked `libc.so.6` only (`--version`, `scan`, `doctor`, `check`, `lint` all `rc=0`).

## Next Role Actions

- **QA:** Finish independent review of frozen code candidate `9b972f06f681566ec7bbf4b58f9266697c968fb1` and publish updated verdict on `agent/qa`.
- **Coordinator:**
  1. Select principled Windows CI fix option from `BUILDER-STATE.md` (Option 1: test repinning `ui.desktop` to `e6c42ddbd582` on `blood 0.0.25`; Option 2: wait for/migrate to Blood `v0.0.29+`; Option 3: temporarily drop `ui.desktop` folder picker until `v0.0.29+`).
  2. Authorize whether Round 2 should test rootless `wgpu-native` `v29.0.1.1` under `$prefix/bin/wgpu-clang` on this Linux VM.
- **Builder:** Stand by on `feature/desktop-gui` for Round 2 instructions after QA verdict on `9b972f06f681566ec7bbf4b58f9266697c968fb1`.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.4 Round 1 upstream findings)
- QA branch artifacts (external read-only): `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398` (`docs/QA-HANDOFF.md`, `docs/QA-REPORT.md`)

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.26–v0.0.29+` compatibility migration (pending upstream release with `#13413`)

## Local-Only Work Status

- Debian/Ubuntu GUI dev packages (`clang-19`, Wayland/XCB/xkbcommon/HarfBuzz/Fontconfig/FreeType/DBus/Mesa Vulkan) installed on this Linux VM via `sudo apt-get`.
- Builder Blood store at `$HOME/.cache/blood-builder`; shared pkg cache at `$HOME/.cache/blood/v1/pkgs`.
- Gitignored build output `target/clot-desktop` (`3,434,184` B) exists locally.
- Zero uncommitted source/test/CI edits; docs-only Round 1 commits are **local-only** on `feature/desktop-gui` (`git push` returned HTTP `403` for both `ModelVault.git` and `Clot.git`; report to Coordinator).
