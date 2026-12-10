"""Replay Survey playlists or inspect their saved evidence."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAYLISTS = ("main", "regression", "syntax", "supplemental")


def record_count(name):
    with (ROOT / "cases" / name).open("rb") as records:
        return sum(1 for line in records if line.strip())


def list_playlists():
    inventory = ROOT / "cases/regression-inventories/index.json"
    builds = json.loads(inventory.read_bytes())["engines"]
    versions = [build["version"] for build in builds.values()]
    regression = {}
    for pin, build in builds.items():
        version = build["version"]
        label = version if versions.count(version) == 1 else f"{version}@{pin}"
        regression[label] = build["count"]
    return {
        "main": {"scenarios": record_count("cases.jsonl")},
        "regression": regression,
        "syntax": {"cases": record_count("syntax.jsonl")},
        "supplemental": {"items": record_count("supplemental-items.jsonl"),
                         "modes": record_count("supplemental-modes.jsonl")},
    }


def show_saved_evidence(playlist, options):
    from survey_suites import load_latest_review05_formal, load_native_playlist_replay, load_preferred_review05

    parser = argparse.ArgumentParser(prog=f'replay_survey.py {playlist} --mode evidence',
                                     description='Inspect a saved review without running an engine.')
    parser.add_argument('--case', action='append', default=[], help='Select a case ID; repeatable')
    args = parser.parse_args(options)
    try:
        formal = load_latest_review05_formal(ROOT) if playlist == 'regression' else None
        if formal is not None:
            replay, rows, ledger = formal, formal['rows'], formal['archive']
        else:
            replay = load_preferred_review05(ROOT)
            if replay is None:
                raise ValueError('Saved review-05 replay is unavailable')
            rows = replay['playlists'][playlist]
            ledger = f"{replay['directory']}/{playlist}.jsonl"
        unknown = dict.fromkeys(case for case in args.case if case not in rows)
        if unknown:
            raise ValueError('No saved result for: ' + ', '.join(unknown))
        selected = dict.fromkeys(args.case)
        if playlist == 'main' and selected:
            from survey_browser.compatibility_records import load

            native = load_native_playlist_replay(ROOT, 'main')
            registered = load(ROOT).presentation()
            followups = {case: [] for case in selected}
            for entry in registered.values():
                for case in entry['related_case_ids']:
                    if case in followups:
                        followups[case].append(entry)
            for case in selected:
                rows[case] = {
                    **rows[case],
                    'native_playlist_replay': native[case],
                    'registered_followups': followups[case],
                }
    except (OSError, ValueError) as exc:
        parser.exit(2, f'{parser.prog}: {exc}\n')
    listed = rows.keys()
    if playlist == 'main':
        listed = [case for case, row in rows.items() if 'supplementary_evidence' in row]
    result = {
        'mode': 'saved_evidence', 'engines_executed': 0,
        'engine_sha256': replay['engine_sha256'],
        'source_zip_sha256': replay['source_zip_sha256'],
        'ledger': ledger,
        'case_count': len(listed),
    }
    if args.case:
        result['cases'] = {case: rows[case] for case in selected}
    else:
        result['case_ids'] = list(listed)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in PLAYLISTS:
        playlist, *options = args
        drivers = ROOT / "harness" / "playlists"
        if playlist == "regression":
            dispatch = argparse.ArgumentParser(add_help=False)
            dispatch.add_argument('--mode', choices=('evidence',))
            mode, remaining = dispatch.parse_known_args(options)
            if mode.mode == 'evidence':
                return show_saved_evidence(playlist, remaining)
            driver = drivers / "regression.py"
            return subprocess.call([sys.executable, "-B", str(driver), *options])
        dispatch = argparse.ArgumentParser(add_help=False)
        dispatch.add_argument("--mode", choices=("compatibility", "native", "versions", "evidence"),
                              default="compatibility")
        mode, remaining = dispatch.parse_known_args(options)
        if mode.mode == "evidence":
            return show_saved_evidence(playlist, remaining)
        if mode.mode == "versions":
            return subprocess.call([sys.executable, "-B", str(drivers / (playlist + ".py")),
                                    "--version-comparison", *remaining])
        driver = drivers / "native_replay.py"
        options = [playlist, "--mode", mode.mode, *remaining]
        return subprocess.call([sys.executable, "-B", str(driver), *options])

    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Use PLAYLIST --engine and --output for a Native-based comparison. "
        "Use --mode native to observe the original executable, --mode versions for version comparison, "
        "or regression for the PyEmuera release suite. Use PLAYLIST --mode evidence to inspect saved results."
    ))
    parser.add_argument("playlist", choices=["list", *PLAYLISTS], nargs="?", default="list")
    parser.add_argument("--json", action="store_true", help="Print machine-readable counts")
    options = parser.parse_args(args)
    inventory = list_playlists()
    if options.json:
        print(json.dumps(inventory))
    else:
        for name, counts in inventory.items():
            print(name.ljust(13) + ", ".join(f"{key}={count}" for key, count in counts.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
