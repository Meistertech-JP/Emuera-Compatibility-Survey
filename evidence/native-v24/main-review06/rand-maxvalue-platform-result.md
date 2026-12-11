# RAND MAXVALUE platform comparison (review06)

## Scope and verdict

The original conditions `RAND_LIVE_PARENT_20261116_EXPR_MAXVALUE` and `RAND_LIVE_PARENT_20261116_METHOD_MAXVALUE` were run with the saved input fixture and startup mode `--debug .` on Windows and in a WHPX Linux guest. Both hosts used the review-05 zipapp, SHA-256 `15eca211905795ea83ad9b5cbb8303e1ded576e5d428d9fb68b5cb41b92fd3e3`. Both returned exit code 0. The RAND helpers, seed and state transfer, and text-file handlers used by these fixtures are unchanged in review-06. The recorded engine identity identifies the executable used in these runs.

Each host stdout confirms `BOUND COUNT=1 VALUE=9223372036854775807`, the corresponding `AFTER_TARGET` and `DONE` markers, and the expected routed result/destination. For each condition and host, `txt00` BEFORE, `txt01` BEFORE_VERIFY, and `txt02` AFTER_RETURN each parsed all 625 RNG slots and matched the exact corresponding original Native raw snapshot by SHA-256; required state fields also match. Original Native logs/snapshots and both host stdout/stderr are included in the archive.

## Per-phase Native raw comparison

| Condition | Phase | Native / Windows / Linux SHA-256 | RNG slots |
|---|---|---|---:|
| EXPR_MAXVALUE | BEFORE | `77270d9a585ba6269de134a99abc38ccb59e857dbf0e0d174cf2a8bf06619860` | 625, exact match |
| EXPR_MAXVALUE | BEFORE_VERIFY | `91f8fe277199a29d6e2a22dfb695b0c1fb9a4d05a0f20aeecf9945d84e163f77` | 625, exact match |
| EXPR_MAXVALUE | AFTER_RETURN | `69250464876075c00b3fdd3ff4399b4bce1a30c70f2a88b613cec2e72ecae3e3` | 625, exact match |
| METHOD_MAXVALUE | BEFORE | `496aeb6c8a1ee8d8dff55683e6b0956c260ba308af3012a7b84f2b70753efb29` | 625, exact match |
| METHOD_MAXVALUE | BEFORE_VERIFY | `9f7324382c05a9ee1e1e95b8ed9a25ef3fb9b79371de188a4ad180b88fd56348` | 625, exact match |
| METHOD_MAXVALUE | AFTER_RETURN | `689abfb40a12001053b8a60ba4c383b5dab5b522581751b0a433859209f7251` | 625, exact match |

## Result values

| Condition | Native and both current hosts |
|---|---|
| EXPR_MAXVALUE | `OUT=3318214320664290314; R=777`; BOUND `9223372036854775807`; exit 0 |
| METHOD_MAXVALUE | `R=3318214320664290314; OUT=888`; BOUND `9223372036854775807`; exit 0 |

Windows and Linux records retain per-run engine/input hashes, raw state snapshots, stdout/stderr, and any emitted outputlog. Linux execution used WHPX with no network; its isolated base image hash is recorded unchanged. Native raw references are under `native/`, and original fixture bytes under `fixtures/`.

This is finite-scope evidence for these two original MAXVALUE conditions. No aggregate survey data or commit was changed.
