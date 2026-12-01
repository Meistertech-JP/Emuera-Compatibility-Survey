"""Verify the case-bound saved inputs, observations and optional product source."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

TRACE='evidence/saved-seven-regressions/index.json'


def digest(raw):
    return sha256(raw).hexdigest()


def checked(read,path,pin):
    data=read(path)
    if digest(data)!=pin:
        raise ValueError('SHA-256 mismatch: '+path)
    return data


def resolve(data,pointer):
    for token in pointer[1:].split('/'):
        data=data[int(token)] if isinstance(data,list) else data[token]
    return data


def verify(read, product=None):
    data=json.loads(read(TRACE))
    table=json.loads(read('results/survey.json'))
    if len(data['cases'])!=7:
        raise ValueError('Unexpected case count')
    count=set()
    for cid,case in data['cases'].items():
        entry=resolve(table,case['survey_pointer'])
        if (entry['case_id'],entry['scenario_verdict'])!=(cid,case['historical_verdict']):
            raise ValueError('Historical identity mismatch: '+cid)
        refs={}
        for ref in case['files']:
            name=ref['path']
            if len(checked(read,name,ref['sha256']))!=ref['bytes']:
                raise ValueError('Size mismatch: '+name)
            refs[name]=ref['sha256']
            count.add(name)
        if product is not None:
            manifest=json.loads(checked(product.read,case['product_manifest'],case['product_manifest_sha256']))
            original_case=resolve(manifest,case['product_case_pointer'])
            if original_case.get('case_id',case['product_case_pointer'].rsplit('/',1)[-1])!=cid:
                raise ValueError('Product case mismatch: '+cid)
        for condition in case['conditions']:
            pin=condition['native_sha256']
            if any(refs[name]!=pin for name in condition['native_paths']):
                raise ValueError('Native reference mismatch: '+cid)
            if product is not None:
                checked(product.read,condition['product_native_path'],pin)
            for path,recipe in condition['inputs'].items():
                if refs[recipe['survey_path']]!=recipe['sha256']:
                    raise ValueError('Input reference mismatch: '+cid)
                if product is not None:
                    checked(product.read,path,recipe['sha256'])
    return len(data['cases']),len(count)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey_root', type=Path)
    parser.add_argument('--product-source', type=Path)
    args=parser.parse_args()
    root=args.survey_root.resolve(strict=True)
    def read(path):
        relative=PurePosixPath(path)
        full=(root/relative).resolve()
        if relative.is_absolute() or '..' in relative.parts or '\\' in path or not full.is_relative_to(root):
            raise ValueError('Invalid survey path: '+path)
        return full.read_bytes()
    if args.product_source:
        expected=json.loads(read(TRACE))['source_zip_sha256']
        if digest(args.product_source.read_bytes())!=expected:
            raise ValueError('Product source SHA-256 mismatch')
        with ZipFile(args.product_source) as product:
            cases,files=verify(read,product)
    else:
        cases,files=verify(read)
    print(f'PASS {cases} cases, {files} files; product source checked = {args.product_source is not None}')


if __name__=='__main__':
    main()
