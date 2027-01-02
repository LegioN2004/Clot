# ModelVault QA Handoff to Development Team (`docs/QA-HANDOFF.md`)

**From:** Independent QA, Security & Performance Review Team (`agent/qa`)  
**To:** ModelVault Development Team (`agent/dev`)  
**Reviewed Target:** `feature/v0.5.0` @ `b7ef6d661c70041052c64843a2bfde686c9dc53e` (parent `8a35d56f8d1d39dd95e208dfcd79ea5dbd9619fb`) (`v0.5.0` Slice 4 fixup: `QA-092`/`QA-093`/`QA-094`)  
**Full Report:** `docs/QA-REPORT.md` (Sections 8–45)  
**Date:** 2027-01-02  

---

## 0. `v0.5.0` Slice 4 Fixup: `QA-092`/`QA-093`/`QA-094` (`b7ef6d6`) — **`PASS` (Merge-Ready Pending CI `53268974855` Completion)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict:** **`PASS`** — **`QA-092` (`Medium`), `QA-093` (`Medium`), and `QA-094` (`Low`) are all `CLOSED`.** `feature/v0.5.0` @ `b7ef6d6` is **ready to merge into `agent/dev` once CI run `53268974855` completes `4/4` `success`** (at check time: Linux `arm64` `success`, other 3 `in_progress`).
- **Builder's Next Actionable Task:** Wait for CI run `53268974855` to turn `4/4` green, then merge `feature/v0.5.0` into `agent/dev`. No further code fixes required.
- **Verified Passing (`b7ef6d6`):** Only 4 files changed (`README.md`, `src/bench_model.blood`, `src/cli.blood`, `tests/v050_tests.blood`; `package.blood`, `workspace.blood`, `package.lock`, `native/clot_fs_space.c`, `src/download.blood`, and `desktop/` untouched). `blood load .` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `40` advice) / `clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (**`100/100`**), VM (**`3/3`**), release `clot` (`0.3.2`, `2,726,352` B). Full adversarial CLI probe matrix passed:
  - **`QA-092` (`CLOSED`):** Negative timings/rates, `0.0` `eval_tps`, `400×'9'`, `inf`/`-inf`/`NaN`, `1e309`, `-1e309`, `1e308+1e308`, `1e-308 ms` derived rate, `308×'9'h` duration, and `0s` duration all exit `rc=1`; valid scientific notation (`1.5e2`) works; unit words starting with `e` (`200.0eval`, `42.5eval/s`) are not eaten; `ollama` derived `prompt_eval_tps` and `ttft_ms` validated.
  - **`QA-093` (`CLOSED`):** `--model=-h`, `--model " -h"`, `--prompt=-x`, `--prompt " -x"` all exit `rc=1` without executing the binary (marker file confirmed absent).
  - **`QA-094` (`CLOSED`):** `--tokens` documented as `llama-cpp`-only in `--help` and `README.md:401`; `--runtime ollama --tokens 128 --json` emits stderr warning while keeping stdout valid RFC 8259 JSON; `--quiet` suppresses warning; default `--tokens 64` silent.
- **CI Run `53268974855` (`b7ef6d6`) — Snapshot (`in_progress`):** Linux `arm64` (`164964906462`) **`success`**; macOS `arm64` (`164964906723`), Linux `x86_64` (`164964906758`), and Windows `x86_64` (`164964906772`) **`in_progress`**.
- **Non-blocking Informational Notes (§45.5):** `-0.0 ms` emits valid finite IEEE 754 `"ttft_ms": -0.0`; `parse_duration_ms` skips scientific notation (`1e-308s`/`1e309s` → `null` optional field); explicit `--tokens 64` matches `DEFAULT_TOKENS` so no warning is emitted.

---

### 0.0l Prior Verdict (Superseded by Section 0 Above): `v0.5.0` Slice 4 (`ADR-013`): `clot download`, `clot bench-model`, `QA-024` & QA §43 Nits (`8a35d56`) — **`FAIL` (`QA-092`–`QA-094`; CI `53268264708` `4/4` Green)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict:** **`FAIL`** — **do NOT merge `feature/v0.5.0` into `agent/dev` until `QA-092` + `QA-093` (+ `QA-094` doc/warn) are fixed in `src/bench_model.blood`.** Everything in `src/download.blood`, `ADR-013`, `QA-024`, QA §43 nits, standalone offline CLI build, `clot-desktop` build, and 4-platform CI (`53268264708` `4/4` `success`) **passed**.
- **Builder's Next Actionable Task (`src/bench_model.blood` + `tests/v050_tests.blood`):**
  1. **`QA-092` (`Medium`):** Reject non-finite (`x - x != 0.0`) and negative values (`< 0.0`, and `<= 0.0` for `eval_tps`) in `parse_leading_f64` / `parse_llama_cpp_output` / `parse_ollama_output`. Today negative llama timings exit `rc=0` (`eval_tps: -40.0`, `ttft_ms: -12.5`) and `9`*400 overflow exits `rc=0` with `"eval_tps": null`.
  2. **`QA-093` (`Medium`):** Reject leading-`-` `opts.model` (and guard/reject leading-`-` `opts.prompt`) for `ollama` (`run <model> <prompt> --verbose` currently allows `--model=-h` option injection).
  3. **`QA-094` (`Low`):** Document `--tokens` as `llama-cpp`-only in `--help`/`README.md` and warn on stderr (or reject non-default `--tokens`) when `--runtime ollama`.
- **Verified Passing (`8a35d56`):** Zero diffs in `package.blood`, `workspace.blood`, `package.lock`, `native/clot_fs_space.c`; `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `40` advice) / `clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (**`99/99`**), VM (**`3/3`**), `phase0` (**`19/19`**), release `clot` (`0.3.2`, `2,718,160` B, `libc.so.6` only), offline standalone CLI build w/o `desktop/` (`rc=0`, `libc.so.6` only), `clot-desktop` (`0.4.0`, `3,618,608` B, headless `rc=2`), full `download` smoke & tamper probes (incl. symlink `.clot-part`/`.meta.json`, forged sidecar, corrupt JSON meta, nested parent, `HTTPS`/`HTTP` refusal, Ollama/HF guardrails, `--keep-part`, `--reserve-bytes`), `QA §43` nits fixed (`README.md:19`, `format_move_error_gui` zero backticks).
- **CI Run `53268264708` (`8a35d56`) — `4/4` `success`:** Linux `arm64` (`164962655183`, `57s`, `99/99`), Linux `x86_64` (`164962655146`, `1m 50s`, `99/99`, headless desktop `rc=2`), Windows `x86_64` (`164962655174`, `2m 4s`, `QA-050` `available_bytes=235766321152`, root **`73/99`** w/ `26` symlink allowlist, `phase0` **`17/19`** w/ `2`), macOS `arm64` (`164962654865`, `2m 16s`, `99/99`).

---

### 0.0k Prior Verdict (Superseded by Section 0 Above): `v0.5.0` Slice 3 (`#1`): Linux Freedesktop Packaging & Polish (`73bddb8`) — **`PASS` (CI `53264796849` `4/4` Green)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict:** **`PASS`** — zero Critical, High, Medium, or blocking Low defects; ready for merge / next `v0.5.0` slice.
- **Diff Audit (`d6b35ab..73bddb8`):**
  - `packaging/linux/clot-desktop.desktop`: strict Python Freedesktop v1.5 spec check `PASS` (`11` keys, `Categories=Utility;System;`, `Keywords=9`, `StartupWMClass=clot-desktop` matches live X11 `res_name=clot-desktop` / `res_class=Clot-desktop`; `desktop-file-validate` unavailable on host).
  - `packaging/linux/clot.svg`: standalone XML SVG (`128x128`, `viewBox="0 0 128 128"`), zero external refs/scripts/data URIs, `url(#bg)`/`url(#drop)` valid.
  - `format_move_error_gui` (`desktop/src/{state,worker}.blood`, `desktop/tests/desktop_tests.blood`): rewrites only the two `src/migrate.blood` hard-link refusal phrases (`:2571`, `:2649`) to reference the real `"Break hard-link"` toggle (`desktop/src/views.blood:520`), keeps CLI strings and `WorkerOutcome.tech_detail` untouched, and passes unrelated errors through unchanged.
  - `README.md` / `SKILL.md` / `EMLINK_ERRNO` / `clot_fs_space.c`: zero `Zero-Bill` phrasing in `README.md`; live `feature/v0.5.0` text accurately reflects Blood `0.0.30` + `ADR-010` shim; install snippet paths match; `.agents/skills/blood/SKILL.md` intentionally left at vendored `v0.0.25` snapshot; `EMLINK_ERRNO = 31` and UTF-8→UTF-16 comments accurate.
- **Local Verification (`blood 0.0.30`, `BLOOD_DB="$HOME/.cache/blood-qa-030"`):** `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`91/91`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), `clot-desktop` (`0.4.0`, `3,618,608` B, headless `rc=2`).
- **Live `Xvfb :99` + Vulkan `llvmpipe` Verification:** `qa/x11_interactive_r6.py` **`rc=0`** (`0` stdout/stderr, `[hard-linked]`, Move invalidation `banner_diff=0.0545`, `QA-090` scrim, `(restored)`, `WM_DELETE_WINDOW` `rc=0` in `32 ms`), plus targeted cross-FS hard-linked Move preview refusal + `XGetClassHint` probe **`rc=0`** (visually verified `"Break hard-link"` toggle banner directly above the switch; `DST_EXISTS=False`).
- **CI Run `53264796849` (`feature/v0.5.0` @ `73bddb8`) — `4/4` `success`:** Linux `arm64` (`164951701871`, `1m 12s`, `91/91`), Linux `x86_64` (`164951701840`, `2m 3s`, `91/91`, headless desktop `rc=2`), Windows `x86_64` (`164951701528`, `2m 24s`, `QA-050` `available_bytes=235766685696`, root **`65/91`** w/ `26` symlink allowlist, `phase0` **`17/19`** w/ `2`), macOS `arm64` (`164951701901`, `2m 37s`, `91/91`).
- **Findings / Informational:** Zero new defects (`QA-069`–`QA-091` remain `CLOSED`). Non-blocking notes: `README.md:19` typo (`"both QA §42 PASS"` vs. Slice 1 §41 / Slice 2 §42); literal backticks around `` `clot move --break-hardlink` `` in plain-text GUI banner; `desktop-file-validate` & live KDE/GNOME launcher menu integration `NOT TESTED`.

---

### 0.0j Prior Verdict (Superseded by Section 0 Above): `v0.5.0` Slice 2: `ADR-010` / Issue `#3` `clot_disk_space` C11 Shim (`d6b35ab`) — **`PASS` (CI `53263989944` `4/4` Green)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict:** **`PASS`** — zero Critical, High, Medium, or blocking Low defects; ready to advance to `v0.5.0` Slice 3 (or merge).
- **Security & Scope Audit (`c60f792..d6b35ab`):** `native/clot_fs_space.c` (171 lines) passes `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion` cleanly; strict NULL/zero-length/embedded-NUL rejection, zeroed outputs on error, bounded stack buffers, `EINTR` retry, `clot_mul_u64` overflow checks, Win32 `WIN32_LEAN_AND_MEAN`/no `<wchar.h>`/`MB_ERR_INVALID_CHARS`/correct `GetDiskFreeSpaceExW` argument order, zero heap alloc/globals/process exec (`nm -u` object: only `__errno_location`, `memchr`, `memcpy`, `statvfs`). Root `package.blood` exposes strictly `symbols: ["clot_disk_space"]`; `desktop/package.blood` adds `allow_ffi: true` on `clot` only; `phase0/` stays zero-FFI; zero `std.sys.Process` calls remain in `src/`/`desktop/`/`tests/` (`.Process` verified required solely by `std.sys.Signals.Live` in Blood `0.0.30` `std.sig:6391`). `.github/workflows/ci.yml` is a strict 1:1 `rootAllow` rename (`df -Pk parser` → `clot_disk_space shim`).
- **Local Verification (`blood 0.0.30`, `BLOOD_DB="$HOME/.cache/blood-qa-030"`):** `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`90/90`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), `clot` release (`0.3.2`, `2,517,456` B, `libc.so.6` only, `nm -D` shows `statvfs@GLIBC_2.2.5` & zero `popen`/`system`/`exec`/`posix_spawn`/`fork`/`vfork`), standalone offline CLI build without `desktop/` (`BLOOD_OFFLINE=1`, `rc=0`, `2,517,456` B, `libc.so.6` only), `clot-desktop` (`0.4.0`, `3,614,512` B, headless `rc=2`).
- **Live `storage --json` & `doctor --json` Parity vs `df -Pk`:** Exact **`0 B` drift** on `-dir`, `models 日本語 dir`, and `/dev/shm/.../models` (`tmpfs`), plus `doctor --json` nonexistent nested `--index` resolving cleanly on both `overlay` (`80.67 GiB / 97.87 GiB`) and `tmpfs` (`7.81 GiB / 7.81 GiB`).
- **CI Run `53263989944` (`feature/v0.5.0` @ `d6b35ab`) — `4/4` `success`:** `Linux arm64` (`164949149094`, `1m 1s`, `90/90`), `Linux x86_64` (`164949149322`, `1m 42s`, `90/90`, headless desktop `rc=2`), `Windows x86_64` (`164949149339`, `2m 41s`, `QA-050 D:\a\_temp\mv-win-smoke available_bytes=235766702080`, `Windows CLI smoke battery passed`, root **`64/90`** w/ `26` exact symlink allowlist, `phase0` **`17/19`** w/ `2`), `macOS arm64` (`164949149512`, `1m 53s`, `90/90`).
- **Findings / Informational:** Zero new defects (`QA-069`–`QA-091` remain `CLOSED`). Three non-blocking notes in §42.5: minor comment phrasing on `native/clot_fs_space.c:89-93`, Win32 `GetDiskFreeSpaceExW` regular-file / bare-UNC-slash / stripped-`\\?\` long-ancestor edge semantics (all gracefully return `available: false`), and Blood `0.0.30` disabling test verdict cache for `desktop`. Live `clot-desktop` GUI on `d6b35ab` is `NOT TESTED` (unchanged `desktop/src/`).

---

### 0.0i Prior Verdict (Superseded by Section 0 Above): `v0.5.0` Slice 1: Blood `v0.0.30` Toolchain Migration (`c60f792`) — **`PASS` (Windows CI `164889306988` In Progress)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.30` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict:** **`PASS`** — zero regressions from `0.0.25` → `0.0.30`; `clot-review` verified cleanly at `c60f792f0bcb899ab378bf64f1e11748cc71d423`. Verify Windows CI job `164889306988` completes green before merging or starting Slice 2.
- **Diff Audit (`02d8ab8..c60f792`):** `workspace.blood` & `phase0/package.blood` pin `0.0.30`; `desktop/package.blood` dropped `ui.desktop` `.Git` override; `package.lock` pins all `12` deps uniformly to `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`, **0** `.Git` overrides); root `package.blood` untouched (zero `pkg/*`, zero FFI); release versions unchanged (`0.3.2` / `0.4.0`); `.github/workflows/ci.yml` SHA-256 digests match official `anomalyco/blood` `v0.0.30` `SHA256SUMS.txt` byte-for-byte with strict Clang floor (`>= 18` Linux arm64, `>= 17` Apple clang / `>= 18` upstream macOS arm64); minimal code diffs and `ADR-012` / `docs/BLOOD-RESEARCH.md` §5.6 verified.
- **Local Verification (`blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)`, `BLOOD_DB="$HOME/.cache/blood-qa-030"`):** `blood pkg fetch` (`rc=0`, `12` deps), `blood load .` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`89/89`** cold), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), `clot` release (`0.3.2`, `2,574,752` B, `libc.so.6` only, `doctor --json` reports `Blood 0.0.30`), `clot-desktop` (`0.4.0`, `3,688,240` B, links `libwgpu_native.so`, headless `rc=2`). `$HOME/.blood` (`0.0.25`) untouched.
- **Live `Xvfb :99` + Vulkan `llvmpipe` Smoke (`qa/x11_interactive_r6.py`):** **`rc=0`** (`BUILD PASS`, `LAUNCH PASS`, `INTERACTIVE TEST PASS`). Visually verified `[hard-linked]`, Move invalidation (`banner_diff=0.0545`, `apply_disabled_after_edit=true`), `QA-090` scrim (`header 27.8->15.6`, `top 26.3->14.6`, `bottom 29.4->16.8`), `(restored)`, and `WM_DELETE_WINDOW` (`rc=0` in `32 ms`, `0` stdout / `0` stderr).
- **CI Run `53245144314` (`feature/v0.5.0` @ `c60f792`):** `macOS arm64` (`164889306780`, `2m 11s`) **`success`**, `Linux x86_64` (`164889306966`, `2m 4s`) **`success`**, `Linux arm64` (`164889306990`, `1m 22s`) **`success`**, `Windows x86_64` (`164889306988`) **`in_progress`** at review close.
- **Findings / Informational:** Zero new defects (`QA-069`–`QA-091` remain `CLOSED`). Non-blocking follow-ups: `README.md` and `.agents/skills/blood/SKILL.md` still mention `0.0.25`; `src/fs.blood:419` comment intentionally unchanged; Blood `0.0.30` emits `11`/`2` lint advice items.

---

### 0.0h Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 6 Review + Bare-Metal Addendum (`fde4b48` / `2c99959`) — **`PASS` | `QA-069`–`QA-091` `CLOSED` | CI `4/4` GREEN | READY TO MERGE PR #5**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Merge Recommendation:** **`PASS` — Ready to merge PR #5 into `agent/dev`; NOT ready for release tag until separately decided** (honest untested items and upstream `pkg/ui` `0.0.25` limitations listed below).
- **Verdict (`fde4b48` code/tests, `2c99959` docs HEAD, see `docs/QA-REPORT.md` Sections 39–40):**
  - **Code/Docs Split:** `git diff fde4b48..2c99959 -- '*.blood' '*.lock' '*.yml' '*.yaml'` is **empty** (docs-only delta).
  - **`QA-091` (`CLOSED`):** All `5` `std.sys.Host` test blocks in `desktop/tests/desktop_tests.blood` isolate env via `provide { std.sys.Env.Empty }` **after** `TempDir.with_prefix(...)`; static multi-line audit confirmed zero unisolated env-reading calls in `tests/` or `desktop/tests/`. Disproved the apparent Apple M4 `PoolTasks` spin.
  - **Round 6 Polish (`PASS`):** `clear_share_preview_state`/`clear_move_preview_state` clear stale `"dry-run preview ready"` banners without hiding unrelated notices; `duplicate_member_role` distinguishes `[hard-linked]` using `FileIdentity.key()` (zero-inode safe, display only, dedup math untouched); `normalize_display_path` / `format_scan_diagnostic_for` normalize paths on `Duplicates`, `Storage & Health`, `Share / Move`, and `Rollback`.
  - **Local Verification (`clot-review`, `BLOOD_DB="$HOME/.cache/blood-qa"`):** `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `7` pre-existing advice), `blood lint clot_desktop` (`rc=0`, `0` findings), `blood test --timeout 120` (`rc=0`, `89/89`), `blood test --engine vm -k "(VM)"` (`rc=0`, `3/3`), independent sentinel-`HOME` test (`rc=0`, `10/10`, `SENTINEL_ATIME_DIFF=0`), `clot-desktop` build (`rc=0`, `3,536,600` B, headless `rc=2`), `qa/x11_interactive_r6.py` (`rc=0`, `Xvfb :99` + `llvmpipe`: `[hard-linked]` badge, Move invalidation `banner_diff=0.0545`, `QA-090` scrim, `(restored)` label, `WM_DELETE_WINDOW` `rc=0` in `32 ms`).
  - **Bare-Metal Linux `x86_64` Hardware Verification (§40, user-supplied on `2c99959`):** EndeavourOS (`2026.08.15`), Linux `6.18.67-1-lts`, `x86_64`, KDE Plasma (KWin Wayland `1366x768@60.06`, scale `1x`), **AMD Radeon Vega 8 (`RADV RAVEN`, Mesa `26.3.1-arch1.3`, Vulkan `1.4.363`)**, `clang 23.1.7`, `wayland-client 1.26.0`, `xcb 1.17.0`, `xkbcommon 1.13.3`, rootless `wgpu-native v29.0.1.1` + `wgpu-clang` wrapper (`WGPU_NATIVE_DIR` alone insufficient on Blood `0.0.25`), `Noto Sans CJK JP/HK/KR/SC` installed. **`BUILD PASS`** (`89/89`, `3/3` VM, `19/19` `phase0`, `clot` `0.3.2` `libc.so.6` only, `clot-desktop` `0.4.0` `3.5M` linked to `libwgpu_native.so`). **`LAUNCH PASS`** on **both** native Wayland **and** X11/XWayland fallback (`0` stdout/stderr, `1140x740`, `780px` min width clean, fresh onboarding, `broken.gguf` `malformed` badge, `PARTIAL 1 scan diagnostic(s)`, descenders `gjpqy` crisp). **Interactive:** KDE Wayland Remote Control permission dialog blocked synthetic `xdotool` clicks (not bypassed; click-driven Linux flows covered by §39 `Xvfb :99` + `llvmpipe` `qa/x11_interactive_r6.py` `rc=0`).
  - **CI Runs `53133852302` (push) & `53133857545` (PR #5) — `4/4` `success`:** Linux `x86_64` `89/89` (headless `clot-desktop` `rc=2`), Linux `arm64` `89/89`, macOS `arm64` `89/89`, Windows `x86_64` **`63/89`** (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, `0` `clot_desktop`/`QA-091` failures, `phase0` `17/19` w/ `2/2` exact symlink allowlist).
  - **Findings Status:** **`QA-069`–`QA-091` all `CLOSED`** (zero open Critical/High/Medium or blocking Low defects).
  - **Non-Blocking Upstream Blood `pkg/ui` `0.0.25` Limitations (§40.3):** (1) Linux CJK tofu (`□□□`): `linux/text_linux.c:207-209` hardcodes a single fallback face (`DejaVu Sans` / `Noto Sans` / `faces[0]`), no per-glyph `FC_CHARSET`/`FcFontSort` fallback; (2) X11 legacy `WM_NAME(STRING)` mojibake: `linux/x11_linux.c:1203,1692` writes raw UTF-8 into Latin-1 `XCB_ATOM_WM_NAME`; (3) Generic `W`/`X` icon (no `.desktop` entry / icon in `v0.4.0`).
  - **Remaining Untested Items / Minor Notes:** Live Linux `arm64` GUI, `x86_64-apple-darwin`, manual macOS `800x540` resize, interactive KDE Wayland clicks (blocked by permission dialog), CI skipping desktop binary builds on `arm64`/`macos`/`windows`, `BUILDER-STATE.md`/`SESSION-HANDOFF.md` citing prior QA SHA `6254d4e` (§37) instead of `4760884` (§38), core `--break-hardlink` error text phrasing, `QA-024`, `QA-048`.

---

### 0.0g Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Final Pre-PR Review (`cce5bff`) — **CI `53087395841` 4/4 GREEN | `QA-084` CLOSED | `DO NOT MERGE YET` (2 Native macOS Blockers)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Merge Recommendation:** **`DO NOT MERGE YET (RECOMMEND DRAFT PR / BLOCKED ON 2 NATIVE macOS CHECKS)`**
- **Verdict (`cce5bffb936430863e7a9d09cccbf133166836f3`, see `docs/QA-REPORT.md` Section 38):**
  - **Delta Audit (`27250cc..cce5bff`):** Zero production edits between `27250cc` and `cce5bff` (only `desktop/tests/desktop_tests.blood` and docs/coordination files). `content_root_key()` (`desktop/tests/desktop_tests.blood:66-72`) **strictly asserts** the exact platform layout (`win_root/root/body` on macOS, `win_root/root` elsewhere) across all 6 updated key lookups without weakening tests; remaining `.child("root")` / `win_root` assertions (`btn_theme`, `app_title`, `header_sep`, `rb_confirm_dialog`) match `views.blood:663-699` exactly.
  - **Local Verification (`clot-review`, `BLOOD_DB="$HOME/.cache/blood-qa"`):** `blood check` (`rc=0`), `blood lint clot_desktop` (`rc=0`, `0` findings), `blood test --timeout 120 -k "clot_desktop"` (`rc=0`, `9/9` passed). Prior Linux `x86_64` live `Xvfb :99` + `llvmpipe` interactive QA (`qa/x11_interactive_r5.py` on identical production code `27250cc`, §37) remains **`INTERACTIVE TEST PASS`**.
  - **GitHub Actions CI Run `53087395841` (`cce5bff`, latest on `feature/desktop-gui` — 4/4 `success`):**
    - Linux `x86_64` (`164390843027`, `1m 29s`): `88/88`, VM `3/3`, `phase0` `19/19`, `clot-desktop` `0.4.0` built (`rc=2` headless without `wgpu-native` — **not** a live GUI launch).
    - Linux `arm64` (`164390843084`, `1m 37s`): `88/88`, VM `3/3`, `phase0` `19/19` (`clot-desktop` skipped).
    - macOS `arm64` (`164390843270`, `2m 17s`): `88/88`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2` only (`clot-desktop` skipped).
    - Windows `x86_64` (`164390842910`, `2m 11s`): `clot.exe` `0.3.2` + `Windows CLI smoke battery passed` (`QA-050` `available_bytes=235741790208`); root **`62/88`** (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)`, `0` unexpected, `0` refused); `phase0` **`17/19`** (`2/2` exact symlink `std.sys.IoError (tag 1)`) (`clot-desktop.exe` skipped).
  - **Finding Reconciliation (`QA-069`–`QA-090`):** **`QA-084`** is now **`CLOSED`** (verified by `windows-latest` CI `53087395841`: `0` non-allowlisted failures!). **`QA-069`–`QA-090`** are all **`CLOSED`** (zero open Critical/High/Medium or automated-test Low defects).
  - **Concurrency Code Audit (`src/hash.blood`, `desktop/src/{main,worker}.blood`, `desktop_tests.blood`):** No mutex cycle or missing `release_mutex` found; `run_job_sync` at `:318` uses a separate inner `WorkerSlot`. Note that `main.blood:268,366` + `hash_candidates_parallel` (`src/hash.blood:293-323`) nest `scope { fork }` inside `PoolTasks` workers (and 5+ desktop tests sequentially instantiate `provide { PoolTasks }`), making an upstream Blood `0.0.25` 10-core M4 scheduler spin a concrete hypothesis requiring hardware evidence.

### 2 Remaining Merge / Release Blockers (Action Required Before Merge)
1. **Live macOS `arm64` screenshot missing for `27250cc`/`cce5bff`:** Capture a live screenshot confirming `Toolbar.Unified { sidebar_w: 0.0 }` + flush `52pt` header clears the macOS traffic lights at normal (`1140x760`) and minimum (`780x520` / `800x540`) sizes (`image.png` was taken on older `8c51b41`).
2. **Apple M4 `10`-core `PoolTasks` concurrency stall unresolved:** Earlier native M4 runs (`9b972f0`, `8c51b41`) stalled at `831.7%–937.3% CPU` (`85/87`). Repro with `BLOOD_THREADS=1` + `sample <pid> 2` on real M4 hardware to determine whether normal scanning, cancellation, or shutdown can stall (do **not** dismiss solely because `macos-15` CI passed `88/88`).

---

### 0.0f Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 5 Final Verification (`27250cc` / `641ce42`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-084` Windows CI Re-Run + Live macOS Screenshot)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`27250cc` / `641ce42`, see `docs/QA-REPORT.md` Section 37):**
  - **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`):** **`PASS`** (**`BUILD PASS`**, **`LAUNCH PASS`**, **`INTERACTIVE TEST PASS`**) — `88/88` tests (`9` cached), `3/3` VM, `19/19` `phase0` (`3` cached), `0` `clot_desktop` lint findings, `clot` `2,730,400` B (`libc.so.6` only, `0.3.2`), `clot-desktop` `3,548,888` B (`0.4.0`, headless `rc=2`, `2` stderr lines).
  - **Live X11 Interactive Suite (`qa/x11_interactive_r5.py`, `rc=0`):** Verified fresh onboarding, Settings Dark + Light (`Save Settings Atomically` unclipped; disabled `Add Folder` `.Secondary` readable in Dark / soft contrast in Light), live typing into Settings `v.field` with spaces -> `config.json`, `Ctrl+R` + `Scan` -> `index.json` (`7` entries incl. `日本語 dir`, `1` `malformed_gguf`), `"qwen2"` search (`diff=0.1052`) & clear (`diff=0.0000`), Light theme (`lum 25.7 -> 243.5`), `800x540` narrow (**zero mid-filename wrap!**), `Storage & Health` (**all `11` doctor checks incl. `runtime_capabilities` + `[warn:malformed_gguf]` fit with zero scrolling**), full `Share / Move` round-trip (`Preview` zero mutation, `Apply` `nlink=3` + `2` WALs, **`QA-090` 100% full-window scrim** `hdr 27.8->15.6` / `top 26.3->14.6` / `bot 29.4->16.8`, `diff=1.000`, `Cancel` & `Escape` unchanged, `Confirm Rollback` distinct inode `2228822 != 2228823` SHA-256 verified + **`(restored)`** label), and clean `WM_DELETE_WINDOW` exit (`rc=0` in `33 ms`, `0` stdout / `0` stderr).
  - **CI Run `52978958793` (`8c51b41`) Independently Audited:** Linux `x86_64` `87/87` (`clot-desktop` built, headless `rc=2`), Linux `arm64` `87/87` (`clot` only), macOS `arm64` `87/87` (`clot` only), Windows `x86_64` `60/87` (`26/26` exact `$rootAllow` symlink `std.sys.IoError (tag 1)` + `1` failure at `desktop_tests.blood:736`, `phase0` skipped).
  - **Finding Status:**
    - **`CLOSED`:** `QA-069`–`QA-083`, **`QA-085`** (Windows `ui.desktop` `.Git` verified in CI `52978958793` + user native Clang `23.1.7`), `QA-086`–`QA-089`, **`QA-090`** (full-window scrim verified), and `rollback_mode_label` (`(restored)` verified).
    - **`CODE VERIFIED / AWAITING WINDOWS CI RE-RUN`:** **`QA-084`** (`FaultFs` `Stat`/`Denied` + synthetic `identity_only: true` parent check pass cross-platform while keeping POSIX `ENOTDIR` + `Fs.symlink` active).
    - **`CODE & SCENE VERIFIED / PENDING LIVE macOS SCREENSHOT`:** macOS `Toolbar.Unified { sidebar_w: 0.0 }` + `draw_app_with_chrome(..., true)` (`app_title.x >= 80.0`, `header_sep.y >= 51.0`).
  - **Minor Non-Blocking Notes:** Light disabled `Add Folder` text contrast is fairly soft; `Confirm Rollback` wraps long `tx_id` mid-hex; synthetic `inode_low: 999999` / `dev: 1` check has negligible collision risk; user/Builder real macOS Sequoia `15.8.3` (Apple M4) reported `85/87` with `937.3% CPU` spin in 2 concurrent `PoolTasks` tests (vs `macos-15` CI `87/87`; repro `BLOOD_THREADS=1 blood test --timeout 120` + `sample <pid> 2`).

### Next Actions (Release Gate)
1. **User / Coordinator:** Push `feature/desktop-gui` (`641ce42`) and re-run **`windows-latest` CI** to confirm `QA-084` yields **`61/87` (`26` exact `$rootAllow` symlink ENOSYS, `0` non-allowlisted failures)** and `phase0` passes!
2. **External macOS Run:** Capture live macOS `arm64` screenshot confirming Round 5 unified toolbar traffic-light alignment (`Clot` clears traffic lights, `52pt` flush header).
3. *(Optional `v0.4.x` polish):* Boost Light disabled `.Secondary` button text contrast; widen `ui.kit.dialog` inner width slightly so `tx_id` wraps cleanly; investigate M4 `PoolTasks` spin upstream if reproducible.

---

### 0.0e Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 4 Final Verification (`e3a6b3d` / `0690aa1`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-085` Windows CI Pending Push)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`e3a6b3d` / `0690aa1`, see `docs/QA-REPORT.md` Section 36):**
  - **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`):** **`PASS`** (**`BUILD PASS`**, **`LAUNCH PASS`**, **`INTERACTIVE TEST PASS`**) — `87/87` tests (`9` cached), `3/3` VM, `19/19` `phase0` (`3` cached), `0` `clot_desktop` lint findings, `bench_gguf_parse_header` spot check `9,716.5 ns/iter` / `1,014.4 MB/s` / `2.1 MiB`, standalone `clot` `2,730,400` B (`libc.so.6` only, `0.3.2`), `clot-desktop` `3,528,408` B (no-display `rc=2`, `2` stderr lines).
  - **Full Live X11 Interactive Suite (`qa/x11_interactive_r4.py`, `rc=0`):** Verified fresh onboarding launch, live X11 typing into Settings `Directory path to scan` **with spaces** -> `config.json` on disk, live `Ctrl+R` + `Scan` -> `index.json` (`7` entries incl. `日本語 dir`, `1` `malformed_gguf` diagnostic), live `"qwen2"` search typing (`diff=0.1032`) & `Ctrl+A`+`BackSpace` clear (`diff=0.0000`), Light theme (`lum 25.7 -> 243.5`), `800x540` narrow wrap (clean bottom margin, zero clipping!), scrolled `Storage & Health` showing `[warn:malformed_gguf]` (NO raw `DiagnosticSeverity.Warning`), full safe mutation round-trip (`Preview Share` zero mutation + `4.09 KiB`, `Apply Share` real `nlink=3` + `2` committed WALs, `Rollback...` Cancel unchanged, **`Escape` closes dialog** unchanged, `Confirm Rollback` real distinct inode `2230031 != 2230032` + SHA-256 verified), and clean `WM_DELETE_WINDOW` exit (`rc=0` in `33 ms`, `0` stdout / `0` stderr)!
  - **Closed Findings:** **`QA-069`–`QA-084` and `QA-086`–`QA-089`** (100% of Linux-verifiable Critical, High, Medium, and Low items; Round 4 also resolved both Round 3 cosmetic notes!).
  - **Blocked (Awaiting Windows CI):** **`QA-085`** (MEDIUM — `ui.desktop` `.Git` @ `e6c42ddbd582`, awaiting HTTP `403` push resolution + live `windows-latest` CI).
  - **New Low Non-Blocking Cosmetic Finding:** **`QA-090`** (LOW — `ui.kit.dialog` partial scrim covers only bottom ~45% of `1140x760` window in `qa-r4-ops-rb-dialog.png`; `Cancel`/`Escape`/`Confirm Rollback` all work cleanly). *(Plus tiny post-rollback label note: `views.blood:535` shows `(canonical_copy (verified))` after backup removal even for `backup_inode_swap` txs.)*
  - **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** solely on external gates (HTTP `403` push resolution -> live `windows-latest` CI for `QA-085`, plus external macOS/Windows/desktop-Linux interactive tests). Zero remaining blocking defects on Linux!

### Next Actions (Release Gate)
1. **User / Coordinator:** Resolve git push HTTP `403` to push `feature/desktop-gui` (`0690aa1`) and `agent/qa`, then run live **`windows-latest` CI** for `QA-085`.
2. **External QA:** Run interactive macOS `arm64`, Windows `x86_64`, and native Linux desktop checks once Windows CI passes.
3. *(Optional `v0.4.x` polish):* `QA-090` full-viewport dialog scrim (`ui.kit.dialog` / root overlay) and preserving `backup_inode_swap` label after rollback removes backup.

---

### 0.0d Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 3 Final Verification (`340d902` / `f220469`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-085` Windows CI Pending Push)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`340d902` / `f220469`, see `docs/QA-REPORT.md` Section 35):**
  - **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`):** **`PASS`** (**`BUILD PASS`**, **`LAUNCH PASS`**, **`INTERACTIVE TEST PASS`**) — `86/86` tests (`9` cached), `3/3` VM, `19/19` `phase0` (`3` cached), `0` `clot_desktop` lint findings, standalone `clot` `2,730,400` B (`libc.so.6` only, `0.3.2`), CLI `share --json` `4192` B (`[4192, 0]`), `clot-desktop` `3,528,408` B (`WM_DELETE_WINDOW` exits `rc=0` in `107 ms`, `0` stderr), all 8 `qa-r3-*.png` screenshots visually verified!
  - **Closed Findings:** **`QA-069`–`QA-084` and `QA-086`–`QA-089`** (100% of Linux-verifiable Critical, High, Medium, and Low findings!).
  - **Windows `x86_64`:** **`BLOCKED` (`QA-085` awaiting HTTP `403` push resolution + live `windows-latest` CI)**.
  - **macOS `arm64` / native desktop Linux GPU / Wayland:** **`NOT TESTED`**.
  - **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** solely on external gates (HTTP `403` push resolution -> live `windows-latest` CI for `QA-085`, plus external macOS/Windows/desktop-Linux interactive tests). Zero remaining code blockers on Linux!

### Minor Non-Blocking Cosmetic Notes (`v0.4.x` Backlog)
- `Scan Diagnostics (1)` displays raw enum name `DiagnosticSeverity.Warning` (`[DiagnosticSeverity.Warning:malformed_gguf]`) instead of `"warn"`.
- At minimum `800x540` width, `qwen2-7b-00001-of-00002` wraps to 3 path lines (`4` total) touching the bottom row border (clean at `1140x760` dark & light).

### Next Actions (Release Gate)
1. **User / Coordinator:** Resolve git push HTTP `403` to push `feature/desktop-gui` (`f220469`) and `agent/qa` and run live **`windows-latest` CI** for `QA-085`.
2. **External QA:** Run interactive macOS `arm64`, Windows `x86_64`, and native Linux desktop checks once Windows CI passes.

---

### 0.0c Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 2 Re-QA & Live `Xvfb :99` / Vulkan Audit (`f4caf02` / `22e9244`) — **Linux `x86_64` `PASS` | Overall `BLOCKED` (`QA-085` Windows CI Pending Push)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`f4caf02` / `22e9244`, see `docs/QA-REPORT.md` Section 34):**
  - **Linux `x86_64` (`Xvfb :99` + Vulkan `llvmpipe`, rootless `wgpu-native v29.0.1.1`):** **`PASS`** (**`BUILD PASS`**, **`LAUNCH PASS`**, **`INTERACTIVE TEST PASS`**) — `85/85` tests, `3/3` VM, `19/19` `phase0`, `2/2` `QA-SEC34` overlay, `0` `clot_desktop` lint findings, standalone `clot` `2,726,304` B (`libc.so.6` only), `clot-desktop` `3,520,216` B (baked rpath, `WM_DELETE_WINDOW` exits `rc=0` in `107 ms`, `0` stderr), 14 live screenshots visually audited across all 6 tabs, light theme, narrow `800x540`, `Browse...` fallback, and dry-run Share preview (no mutation).
  - **Windows `x86_64`:** **`BLOCKED` (`QA-085` Option 1 awaiting push + live `windows-latest` CI)** — `ui.desktop` `.Git` pin `e6c42ddbd582` verified clean (`0` `<wchar.h>`, `0` `__asm__`, other `11` deps @ `427981f4d5a5`, `ci.yml` untouched), **but Windows CI has not run yet** due to HTTP `403`.
  - **macOS `arm64` / desktop Linux GPU / Wayland:** **`NOT TESTED`**.
  - **Overall `v0.4.0` Release Verdict:** **`BLOCKED`** until HTTP `403` push resolves, `windows-latest` CI passes on `f4caf02+`, and external macOS/Windows/Linux-desktop checks complete.

### Finding Summary (`QA-069`–`QA-089`)
- **Closed:** `QA-069`–`QA-084`, `QA-086` (all Critical, High, and Round 1 Linux-verifiable Medium/Low items).
- **Blocked (Awaiting Windows CI):** `QA-085` (MEDIUM — `ui.desktop` `.Git` @ `e6c42ddbd582`).
- **Open Non-Blocking Low Polish / Core Estimate Bugs (found live):**
  1. **`QA-087` (LOW — `desktop/src/views.blood:187`):** Fixed `58pt` `Models` row height clips wrapped 2-line paths (`3` lines total) at `1140x760` and `800x540`. Raise row height (`74–80pt`) or single-line middle-truncate paths.
  2. **`QA-088` (LOW — `desktop/src/views.blood:164,258,298,347,422,549`):** Hardcoded `h: .Fixed(260..420)` scroll containers waste ~150–180pt at `1140x760` and slice `Preview Move`/`Apply Move`, `Doctor status`, and `Save Settings`. Also style `search_input`/`inspect_path` with an inset border and replace CLI flag text `(pass --apply or --yes to execute)` in GUI preview actions.
  3. **`QA-089` (LOW — pre-existing core `src/migrate.blood` `run_share`):** `Preview Share` sums `8.18 KiB` across 2 hard-linked paths sharing one `4.09 KiB` inode (`Duplicates` correctly reports `4.09 KiB`). Deduplicate `total_saved_bytes` by source `FileIdKey`.
- **Minor Doc Nit:** `BUILDER-STATE.md`/`SESSION-HANDOFF.md` cite `origin/agent/qa @ 03849db` (local-only due to HTTP `403`).

### Builder / Coordinator Next Actions
1. Resolve git push HTTP `403` to push `feature/desktop-gui` (`f4caf02+`) and `agent/qa` and run live **`windows-latest` CI** for `QA-085`.
2. *(Optional, before tagging `v0.4.0`)* Fix `QA-087` (row height), `QA-088` (flexible scroll heights + field borders + GUI dry-run copy), and `QA-089` (inode-deduped `share` preview savings).
3. Request external interactive macOS `arm64`, Windows `x86_64`, and native Linux desktop tests once Windows CI is green.

---

### 0.0b Prior Verdict (Superseded by Section 0 Above): `v0.4.0` Round 1 Re-QA (`feature/desktop-gui` @ `9b972f0`) — **`FAIL`** *(0 Critical/High; 3 Medium `QA-082`/`QA-083`/`QA-085` + 2 Low `QA-084`/`QA-086`)*

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`9b972f06f681566ec7bbf4b58f9266697c968fb1`, see `docs/QA-REPORT.md` Section 33):** **`FAIL`** — **all prior Section 32 findings `QA-069`–`QA-081` are closed** (0 CRITICAL/HIGH data-safety bugs remain; `83/83` workspace tests, `3/3` VM, `19/19` `phase0`, `4/4` independent QA adversarial overlay tests, `0` `ui.lint_layout` default findings on all 6 tabs at `1140x760` and `780x520`, standalone `clot` `2,726,304` B `libc.so.6` only, `clot-desktop` exits cleanly `rc=2` in `71 ms`). **However, 3 MEDIUM defects (`QA-082`, `QA-083`, `QA-085`) and 2 LOW defects (`QA-084`, `QA-086`) remain open.**
- **Per-Platform Matrix:**
  - **Linux `x86_64` (this VM, `clang 18.1.3`, Wayland/XCB/xkb/HB/FT/FC libs present, no `/usr/local` `wgpu-native` v29):** **`BUILD PASS`** (`3,475,144` B), **`LAUNCH BLOCKED`** (clean `rc=2`, `71 ms`, 2 stderr lines — NOT a GUI LAUNCH PASS), **`INTERACTIVE BLOCKED`**.
  - **Linux `x86_64`/`arm64` (with `clang-19` + `/usr/local` `wgpu-native` v29):** `NOT TESTED`.
  - **macOS `arm64` (Xcode CLT `16.3+`):** `NOT TESTED` (CI run `52898187012` headless checks passed).
  - **Windows `x86_64` (Blood `0.0.25`, MSVC x86):** **`BUILD BLOCKED` (`QA-085`)** (`ui.desktop/win/desktop_win.c` rejected by Blood `0.0.25` `__asm__` check, `refused=6`), **`LAUNCH` / `INTERACTIVE`**: `NOT TESTED`. Standalone `clot.exe` CLI **passed** (`51/77`, `26/26` allowlisted symlink `IoError`).
  - **macOS `x86_64`:** `NOT TESTED` (no `macos-x86_64` Blood `0.0.25` tarball).

### Actionable Builder Fix Checklist (Round 2: `QA-082`–`QA-086`)

1. **`QA-082` (MEDIUM — `desktop/src/worker.blood:288-292`, `src/ops.blood:1946-1953`):** On a fresh profile with no `index.json` yet, `RefreshAll` still calls `run_storage`, triggering `Storage error: not found: ...` and a red `ERROR` banner that hides `"No index yet — add a model folder in Settings and click Scan."`. **Fix:** Skip `run_storage` in `RefreshAll` when `o.index.is_none()` (and `try_load_index` succeeded with `.None`); add regression test.
2. **`QA-083` (MEDIUM — `desktop/src/worker.blood:651-653`, `desktop/src/main.blood:323`):** `apply_worker_outcome` drops `o.error`/`o.tech_detail` and sets `job_status = .Cancelled` whenever `o.cancelled && o.error.is_some()`, letting `.PollWorker` auto-quit hide errors. **Fix:** Preserve `o.error`/`o.tech_detail` and block auto-quit whenever `o.error.is_some()`, even if `o.cancelled` is true; add regression test.
3. **`QA-085` (MEDIUM — `.github/workflows/ci.yml:495`, docs):** CI run `52898187012` failed on Windows (`refused=6` on `clot_desktop.tests.*` due to Blood `0.0.25` rejecting `__asm__` in `ui.desktop/win/desktop_win.c`). **Fix:** Scope Windows CI `blood test` explicitly to `clot` core (keeping strict symlink allowlist and explicitly noting `clot_desktop` is `BLOCKED` on Windows under Blood `0.0.25`), and update Windows GUI status in `README.md`/`docs/HANDOFF.md`/`docs/BLOOD-RESEARCH.md` from `NOT TESTED` to `BUILD BLOCKED`.
4. **`QA-084` (LOW — `desktop/src/state.blood:814-826`, `desktop/src/worker.blood:499-504`):** `capture_preview_snapshots_mode` silently drops non-`NotFound` stat errors (`ENOTDIR`/`Denied`), and `PreviewMove` to an absent file inside a symlinked parent dir misses parent retargeting. **Fix:** Fail/record non-`NotFound` stat errors and optionally snapshot parent dir identity for absent move destinations.
5. **`QA-086` (LOW — `src/ops.blood:392-400`):** `validate_non_empty_opt` checks `v.is_empty()` instead of `v.trim_view().is_empty()`, letting direct `clot.ops` callers with `--config "   "` create literal `"   "` and `".   .lock"` in CWD. **Fix:** Check `v.trim_view().is_empty()` in `validate_non_empty_opt` / `validate_non_empty_paths`.
6. **Minor Non-Blocking Polish:** Assert `findings.len() == 0` in `desktop_tests.blood:538` instead of `let _ = ui.lint_layout(...)`; verify `sh_pw_*`/`mv_pw_*` rects in builder's `QA-077` test; clamp `s.model_scroll_y` in `apply_worker_outcome` when `o.index` shrinks; clear stale `s.rollbacks` or mark them stale when `ListRollback` fails; note `--config --version` & `--config=PATH` edge cases.

- **Independent QA Overlay:** `qa/sec33_desktop_probes_tests.blood` (`agent/qa`).
- **Cross-Platform Manual Check:** **`WAIT`** — resolve `QA-082`, `QA-083`, `QA-085` (plus `QA-084`/`QA-086`) first, then run Round 2 QA and macOS/Linux-desktop manual checks.

---

### 0.0a Prior Verdict (Superseded by Section 0 Above): `v0.4.0` (`feature/desktop-gui` @ `9e302e9`) — **`FAIL`**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Verdict (`9e302e9`, see `docs/QA-REPORT.md` Section 32):** **`FAIL`** — standalone `clot` CLI (`2,726,304` B, `libc.so.6` only) and workspace unit/VM/`phase0` gates all **passed** (`82/82`, `3/3`, `19/19`, `blood lint clot_desktop`: `0` findings), **but `clot-desktop` failed launch (infinite spin-loop) and code audit found `QA-069` (CRITICAL) through `QA-081`.**
- **Per-Platform Matrix:**
  - **Linux `x86_64` (this VM, `clang 18.1.3`, missing `wgpu-native`/Wayland/xkbcommon/HarfBuzz):** **`BUILD PASS`** (`3,344,840` B), **`LAUNCH FAIL` (`QA-070`)**, **`INTERACTIVE BLOCKED`**.
  - **Linux `x86_64`/`arm64` (with `clang-19` + `/usr/local` `wgpu-native` v29):** `NOT TESTED`.
  - **macOS `arm64` (Xcode CLT `16.3+`):** `NOT TESTED`.
  - **Windows `x86_64` (Experimental Blood UI):** `NOT TESTED`.
  - **macOS `x86_64`:** `NOT TESTED` (no `macos-x86_64` Blood `0.0.25` tarball).

### Prioritized Builder Fix Checklist (`QA-069`–`QA-081`)

1. **`QA-069` (CRITICAL — `desktop/src/state.blood:476-482`, `desktop/src/worker.blood:80-105`):** Clear `s.move_preview` inside `SelectModel` when changing `s.move_src_input`, and execute `sp.options`/`mp.options` directly for `ApplyShare`/`ApplyMove` instead of rebuilding from live UI inputs. Add regression test (preview `A -> dst`, select `B`, Apply must refuse/clear).
2. **`QA-070` (HIGH — `desktop/src/main.blood:239-339`):** Exit cleanly with `rc=2` on the first `runner.open_error_count() > 0` instead of spinning infinitely printing `ui linux: built without Wayland/XCB/xkbcommon headers; native window host unavailable` (`48,677` truncated lines in `5s`).
3. **`QA-071` (HIGH — `desktop/src/worker.blood:167-176`, `desktop/src/state.blood:693-731`):** Fingerprint `m.dest_path` (including absent-file state) in `PreviewMove` so a destination created or modified between Preview and Apply invalidates the preview.
4. **`QA-072` (HIGH — `desktop/src/state.blood:476-482`, `desktop/src/main.blood:304`):** Check `is_busy(s)` inside `SelectModel` and avoid blocking the UI thread with synchronous `join_active_tasks` while a scan/hash/move is running.
5. **`QA-073` (MEDIUM — `desktop/src/main.blood:265-274`):** Do **not** auto-quit inside `.PollWorker` when `s.job_status is .Failed`; clear `close_blocked_msg` so error details and rollback recovery instructions stay visible.
6. **`QA-074` (MEDIUM — `desktop/src/main.blood:117-146`):** Replace `handle_save_settings` read-modify-write on stale `s.config.custom_dirs` with a locked reload-merge-save helper in `src/ops.blood` (also validate non-empty global config override).
7. **`QA-075` (MEDIUM — `desktop/src/views.blood:204`):** Add `Msg.SetInspectTarget(str)` so typing into `inspect_path` does not dispatch `.InspectPath` on every keystroke.
8. **`QA-076` (MEDIUM — `desktop/src/main.blood:287-292`, `desktop/src/worker.blood:185-200`):** Poll cancel cooperatively inside long `Scan`/`Duplicates`/`Verify` loops, or honestly label Cancel as pending the next safe boundary.
9. **`QA-077` (MEDIUM — `desktop/src/views.blood:422-429, 450-456`):** Render `sp.plan.warnings` and `mp.plan.warnings` lines in the dry-run preview cards, not just the warning count.
10. **`QA-078` (LOW — `desktop/src/worker.blood:235-246, 269-276, 313-316, 380-381, 456-457`):** Surface errors from `run_doctor`, `run_storage`, and `list_rollback_txs` instead of swallowing them (`if ... is .Ok(...)`).
11. **`QA-079` (LOW — `desktop/src/main.blood:7-24`, `desktop/src/state.blood:679-686`, `desktop/src/views.blood:39`):** Handle `--help`/`--version`/empty/dangling/unknown args in `parse_desktop_args`, make `QuitRequested` cancel/wait on active read-only jobs like `CloseRequested`, and align header version badge (`v0.3.2` vs `desktop/package.blood` `0.4.0`).
12. **`QA-080` (LOW — `desktop/src/views.blood:6, 91-96, 163-189`):** Replace the 250-row `v.scroll` cap with virtualized `ui.VList` (`v.list`) and use OS clipboard where supported (`macOS`/`Windows`).
13. **`QA-081` (LOW — `README.md`, `docs/REQUIREMENTS.md`, `docs/DECISIONS.md`, `.github/workflows/ci.yml`):** Document `blood pkg fetch` before build/check/test in `README.md`; align `REQUIREMENTS.md` R5 / `ADR-011` filenames and claims (`package.lock`, `desktop/src/{state,main}.blood`, `Shared<Mutex<WorkerSlot>>`, `ui.lint_layout`); add `feature/desktop-gui` / `clot_desktop` CI coverage.

- **Also verified:** `agent/dev` @ `e69bea5` CI run `52790955249` **`success`** (`2m6s`), `v0.3.2` CI run `52790512101` **`success`** (`1m57s`, matches `README.md` benchmark table totals). Open Issue `#4` (local benchmarks TODO) remains non-blocking.
- **Cross-Platform Manual Check:** **`WAIT`** — fix `QA-069`–`QA-081` first before asking the user for macOS/Windows/Linux-desktop interactive testing.

---

### 0.0 Prior Baseline (Superseded by Section 0 Above): `v0.4.0` GUI Baseline (`NO CANDIDATE AVAILABLE`)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` (and upstream `v0.0.28`) are pre-alpha software; `std.hash.Blake3` / `std.crypto.Sha256` remain unaudited stdlib implementations used strictly for content identification and integrity verification, not production cryptographic guarantees.

- **Status (`docs/QA-REPORT.md` Section 31):** **`NO CANDIDATE AVAILABLE`** — no `feature/desktop-gui` branch, PR, or Blood UI prototype/checkpoint exists yet. QA is **not** polling; ending cleanly per Section 12 until a fixed SHA is pushed.
- **Verified Baseline:**
  - `origin/agent/dev` @ **`e69bea5533fa5dc7e3240780894a0f38e5882f11`** (`docs(adr): draft ADR-010 for Issue #3 and record released v0.3.2`; CI run `52790955249` queued/in progress at check time, not polled).
  - **`v0.3.2`** (`60a53fd4` -> **`f33d291`**) is released (`Clot v0.3.2`, Latest; CI run `52790512101` **`success`**, `1m57s`); `v0.3.1` (`b27d13b`) and `v0.3.0` (`a238f7c`) remain immutable; **`v0.4.0` tag is available**.
  - **Builder priority note:** `e69bea5` just drafted `ADR-010` for Issue `#3` (`df`/PowerShell replacement). Under the new directive, **keep `ADR-010` in the backlog** (do not delete) and reprioritize **"Native Desktop GUI — Blood UI"** (`v0.4.0`) as the active milestone on `feature/desktop-gui`.
- **Upstream `anomalyco/blood` `pkg/ui` Snapshot:**
  - Present in pinned **`v0.0.25`**, latest release **`v0.0.28`** (`2026-12-30T09:29:24Z`), and HEAD **`3739253`**.
  - Required manifest entry: `Dep { name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }` + companions `abi`, `color`, `gpu`, `motion`, `ui.authority`, `ui.doc`, `ui.handoff`, `ui.render_plan`, `ui.tokens`.
  - **Platform prereqs (`v0.0.25` `pkg/ui/README.md`):** macOS (Xcode CLT `16.3+`), Linux (**Clang `19+`**, Vulkan driver, `wgpu-native` v29, Wayland, XCB, xkbcommon, FreeType, HarfBuzz, Fontconfig; `ui.run` returns `2` without renderer), Windows (**Experimental**, Win32/D3D12/DirectWrite/DirectComposition/IMM32/UIA).
  - **QA Linux VM gap (upfront):** `DISPLAY=:99`, `Xvfb`, `xdotool`, `xcb`, `freetype2`, `fontconfig` present; **missing** `wayland-client`, `xkbcommon`, `harfbuzz`, `dbus-1`, `wgpu-native`, and `clang` is `18.1.3` (< `19`).
- **Expected First Checkpoint from Builder (`feature/desktop-gui`):**
  1. Reprioritized docs (`AGENTS.md` + scoped Blood UI FFI/callback ADR exception; roadmap/requirements/architecture/decisions/progress/handoff synced; deferred items preserved).
  2. Exact pinned Blood compiler & `pkg/ui` revision (no floating `HEAD`).
  3. Phase A prototype (`clot-desktop` separate from standalone `clot` CLI) + `docs/BLOOD-RESEARCH.md` notes + exact SHA & test evidence.
- **Cross-Platform Matrix (all `NOT TESTED` awaiting candidate):** Linux `x86_64`, Linux `arm64`, macOS `arm64`, Windows `x86_64`, macOS `x86_64` — `BUILD` / `LAUNCH` / `INTERACTIVE TEST` recorded separately (never inferred from headless renders or cross-compilation).

---

### 0.1 Prior Verdict (Superseded as Active Focus by Section 0 Above): Post-`v0.3.1` Hygiene & `0.3.2` Alignment (`agent/dev` @ `f33d291`)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Verdict (`f33d291`, see `docs/QA-REPORT.md` Section 30):** **`PASS`** — all 4 requested polish items verified clean, zero new bugs:
  - **Version metadata aligned to `0.3.2`:** `package.blood:3`, `src/model.blood:4` (`CLOT_VERSION`), `src/cli.blood:8` (`@cli.Command`), and `tests/cli_e2e_tests.blood:193`; zero stale `0.3.0`/`0.3.1` version literals left in `package.blood`/`src/`/`tests/`; `./target/clot --version` prints **`0.3.2`**.
  - **`actions/checkout@v7` CI upgrade:** `.github/workflows/ci.yml:48,147` cleared all Node.js 20 deprecation annotations (verified `actions/checkout` `v7.0.1`).
  - **`QA-048` formally resolved (accepted/ignored):** `src/formats.blood:821-823` matches parser code (`!root.at_end()` at `785-792` still strictly rejects trailing JSON header bytes); documented in `docs/DECISIONS.md` (`ADR-009`), `docs/ROADMAP.md`, and `README.md`.
  - **Docs & disclaimer sync:** `README.md:11` accurately distinguishes zero FFI from `df -Pk --` / PowerShell `[System.IO.DriveInfo]` subprocesses (`ADR-001` / [Issue #3](https://github.com/LegioN2004/Clot/issues/3)); `docs/ROADMAP.md` and `docs/HANDOFF.md` reflect shipped `v0.3.1` (`b27d13b`, Section 29 **`PASS`**).
- **Verified Gates:** Local Linux `x86_64` (`check` ok, `lint` `0` err/warn & `7` pre-existing advice, `77/77`, VM `3/3`, release build + `--version` -> `0.3.2`) + 4-platform CI ([run `52785099378`](https://github.com/LegioN2004/Clot/actions/runs/52785099378), `2m16s`: `ubuntu-24.04` `43s`, `ubuntu-24.04-arm` `39s`, `macos-15` `1m19s`, `windows-latest` `2m11s` — zero Node.js 20 warnings).
- **Finding Status:** `QA-001`–`QA-047`, `QA-049`–`QA-068` **verified fixed**; `QA-048` **formally resolved (accepted/ignored per `ADR-009`)**.
- **Unchanged Deferrals:** [Issue #3](https://github.com/LegioN2004/Clot/issues/3) (native disk-space API / scoped FFI), `ADR-009` downloads/inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Cross-Platform Manual Check Status:** **`SKIP`** — ready to tag **`v0.3.2`** anytime (optional) or hold as the clean base for **`v0.4.0`**.

---

### 0.2 Prior Verdict (Superseded by Section 0 Above): `Clot` `v0.3.1` (`b27d13b`) Final Sign-Off

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Verdict (`v0.3.1` / `b27d13b`, see `docs/QA-REPORT.md` Section 29):** **`PASS`** — **zero new bugs**, all `QA-001`–`QA-047` and `QA-049`–`QA-068` closed.
  - **Independently checked via `git` / `gh`:** Annotated tag `v0.3.1` (`62fc3bd0`) -> `b27d13b` (`v0.3.0` immutable at `a238f7c`); `4cefe41..b27d13b` is CI-only (`.github/workflows/ci.yml` `+68/-12` adding live NTFS smoke probes for `QA-062`–`QA-066`); GitHub Release `Clot v0.3.1` (`Latest`) published.
  - **CI Run [`52737074727`](https://github.com/LegioN2004/Clot/actions/runs/52737074727) (`agent/dev`, `1m56s`) & Run [`52737574032`](https://github.com/LegioN2004/Clot/actions/runs/52737574032) (`v0.3.1` tag, `2m12s`):** **All 4 platforms `success`:** `ubuntu-24.04` (`57s`/`55s`), `ubuntu-24.04-arm` (`53s`/`55s`), `macos-15` APFS (`1m38s`/`1m1s`), `windows-latest` NTFS (`1m51s`/`2m8s`, strict symlink allowlist + live `QA-062`–`QA-066` probes).
  - **External user-supplied native Windows `x86_64-pc-windows-msvc` (NTFS) run at `b27d13b`:** **`101 PASS, 0 FAIL, 2 BLOCKED`** (Developer Mode off); `load`/`check`/`lint` `0` err/warn (`7` advice), VM `3/3`, release `clot.exe` `2,748,928` B (`--version` -> `0.3.0`), `blood test` `51/77` (`26` symlink-only `IoError`), `phase0` `17/19` (`T6/T7` & `T9`), `blood bench` `6/6` (RSS `3.9–9.6 MiB`). Verified `QA-062` real non-creation (`created=[]`), `QA-063` `USERPROFILE`/`APPDATA`/`LOCALAPPDATA`, `QA-064` 8-variant dedup, `QA-065` empty `-i ""`/`-c ""`, `QA-066` 19 shard rejections, `QA-068` help warning, plus Round 3 8.3 short path (`OLLAMA~1\blobs\short83.gguf` refused `rc=1`), spaces in paths, and Unicode/CJK paths.
- **Minor Non-Blocking Release-Hygiene Notes (for Next Release `v0.3.2` / `v0.4.0`):**
  - `package.blood` (`version: "0.3.0"`) and `CLOT_VERSION` (`src/model.blood:4`, `"0.3.0"`) intentionally stayed at `0.3.0` on tag `v0.3.1` (do **not** rewrite tag `v0.3.1`; bump both to match the next release tag).
  - GitHub Actions emits a non-blocking Node.js 20 deprecation annotation for `actions/checkout@v4` (forced onto Node.js 24).
- **Unchanged Deferrals:** `QA-048` (Safetensors binary trailing bytes, Low/Info), `ADR-009` downloads/inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3) (native disk-space API / scoped FFI), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Cross-Platform Manual Check Status:** No further manual hardware runs needed for `v0.3.1`; defer next manual matrix until `v0.4.0` / Issue #3.

---

### 0.2 Prior Verdict (Superseded by Section 0 Above): `Clot` `QA-062`–`QA-068` Re-QA (`agent/dev` @ `4cefe41` / `25f9119`)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Verdict (`4cefe41`, see `docs/QA-REPORT.md` Section 28):** **`PASS`** across independent Linux `x86_64` QA (`77/77`, VM `3/3`, `phase0` `19/19`, **`35/35`** live adversarial CLI probes) and 4-platform zero-bill CI ([run `52731952693`](https://github.com/LegioN2004/Clot/actions/runs/52731952693)):
  - **Linux `x86_64` (`ubuntu-24.04`, `59s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **Linux `arm64` (`ubuntu-24.04-arm`, `56s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **macOS `arm64` (`macos-15` APFS, `1m19s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **Windows `x86_64` (`windows-latest` NTFS, `1m51s`):** **`PASS`** (VM `3/3`, `QA-050`, `DriveInfo` `235742322688` B, smoke battery, strict allowlist `51/77` `26` symlink `ENOSYS` & `17/19` `2` symlink `ENOSYS`)
- **All `QA-062`–`QA-068` Verified Closed:**
  - `QA-062` (CRITICAL — `9/9` trailing dot/space probes refused `rc=1`), `QA-063` (HIGH — `USERPROFILE`/`APPDATA`/`LOCALAPPDATA` + `USERPROFILE\.ollama\models` guardrail), `QA-064` (MEDIUM — `7/7` Windows `add-dir` variants deduped; POSIX case preserved), `QA-065` (MEDIUM — `8/8` empty `-i ""`/`-c ""` refused `rc=1`), `QA-066` (LOW — `9/9` trailing dot/space & reserved device shards refused `rc=1`), `QA-067` (LOW — `[info:unreferenced_ollama_blob]`), `QA-068` (LOW/UX — `storage --help` root warning).
- **Optional Before Tagging `v0.3.1`:** Add explicit `blobs.\tdot.gguf`, `USERPROFILE`-only, and `CON.safetensors` assertions to the Windows job in `.github/workflows/ci.yml` (or run a 10-second spot check on local Windows NTFS). No Mac or Linux `arm64` manual re-run needed.
- **Unchanged Deferrals:** `QA-048` (binary trailing bytes, Low/Info), `ADR-009` downloads/inference benchmarks, `QA-024` CoW extent accounting (`logical_upper_bound`), [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3) (native disk-space API / scoped FFI), Win32 symlink `ENOSYS` / Dev Mode, and native Intel `x86_64-apple-darwin` `blood test`.
- **Builder Next Action:** On explicit user approval, bump version to **`0.3.1`** (`package.blood`, `CLOT_VERSION`, `README.md`), optionally add the 3 Windows CI smoke probes above, wait for green CI, and tag/release **`v0.3.1`** (leaving `v0.3.0` immutable at `a238f7c`).

---

### 0.3 Prior Verdict (Superseded by Section 0 Above): Post-Rename `Clot` (`eb31dc7`) Cross-Platform Adversarial QA

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Platform Decisions (`eb31dc7`, see `docs/QA-REPORT.md` Section 27 — external macOS/Linux `arm64`/Rosetta 2/Windows NTFS runs + independent Linux `x86_64` audit & CLI repro):**
  - **`aarch64-apple-darwin` (APFS, dual DMGs):** **`PASS`** (`77/77`, `3/3` VM, `19/19` `phase0`, 3-way parity `15/15`, CS-APFS `blobs/`/`Blobs/` refused, rename/XDG clean).
  - **`aarch64-unknown-linux-gnu` (OrbStack Ubuntu `24.04.5`):** **`PASS`** (`77/77`, `3/3` VM, `19/19` `phase0`, 3-way parity `15/15`, `EXDEV` `move --force` pass).
  - **`x86_64-apple-darwin` (Rosetta 2):** **`PASS (Rosetta 2)`** (3-way parity `15/15`; native Intel `blood test` `NOT TESTED`).
  - **`x86_64-pc-windows-msvc` (NTFS):** **Prior `QA-049`–`QA-058` fixes confirmed**, **BUT `FAIL` on expanded NTFS probes** due to **`QA-062` (CRITICAL)** (`51/77` `26` symlink, `3/3` VM, `17/19` `phase0` `2` symlink).
  - *(Note: `v0.3.0` @ `a238f7c` shares these same bugs since `10b4991`/`eb31dc7` only renamed `ModelVault` → `Clot` and updated docs.)*

### Required `v0.3.1` Builder Fixes (Priority Order)

1. **`QA-062` (CRITICAL — Windows NTFS Patch Blocker — `src/migrate.blood:134-186, 232-247`):**
   - **NTFS trailing-dot / trailing-space directory guardrail bypass:** `blobs.\tdot.gguf` and `Manifests.\tdot` returned **`rc=0`** (created `ollama_root\blobs\tdot.gguf` on Windows NTFS; also repro'd `rc=0` on Linux CLI); `blobs \tspace.gguf` reached the OS (`NotFound`).
   - **Fix:** In `with_leading_slash`, strip trailing `.` and `' '` bytes from each non-`.`/non-`..` path segment before matching `blobs/`, `manifests/`, `manifests-`, `metadata/`, `snapshots/`, `.locks/`. Add regression tests for `blobs.\`, `blobs \`, `Manifests.\`, `metadata.\`, `Snapshots.\`, `.locks.\` in both `move` and `share` (and CI Windows smoke battery).
2. **`QA-063` (HIGH — Windows — `src/index.blood:39, 60`, `src/discover.blood:486`, `src/migrate.blood:226`):**
   - Stock Windows shells without `HOME` resolve config/index to relative `.config/clot/config.json` / `.local/state/clot/index.json` and skip default Ollama root discovery/protection.
   - **Fix:** Add a shared home-dir helper falling back `HOME` → `USERPROFILE` (and consider `APPDATA`/`LOCALAPPDATA` for Windows config/state).
3. **`QA-064` (MEDIUM — Windows — `src/ops.blood:2725-2740`):**
   - `config add-dir` dedup (`canonical_dir_cmp`) misses `\\?\` prefix and non-drive ASCII case (`C:\dedup_dir`, `\\?\C:\dedup_dir`, and `C:\DEDUP_DIR` store 3 entries).
   - **Fix:** Call `clot.model.strip_win_extended_prefix` inside `canonical_dir_cmp` and fold ASCII case for Windows drive paths.
4. **`QA-065` (MEDIUM — Cross-Platform — `src/ops.blood:2351-2357`; also `src/migrate.blood:812, 1664, 2597`):**
   - `clot -i "" doctor` returns **`rc=0`** instead of rejecting empty `--index` (and `run_share`/`run_rollback`/`run_move` also skip `validate_non_empty_global`).
   - **Fix:** Reject empty `--config ""`/`--index ""` consistently across `doctor`, `share`, `rollback`, and `move`.
5. **`QA-066` (LOW — Windows — `src/formats.blood:1565-1576`):**
   - `is_safe_shard_rel_name` accepts `model.safetensors.` and `CON.safetensors` (`rc=0`).
   - **Fix:** Reject trailing `.`/`' '` and case-insensitive Win32 reserved device stems (`CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`).
6. **`QA-067` (LOW — Cross-Platform — `src/ops.blood:1096`):**
   - `format_scan_human` hardcodes `[warn:${d.code}]` for `DiagnosticSeverity.Info` (`unreferenced_ollama_blob`). Match `d.severity` (`info` / `warn` / `error`).
7. **`QA-068` (LOW / UX — `src/ops.blood:1892-1908`):**
   - `clot storage --path C:\` walks the entire drive root (`>30s`). Clarify `--path` help text and/or add root-walk warning/guard.
8. **Optional / Unchanged Deferrals:** `QA-048` (binary trailing bytes, still `rc=0`), `README.md:5` wording (`"or external runtime dependencies"`), [Issue #3](https://github.com/LegioN2004/ModelVault/issues/3) (native disk-space API / scoped FFI), `ADR-009` downloads/inference benches, `QA-024` CoW extent accounting, Win32 symlink `ENOSYS` / Dev Mode, Intel macOS native `blood test`.

- **Builder Next Action:** Fix `QA-062`–`QA-067` (plus optional `QA-068` / `README.md:5`) on `agent/dev`, add regression tests + Windows CI smoke probes for `blobs.\` / `USERPROFILE`, bump/prepare `v0.3.1`, and return for re-QA.

---

### 0.0 Prior Verdict (Superseded for `v0.3.1` by Section 0 Above): Final `v0.3.0` Release Sign-Off (`agent/dev` @ `a238f7c`) — **`PASS`**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Zero Source Drift:** `fe36b1e..a238f7c` modifies only `.github/workflows/ci.yml`, `README.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` (zero `src/`, `phase0/`, or `tests/` changes since `afa89c2`).
- **All 3 Pre-Tag Items Verified Closed:**
  - **`QA-059` (Option A):** `ADR-001` (`docs/DECISIONS.md`), `README.md:3`, `docs/ROADMAP.md:3`, and `docs/HANDOFF.md` document *"zero FFI; OS subprocesses used only for disk-space queries (`df -Pk --` on Unix, PowerShell `[System.IO.DriveInfo]` on Windows)"* and link **[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)**.
  - **`QA-060` (Strict Allowlist CI):** `continue-on-error: true` removed; `Assert-SymlinkOnlyFailures` enforces valid summary, `executed == picked`, `skipped == 0`, `refused == 0`, exact `std.sys.IoError (tag 1)` signature, and exact `26` root / `2` `phase0` allowlist.
  - **`QA-061` (Docs Reconciled):** Consistent status (`QA-001`–`QA-047`, `QA-049`–`QA-061` closed; `QA-048` open/deferred Low/Info), historical `QA-023` archived as `PASS`, `README.md:267` fixed, Win32 symlink limit labeled accurately. *(Tiny non-blocking note: `README.md:5` still mentions `"or external runtime dependencies"`.)*
- **4-Platform CI Green ([run `52699703921`](https://github.com/LegioN2004/ModelVault/actions/runs/52699703921) @ `a238f7c`, `1m59s`, \$0.00):**
  - **Linux `x86_64` (`ubuntu-24.04`, `52s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **Linux `arm64` (`ubuntu-24.04-arm`, `52s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **macOS `arm64` (`macos-15` APFS, `1m30s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, `0.3.0`)
  - **Windows `x86_64` (`windows-latest` NTFS, `1m55s`):** **`PASS`** (VM `3/3`, `QA-050`, `DriveInfo`, guardrail CLI smoke, strict allowlist `51/77` `26` symlink `ENOSYS` & `17/19` `2` symlink `ENOSYS`)
- **Open / Deferred (Non-Blocking):** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), `QA-024` CoW extent accounting (`logical_upper_bound`), native disk-space API / scoped FFI (**[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)**), Windows symlink tests (Blood `0.0.25` `ENOSYS` + Dev Mode), and native Intel `x86_64-apple-darwin` `blood test`.
- **Builder Next Action:** **Approved to tag/publish `v0.3.0` at `a238f7c3e486810a587d205b4ac854cb1fb6c0f2`** once the user gives explicit approval.

---

### 0.0 Prior Verdict (Superseded by Section 0 Above): Pre-Release Reconciliation (`agent/dev` @ `fe36b1e`) — **`CONDITIONAL PASS`**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Test Status (Valid, Unchanged):** All 4 platforms pass runnable checks (`run 52696770825` @ `63b264d` & `run 52697448295` @ `fe36b1e`): Linux `x86_64` (`77/77`, `19/19`), Linux `arm64` (`77/77`, `19/19`), macOS `arm64` APFS (`77/77`, `19/19`), Windows `x86_64` NTFS (`QA-050`, VM `3/3`, guardrail CLI smoke; `51/77` unit & `17/19` `phase0` with `26` + `2` Win32 symlink `ENOSYS` / Dev Mode failures).
- **Accurate Finding Status:** **`QA-001`–`QA-047` and `QA-049`–`QA-058` closed.** **`QA-048` remains open/deferred (Low/Info — trailing binary bytes).** **`QA-059`–`QA-061` open (pre-tag reconciliation).**
- **3 Pre-Tag Items to Resolve Before Publishing `v0.3.0`:**
  1. **`QA-059` (Policy / Medium — Option A APPROVED — `docs/DECISIONS.md:20, 28`):** User approved **Option A** for `v0.3.0` — update `ADR-001` (or add a short ADR) to explicitly accept `df -Pk --` (Unix) **and** `powershell.exe`/`pwsh` (`[System.IO.DriveInfo]`, Windows) as the disk-space exception, state *"zero FFI; OS subprocesses used only for disk-space queries"* across docs, and link **[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)** for future `v0.4.0+` native `std` API / scoped FFI (`statvfs` / `GetDiskFreeSpaceExW`).
  2. **`QA-060` (CI / Medium — `.github/workflows/ci.yml:317-329`):** Replace bare `continue-on-error: true` on the full Windows `blood test` / `phase0` step with an explicit PowerShell allowlist check asserting **every** failure is in the documented Win32 symlink `ENOSYS` list (`26` root + `2` `phase0`) and failing CI immediately on any unexpected failure.
  3. **`QA-061` (Docs / Low–Medium — `README.md:10, 267`, `docs/HANDOFF.md:4, 21`, `docs/ROADMAP.md:10, 14, 38, 120-122`):** Reconcile `"QA-001–QA-058 closed"` vs deferred `QA-048`; remove/archive obsolete `v0.1.x` *"pending `QA-023` macOS Sequoia + real Ollama `0.40.17`"* gate text in `docs/ROADMAP.md:14, 120-122`; update `"deferred share/move design"` in `README.md:267`; label Windows symlink `ENOSYS` / Dev Mode accurately at `docs/ROADMAP.md:38`.
- **Unchanged Deferrals:** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), native APFS/`FIEMAP` CoW extent accounting (`logical_upper_bound`), native disk-space API / scoped FFI (**[Issue #3](https://github.com/LegioN2004/ModelVault/issues/3)**), Windows symlink tests (Blood `0.0.25` `ENOSYS` + Dev Mode), and native Intel `x86_64-apple-darwin` `blood test`.
- **Builder Next Action:** Resolve `QA-059` (record Option A + link Issue #3), `QA-060` (strict Windows allowlist in `.github/workflows/ci.yml`), and `QA-061` (doc reconciliation) on `agent/dev`, wait for green CI, then return for final `v0.3.0` tag approval.

---

### 0.0 Prior Verdict (Superseded by Section 0 Above): Final `v0.3.0` Release Sign-Off (`agent/dev` @ `fe36b1e` / CI `52696770825`)

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Zero Source Drift:** `afa89c2..fe36b1e` touches only `.github/workflows/ci.yml`, `README.md`, `docs/ROADMAP.md`, and `docs/HANDOFF.md` (zero `src/`, `phase0/`, or `tests/` changes).
- **4-Platform Zero-Bill CI Matrix ([run `52696770825`](https://github.com/LegioN2004/ModelVault/actions/runs/52696770825) @ `63b264d`):**
  - **Linux `x86_64` (`ubuntu-24.04`, `43s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke)
  - **Linux `arm64` (`ubuntu-24.04-arm`, `39s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke)
  - **macOS `arm64` (`macos-15` APFS, `1m33s`):** **`PASS`** (`77/77`, VM `3/3`, `phase0` `19/19`, release `0.3.0`, smoke)
  - **Windows `x86_64` (`windows-latest` NTFS, `2m16s`):** **`PASS`** (`load`/`check`/`lint`, VM `3/3`, `QA-050`, release `0.3.0`, `DriveInfo` `157511204864` B free, guardrail CLI smoke; informational `51/77` & `17/19` — symlink-only `ENOSYS` / Dev Mode off)
- **All Findings Closed *(corrected in Section 0 — `QA-048` remained open/deferred)*:** `QA-001`–`QA-047`, `QA-049`–`QA-058`, `REG-1`/`REG-2`, `OBS-1`–`OBS-3`, `PERF-1`, Section 18.4, and Section 21.5 #1–#4.
- **Unchanged Deferrals:** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), native APFS/`FIEMAP` CoW extent accounting (`logical_upper_bound`), Windows symlink tests (Blood `0.0.25` `ENOSYS` + Dev Mode), and native Intel `x86_64-apple-darwin` `blood test`.
- **Builder Next Action:** **Superseded by Section 0 above** (hold tagging until `QA-059`–`QA-061` are resolved).

---

### 0.0 Prior Verdict: Final Cross-Platform Sign-Off (`agent/dev` @ `afa89c2`) — **Linux `x86_64` & Windows `x86_64` `PASS` | Windows Release Hold LIFTED**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is early pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Platform Verdict Matrix (`afa89c2`, see `docs/QA-REPORT.md` §22–§23):**
  - **`x86_64-unknown-linux-gnu` (`overlay` `/tmp`, §22 independent QA):** **`PASS`** (`load`/`check`/`lint` pass, **`77/77`** unit, **`3/3`** VM, **`19/19`** `phase0`, release **`2,722,208` B / `0.3.0`**, **`40/40`** live CLI probes).
  - **`x86_64-pc-windows-msvc` (NTFS, §23 external native — Release Hold LIFTED):** **`PASS`** *(with documented Windows symlink `BLOCKED` limit: Developer Mode off / Blood `0.0.25` `ENOSYS`)* — `load`/`check`/`lint` pass, **`3/3`** VM, release **`2,732,544` B / `0.3.0`**, **`51/77`** unit (`0` non-symlink failures; `26` symlink `IoError`), **`17/19`** `phase0` (`T5` closed; `T6/T7` & `T9` symlinks), **`88 PASS / 0 FAIL / 2 BLOCKED`** §4 NTFS battery, **`blood bench` `PASS`**.
  - **`aarch64-apple-darwin` (APFS) / `aarch64-unknown-linux-gnu` / `x86_64-apple-darwin`:** Prior **`PASS`** at `563efee` (§19–§20); `NOT TESTED` at `afa89c2`.
- **Closed Findings:** **`QA-001`–`QA-058`**, **`REG-1`/`REG-2`**, **`OBS-1`–`OBS-3`**, **`PERF-1`**, **`§18.4`**, and **`§21.5 #1–#4`** are all closed.
- **Deferred / Non-Blocking:** `QA-048` (binary trailing bytes, Low/Info), HTTP/TLS downloads & inference benchmarking (`ADR-009`), native APFS/`FIEMAP` CoW extent accounting (`logical_upper_bound`), and native Intel `x86_64-apple-darwin` `blood test` (no Blood `0.0.25` tarball).
- **Builder Next Actions:**
  1. Cherry-pick the free public-repo GitHub Actions CI workflow from `agent/qa`:
     ```sh
     git fetch origin agent/qa && git cherry-pick 8a17610a1edc2e423aa72eef2bd42514c57381e5 && git push origin agent/dev
     ```
     That automatically covers **Linux `x86_64` + Linux `arm64` + macOS `arm64` + Windows `x86_64`** at `afa89c2+` for **\$0.00** (guarded by `if: github.event.repository.private == false`).
  2. Ready to tag/finalize **`v0.3.0`** once CI goes green on `macos-15` and `ubuntu-24.04-arm` (or after one optional quick batched local Mac/real-Ollama read-only smoke check).

---

### 0.0 Prior Verdict: Linux Re-QA of `QA-057`, `QA-058` & §21.5 (`agent/dev` @ `afa89c2` / `7cb68f9`) — **`PASS` on Linux `x86_64` | Windows Native Re-Test `GO`**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Platform Decisions (`afa89c2`, see `docs/QA-REPORT.md` §22 — independent Linux `x86_64` verification in detached `/tmp/mv-qa-afa89c2`, `blood 0.0.25`):**
  - **`x86_64-unknown-linux-gnu` (`overlay` `/tmp`):** **`PASS`** — `blood load`/`check`/`lint` (`0` err/warn, `7` pre-existing `src/` advice), **`blood test` `77/77`**, VM **`3/3`**, `phase0` **`19/19`**, release **`2,722,208` B / `0.3.0`**, **`40/40`** live adversarial CLI probes.
  - **`x86_64-pc-windows-msvc`:** **`GO` for Native Windows Re-Test** *(Release Hold stays active until native Windows confirms `QA-050`, `QA-052`, `QA-056`, and `QA-049`/`QA-057` on real NTFS/PowerShell).*
  - **`aarch64-apple-darwin` (APFS) / `aarch64-unknown-linux-gnu` / `x86_64-apple-darwin`:** `NOT TESTED` at `afa89c2` (prior `PASS` at `563efee` remains in §19–§20; optional quick smoke before tagging).
- **All Linux-Reproducible Findings Closed (`QA-049`, `QA-051`, `QA-053`–`QA-055`, `QA-057`, `QA-058`, `§18.4`, `§21.5 #1–#4`):**
  - **`QA-057` (Medium):** Closed (`strip_win_extended_prefix` blocks `\\?\C:\...`, `//?/C:/...`, `\\?\c:\...`, `\\?\UNC\...` in both `move` and `win_drive_letter`; `phase0` iterates lines).
  - **`QA-058` (Low):** Closed (`bak41_swap` allocated before unlinking `bak41`, `77/77` on `overlay`).
  - **`§21.5 #1–#4`:** Closed (`QA-055` drops stale `malformed_gguf` diagnostic on same-FS & `EXDEV`; `normalize_slashes` applied in `root_in_list` & `refresh_index_paths_inner`; `config add-dir` folds drive-letter case; `QA-051` wording mentions `'/' or '\'`).
  - **`QA-048` (Low/Info):** Still deferred (`trailing.safetensors` 16B binary tail returns `rc=0`).
- **Next Action:** Run native Windows `x86_64` verification against exact SHA **`afa89c25852a0bf20391b661d5bf28804b72f8eb`** (`QA-049`/`QA-057` `\\?\` & backslash guardrails, `QA-050` `DriveInfo` on `C:\` & `D:\` + `phase0 T5`, `QA-051` trailing `\`, `QA-052` open-handle `remove_os` rollback, `QA-053` `add-dir`, `QA-054` `C:`/`:` shards, `QA-056` non-symlink unit tests).

---

### 0.0 Prior Verdict: Linux Re-QA of `QA-049`–`QA-056` (`agent/dev` @ `031eabc` / `5f0adfc`) — **`FAIL` (`QA-057` + `QA-058`) | Windows Release Hold Remains**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Platform Decisions (`031eabc`, see `docs/QA-REPORT.md` §21 — independent Linux `x86_64` verification in detached `/tmp/mv-qa-031eabc`, `blood 0.0.25`):**
  - **`x86_64-unknown-linux-gnu` (`overlay` `/tmp`):** **`FAIL`** (`blood load`/`check`/`lint` pass, VM **`3/3`**, `phase0` **`19/19`**, release **`2,718,112` B / `0.3.0`**, **`blood test` `76/77`** due to `QA-058`, plus live `QA-057` `\\?\` extended-length bypass).
  - **`x86_64-pc-windows-msvc`:** **`FAIL` / Release Hold (unchanged)** — native Windows re-test of `031eabc` (`DriveInfo`, NTFS open-handle `remove_os` rollback, `QA-056` unit tests) is `NOT TESTED` on Linux, and `QA-057` directly hits Windows `\\?\` paths.
  - **`aarch64-apple-darwin`, `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`:** `NOT TESTED` at `031eabc` (prior `PASS` at `563efee` remains below).
- **Verified Fixed on Linux (`031eabc`):** **`QA-051`**, **`QA-053`**, **`QA-054`**, **`QA-055`** (both same-FS & `/tmp -> /dev/shm` `EXDEV`), **§18.4 Info** (symlinked `OLLAMA_MODELS`), and **`QA-049`** for all `24/24` standard backslash/drive-relative/UNC/`..`/case probes (`rc=1`, `refused unsafe operation`). **`QA-052`**, **`QA-050`** (`strings` confirms `$d=[System.IO.DriveInfo]::new('`), **`QA-056`**, and the `overlayfs` `src_parent`/`dst_parent` check are code-audited (`NOT TESTED` natively on Windows). **`QA-048`** (binary trailing bytes) remains open/deferred (`rc=0`).

### Required Builder Fixes (2 Small Items Before Windows Re-Test)

1. **`QA-057` (MEDIUM — Windows Release Blocker — `src/migrate.blood:134-150`, `src/fs.blood:1019-1032`, `phase0/src/fs_ops.blood:231-246`):**
   - `move src.gguf '\\?\C:\custom_ol\manifests-v3\x.gguf' --apply --force` bypassed `cfg.ollama_dir = "C:\\custom_ol"` and returned **`rc=0`** (`src_exists=False, moved_exists=True`); `//?/C:/custom_ol/manifests-v3/y.gguf` bypassed `SafetyRefused` (failing `Denied` at `/?/C:/...`).
   - **Fix:** Strip an optional leading `\\?\` / `//?/` (and `/?/` post-normalize) when followed by `X:/` or `X:\` in `with_leading_slash`, `win_drive_letter`, and `phase0/src/fs_ops.blood:231`. Also iterate lines in `phase0/src/fs_ops.blood:246` (matching `src/fs.blood:1071`). Add regression tests for `\\?\C:\custom_ol\manifests-v3\x.gguf` and `win_drive_letter("\\\\?\\C:\\...")`.
2. **`QA-058` (LOW — Test Bug — `tests/migrate_tests.blood:1330-1336`):**
   - `remove_os(bak41)` followed immediately by `mig_write_file(bak41, payload)` reuses the exact same `st_ino` on Linux `overlayfs` **`10/10` times** (`orig_ino=657276 == new_ino=657276`), causing `blood test` to fail (`76/77`). Distinct-inode CLI swap (`copy` → `unlink` → `rename`) properly fails `rollback` (`rc=1`).
   - **Fix:** Write the replacement file to a sibling temp path *before* removing `bak41`, then `rename_os` it over `bak41`.
3. **Optional Minor Notes (`docs/QA-REPORT.md` §21.5):** Drop stale `malformed_gguf` diagnostic for overwritten destination in `refresh_index_paths_inner` (`src/migrate.blood:738`); use `normalize_slashes` in `root_in_list` (`src/ops.blood:722-740`) & `refresh_index_paths_inner` (`src/migrate.blood:654-675`); fold drive-letter case in `config add-dir` (`src/ops.blood:2733-2743`); update `"ends with '/'"` message at `src/migrate.blood:2430`.

- **Builder Next Action:** Fix `QA-057` and `QA-058` on `agent/dev`, push a new `ready_for_QA` commit SHA for quick Linux re-QA + native Windows `x86_64` verification (required to lift the Windows Release Hold).

---

### 0.0 Prior Verdict: Cross-Platform Update (`agent/dev` @ `563efee`) — **Linux `x86_64`/`arm64` & macOS `arm64` `PASS` | Windows `x86_64` `FAIL` (Release Hold)**

> **Pre-Alpha & Non-Cryptographic Disclaimer:** Blood `0.0.25` is pre-alpha software, and `std.hash.Blake3` / `std.crypto.Sha256` are unaudited stdlib implementations used strictly for content identification and integrity verification — not production cryptographic security guarantees.

- **Platform Decisions (`563efee`, see `docs/QA-REPORT.md` §20 — user-supplied consolidated results + independent source audit at `/tmp/mv-qa-563efee`):**
  - **`x86_64-unknown-linux-gnu` (WSL2, §18):** **`PASS`** (`75/75`, VM `3/3`, `phase0` `19/19`, `29/29` adversarial CLI).
  - **`aarch64-apple-darwin` (macOS Sequoia `15.8.3`, APFS, §19–§20):** **`PASS`** (`75/75`, VM `3/3`, `phase0` `19/19`, now incl. **real APFS `EXDEV` `64 MiB` `.dmg` `move`**).
  - **`aarch64-unknown-linux-gnu` (OrbStack Ubuntu `24.04.5` `aarch64`, §20):** **`PASS`** (`75/75`, VM `3/3`, `phase0` `19/19`, `blood bench` `6/6`, Linux `EXDEV` `/tmp -> /dev/shm`).
  - **`x86_64-apple-darwin` (Cross-Build + Rosetta 2, §20):** **`PASS (Rosetta 2)`** (CLI smoke, `QA-042`, SHA-256 parity; native Intel `blood test` remains `NOT TESTED`).
  - **`x86_64-pc-windows-msvc` (Win `10.0.26300` `26H2`, NTFS `C:\` & `D:\`, `clang 23.1.7`, MSVC `14.44.35207`, §20):** **`FAIL` — Release Hold for Windows** (`46/75` unit, `3/3` VM, `16/19` `phase0`, `blood bench` `6/6`, `2,725,888` B binary).

### Required Builder Fixes (Windows `x86_64` + Cross-Platform Cleanups)

1. **`QA-049` (CRITICAL — `src/migrate.blood:130-289`):** **Guardrail bypass on Windows `\` and drive paths (`21/23` bypassed with `rc=0`).**
   - `with_leading_slash` (`:130-133`), `guardrail_candidates` (`:152-168`), `collect_ollama_root_prefixes` (`:176-204`), `is_ollama_root_internal_str` (`:206-221`), `is_ollama_manifest_or_internal_str` (`:235-244`), `is_ollama_blob_path` (`:255-262`), and `is_hf_*` (`:264-289`) match `/` without normalizing `\` → `/` (and `with_leading_slash` prepends `/` to `C:\...`).
   - **Fix:** Replace `\` with `/` before prefix/substring matching in `with_leading_slash` / `guardrail_candidates` / `collect_ollama_root_prefixes` (handle `C:/...` cleanly without breaking root prefix matching, and also push `Fs.resolve(od)` per §18.4 Info). Add backslash & drive-letter regression tests for both `move` and `share`.
2. **`QA-050` (HIGH — `src/fs.blood:1017-1035`, `phase0/src/fs_ops.blood:226-250`):** **POSIX `df -Pk` returns `available_bytes: 0` on Windows** (Scoop `uutils-coreutils` `df.exe` reports `\Device\HarddiskVolume3` 96 MiB EFI volume for `C:\` and `D:\`).
   - Breaks `storage`, `doctor` (`low free disk space: 0 B available`), cross-drive `C:\ -> D:\` `EXDEV` `move`, `share --prune-backup` (`canonical_copy`) rollback, `M1 StorageInfo`, and `phase0 T5`.
   - **Fix:** Avoid relying on POSIX `df -Pk` on Windows (add a Windows-specific volume-space query path honoring zero-FFI rules / ADR, e.g., PowerShell `[System.IO.DriveInfo]` / CIM fallback or stdlib support if/when available, while keeping `df -Pk` on Unix).
3. **`QA-051` (HIGH — `src/migrate.blood:2306`):** **Trailing backslash missed (`QA-040` Windows gap).**
   - `options.destination.trim().ends_with("/")` omits `ends_with("\\")`, causing `move a.gguf new_dir\ --apply` to fail `I/O error (NotFound)`.
   - **Fix:** Check `ends_with("/") || ends_with("\\")` before normalization.
4. **`QA-052` (MEDIUM — `src/migrate.blood:2271-2275`):** **Same-FS `move` leaves destination hard link behind when `remove_os(source)` fails** (e.g., Windows open read handle without `FILE_SHARE_DELETE`).
   - **Fix:** Clean up `linked_dsts` via `remove_quiet_list(linked_dsts.view_of())` on `remove_os` failure (consider multi-shard rollback symmetry if earlier shards were already unlinked).
5. **`QA-053` (MEDIUM — `src/ops.blood:2733-2743`):** **`config add-dir` fails to deduplicate `C:\dir` vs `C:\dir\`.**
   - **Fix:** Strip/normalize trailing `/` and `\` consistently before comparing/storing in `run_config_add_dir`.
6. **`QA-054` (MEDIUM — `src/formats.blood:1565-1571`):** **`is_safe_shard_rel_name` accepts Windows drive-relative paths (`C:rel.safetensors`) and NTFS ADS (`:`).**
   - **Fix:** Reject `name.contains(":")` alongside `/`, `\`, and `..`.
7. **`QA-055` (LOW — `src/migrate.blood:584-650, 2752`):** **`move --apply --force` onto an already-indexed destination does not refresh that overwritten destination entry in `VaultIndex`** (flagged `modified` by `verify --all` on real macOS APFS `EXDEV` test).
   - **Fix:** Update or drop existing `VaultIndex` entries matching overwritten `dests[i]` during `--force` moves.
8. **`QA-056` (LOW — `tests/cli_e2e_tests.blood:1508`, `tests/formats_tests.blood:455`):** Two non-symlink Windows unit test failures (`QA-032` diagnostic path-separator mismatch `1 != 0`; `FaultFs` `match_prefix: "/cfg/"` mismatch on Windows config path).
   - **Fix:** Normalize separators in diagnostic comparison and `FaultFs` test rule.
9. **Optional Non-Blocking Follow-Ups:**
   - **`QA-048` (Low/Info — `src/formats.blood:707, 785-792`):** Reject binary-payload trailing bytes past tensor `data_offsets` end (`data_offset + max_span_end == file_size`); confirm Windows test fixture tested binary payload vs header JSON.
   - **§18.4 Info (`src/migrate.blood:176-204`):** Push `Fs.resolve(od)` in `collect_ollama_root_prefixes` so symlinked non-`ollama`-named `OLLAMA_MODELS` roots also block `manifests-v3/` and `metadata/`.

- **Platform Limits (NOT ModelVault bugs):** `26` root + `2` `phase0` (`T6/T7`, `T9`) symlink failures and `2` `BLOCKED` smoke checks on Windows are due to Developer Mode being off (`SYMLINK_ALLOWED=False`) and Blood `0.0.25` returning `ENOSYS` for `Fs.symlink` on Windows.
- **Test-Harness Key Notes (NOT bugs):** `MoveResult` emits `"moved"` (`src/model.blood:588`), not `"files"`; split-shard GGUF JSON emits `"missing_shards"`, not `"missing_shard_indices"`.
- **Builder Next Action:** Fix `QA-049`–`QA-056` (plus optional `QA-048` / §18.4 Info) on `agent/dev`, add Windows/backslash regression tests, and mark the new commit SHA `ready_for_QA` for Linux re-QA + external Windows/macOS verification.

---

### 0.0 Prior Verdict: `v0.2.0` + `v0.3.0` Release Sign-Off (`agent/dev` @ `563efee` / `da3b399`) — **`PASS` (Linux `x86_64` & macOS `arm64` APFS)**

- **Milestone Decision:** **`PASS` — Approved to Tag/Finalize `v0.3.0`** on **`x86_64-unknown-linux-gnu`** (independently verified in §18) and **`aarch64-apple-darwin` (macOS Sequoia `15.8.3`, case-insensitive APFS)** (user-supplied gate results in §19; not independently run on macOS hardware by this Linux WSL2 container). *(Superseded for Windows `x86_64` by §0 above.)*
- **All Blocking Findings Closed (`QA-001`–`QA-047`):**
  - **`QA-042` (High):** **Closed on real case-insensitive APFS** (`9/9` uppercase/mixed-case `move` targets refused; uppercase `Blobs/` `share` skipped).
  - **`QA-043` (Medium):** **Closed on Linux & macOS** (`8/8` Ollama `/blobs/` & configured/env root probes refused).
  - **`QA-044` (Low), `QA-046` (Low), `QA-047` (Info/Low), APFS clone `saved_bytes_mode`:** **Closed on Linux & macOS**.
  - **`QA-045` (Low):** **Closed on APFS** (`cd phase0 && blood test` passed **`19/19`** on APFS).
  - **macOS `563efee` Gates:** `blood load`/`check`/`lint` (`0` err/warn, `7` advice), `blood test` **`75/75`**, VM **`3/3`**, `phase0` **`19/19`**, `blood bench` **`6/6`**, release Mach-O `arm64` `2,343,495` B (`0.3.0`), `v0.2.0` + `v0.3.0` smoke batteries passed, real user dirs untouched (`diff -u` exit `0`).
- **Non-Blocking Follow-Ups (`docs/QA-REPORT.md` §19.3):**
  - **`QA-048` (Low/Info — `src/formats.blood:707, 785-792`):** Binary-payload trailing bytes past tensor `data_offsets` end are accepted (`trailing.safetensors`: `rc=0`; JSON header trailing garbage is already rejected). Optional strictness check (`buffer_end == payload_len`).
  - **§18.4 Info (`src/migrate.blood:142-170`):** Optionally push `Fs.resolve(od)` in `collect_ollama_root_prefixes` for symlinked non-`ollama`-named `OLLAMA_MODELS` / `cfg.ollama_dir` roots.
- **Untested Scope (`NOT TESTED`):** `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows, and real cross-volume macOS `EXDEV` `move`.
- **Builder Next Action:** Safe to tag/finalize `v0.3.0` (`563efee` / `da3b399`) and begin the next milestone whenever ready.

---

### 0.0 Prior Verdict: `v0.3.0` (`agent/dev` @ `563efee`) — **`PASS` on Linux `x86_64`** *(macOS APFS Re-Run Pending)*

- **Milestone Decision:** **`PASS` on `x86_64-unknown-linux-gnu`** for **`v0.2.0` + `v0.3.0`** at `563efee68a77c07aad2d5281b79ca07849a47ed5` (`75c331d` + `563efee`). **Final cross-platform release sign-off remains pending macOS Sequoia APFS re-verification** of `563efee` (`QA-042`, `QA-043`, `QA-045`, `v0.2.0` mutating commands, `v0.3.0` inspectors/`config`/`--watch`).
- **Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8` (isolated worktree `/tmp/mv-qa-563efee`).
- **Passing Gates:** `blood check` ok; `blood lint` exit `0` (`0` err/warn, `7` pre-existing `src/` advice); `blood test` **`75/75`**; VM `(VM)` **`3/3`** (`cases=8`); `phase0` **`19/19`** (Linux); release build **`2,718,088` B** (`2.59 MiB`, `--version` → `0.3.0`); live adversarial CLI battery **`29/29` passed**.
- **Closure Status (`QA-042`–`QA-047` + APFS Clone Note):**
  - **`QA-042` (High):** **Verified Fixed (Linux; APFS confirmation pending)** — `10/10` uppercase/mixed-case `move`/`share` probes refused/skipped.
  - **`QA-043` (Medium):** **Verified Fixed** — `8/8` Ollama `/blobs/` & configured/env root probes refused (`rc=1`).
  - **`QA-044` (Low):** **Verified Fixed** — `MODELVAULT_VERSION = "0.3.0"` shared by CLI & `doctor`.
  - **`QA-045` (Low):** **Verified Fixed (Linux; APFS run pending)** — `MockNonUtf8ListFs` on `MemFs` + graceful `EINVAL`/`.MacOs` skip on `Host`.
  - **`QA-046` (Low):** **Verified Fixed** — `MAX_WATCH_INTERVAL_MS = 86_400_000`; `10T`, `86_400_001`, `0` refused (`rc=1`).
  - **`QA-047` (Info/Low):** **Verified Fixed** — `run_config_init` acquires sibling advisory lock (`(0,1,0)`).
  - **APFS Clone Note (Info):** **Addressed** — `saved_bytes_mode: "logical_upper_bound"` + `(logical upper bound)` in human output.
- **Minor Non-Blocking Note (`docs/QA-REPORT.md` §18.4):**
  - `collect_ollama_root_prefixes` (`src/migrate.blood:142-170`): consider also pushing `Fs.resolve(od)` so custom-named symlinked `OLLAMA_MODELS` / `cfg.ollama_dir` roots still block `manifests-v3/` and `metadata/` when targeted via their resolved path.
- **Next Action:** Run macOS Sequoia (`aarch64-apple-darwin`, case-insensitive APFS) re-verification against `563efee68a77c07aad2d5281b79ca07849a47ed5` before tagging `v0.3.0`. (`aarch64-linux`, `x86_64-darwin`, Windows, real macOS `EXDEV`, and `blood bench` remain `NOT TESTED`.)

---

### 0.0 Prior Verdict: `v0.2.0` macOS (`116079e`) & `v0.3.0` (`c37ce81`) — **`FAIL` (Release Hold — Changes Requested)**

- **Decisions:**
  - **`v0.2.0` @ `116079e` on macOS Sequoia `15.8.3` (`aarch64-apple-darwin`, case-insensitive APFS):** **`FAIL`** — user-supplied gate (§16) passed `69/69`, VM `3/3`, `blood bench`, `share`/`rollback`, APFS clones, `move`/shards, `QA-038`–`QA-041`, and `v0.1.x` sanity, but uncovered **`QA-042` (High)**, **`QA-043` (Medium)**, **`QA-044` (Low)**, and **`QA-045` (Low)**.
  - **`v0.3.0` @ `c37ce81` on Linux `x86_64`:** **`FAIL` (Release Hold)** solely due to **inherited `QA-042` (High) and `QA-043` (Medium)** still open in `src/migrate.blood` (plus **`QA-045` Low** on APFS). The **new `v0.3.0` scope (`2e219a3` `QA-037` hardening + Safetensors, ONNX, MLX package dirs, split-shard GGUF inspect, `config` CLI, `--watch`) PASSED** (`blood check`/`lint` `0` err/warn, `74/74`, VM `3/3`, `phase0` `19/19` Linux, release `2,709,896` B / `0.3.0`, `38/38` live CLI probes).
- **Required Builder Fixes (in Priority Order — see `docs/QA-REPORT.md` §16.3 & §17.3):**
  1. **`QA-042` (HIGH — `src/migrate.blood:170-225`, open in `116079e` & `c37ce81`):** Case-insensitive APFS bypasses ALL `QA-035`/`QA-036` engine-store guardrails (`Blobs/`, `Manifests-v2/`, HF `Blobs/`, HF `Snapshots/`, `.ollama/models/Blobs/` all exited `0`). **Fix:** ASCII-lowercase candidate paths via `modelvault.model.to_lower_ascii` in all five `is_ollama_*` / `is_hf_*` predicates and add uppercase/mixed-case regression tests.
  2. **`QA-043` (MEDIUM — `src/migrate.blood:190-196`, reproduced live on Linux `c37ce81` & macOS `116079e`):** `is_ollama_blob_path` only checks `"/blobs/sha256-"`, allowing arbitrary writes into `<ollama>/blobs/x.gguf` (`rc=0`). **Fix:** Protect the entire Ollama `blobs/` subtree (plus configured/canonical `<ollama_dir>/blobs/`, `manifests*/`, `metadata/`).
  3. **`QA-045` (LOW — `phase0/tests/phase0_tests.blood:27-48`, open in `116079e` & `c37ce81`):** `phase0.tests.T2` fails on APFS (`18/19`) creating invalid UTF-8 (`0xFF`) filename. **Fix:** Mirror `e38bc3d` portability pattern (`MemFs`/mock + graceful APFS `EINVAL`/`EILSEQ` skip).
  4. **Non-Blocking Follow-Ups:**
     - **`QA-044` (Low):** `doctor` version string was stale `0.1.0` at `116079e`; bumped to `0.3.0` at `c37ce81:src/ops.blood:2583` — derive from a single shared version constant.
     - **`QA-046` (Low — `src/ops.blood:2884, 2917, 2946, 2972`):** Cap `--interval-ms` so `timeout_ns.to_i64()` cannot wrap negative in the `Signals.open` fallback.
     - **`QA-047` (Info/Low — `src/ops.blood:2681-2703`):** Acquire the sibling advisory lock in `run_config_init --force`.
     - **APFS clone note (Info):** Qualify `share` `saved_bytes` as logical upper bound when clone status is unknown.
- **Not Tested / Pending:** `v0.3.0` on macOS Sequoia APFS, `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows, real cross-volume `EXDEV` `move` on macOS, and `blood bench` on `c37ce81`.
- **Builder Next Action:** Fix `QA-042`, `QA-043`, and `QA-045` on `agent/dev`, add regression tests, and mark a new exact commit SHA `ready_for_QA` for Linux re-QA + macOS APFS verification of `v0.2.0` + `v0.3.0`.

---

### 0.0 Prior Verdict: `v0.2.0` (`agent/dev` @ `116079e`) — **`PASS` on Linux `x86_64`** *(superseded by macOS APFS `FAIL` above)*

- **Milestone Decision:** **`PASS` on `x86_64-unknown-linux-gnu`** for `v0.2.0` (`share`, `rollback`, `move`) at `116079ebfcb88f473a2cdfed095f2fd46d61f477` (`d5a14c1` + `116079e`). **Not yet approved for macOS Sequoia APFS / other arches / Windows** (still `NOT TESTED` / `BLOCKED` in this Linux WSL2 container).
- **Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8` (isolated worktree `/tmp/mv-qa-116079e`).
- **Passing Gates:** `blood check` ok; `blood lint` exit `0` (`0` err, `0` warn, `7` pre-existing `src/` advice, `0` in `src/migrate.blood` & `tests/migrate_tests.blood`); `blood test` **`69/69`**; VM `(VM)` **`3/3`** (`cases=8`); `phase0` **`19/19`**; release build **`2,382,216` B** (`2.27 MiB`, `--version` → `0.2.0`); independent adversarial CLI probes verified all 7 fixes, `ADR-008` `fchmod` warning on writable `0o644` Ollama blob, `QA-024` `logical_upper_bound`, `REG-1`, and `QA-034`. (`blood bench` = `NOT TESTED`.)
- **Closure Status (`QA-035`–`QA-041`):**
  - **`QA-035` (High):** **Verified Fixed** (`13/13` live destination/symlink/traversal/relative-target probes refused `rc=1`).
  - **`QA-036` (High):** **Verified Fixed** (`9/9` live relative/bare-filename/CWD `move` and `share --allow-symlink-replace` probes refused/skipped; HF snapshot stayed symlink).
  - **`QA-037` (Medium):** **Verified Fixed** (code audit of `commit_multi_shard_force_with_backups` + builder `FaultFs` test + live same-FS/`EXDEV` clean commits with `leftovers=[]`).
  - **`QA-038` (Medium):** **Verified Fixed** (`4/4` live hard-link and symlinked-parent alias `--force` probes refused `rc=1`).
  - **`QA-039` (Low):** **Verified Fixed** (symlinked-root move updates real index `index_updated: true`; corrupt index emits warning with `index_updated: false`).
  - **`QA-040` (Low):** **Verified Fixed** (`new_dir/` and multi-shard `ms_out_dir/` create dirs; distinct `existing_file/` and `sym_to_file/` refused `rc=1`; `sym_to_dir/` places inside dir).
  - **`QA-041` (Medium):** **Verified Fixed** (symlink, wrong-inode regular copy, FIFO without hang, and directory backups all rejected `rc=1`; authentic backup restores original inode).
- **Non-Blocking Notes (`docs/QA-REPORT.md` §15.4):**
  - `src/migrate.blood:1953-1971`: gate `restore_dst` on `restore_src` succeeding when `restore_sources` is `true` so asymmetric `EMLINK`/`ENOSPC` cannot overwrite moved source data during rollback.
  - `src/migrate.blood:2005-2017`: best-effort cleanup of `created_baks` if post-rename `sync_dir_best_effort` fails.
- **Next Action:** Run macOS Sequoia (`aarch64-apple-darwin`, APFS) smoke verification of `v0.2.0` mutating commands (`share`, `rollback`, `move`, `/tmp -> /private/tmp`) against `116079ebfcb88f473a2cdfed095f2fd46d61f477` before tagging a `v0.2.0` release.

---

### 0.0 Prior Verdict: `v0.2.0` (`agent/dev` @ `b3584d6`) — **`FAIL` (Changes Requested)**

- **Milestone Decision:** **`FAIL` — Changes Requested** on `v0.2.0` mutating core (`share`, `rollback`, `move`) at `b3584d669b816f53f7f05bbbe42480775d782b54` (`59b1d3a`, `1950f7c`, `b3584d6`). **`v0.2.0` is NOT approved on Linux or macOS.**
- **Environment:** `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64`, `blood 0.0.25 (store vintage #e480e909)`, `clang version 21.1.8` (isolated worktree `/tmp/mv-qa-b3584d6`).
- **Passing Baseline Gates:** `blood check` ok; `blood lint` exit `0` (`0` err, `0` warn, `7` pre-existing `src/` advice); `blood test` `65/65`; VM `(VM)` `3/3` (`cases=8`); `phase0` `19/19`; release build `2,361,736` B (`0.2.0`); `12/12` core CLI happy-path & safety probes passed. (`blood bench` = `NOT TESTED`; macOS APFS / other arches / Windows `v0.2.0` = `NOT TESTED`.)
- **Actionable Findings (`src/migrate.blood`, `2` High, `3` Medium, `2` Low — see `docs/QA-REPORT.md` §14.4):**
  1. **`QA-035` (HIGH — `src/migrate.blood:1641-1647, 1837-1842, 1886-1927`):** `run_move` never validates `is_move_protected_engine_path` on destination paths. All 4 `--apply --force` probes exited `0`, overwriting an Ollama blob, HF blob, Ollama `manifests-v2` manifest, and replacing an HF snapshot symlink with a regular file. **Fix:** Enforce guardrail on canonicalized `norm_dst` and every `dests[i]` (and reject symlinked engine destinations).
  2. **`QA-036` (HIGH — `src/migrate.blood:130-166`):** Leading-slash substring checks in `is_ollama_*` / `is_hf_*` let **relative** engine paths bypass all guardrails in both `move` (`blobs/sha256-...`, `models--org--repo/blobs/...`, both `rc=0`) and `share --apply --allow-symlink-replace` (`models--org--repo/snapshots/main/m.gguf` replaced with hard link, `rc=0`). **Fix:** Absolutize/resolve paths before guardrail checks in both `run_share` and `run_move`.
  3. **`QA-041` (MEDIUM — `src/migrate.blood:1472-1510`):** `run_rollback` (`backup_inode_swap`) follows symlinks when hashing `tx.backup_path` and then `link_os` links the symlink itself onto `tx.duplicate_path` (`rc=0`, `b_is_symlink=True`). **Fix:** Require regular file via no-follow `Fs.stat_os` + `stat_fd` check before linking.
  4. **`QA-037` (MEDIUM — `src/migrate.blood:1731-1760, 2164-2177`):** Multi-shard `--force` overwrites (`cross-FS` Phase C and `same-FS` loop) lack backup staging; partial failure permanently destroys overwritten shards. **Fix:** Stage backup links and restore on failure; add `FaultFs` test.
  5. **`QA-038` (MEDIUM — `src/migrate.blood:1705-1729, 1920-1925`):** `move --apply --force` on same-inode hard links reports false success (`rc=0`, `same_fs_rename_force`, `a_exists=True`, `nlink=2`). **Fix:** Compare canonical paths and `FileIdentity` before `--force` rename.
  6. **`QA-039` (LOW — `src/migrate.blood:445-512`):** `refresh_index_paths` uses exact `e.path == old_paths[i]` (misses symlinked roots: `index_updated=False`) and swallows load/save errors. **Fix:** Match canonically and emit warnings on failure.
  7. **`QA-040` (LOW — `src/migrate.blood:1834, 1866-1880`):** Trailing `/` stripped by `std.path.normalize` creates a regular file instead of a directory (`is_file=True, is_dir=False`). **Fix:** Capture `ends_with("/")` before normalizing.
- **Builder Next Action:** Fix `QA-035`, `QA-036`, `QA-041`, `QA-037`, `QA-038`, `QA-039`, and `QA-040` on `agent/dev`, add targeted regression tests, and mark a new exact commit SHA `ready_for_QA`. Note that `v0.1.x` (`3951b94`) remains approved below.

---

### 0.0 Prior Final `v0.1.x` Release Sign-Off (`agent/dev` @ `3951b94` — `QA-023` macOS Gate Passed)

- **Milestone Decision:** **`PASS` — Approved for `v0.1.x` Read-Only Release** on `x86_64-unknown-linux-gnu` (independently verified in §12) and `aarch64-apple-darwin` / macOS Sequoia `15.8.3` (user-supplied gate results in §13; not independently run on macOS hardware by this Linux WSL2 container).
- **`QA-023` macOS Sequoia (`aarch64-apple-darwin`, APFS, `blood 0.0.25`, Ollama `0.40.17`, `3951b94`) — `PASS`:**
  - `blood check` ok, `blood lint` `0` err/warn (`7` advice), `blood build --release --opt 3` (`1.8 MiB` Mach-O `arm64`, `0.1.0`), `blood test` **`58/58`** (incl. APFS non-UTF-8 fix), VM **`3/3`** (`8/8` each).
  - Real Ollama `0.40.17` (`manifests-v2/`): `models_found=1` (`library/smollm2-test`, `Q4_K_M`, `105,454,432` B), `verify --all` `1/1 ok`, `storage` `1` disk, `doctor` `status=ok` (`10 ok, 0 warn, 0 error`, `1` `disk_space`, disclaimer present).
  - Full `/tmp -> /private/tmp` fixture (`26` models, `2,144,198,788` B): `REG-1`, `REG-2`, `OBS-2`, `QA-034`, `6/6` malformed GGUFs, `26/26` `shasum -a 256` parity, `3/3` dup groups, `1` `doctor` `disk_space`, and real user dir mtimes unchanged — all **`PASS`**.
- **Remaining Gaps / Deferred Scope:**
  - `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows remain **`NOT TESTED`**.
  - `v0.2.0+` (`share`/`rollback`/`move`), native APFS/FIEMAP CoW clone detection (`QA-024`, mitigated via `logical_upper_bound`), and `agent/qa` test rebase (`tests/qa_gguf_cli_tests.blood:443-455`) remain deferred and are **not** approved by this sign-off.
- **Builder Next Action:** Safe to finalize/tag `v0.1.x` read-only release and begin `v0.2.0` work following `docs/ARCHITECTURE.md` §7.

---

## 0.0 Linux `QA-034` Verification (`agent/dev` @ `3951b94`)

- **Reviewed Target & Environment:** `agent/dev` @ `3951b9482b0126d8c19683f96e26de3099d55d70` (`1094ee7` fix/tests + `3951b94` docs), verified in isolated detached worktree `/tmp/mv-qa-3951b94` on `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64` with pinned `blood 0.0.25 (store vintage #e480e909)` and `clang version 21.1.8`.
- **Milestone Decision:** **`PASS`** — **`QA-034` Verified Fixed** on Linux `x86_64`; zero new defects found (**NOT release-approved** pending external **`QA-023`** macOS Sequoia `aarch64-apple-darwin` + real Ollama `0.40.17+` smoke check).
- **Verified Gates (`3951b94`):**
  - `blood check` (`ok`), `blood lint` (exit `0`: `0` err, `0` warn, `7` pre-existing `src/` advice), `blood test` (`58/58`), `blood test --engine vm -k "(VM)"` (`3/3`, `cases=8`), `phase0` (`19/19`), `QA-v01x` (`7/7`), `QA-034` (`6/6`: `4` builder + `2` new independent `tests/qa_qa034_tests.blood`).
  - Release build: `2,136,456` B (`2.04 MiB`, `--version` -> `0.1.0`).
  - Live adversarial CLI battery: `11/11` passed (`real -> sym`, `sym -> real`, `sym_parent/sub`, 2-hop, relative `./rel_sym`, retargeted, 1-hop & 2-hop dangling symlinks, prefix-collision safety, `REG-1`/`QA-023` Linux/`QA-024`/`OBS-1`/`QA-025`, and `snap_ok=True`).
- **Remaining External / Platform Gates (`BLOCKED` / `NOT TESTED`):**
  - **`QA-023`:** macOS Sequoia (`aarch64-apple-darwin`) build + real Ollama `0.40.17+` (`manifests-v2/`) smoke check (**`BLOCKED`** on Linux WSL2; blocks final `v0.1.x` release sign-off).
  - `aarch64-unknown-linux-gnu`, `x86_64-apple-darwin`, Windows (**`NOT TESTED`**).
- **Builder Next Actions:**
  1. Run external **`QA-023`** macOS Sequoia + real Ollama `0.40.17+` smoke check against `3951b94`.
  2. Begin `v0.2.0` (`share`/`rollback`/`move`) and `agent/qa` test rebase (`tests/qa_gguf_cli_tests.blood:443-455`) only after `QA-023` sign-off.
- **Note:** `tests/qa_qa034_tests.blood` is archived on `agent/qa` (`bd89c66` base per no-merge rule) and verified against `3951b94` inside `/tmp/mv-qa-3951b94`.

---

## 0.1 Prior Verification Verdict (`agent/dev` @ `b910a03`, `63a14b2..b910a03`)

- **Reviewed Target & Environment:** `agent/dev` @ `b910a033b7399028e1130514f8392035c01b794f` (`b910a03`), verified in isolated detached checkout `/tmp/mv-qa-b910a03-fs8V62` on `Linux 5.15.167.4-microsoft-standard-WSL2 x86_64` (`AMD Ryzen 5 3500U`, `6.73 GiB RAM`, `tmpfs`) with pinned `blood 0.0.25 (store vintage #e480e909)` and `clang version 21.1.8`.
- **Milestone Decision:** **`PASS`** — Linux `v0.1.x` remediation, `PERF-1` caching, and all canonical/adversarial gates are **verified** (**NOT release-approved** pending external **`QA-023`** macOS Sequoia `aarch64-apple-darwin` + real Ollama `0.40.17` smoke check; non-blocking **`QA-034` Medium** logged).
- **Finding & Deliverable Status (`63a14b2..b910a03`):**
  - **Verified Fixed (`6/6`):**
    - **`QA-030` (`src/ops.blood:456-471, 536-641`):** Unified `record_hashed_entry` + `counted_inodes` across cold (`3/2`), warm (`3/2`), partial-hit hardlink (`4/2`), partial-hit distinct (`5/3`), plain `scan` (`0/0` preserving digests), `--sha256` upgrade (`5/3`), symlink+hardlink (`2/1`), and `MutateOnRead` exclusion.
    - **`QA-031` (`src/discover.blood:303-305, 358-398`):** `has_structured_model_name` preserves `Ollama` (`manifests/` & `manifests-v2/`), `LmStudio`, and `HuggingFace` names/tags/hashes during regular-file promotion while `LlamaCpp -> Custom` updates stem.
    - **`QA-032` (`src/ops.blood:439-454, 653-709, 943-956`):** Incremental `scan --path` retains non-covered legacy diagnostics, backfills `gguf_invalid = true`, avoids `/dir_a` vs `/dir_a_other` prefix collisions, scopes `ScanResult.diagnostics` to current roots, and removes the dead `run_duplicates` loop.
    - **`QA-033` (`src/discover.blood:287-301, 401-460`):** `by_symlink_inode` removed; `s1 -> hl1` + `s2 -> hl2` both promote (`is_symlink: false`, `extra_engines: ["LlamaCpp"]`) and collapse cleanly into `1` `HardLinkedGroup` (`0` recoverable bytes).
    - **`PERF-1` (`src/discover.blood:291, 307-356, 877-907`, `ADR-007`, `docs/PROGRESS.md:204-206`):** Scan-scoped `dir_resolve_cache` reduces `Fs.resolve` to `O(dirs)` (`<= 4` calls across `40+` files in `2` dirs via `QaResolveProbe`) while preserving `..`/transient-fault/`ENOTSUP`/`QA-020` semantics; `./scripts/bench.sh` `5,000`-file scan latency improved `130.22/134.72 ms -> 90.24/91.61 ms`.
    - **`OBS-1` (`src/ops.blood:1158-1221, 1861-1909`):** `doctor` `disk_space` deduplicates by `st.dev` with `NotFound`-only ancestor walks (halting on `FaultFs Denied`) and `MemFs` (`dev == 0`) path retention.
  - **External / Cross-Platform Gates (`BLOCKED` / `NOT TESTED` on Linux):** **`QA-023`** (macOS Sequoia `aarch64-apple-darwin` build + real Ollama `0.40.17+` `manifests-v2/` smoke test) is **`BLOCKED` / `NOT TESTED`**; `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin`, and `x86_64-apple-darwin` cross-builds are **`NOT TESTED`**.
  - **New Finding (`QA-034` — Medium, Open, Non-Blocking for `v0.1.x` full scans):** Incremental `scan --path <symlinked_dir>` (`src/ops.blood:407-450, 673-695`, interacting with `src/fs.blood:148-158` and `src/discover.blood:472-480, 1201`) compares canonicalized entry/diagnostic paths (`real_dir/...`) lexically against unresolved `roots[i].path` (`sym_dir`), failing to evict deleted entries and stale diagnostics (including macOS `/tmp -> /private/tmp` and `sym_parent/sub` vs `real_parent/sub`).
  - **QA Test Archival & Deferral Notes:**
    - `tests/qa_v01x_tests.blood` (`1,149` lines, SHA-256 `f7d6078db1c2364d2e95281594921c90f2aa1981bf3231832d1783f9c5a8881d`) was compiled, linted, and passed strictly inside `/tmp/mv-qa-b910a03-fs8V62` (`b910a03`) and archived byte-for-byte on `agent/qa` (`bd89c66` base per `R4` no-merge rule; do **not** run `blood check`/`blood test` against `bd89c66`).
    - Pre-existing `tests/qa_gguf_cli_tests.blood:443-455` (APFS non-UTF-8 portability) and `std.sys.Random.Fixed` sync remain explicitly deferred to the `v0.2.0` `agent/qa` rebase per `R2`.
- **Evidence Summary (`b910a03`):**
  - `(cd phase0 && blood check && blood lint && blood test)` -> exit `0` (`ok: check`, `ok: 0 lint findings`, `19/19` passed: `18` native + `1` VM `T4/18` `cases=8`).
  - `blood load .` (`exit 0`), `blood check` (`exit 0`), `blood lint` (`exit 0`: `0` err, `0` warn, `7` pre-existing `src/` advice, `0` in `tests/qa_v01x_tests.blood`).
  - `blood test` (builder `54/54`: `50` native + `4` vm), `blood test --engine vm -k "(VM)"` (`3/3`, `cases=8`), `blood test -k "QA-v01x"` (`7/7` native), combined workspace `blood test` (`61/61`).
  - `blood build modelvault.main --release --opt 3 -o target/modelvault` (`exit 0`, `2,115,976` B / `2.02 MiB`, `--version` -> `0.1.0`), `blood bench` (`exit 0`, `6/6` kernels), `./scripts/bench.sh` (`exit 0`, 8/8 metrics, `512 MiB` hash Max RSS `4,552 KiB` / `4.45 MiB`).
  - Live adversarial CLI suite: **`44/44`** probes passed (`QA-030`–`QA-033`, `PERF-1`, `OBS-1`, R2 matrix, `posix_spawn` `2 GiB` sparse `inspect` `13.49 MiB` / `512 MiB` `scan --hash` `13.28 MiB` RSS vs `13.44 MiB` `--version` baseline), and 12-item pre/post read-only snapshot parity (`snapshot_identical=True`).
  - R1 Git/GitHub audit: `origin/agent/dev` == `b910a03`, `origin/agent/qa` == `e928b0d`; `2` unprotected branches; Issue `#1` and unmerged PR `#2` closed (`0` open issues/PRs).
- **Builder Next Actions (Prioritized):**
  1. **Close External `QA-023` Gate (Required for Release Approval):** Run `blood test` + real **Ollama `0.40.17+` (`manifests-v2/`)** smoke verification on **macOS Sequoia (`aarch64-apple-darwin`)** before approving `v0.1.x` release.
  2. **Fix `QA-034` (Medium — `src/ops.blood:407-450, 673-695`):** Canonicalize root paths via `Fs.resolve` (with `std.path.normalize` fallback) in `entry_covered_by_roots`, `diag_covered_by_roots`, and `root_in_list` so incremental `scan --path <symlink>` (including macOS `/tmp -> /private/tmp`) evicts deleted entries and stale diagnostics cleanly.
  3. **Gate `v0.2.0` Mutating Features:** Keep `share`, `rollback`, and `move` implementation gated until `QA-023` passes (and address `QA-034` before mutating workflows depend on incremental index pruning).
  4. **Cross-Architecture Verification:** Build and test `aarch64-unknown-linux-gnu`, `aarch64-apple-darwin`, and `x86_64-apple-darwin` targets when hardware is available.

### 0.1 Prior Conditional Verdict (`agent/dev` @ `63a14b2`, `1b37248..63a14b2`)

- **Release Decision:** **PASS — Approve `v0.1.0` Read-Only Release** *(conditional only on external macOS `15.8.3` confirmation of `63a14b2` + real Ollama `0.40.17` smoke check)*.
- **What Closed (`1b37248..63a14b2`):**
  - **`REG-1` (HIGH) & `REG-2` (MEDIUM) Verified Fixed:** Symlinked-root parity verified across both the 10-entry Linux repro (`3837` B, `count=10`) and the 26-entry / `2,144,198,788`-B fixture spec (`real_root` vs `sym_root`, nested 2-hop `sym2 -> sym1 -> real`, symlinked `blobs/`), including `--live` parity for `storage` and `duplicates`, `storage.logical_bytes == storage.by_format[0].logical_bytes == sum(by_engine)`, non-null HF `expected_sha256` matching `sha256`, `QA-020` escape confinement, `QA-005` hard-link separation, and `SmolLM2-135M-Instruct-Q8_0` consolidation (`is_symlink: false`, `engine: "Custom"`, `extra_engines: ["LlamaCpp"]`).
  - **`OBS-2`, `OBS-3`, & APFS Portability (Primary Paths):** `OBS-2` fixed for `LlamaCpp -> Custom` (`model_name: "SmolLM2-135M-Instruct-Q8_0"`); `OBS-3` fixed for `gguf_invalid` / `[malformed]` in `list` (distinct from unparsed GGUF, including raw pre-`5c9976a` v1 indices) and cold-scan `unique_inodes_hashed` (`9`/`25`); APFS non-UTF-8 test portability fixed on `agent/dev` (`e38bc3d`, unconditional `MockNonUtf8ListFs` coverage + `EINVAL`/`EILSEQ`/`.MacOs` handling).
  - **Verification Gates & Safety Boundary (`63a14b2`):** `blood 0.0.25` (`#e480e909`), `blood check` (`ok`), `blood lint` (`0` err, `0` warn, `7` advice), `blood test` (`42/42`, incl. `non-UTF-8` `2/2`, `M4` `7/7`), VM property suite (`3/3`, `cases=8`), `phase0` (`19/19`), release binary (`2,095,496` B / `2.00 MiB`), `blood bench`, `./scripts/bench.sh`, `BUG-4` (`4,697,620,480` B, `kv_cache_exact: true`), `10/10` SHA-256 parity, `verify --all` malformed/tampered detection (`rc=1`), and read-only boundary (`snapshot_unchanged: True` across `38/38` items over all `7` CLI subcommands).
- **Non-Blocking Follow-Up Backlog (`v0.1.x` / `v0.2.0`):**
  1. **`QA-030` (Medium — `src/ops.blood:502-503, 554-556, 592-596, 702`):** On warm/cached and partial-hit `scan --hash`, `hashed_count` includes cached entries while `unique_inodes_hashed` only counts newly disk-hashed inodes (e.g., `hashed_count: 3, unique_inodes_hashed: 0` on a warm re-scan; `(4, 1)` on partial hit). Track cached-hit unique inodes or split newly-hashed vs cached counts.
  2. **`QA-031` (Low — `src/discover.blood:266-268, 321-323`):** `promote_regular_over_symlink` unconditionally overwrites `existing.model_name` when `!incoming.model_name.is_empty()`, clobbering structured `HuggingFace` (`"org/x"`) or `LmStudio` (`"org/lms-repo"`) names when the backing file also resides under `custom_dirs`. Restrict overwrite to empty or filename-derived (`LlamaCpp`/`Custom`) names.
  3. **`QA-032` (Low — `src/ops.blood:500, 629-658, 897-916`):** Incremental `scan --path <other_dir>` (without `--rebuild`) overwrites `diagnostics` without backfilling `gguf_invalid` from `prev_idx.diagnostics`, flipping `malformed.gguf` back to `gguf_invalid: false` on legacy pre-`5c9976a` v1 indices. Also remove the unconsumed `gguf_invalid` backfill loop in `run_duplicates`, and add a raw-JSON v1 index test omitting `"gguf_invalid"` (`tests/cli_e2e_tests.blood:868-909`).
  4. **`QA-033` (Low — `src/discover.blood:374-381`):** When two earlier-adapter symlinks point to two hard-linked regular files (`s1 -> hl1`, `s2 -> hl2`), `by_symlink_inode` folds `s2` into `s1` before `Custom` runs, omitting `extra_engines: ["LlamaCpp"]` on `hl2` (`HardLinkedGroup` remains accurate).
  5. **`PERF-1` (Info/Low — `src/discover.blood:358-362`, `docs/PROGRESS.md`):** Calling `Fs.resolve` per regular file in `add_consolidated_entry` raised `5,000`-file scan latency from `74.58 ms` / `71.89 ms` (`1b37248`) to `130.22 ms` cold / `134.72 ms` warm (`63a14b2`). Cache `Fs.resolve(parent_dir)` per directory if optimizing `v0.1.x`, and refresh `docs/PROGRESS.md` baselines.
  6. **`OBS-1` (Low — `src/ops.blood:1789-1793` vs `1127-1148`):** `doctor` `disk_space` still emits `6` checks (path-only dedup) vs `storage.disks[]` (`1` disk via `st.dev` dedup).
  7. **`agent/qa` QA Test Suite Sync (`v0.2.0` rebase):** Add `std.sys.Random.Fixed` / `std.sys.Random` to `tests/qa_fs_concurrency_tests.blood` and `tests/qa_gguf_cli_tests.blood`, update the oversized-`MutateOnRead` assertion (`tests/qa_fs_concurrency_tests.blood:398`) for `QA-003` `max_len=65536` clamping, and make `tests/qa_gguf_cli_tests.blood:443-455` APFS-portable (match `e38bc3d` `EINVAL`/`EILSEQ`/`.MacOs` + `MemFs`).

### 0.2 Prior Hold Verdict (`agent/dev` @ `1b37248` + macOS `15.8.3` Re-Test)

- **Release Decision:** **HOLD `v0.1.0` Sign-Off — Changes Requested (`REG-1` HIGH, `REG-2` MEDIUM)** on `agent/dev` @ `1b37248`.
- **What Closed (`52566df..1b37248`):**
  - `QA-029` (`45fc79b`, `0316de8`) and all 3 minor nits (`1c15487` `MAX_TENSOR_TABLE_BYTES` post-entry check, `f55c342` `blake3:` syntax validation prior to index load, `b3b5c11` `docs/ARCHITECTURE.md` `manifests-v2/**` note) are **Verified Fixed**.
  - **Linux Verification Gates (`1b37248`):** `blood check` (`ok`), `blood lint` (exit `0`, `0` errors / `0` warnings / `7` pre-existing `advice`), `blood test` (`36/36`), `blood test --engine vm -k "(VM)"` (`3/3`, `cases=8` each), `phase0` (`ok: check`, `0` lint findings, `19/19`), release binary (`blood build modelvault.main --release --opt 3`, `2,075,016` B, `--version` = `0.1.0`), `blood bench` (`bench_gguf_parse_header` = `18,927 ns/iter`, `520.7 MB/s`), and `./scripts/bench.sh` (all 8 metrics) pass cleanly.
  - **Confirmed Fixes & Boundaries:** `BUG-1` (Ollama `manifests-v2/` discovery + unreferenced blob exclusion), `BUG-2` (`HardLinkedGroup` ignores symlinks and groups `nlink >= 2`), `BUG-3` (`recoverable_bytes_mode: "logical_upper_bound"`), `BUG-4` (Qwen3 `key_length=128, value_length=128` -> `4,697,620,480` B, `kv_cache_exact: true`), `OBS-1` (`storage.disks[]` deduplicated by `st.dev`), SHA-256 parity (`10/10` Linux, `28/28` macOS), `verify --all` malformed GGUF / hash-mismatch rejection, and the read-only safety boundary (`snapshot_unchanged` across all 7 subcommands) are **Verified Intact**.
- **Prioritized Remediation Checklist for `agent/dev` (Required / Recommended before `v0.1.0` final sign-off):**
  1. **`REG-1` (HIGH — `src/discover.blood:813-838`, introduced in `c477024`):** Canonicalize `blobs_dir` via `Fs.resolve` (with `std.path.normalize` fallback) inside `extract_hf_blob_sha256` before checking `norm_target_fwd.starts_with(prefix_fwd)`. Under symlinked roots (e.g., macOS `/tmp -> /private/tmp` or Linux `sym_root -> real_root`), `walk_tree` resolves `resolved_path` via `Fs.resolve` while `repo_dir`/`blobs_dir` retain the unresolved symlink prefix, causing `expected_sha256` to drop to `null` for all HF models. Canonicalizing `blobs_dir` restores HF `expected_sha256` while preserving `QA-020` escape confinement.
  2. **`REG-2` (MEDIUM — `src/discover.blood:335-396`, introduced in `c477024`):** Canonicalize consolidation keys in `add_consolidated_entry` (resolve parent/file path via `Fs.resolve` or index regular files consistently in `by_canon` / `by_symlink_inode`) so regular-first same-engine symlinks (`anchor_q4.gguf` + `symlink_q4.gguf`) and symlink-first cross-engine entries (`llamacpp/linked_q8_from_custom.gguf` + `custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf`) consolidate identically under symlinked roots. Currently, unresolved `norm_path` (`sym_root/...`) misses canonical `norm_canon` (`real_root/...`), inflating `list.count`/`duplicates` and causing `storage.logical_bytes != storage.by_format[0].logical_bytes`.
  3. **`OBS-2` (Low/Partial — `src/discover.blood:298-332`):** Update `model_name` (or prefer the regular backing file's extracted `model_name` when `promote_regular_over_symlink` promotes a symlinked entry) so `SmolLM2-135M-Instruct-Q8_0.gguf` does not retain `"linked_q8_from_custom"` when consolidated after `LlamaCpp`.
  4. **`OBS-3` (Low/Open — `src/discover.blood:230-249`, `src/ops.blood:553, 586, 744-834`):** Mark malformed `.gguf` entries in `list` (`gguf_invalid` / diagnostic indicator) rather than leaving them indistinguishable from unparsed `.gguf` entries, and clarify or align `run_scan --hash` JSON `hashed_count` / `total_bytes` (currently summed per logical `ModelEntry`) vs unique physical inodes hashed (`need_hash_paths.len()` printed to `stderr`).
  5. **APFS Non-UTF-8 Portability (`tests/hash_dedup_tests.blood:197-200`, and note `tests/qa_gguf_cli_tests.blood:443-455` for QA suite sync):** Use `MemFs` / mock `list_lossless` (or explicit `EILSEQ`/`EINVAL` handling on APFS) so `blood test` passes `36/36` on macOS APFS without requiring raw `0xFF` filenames on `Host` APFS (`std.sys.Fs.open_mode_os` fails with `std.sys.IoError` at fixture creation on APFS).
- **Mandatory Post-Fix Acceptance Criteria (Symlinked Root Verification):**
  Verify fixes under a symlinked root path (`sym_root -> real_root` on Linux and `/tmp -> /private/tmp` on macOS):
  1. Both Hugging Face models have non-null `expected_sha256`.
  2. `list.count` and `storage.logical_bytes == storage.by_format[0].logical_bytes` match resolved-root results (`list.count == 26` and `2,144,198,788` on the macOS fixture spec).
  3. `linked_q8_from_custom.gguf` consolidates with `custom/quants/SmolLM2-135M-Instruct-Q8_0.gguf` (`extra_engines: ["LlamaCpp"]`).

### 0.3 Prior Conditional Verdict (`agent/dev` @ `52566df`)

- **Release Decision: PASS — Approve `v0.1.0` Read-Only Release** *(conditional on one real-Ollama `0.40.17` macOS Sequoia smoke check for `QA-023`)*.
- **Remediation Coverage:** **27/28** findings (`QA-001`–`QA-028`) **Verified Fixed**; **`QA-024`** **Mitigated** via explicit `recoverable_bytes_mode: "logical_upper_bound"` labeling (native APFS/FIEMAP clone detection deferred to `v0.2.0` / platform FFI); all **6** `docs/ARCHITECTURE.md` §7 pre-`v0.2.0` protocol flaws **Verified Resolved**.
- **Independent Verification Results:**
  - `blood check` (`ok`), `blood lint` (exit `0`, `0` errors/warnings, `7` pre-existing advice items), `blood test` (`36/36`, incl. `3/3` VM `Tape` tests), release build (`2,070,920` B exact match with `docs/PROGRESS.md`).
  - `blood bench -k bench_gguf_parse_header`: `18,633 ns/iter`, `p95=19,369 ns/iter`, `529.0 MB/s`, `2.0 MiB` peak RSS (verified vs `docs/PROGRESS.md`).
  - **18/18** live adversarial CLI assertions passed (incl. `QA-023`, `QA-001` 4-way concurrent RMW, `QA-004` `df -Pk --`, `QA-005`–`QA-008`, `QA-010`, `QA-013`, `QA-014`, `QA-016`, `QA-018`, `QA-024`–`QA-028`).
  - Independent QA test suite (adapted with `std.sys.Random.Fixed` in detached worktree): `18/19` passed; the single failure confirmed `QA-003`'s `max_len=65536` clamping on `FaultFs.read_at` now works as specified.
- **Remaining Non-Blocking Backlog (Low / Follow-up):**
  1. **`QA-029` (Low — `src/fs.blood:495-523, 631-668`):** Restrict `FaultFs.apply_mutate_if_any` to match only `.MutateOnRead` rules (without double-incrementing `call_count`/`intercepted_ops`) so `after_calls > 0` on non-mutate `FaultOp.Read` rules does not decrement twice per read.
  2. **QA Suite Sync:** When `agent/qa` rebases/merges for `v0.2.0`, add `std.sys.Random.Fixed` to `tests/qa_fs_concurrency_tests.blood` and `tests/qa_gguf_cli_tests.blood` and replace the oversized-`MutateOnRead` assertion with a dedicated oversized-read mock layer.
  3. **Minor Nits:** `docs/ARCHITECTURE.md:121` (`Walks manifests/**` -> `manifests/** and manifests-v2/**`); `verify blake3:` syntax check before index existence lookup (`src/ops.blood:1417`); `MAX_TENSOR_TABLE_BYTES` post-entry check (`src/gguf.blood:743`).
  4. **macOS Re-Check:** Smoke-test `52566df` against real Ollama `0.40.17` on macOS Sequoia (`QA-023`).

---

## 1. Original Summary of QA Outcome (`bd89c66` Baseline)

- **What Passes Today (`bd89c66`):**
  - Read-only `v0.1.0` safety boundary is **verified intact** on both Linux and macOS Sequoia (`arm64`, APFS): zero user model files are modified, unlinked, or moved across all 7 CLI commands.
  - All Phase 0 (`19/19`), dev (`31/31`), VM (`3/3`), and independent QA (`13/13`) tests pass (`44/44` total root tests), with `blood check` and `blood lint` exiting `0`.
  - All 8 baseline benchmark claims in `docs/PROGRESS.md` reproduced accurately via `blood bench` and `./scripts/bench.sh`. On macOS Sequoia (`arm64`, APFS), `26/26` indexed entries matched `/usr/bin/shasum -a 256`, tamper detection exited `1`, all `6` malformed GGUFs were rejected, and BLAKE3-only reached `8.58 GB/s` warm-cache.
- **Recommendation:**
  - Do **not** begin mutating `v0.2.0` (`share`/`move`) implementation until the **1 Critical**, **6 High**, and **11 Medium** findings in `docs/QA-REPORT.md` (plus the 6 architectural protocol flaws in `docs/ARCHITECTURE.md` §7) are resolved on `agent/dev`.

---

## 2. Prioritized Remediation Checklist for `agent/dev`

### Priority 0 — Critical Severity (`v0.1.0` Blocker)
0. **`QA-023` (`src/discover.blood`):** Scan `<root>/manifests-v2` alongside legacy `<root>/manifests` in `discover_ollama_root` (real Ollama `0.40.17` writes manifests to `manifests-v2/ollama.com/library/<name>/<tag>`), sharing a single `referenced_blobs` set across both trees so live blobs are not reported `files_found: 0` / `unreferenced_ollama_blob`.

### Priority 1 — High Severity (`v0.1.0` Hardening)
1. **`QA-001` (`src/ops.blood`, `src/index.blood`):** Acquire `<index>.lock` inside `cleanup_stale_temp_files` (or move cleanup inside `save_index` under the lock) and guard `run_scan` read-modify-write under `<index>.lock` so concurrent `scan` invocations cannot delete active `write_durable` temp files or lose updates. Also avoid running `cleanup_stale_temp_files` before `try_load_index` fails `IndexCorrupt`.
2. **`QA-002` (`src/dedup.blood`, `src/ops.blood`):** Verify `HashDigest.{size_bytes, modified_ns, changed_ns, identity}` matches the discovery-time `ModelEntry` before inserting into `digest_buckets` or updating `VaultIndex`; reject mismatches as `file_changed_mid_scan`.
3. **`QA-003` (`src/fs.blood`):** Complete `FaultFs` interception for all 14 remaining `std.sys.Fs` methods (`stat_fd`, `exists`, `read_link`, `resolve`, `make_dir_all`, `create_dir`, `with_lock`, `write_at`, `link_os`, `symlink`, `mmap_ro_*`, `copy_file`), check non-`MutateOnRead` faults before performing real I/O in `read_some`/`read_some_max`/`read_at`, track `fd -> path` for `match_prefix`, and handle `MutateOnRead` in `read_text`.
4. **`QA-004` (`src/fs.blood`):** Fix `StorageInfo.Host.disk_space`: invoke `df -Pk -- <target>`, split on spaces/tabs, anchor numeric columns from the `Capacity%` column rather than collecting any `u64` token, use `checked_mul(1024)`, and normalize `path` in `find_existing_ancestor` without falling back to `"."` on deep missing absolute paths.
5. **`QA-006` *(escalated to High)* (`src/discover.blood`, `src/dedup.blood`, `src/fs.blood`):** Consolidate same-engine symlinks pointing to already-discovered targets (not just cross-engine), canonicalize symlinked directories in `walk_tree`, and restrict `HardLinkedGroup` in `dedup.find_duplicates` to `!entry.is_symlink` entries with `nlink >= 2` (fixes `+100.56 MiB` inflation on macOS and false `nlink: 1` hard-link groups on Linux).
6. **`QA-024` (`src/model.blood`, `src/fs.blood`, `src/dedup.blood`):** Detect CoW clones / reflinks (APFS `getattrlist` `EF_MAY_SHARE_BLOCKS` / `ATTR_FILE_CLONEID`, Linux `FIEMAP_EXTENT_SHARED`) or explicitly qualify `recoverable_duplicate_bytes` as a logical upper bound when extent-sharing metadata is unavailable.

### Priority 2 — Medium Severity (`v0.1.0` Correctness & Security)
7. **`QA-005` (`src/discover.blood`):** Remove the `by_symlink_inode` collapse in the `!entry.is_symlink` branch of `add_consolidated_entry` so symlink+hardlink across adapters does not hide regular hard-linked files.
8. **`QA-025` (`src/gguf.blood`, `src/model.blood`):** Parse `<arch>.attention.key_length` and `<arch>.attention.value_length` into `GgufSummary` and compute `(key_dim + value_dim) * layers * n_kv * kv_dtype_bytes * ctx` (fixes 2× Qwen3 KV cache underestimate: `2.18 GiB` vs `4.375 GiB`).
9. **`QA-007` & `QA-008` (`src/ops.blood`):**
   - Fix `verify_single_entry` counter increments (`modified`, `hash_mismatch`, `gguf_invalid`) so they match `failures`; reject `target + --all` and `verify ""`; probe GGUF magic on direct extensionless targets; skip/flag unhashed entries instead of computing and discarding BLAKE3.
   - Validate `blake3:<64-hex>` case-insensitively (`InvalidConfig` on `"blake3:"` / bad hex) and verify *all* matching duplicates in `run_verify`.
10. **`QA-009` & `QA-010` (`src/index.blood`, `src/ops.blood`):**
    - Require `"schema_version"` via `Cursor.field` and `.File` kind check in `load_config_or_default`; narrow `is_lock_unsupported` away from `IoKind.Invalid`.
    - Reject explicit empty `--index ""`, `--config ""`, and `--path ""` CLI overrides instead of silently falling back to `$HOME`/XDG or scanning 0 roots.
11. **`QA-011` & `QA-012` (`src/fs.blood`, `src/dedup.blood`, `src/discover.blood`, `src/ops.blood`):**
    - Fix `walk_tree` `max_entries` outer-loop termination and `cst.kind is .Dir` check on `readdir`->`stat` races.
    - Replace unseeded `std.Map`/`std.Set` keyed on untrusted paths/sizes/XXH64 strings with `std.SecureMap`.
12. **`QA-013`, `QA-014`, `QA-015` (`src/gguf.blood`, `src/hash.blood`):**
    - Cap `general.alignment` (`<= 1_048_576`), validate non-overlapping / bounded tensor totals, check `MAX_METADATA_BYTES` after every KV read, and cap tensor-table bytes.
    - Guard exact GQA KV cache (`layers > 0 && n_kv > 0 && head_dim > 0`) and saturate-before-division in `estimate_memory_with_weights`.
    - Raise `PendingArchKv` cap above `32` and fail `FileChangedMidScan` immediately when `total_read > pre_stat.len` in streaming loops.

### Priority 3 — Low/Info & Pre-`v0.2.0` Design Fixes
13. Address `QA-016`–`QA-022` (`doctor --path <file>`, `doctor` `"pre-alpha"`/`"unaudited"` text, Ollama multi-manifest counts, `matches_ignore` path scoping, HF `blobs/` confinement, `dedup.blood` saturating arithmetic, doc alignment).
14. Address `QA-026`–`QA-028` from macOS/Linux verification: deduplicate `storage` `disks[]` by volume/device (`st_dev` or mount point), prefer regular backing files over earlier-adapter symlinks in `merge_entry`/`add_consolidated_entry`, and deduplicate `run_scan` `need_hash_paths` by `(dev, ino)` (`FileIdKey`).
15. Revise `docs/ARCHITECTURE.md` §7 (`QA` §5) before coding `v0.2.0` `share`/`move` (pre-rename source stability gate, `link_os` same-FS `--force` safety, post-sync re-read digest check, two-phase multi-shard `move`, symlink/`nlink > 1` rules, and pre-mutation rollback WAL).

---

## 3. Running the Independent QA Tests

From `/workspace/modelvault-qa` (on branch `agent/qa`) with `blood 0.0.25`:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood lint
blood test
blood test -k "QA "
```
