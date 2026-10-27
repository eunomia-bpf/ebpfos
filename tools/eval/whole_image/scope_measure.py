#!/usr/bin/env python3
"""Measure a scope option over the completed census using real compiled units.

The existing linker and loader check all affected callers and providers.
Unchanged functions retain their measured baseline outcomes. No missing
provider is replaced and native C boundaries remain explicit.
"""
import argparse
import copy
import csv
import gzip
import json
import os
from pathlib import Path
import shutil
import sys
import time

CODE=Path(__file__).resolve().parent
ROOT=CODE.parents[2]
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
import run as runner
from runtime.link.source_checks import checked_stages
from source_callsite_types import SourceCallsiteTypes
from scope_load import verify
from subprograms import collect_evidence, configure_names
from report import complete_functions
from native_dependencies import ebpf_callees
from compiled_calls import unresolved_direct_calls, refuse_missing_calls
from scope_affected import closed_functions
from scope_compile_failures import apply_compiler_pairs


def packed(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode(),mtime=0))


def read_rows(source):
    result={}
    for leaf in ['per-function.jsonl.gz','auxiliary-functions.jsonl.gz']:
        with gzip.open(source/leaf,'rt')as stream:
            for line in stream:
                row=json.loads(line)
                # These overlapping lists are recomputed from the actual
                # graph; retaining them all would require several GB.
                for key in ['blocking_callees','partial_compiled_members']:row.pop(key,None)
                result[int(row['id'])]=row
    return result


def complete_source_functions(rows,graph,native_fields):
    # C permits a native callback boundary for body admission. That boundary
    # remains an external native dependency in the fixed headline.
    proof_graph={name:dict(record,native_callees=','.join(sorted(
        set(filter(None,record.get('native_callees','').split(',')))-native_fields)))
        for name,record in graph.items()}
    return complete_functions(rows,proof_graph)


def restore_compiler_states(rows, before, inputs, option, load_outcome):
    """Join saved compiler failures without replacing current verifier results."""
    for entry in inputs:
        index = int(entry['id']); previous = before[index]
        result = load_outcome(entry)
        pair = dict(id=str(index), function=entry['function'],
                    before_compiled=str(previous['compiled']),
                    **{option+'_compiled': str(result['compiled']), option+'_stage': result['stage']})
        projected = apply_compiler_pairs([previous], [pair], option, lambda _: result)[0]
        for field in ['compiled', 'compiler_stage', 'compiler_message',
                      'compiler_cause', 'compiler_diagnostic']:
            rows[index][field] = projected.get(field)
        rows[index]['input_ir_hash'] = entry[option+'_SHA256']
        unchanged = (previous.get('input_ir_hash') == entry[option+'_SHA256'] and
                     previous['compiled'] == result['compiled'] and
                     previous['compiler_stage'] == result['stage'])
        rows[index]['instructions'] = previous.get('instructions') if unchanged else None


def preparation_retry_resume(raw, rows, selected):
    """Resume unfinished members of an already started host retry pass."""
    recorded = set()
    for path in (raw/'preparation-retries').glob('*/failures.json.gz'):
        with gzip.open(path, 'rt') as stream:
            recorded.update(map(int, json.load(stream)))
    if not recorded or not recorded <= set(selected):
        raise ValueError('resume requires a recorded retry pass for this selection')
    pending = {index for index in selected
               if rows[index]['compiled'] and rows[index]['verification'] == 'pending'}
    if pending-recorded:
        raise ValueError('unfinished first-pass preparations remain outside the retry pass')
    return dict(recorded_ids=sorted(recorded), pending_ids=sorted(pending),
                completed_retry_members=len(recorded-pending), additional_retry_pass=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['config','compiled','variants','inputs','work','raw','report']:
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--option',choices=['A','B','C'],required=True)
    p.add_argument('--calls',type=Path);p.add_argument('--module',type=Path)
    p.add_argument('--leaf-controls',action='store_true',help='Only paired compiled leaves; no whole-image delta')
    p.add_argument('--compiler-baseline',action='store_true',help='Measure variant now; compare only after baseline KVM completes')
    p.add_argument('--compare-only',action='store_true',help='Join completed affected loads with the completed baseline')
    p.add_argument('--wait-for-results',action='store_true',help='Wait for both completed reports before a comparison-only join')
    p.add_argument('--resume-preparation-retries',action='store_true',
        help='Resume an interrupted host retry pass without retrying terminal stops again')
    p.add_argument('--affected',type=Path,help='Actual compiled-import dependency scan; retains source closure accounting')
    p.add_argument('--prepared-source',type=Path,help='Complete prepared variant for the baseline source-link path')
    p.add_argument('--codegen',type=Path,help='Measured instruction-selection repair; retain every other baseline tool')
    p.add_argument('--jobs',type=int,default=4);p.add_argument('--guest-jobs',type=int,default=2)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run']).resolve()
    if a.resume_preparation_retries and (not a.compiler_baseline or a.compare_only or a.leaf_controls):
        p.error('retry resumption requires a full compiler-baseline measurement')
    if a.compare_only and(a.compiler_baseline or a.leaf_controls):p.error('comparison requires a completed full baseline')
    if a.wait_for_results and not a.compare_only:p.error('waiting is only for the comparison-only join')
    if not a.leaf_controls and not a.prepared_source:p.error('whole-image comparison requires the complete prepared variant')
    work=a.work.resolve();raw=a.raw.resolve();report=a.report.resolve()
    if work.is_relative_to('/workspaces'):p.error('scratch must be on node disk')
    for folder in [work,raw,report]:folder.mkdir(parents=True,exist_ok=True)
    if a.wait_for_results:
        while True:
            try:
                summary=json.load(gzip.open(source/'summary.json.gz','rt'))
                measurement=json.load(gzip.open(raw/'measurement.json.gz','rt'))
                if summary.get('diagnostic')or summary.get('measured')!=20965:
                    raise ValueError('comparison requires a complete source census')
                if measurement['option']!=a.option:raise ValueError('affected report option mismatch')
            except(FileNotFoundError,EOFError,json.JSONDecodeError):
                packed(raw/'comparison-wait.json.gz',dict(option=a.option,baseline=str(source),
                    state='waiting for completed baseline and affected loads',admission_gain_measured=False))
                time.sleep(30)
            else:break
    identity=json.load(gzip.open(source/'identity.json.gz','rt'))
    compiler=dict(identity['compiler'])
    if a.codegen:compiler['bpf-codegen']=runner.digest(a.codegen.resolve())
    runner.KERNEL_BUILD=Path(config['image_btf']).resolve().parent
    runner.BPF_CPU=identity['bpf_cpu'];runner.CACHE=None
    for leaf,key in [('vmlinux','vmlinux.btf'),('arch/x86/boot/bzImage','image.bzImage')]:
        if runner.digest(runner.KERNEL_BUILD/leaf)!=identity['input'][key]:raise ValueError('baseline image mismatch')
    runner.FROZEN_STAGES=checked_stages([stage for stage in identity['lowering_stages']
        if stage[0]!='check-scope'],'direct','whole_image')
    if json.dumps(runner.FROZEN_STAGES)!=json.dumps(identity['lowering_stages']):
        raise ValueError('baseline must already disable inserted checks')
    build=work/'compiler';build.mkdir(exist_ok=True)
    for name,digest in compiler.items():
        target=build/name
        if not target.exists():
            data=a.codegen.resolve().read_bytes()if name=='bpf-codegen'and a.codegen else gzip.decompress((source/'compiler'/(name+'.gz')).read_bytes())
            target.write_bytes(data);target.chmod(0o755)
        if runner.digest(target)!=digest:raise ValueError('compiler mismatch: '+name)
    if a.codegen:
        (raw/'compiler').mkdir(exist_ok=True)
        (raw/'compiler/bpf-codegen.gz').write_bytes(gzip.compress((build/'bpf-codegen').read_bytes(),mtime=0))
    call_types=build/'source-callsite-types.json';call_types.write_bytes(gzip.decompress((source/'source-callsite-types.json.gz').read_bytes()))
    runner.SOURCE_CALLSITE_TYPES=SourceCallsiteTypes(call_types)
    with gzip.open(source/'functions.tsv.gz','rt')as stream:inventory=list(csv.DictReader(stream,delimiter='\t'))
    with gzip.open(source/'source-names.gz','rt')as stream:
        originals={line.split('\t',1)[0]for line in stream if '\t'in line}
    with gzip.open(source/'function-debug-names.tsv.gz','rt')as stream:
        names=list(csv.reader(stream,delimiter='\t'))
    if names:configure_names([(r[0],r[1])for r in names])
    with a.inputs.open()as stream:inputs=list(csv.DictReader(stream))
    if a.leaf_controls:
        before={}
        for path in (source/'rows').glob('*.json.gz'):
            row=json.load(gzip.open(path,'rt'));before[int(row['id'])]=row
    elif a.compiler_baseline:
        with gzip.open(source/'compilation-only.jsonl.gz','rt')as stream:
            before={int(row['id']):row for line in stream if(row:=json.loads(line))}
    else:
        while True:
            try:before=read_rows(source)
            except(FileNotFoundError,EOFError):
                if not a.wait_for_results:raise
                # The source summary is published just before its row stream.
                time.sleep(30)
            else:break
    for row in before.values():
        row.setdefault('verification','pending'if row['compiled']else'not_compiled')
        row.setdefault('admitted',False)
    if not a.leaf_controls and set(before)!={int(r['id'])for r in inventory}:
        raise ValueError('baseline must contain every original and helper outcome')
    graph={r['function']:r for r in inventory};changed=set()
    replacements={}
    for path in a.variants.glob('functions-*.tsv'):
        with path.open()as stream:
            replacements.update({r['function']:r for r in csv.DictReader(stream,delimiter='\t')})
    native=set()
    emitted={}
    with gzip.open(source/'compiled-calls.tsv.gz','rt')as stream:
        for entry in csv.DictReader(stream,delimiter='\t'):
            emitted[int(entry['id'])]=set(filter(None,entry['callees'].split(',')))
    if a.option=='C':
        if not a.calls or not a.module:p.error('C requires --calls and --module')
        calls=json.load(gzip.open(a.calls,'rt'));native={r['name']for r in calls['native_interfaces']}
    for entry in inputs:
        obj=a.compiled/a.option/'objects'/(entry['id']+'.o.gz')
        if obj.is_file():
            record=replacements[entry['function']]
            emitted[int(entry['id'])]=unresolved_direct_calls(gzip.decompress(obj.read_bytes()))
            targets=set(filter(None,record['callees'].split(',')))
            targets|=emitted[int(entry['id'])]
            record['callees']=','.join(sorted(targets))
    if a.leaf_controls:
        selected_inputs=[]
        for entry in inputs:
            index=int(entry['id']);record=replacements[entry['function']]
            actual=set(ebpf_callees(record))-native
            result=json.load(gzip.open(a.compiled/a.option/(str(index)+'.json.gz'),'rt'))
            if index in before and result['compiled'] and not actual and not int(record['indirect']):
                selected_inputs.append(entry)
        inputs=selected_inputs;indices={int(r['id'])for r in inputs}
        before={index:row for index,row in before.items()if index in indices}
        inventory=[r for r in inventory if int(r['id'])in indices]
        graph={r['function']:r for r in inventory}
    rows=copy.deepcopy(before)
    for entry in inputs:
        index=int(entry['id']);name=entry['function']
        if entry['before_SHA256']!=before[index]['input_ir_hash']:raise ValueError('baseline source mismatch: '+name)
        replacement=replacements[name]
        # C's report describes generated interfaces, never callback targets.
        # Join only interfaces actually called in this extracted function.
        if native:
            marked=set(filter(None,replacement['native_callees'].split(',')))
            marked|=set(replacement['callees'].split(','))&native
            replacement['native_callees']=','.join(sorted(marked))
        graph[name]=replacement
        result=json.load(gzip.open(a.compiled/a.option/(str(index)+'.json.gz'),'rt'))
        rows[index].update(compiled=result['compiled'],compiler_stage=result['stage'],
            input_ir_hash=entry[a.option+'_SHA256'])
        if entry['before_SHA256']!=entry[a.option+'_SHA256']:changed.add(name)
    # A provider or import contract can change any transitive caller's loaded
    # object. Use both graphs so removed edges cannot hide affected callers.
    reverse={name:set()for name in graph}
    for record in [*inventory,*graph.values()]:
        for callee in record['callees'].split(','):
            if callee in reverse:reverse[callee].add(record['function'])
    affected=set(changed);pending=list(changed)
    while pending:
        for caller in reverse[pending.pop()]-affected:affected.add(caller);pending.append(caller)
    source_affected=set(affected)
    closed_before=closed_functions(inventory,{r['function']:r['compiled']for r in before.values()})
    closed_after=closed_functions(list(graph.values()),{r['function']:r['compiled']for r in rows.values()})
    if a.affected:
        actual=json.load(gzip.open(a.affected,'rt'))
        if actual['option']!=a.option:raise ValueError('affected option mismatch')
        # A closed source graph is rebuilt from source in the baseline. Its
        # retained globals can change even after an own-unit call was erased.
        affected=set(actual['affected'])|(source_affected&(closed_before|closed_after))
        if not changed<=affected:raise ValueError('changed units missing from affected scan')
    for leaf,suffix in [('objects','.o.gz'),('units','.bc.gz')]:
        folder=raw/leaf;folder.mkdir(exist_ok=True)
        for index,row in rows.items():
            if not row['compiled']:continue
            variant=a.compiled/a.option/leaf/(str(index)+suffix)
            origin=variant if variant.is_file()else source/leaf/(str(index)+suffix)
            target=folder/(str(index)+suffix)
            if not target.exists():os.link(origin,target)
    fields=source/'field-authority.tsv.gz'
    if fields.is_file():shutil.copyfile(fields,raw/fields.name)
    (raw/'link').mkdir(exist_ok=True);(raw/'load-objects').mkdir(exist_ok=True)
    policy=raw/'load-policy.json.gz'
    if not a.leaf_controls and not policy.exists():
        if(raw/'kvm').exists():raise ValueError('earlier load policy has KVM results; use a new raw run')
        diagnostic=raw/'standalone-policy-diagnostic'
        moved=[]
        for name in sorted(closed_after):
            index=graph[name]['id']
            for leaf,suffix in [('link',''),('load-objects','.o.gz')]:
                origin=raw/leaf/(str(index)+suffix)
                if origin.exists():
                    target=diagnostic/leaf/origin.name;target.parent.mkdir(parents=True,exist_ok=True)
                    origin.rename(target);moved.append(str(origin.relative_to(raw)))
        packed(policy,dict(policy='baseline source-link for closed graphs; compiled-unit link for open graphs',
            prepared_source=str(a.prepared_source.resolve()),prepared_SHA256=runner.digest(a.prepared_source),
            retired_diagnostic_paths=moved))
    selected=[index for index,row in rows.items()if row['function']in affected]
    if a.compare_only:
        with gzip.open(raw/'measured-affected.jsonl.gz','rt')as stream:
            measured={int(row['id']):row for line in stream if(row:=json.loads(line))}
        if set(measured)!=set(selected):raise ValueError('affected measurement is incomplete')
        for index in selected:rows[index]=measured[index]
    else:
        for index in selected:
            rows[index].update(verification='pending',admitted=False)
            for key in ['own_body_verdict','own_body_message','own_body_evidence','subprogram_verdicts',
                        'retained_global_successes','closure_blocker','global_root_verified']:
                rows[index].pop(key,None)
    packed(raw/'identity.json.gz',dict(option=a.option,baseline=str(source),compiler=compiler,
        baseline_compiler=identity['compiler'],
        image=identity['input'],changed_units=len(changed),affected_units=len(selected),
        native_module_SHA256=runner.digest(a.module)if a.module else None,source_checks_inserted=False,
        source_affected_units=len(source_affected),closed_source_roots=len(closed_after),
        unchanged_body_verdicts_reused=not a.compiler_baseline,
        scope='paired leaf controls'if a.leaf_controls else'whole-image option comparison'))
    ready=[]
    if not a.compare_only:
        recovered=runner.recover_preparations(raw,[rows[index]for index in selected])
        refused=refuse_missing_calls(list(graph.values()),rows,emitted,
            lambda index:gzip.decompress((raw/'objects'/(str(index)+'.o.gz')).read_bytes()))
        packed(raw/'load-dependency-refusals.json.gz',dict(scope='existing emitted-call dependency check; no verifier rejection',rows=refused))
        print('scope preparation',len(selected),'affected units;',recovered,'retained outcomes;',len(refused),'known missing-call refusals',flush=True)
        if a.resume_preparation_retries:
            resumed=preparation_retry_resume(raw,rows,selected)
            packed(raw/'preparation-retry-resume.json.gz',resumed)
            print('resume',len(resumed['pending_ids']),'unfinished host retries;',
                resumed['completed_retry_members'],'terminal retry outcomes retained',flush=True)
        runner.assemble_all(build,raw,a.prepared_source,list(graph.values()),rows,a.jobs,
            indices=selected,standalone_units=a.leaf_controls,
            retry_resources=not a.resume_preparation_retries)
        ready=[index for index in selected if rows[index]['verification']=='ready']
        verification=verify(build,raw,ready,rows,work/'guests',a.module,a.guest_jobs)
        # Ready-object batches can finish while preparation is still running.
        # Count only their completed fresh verdicts, not cache readbacks.
        verification['fresh_verdicts_in_run']=sum(json.load(gzip.open(path,'rt'))['fresh_verdicts']
            for path in(raw/'kvm').glob('verification-*.json.gz'))
    collect_evidence(list(rows.values()))
    # A completed measurement can have been produced by the older reader.
    # Join the actual paired compiler receipt after importing those rows too.
    restore_compiler_states(rows, before, inputs, a.option,
        lambda entry: json.load(gzip.open(a.compiled/a.option/(str(entry['id'])+'.json.gz'), 'rt')))
    if a.compiler_baseline:
        runner.packed_rows(raw/'measured-affected.jsonl.gz',[rows[index]for index in selected])
        packed(raw/'measurement.json.gz',dict(option=a.option,affected=len(selected),
            new_KVM_loads=verification['fresh_verdicts_in_run'],verified_load_objects=len(ready),verification=verification,
            baseline_KVM_comparison_pending=True,whole_image_admission_gain_measured=False))
        print(json.dumps(dict(affected=len(selected),verification=verification,baseline_comparison='pending')),flush=True)
        return
    complete=complete_source_functions(list(rows.values()),graph,native)
    before_complete=complete_source_functions(list(before.values()),
        {r['function']:r for r in inventory},native)
    for row in rows.values():row['closure_complete']=row['function']in complete
    # Record compiler and verifier outcomes without inferring option tiers.
    all_rows=[]
    for index,row in sorted(rows.items()):
        previous=before[index]
        all_rows.append(dict(id=index,function=row['function'],original=row['function']in originals,affected=row['function']in affected,
            before_compiled=previous['compiled'],compiled=row['compiled'],
            before_own=previous.get('own_body_verdict',''),own=row.get('own_body_verdict',''),
            before_admitted=bool(previous.get('admitted')),admitted=bool(row.get('admitted')),
            before_closure=previous['function']in before_complete,closure=row['closure_complete'],
            verification=row['verification']))
    for offset in range(0,len(all_rows),4000):
        with(report/f'{a.option}-verdicts-{offset//4000:02d}.csv').open('w')as stream:
            writer=csv.DictWriter(stream,list(all_rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(all_rows[offset:offset+4000])
    runner.packed_rows(raw/'outcomes.jsonl.gz',sorted(rows.values(),key=lambda row:int(row['id'])))
    summaries=[]
    for label,cohort in [('originals',[r for r in all_rows if r['original']]),
                         ('helpers',[r for r in all_rows if not r['original']])]:
        summaries.append(dict(option=a.option,scope=label,functions=len(cohort),
            before_compiled=sum(r['before_compiled']for r in cohort),compiled=sum(r['compiled']for r in cohort),
            before_own_admitted=sum(r['before_admitted']for r in cohort),own_admitted=sum(r['admitted']for r in cohort),
            own_gains=''if a.leaf_controls else sum(r['admitted']and not r['before_admitted']for r in cohort),
            own_losses=''if a.leaf_controls else sum(not r['admitted']and r['before_admitted']for r in cohort),
            before_closure=sum(r['before_closure']for r in cohort),closure=sum(r['closure']for r in cohort)))
    with(report/(a.option+'-gain.csv')).open('w')as stream:
        writer=csv.DictWriter(stream,list(summaries[0]),lineterminator='\n');writer.writeheader();writer.writerows(summaries)
    frozen=json.load(gzip.open(Path(config['frozen_names']),'rt'));by={r['function']:r for r in all_rows}
    frozen_rows=[]
    for label,names in frozen.items():
        for name in names:
            if a.leaf_controls and name not in by:continue
            r=by[name];frozen_rows.append(dict(list=label,function=name,before_compiled=r['before_compiled'],
                compiled=r['compiled'],before_own_admitted=r['before_admitted'],own_admitted=r['admitted'],
                before_closure=r['before_closure'],closure=r['closure'],in_place_binding_measured=False))
    if frozen_rows:
      with(report/(a.option+'-frozen.csv')).open('w')as stream:
        writer=csv.DictWriter(stream,list(frozen_rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(frozen_rows)
    fresh=sum(json.load(gzip.open(path,'rt'))['fresh_verdicts']for path in(raw/'kvm').glob('verification-*.json.gz'))
    packed(raw/'summary.json.gz',dict(option=a.option,affected=len(selected),new_KVM_loads=fresh,
        summaries=summaries,in_place_binding_measured=False,whole_image_admission_gain_measured=not a.leaf_controls))
    if a.wait_for_results:
        packed(raw/'comparison-wait.json.gz',dict(option=a.option,baseline=str(source),
            state='comparison complete',admission_gain_measured=True))
    print(json.dumps(summaries),flush=True)


if __name__=='__main__':main()
