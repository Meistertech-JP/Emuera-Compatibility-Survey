"""Run the 81 preserved CSV, slice and Unicode launch fixtures."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json,os
from pathlib import Path,PurePosixPath
import subprocess,sys
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
GROUP="evidence/remaining-96-20261117/"
PINS={"public":"8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35",
      "candidate":"c038bb8112f30fba6eb6ff530dfbcb589be232487849e445d17e9dd840f4adff"}


def sha(raw):
    return sha256(raw).hexdigest()


def main(archive,public,candidate,output):
    engines={"public":public,"candidate":candidate}
    assert {k:sha(p.read_bytes()) for k,p in engines.items()}==PINS
    output.mkdir()
    env={k:v for k,v in os.environ.items() if k not in {"PYTHONHOME","PYTHONPATH","PYTHONUTF8","PYTHONIOENCODING"}}
    jobs=[]
    with ZipFile(archive) as z:
        manifest={r["path"]:r for r in json.loads(z.read("manifests/public-file-set.json"))["files"]}
        def read(ref):
            name=GROUP+ref["path"]
            raw=z.read(name)
            assert len(raw)==ref["size"]==manifest[name]["size"] and sha(raw)==ref["sha256"]==manifest[name]["sha256"]
            return raw
        index=json.loads(z.read(GROUP+"index.json"))
        types={r["case_id"]:r["group"] for r in index["cases"]}
        assert len(types)==96
        visited=set()
        for batch in index["batches"]:
            bid=batch["batch_id"]
            inputs,selected,receipts=[],[],[]
            lanes={r["mode"]:r for r in batch["modes"]}
            assert set(lanes)=={"native-01","native-02","public-01"}
            for mode in ("native-01","native-02","public-01"):
                lane=lanes[mode]
                receipt=json.loads(read(lane["receipt"]))
                raw=read(lane["raw"])
                sources={r["relative_name"]:read(r) for r in lane["inputs"]}
                pin={n:sha(data) for n,data in sources.items()}
                assert pin==receipt["inputs_before"]==receipt["inputs_after"]
                assert sha(raw)==receipt["selected_raw"]["sha256"] and lane["mode"]==receipt["mode"]
                inputs.append(sources)
                selected.append(raw)
                receipts.append(receipt)
            assert inputs[0]==inputs[1]==inputs[2]
            group,={types[c] for c in batch["case_ids"]}
            assert not (set(batch["case_ids"]) & visited)
            visited.update(batch["case_ids"])
            jobs.append((bid,batch["case_ids"],group,inputs[0],selected,receipts[2]["recorded_returncode"]))
    assert len(jobs)==81 and visited==types.keys()

    def run(job):
        bid,cases,kind,inputs,stored,old_exit=job
        results={}
        for role,engine in engines.items():
            place=output/bid/role
            (place/"CSV").mkdir(parents=True)
            for name,raw in inputs.items():
                rel=PurePosixPath(name)
                assert not rel.is_absolute() and ".." not in rel.parts and ":" not in name and "\\" not in name
                target=place/rel
                target.parent.mkdir(exist_ok=True,parents=True)
                target.write_bytes(raw)
            proc=subprocess.run([sys.executable,"-I","-B",str(engine),".","--debug"],cwd=place,env=env,input=b"",
                                capture_output=True,timeout=20,check=False)
            streams={"stdout":proc.stdout,"stderr":proc.stderr}
            if (log:=place/".pyemuera/logs/emuera.log").is_file():
                streams["history"]=log.read_bytes()
            for key,raw in streams.items():
                (place/(key+".bin")).write_bytes(raw)
            assert all((place/name).read_bytes()==raw for name,raw in inputs.items())
            results[role]={"streams":{key:sha(raw) for key,raw in streams.items()},"exit_code":proc.returncode,
                           "matches_archived_public_output":proc.stdout==stored[2],
                           "matches_archived_public_exit":proc.returncode==old_exit,
                           "history_matches_saved_native":streams.get("history")==stored[0]}
        print(bid,len(cases),kind,results["public"]["matches_archived_public_output"],
              results["candidate"]["history_matches_saved_native"],flush=True)
        return bid,{"cases":cases,"group":kind,"input_sha256":{k:sha(v) for k,v in inputs.items()},
                    "original_native_repeats_equal":stored[0]==stored[1],"saved_streams":[sha(v) for v in stored],
                    "results":results}
    with ThreadPoolExecutor(max_workers=6) as pool:
        trials=dict(pool.map(run,jobs))
    stats=Counter((record["group"],record["results"]["public"]["matches_archived_public_output"],
                   record["results"]["public"]["matches_archived_public_exit"]) for record in trials.values())
    receipt={"survey_sha256":sha(archive.read_bytes()),"pins":PINS,"batches":trials}
    (output/"replay.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print(stats)


if __name__=="__main__":
    assert __debug__
    main(*(Path(p).resolve() for p in sys.argv[1:]))
