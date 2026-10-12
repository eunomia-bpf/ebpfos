#!/usr/bin/env python3
"""Scoped, pushed-rule hub feedback; the separate full watcher stays running."""
import argparse
import csv
import fcntl
import gzip
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import traceback
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
from hub_board import HUBS, merge
from hub_sources import snapshot, build_all, assembly_passes


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()


def rule_change(before, after):
    paths = git('diff', '--name-only', before, after).splitlines()
    return [p for p in paths if
            (p.startswith(('tools/componentizer/', 'tools/ownership/')) and
             Path(p).suffix in {'.c', '.cpp', '.h', '.inc', '.def'}) or
            p in {'experiments/wk-whole-kernel/run.py', 'experiments/wk-whole-kernel/pipeline.py',
                  'experiments/wk-whole-kernel/hub_sources.py',
                  'experiments/wk-whole-kernel/hub_checks.py', 'tools/kvm_guest.py'}]


def pushed_events(cursor):
    # Reflog keeps pushes that arrive while a scoped guest/build is in flight.
    revisions = git('reflog', 'show', '--format=%H', 'refs/remotes/origin/main').splitlines()
    events = []
    for revision in revisions:
        if revision == cursor: break
        if revision not in events: events.append(revision)
    return list(reversed(events))


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = value if isinstance(value, bytes) else json.dumps(value, sort_keys=True).encode()
    path.write_bytes(gzip.compress(data, mtime=0))


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def latest_prepared_parent(fallback):
    # Follow only a real full controller's initialized preparation context.
    # A new identity alone does not yet supply its assembly census/context.
    candidates=[fallback]
    for path in (ROOT/'results').glob('wk-20*T*Z'):
        if (path/'identity.json.gz').is_file() and (path/'prepared-image.json.gz').is_file():
            candidates.append(path)
    return max(candidates,key=lambda path:path.name)


def prepared_guest_context(parent):
    identity=read(parent/'identity.json.gz')
    return [identity['input']['image.bzImage'],identity['input']['vmlinux.btf']]


def source_closure(graph):
    from native_dependencies import ebpf_callees
    pending = [native_hub_entry(name, graph) or name for name in HUBS]
    selected = set()
    while pending:
        name = pending.pop()
        if name in selected or name not in graph: continue
        selected.add(name)
        if not graph[name].get('native_entry'):
            pending.extend(ebpf_callees(graph[name]))
    return selected


def native_hub_entry(name, graph):
    # The board names the generated APIC binding; NativeSet imports Linux's
    # original trampoline. Credit only the actual prepared native entry.
    aliases = {'__ebpfos_bound_apic_call_read': '__SCT__apic_call_read',
               '__ebpfos_bound_apic_call_write': '__SCT__apic_call_write'}
    target = aliases.get(name, name)
    return target if graph.get(target, {}).get('native_entry') else None


def configure_scope_inputs(runner, build, raw):
    library = runner.libbpf_archive()
    if not library.is_file() and not os.environ.get('EBPFOS_LIBBPF_ARCHIVE'):
        candidate = runner.KERNEL_BUILD/'tools/bpf/resolve_btfids/libbpf/libbpf.a' if runner.KERNEL_BUILD else None
        if candidate is not None and candidate.is_file():
            os.environ['EBPFOS_LIBBPF_ARCHIVE'] = str(candidate.resolve())
            library = runner.libbpf_archive()
    if not library.is_file():
        raise FileNotFoundError(library)
    native = getattr(runner, 'NATIVE_SET', None)
    if native:
        frozen = build/'inputs/native-set.def'
        frozen.parent.mkdir(parents=True, exist_ok=True)
        frozen.write_bytes(native.read_bytes())
        packed(raw/'native-set.def.gz', frozen.read_bytes())
    return library


def global_bodies(obj):
    header=struct.unpack_from('<16sHHIQQQIHHHHHH',obj)
    sections=[struct.unpack_from('<IIQQQQIIQQ',obj,header[6]+i*header[11]) for i in range(header[12])]
    names=set()
    for section in sections:
        if section[1]!=2:continue
        strings=sections[section[6]];table=obj[strings[4]:strings[4]+strings[5]]
        for offset in range(section[4],section[4]+section[5],section[9]):
            name,info,_,index,_,size=struct.unpack_from('<IBBHQQ',obj,offset)
            if info&15==2 and info>>4 in (1,2) and index and size:
                names.add(table[name:table.index(b'\0',name)].decode())
    return names-{'__wk_load_test'}


def missing_global_checks(definitions,checks):
    return sorted(definitions-{x['function'] for x in checks if x['verdict']=='admitted'})


def prepare(runner, captured, build, raw, parent):
    # Reuse the canonical assembly census input, not old binding/prepare output.
    # Binding producers run on the real full source module, including writers.
    catalog = ROOT/'.build/wk-hub-checks/assembly-catalog.json'
    active_catalog = ROOT/'.build/wk-whole-kernel'/parent.name.removeprefix('wk-')/'assembly-catalog.json'
    if active_catalog.is_file():
        catalog.parent.mkdir(parents=True,exist_ok=True)
        catalog.write_bytes(active_catalog.read_bytes())
    if not catalog.is_file():
        raise RuntimeError('full watcher assembly census is unavailable: '+str(active_catalog))
    with tarfile.open(ROOT/'results/p-asm-files-20261007.tar.gz') as archive:
        image = archive.extractfile('p-asm-files-20261007/image.elf').read()
    env = dict(runner.environment(), EBPFOS_ASM_FILES_CATALOG=str(catalog),
               EBPFOS_ASM_FILES_FEATURES=str(runner.CANONICAL/'feature-bits.tsv'),
               EBPFOS_ASM_FILES_IMAGE='-', EBPFOS_ASM_FILES_REPORT=str(build/'assembly-report.json'))
    source = runner.prepare_native_set(build, raw, runner.CANONICAL/'linked-ir.bc')
    rc, text = runner.cached_command('image/assembly',
        ['opt-18', '-load-pass-plugin='+str(build/'kop-bindings.so'),
         '-load-pass-plugin='+str(build/'asm-files.so'),
         '-passes='+assembly_passes(runner),
         source, '-o', build/'assembly.bc'],
        raw/'assembly-files.gz', {'image':source,'catalog':catalog},
        {'unit':build/'assembly.bc','report':build/'assembly-report.json'}, env,
        timeout=1800, input_bytes=image)
    del image
    if rc: raise RuntimeError('source assembly preparation: '+text[-2000:])
    packed(raw/'assembly-report.json.gz', (build/'assembly-report.json').read_bytes())
    bound = runner.prepare_call_bindings(build, raw)
    output = build/'prepared/linked.bc'
    recipe=dict(kind='image/prepare',input=runner.CACHE.file(bound),reader=runner.CACHE.file(build/'units'),
                linker_map=runner.CACHE.file(runner.CANONICAL/'linker.map'),context=runner.CACHE.context)
    rc, text = runner.CACHE.command(recipe,
        [build/'units','--input',bound,'--out',build/'prepared','--prepare',
         '--linker-map',runner.CANONICAL/'linker.map'], raw/'prepare.gz', {'unit':output},runner.invoke,timeout=600)
    if rc: raise RuntimeError('source unit preparation: '+text[-2000:])
    return output


def compile_selected(runner, build, raw, prepared, inventory, names, rows):
    from compile_results import CompileResults
    indices = {x['function']:int(x['id']) for x in inventory}
    names = sorted(set(names)-{x['function'] for x in rows.values()})
    if not names: return
    work = build/'source-units'; work.mkdir(exist_ok=True)
    outputs = {str(indices[n]):work/(str(indices[n])+'.bc') for n in names}
    recipe=dict(kind='hubs/extraction',input=runner.CACHE.file(prepared),reader=runner.CACHE.file(build/'units'),
                functions=names,context=runner.CACHE.context)
    rc, text = runner.CACHE.command(recipe,
        [build/'units','--input',prepared,'--out',work,'--select-function='+','.join(names)],
        raw/'extraction'/('selection-'+str(len(rows))+'.gz'), outputs,runner.invoke,timeout=600)
    if rc: raise RuntimeError('selected extraction: '+text[-2000:])
    outcomes = CompileResults(runner, build)
    for name in names:
        index = indices[name]; source = work/(str(index)+'.bc')
        input_hash = runner.CACHE.blob(source.read_bytes())
        row = outcomes.restore(input_hash, index, name, raw)
        if row is None:
            folder = work/str(index); folder.mkdir(exist_ok=True)
            logs = raw/'compile'/str(index)
            resumed = outcomes.resume(input_hash, folder, logs)
            actual_source, planned = resumed if resumed else (source, outcomes.stages)
            stage, text, obj = runner.lower(build, actual_source, folder, logs, planned,
                                            outcomes.capture_prefix(input_hash, logs))
            row = dict(id=index,function=name,compiled=bool(obj),compiler_stage=stage,
                       compiler_message=runner.message(text),instructions=None,admitted=False,
                       verification='pending',shared_state_external=True,input_ir_hash=input_hash)
            object_bytes = unit_bytes = None
            if obj:
                row['instructions'] = runner.instruction_count(obj, name)
                object_bytes = obj.read_bytes(); unit_bytes = (folder/'types.bc').read_bytes()
                runner.packed_compiler_output(raw/'objects'/f'{index}.o.gz', object_bytes)
                runner.packed_compiler_output(raw/'units'/f'{index}.bc.gz', unit_bytes)
            outcomes.save(row, object_bytes, unit_bytes, {p.name:p.read_bytes() for p in logs.glob('*.gz')})
            shutil.rmtree(folder)
        row.update(admitted=False,own_body_verdict='not_checked' if row['compiled'] else 'not_compiled',verification='pending' if row['compiled'] else 'not_compiled')
        rows[index] = row
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda x:x['id']))
        source.unlink()
        print('hub compile',name,row['compiled'],row['compiler_stage'],flush=True)


def scoped(revision, parent, raw, build, kernel_build=None):
    captured = snapshot(ROOT, revision, store=build/'sources')
    # A new process imports only this commit's compiler/orchestration siblings.
    sys.path.insert(0,str(captured.runner.parent))
    runner = importlib.import_module('run')
    runner.ROOT = ROOT
    from cache import Cache
    from compiled_calls import retain
    from reachability import Reachability
    from report import refresh_preparation_failures, enrich_compiler_failures, cause, complete_functions
    identity = read(parent/'identity.json.gz')
    runner.configure_image(argparse.Namespace(kernel_build=kernel_build or identity['kernel_build']),
                           None if kernel_build else identity)
    library = configure_scope_inputs(runner, build, raw)
    runner.CACHE = Cache(ROOT/'results/wk-cache', raw)
    runner.CACHE.context = dict(image=runner.digest(runner.image_binary()),btf=runner.digest(runner.image_btf()),
        ir=runner.digest(runner.CANONICAL/'linked-ir.bc'),source_btf=runner.digest(runner.CANONICAL/'vmlinux.btf'),
        source_table=runner.digest(runner.CANONICAL/'p-source-table.tsv'),features=runner.digest(runner.CANONICAL/'feature-bits.tsv'),
        libbpf=runner.digest(library),llvm=runner.digest(Path(subprocess.check_output(['llvm-config-18','--libdir'],text=True).strip())/'libLLVM.so'))
    if getattr(runner, 'NATIVE_SET', None):
        runner.CACHE.context['native_set'] = runner.digest(build/'inputs/native-set.def')
    rows = {}
    try:
        build_all(runner,captured,ROOT,build,raw,4)
        runner.TOOLS = captured.root/'tools/componentizer'
        prepared = prepare(runner,captured,build,raw,parent)
        rc,text = runner.inventory_table(build,prepared,build/'inventory',raw/'inventory.gz','image/prepared-inventory')
        if rc: raise RuntimeError(text)
        inventory = list(csv.DictReader((build/'inventory/functions-0.tsv').open(),delimiter='\t'))
        runner.packed(raw/'functions.tsv.gz',(build/'inventory/functions-0.tsv').read_bytes())
        from native_dependencies import native_rows
        selected = source_closure({x['function']:x for x in inventory})
        rows.update({index:row for index,row in native_rows(inventory).items()
                     if row['function'] in selected})
        for _ in range(len(inventory)+1):
            graph = {x['function']:x for x in inventory}
            needed = source_closure(graph)
            compile_selected(runner,build,raw,prepared,inventory,needed,rows)
            inventory = retain(runner,build,raw,inventory,rows)
            graph = {x['function']:x for x in inventory}
            if source_closure(graph) <= {x['function'] for x in rows.values()}: break
        else: raise RuntimeError('compiled dependency closure did not settle')
        compiler = {p.name:runner.digest(p) for p in build.iterdir() if p.is_file() and (p.name.endswith('.so') or p.name in {'units','driver','linker','loader','field-tool','result-codec','compiled-calls'})}
        inputs=dict(identity['input'])
        for name in ('linked-ir.bc','p-source-table.tsv','linker.map'):inputs[name]=runner.digest(runner.CANONICAL/name)
        inputs['source_btf']=runner.CACHE.context['source_btf']
        inputs['vmlinux.btf']=runner.CACHE.context['btf']
        inputs['image.bzImage']=runner.CACHE.context['image']
        inputs['libbpf.a']=runner.CACHE.context['libbpf']
        from cache import key
        measured_identity = dict(identity,input=inputs,git=revision,compiler=compiler,lowering_stages=runner.stages(build,None,None),scope='selected hubs and required real callee units',kernel_build=str(runner.KERNEL_BUILD),parent_source_key=identity['source_key'])
        if kernel_build:
            from kernel_comparison import configuration_delta
            measured_identity['kernel_configuration_delta']=configuration_delta(runner.CANONICAL/'kernel.config',runner.KERNEL_BUILD/'.config')
        measured_identity['source_key']=key(dict(revision=revision,compiler=compiler,context=runner.CACHE.context,stages=measured_identity['lowering_stages']))
        measured_identity['compiler_snapshot']=None
        packed(raw/'identity.json.gz',measured_identity)
        packed(raw/'prepared-image.json.gz',dict(sha256=runner.CACHE.file(prepared),context=runner.CACHE.context,bytes=prepared.stat().st_size))
        rc,names = runner.cached_command('image/source-names',[build/'driver','--input',runner.CANONICAL/'linked-ir.bc','--out','/dev/null','--source-names'],raw/'source-names.gz',{'unit':runner.CANONICAL/'linked-ir.bc'}, {})
        if rc: raise RuntimeError(names)
        runner.packed(raw/'function-debug-names.tsv.gz',names.encode())
        from subprograms import configure_names
        configure_names(line.split('\t') for line in names.splitlines())
        fields, scalar, sites = (build/x for x in ('field-authority.tsv','scalar-authority.tsv','write-sites.tsv'))
        rc,text = runner.cached_command('image/field-authority',
            [build/'field-tool','--input',prepared,'--btf',runner.image_btf(),'--table',scalar,'--report',sites,'--load-table',fields],
            raw/'field-authority.gz',{'unit':prepared,'btf':runner.image_btf()}, {'scalar':scalar,'sites':sites,'fields':fields},timeout=600)
        if rc: raise RuntimeError('source field authority: '+text[-2000:])
        for path in (fields,scalar,sites): runner.packed(raw/(path.name+'.gz'),path.read_bytes())
        reach = Reachability(graph); by_name={x['function']:x for x in rows.values()}; load=[]
        for name,row in by_name.items():
            if not row['compiled']: continue
            members, externals, indirect = reach(name)
            missing=sorted(n for n in members if n not in by_name or not by_name[n]['compiled'])+sorted(externals)
            if missing or indirect:
                row.update(verification='dependency not compiled',dependency_status='dependency not compiled',blocking_callees=missing,verifier_class='uncompiled_callee',verifier_message=', '.join(missing) or 'unresolved indirect call')
            else: load.append(row['id'])
        # Only closed real-body preparations reach libbpf. No placeholder roots.
        runner.assemble_all(build,raw,prepared,inventory,rows,2,indices=load)
        refresh_preparation_failures(raw,list(rows.values()))
        ready=[i for i in load if rows[i]['verification']=='ready']
        runner.verify_all(build,raw,ready,rows,1,128)
        from subprograms import collect_evidence
        named=collect_evidence(rows.values())
        enrich_compiler_failures(raw,list(rows.values()))
        for row in rows.values():
            if not row['compiled'] and not row.get('native_entry'):row['own_body_verdict']='not_compiled'
            row['normalized_cause']=None if row['admitted'] else cause(row)
        audit_scoped(runner,build,raw,rows,ready,measured_identity)
        bindings = read(raw/'static-bindings.json.gz')['bindings']
        binding_by_name={x['entry']:x for x in bindings}
        board_rows=[]
        for name in HUBS:
            native = native_hub_entry(name, graph)
            if native:
                board_rows.append(dict(function=name,compiled=False,own_body_verdict='native',
                    reason='original native kfunc: '+native+'; caller prototype checks pending',
                    owner=HUBS[name],measurement=by_name[native]))
                continue
            row=by_name.get(name)
            if row is None:
                binding=binding_by_name.get(name,{})
                reason='binding unavailable: '+(', '.join(binding.get('unknown',[])) or 'no real definition')
                board_rows.append(dict(function=name,compiled=False,own_body_verdict='not compiled',reason=reason,owner=HUBS[name],binding=binding))
            else:
                reason='none' if row['admitted'] else row['normalized_cause']
                if row['admitted'] and row.get('load_verification') not in (None,'admitted'):
                    reason='later loaded-body barrier: '+str(row.get('load_verifier_class') or row.get('load_verifier_message'))
                if row.get('verification')=='link_failure' and row.get('preparation_cause'):reason='linked '+row['preparation_cause']
                if row.get('dependency_status'):reason='dependency not compiled: '+', '.join(row['blocking_callees'][:3])
                if row.get('load_verification')=='libbpf_failure' and row.get('load_verifier_message'):
                    reason=row['load_verifier_message']
                board_rows.append(dict(function=name,compiled=row['compiled'],own_body_verdict=row['own_body_verdict'].replace('_',' '),reason=reason,owner=HUBS[name],measurement=row))
        closure_graph={n:dict(graph[n]) for n in by_name}
        for index in ready:
            root=rows[index]
            definitions=global_bodies(gzip.decompress((raw/'load-objects'/f'{index}.o.gz').read_bytes()))
            unchecked=missing_global_checks(definitions,[x for x in named if x['load_id']==index])
            if unchecked:
                root['loaded_global_bodies_not_admitted']=unchecked
                closure_graph[root['function']]['indirect']='1'
        closed=complete_functions(list(rows.values()),closure_graph)
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda x:x['id']))
        result=dict(scope_names=list(HUBS),revision=revision,parent=str(parent.relative_to(ROOT)),rows=board_rows,required_real_units=len(rows),compiled=sum(x['compiled'] for x in rows.values()),admitted=sum(x['admitted'] for x in rows.values()),closure_complete=len(closed),closed_names=sorted(closed),named_subprograms=named,operations=dict(runner.CACHE.counts),image=measured_identity['input']['image.bzImage'],btf=measured_identity['input']['vmlinux.btf'],loader=compiler['loader'],protocol=runner.load_protocol(raw),entries_executed=False)
        packed(raw/'result.json.gz',result)
        print('hub scoped result',json.dumps(result),flush=True)
    finally:
        runner.packed_rows(raw/'per-function.jsonl.gz',sorted(rows.values(),key=lambda x:x['id']))
        # Hub receipts must not consume the full-run completed-manifest quota.
        runner.CACHE.close(False)


def audit_scoped(runner,build,raw,rows,ready,identity):
    """Audit actual triplets and exact receipts without another guest."""
    from retention import load_records
    from cache import verdict_key
    from subprograms import collect_evidence
    import copy
    recovered=copy.deepcopy(rows);seen=set();cached_receipts=0
    for archive in sorted((raw/'kvm').glob('*.tar.gz')):
        for index,payload in load_records(archive):
            if set(payload)!={'json','verifier','libbpf'}:continue
            if index in seen:raise RuntimeError('duplicate scoped load evidence')
            seen.add(index)
            runner.apply_verdict(recovered[index],json.loads(payload['json']),payload['verifier'].decode(errors='replace'),payload['libbpf'].decode(errors='replace'))
            obj=gzip.decompress((raw/'load-objects'/f'{index}.o.gz').read_bytes())
            key=verdict_key(obj,identity['input']['image.bzImage'],identity['input']['vmlinux.btf'],identity['compiler']['loader'],runner.load_protocol(raw))
            saved=runner.CACHE.read_packed_record(key)
            # Fresh raw triplets remain execution evidence even when policy
            # deliberately leaves a resource/measurement failure uncached.
            if key!=rows[index]['verdict_cache_key'] or (saved is not None and saved[1]!=payload):raise RuntimeError('scoped receipt differs from actual load evidence')
            cached_receipts+=saved is not None
    if seen!=set(ready):raise RuntimeError('missing scoped load triplets')
    collect_evidence(recovered.values())
    for index,row in rows.items():
        if row['admitted']!=recovered[index]['admitted'] or row['own_body_verdict']!=recovered[index]['own_body_verdict']:raise RuntimeError('scoped own-body evidence differs')
    packed(raw/'audit.json.gz',dict(complete_triplets=len(seen),exact_keys=len(seen),exact_receipts=cached_receipts,uncached_raw_triplets=len(seen)-cached_receipts,own_body_evidence_matches=True,kvm_calls=0))


def hub_comparison(previous, current):
    """Compare the fixed board population, independently of callee growth."""
    if previous is None:
        return None
    def states(result):
        closed=set(result.get('closed_names',[]))
        return {row['function']:dict(compiled=bool(row['compiled']),
            own_body_admitted=row['own_body_verdict']=='admitted',
            closure_complete=row['function'] in closed)
            for row in result['rows'] if row['function'] in HUBS}
    before,after=states(previous),states(current)
    matched=sorted(set(before) & set(after))
    before={name:before[name] for name in matched}
    after={name:after[name] for name in matched}
    totals=lambda rows:{key:sum(row[key] for row in rows.values())
                        for key in ('compiled','own_body_admitted','closure_complete')}
    a,b=totals(before),totals(after)
    return dict(matched_hubs=matched,previous=a,current=b,delta={key:b[key]-a[key] for key in a},
        verdict_changes={name:dict(previous=before[name],current=after[name])
                         for name in matched if before[name]!=after[name]},
        diagnostic_changes={row['function']:dict(previous=old['reason'],current=row['reason'])
            for row in current['rows'] for old in previous['rows']
            if row['function']==old['function'] and row['reason']!=old['reason']})


def previous_hub_result():
    target=HERE/'hubs.json'
    if not target.is_file():return None,None
    board=json.loads(target.read_text());reference=board.get('raw')
    if not reference:
        # Older boards already link their actual completed extract.
        match=re.search(r'docs/history/wk-runs/(wk-hubs-[0-9TZ]+)\.md',board.get('note',''))
        if match:reference='results/'+match[1]
    if not reference:return None,None
    path=ROOT/reference/'result.json.gz'
    return (reference,read(path)) if path.is_file() else (None,None)


def comparison_baseline(current, raw):
    """Prefer the same measured hub population and verifier image/BTF."""
    context=(current.get('image'),current.get('btf'))
    names={row['function'] for row in current['rows']}
    if all(context):
        for candidate in sorted((ROOT/'results').glob('wk-hubs-*'),reverse=True):
            if candidate.name>=raw.name:continue
            path=candidate/'result.json.gz'
            try:previous=read(path)
            except (OSError,EOFError,ValueError):continue
            if ((previous.get('image'),previous.get('btf'))==context and
                {row['function'] for row in previous.get('rows',[])}==names):
                return str(candidate.relative_to(ROOT)),previous,'same image/BTF and hub population'
    reference,previous=previous_hub_result()
    return reference,previous,'context or population transition'


def publish(raw, revision, error=None, pending=False):
    stem=raw.name;history=ROOT/'docs/history/wk-runs';md=history/(stem+'.md');extract=history/(stem+'.csv')
    result=read(raw/'result.json.gz') if (raw/'result.json.gz').exists() else {}
    comparison=None
    if result and not error and not pending:
        saved=raw/'hub-comparison.json.gz'
        if saved.is_file():comparison=read(saved)
        else:
            reference,previous,context=comparison_baseline(result,raw)
            comparison=hub_comparison(previous,result)
            if comparison is not None:
                comparison['previous_raw']=reference
                comparison['comparison_context']=context
                comparison['previous_image']=previous.get('image')
                comparison['previous_btf']=previous.get('btf')
                packed(saved,comparison)
    buffer=io.StringIO();writer=csv.writer(buffer,lineterminator='\n');writer.writerow(['scope','function','metric','value'])
    for row in result.get('rows',[]):
        for field in ('compiled','own_body_verdict','reason','owner'):writer.writerow(['hub',row['function'],field,row[field]])
    for key,value in result.get('operations',{}).items():writer.writerow(['P9 operations','',key,value])
    for key in ('revision','parent','required_real_units','compiled','admitted','closure_complete','closed_names','image','btf','loader','protocol','entries_executed'):writer.writerow(['scoped context','',key,result.get(key)])
    if comparison is not None:
        writer.writerow(['fixed selected-hub delta','','previous_raw',comparison['previous_raw']])
        for key in ('comparison_context','previous_image','previous_btf'):
            writer.writerow(['fixed selected-hub delta','',key,comparison.get(key)])
        writer.writerow(['fixed selected-hub delta','','matched_hubs',comparison['matched_hubs']])
        for key,value in comparison['delta'].items():writer.writerow(['fixed selected-hub delta','',key,value])
        for name,change in comparison['diagnostic_changes'].items():
            for side,value in change.items():writer.writerow(['hub diagnostic change',name,side,value])
    if error:writer.writerow(['incomplete check','','failure',error])
    if error and (raw/'per-function.jsonl.gz').is_file():
        with gzip.open(raw/'per-function.jsonl.gz','rt') as stream:
            for row in map(json.loads,stream):
                for key in ('compiled','own_body_verdict','verification','compiler_stage','compiler_message'):
                    writer.writerow(['partial measured unit',row['function'],key,row.get(key)])
    if pending:writer.writerow(['incomplete check','','state','running; no completed measurement'])
    extract.write_text(buffer.getvalue());packed(raw/'key-data.csv.gz',extract.read_bytes())
    summary=(f"Checks {result.get('required_real_units')} required real source units: {result.get('compiled')} emit, {result.get('admitted')} own bodies admit, {result.get('closure_complete')} recorded closures complete. " if result else 'The scoped controller has no completed measurement. ')
    image_note=f"Verifier image SHA256 `{result['image']}`. " if result.get('image') else ''
    summary+=image_note
    delta_note=''
    if comparison is not None:
        delta='/'.join(f'{comparison["delta"][key]:+d}' for key in ('compiled','own_body_admitted','closure_complete'))
        context=comparison.get('comparison_context','recorded prior scope; image/population may differ')
        delta_note=f'Fixed selected-hub compiled/own-body/closure delta {delta} ({context}); {len(comparison["diagnostic_changes"])} diagnostic changes. '
        summary+=delta_note+'The callee set may grow; these deltas count only hubs present in both measurements. `hub-comparison.json.gz` retains the prior raw reference and states. No isolated-rule attribution. '
    md.write_text(f'# Scoped hub check {revision[:12]}\n\nRaw: `results/{stem}/`. [CSV extract]({stem}.csv).\n\n'+summary+'Only the selected board hubs and their actual source/emitted-call dependencies are compiled; source assembly/binding producers consume the real module and census. Canonical IR/BTF/images stay in place. Compiler sources come from the pushed commit; real reached-input P9 recipes and full-ELF/image/BTF/actual-loader/protocol verdict receipts remain in use. Entries are never executed. This is scoped feedback, not full-image admission or closure completion.\n\n'+(f'Actual failure: `{error}`. The board retains its last completed measurement.\n\n' if error else 'Checks are running; the board retains its last completed measurement.\n\n' if pending else 'Named own-body verdicts, preparation refusals and dependency-not-compiled states remain distinct in the consumed result and compressed P9 receipts. Real compiled callees remain global; no placeholders. The saved audit re-parses actual triplets and exact cache receipts; unmatched loaded-helper refusals also prevent closure completion.\n\n')+'Full watcher continues separately. After this analysis and CSV are pushed, unused raw and private build/source snapshots retire; board comparison results and legacy guest commands remain.\n')
    paths=[str(md.relative_to(ROOT)),str(extract.relative_to(ROOT))]
    if result and not error and not pending:
        previous_path=HERE/'hubs.json'
        previous_board=json.loads(previous_path.read_text()) if previous_path.is_file() else {}
        merged={row['function']:row for row in previous_board.get('rows',[])}
        merged.update({row['function']:row for row in result['rows']})
        board=dict(rows=list(merged.values()),raw=str(raw.relative_to(ROOT)),note=f"Pushed rules `{revision[:12]}`; verifier image `{(result.get('image') or 'unavailable')[:12]}`; [scoped evidence/CSV](../../docs/history/wk-runs/{stem}.md). "+delta_note+f"Measured hubs: {', '.join(row['function'] for row in result['rows'])}; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.")
        target=HERE/'hubs.json';temporary=target.with_suffix('.json.tmp');temporary.write_text(json.dumps(board,indent=2)+'\n');temporary.replace(target)
        status=HERE/'STATUS.md';status.write_text(merge(status.read_text(),board));paths += [str(target.relative_to(ROOT)),str(status.relative_to(ROOT))]
    for n,args in enumerate([['git','add','--',*paths],['git','diff','--cached','--check','--',*paths],['git','commit','--only','-m','WK: publish scoped selected-hub incremental check','--',*paths],['git','push','origin','main']]):
        while (ROOT/'.git/index.lock').exists():time.sleep(1)
        attempt=0
        already_published=False
        while True:
            p=subprocess.run(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);packed(raw/'git'/f'{n}-{attempt}.gz',p.stdout)
            if p.returncode and (b'index.lock' in p.stdout or b'cannot lock ref' in p.stdout) and attempt<3:
                attempt+=1;time.sleep(1);continue
            if p.returncode and n==3:
                # Another shared-checkout push may already have published
                # our committed evidence while this push was rejected.
                try:
                    already_published=all(subprocess.check_output(
                        ['git','show','origin/main:'+path],cwd=ROOT)==(ROOT/path).read_bytes()
                        for path in paths[:2])
                except subprocess.CalledProcessError:
                    already_published=False
                if already_published:
                    print('hub analysis/CSV already published by concurrent push',flush=True)
                    break
            break
        if p.returncode and not already_published:
            if n==2 and all(subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT)==(ROOT/path).read_bytes() for path in paths):continue
            raise RuntimeError('hub publication failed: '+p.stdout.decode()[-1500:])
    for path in paths[:2]:
        if subprocess.check_output(['git','show','origin/main:'+path],cwd=ROOT)!=(ROOT/path).read_bytes():raise RuntimeError('hub analysis/extract not published')
    if not pending and (raw/'per-function.jsonl.gz').is_file():
        for name in ('load-objects','objects','units'):shutil.rmtree(raw/name,ignore_errors=True)


def retain_scope_manifests(raw):
    folder=ROOT/'results/wk-cache/manifests';path=folder/(raw.name+'.json.gz')
    if not path.is_file():return
    data=read(path);data.update(complete=False,scoped_complete=True)
    packed(path,data)
    completed=[]
    for candidate in folder.glob('wk-hubs-*.json.gz'):
        saved=read(candidate)
        if saved.get('scoped_complete'):completed.append((saved['observed_unix'],candidate))
    # Analyses/extracts were pushed before these manifest references retire.
    for _,candidate in sorted(completed)[:-2]:candidate.unlink()


def retire_scope(raw):
    # Publication/cleanup belongs to the live controller, not the measured
    # compiler's frozen siblings installed on sys.path by scoped().
    spec=importlib.util.spec_from_file_location('wk_hub_retention',HERE/'retention.py')
    policy=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    policy.retire_published_payload(raw,keep={'result.json.gz','hub-comparison.json.gz'})


def exception_output(exception):
    """Keep captured tool diagnostics as well as the command/exit status."""
    parts = [getattr(exception, 'output', None), getattr(exception, 'stderr', None)]
    return b'\n'.join(part if isinstance(part, bytes) else str(part).encode()
                      for part in parts if part)


def check(revision,parent,kernel_build=None):
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');raw=ROOT/'results'/('wk-hubs-'+stamp);raw.mkdir()
    build=ROOT/'.build/wk-hub-checks'/stamp;build.mkdir(parents=True)
    packed(raw/'controller.py.gz',Path(__file__).read_bytes());error=None
    publish(raw,revision,pending=True)
    try:scoped(revision,parent,raw,build,kernel_build)
    except BaseException as exception:
        detail=exception_output(exception)
        error=str(exception)
        if detail:error+=' Output: '+detail.decode(errors='replace')[-4000:].replace('\n',' | ')
        packed(raw/'failure.txt.gz',traceback.format_exc().encode()+b'\n'+detail)
        print(error,flush=True)
    publish(raw,revision,error)
    shutil.rmtree(build)
    retain_scope_manifests(raw)
    retire_scope(raw)
    if error:raise RuntimeError('scoped check incomplete (published): '+error)
    return raw


def watch(parent):
    state=ROOT/'.build/wk-hub-checks-state.json'
    saved=json.loads(state.read_text()) if state.exists() else {}
    cursor=saved.get('cursor',git('rev-parse','refs/remotes/origin/main'))
    incomplete=saved.get('incomplete',[])
    completed=saved.get('last_completed')
    guest_context=saved.get('guest_context')
    if guest_context is None:
        _,previous=previous_hub_result()
        if previous:guest_context=[previous.get('image'),previous.get('btf')]
    retries=0
    def persist():
        state.write_text(json.dumps(dict(cursor=cursor,last_completed=completed,
            incomplete=incomplete,guest_context=guest_context)))
    def attempt(revision):
        nonlocal completed,retries,guest_context
        selected=latest_prepared_parent(parent)
        p=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--revision',revision,'--parent',str(selected)],cwd=ROOT)
        if p.returncode:
            if revision not in incomplete:incomplete.append(revision)
            retries+=1
            print('hub check incomplete; evidence retained; full watcher continues:',revision,flush=True)
        else:
            # A completed current scope supersedes older retry work. Their
            # published failures remain failures, never inferred verdicts.
            incomplete.clear()
            completed=revision;retries=0
            _,result=previous_hub_result()
            guest_context=[result['image'],result['btf']]
        persist()
    if not saved:attempt(cursor)
    while True:
        ran=False
        for revision in pushed_events(cursor):
            changed=rule_change(cursor,revision)
            if changed:
                print('pushed hub rules',revision,changed,flush=True)
                attempt(revision);ran=True
            cursor=revision;persist()
        if not ran and prepared_guest_context(latest_prepared_parent(parent))!=guest_context and retries<3:
            print('prepared verifier guest changed; scoped hub refresh',flush=True)
            attempt(cursor);ran=True
        if not ran and incomplete and retries<3:
            time.sleep(60);attempt(incomplete[-1])
        else:time.sleep(10)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--parent',type=Path,required=True);parser.add_argument('--revision');parser.add_argument('--watch',action='store_true');parser.add_argument('--kernel-build',type=Path);parser.add_argument('--hub',action='append',choices=list(HUBS));args=parser.parse_args()
    if args.hub:
        globals()['HUBS']={name:HUBS[name] for name in args.hub}
    if args.watch and (args.hub or args.kernel_build):
        parser.error('candidate image/hub selection applies to one scoped check')
    if args.watch:
        lock=(ROOT/'.build/wk-hub-checks.lock').open('a')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        watch(args.parent.resolve())
    else:
        revision=git('rev-parse',args.revision or 'refs/remotes/origin/main');subprocess.run(['git','merge-base','--is-ancestor',revision,'refs/remotes/origin/main'],cwd=ROOT,check=True)
        check(revision,latest_prepared_parent(args.parent.resolve()),args.kernel_build.resolve() if args.kernel_build else None)


if __name__=='__main__':main()
