# MACROFUNC01 raw Native load-log recovery (2026-11-25)

This collection recovers the load-time log and the original inputs of MACROFUNC01 (`declaration/#DEFINE`, function-style macro rejection) from the isolated native Emuera run directory of the 2026-11-11 command-coverage survey, `command-coverage-20261111/runs/isolated-native-ef18f413bab14fb689b70d3cbdd310de`, retained as a member of the frozen survey archive (SHA-256 b59b3978...). The recovered files are linked to the public case with minimal changes; the historical verdict `different_scoped` and the existing observation records are unchanged.

## Contents

- `native.log` — a byte-identical copy of the frozen run's original `emuera.log` (170 bytes, UTF-16, SHA-256 1fda50e9...). The three saved lines are `Now Loading...`, the level-2 warning `警告Lv2:Header.ERH:1行目:関数型マクロは宣言できません`, and `ERHの読み込み中にエラーが発生したため処理を終了しました`; no warning records exist beyond these three saved lines.
- `fixture/ERB/Header.ERH` and `fixture/ERB/MACROFUNC01.ERB` — the frozen run's original inputs (SHA-256 cb7f5efa... and 8b7c76af...).
- Configuration — the frozen run's `emuera.config` (SHA-256 f08f478f...) is byte-identical to the published `harness/fixtures/emuera.config`, so the audit reference reuses that same-byte public file.

## probe.json (original not published)

The original probe.json records local user directory paths in its capture_output and is therefore not included in the public candidate. The `probe_record` section of `case-index.json` keeps only the publishable facts: SHA-256 181d8937..., the archive member `command-coverage-20261111/runs/isolated-native-ef18f413bab14fb689b70d3cbdd310de/probe.json`, no input sent, input/exe/config SHA-256 identical before and after, the full-frame BMP (1,401,494 bytes) not retained, and the retained crop (SHA-256 64b1bf0e...) publicly referenced by the function-like macro reference record below.

## Remaining unobserved

Only the natural exit and the exit code remain unobserved; the harness terminated the process after capture. The load-time comparison is already established by the recovered `native.log`, so log retention is not mandatory for the one additional run needed to close this gap.

## References

- Saved observation record: [../saved-case-observations/observations.json](../saved-case-observations/observations.json) (`/records/1064`)
- Function-like macro reference record (crop, pyz stderr): [../legacy226-restored/assets/U0624.json](../legacy226-restored/assets/U0624.json)

[日本語README](README.ja.md)
