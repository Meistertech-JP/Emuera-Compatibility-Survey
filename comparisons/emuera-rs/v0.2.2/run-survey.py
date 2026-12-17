"""Re-run the Survey compatibility playlists with the release CLI and the Survey's Native oracle."""
import argparse,hashlib,json,os,re,subprocess,sys,tempfile,time
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument('suite',choices=['main','syntax','supplemental'])
cli.add_argument('--survey',type=Path,required=True)
cli.add_argument('--rust',type=Path,required=True)
cli.add_argument('--bootstrap', action='store_true', help='Optional derivative only; never included in the published totals')
cli.add_argument('--initial', action='store_true', help='Use the initial observation channels (without the saved output log or diagnostic message)')
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--jobs',type=int,default=14)
cli.add_argument('--case',action='append',default=[])
opts=cli.parse_args()
for k in ('survey','rust','out'):setattr(opts,k,getattr(opts,k).resolve())
H=lambda b:hashlib.sha256(b).hexdigest()
pins = json.loads((HERE / 'run-conditions.json').read_text(encoding='utf-8'))
if H(opts.rust.read_bytes()) != pins['candidate_linux_cli_sha256']:
 cli.error('candidate SHA-256 differs from the measured release')
expected = pins['replay_inputs'][opts.suite]
for name, digest in expected['comparator_sha256'].items():
 if H((opts.survey / 'harness/playlists' / name).read_bytes()) != digest:
  cli.error('different Survey comparator: ' + name)
if H((opts.survey / 'cases/native-expectations' / (opts.suite + '.jsonl')).read_bytes()) != expected['expectations_sha256']:
 cli.error('different Native expectations for ' + opts.suite)
sys.path.insert(0,str(opts.survey/'harness/playlists'))
import native_replay as survey
pyexecute=survey.execute
# v1.2.0 syntax contract has one stale name; recover the exact bytes,
# not a look-alike observation. The public/packaged files stay unmodified.
import native_expectations as ne
original_expected_line=ne.expected_line
def checked_expected_line(root,source,cache):
 if source['path']=='evidence/native-v24/representative/GMF_LEX_LONE_EQUALS.utf16.bin' and not (root/source['path']).is_file():
  assert source['sha256']=='b188f55736b3d0dab43410632f78a20c5af47ca05667600ff1689e189deb68ed'
  source=dict(source,path='evidence/representative-20261116/GMF_LEX_LONE_EQUALS/raw/native-01-actual-final-log.bin')
 return original_expected_line(root,source,cache)
ne.expected_line=checked_expected_line
def files(*roots):
 result={}
 for base in roots:
  for f in base.rglob('*'):
   if f.is_file() and not f.is_symlink() and f.stat().st_size<=8*1024*1024:result[f.relative_to(base).as_posix()]=H(f.read_bytes())
 return result
def decode_tape(b):
 for en in (('utf-16',) if b.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf-8-sig','cp932')):
  try:return b.decode(en),en
  except UnicodeError:pass
 raise ValueError('Original tape cannot be decoded')
def execute(engine,adapter,recipe,folder,timeout):
 if engine!=opts.rust:
  return pyexecute(engine,adapter,recipe,folder,timeout)
 folder.mkdir(parents=True)
 with tempfile.TemporaryDirectory() as td:
  home=Path(td);game=home/'game'
  survey.stage(game,recipe)
  csvs=[p for p in game.iterdir() if p.is_dir() and p.name.lower()=='csv']
  if len(csvs)>1:raise ValueError('Ambiguous CSV directories on Linux')
  csv=csvs[0] if csvs else game/'CSV'
  added=[]
  if opts.bootstrap and not csv.exists():csv.mkdir();added.append('empty CSV directory')
  if opts.bootstrap and not any(p.is_file() and p.name.lower()=='gamebase.csv' for p in csv.iterdir()):
   (csv/'GAMEBASE.CSV').write_bytes(b'')
   added.append('empty GAMEBASE.CSV')
  args=recipe['arguments'];mode='check' if '--analysis' in args or '--check' in args else 'run'
  cmd=[str(engine),mode,'.','--json']; timing=None
  if '--debug' in args:cmd.append('--debug')
  if mode=='check' and '--analysis'in args:cmd.append('--analysis')
  limits=[]
  if '--analysis' in args:
   limits.append('Rust analyzes game tree, not PyEmuera single-file Analysis.log layout')
  bytes_in=bytes.fromhex(recipe['stdin_hex'])
  if '--inputs' in args:
   name=args[args.index('--inputs')+1]
   path=game.joinpath(*survey.path_parts(name))
   if not path.is_file():raise ValueError('Input tape file missing: '+name)
   bytes_in=path.read_bytes()
   if recipe['stdin_hex']:limits.append('Explicit tape takes precedence; additional stdin was not fed after tape')
  tape,encoding=decode_tape(bytes_in)
  if '\x00' in tape:raise ValueError('NUL in tape; Rust command line cannot transport this')
  if mode=='run':
   cmd+=['--max-steps','300000']
   if '--no-wait'in args:
    cmd+=['--auto-wait'];timing='fast virtual wait, CLI timed input expires immediately'
   elif '--wait' in args:
    timing='Rust reports a pending AWAIT rather than resuming after wall-clock wait'
   for value in tape.replace('\r\n','\n').removesuffix('\n').split('\n') if tape else ():
    cmd.extend(['--input',value])
  if '--save-format'in args:
   limits.append('Rust save defaults differ from explicitly requested PyEmuera save format')
  if '--encoding' in args:
   limits.append('Engine-specific source decoding; original bytes retained')
  before=files(game)
  env={k:v for k,v in os.environ.items() if k in ('PATH','LANG','LC_ALL')}
  env.update(HOME=td,USERPROFILE=td,TMPDIR=td,XDG_DATA_HOME=td+'/data',XDG_CONFIG_HOME=td+'/config')
  started=time.monotonic()
  try:
   with (folder/'rust.json').open('xb') as outf,(folder/'stderr.bin').open('xb') as errf:
    proc=subprocess.run(cmd,cwd=game,env=env,stdin=subprocess.DEVNULL,stdout=outf,stderr=errf,timeout=min(timeout,6))
   code=proc.returncode
  except subprocess.TimeoutExpired:
   return {'termination':'timeout','command':cmd[1:],'seconds':round(time.monotonic()-started,4)},None
  elapsed=round(time.monotonic()-started,5)
  raw=(folder/'rust.json').read_bytes();stderr=(folder/'stderr.bin').read_bytes()
  try:data=json.loads(raw)
  except ValueError:return {'termination':'invalid_json','command':cmd[1:],'exit_code':code,'stderr_sha256':H(stderr)},None
  if not isinstance(data,dict):return {'termination':'unexpected_json','command':cmd[1:],'exit_code':code},None
  outcome=data.get('outcome')
  obs={}
  text='\n'.join(data.get('lines',[]))
  if 'lines' in data:obs['stdout']=text
  if not opts.initial and (game/'emuera.log').is_file() and 'emuera.log' not in before:
   log=(game/'emuera.log').read_bytes()
   for en in (('utf-16',) if log.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf-8-sig','cp932')):
    try:obs['outputlog']=log.decode(en);break
    except UnicodeError:pass
   (folder/'outputlog.bin').write_bytes(log)
  error=data.get('error')
  if isinstance(error,str) and (m:=re.search(r'\(([^()]+\.ER[HB]):(\d+)\)$',error,re.I)):
   if not opts.initial:obs['diagnostic_message']=error[:m.start()].rstrip()
   obs['diagnostic']=[PurePosixPath(m[1].replace('\\','/')).name.casefold(),int(m[2])]
  elif code==0 and outcome not in ('Await','WaitInput','StepLimitReached') and mode=='run':
   obs['diagnostic']=[]
  if mode=='check':
   # No fake runtime output. check's raw diagnostics are saved independently.
   limits.append('check/analysis: CLI diagnostic text retained as JSON')
  after=files(game)
  receipt={'exit_code':code,'termination':'exit','outcome':outcome,'seconds':elapsed,
           'command':cmd[1:],'stdin_sha256':H(bytes_in),'tape_encoding':encoding,'staged_additions':added,'input_hashes':before,
           'streams':{'rust_json':{'sha256':H(raw),'size':len(raw)},'stderr':{'sha256':H(stderr),'size':len(stderr)}},
           'writes':{k:v for k,v in after.items() if before.get(k)!=v},'timing_limit':timing,'limitations':limits}
  (folder/'adapter-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False),encoding='utf-8')
  return receipt,obs
survey.execute=execute
args=[opts.suite,'--engine',str(opts.rust),'--adapter',str(HERE/'rust-adapter.json'),
      '--output',str(opts.out),'--jobs',str(opts.jobs),'--timeout','12']
for case in opts.case:args+=['--case',case]
raise SystemExit(survey.main(args))
