"""Replay saved REF/REFBYNAME parse boundaries and the CALL controls on Windows."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

INDEX = 'evidence/refcommand-parser-boundary/index.json'
SOURCES = 'evidence/refcommand210-observed-historical/'
CHECKER = 'evidence/refcommand-parser-boundary/check_refcommand.py'
HELPER = 'evidence/scoped-cli-current-103/replay.py'
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
CANDIDATE = '886fe18bcaeaf3698ac1588616035091d17f634a53290674e0ee11cd95591482'
CURRENT = '1c0c42de6877bc98a4a338b0635a334101068b71354ba1e604ec03af46226819'


def sha(raw):
    return sha256(raw).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def logical_name(archived):
    name = Path(archived).name
    if name == 'SEARCHBOUND01.ERB':
        return 'ERB/SEARCHBOUND01.ERB'
    if name.startswith('REF210-') and name.endswith('.ERH'):
        return 'ERB/REF210.ERH'
    if name.startswith('emuera-') and name.endswith('.config'):
        return 'emuera.config'
    raise ValueError(f'Unknown archived fixture name: {name}')


def run(args):
    require(sys.platform == 'win32', 'The stored CLI receipts use Windows.')
    survey = args.survey.resolve(strict=True)
    pyz = args.pyz.resolve(strict=True)
    pin = sha(pyz.read_bytes())
    require(pin in (PUBLIC, CANDIDATE, CURRENT), 'Unrecognized PyEmuera build')
    require(sha(survey.read_bytes()) == args.survey_sha256.lower(), 'Survey SHA-256 mismatch')
    if args.lock_dir:
        require(args.lock_dir.is_dir(), 'Missing shared lock directory')
        require(not any((args.lock_dir / n).exists() for n in ('MEASURE_LOCK.json','NATIVE_LOCK.json')),
                'Native or measurement job is active')
    with ZipFile(survey) as archive, TemporaryDirectory() as temp:
        manifest = {item['path']:(item['size'],item['sha256'])
                    for item in json.loads(archive.read('manifests/public-file-set.json'))['files']}

        def read(member, identity=None):
            raw = archive.read(member)
            digest = sha(raw)
            require(manifest[member] == (len(raw), digest) and identity in (None,digest), f'Hash mismatch: {member}')
            return raw

        def load_module(path):
            local = Path(temp) / Path(path).name
            local.write_bytes(read(path))
            return runpy.run_path(str(local))

        checker = load_module(CHECKER)
        observations = checker['verify_public'](archive)
        replay = load_module(HELPER)['replay']
        guard = json.loads(read(INDEX))['guard']
        cases = guard['cases']
        selected = args.case or sorted(cases)
        require(len(selected)==len(set(selected)) and set(selected)<=cases.keys(), 'Invalid case selection')
        result = {'pyz_sha256':pin,'survey_sha256':args.survey_sha256.lower(),'python':sys.version,
                  'aggregate':observations,'cases':{}}
        captures = {}
        for cid in selected:
            row=cases[cid]
            source={logical_name(name):read(SOURCES+name,identity)
                    for name,identity in row['input_sha256'].items()}
            require(len(source) == 3, f'Incomplete original inputs: {cid}')
            exit_code,streams,_,started,ended=replay(cid,source,('--debug','.'),b'',pyz,False,temp,True)
            stderr=streams['stderr'].decode('cp932')
            stdout=streams['stdout'].decode('cp932')
            prefixes=('CASE210_','BEFORE|','CONTROL_WRITE|','BOUND_B|','WRITE_B|','REBOUND_A|','WRITE_A|')
            markers=[line for line in stdout.splitlines() if line.startswith(prefixes)]
            expected=row['outputs']['Emuera']['markers']
            stops=not expected[-1].endswith('_DONE')
            marker_ok=markers==expected
            stopped_correctly=(exit_code==1 and bool(re.search(r'^ERB/SEARCHBOUND01[.]ERB:14: E_ARGUMENT:',stderr,re.M)))
            checks={'native_markers':marker_ok,'exit_and_boundary':stopped_correctly if stops else exit_code==0}
            public_files=row['outputs']['PyEmuera']['files']
            reference_outputs={name:next((member for member in public_files if member.endswith(suffix)),None)
                               for name,suffix in (('stdout','/verified.stdout.bin'),('stderr','/verified.stderr.bin'),
                                                   ('history','/emuera.log'))}
            archived_exact = {}
            for kind,member in reference_outputs.items():
                if member:
                    archived_exact[kind]=streams.get(kind)==read(member,public_files[member])
            captures.update({f'{cid}/{name}.bin':data for name,data in streams.items()})
            result['cases'][cid]={'exit':exit_code,'checks':checks,'prior_public_bytes_equal':archived_exact,
                                 'observed_markers':markers,'native_markers':expected,'expected_stop':stops,
                                 'input_sha256':{k:sha(v) for k,v in source.items()},
                                 'stream_sha256':{k:sha(v) for k,v in streams.items()},
                                 'started_utc':started,'finished_utc':ended}
    return result,captures


def main():
    parser=ArgumentParser(description=__doc__)
    for name in ('survey','pyz','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--survey-sha256',required=True)
    parser.add_argument('--case',action='append',default=[])
    parser.add_argument('--lock-dir',type=Path)
    args=parser.parse_args()
    report,captures=run(args)
    with ZipFile(args.output,'x',ZIP_DEFLATED) as archive:
        archive.writestr('result.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        for path,data in captures.items():
            archive.writestr(path,data)
    failed=[key for key,row in report['cases'].items() if not all(row['checks'].values())]
    print(json.dumps({'cases':len(report['cases']),'failed':failed}))
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())