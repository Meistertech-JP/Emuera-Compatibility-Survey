# Quick start

[日本語](../ja/quickstart.md) · [Overview](../../README.md)

These steps use the files in an extracted distribution. Open the HTML files directly in a browser. Python is needed only for the command-line lookup at the end.

Extract all of Survey 1.4.0. Open the [home page](../../index.html) for the reference and [version history](../../compatibility/release-history.html). Select the 3.6.0 public release and Product regression to search 4,461 tests by ID. The measured and public builds have separate SHA-256 values.

## Open the index

Extract the ZIP and open `index.html` at the top of the extracted folder. The page has two sections, Japanese and English. In the English section, follow **Open the reference and saved results for 694 targets**. That opens `docs/survey-browser.html`.

The browser needs JavaScript for the reference. It does not need a local server or a network connection. Markdown files linked from these pages may appear as plain text.

## Search for a command

The reference opens in Japanese. Select **English** at the upper right. The button label is the language you will switch to.

The controls under the title are:

- tabs for Targets, Scenarios, Grammar, Supplemental, Legacy, and Saved execution results
- a search box
- Verdict, Target kind, and Genre lists
- a count such as `1 / 694`

On the Targets tab, type `PRINTW` in the search box. The matching command entry, `command_or_syntax:PRINTW`, moves to the top. The entry separates the command name, its finite-scope verdict, and buttons that jump to related cases.

Open the disclosure **Read usage, expected effects, comparisons, and evidence**. The sections appear in this order: what the command does, syntax and arguments, examples and their expected effects, the recorded Native and PyEmuera comparison, verification requirements, and evidence. An example’s expected effect and a saved execution are different records. The comparison keeps the original finite-scope verdict.

To narrow the whole target list, set Genre to **Display & Output** or Target kind to **Command/syntax**. The count beside the control changes with the selection. **Pin menu** keeps the controls at the top while the list scrolls. Select it again to restore normal scrolling.

## Read a case

From the PRINTW entry, use a related-case button, or switch to the Scenarios tab and search for `PRINTW01`.

`PRINTW01` is a main scenario with the historical verdict `matched_scoped`. Open its saved-results disclosures. For this case they include the input files, Native and PyEmuera output, and links to the comparison record. The coverage line at the top of the reference counts how many of the 2,898 main scenarios have a readable saved result in this page. A case can still have evidence through another link when this page has no directly attached output.

A saved screen capture has an **Pin image** button. The image stays in a side panel, or along the bottom on a narrow window, while you continue reading. **Unpin** returns it to the text. Switching language keeps the pinned image and the open disclosures.

## Compare versions

Open [`compatibility/case-history.html`](../../compatibility/case-history.html) from the index, or directly. Search for `PRINTW01`.

The case page lists the saved condition, observations, and evidence separately for the identified builds. For this case the version index includes saved PyEmuera 3.0.0 and PyEmuera 3.1.0.dev1 runs from `evidence/case-condition-comparisons`. Each run names the build by its SHA-256. The historical verdict remains `matched_scoped`. A later run does not replace that verdict.

The same page distinguishes a saved run, an archived observation, a projection, and a VM replay. Several rows can come from one execution.

## Open an evidence file

On the PRINTW01 card, open **Evidence guides** or an output link. One linked file is:

`evidence/pilot-printw-historical-review/PRINTW01/native-reviewed-observation.txt`

The link is relative to the extracted folder. Opening it shows the retained observation text. The case-evidence lookup also reports its SHA-256, so you can compare the file you opened with the recorded digest. Longer excerpts in the case history link back to the same files.

## Look up the same case from the command line

From the extracted folder, with Python 3.10 or later:

```console
python -B tools/query.py PRINTW01
python -B tools/query.py --case-evidence PRINTW01
```

The first command returns the typed target, the historical verdict, and the evidence collections that mention the case. The second checks the public evidence paths and prints the input and output references with their SHA-256 values. Both print UTF-8 JSON. In Windows PowerShell 5.1, set `[Console]::OutputEncoding` to UTF-8 before sending the output through a pipeline. The [developer guide](developers.md) records the checked output and the options that change the exit code.

## Read current results correctly

The main-scenario page preserves the original verdict. For PyEmuera 3.2.0, recomparison of saved terminal output matched 2,544 of 2,898 cases; 354 were unverified by that route. Separate observations completed the required finite scope for all 2,898. Open the [results guide](results.md) for the distinction and the separate formal regression totals.

The Scenarios tab contains 3,253 entries. It combines 2,898 main scenarios with 355 later registrations outside the original verdicts. For example, search for the main scenario `UIQUERY237_mousex_expr_normal`. Open “Native-based replay on both operating systems”, then “Follow-up comparison and scope” to read how pointer coordinates were checked. [Look up the record from a terminal](../../harness/playlists/README.md)
