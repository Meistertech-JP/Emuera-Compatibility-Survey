"""Recheck the case-specific conditions against the archived source evidence."""
from collections import Counter
from hashlib import sha256
import json,re,sys
from zipfile import ZipFile
from pathlib import Path

GROUP="evidence/original-run-conditions/"
with ZipFile(Path(sys.argv[1])) as z:
    manifest={x["path"]:x for x in json.loads(z.read("manifests/public-file-set.json"))["files"]}
    doc=z.read(GROUP+"index.json")
    cases=json.loads(doc)["cases"]
    scenario={r["case_id"]:r["scenario_verdict"] for r in json.loads(z.read("results/survey.json"))["main_scenarios"]}
    browser=z.read("docs/survey-browser.html")
    data=json.loads(re.search(rb'<script id="data" type="application/json">(.*?)</script>',browser,re.S)[1])["scenarios"]
    panels={row["i"]:[link for link in row["rawEvidence"]["supplemental_links"] if link.get("path")==GROUP+"index.json"]
            for row in data if row["i"] in cases}
    assert panels.keys()==cases.keys()
    scope=Counter()
    for cid,row in cases.items():
        assert row["historical_verdict"]==scenario[cid]
        panel,=panels[cid]
        assert panel["preview"]==row["preview"] and panel["observation_files"]==row["files"]
        assert panel["sha256"]==sha256(doc).hexdigest() and panel["record_pointer"]=="/cases/"+cid
        files={}
        for ref in row["files"]:
            raw=z.read(ref["path"])
            assert sha256(raw).hexdigest()==ref["sha256"]==manifest[ref["path"]]["sha256"]
            assert len(raw)==ref["bytes"]
            files[ref["label"]]=raw
        family=row["family"]
        scope[family]+=1
        obs=row["observation"]
        if family=="print_wait":
            assert b"AFTER_PRINTVW" in files["Both CLI versions · Enter · stdout"]
            assert b"AFTER_PRINTVW" not in files["Both CLI versions · EOF · stdout"]
            assert b"E_INPUT_EOF" in files["Both CLI versions · EOF · stderr"]
            assert all(r["enter"]["exit"]==0 and r["eof"]["exit"]==1 for r in obs["runs"].values())
        elif family=="unsupported_variable_io":
            assert obs["exit"]==1 and obs["stop_line"]==15
            assert b":15: E_SOURCE_UNIMPLEMENTED:" in files["Public and current CLI · stderr"]
            assert "15行目でエラー" in files["Native output log"].decode("utf-16")
        elif family=="array_original_host_conditions":
            assert obs["original_public_exit_code"]==1
            assert "emuera.config" not in obs["original_public_archive_member_inventory"]
            assert files["Replayed 3.0.0 stdout"]==files["PyEmuera 3.0.0 stdout"]
            assert files["Replayed 3.0.0 stderr"]==files["PyEmuera 3.0.0 stderr"]
        else:
            raise ValueError(family)
    assert scope=={"print_wait":1,"unsupported_variable_io":2,"array_original_host_conditions":20}
    print(json.dumps(scope))

