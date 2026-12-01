# Saved logs and product regression bindings

These seven cases display preserved Emuera1824+v24 and released PyEmuera 3.0.0 logs. The product regression fixture, configuration and Native history bytes were linked to case-specific survey records. The index identifies the product source ZIP, zipapp and Windows/Linux receipts by SHA-256. The passing product regressions cover the listed behaviors. Historical verdicts record the observed differences at the time of the survey.

The viewer displays standalone carriage returns as `\r`. The evidence links provide the unchanged log bytes. The forced-execution REF checks are separate product follow-ups.

Run `python tools/verify_saved_seven_regressions.py .` from the extracted survey root to check the preserved references offline. Supply `--product-source` to also check the product source ZIP. The index lists the product replay command for each case.
