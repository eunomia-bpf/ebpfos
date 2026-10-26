"""Exercise three shared scheduler classes from one unchanged source generation."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

INTERVAL_ACTORS = ['global', 'deadline', 'rt', 'fair', 'restored']
PRIORITY_ACTORS = ['global', 'deadline', 'after_deadline', 'restored']


def native_reference(work, out, image, interval, priority, state):
    guest(work, out, image, {'interval-workload': interval, 'priority-workload': priority, 'rt_sched_state.ko': state},
          '/bin/busybox insmod /rt_sched_state.ko\necho $? > /output/state.rc\n'
          '/interval-workload original original > /output/intervals.csv 2> /output/intervals.log\necho $? > /output/intervals.rc\n'
          '/priority-workload original > /output/priorities.csv 2> /output/priorities.log\necho $? > /output/priorities.rc\n'
          '/bin/busybox rmmod rt_sched_state\necho $? > /output/state-close.rc\n',
          'native', memory_mib=2048, timeout_seconds=120)


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()

    def table(path):
        return list(csv.DictReader(io.StringIO(read(path))))

    native = raw/'native/native'; output = raw/'session/object-link'
    for name in ['state.rc', 'state-close.rc', 'intervals.rc', 'priorities.rc']:
        if read(native/name).strip() != '0':
            raise ValueError('native workload failed: '+name)
    original_intervals = table(native/'intervals.csv'); original_priorities = table(native/'priorities.csv')
    if len(original_intervals) != 9 or len(original_priorities) != 3:
        raise ValueError('incomplete native observations')
    intervals = []; priorities = []
    for actor in INTERVAL_ACTORS:
        values = table(output/(actor+'-intervals.csv'))
        if len(values) != 9:
            raise ValueError('incomplete interval observations: '+actor)
        for row, original in zip(values, original_intervals):
            selected = (actor == 'rt' and row['policy'] != '0') or (actor == 'fair' and row['policy'] == '0')
            if bool(int(row['target'])) != selected:
                raise ValueError('unexpected interval entry jump: '+actor)
            if any(row[key] != value for key, value in dict(calls='64', errors='0', order='1', tables_unchanged='1').items()):
                raise ValueError('interval or class identity differs: '+actor)
            if any(row[key] != original[key] for key in original if key != 'target'):
                raise ValueError('native interval differs: '+actor)
            intervals.append(dict(actor=actor, **row))
    for actor in PRIORITY_ACTORS:
        values = table(output/(actor+'-priorities.csv'))
        if len(values) != 3:
            raise ValueError('incomplete priority observations: '+actor)
        for row, original in zip(values, original_priorities):
            if bool(int(row['target'])) != (actor == 'deadline') or row['deadline'] != row['returned_deadline']:
                raise ValueError('priority result or entry jump differs: '+actor)
            expected = dict(calls='64', errors='0', deadline_matches='64', accounting_valid='64', order='1', tables_unchanged='1')
            if any(row[key] != value for key, value in expected.items()):
                raise ValueError('priority or class identity differs: '+actor)
            if any(row[key] != original[key] for key in original if key not in ['target', 'deadline', 'returned_deadline']):
                raise ValueError('native priority relation differs: '+actor)
            priorities.append(dict(actor=actor, **row))
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    refused = [e for e in events if e['op'] == 'prepare_global' and e['errno']]
    if [(e['name'], e['errno']) for e in refused] != [('wrong', -95), ('abi', -91)] or any(e['kernel_publications'] for e in refused):
        raise ValueError('refusal controls differ')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 0, 1, 0, 1, 0] or [e['controller_journal_open'] for e in statuses] != [True, False, True, False, True, False]:
        raise ValueError('shared journal or module lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('intervals', intervals), ('priorities', priorities), ('native-intervals', original_intervals), ('native-priorities', original_priorities), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], code_units_alive=e.get('code_units_alive', ''), controller_journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(intervals)+len(priorities), explicit_method_calls=sum(int(r['calls']) for r in intervals+priorities), replacement_calls=sum(int(r['calls']) for r in intervals+priorities if int(r['target'])), native_observations=len(original_intervals)+len(original_priorities), executed_native_bodies=3)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf', 'effects-reader', 'module', 'units', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); work = a.work.resolve(); out = a.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    source = a.source.resolve(); build = a.build.resolve()

    def run(label, cmd, cwd=None):
        cmd = list(map(str, cmd)); q = subprocess.run(cmd, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout

    for path in [Path(__file__), *(ROOT/'tests/scheduler-views').iterdir()]:
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    for client in ['interval', 'priority']:
        run(client+'-build', ['clang-18', '-O2', '-static', ROOT/'tests/scheduler-views'/(client+'.c'), '-o', work/(client+'-workload')])
    state = work/'state'; state.mkdir(exist_ok=True)
    shutil.copyfile(ROOT/'tests/scheduler-views/state.c', state/'state.c')
    (state/'Makefile').write_text('obj-m := rt_sched_state.o\nrt_sched_state-y := state.o\n')
    run('state-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(state), 'LLVM=-18', 'modules'])
    (out/'state.ko.gz').write_bytes(gzip.compress((state/'rt_sched_state.ko').read_bytes()))
    roots = ['get_prio_dl', 'get_rr_interval_rt', 'get_rr_interval_fair']; effects = {}
    for i, unit in enumerate(json.loads(a.units.read_text())['translation_units']):
        _, compiled = compile_units(build=build, recipe=Path(unit['recipe']), units=[('unit'+str(i), Path(unit['source']).read_text())], work=work, out=out, run=run)
        names = {line.split()[-1] for line in run('names-'+str(i), ['llvm-nm-18', '--defined-only', compiled[0]]).decode().splitlines() if line.split()}
        for root in roots:
            if root in names:
                effects[root] = compiled[0]
    if set(effects) != set(roots):
        raise ValueError('incomplete unchanged source units')
    versions = json.loads((a.module.parent/'versions.json').read_text())['versions']
    targets = {entry['source']: entry['target'] for entry in versions[0]['entries']}

    def binding(root, target=None):
        return [dict(function=root, replacement=target or targets[root], source=str(effects[root]), source_function=root)]

    s = Session()
    for root in roots:
        s.baseline(root, effects[root])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko']).execute(['/bin/busybox', 'insmod', '/rt_sched_state.ko'])
    s.execute(['/interval-workload', 'original', 'original'], stdout='/output/global-intervals.csv').execute(['/priority-workload', 'original'], stdout='/output/global-priorities.csv')
    s.link('wrong', binding(roots[0]), backend='native', module='rt_sched_private', shared_object='rt_sched_class', expect_errno=-95)
    s.link('abi', binding(roots[0], targets['task_woken_dl']), backend='native', module='rt_sched_private', shared_object='dl_sched_class', expect_errno=-91)
    s.link('deadline', binding(roots[0]), backend='native', module='rt_sched_private', shared_object='dl_sched_class').status('deadline').select('deadline')
    s.execute(['/priority-workload', targets[roots[0]]], stdout='/output/deadline-priorities.csv').execute(['/interval-workload', 'original', 'original'], stdout='/output/deadline-intervals.csv')
    s.execute(['/priority-workload', 'pinned']).unlink('deadline').execute(['/priority-workload', 'unload']).status('deadline', release_wait_ms=5000)
    s.execute(['/priority-workload', 'original'], stdout='/output/after_deadline-priorities.csv')
    for name, root, table in [('rt', roots[1], 'rt_sched_class'), ('fair', roots[2], 'fair_sched_class')]:
        s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko'])
        s.link(name, binding(root), backend='native', module='rt_sched_private', shared_object=table).status(name).select(name)
        args = [targets[root], 'original'] if name == 'rt' else ['original', targets[root]]
        s.execute(['/interval-workload', *args], stdout='/output/'+name+'-intervals.csv')
        s.execute(['/priority-workload', 'pinned']).unlink(name).execute(['/priority-workload', 'unload']).status(name, release_wait_ms=5000)
    s.execute(['/interval-workload', 'original', 'original'], stdout='/output/restored-intervals.csv').execute(['/priority-workload', 'original'], stdout='/output/restored-priorities.csv')
    s.execute(['/bin/busybox', 'rmmod', 'rt_sched_state'])
    s.run(work=work/'session', out=out/'session', sdk=source, image=a.image.resolve(), libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a', binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=600, file=['interval-workload='+str(work/'interval-workload'), 'priority-workload='+str(work/'priority-workload'), 'rt_sched_private.ko='+str(a.module.resolve()), 'rt_sched_state.ko='+str(state/'rt_sched_state.ko')])
    native = out/'native'; native.mkdir(exist_ok=True)
    native_reference(work/'native', native, a.image.resolve(), work/'interval-workload', work/'priority-workload', state/'rt_sched_state.ko')
    print(json.dumps(report(out)), flush=True)


if __name__ == '__main__':
    main()
