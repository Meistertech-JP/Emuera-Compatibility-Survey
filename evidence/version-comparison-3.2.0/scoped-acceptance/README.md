# PyEmuera 3.2.0 viewport assets and GUI status correction

[日本語](README.ja.md)

The distributed zipapp SHA-256 is `5206bbd71de1d4c10fa2d7a091d0136f0bf3b21bacc041c5618450d325f55cfa`. The runtime ZIP is `34ca650999dbd2de9e1f5ed97d3892343e86765936f052c3356daf75279b0694` and the source ZIP is `73b48c9fb7a76ab2bafe8553afc4ef564be5ea6dfe10d0737d9e2119ad5cdb6d`. The formal replay restores all 4,058 shipped source members and selects 4,098 release IDs. Another 22 IDs belong to the characterization suite.

The reference GUI requests `asset_scope=viewport` on v2 attachment. Existing clients that omit the option retain `all`. The distributed build also handles inline sprites that disappear during layout. A separate viewer exposes complete status messages and diagnostics.

Main (2,898 cases under 2,301 conditions and six controls), grammar (114 cases) and supplemental (16 items, 83 modes) retain the full observations on `2747acdd6dc15bd4081c2a66c6bef67c40e62cd5be187631e14047d8ddbf00e2`. None of their launch arguments selects JSONL v2. Of 167 zipapp members, only four v2 modules changed between those builds.

The intermediate core `650b271ba4826222ef8f92a106331f95d370a04d5fa1cd3371b4846d87e0e0af` ran all 4,098 formal IDs. PASS / SKIP / FAIL / ERROR counts were 4089 / 8 / 0 / 1. The ledger was imported from the product runner. Two v2 modules handling inline sprites changed afterwards. One case errored after the GUI input: strict replay expected asset.created for message 14 and received host.request (font.measure). A later serial comparison used identical GUI and test files, with one attempt per engine: PASS on 650b and PASS on 5206.

On the distribution zipapp, 63 distinct formal IDs passed: 46 related tests, 16 diagnostics and native-window tests from the frozen archives, and a separate window follow-up for the intermediate core exception. Five independent viewport probes also passed. The five probes are outside the 4,098 formal IDs. Status measurements covered three window sizes in each language. Natural geometry stayed at 737×440 with long messages. Eighteen complete-text and copy checks were recorded. The status tests used `2747acdd…` and GUI files whose hashes match the distributed source.

- The click route traversed eight story pages with 20 accepted pointer inputs. Ordinary playback, the skip and the following action were observed, with 0 diagnostics.
- The space route traversed eight story pages with 19 accepted pointer inputs. Ordinary playback, the skip and the following action were observed, with 0 diagnostics.

Native-window timing used A for the bundled prototype and B for the frozen reference GUI, in A1, B1, B2, A2 order. Input to the first matching sampled screen took A1 861 ms, B1 2809 ms, B2 3022 ms, A2 925 ms for dialogue pages 1–2 and A1 2677 ms, B1 14569 ms, B2 14171 ms, A2 2756 ms for battle turns 1–2. Each host ran twice. Screen samples were taken at intervals of at least 45 ms.

[CLI code, arguments and evidence hashes](cli-inheritance.json) · [Earlier full playlists](../final-candidate/summary.json) · [Five initial exceptions and their follow-ups](../final-candidate/initial-failures.json) · [Viewport tests](viewport-related.log) · [Status measurements](status-geometry.json) · [Frozen runs by formal ID](frozen-product-runs.json) · [Intermediate core ledger](core-regression.jsonl) · [Core totals and exceptions](core-regression-summary.json) · [Distribution measurements](results.jsonl) · [Serial window comparison on both builds](window-replay-pair.json) · [Performance conditions and measurements](performance.json) · [battle-click](battle-click.json) · [battle-space](battle-space.json)
