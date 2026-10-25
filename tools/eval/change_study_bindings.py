#!/usr/bin/env python3
"""Classify retained stable-fix imports and replay their unchanged source cuts.

Import selection, compiler checks and guests use the shared runtime. A replay
does not publish a version or replace U's source-effects comparison.
"""
import argparse
import collections
import csv
import gzip
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from runtime.link.imports import records,REGISTRATIONS,ordinary_call_abi,prepare_imports,call_abi_detail


def read(path):
    path=Path(path);data=path.read_bytes()
    return json.loads(gzip.decompress(data)if path.suffix=='.gz'else data)


def packed(path,value):
    Path(path).write_bytes(gzip.compress(json.dumps(value).encode()))


def missing(row):
    verdict=row.get('direct_verdict',row.get('verdict',{}))
    if verdict.get('verifier_class')!='unresolved_symbol':return None
    match=re.search(r"extern '([^']+)'",verdict.get('verifier_message',''))
    return match[1]if match else None


def classify(rows,prototypes,catalog,native_symbols):
    checked={p[0]for _,k,p in records(catalog)if k in REGISTRATIONS}
    result=[]
    for row in rows:
        name=missing(row)
        if name is None:continue
        proto=prototypes.get(name,{})
        if proto.get('status')=='abi_shape' and ordinary_call_abi(proto):
            reason='checked_native_declaration_not_selected'if name in checked else'no_checked_native_declaration'
        elif proto.get('status')in {'abi_shape','unsupported_abi'}:reason='native_abi_adapter_required'
        elif native_symbols.get(name)in {'t','T','w','W'}:reason='native_function_without_BTF_prototype'
        elif name in native_symbols:reason='native_data_import'
        else:reason='native_symbol_absent'
        signature=proto.get('abi_signature','-')
        detail=reason
        if reason=='native_abi_adapter_required':
            detail=call_abi_detail(proto)
        result.append(dict(id=row['id'],commit=row.get('version',''),function=row['function'],
            missing_symbol=name,classification=reason,abi_signature=signature,abi_detail=detail,
            diagnostic=row.get('direct_verdict',row.get('verdict',{}))['verifier_message']))
    return result


def retained_manifest(prior):
    manifest=[]
    for row in read(prior/'direct/compiled.json.gz'):
        item={k:row[k]for k in ['id','function','version','module']}
        if row.get('source_error'):
            item.update(source=row['source'],source_error=row['source_error'])
        else:
            group=Path(row['source']).parents[1].name
            source=prior/'direct/frontend'/group/'source.bc.gz'
            if not source.is_file():raise ValueError('missing retained fixed TU: '+str(source))
            item['source']=str(source.resolve())
            # This is retained IR, so image-local bindings must be relocated.
            # source_c means a freshly compiled C input to runtime.link.source.
            item['captured_source_c']=row.get('source_c','')
        manifest.append(item)
    return manifest


def retained_objects(prior,work,replay=None):
    """Read the retained load ELF, without depending on retired build caches."""
    directory=work/'objects';directory.mkdir(parents=True,exist_ok=True)
    result=[]
    replay=Path(replay)if replay is not None else prior/'direct'
    for row in read(replay/'verified.json.gz'):
        if not row.get('ready'):continue
        label='checked-'if row.get('checked_retry')else'direct-'
        target=directory/(label+str(row['load_index'])+'.o')
        phase=replay/'checked-retry'if row.get('checked_retry')else replay
        raw=phase/'verify/load-objects'/(str(row['load_index'])+'.o.gz')
        target.write_bytes(gzip.decompress(raw.read_bytes()))
        result.append(dict(row,object=str(target.resolve())))
    return result


def summarize(rows,commits=()):
    grouped=collections.defaultdict(list)
    for commit in commits:grouped[commit]=[]
    for row in rows:grouped[row['version']].append(row)
    counts=collections.Counter()
    for members in grouped.values():
        direct=[r.get('direct_verdict',r.get('verdict',{}))for r in members]
        checked=[r.get('verdict',{})for r in members if r.get('checked_retry')]
        counts['fixes']+=1
        counts['verifier_reached']+=any(v.get('stock_verifier_attempted',False)for v in direct)
        counts['direct_admitted']+=any(v.get('admitted',False)for v in direct)
        counts['checked_admitted']+=any(v.get('admitted',False)for v in checked)
        counts['binding_failed']+=any(v.get('verifier_class')=='unresolved_symbol'for v in direct)
        counts['complete_direct_fix']+=bool(direct)and all(v.get('admitted',False)for v in direct)
    return dict(counts)


def join_benchmark(previous,results,raw,*,replay_inputs=None):
    """Keep the fixed cohort and all other lanes' columns; replace admission."""
    direct_path=Path(raw)/'direct-verified.json.gz'
    direct_rows={str(r['id']):r for r in read(direct_path)}if direct_path.exists()else None
    grouped=collections.defaultdict(list)
    for row in results:grouped[row['version']].append(row)
    if set(grouped)-{r['commit']for r in previous}:raise ValueError('replay added a stable commit')
    updated=[]
    for row in previous:
        members=grouped.get(row['commit'],[])
        if sorted(r['function']for r in members)!=sorted(filter(None,row['functions'].split(';'))):
            raise ValueError('replay changed the fixed source cut: '+row['commit'])
        values=dict(compiled=0,direct_emitted=0,final_ready=0,checks_compiled=0,direct_verifier_attempted=0,
            checks_verifier_attempted=0,direct_extern_binding_failures=0,
            checks_extern_binding_failures=0,direct_admitted=0,checks_admitted=0)
        for member in members:
            direct=member.get('direct_verdict',member.get('verdict',{}))
            values['direct_emitted']+=(bool(direct_rows[str(member['id'])].get('ready'))if direct_rows is not None else
                bool(direct.get('stock_verifier_attempted')or member.get('ready')and not member.get('checked_retry')))
            values['final_ready']+=bool(member.get('ready'))
            values['compiled']+=bool(member.get('ready'))
            values['direct_verifier_attempted']+=bool(direct.get('stock_verifier_attempted'))
            values['direct_extern_binding_failures']+=direct.get('verifier_class')=='unresolved_symbol'
            values['direct_admitted']+=bool(direct.get('admitted'))
            if member.get('checked_retry'):
                checked=member['verdict'];values['checks_compiled']+=bool(member.get('ready'))
                values['checks_verifier_attempted']+=bool(checked.get('stock_verifier_attempted'))
                values['checks_extern_binding_failures']+=checked.get('verifier_class')=='unresolved_symbol'
                values['checks_admitted']+=bool(checked.get('admitted'))
        fresh=dict(row)
        for key,value in values.items():
            fresh.setdefault('binding_baseline_'+key,row.get(key,''))
            fresh[key]=value
            try:fresh['delta_'+key]=value-int(row[key])
            except (KeyError,TypeError,ValueError):fresh['delta_'+key]=''
        fresh.update(binding_replay_raw=str(raw),binding_replay_mode='direct_then_changed_function_checks',
            binding_failed=int(bool(values['direct_extern_binding_failures'])),
            verifier_reached=int(bool(values['direct_verifier_attempted'])))
        for key in ['binding_failed','verifier_reached']:
            try:fresh['delta_'+key]=fresh[key]-int(row[key])
            except (KeyError,TypeError,ValueError):fresh['delta_'+key]=''
        # These describe this replay, not its historical comparison. Keeping
        # an old image/tool selection beside new verdicts mislabels the run.
        for key in ['binding_compiler_tools','binding_image','binding_selection','binding_source_manifest']:
            if replay_inputs is not None:
                fresh[key]=str(replay_inputs.get(key,''))
            elif key in fresh:
                fresh[key]=''
        stages=collections.Counter(r.get('stage','')for r in members)
        if values['direct_extern_binding_failures']:stage,owner='extern_binding','P'
        elif row.get('patch_application')=='refused':stage,owner='patch_application','WK'
        elif not members:stage,owner='source_footprint','WK'
        elif not values['compiled']:stage,owner='compiler:'+','.join(sorted(stages)),'P'
        elif values['checks_admitted']:stage,owner='verifier_admitted_with_checks','P'
        elif values['direct_admitted']:stage,owner='verifier_admitted','P'
        elif values['direct_verifier_attempted']:stage,owner='verifier_refused','U'
        else:stage,owner='load_preparation','P'
        examples=[]
        for member in members:
            verdict=member.get('verdict',{})
            if verdict.get('admitted'):continue
            message=verdict.get('verifier_message')or member.get('diagnostic','')
            if message:examples.append(member['function']+': '+message.splitlines()[0])
        fresh.update(stopping_stage=stage,stopping_owner=owner,
            compiler_stages=json.dumps(dict(stages),separators=(',',':')),
            stopping_examples=json.dumps(examples[:3],separators=(',',':')),
            unreached_without_binding=int(not fresh['binding_failed']and not fresh['verifier_reached']))
        updated.append(fresh)
    return updated


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['prior','catalog','source-btf','function-probe','work','out']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--image-build',type=Path)
    p.add_argument('--native-set',type=Path)
    p.add_argument('--base',type=Path,help='select checked imports from retained ELF using this image registry')
    p.add_argument('--binding-replay',type=Path,help='classify/select from a later retained source replay; source cuts still come from prior')
    p.add_argument('--source-manifest',type=Path,help='explicit retained-IR source cuts from a later benchmark discovery')
    p.add_argument('--register-prototypes',type=Path,help='shared register-boundary tool for missing ordinary live image prototypes')
    p.add_argument('--compiler-tools',type=Path)
    p.add_argument('--runtime-tools',type=Path)
    p.add_argument('--native-inline-ir',type=Path,help='same retained native inline input for paired image replays')
    p.add_argument('--retain-unbound-callees',action='store_true',help='retain source bodies without native image entries in the verified graph')
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--benchmark',type=Path,default=ROOT/'experiments/wk-change-study/results.csv')
    p.add_argument('--verify',action='store_true')
    p.add_argument('--join-benchmark',action='store_true',help='update only admission columns after a complete fixed-cohort replay')
    a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,Path):setattr(a,k,v.resolve())
    a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
    binding_replay=a.binding_replay or a.prior/'direct'
    rows=read(binding_replay/'verified.json.gz');names=sorted({missing(r)for r in rows if missing(r)})
    argv=[str(a.function_probe),str(a.source_btf),*names]
    text=subprocess.check_output(argv,text=True)
    packed(a.out/'prototype-probe.json.gz',dict(argv=argv,stdout=text))
    prototypes={r['symbol']:r for r in csv.DictReader(io.StringIO(text),delimiter='\t')}
    nm=subprocess.check_output(['llvm-nm-18','--defined-only','--format=posix',str(a.source_btf)],text=True)
    symbols={l.split()[0]:l.split()[1]for l in nm.splitlines()if len(l.split())>=2}
    classified=classify(rows,prototypes,a.catalog.read_text(),symbols)
    packed(a.out/'classification.json.gz',classified)
    packed(a.out/'classification-counts.json.gz',dict(function_instances=len(classified),
        fixes=len({r['commit']for r in classified}),classes=dict(collections.Counter(r['classification']for r in classified))))
    commits=[r['commit']for r in csv.DictReader(a.benchmark.open())]
    packed(a.out/'baseline.json.gz',summarize(rows,commits))
    if a.base:
        objects=a.work/'object-receipts.json.gz'
        packed(objects,retained_objects(a.prior,a.work,binding_replay))
        prepare_imports(a.base,a.catalog,[binding_replay/'verified.json.gz'],
            a.source_btf,a.out/'imports',[objects],function_probe=a.function_probe,
            register_prototypes=a.register_prototypes)
    if not a.verify:return
    if not all([a.image_build,a.native_set,a.compiler_tools,a.runtime_tools]):p.error('verification needs image-build,native-set,compiler-tools,runtime-tools')
    if a.source_manifest:
        from runtime.link.source_names import resolve_source_manifest
        sources=resolve_source_manifest(read(a.source_manifest),a.source_manifest.parent)
    else:sources=retained_manifest(a.prior)
    manifest=a.work/'manifest.json.gz';packed(manifest,sources)
    argv=[sys.executable,ROOT/'tools/rt.py','source','--manifest',manifest,'--extract-source-ir',
        '--compiler-tools',a.compiler_tools,'--runtime-tools',a.runtime_tools,
        '--source-btf',a.source_btf,'--btf',a.image_build/'vmlinux',
        '--image',a.image_build/'arch/x86/boot/bzImage','--native-set',a.native_set,
        '--native-registry',a.native_set,'--compile-mode','auto','--jobs',str(a.jobs),
        '--work',a.work/'replay','--out',a.out/'replay','--through','verify']
    if a.native_inline_ir:argv+=['--native-inline-ir',a.native_inline_ir]
    if a.retain_unbound_callees:argv+=['--retain-unbound-callees']
    packed(a.out/'replay-command.json.gz',list(map(str,argv)))
    with(a.out/'replay.log').open('wb')as log:
        result=subprocess.run(list(map(str,argv)),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    result.check_returncode()
    result=read(a.out/'replay/verified.json.gz')
    packed(a.out/'summary.json.gz',summarize(result,commits));print(json.dumps(summarize(result,commits)))
    if a.join_benchmark:
        previous=list(csv.DictReader(a.benchmark.open()))
        updated=join_benchmark(previous,result,a.out/'replay',replay_inputs=dict(
            binding_compiler_tools=a.compiler_tools,binding_image=a.image_build/'vmlinux',
            binding_selection=a.native_set,binding_source_manifest=manifest))
        fields=list(dict.fromkeys(key for row in updated for key in row))
        with a.benchmark.open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n')
            writer.writeheader();writer.writerows(updated)


if __name__=='__main__':main()
