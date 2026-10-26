#!/usr/bin/env python3
"""Compare factored field transport against existing bytes and KVM outcomes."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE))
import run as runner
from linked_authority import table as original
from scope_fields import FieldTables
from scope_load import load
from subprograms import collect_evidence,configure_names


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source-raw','source','raw','work','build','kernel-build','selection','report']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--module',type=Path)
    p.add_argument('--frozen',type=Path)
    p.add_argument('--frozen-run',action='append',default=[],metavar='OPTION=DIRECTORY')
    p.add_argument('--frozen-only',action='store_true')
    a=p.parse_args();source=a.source_raw.resolve();raw=a.raw.resolve();work=a.work.resolve()
    if work.is_relative_to('/workspaces'):p.error('scratch belongs on node disk')
    for directory in [raw,work,a.report]:directory.mkdir(parents=True,exist_ok=True)
    if a.frozen:
        with gzip.open(a.frozen,'rt')as stream:cohorts=json.load(stream)
        with gzip.open(a.source/'compilation-only.jsonl.gz','rt')as stream:
            inventory={r['function']:r for line in stream if(r:=json.loads(line))}
        frozen=[];details=[]
        for item in a.frozen_run:
            option,directory=item.split('=',1);directory=Path(directory)
            compressed=(directory/'field-authority.tsv.gz').read_bytes()
            decompress=gzip.decompress;common=decompress(compressed)
            # Only memoize the immutable common data for this host comparison;
            # both algorithms still receive exactly the original bytes.
            def decoded(data):return common if data==compressed else decompress(data)
            with patch('gzip.decompress',decoded):
                tables=FieldTables(directory)
                for label,names in cohorts.items():
                    compiled=0
                    for name in names:
                        index=inventory[name]['id']
                        if tables.base+tables.suffix(index)!=original(directory,index):
                            raise ValueError('frozen field bytes differ: '+option+' '+name)
                        compiled+=(directory/'objects'/f'{index}.o.gz').is_file()
                        details.append(dict(option=option,list=label,function=name,id=index,field_bytes_equal=True))
                    frozen.append(dict(option=option,list=label,names=len(names),field_tables_equal=len(names),
                        compiled_objects_retained=compiled,verifier_binding_replay=False))
        with(a.report/'frozen.csv').open('w')as stream:
            writer=csv.DictWriter(stream,list(frozen[0]),lineterminator='\n');writer.writeheader();writer.writerows(frozen)
        (raw/'frozen.jsonl.gz').write_bytes(gzip.compress((''.join(json.dumps(r)+'\n'for r in details)).encode(),mtime=0))
        print(json.dumps(frozen),flush=True)
        if a.frozen_only:return
    for name in ['load-objects','link','field-authority.tsv.gz']:
        target=raw/name
        if not target.exists():target.symlink_to(source/name,target_is_directory=(source/name).is_dir())
    with gzip.open(a.selection,'rt')as stream:before={int(x['id']):x for line in stream if(x:=json.loads(line))}
    checks=[]
    def compare(label,folder,indices):
        tables=FieldTables(folder)
        for index in indices:
            actual=tables.base+tables.suffix(index)
            expected=original(folder,index)
            if actual!=expected:raise ValueError('field bytes differ: '+label+' '+str(index))
            checks.append(dict(case=label,id=index,bytes=len(actual),equal=True))
    with tempfile.TemporaryDirectory(dir=work)as temp:
        root=Path(temp);header=b'function\tbtf_id\toffset\tsize\n'
        for n,base in enumerate([None,b'',header,header.rstrip(b'\n')]):
            folder=root/str(n);(folder/'link/0').mkdir(parents=True)
            if base is not None:(folder/'field-authority.tsv.gz').write_bytes(gzip.compress(base))
            compare('base-'+str(n),folder,[0])
            (folder/'link/0/field-authority.tsv.gz').write_bytes(gzip.compress(header+b'writer\t1\t0\t8\n'))
            compare('local-'+str(n),folder,[0])
    compare('actual',source,before)
    files=FieldTables(source).stage(work,list(before))
    old_bytes=sum(len(gzip.compress(original(source,index),compresslevel=1,mtime=0))for index in before)
    factored_bytes=sum(path.stat().st_size for path in files.values())
    for path in files.values():
        if path.parent==work:path.unlink()
    runner.KERNEL_BUILD=a.kernel_build.resolve()
    with gzip.open(a.source/'function-debug-names.tsv.gz','rt')as stream:
        configure_names(list(csv.reader(stream,delimiter='\t')))
    (raw/'kvm').mkdir(exist_ok=True)
    results=load(a.build.resolve(),raw,list(before),'field-transport',work/'guests',a.module)
    rows={i:dict(id=i,function=before[i]['function'],compiled=True,admitted=False)for i in before}
    for index,record in results.items():
        verifier=record.pop('verifier_log');libbpf=record.pop('libbpf_log')
        runner.apply_verdict(rows[index],record,verifier,libbpf)
    if results.keys()!=before.keys():raise ValueError('missing KVM records')
    collect_evidence(list(rows.values()))
    for index,row in rows.items():
        for field in ['verification','admitted','own_body_verdict','own_body_message']:
            if row.get(field)!=before[index].get(field):raise ValueError('KVM result differs: '+str(index)+' '+field)
    for name,records in [('bytes.csv',checks),('functions.csv',[{k:row.get(k)for k in ['id','function','verification','admitted','own_body_verdict']}for row in rows.values()])]:
        with(a.report/name).open('w')as stream:
            writer=csv.DictWriter(stream,list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
    summary=dict(programs=len(rows),all_verifier_outcomes_equal=True,old_compressed_field_bytes=old_bytes,
        factored_compressed_field_bytes=factored_bytes,whole_image_admission_gain_measured=False)
    with(a.report/'results.csv').open('w')as stream:
        writer=csv.DictWriter(stream,list(summary),lineterminator='\n');writer.writeheader();writer.writerow(summary)
    (raw/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
