# Reading the log-save notice from ERB

[日本語](README.ja.md)

This fixture adds an ERB readback immediately after saving the log in a CSV string guard scenario. The original replay retains its verdict.

Emuera 1.824+v24 and PyEmuera on Windows and Linux agreed on ten readback markers. The notice obtained from the HTML history contained neither ASCII nor full-width spaces. STRLENS returned 50, and the first reference mark was found at index zero. All three executions took the no-space branch. PyEmuera's terminal display adds spaces after the reference marks, so the original 24 strict display comparisons still record differences. The follow-up covers ERB values for this derived input. [Observations and hashes](summary.json) · [Fixture and original logs](evidence.zip)
