"""Compare unchanged scheduler entries calling original private functions."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

ACTORS = ['global', 'deadline', 'restored']


def native_reference(work, out, image, client, memory_mib=2048):
    guest(work, out, image, {'priority-workload': client},
          '/priority-workload original > /output/priorities.csv 2> /output/priorities.log\necho $? > /output/priorities.rc\n',
          'native', memory_mib=memory_mib, timeout_seconds=120)


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    native = list(csv.DictReader(io.StringIO(read(raw/'native/native/priorities.csv'))))
    if read(raw/'native/native/priorities.rc').strip() != '0' or len(native) != 3:
        raise ValueError('native priority workload failed')
    rows = []
    for actor in ACTORS:
        values = list(csv.DictReader(io.StringIO(read(raw/'session/object-link'/(actor+'.csv')))))
        if len(values) != 3:
            raise ValueError('incomplete priority actor: '+actor)
        for row, original in zip(values, native):
            expected = dict(calls='64', errors='0', deadline_matches='64', accounting_valid='64', order='1', tables_unchanged='1')
            if any(row[key] != value for key, value in expected.items()):
                raise ValueError('priority result or class identity differs: '+actor)
            if bool(int(row['target'])) != (actor == 'deadline'):
                raise ValueError('priority method jump differs: '+actor)
            if row['deadline'] != row['returned_deadline']:
                raise ValueError('priority differs from live deadline: '+actor)
            # Absolute deadlines belong to each boot's clock and task. Compare
            # the source-state relation and configured inputs across boots.
            if any(row[key] != original[key] for key in original
                   if key not in ['target', 'deadline', 'returned_deadline']):
                raise ValueError('native priority relation differs: '+actor)
            rows.append(dict(actor=actor, **row))
    events = [json.loads(line) for line in read(raw/'session/object-link/object-session.jsonl').splitlines()]
    refused = [e for e in events if e['op'] == 'prepare_global' and e['errno']]
    if [(e['name'], e['errno']) for e in refused] != [('wrong', -95), ('abi', -91)] or any(e['kernel_publications'] for e in refused):
        raise ValueError('priority refusal controls differ')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 0] or [e['controller_journal_open'] for e in statuses] != [True, False]:
        raise ValueError('scheduler journal lifetime differs')
    out = raw/'extract'; out.mkdir(exist_ok=True)
    for name, data in [('priorities', rows), ('native', native), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], reason=e.get('reason', ''), code_units_alive=e.get('code_units_alive', ''), controller_journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (out/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=data[0], lineterminator='\n'); writer.writeheader(); writer.writerows(data)
    return dict(operations=len(events), observations=len(rows), explicit_method_calls=sum(int(r['calls']) for r in rows), native_observations=len(native), executed_native_bodies=1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf', 'effects-reader', 'module', 'units', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--memory-mib', type=int, default=2048)
    p.add_argument('--timeout-seconds', type=int, default=600)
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
    run('workload-build', ['clang-18', '-O2', '-static', ROOT/'tests/scheduler-views/priority.c', '-o', work/'priority-workload'])
    units = json.loads(a.units.read_text())['translation_units']
    if len(units) != 1:
        raise ValueError('diagnostic expects one complete configured source unit')
    _, compiled = compile_units(build=build, recipe=Path(units[0]['recipe']), units=[('unit', Path(units[0]['source']).read_text())], work=work, out=out, run=run)
    root = 'get_prio_dl'
    versions = json.loads((a.module.parent/'versions.json').read_text())['versions']
    targets = {entry['source']: entry['target'] for entry in versions[0]['entries']}

    def binding(replacement=None):
        return [dict(function=root, replacement=replacement or targets[root], source=str(compiled[0]), source_function=root)]

    s = Session().baseline(root, compiled[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko']).execute(['/priority-workload', 'original'], stdout='/output/global.csv')
    s.link('wrong', binding(), backend='native', module='rt_sched_private', shared_object='rt_sched_class', expect_errno=-95)
    s.link('abi', binding(targets['task_woken_dl']), backend='native', module='rt_sched_private', shared_object='dl_sched_class', expect_errno=-91)
    s.link('deadline', binding(), backend='native', module='rt_sched_private', shared_object='dl_sched_class').status('deadline').select('deadline')
    s.execute(['/priority-workload', targets[root]], stdout='/output/deadline.csv').execute(['/priority-workload', 'pinned']).unlink('deadline')
    s.execute(['/priority-workload', 'unload']).status('deadline', release_wait_ms=5000).execute(['/priority-workload', 'original'], stdout='/output/restored.csv')
    s.run(work=work/'session', out=out/'session', sdk=source, image=a.image.resolve(), libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a', binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=a.memory_mib, timeout_seconds=a.timeout_seconds, file=['priority-workload='+str(work/'priority-workload'), 'rt_sched_private.ko='+str(a.module.resolve())])
    native = out/'native'; native.mkdir(exist_ok=True)
    native_reference(work/'native', native, a.image.resolve(), work/'priority-workload', a.memory_mib)
    print(json.dumps(report(out)), flush=True)


if __name__ == '__main__':
    main()
