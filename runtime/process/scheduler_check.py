"""Exercise exclusive methods of a shared scheduler-class object in KVM."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import build_versions
from runtime.link.sdk import sdk_includes
from tools.kvm_guest import guest


def report(raw):
    def read(root, name):
        return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
    events = [json.loads(line) for line in read(raw/'session/object-link', 'object-session.jsonl').splitlines()]
    refused = [event for event in events if event['op'] == 'prepare_global' and event['errno']]
    if [event['reason'] for event in refused[:2]] != ['method_not_exclusive_to_shared_object', 'shared_object_requires_unchanged_source']:
        raise ValueError('shared object refusal controls differ')
    if any(event['kernel_publications'] for event in refused):
        raise ValueError('refused object was published')
    for event in refused[2:]:
        if event['name'] not in ('abi', 'duplicate') or event['errno'] != (-91 if event['name']=='abi' else -22):
            raise ValueError('batch refusal control differs')
    statuses = [event for event in events if event['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 0] or [e['controller_journal_open'] for e in statuses] != [True, False]:
        raise ValueError('shared object code lifetime differs')
    native = list(csv.DictReader(io.StringIO(read(raw/'native/native', 'classes.csv'))))
    if read(raw/'native/native', 'classes.rc').strip() != '0' or len(native) not in (1, 3, 4):
        raise ValueError('native class control failed')
    if len(refused) != (4 if len(native)>1 else 2):
        raise ValueError('missing refusal controls')
    if len(native)==3 and ([row.get('operation') for row in native] != ['task_tick','update_curr','wakeup_preempt'] or len({row['method'] for row in native})!=3):
        raise ValueError('batch must observe three distinct methods')
    if len(native)==4 and ([row.get('operation') for row in native] != ['select_task_rq','balance','pick_task','set_next_task'] or len({row['method'] for row in native})!=4):
        raise ValueError('stateful batch must observe four distinct methods')
    if len(native)==3:
        controls=list(csv.DictReader(io.StringIO(read(raw/'session/object-link','journal-controls.csv'))))
        expected=[('duplicate_after_valid_entry','16','-22'),('invalid_id_after_valid_entry','3','-22'),('wrong_prototype_after_valid_entry','3','-91')]
        if [(row['case'],row['count'],row['errno']) for row in controls]!=expected or any(row['descriptor']!='-1' for row in controls):
            raise ValueError('L1 journal refusal controls differ')
        with (raw/'journal-controls.csv').open('w') as f:
            writer=csv.DictWriter(f,fieldnames=controls[0],lineterminator='\n');writer.writeheader();writer.writerows(controls)
    rows = []
    for stage in ['original', 'selected', 'restored']:
        values = list(csv.DictReader(io.StringIO(read(raw/'session/object-link', stage+'.csv'))))
        if len(values) != len(native):
            raise ValueError('missing class observation')
        for row, original in zip(values, native):
            if any(row[key] != value for key, value in [('calls', '64'), ('errors', '0'), ('order', '1'), ('tables_unchanged', '1'), ('task_is_stop', '1'), ('policy_transitions', '16')]):
                raise ValueError('class identity/order/native behavior differs')
            if (int(row['target']) != 0) != (stage == 'selected'):
                raise ValueError('class method jump not switched/restored')
            if any(row[key] != original[key] for key in original if key != 'target'):
                raise ValueError('separate native comparison differs')
            rows.append(dict(stage=stage, **row))
    out = raw/'extract';out.mkdir(exist_ok=True)
    for name, records in [('classes', rows), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], reason=e.get('reason',''), kernel_publications=e.get('kernel_publications',''), code_units_alive=e.get('code_units_alive','')) for e in events])]:
        with (out/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator='\n');writer.writeheader();writer.writerows(records)
    return dict(operations=len(events), methods=len(native), explicit_method_calls=sum(int(row['calls']) for row in rows), policy_transitions=sum(int(row['policy_transitions']) for row in rows), private_task_binding=False, shared_class_binding=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','work','out','effects-reader']:
        p.add_argument('--'+name, type=Path, required=True)
    kinds=p.add_mutually_exclusive_group()
    kinds.add_argument('--batch', action='store_true', help='bind all three constant stop-class methods in one journal')
    kinds.add_argument('--stateful', action='store_true', help='bind four nonconstant stop-class methods in one journal')
    args = p.parse_args()
    source, build, work, out = [getattr(args, name).resolve() for name in ['source','build','work','out']]
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv));r = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
        if r.returncode: raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-3000:])
        return r.stdout
    for path in [Path(__file__), *(ROOT/'tests/scheduler-views').iterdir()]:
        if path.is_file(): (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    run('workload-build', ['clang-18','-O2','-static',ROOT/'tests/scheduler-views/workload.c','-o',work/'sched-workload'])
    text = (source/'kernel/sched/stop_task.c').read_text()
    if args.stateful:
        before='return task_cpu(p);'
        assert text.count(before)==1
        changed=text.replace(before,'return task_cpu(p) ^ 1;')
        roots=['select_task_rq_stop','balance_stop','pick_task_stop','set_next_task_stop']
    else:
        before = 'static void task_tick_stop(struct rq *rq, struct task_struct *curr, int queued)\n{\n}'
        assert text.count(before) == 1
        changed = text.replace(before, before[7:-1]+' volatile int changed_private_state = 1;\n (void)changed_private_state;\n}')
        roots = ['task_tick_stop', 'update_curr_stop', 'wakeup_preempt_stop'] if args.batch else ['task_tick_stop']
    module, versions, effects = build_versions(source_tree=source, build=build, recipe=build/'kernel/sched/.build_policy.o.cmd',
        root=roots, module='rt_sched_versions', units=[('original', text), ('changed', changed)], work=work, out=out, run=run, pahole='pahole', native_ir=args.binding_optimized_ir.resolve())
    targets = [{entry['source']:entry['target'] for entry in version['entries']} for version in versions]
    def binding(index):
        return [dict(function=root, replacement=targets[index][root], source=str(effects[index]), source_function=root) for root in roots]
    session = Session()
    for root in roots:session.baseline(root, effects[0])
    session.execute(['/bin/busybox','insmod','/rt_sched_versions.ko'])
    originals = ['original']*len(roots)
    prefix=['/sched-workload',*(['stateful'] if args.stateful else [])]
    session.execute([*prefix,*originals], stdout='/output/original.csv')
    session.link('wrong', binding(0), backend='native', module='rt_sched_versions', shared_object='idle_sched_class', expect_errno=-95)
    session.link('changed', binding(1), backend='native', module='rt_sched_versions', shared_object='stop_sched_class', expect_errno=-95)
    if args.batch or args.stateful:
        mismatched = binding(0);mismatched[0]['replacement'] = targets[0][roots[-1 if args.stateful else 1]]
        session.link('abi', mismatched, backend='native', module='rt_sched_versions', shared_object='stop_sched_class', expect_errno=-91)
        # Sixteen is the largest constant/exclusive table width in this image.
        session.link('duplicate', [binding(0)[0]]*16, backend='native', module='rt_sched_versions', shared_object='stop_sched_class', expect_errno=-22)
    if args.batch:
        includes=sdk_includes(source,work,run)
        run('journal-check-build',['clang++-18','-static','-O2','-std=c++17','-DRT_NATIVE_CAPACITY=16','-I'+str(ROOT),*includes,ROOT/'tests/scheduler-views/entries.cpp',build/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',work/'journal-check'])
        session.execute(['/journal-check',*[targets[0][root] for root in roots]],stdout='/output/journal-controls.csv')
    session.link('stop', binding(0), backend='native', module='rt_sched_versions', shared_object='stop_sched_class')
    session.status('stop').select('stop').execute([*prefix,*[targets[0][root] for root in roots]], stdout='/output/selected.csv')
    session.execute(['/sched-workload','pinned']).unlink('stop')
    session.execute([*prefix,*originals], stdout='/output/restored.csv')
    session.execute(['/sched-workload','unload']).status('stop', release_wait_ms=5000)
    session.run(work=work/'session', out=out/'session', sdk=source, image=args.image.resolve(), libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a',
        binding_ir=args.binding_ir.resolve(), binding_optimized_ir=args.binding_optimized_ir.resolve(), binding_elf=args.binding_elf.resolve(),
        effects_reader=args.effects_reader.resolve(), differential_effects=True, mode='native-comparison',
        file=['sched-workload='+str(work/'sched-workload'),'rt_sched_versions.ko='+str(module/'rt_sched_versions.ko'),*(['journal-check='+str(work/'journal-check')] if args.batch else [])])
    native = out/'native';native.mkdir(exist_ok=True)
    guest(work/'native', native, args.image.resolve(), {'sched-workload':work/'sched-workload'},
          ' '.join([*prefix,*originals])+' > /output/classes.csv 2> /output/classes.log\necho $? > /output/classes.rc\n', 'native', memory_mib=512, timeout_seconds=120)
    print(json.dumps(report(out)))


if __name__ == '__main__': main()
