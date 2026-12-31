# Builder State (`docs/coordination/BUILDER-STATE.md`)

- **Role:** BUILDER (`Clot v0.4.0` — "Native Desktop GUI — Blood UI")
- **Active Milestone:** `v0.4.0` (`feature/desktop-gui`)
- **Worktree:** `/home/antigravity/LegioN2004/clot-builder`
- **Branch:** `feature/desktop-gui` (remote: `origin feature/desktop-gui`)
- **Base / Code Candidate SHA:** `9b972f06f681566ec7bbf4b58f9266697c968fb1` (frozen code candidate under active QA review; Round 1 made **zero** edits to production source, tests, `package.blood`, `workspace.blood`, `package.lock`, or `.github/workflows/ci.yml`)
- **Previous Code Candidate Reviewed by QA:** `9e302e99f683d31a660738b90408649608e8e222` (`FAIL` — `QA-069`..`QA-081`)
- **Peer Branch / QA Ref:** `origin/agent/qa` @ `f5eb4805034cc58f5113438b7596d89f51a43398` (QA Section 32 handoff)
- **Toolchain & Lock Revisions:**
  - Pinned compiler: `blood 0.0.25 (store vintage #e480e909)` in `workspace.blood` and `phase0/package.blood`
  - `package.lock`: `12` verified deps at `anomalyco/blood` commit `427981f4d5a53da52eaa1f70b75170bd23c2de46` (`refs/tags/v0.0.25`)
  - Local Blood store: `$HOME/.cache/blood-builder` (`BLOOD_DB` env verified working; created `k2-cache` and `k2-objects`). External package cache remains shared at `$HOME/.cache/blood/v1/pkgs`.
- **Last Completed Task:** Round 1 investigation, Linux `apt-get` native GUI dev package setup (`clang-19` + Wayland/XCB/xkbcommon/HarfBuzz/Fontconfig/FreeType/DBus/Mesa Vulkan), `clot-desktop` build & timeout-bounded launch probes, offline standalone `clot` CLI independence verification, Windows CI run `52898187012` root-cause analysis, upstream `anomalyco/blood` `v0.0.25`–`v0.0.28` + `HEAD` inspection, and coordination state creation.
- **Current Task / Status:** `READY_FOR_COORDINATOR_ROUND_2` (docs-only Round 1 commits created locally on `feature/desktop-gui`; `git push` blocked by HTTP `403`; awaiting Coordinator direction + active QA verdict on `9b972f06f681566ec7bbf4b58f9266697c968fb1`).
- **Next Action:** Await Coordinator direction on Round 2:
  1. Choose Windows CI remediation option for upstream `anomalyco/blood#214` (fixed post-`v0.0.28` in `e6c42ddbd582`).
  2. Decide whether to test rootless `wgpu-native` `v29.0.1.1` via `$prefix/bin/wgpu-clang` (`paths.blood` `np_push_cc_prefix_headers`, already present in `blood 0.0.25`!) for Linux headless Vulkan PNG rendering.
  3. Address any findings from active QA review of `9b972f06f681566ec7bbf4b58f9266697c968fb1`.

## Findings Tracker

### Open / Pending Decision
- **WIN-CI-52898187012 (`BLOCKING` Windows CI):** `clot_desktop` tests (`6` tests) are `refused` on `windows-latest` (`LLVM 20.1.8`) during native link of external package `ui.desktop` (`win/desktop_win.c`):
  - Root cause: `win/desktop_win.c` contains **zero** `__asm__` tokens of its own; line 36 `#include <wchar.h>` (used solely for `wmemchr` at line 222) transitively pulls in Clang's `<intrin.h>` containing `__asm__` statements on Windows SDK `10.0.26100.0`. Blood's external-package MSVC x86 C scan (`compiler/emit/native/probe/external.blood`, `AsmScanPolicy.Strict`) rejects `__asm__` under `-fno-gnu-inline-asm`.
  - Upstream tracking: `anomalyco/blood` Issue `#214` (open), fixed in commit `e6c42ddbd582` (PR `#13413`, merged `2026-12-31T04:13:01Z`, **after** `v0.0.28`). Tags `v0.0.25`, `v0.0.26`, `v0.0.27`, and `v0.0.28` all carry the unpatched `win/desktop_win.c` (blob `2339ff2ea18ad733c6a7fd8cf5ccf7ab9a8f61f2`, `49,961` B).
  - Impact on `clot` core tests in run `52898187012`: ALL `26` `fail cases=1` lines matched `$rootAllow` in `.github/workflows/ci.yml` byte-for-byte and in identical order (`0` extras, `0` missing, `0` duplicates). `phase0` tests were not reached because `Assert-SymlinkOnlyFailures` threw on `executed=77 != picked=83` / `refused=6`.
  - Principled options (no allowlist broadening, no failure suppression, no silent skips):
    1. **Test repinning `ui.desktop` alone to `e6c42ddbd582` in `package.lock` while keeping `blood 0.0.25`:** avoids compiler upgrade and retains macOS/Windows native folder picker; requires checking/testing `4` intervening `ui.desktop` commits (`c8ef7be9f2b4`, `8ee43ab72da6`, `37a623f68404`, `83674cf1be3b`) for `0.0.25` compatibility.
    2. **Wait for / adopt Blood `v0.0.29+` (containing `#13413`) via authorized migration:** `v0.0.26–v0.0.28` introduce breaking changes (`{ CONST }` pattern semantics, `std.Storable`, `ui.FieldLine` sealed, `ui.doc.Change` priv, `ui.Input.Wheel` +`notch`/`page`, `banned_knob_name` lint expansion to `Ctx`/`Ctrl`/`Err` suffixes) and do **not** include `#13413` yet.
    3. **Temporarily remove `ui.desktop` dependency (pure-Blood manual path input fallback on all OSes until `v0.0.29+`):** `clot_desktop` currently calls `ui.desktop.open_files` only (`desktop/src/main.blood:51-85`); removes the MSVC refusal immediately without mixing lock revisions, at the temporary cost of native folder picker dialogs on macOS/Windows (Linux already returns `Unsupported`).
- **LINUX-WGPU-PREFIX (New Discovery — Opportunity for Round 2):** `docs/BLOOD-RESEARCH.md` §5.2 previously logged rootless `wgpu-native` as a Blood `0.0.25` compiler gap because the wrapper was placed at `$PWD/wgpu-cc`. Reading `compiler/emit/native/probe/paths.blood` at `v0.0.25` (lines `1085–1093`, `1337–1340`) shows `np_push_cc_prefix_headers` **already** trusts `<prefix>/include` when `BLOOD_CC` lives inside `<prefix>/bin/` (matching upstream docs fix `efc41ecefd78` / PR `#13452`). No `wgpu-native` download was performed in Round 1.
- **Standalone CLI `toolchain` Pin Caveat:** Root `package.blood` omits `toolchain` (required by `workspace.blood`: `field 'toolchain' is root-only`). Building `clot` from an isolated copy without `workspace.blood` succeeds offline with zero caveats when `blood 0.0.25` is installed, though that standalone directory no longer carries a manifest-level compiler version pin.

### Fixed (in `9b972f06f681566ec7bbf4b58f9266697c968fb1`, Pending QA Verdict)
- `QA-069` through `QA-081` (see `docs/HANDOFF.md` §2 and commit `9b972f06f681566ec7bbf4b58f9266697c968fb1`).

## CI Run `52898187012` Status (`9b972f06f681566ec7bbf4b58f9266697c968fb1`)

| Job | ID | Compiler | Result | Key Evidence |
|---|---|---|---|---|
| Linux x86_64 (`ubuntu-24.04`) | `163766280073` | Ubuntu clang `18.1.3` | **`success`** | `83/83` tests, `3/3` VM, `19/19` phase0, `clot` `0.3.2`, `clot-desktop` built without Wayland/XCB/xkbcommon headers & exited `rc=2` headless |
| Linux arm64 (`ubuntu-24.04-arm`) | `163766280378` | Ubuntu clang `18.1.3` | **`success`** | `83/83` tests, `3/3` VM, `19/19` phase0, `clot` `0.3.2` |
| macOS arm64 (`macos-15 APFS`) | `163766280344` | Apple clang `17.0.0` | **`success`** | `83/83` tests, `3/3` VM, `19/19` phase0, `clot` `0.3.2` |
| Windows x86_64 (`windows-latest`) | `163766280301` | clang `20.1.8` / LLD `20.1.8` | **`failure`** | `load`/`check`/`lint` OK, VM `3/3`, `QA-050` `1/1`, CLI release smoke passed; root `blood test`: `picked=83 executed=77 passed=51 failed=26 skipped=0 refused=6` (all `26` failures match `$rootAllow` byte-for-byte; all `6` refused are `clot_desktop.tests.*` on `ui.desktop` `win/desktop_win.c` `__asm__`; `phase0` not reached) |

## Round 1 Commands Run & Evidence

- `blood --version` (`rc=0`): `blood 0.0.25 (store vintage #e480e909)`
- `BLOOD_DB="$HOME/.cache/blood-builder" blood pkg fetch` (`rc=0`): `12 verified dependencies` (note: pkg cache stored in `$HOME/.cache/blood/v1/pkgs`; `BLOOD_DB` env verified to populate `$HOME/.cache/blood-builder/{k2-cache,k2-objects}` on build/compile)
- Python byte-for-byte diff of `win-ci-52898187012.log` vs `.github/workflows/ci.yml` `$rootAllow` (`rc=0`): `rootAllow count: 26`, `parsed matching IoError tag 1 format: 26`, exact equality sorted=`True`, order=`True`
- `sudo apt-get update -qq && sudo apt-get install -y -qq clang-19 libwayland-dev libxkbcommon-dev libxcb1-dev libxcb-randr0-dev libharfbuzz-dev libfontconfig1-dev libfreetype-dev libdbus-1-dev mesa-vulkan-drivers vulkan-tools` (`rc=0`): `Ubuntu clang version 19.1.1 (1ubuntu1~24.04.2)`
- `apt-cache search wgpu` / `apt-cache search webgpu` (`rc=0`): no matching Ubuntu apt packages; `/usr/local/include` empty
- `BLOOD_DB="$HOME/.cache/blood-builder" BLOOD_CC=clang-19 blood build clot_desktop.main -o target/clot-desktop` (`rc=0`): `ok: built clot_desktop.main -> target/clot-desktop` (`3,434,184` B)
- `ldd target/clot-desktop` (`rc=0`): links `libwayland-client`, `libxkbcommon`, `libxcb`, `libxcb-randr`, `libharfbuzz`, `libfontconfig`, `libfreetype` (no `libwgpu_native.so`, no `libdbus-1`)
- Launch probes on `target/clot-desktop` (isolated synthetic temp `--config`/`--index`):
  - `--version` -> `rc=0`, stdout `'0.4.0'`, `0` stderr lines
  - `--help` -> `rc=0`, stdout `'Clot Desktop v0.4.0 (shared core v0.3.2)\nUsage: clot-desktop [--config PATH] [--index PATH] [--help] [--version]'`, `0` stderr lines
  - `DISPLAY="" WAYLAND_DISPLAY="" timeout 10s ...` -> `rc=2`, `2` stderr lines (`ui linux: built without the wgpu-native v29 renderer...` + `clot-desktop: unable to open native window host...`)
  - `DISPLAY=:99 WAYLAND_DISPLAY="" timeout 10s ...` -> `rc=2`, `2` stderr lines (identical)
- Standalone `clot` CLI test (clean `mktemp -d` with `package.blood`, `blood-lint.json`, `src/`, `tests/` only; `BLOOD_OFFLINE=1`, `--frozen`, isolated `BLOOD_DB`, `DISPLAY="" WAYLAND_DISPLAY=""`):
  - `blood build --frozen clot.main --release --opt 3 -o .../clot-standalone` -> `rc=0`, `BLOOD_DB` populated (`['k2-cache', 'k2-objects']`)
  - `ldd` -> `linux-vdso.so.1`, `libc.so.6`, `/lib64/ld-linux-x86-64.so.2` only
  - `--version` -> `rc=0` (`'0.3.2'`), `scan` -> `rc=0`, `doctor` -> `rc=0`, `blood check --frozen` -> `rc=0` (`ok: check`), `blood lint --frozen` -> `rc=0`

## Platform Coverage & Blockers (Code Candidate `9b972f06f681566ec7bbf4b58f9266697c968fb1`)

| Platform | CLI (`clot`) | GUI (`clot-desktop`) | Blocker |
|---|---|---|---|
| Linux `x86_64` (this VM, `clang-19`) | `PASS` (standalone offline verified) | `BUILD PASS` / `HEADLESS rc=2` / `RENDER BLOCKED` | No `wgpu-native` v29 installed yet (rootless `$prefix/bin/wgpu-clang` untested; `/usr/local` not writable without non-apt sudo) |
| Linux `arm64` (CI) | `PASS` (`83/83`) | `NOT BUILT` (CI gates desktop binary to `linux-x86_64`) | None for core |
| macOS `arm64` (CI) | `PASS` (`83/83`) | `NOT BUILT` / `NOT LAUNCHED` | Manual/external interactive run pending |
| Windows `x86_64` (CI) | `PASS` (build + smoke + VM + `QA-050`; `26` exact symlink ENOSYS) | `BLOCKED` (test build refused) | Upstream `anomalyco/blood#214` (`ui.desktop` `win/desktop_win.c` `<wchar.h>` -> `<intrin.h>` `__asm__`; fixed post-`v0.0.28` in `e6c42ddbd582`) |

## Workspace Hygiene
- **Production/test/CI diff vs `9b972f06f681566ec7bbf4b58f9266697c968fb1`:** None (docs-only Round 1 commit).
- **Local untracked/ignored artifacts:** `target/clot-desktop` (gitignored). Standalone temp dirs removed.
- **Background processes:** None running.
- **Push status:** **`BLOCKED (HTTP 403)` — local-only ahead of `origin/feature/desktop-gui`.** Both `git push origin feature/desktop-gui` (`ModelVault.git`) and `git push https://github.com/LegioN2004/Clot.git feature/desktop-gui` returned `403 Permission denied to LegioN2004`, while `gh api repos/LegioN2004/Clot` reports `permissions.push=true`. Do not bypass credentials; report to Coordinator so user/Coordinator can push or update git auth/remote.
