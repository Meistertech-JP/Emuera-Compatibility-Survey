import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
from contextlib import redirect_stderr


package, fixture_folder, values_json = sys.argv[1:]
sys.path.insert(0,package)
from pyemuera import __file__ as origin
from pyemuera.console import Console
from pyemuera.data import GameData
from pyemuera.errors import EraError
from pyemuera.program import Program
from pyemuera.runtime import VM

assert origin.startswith(package)
material=Path(fixture_folder)
wanted=json.loads(values_json)
output=io.StringIO()
extra=io.StringIO()
with tempfile.TemporaryDirectory() as name:
    base=Path(name)
    (base/'ERB').mkdir()
    (base/'CSV').mkdir()
    for path in ('ERB/REVIEW.ERH','ERB/REVIEW.ERB','emuera.config'):
        (base/path).write_bytes((material/path).read_bytes())
    with redirect_stderr(extra):
        machine=VM(Program(base),GameData(base),Console([''],output,no_wait=False),seed=123)
        try:
            machine.run()
        except EraError as error:
            found={'code':error.code,'line':error.location.line,'file':Path(error.location.path).name,
                   'message':error.message}
        else:
            raise AssertionError('Expected a stopped runtime')
        post={name:str(machine.get(name)) for name in wanted}
    raw=output.getvalue()
    assert 'CASE289 PREFATAL_READY' in raw and 'REVIEW DONE' not in raw
    print(json.dumps({'diagnostic':found,'console':raw,'warnings':extra.getvalue(),
                      'selected_post_error_values':post,'matches_supported_native_values':post==wanted},
                     ensure_ascii=True))
