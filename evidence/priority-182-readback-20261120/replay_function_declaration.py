"""Replay five pinned FUNCTION and FUNCTIONS declaration fixtures from the survey ZIP."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

INDEX = 'evidence/priority-182-readback-20261120/index.json'
INPUTS = 'evidence/declaration-and-character-inputs/'
HELPER = 'evidence/scoped-cli-current-103/replay.py'
PUBLIC = '8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'
CANDIDATE = '886fe18bcaeaf3698ac1588616035091d17f634a53290674e0ee11cd95591482'
CURRENT = '1c0c42de6877bc98a4a338b0635a334101068b71354ba1e604ec03af46226819'


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def compare(args):
    require(sys.platform=='win32', 'The original receipts use Windows.')
    survey=args.survey.resolve(strict=True)
    pyz=args.pyz.resolve(strict=True)
    engine=digest(pyz.read_bytes())
    require(engine in (PUBLIC, CANDIDATE, CURRENT), 'Unrecognized PyEmuera build')
    require(digest(survey.read_bytes())==args.survey_sha256.lower(), 'Survey ZIP SHA-256 mismatch')
    if args.lock_dir:
        require(args.lock_dir.is_dir(), 'Shared lock directory does not exist')
        require(not any((args.lock_dir/name).exists() for name in ('NATIVE_LOCK.json','MEASURE_LOCK.json')),
                'Native or measurement job is active')
    result={'pyz_sha256':engine,'survey_sha256':args.survey_sha256.lower(),'python':sys.version,'cases':{}}
    output={}
    with ZipFile(survey) as archive, TemporaryDirectory() as temp:
        manifest={r['path']:(r['size'],r['sha256'])
                  for r in json.loads(archive.read('manifests/public-file-set.json'))['files']}

        def read(member, expected=None):
            raw=archive.read(member)
            actual=digest(raw)
            require(manifest[member]==(len(raw),actual) and expected in (None,actual),f'Member mismatch: {member}')
            return raw

        helper=Path(temp)/'replay.py'
        helper.write_bytes(read(HELPER))
        replay=runpy.run_path(str(helper))['replay']
        i=json.loads(read(INDEX))
        files={r['file_id']:r for r in i['exact_byte_public_files']}
        cases={r['case_id']:r for r in i['cases'] if r.get('function_declaration_streams')}
        require(len(cases)==5,'Unexpected declaration subset')
        selected=args.case or sorted(cases)
        require(len(selected)==len(set(selected)) and set(selected)<=cases.keys(),'Invalid case selection')
        for cid in selected:
            row=cases[cid]
            fixture=json.loads(read(INPUTS+cid+'.json'))
            require(fixture['case_id']==cid,'Fixture case identity mismatch')
            material={n:read(ref['path'],ref['sha256']) for n,ref in fixture['public_inputs'].items()}
            require(set(material)=={'ERB/SEARCHBOUND01.ERB','emuera.config'},'Unexpected fixture shape')
            require({n:digest(blob) for n,blob in material.items()}==fixture['inputs'],'Original input mismatch')
            native_ids={fid for match in row['original_output_matches'] if match['engine']=='Emuera'
                        for fid in match['archive_attributed_file_ids']}
            native_logs={read(files[fid]['path'],files[fid]['sha256']) for fid in native_ids}
            require(len(native_logs)==1,'Native display histories differ')
            native_raw=next(iter(native_logs))
            require(set(fixture['native_logs'])=={digest(native_raw)},'Wrong Native capture')
            native=native_raw.decode('utf-16')
            expected=[line for line in native.splitlines() if line.startswith(('BEFORE_','RET=','AFTER_'))]
            stop=re.search(r'^SEARCHBOUND01[.]ERBの(\d+)行目でエラーが発生しました',native,re.M)
            exit_code,streams,_,started,finished=replay(cid,material,('--debug','.'),b'',pyz,False,temp,True)
            stderr=streams['stderr'].decode('cp932')
            stdout=streams['stdout'].decode('cp932')
            actual=[line for line in stdout.splitlines() if line.startswith(('BEFORE_','RET=','AFTER_'))]
            exact={ref['stream']:streams[ref['stream']]==read(ref['path'],ref['sha256'])
                   for ref in row['function_declaration_streams']}
            if engine==PUBLIC:
                checks={**exact,'historical_cli_exit':exit_code==fixture['py_exit']}
            else:
                checks={'native_value_and_continuation':actual==expected,'expected_exit':exit_code==int(bool(stop))}
                if stop:
                    message=next(line.split('：',1)[1] for line in native.splitlines() if line.startswith('エラー内容：'))
                    checks['native_diagnostic_body_and_line']=any(
                        line.startswith(f'ERB/SEARCHBOUND01.ERB:{stop[1]}: ') and line.endswith(message)
                        for line in stderr.splitlines())
            result['cases'][cid]={'exit':exit_code,'checks':checks,'previous_public_bytes_equal':exact,
                                  'expected_native_markers':expected,'observed_cli_markers':actual,
                                  'native_log_sha256':digest(native_raw),
                                  'stream_sha256':{k:digest(v) for k,v in streams.items()},
                                  'started_utc':started,'finished_utc':finished}
            output.update({f'{cid}/{k}.bin':v for k,v in streams.items()})
            output[f'{cid}/native-history.bin']=native_raw
    return result,output


def main():
    p=ArgumentParser(description=__doc__)
    for name in ('survey','pyz','output'):
        p.add_argument(name,type=Path)
    p.add_argument('--survey-sha256',required=True)
    p.add_argument('--case',action='append',default=[])
    p.add_argument('--lock-dir',type=Path)
    args=p.parse_args()
    report,output=compare(args)
    with ZipFile(args.output,'x',ZIP_DEFLATED) as z:
        z.writestr('result.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        for path,raw in output.items():
            z.writestr(path,raw)
    failed=[cid for cid,row in report['cases'].items() if not all(row['checks'].values())]
    print(json.dumps({'cases':len(report['cases']),'failed':failed}))
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())