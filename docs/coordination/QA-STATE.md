# QA Coordination State (`docs/coordination/QA-STATE.md`)

- **Role:** Independent QA Specialist (`v0.5.0` Slice 3 `#1` — §43)
- **Milestone:** Clot `v0.5.0` Slice 3 (`#1`: Linux Freedesktop packaging & polish)
- **QA Branch:** `agent/qa` (`/home/antigravity/LegioN2004/clot-qa`, prior HEAD `7d0f93137a4b5af11133333435794ff9698f5db8`)
- **Peer Branch:** `feature/v0.5.0` (parent `d6b35ab422173461d707fa9cacca8fe69d451ac9`)
- **Candidate Reviewed (frozen):** `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`
- **Review Worktree:** `/home/antigravity/LegioN2004/clot-review` (detached HEAD at `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`, `target/` cleaned, spotless)
- **CI Run Audited (`73bddb8`):** `https://github.com/LegioN2004/Clot/actions/runs/53264796849` — **`4/4` `success`**
  - `164951701871` Linux `arm64` (`ubuntu-24.04-arm`): **`success`** (`1m 12s`, `91/91`, VM `3/3`, `phase0` `19/19`)
  - `164951701840` Linux `x86_64` (`ubuntu-24.04`): **`success`** (`2m 3s`, `91/91`, VM `3/3`, `phase0` `19/19`, `clot-desktop` headless `rc=2`)
  - `164951701528` Windows `x86_64` (`windows-latest`): **`success`** (`2m 24s`, `QA-050 D:\a\_temp\mv-win-smoke available_bytes=235766685696`, `Windows CLI smoke battery passed`, root `65/91` w/ `26` symlink allowlist, `phase0` `17/19` w/ `2`)
  - `164951701901` macOS `arm64` (`macos-15 APFS`): **`success`** (`2m 37s`, `91/91`, VM `3/3`, `phase0` `19/19`)
- **Verdict:** **`PASS`** — ready for merge / next `v0.5.0` slice.

## Toolchain & Lock Revisions
- **Blood (`0.0.30`):** `blood 0.0.30 (#b47e811c, store vintage #0a10e4f8)` at `$HOME/.blood-0.0.30/bin/blood` (`BLOOD_DB="$HOME/.cache/blood-qa-030"`, `phase0` at `$HOME/.cache/blood-qa-030-p0`)
- **Locked Deps (`package.lock`):** `12` deps @ `c28f09053cb2fdabfd3bd6ee6aa8222ad3614309` (`refs/tags/v0.0.30`), `0` `.Git` overrides
- **FFI Scope (`ADR-010`):** Root `package.blood` declares `1` symbol (`clot_disk_space` in `native/clot_fs_space.c`); `desktop/package.blood` adds `allow_ffi: true` on `clot`; `phase0/` stays zero-FFI.

## Finding Status
- **`QA-069`–`QA-091`:** **`CLOSED`** (zero new defects opened in §43)
- **Non-blocking Informational Notes (§43.5):**
  1. `README.md:19` says `"both QA §42 PASS"` (Slice 1 `c60f792` was QA **§41** `PASS`; Slice 2 `d6b35ab` was QA **§42** `PASS`).
  2. `format_move_error_gui` renders literal ASCII backticks around `` `clot move --break-hardlink` `` in the plain-text GUI error banner.
  3. `desktop-file-validate` is unavailable on host (strict Python Desktop Entry v1.5 spec validator passed instead).

## Evidence Summary (`73bddb8`)
- **Diff Audit (`d6b35ab..73bddb8`):**
  - `packaging/linux/clot-desktop.desktop`: valid v1.5 (`11` keys, `Categories=Utility;System;`, `Keywords=9`, `StartupWMClass=clot-desktop` matches live X11 `res_name=clot-desktop` / `res_class=Clot-desktop`).
  - `packaging/linux/clot.svg`: standalone XML SVG (`128x128`, `viewBox="0 0 128 128"`), zero external refs/scripts/data URIs, `url(#bg)`/`url(#drop)` resolve.
  - `format_move_error_gui` (`desktop/src/{state,worker}.blood`, `desktop/tests/desktop_tests.blood`): rewrites only `src/migrate.blood:2571,2649` hard-link refusal phrases to reference `"Break hard-link"` (`desktop/src/views.blood:520`), preserves `tech_detail` (`move m`) and CLI strings, leaves unrelated errors untouched.
  - `README.md` / `SKILL.md` / `EMLINK_ERRNO` / `clot_fs_space.c`: zero `Zero-Bill` phrasing in `README.md`; accurate `0.0.30` + `ADR-010` live text + historical `v0.4.0`/`v0.3.2` facts + matching Linux install paths; `SKILL.md` left at vendored `v0.0.25` snapshot; `EMLINK_ERRNO = 31` & UTF-8→UTF-16 comments accurate.
- **Local Verification:** `clang -std=c11 -Wall -Wextra -Werror -Wpedantic -Wconversion` (`rc=0`), `blood check` (`rc=0`), `blood lint clot` (`rc=0`, `11` advice), `blood lint clot_desktop` (`rc=0`, `2` advice), `blood test --timeout 120` (`rc=0`, **`91/91`**), `blood test --engine vm -k "(VM)"` (`rc=0`, **`3/3`**), `phase0` (`rc=0`, `0 lint findings`, **`19/19`**), `clot-desktop` (`0.4.0`, `3,618,608` B, headless `rc=2`).
- **Live `Xvfb :99` + Vulkan `llvmpipe`:** `qa/x11_interactive_r6.py` `rc=0` (`0` stdout/stderr, `[hard-linked]`, Move invalidation `banner_diff=0.0545`, `QA-090` scrim, `(restored)`, `WM_DELETE_WINDOW` `rc=0` in `32 ms`), plus targeted cross-FS hard-linked Move preview refusal & `XGetClassHint` probe `rc=0` (visually verified `"Break hard-link"` toggle banner, `DST_EXISTS=False`).

## Platform Coverage (`73bddb8`)
- **Linux `x86_64`:** `BUILD PASS` / `LAUNCH PASS` / `INTERACTIVE TEST PASS` (`Xvfb :99` + `llvmpipe`: `r6` + hard-linked Move refusal + `WM_CLASS`); CI `164951701840` `success` (`91/91`); live KDE/GNOME launcher menu integration & bare-metal Wayland/GPU (`0.0.30`) `NOT TESTED`
- **Linux `arm64`:** CI `164951701871` `success` (`91/91`); live GUI `NOT TESTED`
- **macOS `arm64`:** CI `164951701901` `success` (`91/91`); live GUI `NOT TESTED`
- **Windows `x86_64`:** CI `164951701528` `success` (`65/91` w/ `26` symlink allowlist, `phase0` `17/19` w/ `2`); live GUI `NOT TESTED`
- **`x86_64-apple-darwin`:** `NOT TESTED`

## Hygiene & Push Status
- **Dirty/Untracked in `clot-review`:** none (`target/` removed; spotless at `73bddb8bafe49c36c1757519c9d8dea7cb96f0f5`)
- **Temp Artifacts:** screenshot dirs and Xvfb log removed
- **Push Status:** Committing & pushing §43 update to `origin agent/qa`
