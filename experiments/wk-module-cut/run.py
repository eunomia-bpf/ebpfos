#!/usr/bin/env python3
"""Scoped whole-subsystem module cuts using the existing WK compiler."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
MODULES=[('sched','kernel/sched'),('vfs','fs/*.c')]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
sys.path.insert(1,str(ROOT/'experiments/wk-module-cut'))
from publication import submit
from module_readiness import table_parts
from regression_followup import publish as regression_followup
from admitted_sources import capture as capture_admitted_sources
from scheduler_kinds import changes as kind_changes, counts as kind_counts


def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def packed(path,data):path.write_bytes(gzip.compress(json.dumps(data,sort_keys=True).encode(),mtime=0))
def table(path,fields,rows):
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    if path.stat().st_size>1_000_000:raise ValueError('extract exceeds 1 MB')


def mechanism(cause):
    lower=cause.lower()
    if 'native inline frames require ebpfos_native_inline_ir' in lower:
        return 'retained native-frame input','WK','forward the real retained frame IR to the importer and its cache receipt; the subsequent source/BPF target check still applies'
    if 'native inline template target differs from source module' in lower:
        return 'source ABI phase / checked native-frame import','SC / P','preserve the original source target and frame ABI through native import; retain layout, prototype and argument checks'
    if lower.startswith('kernel-globals:') and 'live linux allocation lacks real kernel storage' in lower:
        return 'typed globals','U','describe and bind the actual live Linux allocation, preserving its object layout, lifetime and write authority'
    if cause=='native-boundary: outside module function lacks a checked native binding':
        return 'checked native boundary / ABI adapters','P','provide the original outside body and matching-image native contract; do not copy it into BPF support'
    if lower.startswith('component_link: component unit') and 'mismatch' in lower:
        return 'ABI adapters / source-call type transport','P / SC','retain original caller/callee source prototypes and checked argument transport when joining real compiled units; no placeholders'
    if 'switch_to' in lower or 'context-switch' in lower:
        return 'native context-switch assembly','P / SC','register the smallest original assembly primitive with its actual ABI; keep scheduler logic eBPF'
    if lower.startswith('program_context:'):
        return 'execution-context / RCU boundary','P / RT / U','preserve the source critical-section protocol and checked native context; do not relax the native entry requirement'
    if 'indirect' in lower or 'function address' in lower:
        return 'checked indirect dispatch','SC','check actual callback/ops target BTF and native C ABI at the open boundary; preserve source receiver types'
    if lower.startswith('return_abi:'):
        return 'ABI adapters','P / V','preserve the actual typed, possibly nullable return ABI across global subprogram boundaries'
    if any(s in lower for s in ['or_null','non-null','nonnull','possibly null','null-check']):
        return 'NULL checks','V','preserve source guards and nullable transport; require an explicit checked failure path at an unproved dereference'
    if lower.startswith('dependency not compiled'):
        return 'callee repair (see blocking-callees.csv)','P / U / V / SC','compile the real internal callee and satisfy its own class mechanism; no placeholders'
    if 'unresolved extern or call binding' in lower:
        return 'checked call binding / ABI adapters','P / SC','retain real internal BPF callee linkage and resolve outside native calls against matching-image BTF; no placeholder bodies'
    if 'unavailable checked binding' in lower:
        return 'checked native boundary / ABI adapters','P / SC','provide the original native body, prototype and lifetime contract before using it at the cut'
    if any(s in lower for s in ['abi','prototype','native binding','native-boundary','argument register','stack arguments']):
        if 'write authority' not in lower:
            return 'ABI adapters','P / V','match the actual native prototype and retained source arguments; preserve contracts'
    if 'stack' in lower and not any(s in lower for s in ['loop','jump']):
        return 'ABI adapters / typed private frames','U / P','preserve original local state across checked frame interfaces within unchanged stack limits'
    if any(s in lower for s in ['loop','jump','limit']):
        return 'source-bounded iteration','U','prove original iteration progress or preserve resumable source state; never raise verifier budgets'
    if any(s in lower for s in ['pointer','scalar','trusted','authority','ownership','global','unresolved extern']):
        return 'typed globals / checked argument transport','U / V','preserve typed Linux objects, field ownership, stored-value type and source lifetime'
    if any(s in lower for s in ['ptr_','memory_bounds','memory_alignment','offset_bounds']):
        return 'typed globals / object bounds and alignment','U / V','retain actual object/container identity, bounded offsets and source alignment through typed loads and stores'
    if 'unimplemented opcode' in lower:
        return 'generic opcode lowering','P','implement the missing operation with original semantics; the zero row establishes no observed instance'
    if 'assembly' in lower:
        return 'hardware leaf boundary / ABI adapters','P / SC','use the smallest declared hardware primitive; keep surrounding driver logic eBPF'
    return 'needs diagnostic triage','WK','inspect the exact retained compiler/verifier stop before claiming a mechanism fixes it'


def capture_compile_checkpoint(arm, members, module, output=None, previous=None, update_status=False):
    checkpoint=arm/'root-compile-checkpoint.json.gz'
    if checkpoint.exists():
        if output and not (output/'analysis.md').exists() and not (arm/'result.json.gz').exists():
            from compile_checkpoint import emit
            emit(arm,output,members,module,previous,publish=True,update_status=update_status)
        return
    source=arm/'per-function.jsonl.gz'
    if not source.exists():return
    with members.open() as stream:
        names={row['function'] for row in csv.DictReader(stream) if row['module']==module}
    try:
        with gzip.open(source,'rt') as stream:
            rows=[json.loads(line) for line in stream]
    except (OSError,EOFError,json.JSONDecodeError):return
    roots=[row for row in rows if row['function'] in names]
    if len(roots)!=len(names) or {r['function'] for r in roots}!=names:return
    packed(checkpoint,dict(roots=roots,
        denominator=len(names),compiled=sum(bool(r['compiled']) for r in roots),
        compiler_calls=0,kvm_calls=0))
    if output and not (arm/'result.json.gz').exists():
        from compile_checkpoint import emit
        emit(arm,output,members,module,previous,publish=True,update_status=update_status)


def wait_with_checkpoints(process, checkpoint):
    """Observe fresh children as well as adopted ones while KVM is pending."""
    while process.poll() is None:
        checkpoint()
        time.sleep(2)
    return process.wait()


def admission_kinds(old,new):
    """Keep generated tracing/init wrappers out of scheduler implementation gains."""
    return kind_changes(old,new)


def publish_delta(previous,rows,out):
    from report import normalize_cause_label
    # Older compact rows kept only the named body's instruction. Caller
    # refusals have no own-body position; their published first-stop table
    # already retains the real load position. Do not turn a schema omission
    # into apparent movement when comparing the same cached check.
    stops={}
    if (previous/'first-stop-functions.csv').is_file():
        with (previous/'first-stop-functions.csv').open() as stream:
            stops={row['function']:row for row in csv.DictReader(stream)}
    old={}
    for part in sorted(previous.glob('functions-*.csv')):
        with part.open() as stream:
            for row in csv.DictReader(stream):
                if row['module']!='kernel/sched':continue
                load_instruction=row.get('load_instruction','')
                stop=stops.get(row['function'],{})
                if not load_instruction and stop.get('current_phase')=='load_or_dependency':
                    load_instruction=stop.get('current_instruction','')
                old[row['function']]=dict(function=row['function'],
                    compiled=row['compiled']=='True',admitted=row['own_body_admitted']=='True',
                    closure_complete=row['closure_complete']=='True',own_body_verdict=row['own_body_verdict'],
                    verifier_instruction=int(row['instruction']) if row['instruction'] else None,
                    load_verifier_instruction=int(load_instruction) if load_instruction else None,
                    failed_subprogram=row['failed_subprogram'],normalized_cause=normalize_cause_label(row['cause']))
    new={r['function']:dict(r,normalized_cause='admitted' if r['admitted'] else
        normalize_cause_label(r['normalized_cause'])) for r in rows}
    sys.path.insert(0,str(ROOT/'experiments/wk-busybox-open'))
    from first_stop import compare
    pairs,movement,advanced=compare(old,new,lambda row:row['normalized_cause'])
    table(out/'first-stop-functions.csv',list(pairs[0]),pairs)
    table(out/'first-stop-counts.csv',['movement','functions'],
        [dict(movement=k,functions=v) for k,v in sorted(movement.items())])
    table(out/'first-stop-classes.csv',['previous_phase','previous_cause','functions'],advanced)
    delta=[]
    for key,field in [('compiled','compiled'),('own_body_admitted','admitted'),('closure_complete','closure_complete')]:
        gains=sum(not old[n][field] and new[n][field] for n in old)
        losses=sum(old[n][field] and not new[n][field] for n in old)
        delta.append(dict(metric=key,previous=sum(r[field] for r in old.values()),
            current=sum(r[field] for r in new.values()),gained=gains,lost=losses,net=gains-losses))
    table(out/'delta.csv',list(delta[0]),delta)
    kinds=admission_kinds(old,new)
    table(out/'admission-gains-by-kind.csv',list(kinds[0]),kinds)
    totals=kind_counts(new.values())
    table(out/'function-kinds.csv',list(totals[0]),totals)
    return movement


def publish(args,completed):
    raw=args.raw;out=args.output;out.mkdir(parents=True,exist_ok=True)
    with args.members.open() as f:members=list(csv.DictReader(f))
    counts=[];functions=[];groups=[];objects=[];blockers=[];cut_audits=[];call_stops=[];source_inputs=[]
    spec=importlib.util.spec_from_file_location('cut_audit',ROOT/'experiments/wk-busybox-open/publish_scoped.py')
    audit_module=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit_module)
    for label,module in MODULES:
        selected={x['function'] for x in members if x['module']==module}
        arm=raw/label
        if label not in completed:
            counts.append(dict(module=module,functions=len(selected),compiled='pending',own_body_admitted='pending',closure_complete='pending',loads='pending'))
            continue
        result=read(arm/'result.json.gz');audit=read(arm/'audit.json.gz')
        with gzip.open(arm/'per-function.jsonl.gz','rt') as stream:all_rows=[json.loads(line) for line in stream]
        # Older frozen controllers reread a successful pass log after the
        # module-cut guard refused its output. Recover that exact first stop
        # from the pre-enrichment compiler checkpoint, preserving all verdicts.
        checkpoint=arm/'root-compile-checkpoint.json.gz'
        if checkpoint.exists():
            originals={row['function']:row for row in read(checkpoint)['roots']}
            for row in all_rows:
                original=originals.get(row['function'],{})
                if not row['compiled'] and original.get('compiler_message','').startswith((
                        'outside module functions cannot become BPF support:',
                        'lowering-introduced outside body requires a native binding:')):
                    for field in ['compiler_stage','compiler_message','compiler_cause']:
                        row[field]=original[field]
        audit_module.enrich_compiler_failures(arm,all_rows)
        from report import refresh_preparation_failures
        refresh_preparation_failures(arm,all_rows)
        audit_module.refresh_verifier_causes(arm,all_rows)
        from report import dependency_rank
        graph={r['function']:r for r in csv.DictReader(io.StringIO(
            gzip.decompress((arm/'functions.tsv.gz').read_bytes()).decode()),delimiter='\t')}
        dependency_rows=dependency_rank(all_rows,graph,selected)
        by_name={row['function']:row for row in all_rows}
        rows=[by_name[row['function']] for row in result['root_rows']]
        for row in rows:row['normalized_cause']=None if row['admitted'] else audit_module.body_cause(row)
        module_dependencies=[dict(module=module,**row) for row in dependency_rows if row['callee'] in selected]
        if module_dependencies:table_parts(out,label+'-uncompiled-callees',module_dependencies)
        assert sum(row['compiled'] for row in rows)==result['compiled']
        assert sum(row['admitted'] for row in rows)==result['admitted']
        assert {x['function'] for x in rows}==selected and len(rows)==len(selected)
        source_records,source_summary=capture_admitted_sources(arm,all_rows)
        table_parts(out,label+'-admitted-sources',source_records)
        source_inputs.append(dict(module=module,**source_summary))
        if module == 'kernel/sched':
            from module_inputs import publish as publish_whole_module_inputs
            publish_whole_module_inputs(arm,out,args.members,module,measured_rows=all_rows)
        from terminal_authority import publish_counts as publish_terminal_authority
        publish_terminal_authority(arm,out,label+'-terminal-authority-counts.csv')
        externs={}
        for row in rows:
            if row.get('verifier_class')!='unresolved_symbol':continue
            match=re.search(r"extern '([^']+)'",row.get('verifier_message',''))
            callee=match.group(1) if match else '<diagnostic without named extern>'
            externs.setdefault(callee,[]).append(row['function'])
        for callee,callers in sorted(externs.items(),key=lambda item:(-len(item[1]),item[0])):
            target=by_name.get(callee)
            call_stops.append(dict(module=module,callee=callee,functions_stopped=len(callers),
                cut_side='internal BPF linkage' if callee in selected else 'outside checked native binding',
                callee_compiled=bool(target and target['compiled']),
                callee_cause=('admitted' if target and target['admitted'] else audit_module.body_cause(target) if target else 'unavailable checked binding'),
                example_roots=';'.join(sorted(callers)[:5])))
        assert audit['complete_triplets']==result['ready'] and audit['own_body_evidence_matches']
        outside=set(read(arm/'module-source-ownership.json.gz')['outside_or_unattributed'])
        with Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open() as stream:
            outside.update(r['function'] for r in csv.DictReader(stream,delimiter='\t') if r['function'] not in selected)
        illegal=[r['function'] for r in all_rows if r['compiled'] and not r.get('native_entry') and r['function'] in outside]
        if illegal:raise ValueError('outside original body compiled inside strict cut: '+str(illegal))
        from hub_checks import global_bodies
        from subprograms import source_name
        inspected=0
        for obj in (arm/'load-objects').glob('*.o.gz'):
            definitions={source_name(n) for n in global_bodies(gzip.decompress(obj.read_bytes()))}
            if forbidden:=definitions&outside:raise ValueError('loaded outside original BPF bodies: '+str(sorted(forbidden)))
            inspected+=1
        cut_receipt=arm/'module-cut-audit.json.gz'
        if (arm/'load-objects').exists():
            if inspected!=result['ready']:raise ValueError('strict cut requires every actual load object')
            cut_result=dict(module=module,objects_inspected=inspected,compiled_outside_original_bodies=0,loaded_outside_original_bodies=0)
            packed(cut_receipt,cut_result)
        elif not result['ready']:
            cut_result=dict(module=module,objects_inspected=0,compiled_outside_original_bodies=0,loaded_outside_original_bodies=0)
            packed(cut_receipt,cut_result)
        else:
            cut_result=read(cut_receipt)
            if cut_result['objects_inspected']!=result['ready']:raise ValueError('retired cut receipt has incomplete prior readback')
        cut_audits.append(cut_result)
        blocked=Counter(callee for row in rows for callee in set(row.get('blocking_callees',[])))
        for callee,n in sorted(blocked.items(),key=lambda x:(-x[1],x[0])):
            target=by_name.get(callee);reason=audit_module.body_cause(target) if target and not target.get('native_entry') else 'unavailable checked binding'
            fix,owner,obligation=mechanism(reason+' '+callee)
            blockers.append(dict(module=module,callee=callee,functions_blocked=n,compiled=bool(target and target['compiled']),cause=reason,mechanism=fix,owner=owner))
        counts.append(dict(module=module,functions=len(selected),compiled=result['compiled'],own_body_admitted=result['admitted'],closure_complete=result['closure_complete'],loads=result['ready']))
        if result['ready']:
            checked=audit_module.physical_object_readback(arm,all_rows)
            packed(arm/'physical-object-audit.json.gz',dict(objects=checked,compiler_calls=0,kvm_calls=0))
            for record in checked:objects.append(dict(module=module,**record))
        causes=Counter()
        for row in rows:
            cause='admitted' if row['admitted'] else row['normalized_cause']
            fix,owner,obligation=mechanism(cause) if cause!='admitted' else ('','','')
            functions.append(dict(module=module,function=row['function'],compiled=row['compiled'],own_body_admitted=row['admitted'],closure_complete=row['closure_complete'],own_body_verdict=row.get('own_body_verdict'),cause=cause,instruction=row.get('verifier_instruction'),load_instruction=row.get('load_verifier_instruction'),failed_subprogram=row.get('failed_subprogram'),observed_load_class=row.get('load_verifier_class') or row.get('verifier_class'),mechanism=fix,owner=owner,remaining_obligation=obligation))
            causes[cause]+=1
        for mandatory in ['dependency not compiled','assembly: inline asm','codegen: unimplemented opcode']:
            causes.setdefault(mandatory,0)
        for cause,count in sorted(causes.items(),key=lambda x:(-x[1],x[0])):
            fix,owner,obligation=mechanism(cause) if cause!='admitted' else ('','','')
            verdicts=Counter(row.get('own_body_verdict','not_checked') for row in rows if ('admitted' if row['admitted'] else row['normalized_cause'])==cause)
            groups.append(dict(module=module,cause=cause,functions=count,verdict_scope=json.dumps(dict(verdicts),sort_keys=True),mechanism=fix,owner=owner,remaining_obligation=obligation))
    table(out/'counts.csv',list(counts[0]),counts)
    if source_inputs:table(out/'runtime-source-inputs.csv',list(source_inputs[0]),source_inputs)
    if functions:table_parts(out,'functions',functions)
    if groups:table(out/'failure-classes.csv',list(groups[0]),groups)
    if blockers:
        table_parts(out,'blocking-callees',blockers)
        (out/'blocking-callees-01.csv').replace(out/'blocking-callees.csv')
    else:table(out/'blocking-callees.csv',['module','callee','functions_blocked','compiled','cause','mechanism','owner'],[])
    table(out/'module-cut-audit.csv',['module','objects_inspected','compiled_outside_original_bodies','loaded_outside_original_bodies'],cut_audits)
    table(out/'object-audit.csv',list(objects[0]) if objects else ['module','id','function','object_sha256','protocol_sha256','verdict_cache_key','verdict_cached'],objects)
    if call_stops:table(out/'call-binding-blockers.csv',list(call_stops[0]),call_stops)
    previous=getattr(args,'previous_output',None)
    movement=publish_delta(previous,rows,out) if previous and 'sched' in completed else None
    regression_summary=regression_followup(out) if 'sched' in completed else None
    setup=read(raw/'launch.json.gz')
    if (raw/'registry.json.gz').is_file():
        registry=read(raw/'registry.json.gz')
        registration=(f"The recorded registration-only bootstrap booted in real KVM: "
            f"**{registry['ids']:,} IDs in {len(registry['groups'])} successful groups**.")
    else:
        # A borrowed, already running image need not have a separate
        # registration-only boot in this run. Its actual load receipts still
        # establish the measured function verdicts; infer no registry count.
        images={read(raw/label/'result.json.gz')['image'] for label in completed}
        registry=dict(image_sha256=' / '.join(sorted(images)))
        registration='A separate registration-only bootstrap was not recorded here; total registration counts are unmeasured.'
    target=('Target: **VFS core (`fs/*.c`)**, measured once as the alternate subsystem. '
            if MODULES==[('vfs','fs/*.c')] else
            'Target: **the entire scheduler (`kernel/sched`)**. '+('VFS core is the alternate subsystem. ' if len(MODULES)>1 else 'This refresh measures scheduler only; VFS continues separately. '))
    lines=['# Whole-subsystem module cuts','',
        target+
        'The comparison keeps every original function in each selected module as eBPF and prohibits original outside functions, outside-source specializations and unattributed generated bodies from becoming BPF support. Outside calls must cross the actual registered native boundary. Real compiled internal callee bodies are global subprograms; an unavailable internal body remains a dependency refusal. No placeholders or native-body admission credit.','',
        '| Module | Original functions | Compiled | Own body admitted | Internal closure | Load receipts |','|---|---:|---:|---:|---:|---:|']
    for row in counts:lines.append('| '+ ' | '.join(str(row[k]) for k in ['module','functions','compiled','own_body_admitted','closure_complete','loads'])+' |')
    reused=sum(record['verdict_cached'] for record in objects)
    lines += ['', f"Load receipts in this measurement: **{reused} reused /{len(objects)-reused} fresh KVM checks**. Reused receipts retain the original real KVM evidence; the table does not count them as new guest calls. [Per-object cache keys](object-audit.csv)."]
    lines += ['', '[Every function](functions-01.csv) (continued in the numbered CSV parts), [cause-first mechanisms/owners](failure-classes.csv), [counts](counts.csv) and [physical load receipts](object-audit.csv), [strict-cut readback](module-cut-audit.csv) and [overlapping dependency ranking](blocking-callees.csv) (continued in numbered parts) retain the scoped measurements. Compiler failures, named body refusals and bodies blocked before checking remain distinct in the verdict-scope breakdown. Mechanisms identify the next source obligation, not a promise that one rule supplies full admission. NULL checks must reflect Linux source; iteration work preserves source semantics and unchanged verifier budgets.','',
        f"Compiler `{setup['revision']}`; image `{registry['image_sha256']}`. {registration} Existing native flags and contracts are retained. Verification uses four CPUs/4,096 MiB, matching configuration and unchanged limits. Native BTF/prototypes, trust/lifetime/field obligations and existing KOperations remain. No entry is attached or executed by these admission loads.", '',
        f"Raw: `{raw.relative_to(ROOT)}/`; each module's `result.json.gz`, `audit.json.gz`, compressed per-function table, compiler diagnostics and KVM triplets remain under its labelled subdirectory. When separately recorded, bootstrap evidence is `registry.json.gz` / `registry.serial.log.gz`; native-body selection is `native-boundary.json.gz`. [Complete member selection](../../../../experiments/wk-module-cut/large-members.csv). No new whole-image batch; existing full/scoped controllers remain independent. Missing real dependencies use the common whole-image graph join; the original loader class remains in every function row. Ranked uncompiled internal callees are in the labelled `*-uncompiled-callees-01.csv` parts; outside functions remain native-boundary obligations, not internal BPF compilation candidates.", '',
        'Status: '+ ('all requested subsystem cuts completed; scheduler remains the operator target.' if len(completed)==len(MODULES) else 'partial scoped experiment; remaining subsystem verdicts are pending.')]
    if 'sched' in completed:
        sched_causes=Counter({g['cause']:g['functions'] for g in groups if g['module']=='kernel/sched'})
        leading='; '.join(f"{cause}: **{count}**" for cause,count in sched_causes.most_common(5))
        internal=sum(r['functions_stopped'] for r in call_stops if r['module']=='kernel/sched' and r['cut_side']=='internal BPF linkage')
        uncompiled_symbols=sum(r['functions_stopped'] for r in call_stops if r['module']=='kernel/sched' and r['cut_side']=='internal BPF linkage' and not r['callee_compiled'])
        lines += ['', 'Scheduler cause-first frontier: '+leading+'. '+
            f"**{internal}** relocation stops name internal symbols: **{uncompiled_symbols}** name uncompiled functions, **{internal-uncompiled_symbols}** name compiled functions. [Named binding worklist](call-binding-blockers.csv) includes each named function's own compiler cause. Both remain loader stops before the root's body check, not verifier rejections; compiled symbols still need valid linkage/BTF/ABI binding. These are not extra native-set candidates. Typed globals/transport must preserve per-CPU arithmetic, write authority, object bounds and pointee contracts. Iteration proofs preserve source progress and unchanged budgets; ABI/frame work must preserve actual native prototypes and nullable returns. See the complete class/mechanism CSV before predicting admission gains.", '',
            'The [original native source obligations](../wk-scheduler-cut-20261015T052501Z/unavailable-native-source-reach.csv) separately record `__switch_to_asm`: one direct caller, 36 scheduler roots reaching it. Where its binding is absent, supply the smallest real context-switch assembly primitive with its source ABI and context/lifetime contract (P/SC); keep scheduling policy eBPF. Source reach is not a measured failure-removal count. [Previous BusyBox regressions on this target](../wk-scheduler-cut-20261015T052501Z/busybox-regressions-on-scheduler.csv): 14 functions, three lost admissions. [All145 commit/lane attributions](../wk-module-cut-20261015T044116Z/regressions.md) distinguish demonstrated parent/commit controls from unresolved unique attribution.']
    if 'vfs' in completed:
        leading='; '.join(f"{g['cause']}: **{g['functions']}**" for g in groups if g['module']=='fs/*.c')
        lines += ['', 'VFS cause-first frontier (full mechanisms in the class CSV): '+leading+'.']
    if movement is not None:
        lines += ['', f"[Same-module delta](delta.csv) against `{previous.name}`; [every first stop](first-stop-functions.csv), [advance classes](first-stop-classes.csv): {json.dumps(movement,sort_keys=True)}. Compiler/image/boundary identities are recorded in each run; this pair alone does not isolate one compiler rule. Same-phase instruction changes have unestablished direction. Content-addressed stage and exact object/image verdict caches remain active; no new whole-image batch."]
        with (out/'admission-gains-by-kind.csv').open() as stream:kinds=list(csv.DictReader(stream))
        lines += ['', '[Own-body gains/losses by function kind](admission-gains-by-kind.csv): '+
                  '; '.join(f"{r['kind']} {r['admitted_gains']}/{r['admitted_losses']}" for r in kinds)+
                  '. Generated tracing and boot-init wrappers stay separate from scheduler implementation; admission adds no real-entry credit.']
    if regression_summary is not None:
        lines += ['', '[Original145 regressions on this scheduler cut](busybox-145-scheduler.md) retain the original owners/commit evidence beside current per-subprogram stops. This module measurement does not replace the complete BusyBox comparison.']
    if source_inputs:
        lines += ['', '[Runtime source availability](runtime-source-inputs.csv) and the labelled `*-admitted-sources-01.csv` parts record every own-admitted typed input, including explicit missing sources. Each raw arm retains available final runtime inputs in `admitted-sources.zip`; generated unit/load-object directories can retire after this analysis and CSV push. Extract with `python3 experiments/wk-whole-kernel/admitted_sources.py RAW_ARM --extract RT_INPUTS`; the resulting artifact manifest works with RT’s existing `--units`/`--unit-manifest`. These are derived typed source artifacts, not copied canonical IR or new admission/execution.']
    if (out/'whole-module-inputs.md').is_file():
        lines += ['', '[Module source inventory and on-demand link inputs](whole-module-inputs.md): '
                  'retain every original, including uncompiled and unverified bodies, before retirement. '
                  'At each switch point link all newly verified functions independently and bind callers '
                  'directly; pending functions retain their native versions. The complete inventory is '
                  'not an activation gate. This source handoff adds no verification or activation credit.']
    if any(out.glob('*-terminal-authority-counts.csv')):
        lines += ['', 'The labelled `*-terminal-authority-counts.csv` tables retain supplemental write declarations from real terminal units, derived by the existing field tool before loading. Prepared-source declarations remain; unit-local helper names contribute no merged permissions. No source value, lifetime, bounds or NULL proof follows from these destination declarations.']
    (out/'analysis.md').write_text('\n'.join(lines)+'\n')
    selected=[str(p.relative_to(ROOT)) for p in out.glob('*') if p.is_file()]
    scheduler=next((row for row in counts if row['module']=='kernel/sched'),None)
    if scheduler and scheduler['compiled']!='pending' and not getattr(args,'keep_target_status',False):
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        before=next((line for line in text.splitlines() if line.startswith('Target **kernel/sched')),None)
        if before:
            after=(f"Target **kernel/sched (827 originals)**: **{scheduler['compiled']} compiled / {scheduler['own_body_admitted']} own-body admitted / {scheduler['closure_complete']} closure-complete**; "
                   f"compiler `{setup['revision'][:9]}`, image `{registry['image_sha256'][:12]}`; "+
                   ('VFS core is measured separately. ' if len(MODULES)==1 else 'VFS core (1,684) follows. ')+
                   f"[Counts/classes/mechanisms](../../{(out/'analysis.md').relative_to(ROOT)}).")
            if movement is not None:
                with (out/'delta.csv').open() as stream:changes=list(csv.DictReader(stream))
                after+=' Delta compiled/own-body/closure: '+ '/'.join(f"{int(r['net']):+d}" for r in changes)+'.'
                after+=f" First stops: {movement.get('newly admitted',0)} newly admitted /{movement.get('advanced phase',0)} advanced phase /{movement.get('regressed',0)} regressed."
                after+=' Own gains/losses: '+ '; '.join(
                    f"{r['kind']} {r['admitted_gains']}/{r['admitted_losses']}" for r in kinds)+'.'
            status.write_text(text.replace(before,after));selected.append(str(status.relative_to(ROOT)))
    vfs=next((row for row in counts if row['module']=='fs/*.c'),None)
    if vfs and vfs['compiled']!='pending':
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        before=next((line for line in text.splitlines() if line.startswith('VFS core **')),None)
        after=(f"VFS core **fs/*.c ({vfs['functions']} originals)**: **{vfs['compiled']} compiled /{vfs['own_body_admitted']} own-body admitted /{vfs['closure_complete']} closure-complete**; "
               f"compiler `{setup['revision'][:9]}`, image `{registry['image_sha256'][:12]}`. "
               f"[One scoped measurement/counts/classes](../../{(out/'analysis.md').relative_to(ROOT)}). Admission adds no linked-entry or per-call cost credit.")
        status.write_text(text.replace(before,after) if before else text+'\n'+after+'\n')
        selected.append(str(status.relative_to(ROOT)))
    submit(ROOT,selected)
    print('published or queued scoped module checkpoint',len(completed),flush=True)


def main():
    ap=argparse.ArgumentParser()
    for name in ['build','raw','output','kernel-build','native-set','definition-json']:
        ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--module-source-reader',type=Path,help='optional external ownership reader; default is the frozen compiler tool')
    ap.add_argument('--revision',required=True)
    ap.add_argument('--jobs',type=int,default=2,help='host compilation workers; guest configuration and verifier limits stay fixed')
    ap.add_argument('--load-jobs',type=int,default=4,help='host load-object preparation workers')
    ap.add_argument('--inventory-reader',type=Path)
    ap.add_argument('--members',type=Path,default=ROOT/'experiments/wk-module-cut/large-members.csv')
    scope=ap.add_mutually_exclusive_group()
    scope.add_argument('--scheduler-only',action='store_true')
    scope.add_argument('--vfs-only',action='store_true',help='measure only the VFS core hedge, without repeating scheduler compilation')
    ap.add_argument('--previous-output',type=Path)
    ap.add_argument('--keep-target-status',action='store_true',help='publish an older parallel VFS arm without replacing the newer scheduler headline')
    ap.add_argument('--resume-preparation',action='store_true',help='restore same-input real compiled bodies after an interrupted host; retain unavailable old cache accounting')
    ap.add_argument('--preparation-runner',type=Path,help='host preparation source used for an explicit same-input resume')
    a=ap.parse_args()
    global MODULES
    if a.scheduler_only:MODULES=MODULES[:1]
    elif a.vfs_only:MODULES=MODULES[1:]
    image=a.kernel_build;definition=a.native_set;metadata=a.definition_json;complete=[]
    controller=ROOT/'.build/wk-whole-kernel'/(a.raw.name+'-scoped.py')
    if not controller.exists():controller.write_bytes((ROOT/'experiments/wk-busybox-open/scoped.py').read_bytes())
    (a.raw/'scoped.py.gz').write_bytes(gzip.compress(controller.read_bytes(),mtime=0))
    packed(a.raw/'launch.json.gz',dict(revision=a.revision,image=str(image),native_set=str(definition),guest_cpus=4,guest_memory_mb=4096,compile_workers=a.jobs,load_preparation_workers=a.load_jobs,scope='; '.join(module for _,module in MODULES)+'; no new whole-image batch',entries_executed=False))
    for label,module in MODULES:
        arm=a.raw/label;work=a.build/label;arm.mkdir(exist_ok=True);work.mkdir(exist_ok=True)
        if not (arm/'result.json.gz').exists():
            active=read(arm/'process.json.gz') if (arm/'process.json.gz').exists() else None
            proc=Path('/proc')/str(active['pid']) if active else None
            if proc and (proc/'cmdline').exists() and str(arm).encode() in (proc/'cmdline').read_bytes():
                print('adopting active module arm',module,active['pid'],flush=True)
                while proc.exists() and (proc/'stat').read_text().split(') ',1)[1].split()[0]!='Z':
                    capture_compile_checkpoint(arm,a.members,module,a.output/(label+'-compile'),
                        a.previous_output,update_status=label=='sched' and not a.keep_target_status)
                    time.sleep(2)
                if not (arm/'result.json.gz').exists():raise RuntimeError('adopted module arm stopped without completed result: '+module)
            else:
                argv=[sys.executable,'-P',str(controller),'--build',str(work),'--raw',str(arm),'--kernel-build',str(image),'--native-set',str(definition),'--definition-json',str(metadata),'--revision',a.revision,'--jobs',str(a.jobs),'--load-jobs',str(a.load_jobs),'--module-members',str(a.members),'--module-name',module,'--original-inventory','/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv']
                if a.module_source_reader:argv += ['--module-source-reader',str(a.module_source_reader)]
                if a.inventory_reader:argv += ['--inventory-reader',str(a.inventory_reader)]
                if a.resume_preparation:argv += ['--resume-preparation']
                if a.preparation_runner:argv += ['--preparation-runner',str(a.preparation_runner)]
                packed(arm/'command.json.gz',dict(argv=argv))
                with (work/'controller.log').open('ab') as log:p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                packed(arm/'process.json.gz',dict(pid=p.pid,argv=argv))
                rc=wait_with_checkpoints(p,lambda: capture_compile_checkpoint(
                    arm,a.members,module,a.output/(label+'-compile'),
                    a.previous_output,update_status=label=='sched' and not a.keep_target_status))
                if rc:
                    packed(arm/'controller-failure.json.gz',dict(rc=rc,log=str(work/'controller.log')))
                    raise RuntimeError(module+' controller failed; retained diagnostics: '+str(work/'controller.log'))
        complete.append(label);publish(a,complete)
if __name__=='__main__':main()
