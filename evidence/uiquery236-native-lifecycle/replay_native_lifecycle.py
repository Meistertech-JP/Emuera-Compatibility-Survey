"""Capture the paired lifecycle fixtures on an isolated, non-input desktop."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

CIDS = {"expr":"C37","method":"C38"}
PHASES = {"CBGSETG", "CBGSETSPRITE", "CBGSETBMAPG", "CBGSETBUTTONSPRITE",
          "CBGREMOVERANGE", "CBGCLEARBUTTON", "CBGREMOVEBMAP", "CBGCLEAR"}
G = "evidence/graphics-38-cases-20261117"


def digest(raw):
    return sha256(raw).hexdigest()


def derive(raw, color, positive):
    source = raw.decode("utf-8-sig").replace("\r\n", "\n")
    lines = []
    stages = []
    # Preserve the original commands and restore RESULT across the owned-editor pauses.
    for line in source.splitlines():
        if positive:
            if "CBGSETG" in line and "93236,11,12,1" in line:
                line = line.replace("93236,11,12,1", "93236,11,-12,1")
            if "CBGSETSPRITE" in line and '"s236",11,12,-1' in line:
                line = line.replace('"s236",11,12,-1', '"s236",21,-12,-1')
            if "CBGSETBMAPG" in line:
                line = line.replace("93236", "93237")
            line = line.replace('"s236","s236",11,12,2', '"s236","s236hover",0,0,2')
        lines.append(line)
        if positive and line == "PRINTFORML SETUP236 S={V}":
            lines.extend(["LOCAL:8=GCREATE(93237,4,3)", "LOCAL:8=GCLEAR(93237,0xFF000001)",
                          "LOCAL:8=GCREATE(93238,4,3)", "LOCAL:8=GCLEAR(93238,0xFFFF00FF)",
                          'LOCAL:8=SPRITECREATE("s236hover",93238,0,0,4,3)'])
        if (color or positive) and line == "PRINTFORML SETUP236 G={V}":
            lines.append("LOCAL:8=GCLEAR(93236,0xFF00FF00)")
        if line.startswith("PRINTFORML STEP236 "):
            command = line.split()[2]
            assert command in PHASES
            marker = "CAPTURE236_" + command
            stages.append(marker)
            lines.extend(["LOCAL:9=RESULT", "PRINTL "+marker, "OUTPUTLOG"])
            if positive and command == "CBGREMOVERANGE":
                lines.extend(["INPUTMOUSEKEY", "PRINTFORML CTRL236_CLICK={RESULT:0},{RESULT:1},{RESULT:2},{RESULT:3},{RESULT:4}",
                              "PRINTL CTRL236_CLICK_DONE", "OUTPUTLOG"])
            lines.extend(["INPUT", "RESULT=LOCAL:9"])
    assert len(stages) == 8
    # LOCAL:9 is within the default local array and does not affect the case observables.
    return ("\r\n".join(lines)+"\r\n").encode("utf-8-sig"), stages


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("survey_zip",type=Path)
    parser.add_argument("native_zip",type=Path)
    parser.add_argument("lock",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--color",action="store_true")
    parser.add_argument("--positive",action="store_true")
    args=parser.parse_args()
    sys.path.insert(0,str(args.root.resolve()/"harness"))
    import harness
    import native
    from replay_graphics_phases import observe
    from replay_native_image_button import observe as observe_click

    def observe_case(*owned):
        if not args.positive:
            return observe(*owned, work, stages)
        before = observe(*owned, work, stages[:4])
        click = observe_click(*owned, work, (stages[4], "CTRL236_CLICK_DONE", "CTRL236_CLICK="))
        after = observe(*owned, work, ["CTRL236_CLICK_DONE", *stages[5:]])
        return {"before": before, "click": click, "after": after}

    def native_running():
        # Use the exact process name so a failed WMI query cannot be mistaken for absence.
        command = """$p=@(Get-Process | Where-Object ProcessName -eq 'Emuera1824+v24'); Write-Output $p.Count"""
        reply = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            check=True, capture_output=True, text=True, timeout=15,
        )
        return int(reply.stdout.strip()) > 0

    with ZipFile(args.native_zip) as z:
        n,=[n for n in z.namelist() if n.endswith("/Emuera1824+v24.exe")]
        engine=z.read(n)
    assert digest(engine)==harness.NATIVE_SHA
    args.out.mkdir()
    with harness.shared_lock(args.lock) as nonce, ZipFile(args.survey_zip) as archive:
        if native_running():
            raise RuntimeError("Emuera process detected outside the run")
        index=json.loads(archive.read(G+"/cases.json"))["cases"]
        indexes={r["case_id"]:r for r in index}
        for form,number in CIDS.items():
            cid="UIQUERY236_lifecycle-"+form
            item=indexes[cid]
            refs=item["original"]
            assert all(refs[p]["path"].startswith("cases/"+number+"/original/") for p in ("fixture","config"))
            work=args.out/form
            (work/"CSV").mkdir(parents=True)
            (work/"ERB").mkdir()
            raw=archive.read(G+"/"+refs["fixture"]["path"])
            config=archive.read(G+"/"+refs["config"]["path"])
            assert digest(raw)==refs["fixture"]["sha256"] and digest(config)==refs["config"]["sha256"]
            derivative,stages=derive(raw,args.color,args.positive)
            (work/"ERB/SEARCHBOUND01.ERB").write_bytes(derivative)
            (work/"emuera.config").write_bytes(config)
            exe=work/"Emuera1824+v24.exe"
            exe.write_bytes(engine)
            harness.check_lock(args.lock,nonce)
            result=native.run(exe,work,timeout=2,observe=observe_case)
            harness.check_lock(args.lock,nonce)
            saved=(work/"emuera.log").read_bytes()
            rows=[line for line in saved.decode("utf-16").splitlines() if line.startswith(("SETUP236","STEP236","OBS236","DONE236"))]
            assert rows==refs["native_raw_selected_readback"]
            result.update(case=cid,original_sha256=digest(raw),derivative_sha256=digest(derivative),
                          config_sha256=digest(config),engine_sha256=digest(engine),colored_control=args.color, positive_control=args.positive,
                          matching_native_returns=rows)
            (work/"result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
            if args.positive:
                print(cid, json.dumps(result["observation"],ensure_ascii=False), flush=True)
            else:
                print(cid,[(phase["marker"],phase["counts"].get("green_pixels")) for phase in result["observation"]["phases"]],flush=True)
        if native_running():
            raise RuntimeError("Emuera process detected outside the run")


if __name__=="__main__":
    main()
