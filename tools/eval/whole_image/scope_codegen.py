#!/usr/bin/env python3
"""Compare scope-only variants with every original compiled ELF.

Uses the snapshot's actual code generator and ISA. This compares compiled
units, before linking. It supplies no verifier verdict or admission gain.
An unchanged-IR control distinguishes compiler roundtrip differences from
the scope variant's effects.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import struct


def sections(data):
    if data[:6]!=b'\x7fELF\x02\x01':raise ValueError('expected ELF64 little-endian object')
    offset=struct.unpack_from('<Q',data,40)[0]
    stride,count,names=struct.unpack_from('<HHH',data,58)
    if stride!=64:raise ValueError('unexpected ELF section header size')
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*stride)for i in range(count)]
    strings=headers[names];strings=data[strings[4]:strings[4]+strings[5]]
    return {strings[h[0]:].split(b'\0')[0].decode():data[h[4]:h[4]+h[5]]
            for h in headers if h[1]!=8}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','work','raw','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--mode',choices=['A','B','D'],required=True)
    p.add_argument('--jobs',type=int,default=8)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run']).resolve()
    work=a.work.resolve();raw=a.raw.resolve();report=a.report.resolve();mode=a.mode
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True,exist_ok=True);report.mkdir(parents=True,exist_ok=True)
    identity=json.loads(gzip.decompress((source/'identity.json.gz').read_bytes()))
    codegen=work/'bpf-codegen'
    codegen.write_bytes(gzip.decompress((source/'compiler/bpf-codegen.gz').read_bytes()));codegen.chmod(0o755)
    if hashlib.sha256(codegen.read_bytes()).hexdigest()!=identity['compiler']['bpf-codegen']:
        raise ValueError('snapshot code generator is corrupt')
    scans=[json.loads(line)for number in range(config.get('jobs',8))
           for line in gzip.open(raw/f'{mode}-{number}.jsonl.gz','rt')]
    baseline={}
    with gzip.open(source/config.get('input_rows','per-function.jsonl.gz'),'rt')as stream:
        for line in stream:
            row=json.loads(line)
            if row['compiled']:baseline[str(row['id'])]=(row['function'],row.get('own_body_verdict'),row.get('admitted'))
    if len(scans)!=len(baseline) or {str(r['id']):r['function']for r in scans}!={k:v[0]for k,v in baseline.items()}:
        raise ValueError('comparison requires every compiled original exactly once')
    def compare(row):
        index=str(row['id']);original=gzip.decompress((source/'objects'/(index+'.o.gz')).read_bytes())
        variant=row.get('output');command=[];stderr=b'';rc=0
        if variant:
            target=work/(index+'.o');command=[str(codegen),'-mtriple=bpf','-mcpu='+identity.get('bpf_cpu','v4'),'-filetype=obj',variant,'-o',str(target)]
            q=subprocess.run(command,capture_output=True);rc=q.returncode;stderr=q.stdout+q.stderr
            candidate=target.read_bytes()if not rc else b'';target.unlink(missing_ok=True)
        else:candidate=original
        same=not rc and original==candidate
        differences=[]
        if not same and not rc:
            old,new=sections(original),sections(candidate)
            differences=sorted(k for k in old.keys()|new.keys()if old.get(k)!=new.get(k))
        control_equal=None;control_rc=None;control_command=[];roundtrip_command=[]
        if variant and not same and not rc:
            control_bc=work/(index+'-control.bc');control_obj=work/(index+'-control.o')
            control_bc.write_bytes(gzip.decompress((source/'units'/(index+'.bc.gz')).read_bytes()))
            roundtrip_bc=work/(index+'-roundtrip.bc')
            roundtrip_command=['opt-18','-passes=no-op-module',str(control_bc),'-o',str(roundtrip_bc)]
            q=subprocess.run(roundtrip_command,capture_output=True);q.check_returncode()
            control_bc.unlink();roundtrip_bc.rename(control_bc)
            control_command=[str(codegen),'-mtriple=bpf','-mcpu='+identity.get('bpf_cpu','v4'),'-filetype=obj',str(control_bc),'-o',str(control_obj)]
            q=subprocess.run(control_command,capture_output=True);control_rc=q.returncode
            stderr+=q.stdout+q.stderr
            control_equal=not control_rc and control_obj.read_bytes()==candidate
            control_bc.unlink();control_obj.unlink(missing_ok=True)
        receipt=dict(id=index,function=row['function'],option=mode,variant_emitted=bool(variant),
            codegen_executed=bool(variant),codegen_rc=rc,compiled_ELF_equal=same,control_codegen_rc=control_rc,
            variant_equals_control=control_equal,changed_sections=';'.join(differences),baseline_own_body=baseline[index][1],
            baseline_object_admitted=baseline[index][2],new_verifier_verdict=False)
        (raw/f'{mode}-codegen').mkdir(exist_ok=True)
        (raw/f'{mode}-codegen'/(index+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(receipt=receipt,argv=command,roundtrip_argv=roundtrip_command,control_argv=control_command,diagnostic=stderr.decode(errors='replace'))).encode(),mtime=0))
        if not same and candidate:(raw/f'{mode}-codegen'/(index+'.o.gz')).write_bytes(gzip.compress(candidate,mtime=0))
        return receipt
    with ThreadPoolExecutor(max_workers=a.jobs)as pool:rows=list(pool.map(compare,scans))
    columns=list(rows[0])
    for offset in range(0,len(rows),4000):
        with(report/f'{mode}-codegen-{offset//4000:02d}.csv').open('w')as stream:
            writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows[offset:offset+4000])
    summary=dict(option=mode,compiled_originals=len(rows),regenerated=sum(r['variant_emitted']for r in rows),
        codegen_invocations=sum(r['codegen_executed']for r in rows),
        compiled_ELF_equal=sum(r['compiled_ELF_equal']for r in rows),codegen_failures=sum(bool(r['codegen_rc'])for r in rows),
        roundtrip_equal=sum(r['variant_equals_control']is True for r in rows),
        BTF_only_differences=sum(r['changed_sections']=='.BTF'for r in rows),
        scope_variant_differences=sum(not r['compiled_ELF_equal'] and r['variant_equals_control']is not True for r in rows),new_KVM_runs=0,
        baseline=str(source),baseline_own_body_admitted=None if config.get('input_rows')else sum(r['baseline_own_body']=='admitted'for r in rows),
        no_check_whole_image_gain_measured=False,in_place_link_gain_measured=False)
    if config.get('include_helpers'):
        with gzip.open(source/'source-names.gz','rt')as stream:
            originals={line.split('\t',1)[0]for line in stream if '\t'in line}
        summary.update(compiled_functions=len(rows),compiled_originals=sum(r['function']in originals for r in rows),
            compiled_helpers=sum(r['function']not in originals for r in rows))
    (raw/f'{mode}-codegen-summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
