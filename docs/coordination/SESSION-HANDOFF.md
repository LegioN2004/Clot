# Session Handoff (`docs/coordination/SESSION-HANDOFF.md`)

- **Coordinator Run / Session ID:** `250ba815-1747-46a5-af9f-724d31c816c8`
- **State:** `READY_FOR_QA`
- **Active Milestone:** Clot `v0.4.0` ("Native Desktop GUI — Blood UI") on `feature/desktop-gui`
- **Latest Builder Code Candidate SHA:** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Current SHA Under Next QA Review:** `340d9024b92b31096301f663f0fbb633dc5f7efe`
- **Previous SHA Reviewed by QA:** `f4caf0272c4c22279cec1f28fbaff1a41d8c4d1f` (Linux `x86_64` **`PASS`** across BUILD/LAUNCH/INTERACTIVE; `QA-069`–`QA-084` & `QA-086` `CLOSED`; `QA-085` awaiting Windows CI; new LOW `QA-087`–`QA-089`)
- **Latest QA Report / Test SHA:** `local agent/qa` @ `84d6cc2055f48fecf5386296d68ebe165cadad8b` (local-only; HTTP `403` blocked pushing `agent/qa` too)
- **Pinned Toolchain:** `blood 0.0.25 (store vintage #e480e909)` (`workspace.blood`, `phase0/package.blood`)
- **Locked Deps:** `11` deps @ `427981f4d5a5` (`refs/tags/v0.0.25`) + `ui.desktop` (`.Git`) @ `e6c42ddbd5820fa8d3daaee6bb52e6c50f60bdd3` (`blake3:16269c3a421ec17049816d4bd6a258ebb2c771ad6d921a6704d0e51383e93707`)

## Round 3 Summary (`340d9024b92b31096301f663f0fbb633dc5f7efe`)

- **`QA-087` (LOW):** `Models` `VList` row height raised (`MODEL_ROW_HEIGHT_PT=82.0`, row `76.0pt`, `MODEL_LIST_VIEW_HEIGHT_PT=480.0`) + UTF-8-boundary `middle_truncate_path` (`72` bytes, preserving basename).
- **`QA-088` (LOW):** `h: .Fill` flexible scroll/list containers across all tabs, bordered rounded `draw_bordered_field` contrast wrappers on all `v.field` inputs, and `format_share_reason_gui` rewriting CLI dry-run flag text to `"preview — click Apply Share to execute"`.
- **`QA-089` (LOW):** `charge_saved_bytes` + `Set<FileIdKey>` tracking in `src/migrate.blood` `run_share` (dry-run & apply) prevents hard-linked duplicate double-counting.
- **Gates:** `check` (`ok`), `lint clot` (`0` err/warn, `7` pre-existing advice), `lint clot_desktop` (`ok: 0 lint findings`), `blood test --timeout 120` (`86/86`, `9` cached), VM (`3/3`), `phase0` (`19/19`, `0` lint), `target/clot` (`2,730,400` B, `libc.so.6` only), `target/clot-desktop` (`3,528,408` B via `wgpu-clang`, `--version`/`--help` `rc=0`, headless `rc=2`, live `Xvfb :99` `1140x760` window `rc=124`, `0` stderr).

## Next Role Actions

- **QA (Round 3 quick final check):** Confirm `QA-087`–`QA-089` in live `Xvfb :99` screenshots (`Models` 1140x760 & 800x540, `Storage`, `Operations`, `Settings`) and `QA-089` regression test.
- **User / Coordinator:** Resolve git push HTTP `403` (`ModelVault.git` / `Clot.git`) so `feature/desktop-gui` and `agent/qa` reach GitHub and trigger live `windows-latest` CI for `QA-085` Option 1.

## Role State & Reference Links

- Builder state: [`docs/coordination/BUILDER-STATE.md`](BUILDER-STATE.md)
- Product QA handoff: [`docs/HANDOFF.md`](../HANDOFF.md)
- Progress & gates log: [`docs/PROGRESS.md`](../PROGRESS.md)
- Research log: [`docs/BLOOD-RESEARCH.md`](../BLOOD-RESEARCH.md) (§5.2, §5.4)
- QA branch artifacts (external read-only): `local agent/qa` @ `84d6cc2055f48fecf5386296d68ebe165cadad8b`

## Deferred Workstreams (`v0.5.0+`)

- `ADR-010` / Issue `#3` disk-space subprocess replacement
- `ADR-009` downloads & inference benchmarks
- `QA-024` CoW extent accounting (`logical_upper_bound`)
- Full Blood `v0.0.29+` migration (once upstream releases `#13413`) to drop `.Git` override on `ui.desktop`

## Local-Only Work Status

- All Round 1–3 commits on `feature/desktop-gui` are **local-only** ahead of `origin/feature/desktop-gui` (`9b972f0`) due to HTTP `403` on `git push` (not bypassed).
- `$HOME/.local/wgpu-native`, `$HOME/.cache/blood-builder`, `$HOME/.cache/blood-builder-p0`, and gitignored `target/{clot,clot-desktop,clot-desktop-wgpu}` reside locally.
