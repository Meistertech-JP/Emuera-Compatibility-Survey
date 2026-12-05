from pathlib import Path
from hashlib import sha256
import json
import sys
from zipfile import ZipFile

survey, pyz, fixtures, output = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
sys.path.insert(0, str(survey / 'harness/playlists'))
from native_replay import execute, read_adapter
from native_expectations import lines, NATIVE_STOP, NATIVE_REASON, NATIVE_SHA256

output.mkdir()
checks = {}
with ZipFile(fixtures) as archive:
    assert archive.testzip() is None
    config = archive.read('emuera.config')
    for name in sorted({p.split('/')[0] for p in archive.namelist() if p.endswith('/MAIN.ERB')}):
        source = archive.read(f'{name}/MAIN.ERB')
        native = archive.read(f'{name}/native.bin')
        condition = {
            'files':{'ERB/MAIN.ERB':source,'emuera.config':config},
            'empty_dirs':['csv'],'stdin_hex':'',
            'arguments':['.','--debug'] if name.endswith('-debug') else ['.'],
        }
        receipt, product = execute(pyz, read_adapter(None, pyz), condition, output / name, 12)
        content = lines(native.decode('utf-16'))
        stop = next((NATIVE_STOP.fullmatch(x) for x in content if NATIVE_STOP.fullmatch(x)), None)
        if stop:
            reason = next(x.removeprefix(NATIVE_REASON) for x in content if x.startswith(NATIVE_REASON))
            checks[name] = {
                'stdout_until_stop': lines(product['stdout'])[:-1] == content[:content.index(stop[0])],
                'stop_location': product.get('diagnostic') == [stop[1].casefold(), int(stop[2])],
                'reason': product.get('diagnostic_message') == reason,
            }
        else:
            checks[name] = {'outputlog_bytes': product.get('outputlog') is not None
                            and (output / name / 'outputlog.bin').read_bytes() == native}
        checks[name]['fixture_sha256'] = sha256(source).hexdigest()
        checks[name]['native_log_sha256'] = sha256(native).hexdigest()
        checks[name]['receipt'] = receipt
result = {'engine_sha256':sha256(pyz.read_bytes()).hexdigest(),'native_sha256':NATIVE_SHA256,
          'fixture_archive_sha256':sha256(fixtures.read_bytes()).hexdigest(),
          'python_version':list(sys.version_info[:3]), 'platform':sys.platform, 'cases':checks}
(output / 'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',
                                      encoding='utf-8',newline='\n')
assert len(checks) == 6
for case, check in checks.items():
    print(case, {k:v for k,v in check.items() if type(v) is bool})
assert all(v for check in checks.values() for v in check.values() if type(v) is bool)
