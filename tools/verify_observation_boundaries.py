"""Verify the saved evidence behind five case-level observation boundaries."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

STOP='evidence/varsave-ref-stop-replays-198/'
HOST='evidence/cliconsole228-host-replay-followup/'
HISTORY='evidence/console-host-observations-originals/'
ARRAY='evidence/shared-run-readback-20261127/array-catch-replay.json'
PINS={
    STOP+'index.json':'da49a48a39d321d5292b895c83aa9bd24e1091424fae923a449eaa9f17c4d485',
    HOST+'index.json':'16e0031781aff6424fc78d0a97a6b0390f3f3c0db65c4702053cb1cd7a820860',
    HISTORY+'index.json':'ed59c51752c9003efee44a0167406ccb3746ca94c91cedbfb63cd9719fb79f1c',
    ARRAY:'c5730f0517902f58058d037960280d01bbf7ca840b0171d6ddd02b719038412a',
}
PERSIST='VARSAVE207_UNREACHED_PLAN'
REFERENCE='REFCOMMAND210_UNREACHED_REBIND'
CONSOLE='CLICONSOLE228_PRECONDITION'
TRY=('TRYFORM_SHARED_MISSING_ENDCATCH_20261116','TRYJUMP_SHARED_ENDCATCH_GUARD_20261116')
PUBLIC='8a7b3697b97155c4dc994c8349c6756bb0401000d3bbccd8e85ff046e3774b35'


def load(read,path,pin):
    raw=read(path)
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(path)
    return raw


def append(read, files, path, pin, label):
    raw=load(read,path,pin)
    if path not in {ref['path'] for ref in files}:
        files.append({'path':path,'sha256':pin,'label':label,'bytes':len(raw)})
    return raw


def scope(ja,en):
    return ja+'\n'+en


def stop_rows(read, data):
    result={}
    for cid,stop,count,planned in [(PERSIST,15,2,20),(REFERENCE,14,8,None)]:
        src=STOP+'index.json'
        files=[{'path':src,'sha256':PINS[src],'label':'related case comparison index'}]
        aggregate=data[src]['cases'][cid]
        assert aggregate['historical_verdict']=='unverified' and aggregate['historical_outcome']=='unreached'
        assert aggregate['observed_post_command_observations']==0 and aggregate['planned_post_command_observations']==planned
        related=aggregate['related_case_ids']
        assert len(set(related))==count
        observations={}
        for child in related:
            row=data[src]['cases'][child]
            native=row['saved_native_outputs']
            lines=[]
            for ref in native:
                raw=append(read,files,ref['path'],ref['sha256'],child+' Native history')
                if raw.startswith((b'\xff\xfe',b'\xfe\xff')):
                    history=raw.decode('utf-16').splitlines()
                else:
                    history=raw.decode('utf-8-sig').splitlines()
                for line in history:
                    if re.search(r'\.ERBの'+str(stop)+r'行目で',line) and line not in lines:
                        lines.append(line)
            assert len(lines)==1,child
            for engine,rec in row['replays'].items():
                assert rec['stop_line']==stop and rec['exit']==1
                for name,ref in rec['inputs'].items():
                    append(read,files,ref['path'],ref['sha256'],child+' input '+name)
                outputs=row['new_replay_outputs']['PyEmuera '+engine]
                diagnostic,=(s for s in outputs if s['role']=='stderr')
                raw=append(read,files,STOP+diagnostic['file'],diagnostic['sha256'],child+' '+engine+' stderr')
                expected=f':{stop}: {rec["diagnostic"]}:'
                selected,=(x for x in raw.decode('cp932').splitlines() if expected in x)
                lines.append('PyEmuera '+engine+' '+selected)
            observations[child]=lines
        if cid==PERSIST:
            summary=scope('関連2ケースは15行目で停止。予定した実行後の永続化・再読込の観測は20項目中0項目。',
                          'Two related cases stop on line 15. Zero of the 20 planned post-command storage and reload observations were reached.')
        else:
            summary=scope('関連8ケースは14行目で停止。REFの束縛・書き込み・再束縛後の配列状態は未観測。',
                          'Eight related cases stop on line 14. REF binding, write-through and array state after rebinding were not observed.')
        result[cid]={'family':cid.split('_')[0],'historical_verdict':'unverified','procedure_scope':summary,
                     'observations':observations,'files':files}
    return result


def host_row(read, data):
    follow=HOST+'index.json'; original=HISTORY+'index.json'
    src=data[original]['cases'][CONSOLE]
    row=data[follow]['cases'][CONSOLE]
    assert src['historical_verdict']==row['historical_verdict']=='blocked'
    assert src['observed']['native_not_run'] and not src['observed']['height_reached']
    files=[{'path':p,'sha256':PINS[p],'label':'original and follow-up case index'} for p in (original,follow)]
    for ref in src['inputs']:
        append(read,files,HISTORY+ref['file'],ref['sha256'],ref['role'])
    for group in row['new_replay_outputs'].values():
        for ref in group:
            append(read,files,HOST+ref['file'],ref['sha256'],ref['role'])
    native=[]; redirected=[]; classic=[]
    for r in row['native_and_redirected']['runs']:
        if r['engine']=='Native':
            assert r['measurement']=={'CLIENTWIDTH':760,'CLIENTHEIGHT':461} and r['exit_code'] is None
            native.append(r['run_id']+' CLIENTWIDTH=760 CLIENTHEIGHT=461')
        else:
            assert r['diagnostic']=='E_PLATFORM' and r['stop_line']==5
            redirected.append(r['run_id']+' CLIENTWIDTH line 5: E_PLATFORM')
    for r in row['explicit_conhost']['runs']:
        assert r['measurement']=={'CLIENTWIDTH':640,'CLIENTHEIGHT':450} and r['process_exit']==0
        append(read,files,HOST+r['log'],r['sha256'],r['run_id']+' classic console history')
        classic.append(r['run_id']+' CLIENTWIDTH=640 CLIENTHEIGHT=450')
    return {CONSOLE:{'family':'CLICONSOLE228','historical_verdict':'blocked',
       'procedure_scope':scope('当初の試行では本家未実行。以下の追跡結果はホスト条件ごとの測定。',
                              'The original attempt had no Native run. The follow-up observations report dimensions for each host.'),
       'observations':{'Native GUI (natural exit unobserved)':native,'PyEmuera (classic console)':classic,
                       'PyEmuera (redirected streams)':redirected},'files':files}}


def guard_rows(data):
    source=data[ARRAY]
    assert source['baseline_sha256']==PUBLIC
    batch=source['batches']['shared_TRYCCALL']
    result={}
    for cid in TRY:
        row=batch['cases'][cid]
        assert row['native']==row['candidate']==['BEFORE_MISSING_ENDCATCH','MISSING_CLOSER_CATCH_BODY','AFTER_BODY_WITHOUT_CLOSER']
        assert row['candidate_matches_native'] and row['scope']=='shared TRYCCALL guard; named forms were not individually invoked'
        result[cid]={'family':'shared_TRYCCALL','historical_verdict':row['historical_verdict'],
           'procedure_scope':scope('共有TRYCCALLの観測。ケース名の命令を個別に呼んだ実行結果は未観測。',
                                  'Shared TRYCCALL observation. The named command was not invoked individually.'),
           'observations':{'Native Emuera1824+v24':row['native'],
                           'Earlier 3.1.0.dev1 candidate ('+source['candidate_sha256'][:12]+')':row['candidate']},
           'files':[{'path':ARRAY,'sha256':PINS[ARRAY],'label':'shared guard comparison with case pointers'}]}
    return result


def verify(read):
    docs={path:json.loads(load(read,path,pin)) for path,pin in PINS.items()}
    return stop_rows(read,docs) | host_row(read,docs) | guard_rows(docs)


if __name__=='__main__':
    with ZipFile(Path(sys.argv[1])) as archive:
        print(json.dumps(verify(archive.read),ensure_ascii=False,indent=2))

