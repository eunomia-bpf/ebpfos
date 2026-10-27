#!/usr/bin/env python3
"""Own the sole image-wide open-boundary census and refresh committed rules."""
import argparse
import fcntl
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parent))

def write_packed(path,value):
    path.write_bytes(gzip.compress(json.dumps(value,sort_keys=True).encode(),mtime=0))

# These receipt/scheduling modules do not lower source,prepare load objects or
# execute verification. Their edits must not create another compiler epoch.
REPORTING_ONLY=frozenset({'tools/eval/whole_image/linked_coverage.py',
    'tools/eval/whole_image/publication.py',
    'tools/eval/whole_image/owned_rows.py',
    'tools/eval/whole_image/scope_rank.py',
    'tools/eval/whole_image/scope_interval.py',
    'tools/eval/whole_image/scope_failures.py',
    'tools/eval/whole_image/retire_eval_raw.py',
    'tools/eval/whole_image/scheduler_current_gap.py',
    'tools/eval/whole_image/headline_changes.py',
    'tools/eval/whole_image/headline_attribution.py',
    'tools/eval/whole_image/report.py',
    'tools/eval/whole_image/checkpoint_delta.py',
    'tools/eval/whole_image/epoch_status.py',
    'tools/eval/whole_image/hint_triage.py',
    'tools/eval/whole_image/object_closure.py',
    'tools/eval/whole_image/open_image_frontier.py',
    'tools/eval/whole_image/open_image_watch.py',
    'tools/eval/whole_image/full_comparison.py',
    'tools/eval/whole_image/full_detail.py',
    'tools/eval/whole_image/prefix_refresh.py',
    'tools/eval/whole_image/prefix_report.py',
    'tools/eval/whole_image/context_readmission.py',
    'tools/eval/whole_image/context_admit.py',
    'tools/eval/whole_image/context_report.py',
    'tools/eval/whole_image/context_finish.py',
    'tools/eval/whole_image/context_retire.py',
    'tools/eval/whole_image/retire_open_intermediates.py'})

def compiler_entries(data):
    relevant=[]
    for row in data.split(b'\0'):
        if not row:continue
        name=row.split(b'\t',1)[1].decode();path=Path(name)
        if name in REPORTING_ONLY or name.replace('experiments/wk-whole-kernel/', 'tools/eval/whole_image/') in REPORTING_ONLY or (path.suffix=='.py'and path.name.startswith('test_')):continue
        if path.suffix in {'.c','.cc','.cpp','.h','.inc','.def','.py'} or name.endswith('canonical-catalog.csv'):
            relevant.append(row)
    return relevant

def compiler_key(revision):
    data=subprocess.check_output(['git','ls-tree','-rz',revision,'--','tools/componentizer',
        'tools/ownership','tools/eval/whole_image','experiments/wk-whole-kernel','experiments/wk-busybox-open/scoped.py',
        'experiments/p-asm-files','tools/kvm_guest','tools/kvm_guest.py'],cwd=ROOT)
    return hashlib.sha256(b'\0'.join(compiler_entries(data))).hexdigest()

def refresh_ready(started, now, interval, previous_key, current_key):
    return now >= started + interval and current_key != previous_key


def published_run(fallback, state=None):
    """Keep the last published epoch while its successor has no verdict yet."""
    fallback=Path(fallback).resolve()
    state=Path(state) if state is not None else ROOT/'.build/wk-whole-kernel/open-image-current.json'
    if not state.exists():return fallback
    record=json.loads(state.read_text());candidate=ROOT/record['raw']
    return candidate.resolve() if (candidate/'stream-publication.json.gz').is_file() else fallback


def wait_for_refresh(revision, key, started, interval):
    while True:
        current=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        if refresh_ready(started,time.time(),interval,key,compiler_key(current)):
            return
        time.sleep(30)


def adopted_alive(record):
    process=Path('/proc')/str(record['pid'])
    try:
        command=(process/'cmdline').read_bytes().split(b'\0')
        state=(process/'stat').read_text().split(') ',1)[1].split()[0]
    except FileNotFoundError:
        return False
    # The same live compiler survives supervisor replacement. Never adopt an
    # unrelated reused PID or create a second image census beside it.
    return state!='Z' and str((ROOT/record['raw']).resolve()).encode() in command


def bundle_completed_logs(raw):
    """Compact terminal log files after their sole controller has exited."""
    raw=Path(raw)
    result=raw/'result.json.gz'
    if not result.is_file() or not (raw/'compile').is_dir():return False
    if json.loads(gzip.decompress(result.read_bytes())).get('pending')!=0:return False
    from retention import bundle_raw
    bundle_raw(raw/'compile')
    return True


def finish_closures(raw,jobs=4,update_status=True):
    """Finish emitted-closure accounting without another compile or guest."""
    raw=Path(raw).resolve()
    terminal=raw/'result.json.gz';publication=raw/'stream-publication.json.gz'
    if not terminal.is_file()or not publication.is_file():return None
    counts=json.loads(gzip.decompress(terminal.read_bytes()))
    if counts.get('pending')!=0:return None
    snapshot=json.loads(gzip.decompress(publication.read_bytes()))
    if counts.get('completed')!=counts.get('total')or snapshot['counts']!=counts:
        raise ValueError('terminal result and published whole-image cohort differ')
    out=ROOT/'experiments/wk-whole-kernel/open-image'/raw.name/'closure-completed'
    capsule=raw/'object-closure/closure-completed/completion.json.gz'
    if capsule.is_file():
        result=json.loads(gzip.decompress(capsule.read_bytes()))
    else:
        from object_closure import measure
        previous=[]
        for source in sorted((ROOT/'results').glob('wk-open-image-*'),reverse=True):
            if source==raw or source.name>=raw.name:continue
            marker=source/'result.json.gz'
            if marker.is_file()and json.loads(gzip.decompress(marker.read_bytes())).get('pending')==0:
                previous.append(source)
            if len(previous)==2:break
        result=measure(raw,out,jobs,raw_subdir=Path('closure-completed'),reuse_from=previous)
        if result['published_originals']!=counts['completed']:
            raise ValueError('closure audit did not consume the completed published cohort')
    if result['current_emitted_closures']+result['remaining_without_established_closure']!=counts['total']:
        raise ValueError('completed cohort does not cover the canonical original inventory')
    # The auditor preserves raw capsules before writing tables. The completion
    # marker follows the analysis; a failed export never becomes final credit.
    analysis=out/'analysis.md'
    analysis.write_text(f'''# Completed whole-image emitted-closure accounting

Raw: `{raw.relative_to(ROOT)}/object-closure/closure-completed/`. The terminal
published cohort contains {counts['completed']:,} original functions:
{counts['compiled']:,} compiled, {counts['own_body_admitted']:,} own-body admitted,
and {counts['complete_load_admitted']:,} complete loads admitted. This reader
examines {result['current_complete_loads_examined']:,} actual complete loads with
named own-body admission and establishes **{result['current_emitted_closures']:,}
emitted artifact closures**. [Counts](counts.csv), [every examined root](functions.csv).

{result['reused_same_receipt_closures']:,} successful prior capsules match the
current actual loaded object, full P9 recipe and verifier receipt;
{result['freshly_audited_emitted_closures']:,} graphs are freshly audited.
The graphs contain {result['real_helper_instances']:,} real helper instances
(per root, not unique original functions). Every emitted callee has a real
global body and named verifier success. Missing bodies remain dependency not
compiled. [Cause-only first stops](audit-stops.csv),
[blocking callee ranking](missing-body-first-stops.csv), [secondary cuts](scopes.csv).
Later stops are censored; this is not a transitive source blocking count.

This adds zero compiler calls, zero KVM boots, zero source-equivalence claims
and zero live links. The underlying compiler/image and real KVM verdicts are
recorded in the [parent census](../analysis.md); limits are unchanged.
Native boundaries, exception-entry declarations, function values and missing
global bodies keep their actual obligations. An emitted closure is not a
proof that every original source callee was independently compiled, nor a
replacement-entry verdict. Other originals remain without established closure.
All CSVs are bounded to 1 MB through the shared measurement writer.
''')
    capsule.parent.mkdir(parents=True,exist_ok=True)
    (capsule.parent/'open_image_watch.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    write_packed(capsule,result)
    from publication import locked,submit_locked
    with locked(ROOT)as queue:
        paths=[str(p.relative_to(ROOT))for p in out.iterdir()if p.suffix in {'.csv','.md'}]
        if update_status:
            status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
            prefix='Current emitted closure:'
            line=(f'{prefix} [completed {counts["completed"]:,}-name census]'
                  f'(open-image/{raw.name}/closure-completed/analysis.md) establishes'
                  f'{result["current_emitted_closures"]:,} artifact closures;'
                  f'{result["reused_same_receipt_closures"]:,} exact-receipt reuse/'
                  f'{result["freshly_audited_emitted_closures"]:,} fresh audits. '
                  'Source equivalence and linked-artifact closure remain unproved;0 new links.')
            old=next((i for i,l in enumerate(lines)if l.startswith(prefix)),None)
            if old is None:lines.append(line)
            else:lines[old]=line
            status.write_text('\n'.join(lines)+'\n');paths.append(str(status.relative_to(ROOT)))
        submit_locked(ROOT,queue,paths,note='Completed census emitted-closure audit; exact object/recipe/receipt reuse only; no new compiler, KVM or link credit.')
    return result


def finish_completed_run(raw):
    bundle_completed_logs(raw)
    try:finish_closures(raw)
    except Exception as error:
        # Keep an actual reporting failure separate from compiler/verifier
        # results, and keep the existing refresh loop alive for the next epoch.
        import csv
        raw=Path(raw);write_packed(raw/'closure-finalization-error.json.gz',dict(error=repr(error)))
        out=ROOT/'experiments/wk-whole-kernel/open-image'/raw.name;out.mkdir(parents=True,exist_ok=True)
        analysis=out/'closure-finalization-error.md';data=out/'closure-finalization-error.csv'
        analysis.write_text(f'# Closure accounting remains incomplete\n\nRaw: `{raw.relative_to(ROOT)}/closure-finalization-error.json.gz`. '
            f'The reporting reader failed with `{error!r}`. No final closure count is established by this attempt. '
            'Compiler/verifier results are unchanged; the supervisor retains the ordinary refresh schedule. '
            '[Reporting failure](closure-finalization-error.csv).\n')
        with data.open('w',newline='')as stream:
            writer=csv.writer(stream,lineterminator='\n');writer.writerow(['stage','error','new_compiler_calls','new_KVM_calls','new_links'])
            writer.writerow(['completed closure accounting',repr(error),0,0,0])
        from publication import submit
        submit(ROOT,[str(p.relative_to(ROOT))for p in [analysis,data]])
        print('Completed closure reporting failed: '+repr(error),flush=True)


def supervisor_lease(root):
    """One adopter may own the next epoch; a duplicate exits without waiting."""
    directory=Path(root)/'.build/wk-whole-kernel';directory.mkdir(parents=True,exist_ok=True)
    lease=(directory/'open-image-supervisor.lock').open('a+')
    try:fcntl.flock(lease,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lease.close();return None
    return lease

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['kernel-build','native-set','definition-json','inventory-reader','original-inventory']:
        p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=8);p.add_argument('--load-jobs',type=int,default=4)
    p.add_argument('--batch-size',type=int,default=64);p.add_argument('--watch',action='store_true')
    p.add_argument('--refresh-seconds',type=float,default=43200,
                   help='minimum interval between coverage epochs; default twice daily')
    p.add_argument('--adopt-current',type=Path,
                   help='adopt the existing census after replacing only its supervisor')
    a=p.parse_args()
    if a.refresh_seconds < 0:p.error('--refresh-seconds must be nonnegative')
    lease=supervisor_lease(ROOT)
    if lease is None:
        print('Another process owns the sole whole-image supervisor; no census launched.',flush=True)
        return 0
    if a.adopt_current:
        record=json.loads(a.adopt_current.read_text())
        launch=ROOT/record['raw']/'launch.json.gz'
        started=record.get('started_at',launch.stat().st_mtime)
        while adopted_alive(record):time.sleep(30)
        finish_completed_run(ROOT/record['raw'])
        if not a.watch:return 0
        # Recompute the old pin using the current scheduling projection too.
        # A scheduler-key cleanup is not a changed compiler/input recipe.
        wait_for_refresh(record['revision'],compiler_key(record['revision']),started,a.refresh_seconds)
    while True:
        revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
        key=compiler_key(revision)
        name='wk-open-image-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        raw=ROOT/'results'/name;raw.mkdir()
        build=ROOT/'.build/wk-whole-kernel'/name;build.mkdir()
        controller=ROOT/'.build/wk-whole-kernel'/(name+'-controller.py')
        code=subprocess.check_output(['git','show',revision+':experiments/wk-busybox-open/scoped.py'],cwd=ROOT)
        controller.write_bytes(code);(raw/'controller.py.gz').write_bytes(gzip.compress(code,mtime=0))
        argv=[sys.executable,'-P',str(controller),'--whole-image-open','--build',str(build),'--raw',str(raw),
            '--revision',revision,'--jobs',str(a.jobs),'--load-jobs',str(a.load_jobs),'--open-batch-size',str(a.batch_size)]
        for flag in ['kernel-build','native-set','definition-json','inventory-reader','original-inventory']:
            argv.extend(['--'+flag,str(getattr(a,flag.replace('-','_')).resolve())])
        record=dict(revision=revision,compiler_key=key,started_at=time.time(),argv=argv,raw=str(raw.relative_to(ROOT)),
            build=str(build),phase='launched; compilation and admission pending',canonical_inputs_copied=0,
            cpus=4,memory_mb=4096,total_originals=20965)
        write_packed(raw/'launch.json.gz',record)
        out=ROOT/'experiments/wk-whole-kernel/open-image'/name;out.mkdir(parents=True)
        analysis=out/'analysis.md';counts=out/'counts.csv'
        analysis.write_text(f'''# Whole-image independent-body open boundary

Compilation and own-body admission are **pending** for all20,965 originals.
Compiler `{revision}`; actual checked boundary `{a.native_set}`, image `{a.kernel_build}`.
Each root keeps its own source; every other original body requires a checked native import.
Missing registration/ABI/contracts refuse. No placeholders or unchecked native calls.
Real compiler-generated outlining remains in its original unit. P9 compilation/preparation/verdict caches are used.
Four CPUs/4,096MiB and existing limits are unchanged; inherited L1 subprogram cap2048 versus upstream256.
No execution or compiled-closure result is claimed by this census.

Raw commands: `{raw.relative_to(ROOT)}/launch.json.gz`; frozen controller compressed beside it.
Per-batch actual KVM receipts and audit/CSV are published here as they complete.
RT consumes the `rt-admitted-NNNN.csv` files immediately; no other lane's result is a prerequisite.
The watcher refreshes against newly committed compiler rules, reusing identical unit and verdict cache entries.
The prior closed-callee full batch022937 is superseded, with its partial evidence retained.
''')
        counts.write_text('metric,value\ntotal_originals,20965\ncompiled,pending\nown_body_admitted,pending\nentry_execution,unmeasured\ncanonical_inputs_copied,0\n')
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
        prefix='Open-boundary whole image:'
        line=f'{prefix} all20,965 originals **pending**; [live analysis/RT list](open-image/{name}/analysis.md). Latest committed compiler;checked native callees;P9 caches;4CPU/4GiB,limits unchanged.'
        old=next((i for i,l in enumerate(lines) if l.startswith(prefix)),None)
        if old is None:lines.insert(2,line+'\n')
        else:lines[old]=line
        # Do not leave the superseded batch labeled active.
        lines=[l.replace('Active022937:', 'Superseded022937:') for l in lines]
        status.write_text('\n'.join(lines)+'\n')
        from publication import submit
        submit(ROOT,[str(p.relative_to(ROOT)) for p in [analysis,counts,status]])
        with (build/'controller.log').open('ab') as log:
            child=subprocess.Popen(argv,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        record['pid']=child.pid
        write_packed(raw/'launch-process.json.gz',record)
        state=ROOT/'.build/wk-whole-kernel/open-image-current.json';state.write_text(json.dumps(record,indent=2)+'\n')
        print(json.dumps(record),flush=True)
        rc=child.wait()
        write_packed(raw/'controller-exit.json.gz',dict(returncode=rc))
        finish_completed_run(raw)
        if rc:
            with analysis.open('a') as s:s.write(f'\nController exited{rc}; exact failure remains in `{build}/controller.log`. No pending body receives a verdict.\n')
            from publication import submit
            submit(ROOT,[str(analysis.relative_to(ROOT))])
        if not a.watch:return rc
        wait_for_refresh(revision,key,record['started_at'],a.refresh_seconds)

if __name__=='__main__':sys.exit(main())
