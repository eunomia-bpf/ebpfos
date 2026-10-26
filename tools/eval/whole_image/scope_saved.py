#!/usr/bin/env python3
"""Recover complete records from an interrupted finite scope loader session.

Unattempted IDs are unknown when the old loader had no saved selection.
This preserves only actual complete cache/guest triplets, never a full gain.
"""
import argparse
from collections import Counter
import csv
import gzip
import json
import tarfile
from pathlib import Path

import run as runner
from retention import load_records
from subprograms import configure_names,collect_evidence


def write(path,rows,fields):
    with path.open('w')as stream:
        writer=csv.DictWriter(stream,fields,extrasaction='ignore',lineterminator='\n')
        writer.writeheader();writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['raw','source','report','frozen']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--session',required=True)
    p.add_argument('--planned',type=int,required=True,help='Original count from retained worker stdout')
    p.add_argument('--selection',type=Path,help='Original selection when the interrupted loader saved it')
    a=p.parse_args();raw=a.raw.resolve();report=a.report.resolve();report.mkdir(parents=True,exist_ok=True)
    with gzip.open(a.source/'function-debug-names.tsv.gz','rt')as stream:configure_names(list(csv.reader(stream,delimiter='\t')))
    with gzip.open(a.source/'compilation-only.jsonl.gz','rt')as stream:
        inventory={int(r['id']):r for line in stream if(r:=json.loads(line))}
    paths=[raw/'kvm'/('cached-'+a.session+'.tar.gz')]
    paths+=sorted((raw/'kvm').glob('batch-'+a.session+'-*-output.tar.gz'))
    rows={};loads=[];cached=set();fresh=set();archives=[]
    for path in paths:
        if not path.exists():continue
        count=0
        new_loads=[];new_rows={};new_cached=set();new_fresh=set()
        try:
            for index,payload in load_records(path):
                if not {'json','verifier','libbpf'}<=payload.keys():continue
                try:measured=json.loads(payload['json'])
                except ValueError:continue
                row=dict(id=index,function=inventory[index]['function'],compiled=True,admitted=False)
                runner.apply_verdict(row,measured,payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
                row.update(verdict_cached=path.name.startswith('cached-'),recovered_from_archive=str(path))
                new_loads.append(row);new_rows[index]=row;count+=1
                (new_cached if row['verdict_cached']else new_fresh).add(index)
        except(OSError,EOFError,tarfile.TarError)as error:
            archives.append(dict(archive=str(path),complete_records=0,error=str(error)))
            continue
        loads.extend(new_loads);rows.update(new_rows);cached.update(new_cached);fresh.update(new_fresh)
        archives.append(dict(archive=str(path),complete_records=count))
    collect_evidence(loads)
    destination=raw/'ready-verification'/report.name;destination.mkdir(parents=True,exist_ok=True)
    (destination/'functions.jsonl.gz').write_bytes(gzip.compress((''.join(json.dumps(r)+'\n'for r in rows.values())).encode(),mtime=0))
    summary=dict(planned_programs=a.planned,completed_programs=len(rows),unrecorded_programs=a.planned-len(rows),
        own_body_admitted=sum(r.get('admitted',False)for r in rows.values()),complete_loads=sum(r.get('rc')==0 for r in rows.values()),
        cached_records=len(cached),fresh_records=len(fresh),finite_batch_complete=False,whole_image_admission_gain_measured=False)
    (destination/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    # Account for completed fresh records even though the interrupted worker
    # never reached its session-summary write. It remains explicitly partial.
    accounting=dict(inputs=a.planned,reused=len(cached),fresh_verdicts=len(fresh),completed_records=len(rows),incomplete=True)
    account=raw/'kvm'/('verification-'+a.session+'.json.gz')
    if not account.exists():account.write_bytes(gzip.compress(json.dumps(accounting).encode(),mtime=0))
    write(report/'results.csv',[summary],list(summary))
    write(report/'functions.csv',list(rows.values()),['id','function','verification','admitted','own_body_verdict','verdict_cached','recovered_from_archive'])
    classes=Counter((r.get('load_verifier_class')or r.get('load_verification'),r.get('own_body_verdict'))for r in rows.values()if r.get('rc')!=0)
    write(report/'failures.csv',[dict(rank=n,load_failure_class=key[0],own_body_verdict=key[1],programs=count)for n,(key,count)in enumerate(classes.most_common(),1)],
        ['rank','load_failure_class','own_body_verdict','programs'])
    names={r['function']:r for r in rows.values()};all_names={r['function']for r in inventory.values()};frozen=[]
    for label,cohort in json.load(gzip.open(a.frozen,'rt')).items():
        frozen.append(dict(list=label,names=len(cohort),source_names_found=sum(name in all_names for name in cohort),
            recovered_records=sum(name in names for name in cohort),unmeasured_names=sum(name not in names for name in cohort),
            own_body_admitted=sum(names[name].get('admitted',False)for name in cohort if name in names),new_verifier_runs=0,new_binding_replay=False))
    write(report/'frozen.csv',frozen,list(frozen[0]))
    (report/'config.json').write_text(json.dumps(dict(raw=str(raw),source=str(a.source),session=a.session,planned=a.planned,
        archives=archives,selection_recorded_before_loading=bool(a.selection),selection=str(a.selection)if a.selection else None,
        frozen=str(a.frozen)),indent=2)+'\n')
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
