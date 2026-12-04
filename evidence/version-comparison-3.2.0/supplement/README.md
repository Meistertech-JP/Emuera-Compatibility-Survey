# Supplemental modes and graphical follow-ups

[日本語（項目別・画面別の比較表）](README.ja.md) · [Item register](items.json) · [Mode receipts](supplemental-modes.jsonl) · [GUI receipts](gui-cases.jsonl)

On 3 December 2026 both pinned PyEmuera builds ran all **83 registered supplemental modes** on Windows, CPython 3.12.10. Each build returned exit code 0 in 55 modes and 1 in 28. Exit codes and stderr bytes agreed in all 83 pairs. Stdout matched byte for byte in 64 pairs. The other 19 printed their respective working directories during analysis. Replacing just those directory names with `{game}` gave identical stdout in all 83 pairs. [Timings and binary identities](summary.json)

## Inputs and observable results

The 16 items comprise 12 with executable modes and four without a separate mode in the survey. The latter cover registration routing, registration names, a main-ledger active-key condition and an evidence crosswalk. The register records 52 normal modes, 23 analysis modes and eight label modes with no phase entry. Labels used the normal CLI. The item register lists every original ID and its associated modes. The version-specific receipts include command arguments, input hashes and the original finite survey verdict. [Survey register](../../../results/survey.json) · [16 items](items.json) · [83 modes](supplemental-modes.jsonl)

All 278 input-file references (94 distinct byte sequences) matched their frozen lengths and SHA-256 digests. Published label fixtures, preserved source bytes and original fixture-authoring definitions provided the inputs. The last two rename timing conditions used reconstructed files checked against the same frozen digests. Both builds printed `<JOINED_ONLY>` for the physical key and `<[[Pro be]]>` for the key split over two physical lines. [Verified original inputs](fixtures.zip)

Nineteen analysis modes wrote matching `Analysis.log` contents after the directory substitution. Four stopped with `E_MACRO: Recursive macro expansion` before creating the log. Thirty-seven normal runs per build produced output history. Their latest logs and all 76 ordered snapshots matched byte for byte across builds. Timestamped filenames were excluded. Each stream and analysis-log record gives its original on-disk digest plus the digest and ZIP member of the published bytes. The ZIP uses content-addressed members and deduplicates identical bytes. [Streams, logs and screenshots](observations.zip)

## Graphical observations outside the main register

The 3.2.0 candidate ran nine original graphical fixtures in the reference Tk client shipped in its runtime ZIP. Fifteen trials reached their input waits. Each mapped Windows canvas was captured at the GUI phase documented in the receipts. The six multi-stage, input and animation conditions ran twice each. Color counts use a 700 × 320 crop aligned to the lower left of the 760 × 461 canvas. Pointer input was a Tk event delivered to that widget. The Windows desktop was isolated and never switched into view. [Original fixtures and native observations](../../graphics-gui-observations-20261117/README.md) · [New trials and images](gui-cases.jsonl)

- The CBG image showed 512 red pixels. The painted sprite showed 6,000 red and 13,200 blue. The drawing/copy/mask fixture displayed red, green and blue regions, and the four internal sample values agreed with the stored native trace.
- The background-clear fixture changed from red and green to green only, then to neither. The button remained green after its map was removed and disappeared when cleared. The exact green-pixel counts differed from native in intermediate stages. The sprite's left edge moved from 20 to 50 to 25 pixels in both records. [Native phase receipts](../../graphics-gui-phases-20261125/README.md)
- Hover changed green to magenta. Clicking the center at (69,285) left ordinary integer input waiting for three seconds. Entering 23 and pressing Return reached the next input. The same click during mouse-key input returned `1,1048576,69,-176,7` and advanced. During the animation wait, both trials showed alternating groups of five cyan and five yellow samples, ending with five cyan samples. The sampling interval was about 0.2 seconds. The exact transition instants are unresolved. [Native input, control and animation receipts](../../graphics-interaction-20261126/README.md)

3.1.0 rejected the v2 launch option with exit code 2 for each fixture. A same-client pixel or click comparison between 3.1.0 and 3.2.0 is unavailable. In a separate normal CLI control, exit codes and both streams agreed for all nine pairs. Eight reported `E_UNSUPPORTED` for graphics-host operations and one sprite-position fixture exited 0. Earlier Emuera1824+v24 observations remain historical. The new Tk trials exited 0 when closed after observation. [Per-fixture controls and launch errors](gui-cases.jsonl)

## Verification and replay

Replaying from the published inputs in a fresh directory reproduced all 166 supplemental executions, 18 CLI controls, nine 3.1.0 option checks and 15 Tk trials. The complete canvas RGB matched the initial run at all 87 sampled phases. Each run saved PNGs at 47 of those phases. [Replay check](replay-check.json)

Summed process times for the 83 modes were 34.369 s (3.1.0) and 34.809 s (3.2.0). The nine CLI controls took 3.999 s and 4.127 s respectively. The nine 3.1.0 option checks took 2.531 s. The fifteen 3.2.0 graphical trials took 31.734 s including startup, observation waits and cleanup. These are elapsed times for this verification run. [Measurement groups](summary.json)

From this directory, use the first command to check the evidence offline. For replay, use Windows, Python 3.12 with Tk, both pinned executables, the matching 3.2.0 runtime ZIP and a new output directory. Add `--only cli` for command-line runs. The scripts stage separate working copies for each build.

```console
python -B -S verify_record.py
python -B -S replay.py --engine310 path/to/3.1.0/PyEmuera.pyz --engine320 path/to/3.2.0/PyEmuera.pyz --runtime-zip path/to/PyEmuera-3.2.0-runtime.zip --output replay-output
```


A source-level follow-up repeated the three button-clear phases and measured the text overlap inside the green rectangle. [Corrected source and earlier observations](gui-button-clear-followup/README.md)
