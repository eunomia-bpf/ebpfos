#!/usr/bin/env python3
"""Union checked real-entry cohorts by canonical function; never add cohort totals."""
import argparse
from collections import Counter,defaultdict
import csv,gzip,io,json
from pathlib import Path
import os,re,subprocess,sys,time,traceback

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from publication import locked,submit_locked
from scheduler_kinds import kind
from headline_changes import published_history,recent_changes,status_line as headline_change_line

OUT=ROOT/'experiments/wk-whole-kernel/linked-coverage'
RAW=ROOT/'results/wk-open-image-20261017T055349Z'
INVENTORY=Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv')
TRUE={'1','True','true'}

def raw_directory():
    state=json.loads((ROOT/'.build/wk-whole-kernel/open-image-current.json').read_text())
    path=Path(state['raw']);path=path if path.is_absolute()else ROOT/path
    if not path.is_dir():raise RuntimeError('current census raw is unavailable; do not recreate retired evidence')
    return path

def rows(path,delimiter=','):
    with path.open()as f:return list(csv.DictReader(f,delimiter=delimiter))

def raw_reference(text):
    # Analyses also use descriptive labels such as "Raw commands, ... outputs:".
    # Read the cited run, rather than requiring one editorial label spelling.
    match=re.search(r'\bRaw(?: [^:\n`]*)?(?::| is| was under)\s*(?:`([^`]+)`|(results/[^\s`;,]+))',text,re.IGNORECASE)
    return (match[1]or match[2]).rstrip('/.')if match else None

def cohort_run(analysis,path,pending):
    try:run=raw_reference(analysis.read_text())
    except OSError as error:
        pending.append(dict(source=str(path.relative_to(ROOT)),status='checked cohort awaiting source analysis',detail=type(error).__name__))
        return None
    if run is None:
        pending.append(dict(source=str(path.relative_to(ROOT)),status='checked cohort awaiting cited source run',detail='analysis has no Raw reference'))
    return run

def write(path,data):
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');writer.writeheader();writer.writerows(data)
    body=stream.getvalue().encode();assert len(body)<=1000000,path
    if not path.exists()or path.read_bytes()!=body:path.write_bytes(body)

def dup3_task_call_cost(directory=None,route='task'):
    assert route in ['task','direct']
    directory=directory or ROOT/'experiments/eval'/('dup3-entry-costs'if route=='task'else'dup3-direct-costs')
    p=directory/'result-summary.csv'
    if not p.exists():return None
    result={r['metric']:r['value']for r in rows(p)}
    if result.get('successful_primary_KVM_boots')!='4':return None
    data=rows(directory/'comparisons.csv')
    expected={(arm,str(v),family,flags)for arm in [route+'-forward',route+'-reverse']for v in [1,2]for family in ['file','pipe']for flags in ['0','524288']}
    assert len(data)==16 and {(r['boot'],r['version'],r['family'],r['flags'])for r in data}==expected
    engagement=rows(directory/'timed-engagement.csv')
    assert len(engagement)==1 and engagement[0]['route']==route and engagement[0]['inactive_and_native_timed_calls']=='0'
    assert all(int(engagement[0][k])>0 for k in ['original_timed_calls','copy_timed_calls'])
    ratios=[float(r['ratio'])for r in data]
    label='task-view'if route=='task'else'global-direct'
    retention='; old graphs retained'if route=='direct'else''
    return f'dup3 {label} {min(ratios):.2f}–{max(ratios):.2f}× syscall (file/pipe); binding unmeasured{retention}'

def named_measurement_call_cost(directory=None):
    directory=directory or ROOT/'experiments/eval/named-measure'
    if not(directory/'summary.csv').exists():return None
    summary={r['metric']:r['value']for r in rows(directory/'summary.csv')}
    if summary.get('boots')!='4':return None
    assert int(summary['counted_compiled_entries'])>=655360
    priced=[r for r in rows(directory/'syscall-contrasts.csv')if r['arm']=='priced']
    assert len(priced)==1 and int(priced[0]['paired_windows'])==16
    return f'munmap {float(priced[0]["paired_ratio_median"]):.3f}× syscall via named link; binding unmeasured'

def named_file_call_cost(directory=None):
    directory=directory or ROOT/'experiments/eval/named-file-costs'
    if not(directory/'summary.csv').exists():return None
    summary=rows(directory/'summary.csv');assert len(summary)==1 and summary[0]['boots']=='4'
    names={'read_null','write_full','write_null'}
    engaged=rows(directory/'engagement.csv')
    assert {r['function']for r in engaged}==names
    assert all(r['matches']=='1'and int(r['actual_compiled_entries'])==int(r['expected_entries_in_active_jobs'])>0 for r in engaged)
    priced=[r for r in rows(directory/'window-contrasts.csv')if r['arm']=='priced'and r['workload']in names]
    assert len(priced)==3 and {r['workload']for r in priced}==names
    ratios=[float(r['middle_vs_faster_native'])for r in priced]
    return f'3 file entries {min(ratios):.3f}–{max(ratios):.3f}× syscall windows; binding unmeasured'

def successful_file_task_cost(directory=None):
    latest=ROOT/'experiments/eval/task-select-timing'
    directory=directory or (latest if(latest/'summary.csv').exists()
                            else ROOT/'experiments/eval/task-file-success-costs')
    if not(directory/'summary.csv').exists():return None
    summary=rows(directory/'summary.csv');assert len(summary)==1 and summary[0]['boots']=='4'
    names={'__x64_sys_'+n for n in ['fallocate','fchown','fdatasync','fsync','ftruncate','sync_file_range']}
    engaged=rows(directory/'engagement.csv')
    assert {r['function']for r in engaged}==names
    assert all(r['matches']=='1'and int(r['actual_compiled_entries'])==int(r['expected_compiled_entries'])>0 for r in engaged)
    priced=[r for r in rows(directory/'window-contrasts.csv')if r['arm']=='priced'and r['role']=='selected'and r['workload']=='fsync'and r['window']=='elapsed_ns']
    assert len(priced)==1 and int(priced[0]['paired_samples'])==16
    return f'fsync task-view {float(priced[0]["middle_vs_faster_native"]):.3f}× syscall window (tmpfs); binding unmeasured'

def checked_kernel_measurement(directory):
    """Named N/C/N measurement scope; no forced-failure or atomicity claim."""
    plan=json.loads((directory/'plan.json').read_text());names=set(plan['functions']);assert len(names)==1
    runs=rows(directory/'measurement-runs.csv');assert {r['arm']for r in runs}=={'native-before','counted','priced','native-after'}
    assert all(r['errors']=='0'and r['clock']==plan['clock']for r in runs)
    windows=rows(directory/'kernel-windows.csv');targets=rows(directory/'caller-targets.csv')
    expected=4*plan['rounds']*3*(plan['samples']+plan['warmups']);assert len(windows)==len(targets)==expected
    assert all(r['first_value']==r['last_value']==r['expected_first']==r['expected_last']and r['backwards']=='0'and r['clock']==plan['clock']for r in windows)
    admitted=rows(directory/'per-subprogram.csv')
    assert all(any(r['arm']==arm and r['function']==name and r['own_body_admitted']in TRUE for r in admitted)for arm in ['counted','priced']for name in names)
    counts=rows(directory/'call-counts.csv');hits=Counter()
    for r in counts:assert r['function']in names and r['version']=='1';hits[r['function']]+=int(r['calls'])
    compiled_calls=sum(int(r['calls'])for r in windows if r['arm']=='counted'and r['linked']=='1');assert sum(hits.values())==compiled_calls>0
    words=rows(directory/'entry-bytes.csv');functions=[]
    for name in sorted(names):
        selected=[r for r in words if r['function']==name]
        for arm in ['counted','priced']:
            own=[r for r in selected if r['arm']==arm];assert own and own[-1]['target']=='0'
            assert len({(r['word0'],r['word1'])for r in own if r['target']=='0'})==1
            assert any(int(r['target'])for r in own)
        for r in selected:
            assert r['matched']in TRUE
            if int(r['target']):
                word=int(r['word0']).to_bytes(8,'little');assert word[0]==0xe9
                assert int(r['trace_address'])+5+int.from_bytes(word[1:5],'little',signed=True)==int(r['target'])
        native={int(r['trace_address'])-4 for r in selected};assert len(native)==1
        assert all(int(r['direct_target'])in native and r['static_calls_to_target']=='2'for r in targets)
        functions.append(dict(function=name,module='',execution_hits=hits[name]))
    return functions,dict(checked_measurement_jobs=len(windows),entry_word_checks=len(words),normal_restored=2,forced_failure_guests=0,compiled_calls=compiled_calls)

def kernel_measurement_call_cost(directory=None):
    if directory is None:
        directories=[p.parent for p in sorted((ROOT/'experiments/eval').glob('*/kernel-contrasts.csv'))if (p.parent/'summary.csv').exists()]
        ratios=[]
        for path in directories:
            checked_kernel_measurement(path)
            priced=[r for r in rows(path/'kernel-contrasts.csv')if r['arm']=='priced'];assert len(priced)==1
            ratios.append(float(priced[0]['paired_ratio_median']))
        if not ratios:return None
        span=f'{min(ratios):.3f}–{max(ratios):.3f}'if len(ratios)>1 else f'{ratios[0]:.3f}'
        return f'PID getter {span}× ordinary kernel-call loop; binding unmeasured'
    directory=directory or ROOT/'experiments/eval/kernel-call-costs'
    if not(directory/'summary.csv').exists():return None
    checked_kernel_measurement(directory)
    priced=[r for r in rows(directory/'kernel-contrasts.csv')if r['arm']=='priced'];assert len(priced)==1
    return f'PID getter {float(priced[0]["paired_ratio_median"]):.3f}× ordinary kernel-call loop; binding unmeasured'

def memory_path_call_cost(directory=None):
    """Natural mprotect path cost stays distinct from its source predicate."""
    directory=directory or ROOT/'experiments/eval/mprotect-path-cost-20261019'
    if not(directory/'call-summary.csv').exists():return None
    samples=rows(directory/'call-summary.csv')
    priced=[r for r in samples if r['boot'].startswith('priced')and r['mode']=='unlocked']
    assert {r['boot']for r in priced}=={'priced','priced-2','priced-3'}
    assert all(r['pairs']=='16'for r in priced)
    # These actual probe counts prevent pricing a path that never reaches the
    # component,while the timing rows must be the separate probe-free arms.
    hits=rows(directory/'engagement.csv')
    for variant in ['original','proposal']:
        selected=[r for r in hits if r['variant']==variant and r['mode']=='unlocked']
        assert selected and all(r['linked']=='1'and int(r['calls'])>=8192 for r in selected)
    assert all(r['calls']=='0'for r in hits if r['linked']=='0')
    ratios=[float(r['original_over_native'])for r in priced]
    return f'mprotect path {min(ratios):.3f}–{max(ratios):.3f}× ordinary syscall loop (memory predicate); binding unmeasured'

def scoped_call_cost(label,directory=None):
    """Retain a priced syscall scope without projecting it onto the module."""
    file_cost=dup3_task_call_cost()if directory is None else None
    direct_file_cost=dup3_task_call_cost(route='direct')if directory is None else None
    app=ROOT/'experiments/eval/pipe-exec-global'
    exec_cost=None
    if directory is None and (app/'syscall-comparisons.csv').exists():
        engaged=rows(app/'engagement.csv')
        if all(any(r['target']=='exec'and int(r['version'])==v and int(r['application_window_calls'])>0 for r in engaged)for v in [1,2]):
            matched=[r for r in rows(app/'syscall-comparisons.csv')if r['target']=='exec'and r['version']=='1']
            assert len(matched)==2 and all(r['compiled_entry_observed']=='1'for r in matched)
            ratios=[float(r['ratio'])for r in matched]
            exec_cost=f'prctl {min(ratios):.2f}–{max(ratios):.2f}× syscall; binding unmeasured'
    accounting=ROOT/'experiments/eval/accounting-agent-loop'
    accounting_cost=None
    if directory is None and (accounting/'syscall-comparisons.csv').exists():
        engagement=rows(accounting/'engagement.csv')
        if all(any(r['function']=='cputime_adjust'and int(r['version'])==v and int(r['application_window_calls'])>0 for r in engagement)for v in [1,2]):
            measured=rows(accounting/'syscall-comparisons.csv');old=[float(r['ratio'])for r in measured if r['version']=='1'];new=[float(r['ratio'])for r in measured if r['version']=='2']
            assert len(old)==len(new)==4 and all(r['compiled_entry_observed']=='1'for r in measured)
            accounting_cost=f'getrusage {min(old):.2f}–{max(old):.2f}× (changed {min(new):.2f}–{max(new):.2f}×) syscall; binding unmeasured'
    if label in ['VFS core fs/*.c','BusyBox paths']:
        costs=[v for v in [exec_cost,accounting_cost if label=='BusyBox paths'else None,file_cost if label=='VFS core fs/*.c'else None,direct_file_cost if label=='VFS core fs/*.c'else None]if v]
        return '; '.join(costs)or'Unmeasured'
    if label not in ['Whole image','Target kernel/sched']:return 'Unmeasured'
    include_specialization=directory is None
    directory=directory or ROOT/'experiments/wk-whole-kernel/sched-call-cost'
    path=directory/'contrasts.csv'
    if not path.exists():return 'Unmeasured'
    active=[r for r in rows(path)if r['arm']in ['active-forward','active-reverse']]
    assert len(active)==4
    ratios=[float(r['ratio'])for r in active]
    extra=ROOT/'experiments/eval/loaded-scalar-specialization/unchanged-overhead.csv'
    if include_specialization and extra.exists():
        overhead=rows(extra)
        assert {(r['arm'],r['baseline'])for r in overhead}=={(a,b)for a in ['forward','reverse']for b in ['before','after']}and len(overhead)==4
        ratios.extend(float(r['ratio'])for r in overhead)
        value=f'2 measured syscalls: {min(ratios):.2f}–{max(ratios):.2f}× (priority_max unstable); binding unmeasured'
        named_cost=named_measurement_call_cost()if label=='Whole image'and include_specialization else None
        leaf_cost=named_file_call_cost()if label=='Whole image'and include_specialization else None
        success_cost=successful_file_task_cost()if label=='Whole image'and include_specialization else None
        kernel_cost=kernel_measurement_call_cost()if label=='Whole image'and include_specialization else None
        memory_cost=memory_path_call_cost()if label=='Whole image'and include_specialization else None
        return '; '.join(([memory_cost]if memory_cost else[])+([kernel_cost]if kernel_cost else[])+[value]+([exec_cost]if exec_cost and label=='Whole image'else[])+([accounting_cost]if accounting_cost else[])+([file_cost]if file_cost and label=='Whole image'else[])+([direct_file_cost]if direct_file_cost and label=='Whole image'else[])+([named_cost]if named_cost else[])+([leaf_cost]if leaf_cost else[])+([success_cost]if success_cost else[]))
    return f'1 function: sched_yield {min(ratios):.2f}–{max(ratios):.2f}× syscall; binding unmeasured'

def leading_classes(data,limit=8):
    """Keep every cause tied at the displayed rank; spelling is not evidence."""
    nonzero=[r for r in data if int(r['functions'])]
    if len(nonzero)<=limit:return nonzero
    cutoff=int(nonzero[limit-1]['functions'])
    return [r for r in nonzero if int(r['functions'])>=cutoff]

def checked_cohort(path):
    """Common runtime collector schema: full activation, checked bytes and rollback."""
    if (path/'named-commands.csv').exists():
        sys.path.insert(0,str(ROOT))
        from runtime.link.named_cohort import checked_tables
        return checked_tables(path)
    functions=rows(path/'functions.csv');names={r['function']for r in functions if r['linked']in TRUE}
    assert len(names)==len(functions)>0
    arms={r['arm']:r for r in rows(path/'arms.csv')}
    assert int(arms['native']['errors'])==0
    for arm in ['compiled','failure']:
        r=arms[arm];assert int(r['errors'])==0 and int(r['linked_in_place'])==int(r['rolled_back'])==len(names)
    assert arms['compiled']['workload_ok']in TRUE and arms['failure']['injected_failure']in TRUE
    workload={r['arm']:r for r in rows(path/'workload.csv')}
    assert all(r['complete_bodies_equal_native']in TRUE for r in workload.values())
    assert int(workload['native']['complete_blocks'])>0 and int(workload['compiled']['final_cohort_blocks'])>0
    parts=rows(path/'entry-byte-parts.csv')if(path/'entry-byte-parts.csv').exists()else[dict(file='entry-bytes.csv')]
    checks=direct=0;seen=defaultdict(set)
    for part in parts:
        data=rows(path/part['file'])
        if 'checks'in part:assert len(data)==int(part['checks'])
        for r in data:
            assert r['matched']in TRUE
            assert r['function']in names
            checks+=1
            if int(r.get('target')or 0):
                assert int(r['decoded_target'])==int(r['target']);direct+=1;seen[r['arm']].add(r['function'])
    assert seen['compiled']==seen['failure']==names
    return functions,dict(functions=len(names),entry_byte_checks=checks,decoded_nonzero_targets=direct,controller_errors=0,normal_restored=len(names),failure_restored=len(names))

def named_cohort_observations(path,functions):
    # The named collector checked each count against successful attachments.
    # Legacy cohorts have no equivalent count validation here.
    if not(path/'named-commands.csv').exists():return []
    return [r['function']for r in functions if str(r.get('execution_hits','')).isdigit()and int(r['execution_hits'])>0]

def checked_task_component(path):
    """A task view is in-place only when its selected PID enters the real body."""
    witnesses=rows(path/'observed-entry.csv');programs=rows(path/'observed-programs.csv');admissions=rows(path/'observed-admissions.csv');releases=rows(path/'observed-releases.csv')
    summary=rows(path/'observed-summary.csv');assert len(summary)==1
    selected,control=int(summary[0]['selected_pid']),int(summary[0]['control_pid']);assert selected>0 and control>0 and selected!=control
    checked=rows(path/'observed-checks.csv');assert len(checked)==int(summary[0]['checks'])and all(r['passed']in TRUE and r['actual']==r['expected']for r in checked)
    assert len(witnesses)==len(programs)==len(admissions)==len(releases)>0
    assert len({(r['copy'],r['version'],r['function'])for r in programs})==len(programs)
    assert len({r['program_id']for r in programs})==len(programs)and {r['program_id']for r in programs}=={r['program_id']for r in releases}and all(r['released']in TRUE for r in releases)
    assert len({r['slot']for r in witnesses})==len(witnesses)
    names={r['function']for r in programs};hits=Counter()
    for r in witnesses:
        assert int(r['pid'])==selected and int(r['control_hits'])==0 and int(r['actual'])==int(r['expected'])>0
        members=[p for p in programs if all(p[k]==r[k]for k in ['copy','version','function'])];assert len(members)==1
        p=members[0];a=[a for a in admissions if a['slot']==r['slot']and a['function']==r['function']];assert len(a)==1
        assert p['load_rc']==a[0]['load_rc']=='0'and int(p['view_fd'])>=0 and int(p['compiled_id'])>0 and int(p['native_id'])>0 and int(p['target'])>0
        assert all(p[k]==a[0][k]for k in ['compiled_id','native_id','target'])
        hits[r['function']]+=int(r['actual'])
    assert names==set(hits)
    return [dict(function=n,execution_hits=hits[n])for n in sorted(names)],dict(linked_exports=len(names),positive_compiled_calls=sum(hits.values()),graph_instances=len(programs),graph_releases=len(releases),controller_checks=len(checked),native_control_hits=0)

def checked_sleeping_task_component(path):
    """Count actual task entries with observer-free sleeping-frame retirement."""
    functions=rows(path/'functions.csv');names={r['function']for r in functions}
    assert len(names)==len(functions)>0
    arms={r['arm']:r for r in rows(path/'arms.csv')if r['primary']in TRUE}
    required={role+'-'+mode for role in ['original','native','compiled']for mode in ['signal','kill']}
    assert set(arms)==required and all(r['controller_rc']==r['errors']=='0'for r in arms.values())
    functional=rows(path/'functional.csv');busy=rows(path/'busybox.csv')
    admissions=rows(path/'admission.csv');leases=rows(path/'leases.csv')
    routing=rows(path/'explicit-routing.csv');sleepers=rows(path/'sleeping.csv');hits=Counter();checks=0
    for arm,summary in arms.items():
        ff=[r for r in functional if r['arm']==arm]
        assert len(ff)==int(summary['functional_rows'])>0 and all(r['pass']in TRUE and r['result']==r['expected']for r in ff)
        bb=[r for r in busy if r['arm']==arm]
        assert len(bb)==2 and all(int(r['iterations'])>0 and r['body_equals_separate_native']in TRUE for r in bb)
        ss=[r for r in sleepers if r['arm']==arm]
        assert len(ss)==2 and {r['group']for r in ss}=={'0','1'} and all(r['sleeping_pause']in TRUE for r in ss)
        compiled=arm.startswith('compiled')
        assert all((r['bpf_stack']in TRUE)==compiled for r in ss)
        if not compiled:continue
        aa=[r for r in admissions if r['arm']==arm]
        expected={(str(v),n)for v in range(2)for n in names}
        assert len(aa)==len(expected) and {(r['version'],r['function'])for r in aa}==expected
        assert all(r['load_rc']=='0'and all(int(r[k])>0 for k in ['compiled_id','native_id','target'])for r in aa)
        rr=[r for r in routing if r['arm']==arm]
        assert len(rr)==len(expected) and {(r['version'],r['function'])for r in rr}==expected
        pid={r['group']:r['pid']for r in ss}
        for r in rr:
            assert r['pid']==pid[r['version']] and r['passed']in TRUE and int(r['observed'])==int(r['expected'])>0
            hits[r['function']]+=int(r['observed'])
        stages={'both-sleeping-no-producers-or-observers','first-restored-peer-sleeping'}
        stages|={'peer-killed-before-reap','peer-reaped'}if arm.endswith('kill')else{'both-restored-tasks-live'}
        ll=[r for r in leases if r['arm']==arm]
        assert len(ll)==len(stages)*len(expected) and {r['stage']for r in ll}==stages
        for stage in stages:
            group=[r for r in ll if r['stage']==stage]
            assert {(r['version'],r['function'])for r in group}==expected
            for r in group:
                live=stage=='both-sleeping-no-producers-or-observers'or stage in ['first-restored-peer-sleeping','peer-killed-before-reap']and r['version']=='1'
                assert r['pass']in TRUE and int(r['expected_live'])==int(r['live'])==int(live)
        assert len({r['program_id']for r in ll})==len(expected)
        checks+=len(ll)
    assert set(hits)==names
    return [dict(function=n,execution_hits=hits[n])for n in sorted(names)],dict(linked_exports=len(names),explicit_compiled_calls=sum(hits.values()),compiled_graph_checks=checks,primary_guests=len(arms))

def checked_derived_task_component(path):
    """Resident graph composition: preserve target, routing and retirement evidence."""
    arms={r['arm']:r for r in rows(path/'arms.csv')}
    assert set(arms)=={'original','compiled'}
    assert all(r['controller_rc']==r['errors']==r['timing_samples']=='0'for r in arms.values())
    functional=rows(path/'functional.csv');busy=rows(path/'busybox.csv')
    for arm,summary in arms.items():
        ff=[r for r in functional if r['arm']==arm]
        assert len(ff)==int(summary['functional_rows'])>0
        assert all(r['pass']in TRUE and r['result']==r['expected']for r in ff)
        bb=[r for r in busy if r['arm']==arm]
        assert len(bb)==int(summary['BusyBox_blocks'])>0
        assert all(int(r['iterations'])>0 and r['native_equal']in TRUE for r in bb)
        assert summary['alias_bytes']=='AB'
    admissions=rows(path/'admission.csv');bound={(r['version'],r['function']):r for r in admissions}
    assert len(bound)==len(admissions)==21
    assert all(r['arm']=='compiled'and r['load_rc']=='0'and all(int(r[k])>0 for k in ['compiled_id','native_id','target'])for r in admissions)
    unchanged=rows(path/'unchanged-targets.csv')
    base={(r['version'],r['function'])for r in unchanged}
    assert len(base)==len(unchanged)==20 and all(r['byte_identical']in TRUE for r in unchanged)
    assert base<=set(bound)
    routing=rows(path/'base-routing.csv');hits=Counter();pid={}
    assert len(routing)==20 and {(r['group'],r['function'])for r in routing}==base
    for r in routing:
        assert r['passed']in TRUE and int(r['observed'])==int(r['expected'])>0
        assert int(r['pid'])>0
        assert pid.setdefault(r['group'],r['pid'])==r['pid']
        hits[r['function']]+=int(r['observed'])
    assert len(set(pid.values()))==2
    bindings=rows(path/'derived-bindings.csv');names={r['function']for r in bindings}
    assert len(names)==len(bindings)==11
    for r in bindings:
        a=bound[r['version'],r['function']]
        assert r['actual_fdinfo_target']in TRUE and all(r[k]==a[k]for k in ['compiled_id','native_id','target'])
        if r['observed_new_root_calls'].isdigit():hits[r['function']]+=int(r['observed_new_root_calls'])
    added=set(bound)-base;assert len(added)==1
    assert all(int(r['observed_new_root_calls'])>0 for r in bindings if(r['version'],r['function'])in added)
    assert set(hits)==names
    controls=rows(path/'controls.csv');assert len(controls)==4
    assert all(r['pass']in TRUE and r['result']==r['expected']and int(r['result'])<0 and r['fd_before']==r['fd_after']for r in controls)
    sleeping=rows(path/'sleeping.csv')
    for r in sleeping:
        assert r['sleeping_pause']in TRUE and (r['bpf_stack']in TRUE)==(r['arm']=='compiled')
    assert sum(r['arm']=='compiled'for r in sleeping)==int(arms['compiled']['BPF_stack_witnesses'])==5
    leases=rows(path/'leases.csv');assert len(leases)==int(arms['compiled']['graph_checks'])
    graphs={(r['version'],r['function']):r['program_id']for r in leases}
    assert set(graphs)==set(bound)and len(set(graphs.values()))==21
    assert all(r['pass']in TRUE and r['expected_live']==r['live']and r['program_id']==graphs[r['version'],r['function']]for r in leases)
    final=[r for r in leases if r['stage']=='both-restored-tasks-live']
    assert len(final)==int(arms['compiled']['final_graphs_retired'])==21 and all(r['live']=='0'for r in final)
    for summary in rows(path/'lifetime-counts.csv'):
        stage=[r for r in leases if r['stage']==summary['stage']]
        assert sum(r['live']=='1'for r in stage)==int(summary['live'])
        assert sum(r['live']=='0'for r in stage)==int(summary['retired'])
    return [dict(function=n,execution_hits=hits[n])for n in sorted(names)],dict(linked_exports=11,explicit_base_calls=sum(int(r['observed'])for r in routing),new_root_calls=sum(int(r['observed_new_root_calls'])for r in bindings if r['observed_new_root_calls'].isdigit()),compiled_graph_checks=len(leases),compiled_graphs_retired=len(final),primary_guests=2,timing_samples=0)

def checked_split_cohort(path,raw_root,normalized):
    """Read the runtime's per-arm export format, including actual x86 entry words."""
    links=rows(path/'compiled-linked.csv');names={r['function']for r in links}
    assert len(names)==len(links)>0 and all(r['linked']in TRUE for r in links)
    arms=rows(path/'summaries.csv');summary={r['arm']:r for r in arms};assert set(summary)=={'native','compiled','failure'}
    assert all(int(r['rc'])==int(r['errors'])==0 for r in arms)
    assert summary['native']['workload_ok']in TRUE and summary['compiled']['workload_ok']in TRUE
    assert summary['failure']['injected_failure']in TRUE and summary['failure']['workload_ok']not in TRUE
    patches=[];restored={};hits=Counter()
    for arm in ['compiled','failure']:
        s=summary[arm];own=rows(path/(arm+'-linked.csv'));bound={r['function']:r for r in own}
        assert set(bound)==names and len(own)==len(names)and all(r['linked']in TRUE for r in own)
        assert int(s['linked_in_place'])==int(s['rolled_back'])==int(s['admitted'])==len(names)
        assert int(s['load_failures'])==int(s['cold_failures'])==0
        data=rows(path/(arm+'-entry-bytes.csv'));seen=defaultdict(set);restore={}
        for r in data:
            assert r['function']in names and r['matched']in TRUE
            version=int(r['version']);word=int(r['word0']);address=int(r['trace_address']);target=int(r['target'])
            assert address==int(bound[r['function']]['trace_address'])
            if version:
                assert version in [1,2]and word&255==0xe9
                displacement=(word>>8)&0xffffffff
                if displacement&0x80000000:displacement-=1<<32
                decoded=(address+5+displacement)%(1<<64)
                assert decoded==target==int(bound[r['function']]['first_target'if version==1 else'second_target'])
                seen[r['phase']].add(r['function'])
            else:
                assert target==0;decoded=0;restore[r['function']]=(r['word0'],r['word1'])
            patches.append(dict(arm=arm,**r,decoded_target=decoded))
        for phase in ['wave0-first','wave0-all-active','wave0-second','all-updated']:assert seen[phase]==names
        assert set(restore)==names;restored[arm]=restore
    assert restored['compiled']==restored['failure']
    for r in rows(path/'call-counts.csv'):
        assert r['function']in names and int(r['calls'])>=0
        if r['arm']=='compiled'and r['version']in ['1','2']:hits[r['function']]+=int(r['calls'])
    assert all(int(r['recursion_misses'])==0 for r in rows(path/'compiled-sample-misses.csv'))
    functions=[dict(**r,execution_hits=hits[r['function']])for r in links]
    workload=None;source_run=None
    # Old failed preparations share a raw parent; match the actual successful bindings.
    candidates=[raw_root]+(sorted(p for p in raw_root.iterdir()if p.is_dir())if raw_root.exists()else[])
    for candidate in candidates:
        binding=candidate/'compiled/linked.csv.gz'
        if not binding.exists():continue
        actual=list(csv.DictReader(io.StringIO(gzip.decompress(binding.read_bytes()).decode())))
        if actual!=links:continue
        oracle=None;workload=[]
        for arm in ['native','compiled','failure']:
            text=gzip.decompress((candidate/arm/'workload.log.gz').read_bytes()).decode()
            blocks=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S))
            assert blocks and all(m[4]=='0'for m in blocks)
            if oracle is None:oracle=blocks[0][3]
            assert all(m[3]==oracle for m in blocks)
            final=sum(int(m[2])==len(names)for m in blocks);tail=text[blocks[-1].end():]
            if arm=='compiled':assert final and not tail
            workload.append(dict(arm=arm,complete_blocks=len(blocks),final_cohort_blocks=final,complete_bodies_equal_native=True,partial_tail_bytes=len(tail)))
        source_run=str(candidate.relative_to(ROOT));break
    records=dict(functions=functions,arms=arms,workload=workload,**{'entry-bytes':patches})
    if workload is None:
        # Committed key tables remain usable after their raw has been retired.
        for key in ['functions','arms','entry-bytes']:
            saved=rows(normalized/(key+'.csv'));expected=records[key]
            assert saved==[{k:str(v)for k,v in r.items()}for r in expected]
        records['workload']=rows(normalized/'workload.csv')
        assert all(r['complete_bodies_equal_native']in TRUE for r in records['workload'])
        source_run=rows(normalized/'source.csv')[0]['source_run']
    records['source']=[dict(source_run=source_run)]
    return functions,dict(functions=len(names),entry_byte_checks=len(patches),decoded_nonzero_targets=sum(int(r['target'])>0 for r in patches),normal_restored=len(names),failure_restored=len(names),positive_compiled_calls=sum(hits.values())),records

def historical_rt_witnesses(paths,linked_names,observed):
    """Retain checked earlier hits without restoring withdrawn bindings."""
    covered=set(observed);witnesses=[];checks=[];pending=[]
    for path in sorted(paths,reverse=True):
        try:
            functions=rows(path/'functions.csv')
            candidates={r['function']for r in functions
                        if r.get('execution_hits','').isdigit()and int(r['execution_hits'])>0}
            candidates&=set(linked_names)-covered
            if not candidates:continue
            functions,metrics=checked_cohort(path)
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
            pending.append(dict(source=str(path.relative_to(ROOT)),status='incomplete/refused historical witness; no execution credit',detail=type(e).__name__+': '+str(e)));continue
        relative=path.relative_to(ROOT/'experiments/rt-live/image-intake-data').as_posix()
        source='RT-'+relative.replace('/','-')
        for r in functions:
            if r['function']in candidates:
                witnesses.append(dict(function=r['function'],execution_hits=int(r['execution_hits']),source_id=source,
                    source_run='results/rt-image-intake-20261017-01/'+relative,
                    function_table=str((path/'functions.csv').relative_to(ROOT))))
        covered.update(candidates)
        checks.extend(dict(source_id=source,metric=k,value=v)for k,v in metrics.items())
    return witnesses,checks,pending

def checked_resident_task_views(path):
    """Read shared-graph task views without turning control rows into proof."""
    arms={r['role']:r for r in rows(path/'arms.csv')}
    assert set(arms)in [{'original','compiled','leases'},{'original','compiled','leases','immediate'}]
    assert all(r['errors']=='0'and r['groups']=='2'and r['clock_before']==r['clock_after']=='tsc'for r in arms.values())
    assert arms['original']['loaded_graphs']==arms['original']['observed']=='0'
    assert arms['compiled']['observed']=='1'and arms['leases']['observed']=='0'
    # An early-observer retention control is diagnostic. Its inherited handles
    # deliberately keep targets live and its counters cannot add witnesses.
    if 'immediate'in arms:
        assert arms['immediate']['observed']==arms['immediate']['immediate']=='1'
        assert arms['immediate']['loaded_graphs']==arms['compiled']['loaded_graphs']
    observed=rows(path/'compiled-observed.csv');counts=Counter()
    for r in observed:
        assert int(r['pid'])>0 and int(r['calls'])>=0
        counts[r['slot']]+=int(r['calls'])
    hits=Counter();names=None;checks=0
    for role in ['compiled','leases']:
        summary=arms[role];admissions=rows(path/(role+'-admission.csv'))
        bound={(r['version'],r['function']):r for r in admissions}
        assert len(bound)==len(admissions)==int(summary['loaded_graphs']), (str(path),role,'admission rows',len(admissions),'loaded graphs',summary['loaded_graphs'])
        assert len({r['slot']for r in admissions})==len(bound)
        assert all(r['load_rc']=='0'and all(int(r[k])>0 for k in ['compiled_id','native_id','target'])for r in admissions)
        binding=rows(path/(role+'-bindings.csv'));current={r['function']for r in binding}
        assert len(current)==int(summary['derived_exports'])
        if names is None:names=current
        else:assert current==names
        for r in binding:
            a=bound[r['program_version'],r['function']]
            assert r['slot']==a['slot']and int(r['target'],16)==int(a['target'])
        functional=rows(path/(role+'-functional.csv'))
        assert len(functional)==int(summary['functional_rows'])and all(r['pass']in TRUE and r['result']==r['expected']for r in functional)
        leases=rows(path/(role+'-leases.csv'))
        assert len(leases)==int(summary['lease_rows'])and all(r['pass']in TRUE and r['live']==r['expected_live']for r in leases)
        final_stages={r['stage']for r in leases}&{'both-native-tasks-live','both-restored-tasks-live'}
        assert len(final_stages)==1
        final=[r for r in leases if r['stage']in final_stages]
        assert len(final)==len(bound)and {(r['version'],r['function'])for r in final}==set(bound)
        assert all(r['live']=='0'for r in final)and len({r['program_id']for r in final})==len(bound)
        checks+=len(leases)
        if role=='compiled':
            prices=rows(path/'per-call.csv');assert len(prices)==len(bound)
            assert {(r['version'],r['function'])for r in prices}==set(bound)
            for r in prices:
                a=bound[r['version'],r['function']]
                assert r['slot']==a['slot']and int(r['entry_calls'])==counts[r['slot']]
                assert r['median_ns']==r['tail_ns']==''
                hits[r['function']]+=int(r['entry_calls'])
            assert set(counts)<={r['slot']for r in admissions}
    return [dict(function=n,execution_hits=hits[n])for n in sorted(names)],dict(linked_exports=len(names),explicit_compiled_calls=sum(hits.values()),compiled_graph_checks=checks,primary_guests=3,diagnostic_guests=int('immediate'in arms),timing_samples=0,native_control_rows_are_not_equivalence_proof=True)

def resident_task_sources(root):
    """Discover this receipt schema by its complete table family,not export names."""
    required=['arms.csv','compiled-admission.csv','leases-admission.csv',
              'compiled-bindings.csv','leases-bindings.csv','compiled-functional.csv',
              'leases-functional.csv','compiled-leases.csv','leases-leases.csv',
              'compiled-observed.csv']
    for entry in sorted(root.glob('*-data/per-call.csv')):
        component=entry.parent
        if not all((component/name).exists()for name in required):continue
        name=component.name.removesuffix('-data')
        analysis=root/(name+'-analysis.md')
        if analysis.exists():yield name,component,analysis

def named_lane_sources(root):
    """Find checked receipt directories below a lane's experiment, at any depth."""
    for path in sorted(root.glob('*/**/live/functions.csv')):
        experiment=next(parent for parent in path.parents if parent.parent==root)
        name='-'.join(path.parent.parent.relative_to(root).parts)
        analysis=next((parent/'analysis.md'for parent in path.parents
                       if parent.is_relative_to(experiment)and(parent/'analysis.md').is_file()),experiment/'analysis.md')
        yield name,path,analysis

def context_source_withdrawals():
    """Withdraw historical receipts identified by the measured context repair.

    A fresh checked cohort can readmit the function; historical counters cannot
    witness that new implementation.
    """
    source=ROOT/'experiments/p-asm-files/context-transfer-20261018/historical-link-impact.csv'
    result=defaultdict(dict)
    if not source.is_file():return result
    for row in rows(source):
        for cohort in row['prior_evidence'].split(';'):
            result[cohort][row['function']]=dict(row,source=str(source.relative_to(ROOT)))
    return result

def retained_context_functions(source,functions,withdrawals):
    withheld=withdrawals.get(source,{})
    return [row for row in functions if row['function']not in withheld]

def collect():
    inventory={r['function']:r for r in rows(INVENTORY,'\t')};assert len(inventory)==20965
    cuts=rows(ROOT/'experiments/wk-module-cut/large-members.csv')
    sched={r['function']for r in cuts if r['module']=='kernel/sched'};vfs={r['function']for r in cuts if r['module']=='fs/*.c'}
    bb={r['function']for r in rows(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv','\t')}
    assert(len(sched),len(vfs),len(bb))==(827,1684,1012)
    evidence=defaultdict(set);modules={};observed=set();sources=[];checks=[];pending=[];snapshot={};normalizations={}
    context_withdrawals=context_source_withdrawals();withdrawn=[]
    def add(source,lane,path,analysis,run,functions,metrics,observations=()):
        historical=len(functions);withheld=context_withdrawals.get(source,{})
        for row in functions:
            if row['function']in withheld:
                reason=withheld[row['function']]
                withdrawn.append(dict(function=row['function'],source_id=source,source_table=str(path.relative_to(ROOT)),
                    scheduler=reason['scheduler'],BusyBox=reason['BusyBox'],
                    contracts=reason['contracts'],withdrawal_source=reason['source'],
                    reason='historical context transfer unproved under repaired rule; fresh body/entry readmission required'))
        functions=retained_context_functions(source,functions,context_withdrawals)
        names={r['function']for r in functions};assert names<=inventory.keys()
        prior=set(evidence)
        for r in functions:evidence[r['function']].add(source);modules.setdefault(r['function'],r.get('module')or str(Path(inventory[r['function']]['source'].removeprefix('kernel-src/')).parent))
        observed.update(set(observations)&names)
        sources.append(dict(source_id=source,lane=lane,source_run=run,function_table=str(path.relative_to(ROOT)),analysis=str(analysis.relative_to(ROOT)),historical_linked_functions=historical,context_receipts_withheld=historical-len(functions),linked_functions=len(names),overlap_prior=len(names&prior),added_to_union=len(names-prior),scheduler_functions=len(names&sched),VFS_functions=len(names&vfs),BusyBox_functions=len(names&bb),new_KVM_calls=0))
        checks.extend(dict(source_id=source,metric=k,value=v)for k,v in metrics.items())
        snapshot[source]=dict(sources=sources[-1],functions=functions,checks=metrics)
    # A partial or failed next batch cannot replace the last complete RT cohort.
    accepted=None
    for path in sorted((ROOT/'experiments/rt-live/image-intake-data').glob('batch-*'),reverse=True):
        try:functions,metrics=checked_cohort(path)
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
            pending.append(dict(source=str(path.relative_to(ROOT)),status='incomplete/refused; no replacement of last complete cohort',detail=type(e).__name__+': '+str(e)));continue
        accepted=path;break
    assert accepted is not None
    rt_names={r['function']for r in functions}
    add('RT-'+accepted.name,'RT',accepted/'functions.csv',ROOT/'experiments/rt-live/image-intake-analysis.md','results/rt-image-intake-20261017-01/'+accepted.name,functions,metrics,[r['function']for r in functions if r['execution_hits'].isdigit()and int(r['execution_hits'])>0])
    rt_names={r['function']for r in snapshot['RT-'+accepted.name]['functions']}
    # Scoped arrival batches add names without replacing RT's common cohort.
    for path in sorted((ROOT/'experiments/rt-live/link-gap-data').glob('*/functions.csv')):
        try:ff,mm=checked_cohort(path.parent)
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
            pending.append(dict(source=str(path.relative_to(ROOT)),status='incomplete/refused RT arrival batch',detail=type(e).__name__+': '+str(e)));continue
        add('RT-gap-'+path.parent.name,'RT',path,ROOT/'experiments/rt-live/link-gap-analysis.md',
            'results/rt-link-gap-20261018-01/'+path.parent.name,ff,mm,
            [r['function']for r in ff if r.get('execution_hits','').isdigit()and int(r['execution_hits'])>0])
    # RT source-list runs use the same checked named receipts as other lanes.
    # They add scoped arrivals without replacing the earlier RT cohort.
    for path in sorted((ROOT/'experiments/rt-live').glob('*-data/**/live/functions.csv')):
        data=next(parent for parent in path.parents if parent.parent==ROOT/'experiments/rt-live')
        analysis=data.with_name(data.name.removesuffix('-data')+'-analysis.md')
        cohort='-'.join(path.parent.parent.relative_to(data.parent).parts)
        try:
            ff,mm=checked_cohort(path.parent)
            run=raw_reference(analysis.read_text())
            if run is None:raise ValueError('missing raw run citation')
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
            pending.append(dict(source=str(path.relative_to(ROOT)),status='incomplete/refused RT named source cohort',detail=type(e).__name__+': '+str(e)));continue
        add('RT-named-'+cohort,'RT',path,analysis,run,ff,mm,named_cohort_observations(path.parent,ff))
    for name,path,analysis in named_lane_sources(ROOT/'experiments/u-imports'):
        try:ff,mm=checked_cohort(path.parent)
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
            pending.append(dict(source=str(path.relative_to(ROOT)),status='not a complete checked real-entry cohort',detail=type(e).__name__+': '+str(e)));continue
        run=cohort_run(analysis,path,pending)
        if run is None:continue
        add('U-'+name,'U',path,analysis,run,ff,mm,named_cohort_observations(path.parent,ff))
    for path in sorted((ROOT/'experiments/u-imports').glob('*/live/summaries.csv')):
        if(path.parent/'functions.csv').exists():continue
        parent=path.parent.parent;analysis=parent/'analysis.md';run=cohort_run(analysis,path,pending)
        if run is None:continue
        normal=OUT/'source-cohorts'/parent.name
        ff,mm,records=checked_split_cohort(path.parent,ROOT/run,normal)
        normalizations[parent.name]=records
        add('U-'+parent.name,'U',path.parent/'compiled-linked.csv',analysis,records['source'][0]['source_run'],ff,mm,[r['function']for r in ff if r['execution_hits']>0])
    # Scoped applications use the same checked runtime receipts in every lane.
    for lane,prefix in [('wk-whole-kernel','WK'),('p-asm-files','P'),('v-verifier','V'),('eval','WK-EV')]:
        for name,path,analysis in named_lane_sources(ROOT/'experiments'/lane):
            try:ff,mm=checked_cohort(path.parent)
            except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as e:
                pending.append(dict(source=str(path.relative_to(ROOT)),status='incomplete/refused '+prefix+' runtime cohort',detail=type(e).__name__+': '+str(e)));continue
            run=cohort_run(analysis,path,pending)
            if run is None:continue
            add(prefix+'-'+name,prefix,path,analysis,run,ff,mm,
                [r['function']for r in ff if r.get('execution_hits','').isdigit()and int(r['execution_hits'])>0])
    # Latest P catalog contract family supersedes its earlier 11/10-entry sets.
    p=ROOT/'experiments/p-asm-files/boundary-contract-composition-20261017';pp=rows(p/'scheduler-links.csv');assert all(r['linked_together']=='1'and r['individually_observed']=='0'for r in pp)
    pc={r['metric']:int(r['value'])for r in rows(p/'counts.csv')};assert pc['scheduler_linked_in_place_together']==len(pp)==9 and pc['retained_scheduler_bindings_lost']==0
    add('P-boundary-composition','P',p/'scheduler-links.csv',p/'analysis.md','results/p-boundary-contract-composition-20261017',pp,dict(linked_together=9,retained_lost=0,original_admission_gains=0,individual_hits=0))
    # SCH's latest completed scoped cohort is checked through the same collector.
    sch=ROOT/'experiments/sch-file-link/cpu-offset-joins-20261017/entry-data';ff,mm=checked_cohort(sch)
    add('SCH-cpu-offset-joins','SCH',sch/'functions.csv',sch.parent/'analysis.md','results/sch-cpu-offset-joins-20261017-14',ff,mm)
    # Earlier EV real-entry observations are compiled-only counters, never native counts.
    ev=ROOT/'experiments/eval/linked364/coverage/linked-coverage-functions.csv';ee=rows(ev)
    hits={r['function']for r in ee if sum(int(r[k]or 0)for k in ['first_all_calls','second_all_calls'])>0}
    assert len(ee)==364 and len(hits)==160
    add('WK-EV364','WK/EV',ev,ROOT/'experiments/eval/linked364/analysis.md','results/wk-linked364-20261017T050549Z',ee,dict(linked=364,compiled_any_phase_observed=160),hits)
    # Multi-export syscall views have a separate checked entry-counter schema.
    for entry in sorted((ROOT/'experiments/eval/agent-evolution').glob('*/observed-entry.csv')):
        component=entry.parent;analysis=component/'analysis.md'
        required=['observed-programs.csv','observed-admissions.csv','observed-releases.csv','observed-summary.csv','observed-checks.csv']
        if not analysis.exists()or not all((component/name).exists()for name in required):continue
        ff,mm=checked_task_component(component)
        match=re.search(r'Raw:\s*`([^`]+)`',analysis.read_text());assert match,analysis
        run=match[1].rstrip('/')
        add('WK-'+component.name,'WK/EV',entry,analysis,run,ff,mm,[r['function']for r in ff])
    for entry in sorted((ROOT/'experiments/rt-live').glob('task-*-data/explicit-routing.csv')):
        component=entry.parent;analysis=component.with_name(component.name.removesuffix('-data')+'-analysis.md')
        if not analysis.exists():continue
        ff,mm=checked_sleeping_task_component(component)
        run=re.search(r'`(results/rt-task-[^`]+)`',analysis.read_text());assert run,analysis
        add('RT-'+component.name.removesuffix('-data'),'RT',entry,analysis,run[1].rstrip('/'),ff,mm,[r['function']for r in ff])
    derived=ROOT/'experiments/rt-live/task-derive-data'
    if(derived/'derived-bindings.csv').exists():
        ff,mm=checked_derived_task_component(derived)
        add('RT-task-derive','RT',derived/'derived-bindings.csv',ROOT/'experiments/rt-live/task-derive-analysis.md','results/rt-task-derive-20261017-01',ff,mm,[r['function']for r in ff])
    for name,component,analysis in resident_task_sources(ROOT/'experiments/rt-live'):
        try:
            ff,mm=checked_resident_task_views(component)
        except (OSError,ValueError,KeyError,AssertionError)as error:
            pending.append(dict(source=str(component.relative_to(ROOT)),status='resident task cohort incomplete/refused; no linked or witness credit',detail=type(error).__name__+': '+str(error)));continue
        run=raw_reference(analysis.read_text())
        if run is None:
            pending.append(dict(source=str(component.relative_to(ROOT)),status='checked cohort awaiting cited source run',detail='analysis has no Raw reference'));continue
        add('RT-'+name,'RT',component/'compiled-bindings.csv',analysis,run,ff,mm,[r['function']for r in ff if r['execution_hits']>0])
    for entry in sorted((ROOT/'experiments/eval').glob('*/caller-targets.csv')):
        component=entry.parent;analysis=component/'analysis.md'
        if not analysis.exists():continue
        run=raw_reference(analysis.read_text())
        if run is None:continue
        ff,mm=checked_kernel_measurement(component)
        add('WK-'+component.name,'WK/EV',component/'entry-bytes.csv',analysis,run,ff,mm,[r['function']for r in ff if r['execution_hits']>0])
    # Common pipeline sessions may mix named transitions and explicit exec jobs.
    for entry in sorted((ROOT/'docs/history/wk-runs').glob('*/live/named-commands.csv')):
        component=entry.parent;analysis=component.parent/'analysis.md'
        if not analysis.exists()or not(component/'source.csv').exists():continue
        commands=rows(entry)
        if not commands or not all(r.get('protocol')=='session'for r in commands):continue
        try:ff,mm=checked_cohort(component)
        except (OSError,ValueError,KeyError,AssertionError,RuntimeError)as error:
            pending.append(dict(source=str(component.relative_to(ROOT)),status='incomplete/refused named session',detail=str(error)));continue
        run=rows(component/'source.csv')[0]['source_run']
        add('WK-'+component.parent.name,'WK',component/'functions.csv',analysis,run,ff,mm,[r['function']for r in ff if r['execution_hits'].isdigit()and int(r['execution_hits'])>0])
    # Sampling changes between RT rounds. Earlier checked hits remain witnesses
    # for accepted names, but never resurrect withdrawn native-text variants.
    withdrawn_names={r['function']for r in withdrawn}
    history,history_checks,history_pending=historical_rt_witnesses(
        (p.parent for p in (ROOT/'experiments/rt-live/image-intake-data').rglob('functions.csv')),set(evidence)-withdrawn_names,observed)
    observed.update(r['function']for r in history);checks.extend(history_checks);pending.extend(history_pending)
    # Audit all explicit source-entry flags in lane tables. Mere ELF linkage is excluded.
    audit=[]
    for lane in ['p-asm-files','u-imports','v-verifier','sch-file-link']:
        for path in sorted((ROOT/'experiments'/lane).rglob('*.csv')):
            if path.stat().st_size>1000000:continue
            try:rr=rows(path)
            except (OSError,UnicodeError,csv.Error):continue
            if not rr or 'function'not in rr[0]:continue
            flag=next((k for k in ['linked','linked_together','linked_in_place','source_linked','scoped_linked']if k in rr[0]),None)
            if flag is None:continue
            nn={r['function']for r in rr if r[flag]in TRUE and r['function']in inventory}
            outside=nn-set(evidence)
            # The real may-sleep refusal withdrew this old unchecked P binding.
            remaining=outside-{'__x64_sys_sched_rr_get_interval'}-withdrawn_names
            if remaining:pending.append(dict(source=str(path.relative_to(ROOT)),status='lane entry claim lacks checked cohort; no link or witness credit',detail=';'.join(sorted(remaining))))
            if nn:audit.append(dict(function_table=str(path.relative_to(ROOT)),flag=flag,linked_names=len(nn),already_in_union=len(nn&set(evidence)),withheld_earlier_P_contexts=';'.join(sorted(outside)),unaccounted=';'.join(sorted(remaining))))
    ledger=[]
    for name in sorted(evidence):
        r=inventory[name];ledger.append(dict(id=r['id'],function=name,module=modules[name],source=r['source'],scheduler=name in sched,VFS_core=name in vfs,BusyBox=name in bb,observed_compiled_entry=name in observed,evidence_sources=';'.join(sorted(evidence[name]))))
    baseline=rt_names;added=set(evidence)-baseline
    scopes=[]
    for label,nn in [('Whole image',set(inventory)),('Target kernel/sched',sched),('VFS core fs/*.c',vfs),('BusyBox paths',bb)]:
        scopes.append(dict(scope=label,denominator=len(nn),linked_in_place=len(set(evidence)&nn),RT_cohort=len(baseline&nn),other_lane_unique_additions=len(added&nn),observed_compiled_entries=len(observed&nn),per_call_cost_against_native=scoped_call_cost(label),scope_note='Union of named scoped KVM cohorts; not one jointly resident cohort'))
    delta=[dict(function=n,id=inventory[n]['id'],source=inventory[n]['source'],scheduler=n in sched,VFS_core=n in vfs,BusyBox=n in bb,kind=kind(n)if n in sched else'other module',source_ids=';'.join(sorted(evidence[n])))for n in sorted(added)]
    old={r['function']for r in rows(ROOT/'experiments/rt-live/image-intake-data/batch-14/functions.csv')}
    headline_delta=[dict(change='addition'if n in evidence else'withdrawal',function=n,scheduler=n in sched,VFS_core=n in vfs,BusyBox=n in bb,source_ids=';'.join(sorted(evidence.get(n,()))),baseline='former RT2230 headline')for n in sorted(set(evidence)^old)]
    withheld=[dict(function='__x64_sys_sched_rr_get_interval',source='experiments/p-asm-files/native-context-contracts-20261017/analysis.md',reason='Earlier P11 binding withdrawn: put_timespec64 may sleep; no current checked native-entry admission'),dict(function='print_dl_rq',source='experiments/p-asm-files/native-entry-context-20261017/analysis.md',reason='Withheld from P9 by stronger RCU contract; existing RT frozen-image evidence remains separately scoped')]
    return dict(ledger=ledger,sources=sources,checks=checks,scopes=scopes,delta=delta,headline_delta=headline_delta,audit=audit,withheld=withheld,pending=pending,RT=str(accepted.relative_to(ROOT)),snapshot=snapshot,normalizations=normalizations,execution_history=history,context_withdrawals=withdrawn)

SCHEDULER=ROOT/'experiments/wk-whole-kernel/open-image/wk-open-image-20261017T055349Z/scheduler'

def scheduler_source():
    # A complete new strict-cut source remains separate from older verdicts.
    current=ROOT/'experiments/wk-whole-kernel/scheduler-bulk-bindings/gap'
    return current if (current/'functions.csv').is_file() else SCHEDULER

def scheduler_status_line(counts):
    source=scheduler_source()
    if source==SCHEDULER:return None
    context=rows(source/'source-context.csv')[0]
    delta=''
    kinds=source.parent/'admission-gains-by-kind.csv'
    if kinds.is_file():
        by_kind={r['kind']:r for r in rows(kinds)}
        logic=by_kind.get('scheduler logic and initialization');wrappers=by_kind.get('trace-forwarding wrappers')
        if logic and wrappers:
            delta=(f" Own gain/loss:{logic['admitted_gains']}/{logic['admitted_losses']} logic,"
                   f"{wrappers['admitted_gains']}/{wrappers['admitted_losses']} trace wrappers (compiler/image changed).")
    return(f"Target **kernel/sched**: strict827-function cut **{context['compiled']} compiled /{context['own_body_admitted']} own /{context['closure_complete']} closure-complete**,declared native boundary satisfied. "
           f"[Actual counts/kinds/delta](scheduler-bulk-bindings/analysis.md).{delta} **{counts['compiled_unlinked']} compiled/unlinked:{counts['named_refusals_unlinked']} rejected /{counts['unchecked_unlinked']} not checked /{counts['admitted_unlinked']} admitted.** "
           "[Current source/entry causes](scheduler-bulk-bindings/gap/analysis.md).")

def latest_runtime_refusals(paths=None):
    """Use the measured run's order, not the study directory's spelling."""
    if paths is None:
        paths=(ROOT/'experiments/wk-whole-kernel').glob('*/runtime-refusals.csv')
    selected={};order={}
    for path in paths:
        for row in rows(path):
            scope=row['source_scope']
            times=re.findall(r'\d{8}T\d{6}Z',scope)
            rank=(max(times,default=''),scope,str(path))
            name=row['function']
            if name not in order or rank>order[name]:
                selected[name]=row;order[name]=rank
    return selected

def scheduler_gap(data,source=None):
    """Join one explicit complete body cohort to the current linked-name union."""
    source=Path(source)if source is not None else scheduler_source()
    frozen=rows(source/'functions.csv');assert len(frozen)==827 and len({r['function']for r in frozen})==827
    names={r['function']for r in data['ledger']}
    rt_source=data['sources'][0]['source_id'];rt={r['function']for r in data['snapshot'][rt_source]['functions']}
    compiled={r['function']for r in frozen if r['compiled']=='1'}
    runtime=latest_runtime_refusals()
    gap=[dict(r)for r in frozen if r['function']in compiled-names]
    for r in gap:
        if r['own_body_verdict']=='admitted'and r['function']in runtime:
            observed=runtime[r['function']]
            r.update(runtime_cause=observed['cause'],runtime_owner=observed['owner'],runtime_scope=observed['source_scope'])
    counts=dict(compiled_unlinked=len(gap),named_refusals_unlinked=sum(r['own_body_verdict']=='rejected'for r in gap),unchecked_unlinked=sum(r['own_body_verdict']=='not_checked'for r in gap),admitted_unlinked=sum(r['own_body_verdict']=='admitted'for r in gap),RT_scheduler_linked=sum(r['function']in rt for r in frozen),RT_linked_not_compiled_in_this_context=sum(r['function']in rt and r['compiled']!='1'for r in frozen),union_scheduler_linked=sum(r['function']in names for r in frozen),union_linked_compiled_this_context=len(compiled&names),union_linked_not_compiled_this_context=sum(r['function']in names and r['compiled']!='1'for r in frozen),cross_lane_linked_compiled=len(compiled&names-rt))
    assert counts['compiled_unlinked']==sum(counts[k]for k in ['named_refusals_unlinked','unchecked_unlinked','admitted_unlinked'])
    assert len(compiled)==counts['compiled_unlinked']+counts['union_linked_compiled_this_context']
    return dict(functions=gap,counts=counts,joined=[dict(**r,linked_in_union=r['function']in names,linked_in_RT=r['function']in rt)for r in frozen],source=str(source))

def render_scheduler_gap(data,raw):
    result=scheduler_gap(data);folder=Path(result['source']);gap=result['functions'];counts=result['counts'];paths=[]
    for name,records in [('compiled-unlinked-functions',gap),('link-join',result['joined'])]:
        p=folder/(name+'.csv');write(p,records);paths.append(p)
    runtime='runtime: admitted body; no current coherent link receipt'
    groups=defaultdict(list)
    for r in gap:groups[(r.get('runtime_cause')or runtime)if r['own_body_verdict']=='admitted'else r['cause']].append(r)
    zero={'dependency not compiled':'P/U/V/SC','assembly: inline asm':'P','codegen: unimplemented opcode':'U'}
    classes=[]
    for cause in set(groups)|set(zero):
        selected=groups[cause];owners={(r.get('runtime_owner')or'RT')if r['own_body_verdict']=='admitted'else r['owner']for r in selected}
        classes.append(dict(cause=cause,functions=len(selected),owner='/'.join(sorted(owners))if selected else zero[cause],verdict_scope=json.dumps(dict(Counter(r['own_body_verdict']for r in selected)),sort_keys=True)))
    classes.sort(key=lambda r:(-r['functions'],r['cause']));assert sum(r['functions']for r in classes)==len(gap)
    p=folder/'compiled-unlinked-classes.csv';write(p,classes);paths.append(p)
    metrics=rows(folder/'counts.csv')if(folder/'counts.csv').exists()else[];known={r['metric']for r in metrics}
    for r in metrics:
        if r['metric']in counts:r['value']=counts[r['metric']]
    metrics.extend(dict(metric=k,value=v)for k,v in counts.items()if k not in known)
    p=folder/'counts.csv';write(p,metrics);paths.append(p)
    p=folder/'analysis.md'
    if folder!=SCHEDULER:
        context=rows(folder/'source-context.csv')[0]
        text=f"""# Current strict scheduler source joined to checked link receipts

The complete827-function [strict cut](../analysis.md) records{context['compiled']} compiled/{context['own_body_admitted']} own-body admitted/{context['closure_complete']} closure-complete within its declared native boundary. Compiler`{context['compiler']}`,image`{context['image']}`;the [source table](functions.csv) retains actual scoped IDs,causes and PCs. Earlier open-cut verdicts remain in their own directory,unchanged by this join.

**{counts['compiled_unlinked']} compiled functions lack a checked link receipt in the current union:{counts['named_refusals_unlinked']} own-body refusals/{counts['unchecked_unlinked']} not checked/{counts['admitted_unlinked']} own-body admitted.** [Every join](link-join.csv). Links are a union across images and contexts;{counts['union_linked_not_compiled_this_context']} linked scheduler names do not compile in this strict source recipe. Earlier verified bindings are not invalidated by that difference. Latest measured entry refusals retain their source run and may use another image/graph;they identify observed obligations,not an isolated compiler delta or a new same-context result.

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
"""+'\n'.join(f"| {r['cause']} | {r['functions']} | {r['owner']} |"for r in leading_classes(classes)+[r for r in classes if r['cause']in zero and not r['functions']])+"\n\n[All cause-only classes](compiled-unlinked-classes.csv),[every unlinked compiled name](compiled-unlinked-functions.csv). Asm,opcode and dependency-not-compiled rows remain explicit. This is committed-evidence accounting with0 new compiler/KVM calls,admissions,links,execution witnesses or cost measurements.\n"
        p.write_text(text);paths.append(p)
        (raw/'scheduler-link-join.json.gz').write_bytes(gzip.compress(json.dumps(result,sort_keys=True).encode(),mtime=0))
        return paths,counts
    body=p.read_text()
    begin=body.index('**',body.index('Own admissions:'));end=body.index('\n\n| Normalized cause',begin)
    paragraph=f"**{counts['compiled_unlinked']} compiled functions lack a checked link in the current lane union:{counts['named_refusals_unlinked']} named refusals /{counts['unchecked_unlinked']} not checked /{counts['admitted_unlinked']} admitted.** Of{counts['union_scheduler_linked']} linked scheduler names in the [canonical union](../../../linked-coverage/analysis.md),{counts['union_linked_compiled_this_context']} compile in this stricter frozen source context;{counts['union_linked_not_compiled_this_context']} remain linked through previously verified artifacts. [Every join](link-join.csv) uses the same names as the STATUS headline. Different source/entry recipes do not establish a new verifier success or an invalid resident;admission alone adds no execution/cost credit."
    body=body[:begin]+paragraph+body[end:]
    start=body.index('| Normalized cause among compiled/unlinked');end=body.index('\n\n[All compiled/unlinked classes]',start)
    visible=leading_classes(classes)+[r for r in classes if r['cause']in zero and not r['functions']]
    body=body[:start]+'| Normalized cause among compiled/unlinked | Functions | Owner |\n|---|---:|---|\n'+'\n'.join(f"| {r['cause']} | {r['functions']} | {r['owner']} |"for r in visible)+body[end:]
    body=re.sub(r'The\d+ admitted names have no current coherent link receipt',f"The{counts['admitted_unlinked']} admitted names have no current coherent link receipt",body)
    body=body.replace('Runtime membership refreshed against the completed RT2145 batch07 receipts:','Historical RT-only refresh against the completed RT2145 batch07 receipts:')
    marker='\nThe current compiled/unlinked join refreshes with the canonical linked ledger;'
    if marker not in body:body+=marker+' it includes checked non-RT lane entries without changing any frozen compiler/body/load verdict. Snapshot:`results/wk-open-image-20261017T055349Z/scheduler-link-join.json.gz`;0 new compiler/KVM calls. The [historical86-entry routing probe](runtime-routing/analysis.md) remains separately scoped.\n'
    if p.read_text()!=body:p.write_text(body)
    paths.append(p)
    (raw/'scheduler-link-join.json.gz').write_bytes(gzip.compress(json.dumps(result,sort_keys=True).encode(),mtime=0))
    return paths,counts


def link_gap_summary(ledger):
    """Keep RT's frozen offer outcomes separate from later named links."""
    source=ROOT/'experiments/rt-live/link-gap-data/summary'
    backlog=rows(source/'backlog.csv');linked={r['function']for r in ledger}
    joined=[dict(**r,currently_linked=int(r['function']in linked))for r in backlog]
    classes=[]
    for cause in sorted({r['classification']for r in joined},key=lambda c:(-sum(r['classification']==c for r in joined),c)):
        members=[r for r in joined if r['classification']==cause]
        classes.append(dict(cause=cause,frozen_functions=len(members),currently_linked=sum(r['currently_linked']for r in members),remaining_unlinked=sum(not r['currently_linked']for r in members)))
    reasons=Counter((r['classification'],r['reason_class'])for r in joined if not r['currently_linked'])
    details=[dict(cause=c,reason=reason,remaining_unlinked=count)for(c,reason),count in sorted(reasons.items(),key=lambda p:(-p[1],p[0]))]
    caller_coverage=rows(ROOT/'experiments/rt-live/entry-contract-20261018-01-data/missing-entry-summary.csv')
    return dict(functions=joined,classes=classes,reasons=details,caller_coverage=caller_coverage)


def render(data):
    OUT.mkdir(exist_ok=True);paths=[]
    history=published_history(ROOT)
    changes=recent_changes(data['ledger'],data['sources'],data['context_withdrawals'],history)
    data['headline_changes']=changes
    retained={r['function']for r in data['ledger']}
    unresolved={r['function']for r in data['context_withdrawals']}-retained
    context_line=('P/SC context tightening, WK recount: **'+str(len(unresolved))+' historical linked names withheld pending fresh body/entry readmission** '
        '([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not '+str(len(unresolved))+' newly observed verifier rejections.\n\n')if unresolved else''
    for cohort,records in data['normalizations'].items():
        folder=OUT/'source-cohorts'/cohort;folder.mkdir(parents=True,exist_ok=True)
        for name,values in records.items():
            p=folder/(name+'.csv');write(p,values);paths.append(p)
    for name,key in [('functions','ledger'),('sources','sources'),('readback','checks'),('scopes','scopes'),('additions-outside-RT','delta'),('delta-from-RT2230','headline_delta'),('lane-table-audit','audit'),('withheld-contexts','withheld'),('execution-history','execution_history'),('context-receipts-withheld','context_withdrawals')]:
        p=OUT/(name+'.csv');write(p,data[key]);paths.append(p)
    total,scheduler,vfs,busybox=data['scopes'];rt=data['sources'][0];added=total['other_lane_unique_additions'];kinds=Counter(r['kind']for r in data['delta']if r['scheduler'])
    logic=kinds['scheduler logic and initialization'];wrappers=kinds['trace-forwarding wrappers']
    raw=raw_directory()
    for name,key in [('headline-rounds','rounds'),('headline-changes','events'),('headline-loss-causes','losses')]:
        p=OUT/(name+'.csv');write(p,changes[key]);paths.append(p)
    (raw/'headline-change-inputs.json.gz').write_bytes(gzip.compress(json.dumps(dict(
        ledger=data['ledger'],sources=data['sources'],withdrawals=data['context_withdrawals'],
        history=history),sort_keys=True).encode(),mtime=0))
    (raw/'headline-change-reader.py.gz').write_bytes(gzip.compress((Path(__file__).parent/'headline_changes.py').read_bytes(),mtime=0))
    gap_paths,gap_counts=render_scheduler_gap(data,raw);paths.extend(gap_paths)
    link_gap=link_gap_summary(data['ledger'])
    for name,key in [('link-gap-functions','functions'),('link-gap-classes','classes'),('link-gap-reasons','reasons'),('link-gap-caller-coverage','caller_coverage')]:
        p=OUT/(name+'.csv');write(p,link_gap[key]);paths.append(p)
    (raw/'link-gap-current-join.json.gz').write_bytes(gzip.compress(json.dumps(link_gap,sort_keys=True).encode(),mtime=0))
    analysis=f'''# One canonical count across checked lane cohorts

**{total['linked_in_place']:,}/20,965 distinct functions linked in place in scoped real KVM runs**;{scheduler['linked_in_place']}/827 scheduler,{vfs['linked_in_place']}/1,684 VFS core and{busybox['linked_in_place']}/1,012 BusyBox-path members. The [canonical ledger](functions.csv) joins the named [module cuts](../../wk-module-cut/large-members.csv) and BusyBox trace,not function spelling or a producer's module label. Every name carries its [source run](sources.csv). This is a union across recorded images/contexts,not evidence that this union was active together in one kernel. The largest retained common cohort is RT's{rt['linked_functions']:,};scoped lane cohorts remain separate. No new KVM,compiler,admission or switching experiment ran for this reconciliation.

Relative to the latest complete RT table,{added} names add:{'; '.join(r['source_id']+' '+str(r['added_to_union'])for r in data['sources'][1:]if r['added_to_union'])}. Source-level overlaps are explicit,never added twice. Scheduler additions:{logic} logic/{wrappers} trace-forwarders;BusyBox additions{busybox['other_lane_unique_additions']}. [Every addition](additions-outside-RT.csv). The older U prose says RT2210/batch14;the actual latest table has{rt['linked_functions']:,}. No total is copied from that stale sentence. [All explicit lane entry tables](lane-table-audit.csv) have no unaccounted linked original;ELF linkage,private replay,load-only admission and native-set helper compilation do not add originals.

Compared with the former RT-only2,230 headline,[named changes](delta-from-RT2230.csv) retain{sum(r['change']=='addition'for r in data['headline_delta'])} additions and{sum(r['change']=='withdrawal'for r in data['headline_delta'])} withdrawals. This historical baseline stays fixed;it is not a claim of new links on every bookkeeping refresh.

The [readback](readback.csv) checks both normal/forced-failure activation and full restoration,successful native-equal workload blocks,and every matched runtime entry-byte record/decoded nonzero target for common-collector cohorts. The earlier U32 cohort contributes320 checked patches and32 native restorations per switched arm. Its [three actual serial exports](raw-serial-checks.csv) independently match the archived results and named bindings. The initial [raw-table assumptions](raw-table-scopes.csv) failed before publication:raw functions.csv has38 preparation candidates with zero linked flags;linked.csv has32 actual bindings. Independent boots also have different JIT targets;compare each arm's patches with its own targets. P's latest pushed scheduler-links/counts retain9 together and0 lost under BusyBox/hotplug/workers. SCH's scoped members all overlap RT. Original functions are deduplicated across versions,copies,images and lanes. [Scoped withdrawals](withheld-contexts.csv) retain the earlier may-sleep rejection and the stronger P RCU refusal;an old P11 table cannot resurrect a withheld entry. RT's older checked-image evidence is not promoted into P's stronger context.

Running-at-entry is also a name union:{total['observed_compiled_entries']} accepted names have positive compiled observations across checked RT/U cohorts,earlier WK/EV364 windows and the checked two-export task-component runs. [Earlier RT witnesses](execution-history.csv) retain source runs and positive counts when later rounds stop sampling an accepted name;their complete activation/restoration receipts are rechecked. Historical hits cannot restore a name withdrawn from the accepted linked union. The components' selected-PID counters match all actual mmap/munmap jobs,with no native-control hits and every graph released;its separate instrumented run supplies witnesses,not call costs. Native counters are excluded. This is a historical lower bound across waves,not concurrent execution or a hit for every linked name. Positive compiled observations in the split-format U cohort are counted by original name;its zero-hit members retain linking-only evidence. Earlier U32/P9 individual hits stay unmeasured. The [scope table](scopes.csv) retains scheduler,VFS and BusyBox intersections. No isolated per-call binding price follows from these counts or instrumented spans;the separate matched whole-syscall studies remain in STATUS.

The [historical-witness controls](execution-history-controls.csv) retain the batch23 timer witness after batch24 stops sampling it,independent of input order;an already witnessed or withdrawn name gains no second credit,and incomplete rollback gains no execution credit. Seven current host test methods pass. Raw host readback:`results/wk-open-image-20261017T055349Z/linked-execution-history-tests.json.gz`;the adjacent `linked-execution-history-readback.json.gz` freezes the scoped count correction. Zero new compiler/KVM calls,build trees or raw run directories were created.

The [normalized split-format cohorts](source-cohorts/) retain per-arm summaries,actual relative-jump decoding,restoration words,native-equal completed workload blocks and compiled-only call counts. Their own boot targets are checked separately;native counters cannot become compiled witnesses. A prior failed zero-link preparation cannot replace the matching successful bindings. These small committed tables retain the result after raw retirement. [Split-schema controls](split-schema-controls.csv) reject a changed jump and partial rollback,exclude native-only hits and replay from the normalized tables after simulated raw retirement. Raw initial refusal/tests:`results/wk-open-image-20261017T055349Z/linked-split-schema-initial-error.txt.gz` and `linked-split-schema-tests.json.gz`;five current host test methods pass,0 new KVM calls.

Source evidence:{', '.join('['+r['source_id']+'](../../../'+r['analysis']+')'for r in data['sources'])}. P/RT historical raw may be retired after pushed extraction;the committed tables remain the execution records. Source rows/check summaries are frozen in this ledger;U's initial unpublished tables also receive the serial readback above. Readback snapshot:`{raw.relative_to(ROOT)}/linked-coverage-readback.json.gz`;0 new compiler/KVM calls. Canonical IR/BTF/images are not copied. The inherited L1 2048-subprogram cap versus upstream256 remains unchanged.

`linked_coverage.py --watch --commit` re-reads lane rounds and replaces only the marked STATUS headline under the existing publication lock. An incomplete/faulted next RT batch cannot replace the last complete cohort. Coverage compiler epochs retain their twice-daily cadence;this is receipt bookkeeping. The watch also repairs a later single-cohort headline overwrite. New schemas without checked source-entry evidence require an explicit reader;the lane audit refuses an unaccounted positive name rather than silently dropping it.

[Host regression controls](controls.csv) preserve the frozen RT2230/U32/P9 union and canonical scheduler ownership,then refuse duplicate names,partial rollback and a changed decoded target. These perform no KVM execution. The [component controls](component-controls.csv) retain two actual compiled exports/960 calls each,then refuse a substituted native-control PID,a changed count or a missing graph release. Their three host test methods pass;raw:`results/wk-open-image-20261017T055349Z/linked-component-tests.json.gz`. The [scheduler join controls](scheduler-controls.csv) retain the frozen RT-only390/86 versus full-union387/83 gap and restore the former on receipt withdrawal. Its four earlier host test methods pass;raw:`results/wk-open-image-20261017T055349Z/scheduler-link-gap-tests.json.gz`. No compiler/verifier verdict changes.
'''
    analysis+='\n\n'+context_line.replace('linked-coverage/context-receipts-withheld.csv','context-receipts-withheld.csv')
    analysis+='\n\n'+headline_change_line(changes).replace('linked-coverage/headline-rounds.csv','headline-rounds.csv')
    analysis+='[Every named gain/loss](headline-changes.csv) and[loss causes/lanes](headline-loss-causes.csv) retain link and witness sets separately. Identical refreshes preserve the last distinct published value;equal totals do not hide churn. Context withdrawals are eligibility recounts,not claims of a newly executed unlink. Inputs/reader are compressed beside the current census as `headline-change-inputs.json.gz` and`headline-change-reader.py.gz`. No compiler/KVM calls are added.\n'
    analysis+='''\n\n[RT frozen offer outcomes andcurrent named links](link-gap-classes.csv) retain distinct scopes. The [1,735-name intake](../../rt-live/link-gap-analysis.md) originally linked394,with709 entry checks,338 missing native entries and294 runtime refusals. The [named join](link-gap-functions.csv) removes later checked links from the remaining gap without rewriting the original outcome. [Remaining normalized reasons](link-gap-reasons.csv) rank cause alone;no idiom cross-product is used. Missing-native-entry bodies remain separate. [RT static caller connections](link-gap-caller-coverage.csv) count7 names withlinked direct callers;inlined-body retention andexecution remain unestablished,andthese connections receive no independent link credit. This bookkeeping neither runs KVM norchanges an admission/refusal. Raw:`'''+str(raw.relative_to(ROOT))+'''/link-gap-current-join.json.gz`.

The October18 refresh encountered a checked live CSV before its source analysis existed,stopping all cohort updates. `cohort_run` now records the incomplete analysis as pending while collecting the unrelated completed cohorts. The [regression control](link-gap-refresh-controls.csv) repeats this real collection with that analysis missing andretains the RT cohort. The original traceback andobserved host result are compressed under the current census raw root as `link-gap-missing-analysis-error.txt.gz` and`link-gap-refresh-controls.json.gz`. These are host reporting diagnostics,not a new KVM oradmission result.\n'''
    p=OUT/'analysis.md'
    if not p.exists()or p.read_text()!=analysis:p.write_text(analysis)
    paths.append(p)
    marker='<!-- WK REAL ENTRY -->';end='<!-- END WK REAL ENTRY -->';status=ROOT/'experiments/wk-whole-kernel/STATUS.md';body=status.read_text();a=body.index(marker);b=body.index(end)+len(end)
    total_scope=next(r for r in data['scopes']if r['scope']=='Whole image')
    # Keep the one-page headline readable; the complete scoped cost record
    # remains in scopes.csv rather than accumulating every historical study.
    representative=[v for v in total_scope['per_call_cost_against_native'].split('; ')if v.startswith('mprotect path ')]
    if not representative:representative=[v for v in total_scope['per_call_cost_against_native'].split('; ')if v.startswith(('PID getter ','fsync task-view '))]
    cost='; '.join(representative)+'; binding unmeasured'if representative else total_scope['per_call_cost_against_native']
    table=marker+f'\n\n**Whole image: {total_scope["linked_in_place"]:,}/{total_scope["denominator"]:,} functions linked in place.** ≥{total_scope["observed_compiled_entries"]} witnessed at real entry across waves. Cost: {cost}. [All scoped costs](linked-coverage/scopes.csv).\n\nSecondary cuts (intersections of the whole-image union):\n\n| Scope | Linked in place | Running at real entry | Per-call cost against native |\n|---|---:|---|---|\n'
    table=table.replace('\n\nSecondary cuts','\n\n'+headline_change_line(changes)+'Secondary cuts',1)
    gap={r['cause']:r for r in link_gap['classes']}
    argument_zero=next((r['remaining_unlinked']for r in link_gap['reasons']if r['reason']=='native-entry: emitted_native_contract_argument_0'),0)
    callers=link_gap['caller_coverage'][0]['with_static_linked_direct_caller']
    gap_line=f"[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): {gap['entry_check']['remaining_unlinked']} entry checks (argument-zero {argument_zero}), {gap['runtime_refusal']['remaining_unlinked']} runtime refusals; **{gap['missing_native_entry']['remaining_unlinked']} missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): {callers} have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.\n\n"
    table=table.replace('\n\nSecondary cuts', '\n\n'+gap_line+context_line+'Secondary cuts',1)
    for r in data['scopes']:
        if r['scope']=='Whole image':continue
        representative_cost=r['per_call_cost_against_native'].split('; ')[0]
        if representative_cost!='unmeasured':representative_cost+='; binding unmeasured'
        table+=f'| {r["scope"]} | {r["linked_in_place"]:,}/{r["denominator"]:,} | ≥{r["observed_compiled_entries"]} witnessed (any wave) | {representative_cost} |\n'
    table+=f'\n[One named union](linked-coverage/analysis.md):RT{rt["linked_functions"]:,} +{added} distinct scoped lane names;scheduler +{logic} logic/{wrappers} trace wrappers. Sources/images remain scoped;largest common cohort RT{rt["linked_functions"]:,},not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.\n'+end
    revised=body[:a]+table+body[b:];revised=re.sub(r'\*\*\d+ compiled/unlinked:\d+ rejected /\d+ not checked /\d+ admitted\.\*\*',f"**{gap_counts['compiled_unlinked']} compiled/unlinked:{gap_counts['named_refusals_unlinked']} rejected /{gap_counts['unchecked_unlinked']} not checked /{gap_counts['admitted_unlinked']} admitted.**",revised)
    labels={
        'runtime: admitted body; no current coherent link receipt':'Admitted; no checked link receipt',
        'runtime: replacement result not scalar or void':'Replacement result not scalar/void',
        'btf_prototype: native argument pointee must be scalar or a scalar-only struct':'Native argument pointee restriction',
        "btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#":'Reference size unknown (not checked)',
        'ownership: # must be referenced or trusted':'Must be referenced/trusted',
        'other: # is ptr_<type> invalid variable offset: off=#, var_off=(#; #)':'Variable BTF-pointer offset',
        'other: pointer store: destination is not writable':'Destination not writable',
        'other: # is ptr_<type> invalid negative access: off=-#':'Negative BTF-pointer offset',
        'dependency not compiled':'Dependency not compiled',
        'assembly: inline asm':'Inline assembly','codegen: unimplemented opcode':'Unimplemented opcode'}
    classes=rows(scheduler_source()/'compiled-unlinked-classes.csv');visible=leading_classes(classes)
    visible.extend(r for r in classes if r['cause']in ['dependency not compiled','assembly: inline asm','codegen: unimplemented opcode']and r not in visible)
    cause_table='| Normalized compiled-gap cause | Functions | Owner |\n|---|---:|---|\n'+'\n'.join(f"| {labels.get(r['cause'],r['cause'])} | {r['functions']} | {r['owner']} |"for r in visible)
    revised=re.sub(r'\| Normalized compiled-gap cause \| Functions \| Owner \|\n.*?(?=\n\n)',lambda _:cause_table,revised,flags=re.S)
    revised=revised.replace('[Route admitted86]','[Prior route admitted86]')
    if current_target:=scheduler_status_line(gap_counts):
        revised=re.sub(r'^Target \*\*kernel/sched\*\*:.*$',lambda _:current_target,revised,flags=re.M)
    revised=re.sub(r'Latest (?:cross-lane )?links:\+\d+ logic/\d+ (?:trace )?wrappers\.',f'Latest cross-lane links:+{logic} logic/{wrappers} trace wrappers.',revised)
    if revised!=body:status.write_text(revised)
    paths.append(status)
    (raw/'linked-coverage-readback.json.gz').write_bytes(gzip.compress(json.dumps(data,sort_keys=True).encode(),mtime=0))
    (raw/'linked-coverage-reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    return paths

def refresh(commit=False):
    with locked(ROOT)as phase:
        data=collect();paths=render(data);relative=[str(p.relative_to(ROOT))for p in paths]
        if commit:submit_locked(ROOT,phase,relative)
        return data

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--watch',action='store_true');p.add_argument('--commit',action='store_true');a=p.parse_args()
    readers=[Path(__file__),Path(__file__).with_name('headline_changes.py'),
             ROOT/'runtime/link/named_cohort.py',ROOT/'runtime/process/task_cohort.py',
             ROOT/'runtime/link/transactions.py',Path(__file__).with_name('headline_attribution.py')]
    def reader_version():return tuple((p.stat().st_mtime_ns,p.stat().st_size)for p in readers)
    loaded=reader_version()
    while True:
        if a.watch and reader_version()!=loaded:
            # A resident old reader must not undo newly supported lane receipts.
            # Refreshes have completed and released the publication lock here.
            os.execv(sys.executable,sys.orig_argv)
        try:
            data=refresh(a.commit);report=dict(linked=len(data['ledger']),scopes=data['scopes'],pending=data['pending'],updated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),pid=__import__('os').getpid())
            (raw_directory()/'linked-coverage-watch.json.gz').write_bytes(gzip.compress(json.dumps(report).encode()))
            if not a.watch:print(json.dumps(report));return
        except Exception:
            if not a.watch:raise
            (ROOT/'.build/wk-whole-kernel/linked-coverage-watch-error.txt.gz').write_bytes(gzip.compress(traceback.format_exc().encode()))
        time.sleep(30)

if __name__=='__main__':main()
