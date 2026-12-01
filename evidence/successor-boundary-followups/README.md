# Successor comparisons and stop positions

The comparison panels show retained Emuera1824+v24 and public PyEmuera 3.0.0 outputs alongside a PyEmuera 3.1.0.dev1 candidate replay using the same inputs. The original CONVERT and Unicode attempts remain blocked. The usable observations belong to separate successor cases. The SAVEVAR and LOADVAR cases establish where execution stops. The 20 planned post-command observations remain unreached.

Verify the retained evidence from the extracted survey root.

```console
python -B evidence/successor-boundary-followups/verify.py
```

To replay the candidate, stage each file under the name in the index's `inputs` in a temporary variant directory and create an empty `CSV/`. Use the pyz with the SHA-256 in the index, run `python PYZ --renderer stream --no-wait .` from that directory, and provide empty stdin.
