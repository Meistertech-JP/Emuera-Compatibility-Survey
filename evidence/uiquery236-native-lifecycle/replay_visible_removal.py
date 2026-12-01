"""Observe visible button-map removal and full background clear in both ERB forms."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile


PHASES = ("REMOVE236_BEFORE", "REMOVE236_MAP", "REMOVE236_CLEAR")
BASE = """@SYSTEM_TITLE
A=GCREATE(94030,100,70)
A=GCLEAR(94030,0xFF00FF00)
A=SPRITECREATE("BC_NORMAL",94030,0,0,100,70)
A=GCREATE(94031,760,480)
A=GCLEAR(94031,0xFF000007)
A=GCREATE(94032,40,30)
A=GCLEAR(94032,0xFFFF0000)
A=CBGSETG(94032,180,-140,1)
PRINTFORML BACKGROUND_SET={A}
A=CBGSETBMAPG(94031)
PRINTFORML MAP_SET={A}
A=CBGSETBUTTONSPRITE(7,"BC_NORMAL","BC_NORMAL",20,-140,2,"test")
PRINTFORML BUTTON_SET={A}
"""


def digest(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fixture(form):
    lines = BASE.splitlines()
    for phase, command in zip(PHASES, (None, "CBGREMOVEBMAP", "CBGCLEAR"), strict=True):
        if command:
            call = f"V={command}()" if form == "expr" else command
            lines.extend(["V=702", "RESULT=701", call,
                          f"PRINTFORML EFFECT236 {command} V={{V}} R={{RESULT}}"])
        lines.extend([f"PRINTL {phase}", "OUTPUTLOG", "INPUT"])
    lines.extend(["PRINTL DONE236_CLEAR", "OUTPUTLOG", "QUIT"])
    return ("\r\n".join(lines) + "\r\n").encode("utf-8-sig")


def verify(result, form, log):
    values = "V=1 R=701" if form == "expr" else "V=702 R=1"
    markers = log.decode("utf-16").splitlines()
    expected = ["BACKGROUND_SET=1", "MAP_SET=1", "BUTTON_SET=1", PHASES[0],
                f"EFFECT236 CBGREMOVEBMAP {values}", PHASES[1],
                f"EFFECT236 CBGCLEAR {values}", PHASES[2], "DONE236_CLEAR"]
    require([line for line in markers if line in expected] == expected, f"{form}: unexpected log")
    first, removed, cleared = result["observation"]["phases"]
    counts = [phase["counts"] for phase in (first, removed, cleared)]
    require(counts[0]["red_pixels"] == counts[1]["red_pixels"] == 1200
            and counts[0]["red_bbox_xyxy_inclusive"] == counts[1]["red_bbox_xyxy_inclusive"],
            f"{form}: red background changed after map removal")
    require(0 < counts[1]["green_pixels"] < counts[0]["green_pixels"] == 7000,
            f"{form}: unexpected green button pixels")
    require(counts[2] == {"red_pixels": 0, "green_pixels": 0},
            f"{form}: full clear left visible fixture colors")
    require(result["desktop_closed"], f"{form}: desktop close not confirmed")
    return counts


def native_running():
    command = "@(Get-Process | Where-Object ProcessName -eq 'Emuera1824+v24').Count"
    reply = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        check=True, capture_output=True, text=True, timeout=15,
    )
    return int(reply.stdout.strip()) != 0


def verify_archive(harness_dir, evidence):
    sys.path.insert(0, str(harness_dir))
    from replay_graphics_phases import color_counts

    with ZipFile(evidence) as archive:
        case_files = {"result.json", "emuera.log", "emuera.config", "ERB/SEARCHBOUND01.ERB"}
        case_files.update(f"{phase.lower()}.{suffix}" for phase in PHASES for suffix in ("bmp", "log"))
        expected = {f"{form}/{name}" for form in ("expr", "method") for name in case_files}
        require(len(archive.namelist()) == len(expected) and set(archive.namelist()) == expected,
                "Unexpected, missing, or duplicate observation archive members")
        require(archive.testzip() is None, "Observation archive CRC failed")
        for form in ("expr", "method"):
            def read(name):
                return archive.read(f"{form}/{name}")

            receipt = json.loads(read("result.json"))
            log = read("emuera.log")
            require(receipt["case"] == f"UIQUERY236_lifecycle-{form}"
                    and digest(log) == receipt["log_sha256"], f"{form}: inconsistent observation receipt")
            erb = read("ERB/SEARCHBOUND01.ERB")
            require(erb == fixture(form) and digest(erb) == receipt["observation_fixture_sha256"],
                    f"{form}: fixture does not match")
            require(digest(read("emuera.config")) == receipt["config_sha256"],
                    f"{form}: configuration does not match")
            phases = receipt["observation"]["phases"]
            require(tuple(row["marker"] for row in phases) == PHASES, f"{form}: phase order changed")
            for phase in phases:
                stem = phase["marker"].lower()
                crop = read(stem + ".bmp")
                stage_log = read(stem + ".log")
                require(phase["crop"] == stem + ".bmp" and digest(crop) == phase["crop_sha256"]
                        and color_counts(crop) == phase["counts"], f"{form}: inconsistent crop at {stem}")
                require(digest(stage_log) == phase["log_sha256"]
                        and phase["marker"] in stage_log.decode("utf-16").splitlines(),
                        f"{form}: inconsistent phase log at {stem}")
            print(receipt["case"], verify(receipt, form, log))


def main():
    parser = ArgumentParser(description=__doc__)
    for name in ("survey_root", "survey_zip", "native_zip", "lock_dir", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    harness_dir = args.survey_root.resolve() / "harness"
    sys.path.insert(0, str(harness_dir))
    import harness
    import native
    from replay_graphics_phases import observe

    with ZipFile(args.native_zip) as archive:
        member, = (name for name in archive.namelist() if name.endswith("/Emuera1824+v24.exe"))
        native_bytes = archive.read(member)
    require(digest(native_bytes) == harness.NATIVE_SHA, "Native executable does not match the pinned build")
    with ZipFile(args.survey_zip) as archive:
        for name in ("harness.py", "core.py", "native.py", "validator.py", "audit.py",
                     "replay_graphics_phases.py", "capture_crop.py"):
            require((harness_dir / name).read_bytes() == archive.read(f"harness/{name}"),
                    f"Published harness differs: {name}")
        group = "evidence/graphics-38-cases-20261117"
        register = json.loads(archive.read(f"{group}/cases.json"))["cases"]
        source = {row["case_id"]: row["original"] for row in register}
        with harness.shared_lock(args.lock_dir) as nonce:
            require(not native_running(), "An Emuera process is already running")
            args.output.mkdir()
            for form in ("expr", "method"):
                case_id = f"UIQUERY236_lifecycle-{form}"
                ref = source[case_id]["config"]
                config = archive.read(f"{group}/{ref['path']}")
                require(digest(config) == ref["sha256"] == harness.CONFIG_SHA,
                        f"{case_id}: configuration does not match the original fixture")
                stage = args.output / form
                (stage / "ERB").mkdir(parents=True)
                (stage / "CSV").mkdir()
                exe = stage / "Emuera1824+v24.exe"
                source_file = stage / "ERB/SEARCHBOUND01.ERB"
                config_file = stage / "emuera.config"
                erb = fixture(form)
                for path, raw in [(exe, native_bytes), (source_file, erb), (config_file, config)]:
                    path.write_bytes(raw)
                harness.check_lock(args.lock_dir, nonce)
                result = native.run(exe, stage, timeout=4, observe=lambda *own: observe(*own, stage, PHASES))
                harness.check_lock(args.lock_dir, nonce)
                require(source_file.read_bytes() == erb and config_file.read_bytes() == config,
                        f"{case_id}: input changed during the run")
                log = (stage / "emuera.log").read_bytes()
                result.update(case=case_id, observation_fixture_sha256=digest(erb),
                              original_fixture_sha256=source[case_id]["fixture"]["sha256"],
                              engine_sha256=digest(native_bytes), config_sha256=digest(config),
                              log_sha256=digest(log))
                (stage / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
                print(case_id, verify(result, form, log), flush=True)
            require(not native_running(), "An Emuera process remains after the run")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check-archive"]:
        parser = ArgumentParser(description="Verify the saved fixture, logs and cropped graphics.")
        parser.add_argument("--check-archive", type=Path, required=True)
        parser.add_argument("survey_root", type=Path)
        args = parser.parse_args()
        verify_archive(args.survey_root.resolve() / "harness", args.check_archive)
    else:
        main()
