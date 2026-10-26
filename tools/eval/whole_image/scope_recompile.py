#!/usr/bin/env python3
"""Compile every unit changed by a scope option under a paired direct recipe.

Compiler results are diagnostics until real whole-image linking and KVM
admission complete. Unchanged source units are not compiled a second time.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import shutil
import sys

CODE=Path(__file__).resolve().parent
ROOT=CODE.parents[2]
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
import run as runner
from runtime.link.source_checks import checked_stages
from source_callsite_types import SourceCallsiteTypes


def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','variants','work','raw','report']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--inputs',type=Path,help='Matched extracted input manifest, including generated helpers')
    p.add_argument('--before',type=Path,help='Directory containing matched pre-option inputs')
    p.add_argument('--option',choices=['A','B','C'],default='C')
    p.add_argument('--reuse-baseline',action='store_true',help='Reuse byte-matched retained baseline compiler results')
    p.add_argument('--previous-inputs',type=Path)
    p.add_argument('--previous-results',type=Path)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run']).resolve()
    work=a.work.resolve();raw=a.raw.resolve();report=a.report.resolve()
    if work.is_relative_to('/workspaces'):p.error('compiler scratch must be on node disk')
    for folder in [work,raw,report]:folder.mkdir(parents=True,exist_ok=True)
    identity=json.load(gzip.open(source/'identity.json.gz','rt'));build=work/'compiler';build.mkdir(exist_ok=True)
    for name,digest in identity['compiler'].items():
        target=build/name
        if not target.exists():target.write_bytes(gzip.decompress((source/'compiler'/(name+'.gz')).read_bytes()));target.chmod(0o755)
        if runner.digest(target)!=digest:raise ValueError('archived compiler mismatch: '+name)
    runner.KERNEL_BUILD=Path(config['image_btf']).resolve().parent;runner.BPF_CPU=identity['bpf_cpu'];runner.CACHE=None
    if runner.digest(runner.KERNEL_BUILD/'vmlinux')!=identity['input']['vmlinux.btf']:
        raise ValueError('source snapshot requires its matching image')
    runner.FROZEN_STAGES=checked_stages([stage for stage in identity['lowering_stages']
        if stage[0]!='check-scope'],'direct','whole_image')
    call_types=build/'source-callsite-types.json';call_types.write_bytes(gzip.decompress((source/'source-callsite-types.json.gz').read_bytes()))
    runner.SOURCE_CALLSITE_TYPES=SourceCallsiteTypes(call_types)
    packed(raw/'identity.json.gz',dict(source_snapshot=str(source),source_compiler=identity['git'],
        compiler=identity['compiler'],lowering_stages=runner.FROZEN_STAGES,source_checks_inserted=False,
        image_SHA256=identity['input']['image.bzImage'],option=a.option,whole_image_admission_gain_measured=False))
    previous={}
    if a.previous_results or a.previous_inputs:
        if not(a.previous_results and a.previous_inputs):p.error('previous inputs and results are required together')
        old=json.load(gzip.open(a.previous_results/'identity.json.gz','rt'))
        current=json.load(gzip.open(raw/'identity.json.gz','rt'))
        for key in ['source_snapshot','compiler','lowering_stages','image_SHA256','option']:
            if old[key]!=current[key]:raise ValueError('previous compiler context mismatch: '+key)
        with a.previous_inputs.open()as stream:previous={r['id']:r for r in csv.DictReader(stream)}
    variants={int(path.stem):path for path in a.variants.resolve().glob('*.bc')if path.stem.isdecimal()}
    originals=[]
    if a.inputs:
        if not a.before:p.error('--inputs requires --before')
        with a.inputs.open()as stream:originals=list(csv.DictReader(stream))
        for row in originals:
            for arm,folder in [('before',a.before),(a.option,a.variants)]:
                if runner.digest(folder/(str(row['id'])+'.bc'))!=row[arm+'_SHA256']:
                    raise ValueError('extracted input mismatch: '+str(row['id']))
    else:
        with gzip.open(source/'per-function.jsonl.gz','rt')as stream:
            for line in stream:
                row=json.loads(line)
                if int(row['id'])in variants:originals.append({k:row[k]for k in ['id','function','input_ir_hash','compiled','compiler_stage']})
    if len(originals)!=len(variants):raise ValueError('every variant must name an original function')
    def pair(row):
        index=str(row['id']);outcome=dict(id=index,function=row['function'])
        for arm in ['before',a.option]:
            saved=raw/arm/(index+'.json.gz')
            if saved.exists():result=json.load(gzip.open(saved,'rt'))
            else:
                old=previous.get(index)
                old_saved=a.previous_results/arm/(index+'.json.gz')if a.previous_results else None
                if arm==a.option and old and old[a.option+'_SHA256']==row[a.option+'_SHA256']and old_saved.is_file():
                    try:result=json.load(gzip.open(old_saved,'rt'))
                    except(EOFError,OSError,json.JSONDecodeError):result=None
                    if result is not None:
                        if result['compiled']:
                            for leaf,suffix in [('objects','.o.gz'),('units','.bc.gz')]:
                                target=raw/arm/leaf/(index+suffix);target.parent.mkdir(parents=True,exist_ok=True)
                                shutil.copyfile(a.previous_results/arm/leaf/(index+suffix),target)
                        result=dict(result,reused_from=str(old_saved),input_SHA256=row[arm+'_SHA256'])
                        packed(saved,result);outcome[arm+'_compiled']=result['compiled'];outcome[arm+'_stage']=result['stage'];continue
                reused=None
                baseline_row=source/'rows'/(index+'.json.gz')
                if a.reuse_baseline and a.inputs and baseline_row.is_file():
                    before=json.load(gzip.open(baseline_row,'rt'))
                    if before['function']!=row['function'] or before['input_ir_hash']!=row['before_SHA256']:
                        raise ValueError('baseline source mismatch: '+index)
                    if arm=='before' or row['before_SHA256']==row[a.option+'_SHA256']:reused=before
                if reused is not None:
                    result=dict(compiled=reused['compiled'],stage=reused['compiler_stage'],diagnostic='',
                        reused_from=str(baseline_row),input_SHA256=row[arm+'_SHA256'])
                    if reused['compiled']:
                        for leaf,suffix in [('objects','.o.gz'),('units','.bc.gz')]:
                            target=raw/arm/leaf/(index+suffix);target.parent.mkdir(parents=True,exist_ok=True)
                            shutil.copyfile(source/leaf/(index+suffix),target)
                    packed(saved,result)
                    outcome[arm+'_compiled']=result['compiled'];outcome[arm+'_stage']=result['stage']
                    continue
                folder=work/arm/index;folder.mkdir(parents=True,exist_ok=True);unit=folder/'source.bc'
                if arm=='before':
                    if a.before:shutil.copyfile(a.before/(index+'.bc'),unit)
                    else:
                        digest=row['input_ir_hash'];unit.write_bytes(gzip.decompress((source.parent/'wk-cache/blobs'/digest[:2]/(digest+'.gz')).read_bytes()))
                else:shutil.copyfile(variants[int(index)],unit)
                stage,diagnostic,obj=runner.lower(build,unit,folder,raw/arm/'compile'/index)
                result=dict(compiled=bool(obj),stage=stage,diagnostic=diagnostic)
                if obj:
                    packed_object=raw/arm/'objects'/(index+'.o.gz');packed_object.parent.mkdir(exist_ok=True)
                    packed_object.write_bytes(gzip.compress(obj.read_bytes(),mtime=0))
                    bitcode=raw/arm/'units'/(index+'.bc.gz');bitcode.parent.mkdir(exist_ok=True)
                    bitcode.write_bytes(gzip.compress(runner.final_lowered_unit(folder,runner.FROZEN_STAGES).read_bytes(),mtime=0))
                packed(saved,result);shutil.rmtree(folder)
            outcome[arm+'_compiled']=result['compiled'];outcome[arm+'_stage']=result['stage']
        return outcome
    with ThreadPoolExecutor(max_workers=a.jobs)as pool:
        rows=[]
        for row in pool.map(pair,originals):
            rows.append(row)
            if len(rows)%25==0:print(a.option,'pairs completed',len(rows),'/',len(originals),flush=True)
    with(report/'compiler-pairs.csv').open('w')as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    summary=dict(paired_units=len(rows),before_compiled=sum(r['before_compiled']for r in rows),
        option=a.option,option_compiled=sum(r[a.option+'_compiled']for r in rows),gains=sum(r[a.option+'_compiled']and not r['before_compiled']for r in rows),
        losses=sum(r['before_compiled']and not r[a.option+'_compiled']for r in rows),new_KVM_runs=0,
        whole_image_admission_gain_measured=False)
    if config.get('frozen_names'):
        baseline=source/'compilation-only.jsonl.gz'
        if not baseline.is_file():baseline=source/'per-function.jsonl.gz'
        with gzip.open(baseline,'rt')as stream:
            compiled={r['function']:bool(r['compiled'])for line in stream if(r:=json.loads(line))}
        pairs={r['function']:r for r in rows}
        frozen=json.load(gzip.open(Path(config['frozen_names']),'rt'));counts=[]
        for label,names in frozen.items():
            if set(names)-compiled.keys():raise ValueError('frozen names absent from baseline')
            before=sum(compiled[name]for name in names)
            after=sum(pairs[name][a.option+'_compiled']if name in pairs else compiled[name]for name in names)
            counts.append(dict(list=label,names=len(names),affected_inputs=sum(name in pairs for name in names),
                before_compiled=before,option_compiled=after,
                gains=sum(not compiled[name]and name in pairs and pairs[name][a.option+'_compiled']for name in names),
                losses=sum(compiled[name]and name in pairs and not pairs[name][a.option+'_compiled']for name in names),
                verifier_binding_comparison=False))
        with(report/'frozen.csv').open('w')as stream:
            writer=csv.DictWriter(stream,list(counts[0]),lineterminator='\n');writer.writeheader();writer.writerows(counts)
    packed(raw/'summary.json.gz',summary);print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
