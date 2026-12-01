# Print waits and character-array comparisons

Six print-wait case excerpts show text, state and HTML markers around wait release from two saved Native histories and the PyEmuera 3.0.0 history and CLI streams. Native uses Return and the CLI tape supplies LF. Comparison omits log-save banners and the CLI prompt prefix from the after-wait marker. Excerpts preserve the recorded lines.

Four character-array cases show ordered markers from Native Emuera, PyEmuera 3.0.0 and the earlier 3.1.0.dev1 replay identified by its hash. The original public invocation did not record input hashes. A later replay used the Native-pinned inputs and reproduced the saved public outputs. Natural Native process exit was outside the recording scope.

Run `python tools/verify_wait_and_array.py PATH_TO_SURVEY_ZIP` from the extracted survey to recheck stored evidence without launching either engine.
