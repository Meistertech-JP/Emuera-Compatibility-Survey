"""Run the saved Emuera fixture on a PyEmuera zipapp's graphics-enabled VM."""
from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import platform
import sys

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('engine',type=Path)
    parser.add_argument('game',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--portable',action='store_true')
    args=parser.parse_args()
    sys.path.insert(0,str(args.engine.resolve()))
    from pyemuera import graphics_draw
    from pyemuera.console import Console
    from pyemuera.data import GameData
    from pyemuera.program import Program
    from pyemuera.runtime import VM
    if args.portable:
        graphics_draw.draw=graphics_draw.draw_portable
    game=args.game.resolve()
    script,config=game/'ERB/SCALE.ERB',game/'emuera.config'
    before=(digest(script),digest(config))
    output=StringIO()
    vm=VM(Program(game),GameData(game),Console([],output,no_wait=True))
    vm.graphics_enabled=True
    vm.run('SYSTEM_TITLE')
    assert before==(digest(script),digest(config))
    text=output.getvalue()
    lines=text.splitlines()
    assert 'GEOMETRY_DONE' in lines
    assert [line for line in lines if line.startswith('DRAW')]==['DRAW1=1','DRAW2=1','DRAW3=1','DRAW4=1']
    pixels=[int(line.split('=',1)[1]) for line in lines if line.startswith('PX')]
    assert len(pixels)==199
    args.output.with_suffix('.stdout').write_bytes(text.encode('utf-8'))
    args.output.write_bytes((json.dumps(dict(engine_sha256=digest(args.engine),fixture_sha256=before[0],
        config_sha256=before[1],os=platform.system(),python_version=platform.python_version(),
        interpreter=sys.implementation.name,portable=args.portable or sys.platform!='win32',draw_result=[1,1,1,1],
        px=pixels, input_unchanged=True),ensure_ascii=False,indent=2)+'\n').encode())
if __name__=='__main__':
    main()
