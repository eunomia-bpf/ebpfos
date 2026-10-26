"""Exercise an exclusive method of a shared scheduler-class object in KVM."""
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
from tools.kvm_guest import guest


def report(raw):
    def read(root, name):
        return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
    events = [json.loads(line) for line in read(raw/'session/object-link', 'object-session.jsonl').splitlines()]
    refused = [event for event in events if event['op'] == 'prepare_global' and event['errno']]
    if [event['reason'] for event in refused] != ['method_not_exclusive_to_shared_object', 'shared_object_requires_unchanged_source']:
        raise ValueError('shared object refusal controls differ')
    if any(event['kernel_publications'] for event in refused):
        raise ValueError('refused object was published')
    statuses = [event for event in events if event['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 0] or [e['controller_journal_open'] for e in statuses] != [True, False]:
        raise ValueError('shared object code lifetime differs')
    rows = []
    for stage in ['original', 'selected', 'restored']:
        values = list(csv.DictReader(io.StringIO(read(raw/'session/object-link', stage+'.csv'))))
        if len(values) != 1:
            raise ValueError('missing class observation')
        row = values[0]
        if any(row[key] != value for key, value in [('calls', '64'), ('errors', '0'), ('order', '1'), ('tables_unchanged', '1'), ('task_is_stop', '1'), ('policy_transitions', '16')]):
            raise ValueError('class identity/order/native behavior differs')
        if (int(row['target']) != 0) != (stage == 'selected'):
            raise ValueError('class method jump not switched/restored')
        rows.append(dict(stage=stage, **row))
    native = list(csv.DictReader(io.StringIO(read(raw/'native/native', 'classes.csv'))))
    if read(raw/'native/native', 'classes.rc').strip() != '0' or len(native) != 1:
        raise ValueError('native class control failed')
    keys = [key for key in native[0] if key != 'target']
    if any(any(row[key] != native[0][key] for key in keys) for row in rows):
        raise ValueError('separate native comparison differs')
    out = raw/'extract';out.mkdir(exist_ok=True)
    for name, records in [('classes', rows), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], reason=e.get('reason',''), kernel_publications=e.get('kernel_publications',''), code_units_alive=e.get('code_units_alive','')) for e in events])]:
        with (out/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator='\n');writer.writeheader();writer.writerows(records)
    return dict(operations=len(events), explicit_method_calls=192, policy_transitions=48, private_task_binding=False, shared_class_binding=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','binding-ir','binding-optimized-ir','binding-elf','work','out','effects-reader']:
        p.add_argument('--'+name, type=Path, required=True)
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
    before = 'static void task_tick_stop(struct rq *rq, struct task_struct *curr, int queued)\n{\n}'
    assert text.count(before) == 1
    changed = text.replace(before, before[7:-1]+' volatile int changed_private_state = 1;\n (void)changed_private_state;\n}')
    module, versions, effects = build_versions(source_tree=source, build=build, recipe=build/'kernel/sched/.build_policy.o.cmd',
        root='task_tick_stop', module='rt_sched_versions', units=[('original', text), ('changed', changed)], work=work, out=out, run=run, pahole='pahole', native_ir=args.binding_optimized_ir.resolve())
    target, rejected = [v['entries'][0]['target'] for v in versions]
    def binding(index, replacement):
        return [dict(function='task_tick_stop', replacement=replacement, source=str(effects[index]), source_function='task_tick_stop')]
    session = Session().baseline('task_tick_stop', effects[0])
    session.execute(['/bin/busybox','insmod','/rt_sched_versions.ko'])
    session.execute(['/sched-workload','original'], stdout='/output/original.csv')
    session.link('wrong', binding(0,target), backend='native', module='rt_sched_versions', shared_object='idle_sched_class', expect_errno=-95)
    session.link('changed', binding(1,rejected), backend='native', module='rt_sched_versions', shared_object='stop_sched_class', expect_errno=-95)
    session.link('stop', binding(0,target), backend='native', module='rt_sched_versions', shared_object='stop_sched_class')
    session.status('stop').select('stop').execute(['/sched-workload',target], stdout='/output/selected.csv')
    session.execute(['/sched-workload','pinned']).unlink('stop')
    session.execute(['/sched-workload','original'], stdout='/output/restored.csv')
    session.execute(['/sched-workload','unload']).status('stop', release_wait_ms=5000)
    session.run(work=work/'session', out=out/'session', sdk=source, image=args.image.resolve(), libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a',
        binding_ir=args.binding_ir.resolve(), binding_optimized_ir=args.binding_optimized_ir.resolve(), binding_elf=args.binding_elf.resolve(),
        effects_reader=args.effects_reader.resolve(), differential_effects=True, mode='native-comparison',
        file=['sched-workload='+str(work/'sched-workload'),'rt_sched_versions.ko='+str(module/'rt_sched_versions.ko')])
    native = out/'native';native.mkdir(exist_ok=True)
    guest(work/'native', native, args.image.resolve(), {'sched-workload':work/'sched-workload'},
          '/sched-workload original > /output/classes.csv 2> /output/classes.log\necho $? > /output/classes.rc\n', 'native', memory_mib=512, timeout_seconds=120)
    print(json.dumps(report(out)))


if __name__ == '__main__': main()
