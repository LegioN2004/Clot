# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (`v0.5.0` Slice 2 — §42)
- **Milestone:** Clot `v0.5.0` Slice 2 (`ADR-010` / Issue `#3`: `clot_disk_space` C11 shim)
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `29e1a7dae4e4eefaf4842c8b9f0ef174d8ed3c69`)
- **Peer Branch:** `feature/v0.5.0` (parent merge `f692e9b` over `c60f792` + `82c1595`)
- **Candidate Reviewed (frozen):** `d6b35ab422173461d707fa9cacca8fe69d451ac9`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `d6b35ab422173461d707fa9cacca8fe69d451ac9`, `target/` cleaned, spotless)
- **CI Run Audited (`d6b35ab`):** `https://github.com/LegioN2004/Clot/actions/runs/53263989944` — **`4/4` `success`**
  - `164949149094` Linux `arm64` (`ubuntu-24.04-arm`): **`success`** (`1m 1s`, `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2`)
  - `164949149322` Linux `x86_64` (`ubuntu-24.04`): **`success`** (`1m 42s`, `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2`, desktop headless `rc=2`)
  - `164949149339` Windows `x86_64` (`windows-latest`): **`success`** (`2m 41s`, `clot.exe` `0.3.2`, `QA-050 D:\a\_temp\mv-win-smoke available_bytes=235766702080`, `Windows CLI smoke battery passed`, root `64/90` w/ `26` exact symlink allowlist, `phase0` `17/19` w/ `2`)
  - `164949149512` macOS `arm64` (`macos-15 APFS`): **`success`** (`1m 53s`, `90/90`, VM `3/3`, `phase0` `19/19`, `clot` `0.3.2`)
- **Verdict:** **`PASS`** — ready for `v0.5.0` Slice 3 or merge.

## Toolchain & Lock Revisions
- **Blood (`0.0.30`):** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Locked Deps (`package.lock`):** `12` deps @ `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`), `0` `.Git` overrides
- **FFI Scope (`ADR-010`):** Root `package.blood` declares `1` symbol (`clot_disk_space` in `native/clot_fs_space.c`); `desktop/package.blood` adds `allow_ffi: true` on `clot`; `phase0/` stays zero-FFI.

## Finding Status
- **`QA-069`–`QA-091`:** **`CLOSED`** (zero new defects opened in §42)
- **Non-blocking Informational Notes (§42.5):**
  1. `native/clot_fs_space.c:89-93` comment wording ("expansion" vs max UTF-8 byte density `3:1`); bound `4095 * 3 = 12285` is sound and safe (`ERROR_INSUFFICIENT_BUFFER` for ASCII `4096..12285`).
  2. Win32 `GetDiskFreeSpaceExW` edge semantics: regular file returns `ERROR_DIRECTORY`, bare UNC root without trailing `\`, and nonexistent child under `\\?\C:\...` with ancestor `> 260` chars (all fail gracefully to `available: false`; all 4 production call sites pass directories).
  3. Blood `0.0.30` prints `note: test verdict cache disabled for desktop: native link inputs could not be proved`.

## Evidence Summary (`d6b35ab`)
- **Security & Manifest Audit (`c60f792..d6b35ab`):** `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion` `rc=0`; zero heap alloc/globals/process exec; strict NULL/length/embedded-NUL checks; `EINTR` retry; `clot_mul_u64` overflow checks; Win32 `WIN32_LEAN_AND_MEAN`/no `<wchar.h>`/`MB_ERR_INVALID_CHARS`/correct `GetDiskFreeSpaceExW` arg order; zero `std.sys.Process` calls remain in `src/`/`desktop/`/`tests/` (`.Process` confirmed required by `std.sys.Signals.Live` in `std.sig:6391`); `.github/workflows/ci.yml` strict 1:1 `rootAllow` rename.
- **Local Verification:** `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`90/90`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), `clot` release (`0.3.2`, `2,517,456` B, `libc.so.6` only, `nm -D` shows `statvfs@GLIBC_2.2.5` only / zero exec symbols, object `nm -u`: `__errno_location`, `memchr`, `memcpy`, `statvfs`), standalone offline CLI build without `desktop/` (`BLOOD_OFFLINE=1`, `rc=0`, `2,517,456` B, `libc.so.6` only), `clot-desktop` (`0.4.0`, `3,614,512` B, headless `rc=2`).
- **Live Parity vs `df -Pk`:** **`0 B` drift** on `-dir`, `models 日本語 dir`, and `/dev/shm/.../models` (`tmpfs`), plus `doctor --json` nonexistent nested `--index` resolving cleanly on both `overlay` (`80.67 GiB / 97.87 GiB`) and `tmpfs` (`7.81 GiB / 7.81 GiB`).

## Platform Coverage (`d6b35ab`)
- **Linux `x86_64`:** CLI `BUILD PASS` / `storage` & `doctor` parity `PASS`; CI `164949149322` `success`; `clot-desktop` `BUILD PASS` (headless `rc=2`, live GUI `NOT TESTED` at `d6b35ab`)
- **Linux `arm64`:** CI `164949149094` `success` (`90/90`); live GUI `NOT TESTED`
- **macOS `arm64`:** CI `164949149512` `success` (`90/90`); live GUI `NOT TESTED`
- **Windows `x86_64`:** CI `164949149339` `success` (`64/90` w/ `26` symlink allowlist, `QA-050` live `GetDiskFreeSpaceExW` `available_bytes=235766702080`); live GUI & `\\?\`/UNC root tests `NOT TESTED`
- **Bare-metal Linux Wayland/GPU (`0.0.30`) & `x86_64-apple-darwin`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (`target/` removed; spotless at `d6b35ab422173461d707fa9cacca8fe69d451ac9`)
- **Temp Artifacts:** `/tmp/clot-qa-offline-s2` and temp DB removed
- **Push Status:** Committing & pushing §42 update to `origin agent/qa`
