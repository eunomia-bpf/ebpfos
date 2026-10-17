#!/usr/bin/env python3
"""Measure one table-lowering change with the baseline's real compiled providers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import threading
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
import run as runner
from cache import Cache
from native_dependencies import available_compiled_members
from subprograms import configure_names,collect_evidence,source_name
from hub_checks import global_bodies
from linked_authority import emit
from report import complete_functions,cause

def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def pack(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(data if isinstance(data,bytes)else json.dumps(data).encode(),mtime=0))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['baseline','work','out','staged-units','tables','image']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=2)
    p.add_argument('--baseline-units-only',action='store_true',
                   help='control arm: link the same retained providers without recompilation')
    a=p.parse_args();B=a.baseline.resolve();W=a.work.resolve();O=a.out.resolve();O.mkdir(parents=True,exist_ok=True)
    identity=read(B/'identity.json.gz');index=read(a.staged_units/'assembly-inputs.json.gz')
    with gzip.open(B/'per-function.jsonl.gz','rt')as f:rows={int(r['id']):r for r in map(json.loads,f)}
    with gzip.open(B/'functions.tsv.gz','rt')as f:inventory=list(csv.DictReader(f,delimiter='\t'))
    graph={r['function']:r for r in inventory};ids={r['function']:int(r['id'])for r in inventory}
    for r in rows.values():
        for field in ['own_body_evidence','subprogram_verdicts','verdict_cached','verdict_cache_key','loaded_global_bodies_not_admitted']:r.pop(field,None)
        r.update(admitted=False,own_body_verdict='native'if r.get('native_entry')else'not_checked'if r['compiled']else'not_compiled')
        if r['compiled']:r['verification']='not_checked'
    selected={int(r['id'])for r in index};before={int(r['id']):r for r in read(B/'result.json.gz')['root_rows']}
    for i in selected:
        assert before[i]['compiled']and before[i]['own_body_verdict']=='rejected'
        rows[i].update(verification='pending');rows[i].pop('dependency_status',None)
    for name in ['field-authority.tsv.gz','function-debug-names.tsv.gz','functions.tsv.gz']:
        (O/name).write_bytes((B/name).read_bytes())
    configure_names(line.rstrip('\n').split('\t')for line in gzip.open(B/'function-debug-names.tsv.gz','rt'))
    runner.KERNEL_BUILD=a.image.resolve();runner.NATIVE_SET=W/'native.def';runner.NATIVE_UNITS=None;runner.BPF_CPU=identity['bpf_cpu'];runner.GUEST_MEMORY_MB=4096
    runner.NATIVE_SET.write_bytes(gzip.decompress((B/'preparation-native.def.gz').read_bytes()))
    from source_callsite_types import SourceCallsiteTypes
    types=W/'callsite-types.json';types.write_bytes(gzip.decompress((B/'source-callsite-types.json.gz').read_bytes()));runner.SOURCE_CALLSITE_TYPES=SourceCallsiteTypes(types)
    original_environment=runner.environment
    runner.environment=lambda:dict(original_environment(),EBPFOS_NATIVE_SET=str(runner.NATIVE_SET))
    runner.CACHE=Cache(ROOT/'results/wk-cache',O)
    runner.CACHE.context=read(a.staged_units/'source-record.json.gz')['record']['recipe']['context']
    runner.ROOT=ROOT
    measured=copy.deepcopy(identity);measured.update(scope='actual per-CPU arithmetic failure class; compiled provider composition',baseline=str(B),compiler_delta='none; retained baseline units'if a.baseline_units_only else'tables.so only',entries_executed=False)
    measured['compiler']=dict(identity['compiler'],**{'tables.so':hashlib.sha256(a.tables.read_bytes()).hexdigest()})
    pack(O/'identity.json.gz',measured);pack(O/'controller.json.gz',dict(argv=sys.argv,selected_functions=len(selected),jobs=a.jobs,guest_cpus=4,guest_memory_mb=4096))
    (W/'tables.so').write_bytes(a.tables.read_bytes())if a.tables.resolve()!=W/'tables.so'else None
    planned=identity['lowering_stages'][2:]
    for name in ['units','objects','load-objects']:(O/name).mkdir(exist_ok=True)
    (W/'updated').mkdir(exist_ok=True);(W/'provider-units').mkdir(exist_ok=True);(W/'loads').mkdir(exist_ok=True)
    # Retained module source contains real final units, never placeholder definitions.
    with zipfile.ZipFile(B/'module-sources.zip')as z:
        manifest=json.loads(z.read('manifest.json'));manifest=manifest['sources']if isinstance(manifest,dict)and'sources'in manifest else manifest
        for item in manifest:
            if item['status']=='retained':
                data=z.read(item['member']);(O/'units'/f'{item["id"]}.bc.gz').write_bytes(data)
    def compile_one(item):
        i=int(item['id']);folder=W/'updated'/str(i);folder.mkdir(exist_ok=True);source=folder/'assembly.bc'
        source.write_bytes(gzip.decompress((a.staged_units/'assembly-inputs'/f'{i}.bc.gz').read_bytes()))
        stage,text,obj=runner.lower_stages(W,source,folder,O/'compile'/str(i),planned)
        if obj is None:
            rows[i].update(compiled=False,compiler_stage=stage,compiler_message=runner.message(text),verification='not_compiled');return
        terminal=runner.final_lowered_unit(folder,planned);runner.CACHE.materialize(terminal);runner.CACHE.materialize(obj)
        pack(O/'units'/f'{i}.bc.gz',terminal.read_bytes());pack(O/'objects'/f'{i}.o.gz',obj.read_bytes())
        rows[i].update(compiled=True,compiler_stage='compiled',compiler_message='',verification='pending',input_ir_hash=item['assembly_sha256'])
    try:
        if not a.baseline_units_only:
            with ThreadPoolExecutor(a.jobs)as pool:
                for n,_ in enumerate(pool.map(compile_one,index),1):
                    if n%10==0:print('class compilation',n,'/',len(index),flush=True)
        names={r['function']:r for r in rows.values()};required_cache={};lock=threading.Lock()
        def unit(name):
            i=ids[name];path=W/'provider-units'/f'{i}.bc'
            with lock:
                if not path.exists():path.write_bytes(gzip.decompress((O/'units'/f'{i}.bc.gz').read_bytes()))
            return path
        def required(name):
            with lock:
                if name in required_cache:return required_cache[name]
            symbols=set(subprocess.check_output(['llvm-nm-18','--undefined-only','--just-symbol-name',str(unit(name))],text=True).splitlines())
            with lock:required_cache[name]=symbols
            return symbols
        def prepare(i):
            r=rows[i]
            if not r['compiled']:return
            folder=W/'loads'/str(i);folder.mkdir(exist_ok=True);logs=O/'link'/str(i)
            members=available_compiled_members(r['function'],graph,rows,required)
            memberfile=folder/'members';memberfile.write_text('\n'.join(sorted(members))+'\n')
            table=folder/'units.tsv';table.write_text('function\tunit\n'+''.join(n+'\t'+str(unit(n))+'\n'for n in sorted(members)))
            linked=folder/'source.bc';inputs={'members':memberfile,'units':table,**{n:unit(n)for n in members}}
            rc,text=runner.cached_command('cpu-rule/compiled-dependencies',[W/'linker','--compiled-units','--units',table,'--members',memberfile,'--entry',r['function'],'--out',linked,'--graph',folder/'graph.tsv'],logs/'compiled-dependencies.gz',inputs,{'unit':linked,'graph':folder/'graph.tsv'},timeout=600)
            if not rc:
                rc,text=runner.cached_command('link/driver',[W/'driver','--input',linked,'--entry',r['function'],'--btf',runner.CANONICAL/'vmlinux.btf','--out',folder/'driver.bc'],logs/'driver.gz',{'unit':linked},{'unit':folder/'driver.bc'},env=runner.environment())
            if not rc:
                rc,text=runner.cached_command('link/codegen',[runner.codegen_binary(W),*runner.codegen_flags(),folder/'driver.bc','-o',folder/'program.o'],logs/'codegen.gz',{'unit':folder/'driver.bc'},{'object':folder/'program.o'})
            if rc:r.update(verification='link_failure',verifier_class='component_link',verifier_message=runner.message(text));return
            emit(runner,W,folder/'driver.bc',folder,logs)
            pack(O/'load-objects'/f'{i}.o.gz',(folder/'program.o').read_bytes());r.update(verification='ready',partial_compiled_members=sorted(members))
        with ThreadPoolExecutor(a.jobs)as pool:
            for n,_ in enumerate(pool.map(prepare,sorted(selected)),1):
                if n%10==0:print('class preparation',n,'/',len(selected),flush=True)
        ready=[i for i in selected if rows[i]['verification']=='ready'];print('class ready',len(ready),flush=True)
        runner.verify_all(W,O,ready,rows,1,128);evidence=collect_evidence(rows.values())
        closure_graph={n:dict(r)for n,r in graph.items()}
        for i in ready:
            definitions={source_name(n)for n in global_bodies(gzip.decompress((O/'load-objects'/f'{i}.o.gz').read_bytes()))};checked={r['function']for r in evidence if r['load_id']==i and r['verdict']=='admitted'}
            if definitions-checked:
                rows[i]['loaded_global_bodies_not_admitted']=sorted(n for n in definitions-checked if n is not None);closure_graph[rows[i]['function']]['indirect']='1'
        closed=complete_functions(list(rows.values()),closure_graph)
        for i in selected:rows[i]['closure_complete']=rows[i]['function']in closed;rows[i]['normalized_cause']=None if rows[i]['admitted']else cause(rows[i])
        spec=importlib.util.spec_from_file_location('wk_scoped_audit',ROOT/'experiments/wk-busybox-open/scoped.py');scoped=importlib.util.module_from_spec(spec);spec.loader.exec_module(scoped);scoped.audit(runner,W,O,rows,ready,measured)
        result=dict(roots=len(selected),compiled=sum(rows[i]['compiled']for i in selected),own_body_admitted=sum(rows[i]['admitted']for i in selected),closure_complete=sum(rows[i]['closure_complete']for i in selected),ready=len(ready),new_links=0,root_rows=[rows[i]for i in sorted(selected)])
        pack(O/'result.json.gz',result);print(json.dumps({k:v for k,v in result.items()if k!='root_rows'}),flush=True)
    finally:
        runner.packed_rows(O/'per-function.jsonl.gz',sorted(rows.values(),key=lambda r:r['id']));runner.CACHE.close(False)

if __name__=='__main__':main()
