# Phase 2 CLI replays

[日本語](README.ja.md)

The case index describes 12 archived comparisons that used an Emuera output crop. On Windows, replay the PyEmuera side with the public 3.0.0 archive. The runner checks the engine, fixture, input and archived output hashes, then compares stdout bytes, the stderr hash and exit status.

Run from the repository root:

```powershell
python -B harness/replay_phase2_crops.py --pyz <path-to-public-PyEmuera-3.0.0.pyz>
```

Add `--case CHARASTATE01` to select one case. The Native results are the archived [output crops](../phase2-crop-comparisons/index.json). The replay runs only PyEmuera.
