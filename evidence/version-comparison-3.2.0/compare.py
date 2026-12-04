"""Compare each paired execution. Retain raw changes; normalize only verified OUTPUTLOG filenames."""
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re

META=".pyemuera/logs/outputlog-manifest.json"
DIR=".pyemuera/logs/"
STAMP=r"output-\d{8}-\d{6}-\d{6}\.txt"


def unpack(root,ref):
    raw=gzip.decompress((root/'blobs'/(ref['sha256']+'.gz')).read_bytes())
    if len(raw)!=ref['bytes'] or hashlib.sha256(raw).hexdigest()!=ref['sha256']:
        raise ValueError("Corrupt observation blob")
    return raw


def normalized_files(root, result):
    written=dict(result['written'])
    if META not in written:return written
    meta=json.loads(unpack(root,written[META]))
    if meta.get('schema')!='pyemuera-outputlog-order-1':return written
    written.pop(META)
    used=set()
    for i,rec in enumerate(meta['records']):
        name=rec['file']
        if not re.fullmatch(STAMP,name) or name in used:raise ValueError("Unknown OUTPUTLOG filename convention")
        used.add(name)
        real=written.pop(DIR+name,None)
        if real!={'bytes':rec['bytes'],'sha256':rec['sha256']}:raise ValueError("OUTPUTLOG content differs from manifest")
        rec['file']=f"dated-snapshot-{i+1}"
    written[META]=meta
    return written


def classify(root,r):
    a,b=r['results'].values()
    if r['pair_status']=='not_completed':return 'incomplete', ['process-limit']
    if r['pair_status']=='identical':return 'identical', []
    x=normalized_files(root,a)
    y=normalized_files(root,b)
    diff=[c for c in ['termination','exit','directories','removed'] if a[c]!=b[c]]
    diff+=['written:'+c for c in sorted(x.keys()|y.keys()) if x.get(c)!=y.get(c)]
    diff+=[c for c in ('stdout','stderr') if a['streams'][c]!=b['streams'][c]]
    if not diff:return 'outputlog_timestamp_only', []
    if diff==['stdout']:
        left,right=[unpack(root,v['streams']['stdout']) for v in (a,b)]
        old=b'PyEmuera 3.1.0 | static scan + declarations only; gameplay NOT verified'
        new=b'PyEmuera 3.2.0 | static scan + declarations only; gameplay NOT verified'
        if left.count(old)==1 and left.replace(old,new)==right:return 'version_banner_only',diff
    return 'requires_review',diff


def main():
    p=argparse.ArgumentParser()
    p.add_argument("runs",type=Path)
    p.add_argument("out",type=Path)
    args=p.parse_args()
    result={}
    for path in (args.runs/'pairs').glob('*.json'):
        r=json.loads(path.read_bytes())
        status,fields=classify(args.runs,r)
        result[r['run_key']]={'status':status,'fields':fields}
    args.out.write_text(json.dumps(result,sort_keys=True,separators=(',',':')),encoding='utf8')
    print(Counter(v['status'] for v in result.values()))


if __name__=="__main__":main()
