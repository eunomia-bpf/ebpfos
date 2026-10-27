"""Exercise original RT class identity through native source versions."""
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


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name + '.gz').read_bytes()).decode()

    def table(path):
        return list(csv.DictReader(io.StringIO(read(path))))

    output, native = raw / 'session/object-link', raw / 'native/native'
    reference = table(native / 'preempt.csv')
    if read(native / 'preempt.rc').strip() != '0' or len(reference) != 4:
        raise ValueError('native preemption workload failed')
    identity = table(native / 'identity.csv')
    if read(native / 'identity.rc').strip() != '0' or len(identity) != 12:
        raise ValueError('native class observations failed')
    if reference != [dict(cpu=str(cpu), rounds='64', immediate_preemptions='64', acknowledgements='64')
                     for cpu in range(4)]:
        raise ValueError('incomplete native priority exchanges')
    observations, traces, identities = [], [], []
    for actor, active in [('original', None), ('first', 0), ('restored-first', None),
                          ('second', 1), ('restored-second', None)]:
        rows = table(output / (actor + '.csv'))
        if rows != reference:
            raise ValueError('native preemption differs: ' + actor)
        observations.extend(dict(actor=actor, **r) for r in rows)
        hits = table(output / (actor + '-trace.csv'))
        if [(int(r['method']), int(r['cpu'])) for r in hits] != [(m, c) for m in range(2) for c in range(4)]:
            raise ValueError('incomplete generation probes')
        for hit in hits:
            calls = int(hit['calls'])
            if not int(hit['address']) or (calls < 64 if int(hit['method']) == active else calls != 0):
                raise ValueError('generation execution differs: ' + actor)
            traces.append(dict(actor=actor, **hit))
        rows = table(output / (actor + '-identity.csv'))
        if len(rows) != 12:
            raise ValueError('incomplete class identity observations')
        for row, original in zip(rows, identity):
            if any(row[k] != original[k] for k in row if k not in
                   ['method', 'rq', 'entity', 'exec_start', 'sum_exec_runtime']):
                raise ValueError('native class identity differs')
            if any(row[k] != v for k, v in dict(target='0', order='1', tables_unchanged='1',
                                               original_rq='1', errors='0').items()):
                raise ValueError('original class tables or runqueues changed')
            identities.append(dict(actor=actor, **row))
    for cpu in range(4):
        if len({r['rq'] for r in identities if int(r['cpu']) == cpu}) != 1:
            raise ValueError('runqueue allocation changed')
    events = [json.loads(line) for line in read(output / 'object-session.jsonl').splitlines()]
    failures = [e for e in events if e['errno']]
    if [(e.get('name'), e['errno']) for e in failures] != [('wrong', -95)] or any(e['kernel_publications'] for e in failures):
        raise ValueError('owner refusal differs')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 1, 1, 1, 0, 0]:
        raise ValueError('code retirement differs')
    if [e['controller_journal_open'] for e in statuses] != [True, False, True, False, False, False]:
        raise ValueError('journal retirement differs')
    extract = raw / 'extract'
    extract.mkdir(exist_ok=True)
    for name, rows in [('preemptions', observations), ('traces', traces), ('identity', identities),
                       ('native', reference), ('native-identity', identity),
                       ('sessions', [dict(step=e['step'], op=e['op'], name=e.get('name', ''),
                                          errno=e['errno'], code_units_alive=e.get('code_units_alive', ''),
                                          journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract / (name + '.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return dict(operations=len(events), native_comparisons=len(observations),
                priority_exchanges=sum(int(r['rounds']) for r in observations),
                immediate_preemptions=sum(int(r['immediate_preemptions']) for r in observations),
                replacement_probe_hits=sum(int(r['calls']) for r in traces),
                class_observations=len(identities), native_exchanges=256, cpus=4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    a = parser.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)

    def run(label, command, cwd=None):
        command = list(map(str, command))
        p = subprocess.run(command, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=p.returncode)).encode() + b'\n' + p.stdout + p.stderr))
        if p.returncode:
            raise RuntimeError(label + ': ' + p.stderr.decode(errors='replace')[-2500:])
        return p.stdout

    fixtures = ROOT / 'tests/scheduler-views'
    for p in [Path(__file__), fixtures / 'preempt.c', fixtures / 'fair.c', fixtures / 'trace.c', fixtures / 'trace.h']:
        (out / (p.name + '.gz')).write_bytes(gzip.compress(p.read_bytes()))
    for name in ['preempt', 'fair', 'priority']:
        run(name + '-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                             fixtures / (name + '.c'), '-o', work / (name + '-workload')])
    observer = work / 'observer'
    observer.mkdir(exist_ok=True)
    for name in ['trace.c', 'trace.h']:
        shutil.copyfile(fixtures / name, observer / name)
    (observer / 'Makefile').write_text('obj-m := rt_sched_trace.o\nrt_sched_trace-y := trace.o\n')
    run('observer-build', ['make', '-s', '-C', a.source, 'O=' + str(a.build.resolve()),
                           'M=' + str(observer), 'LLVM=-18', 'modules'])
    versions = json.loads((a.module.parent / 'versions.json').read_text())['versions']
    targets = [v['entries'][0]['target'] for v in versions]
    root = 'wakeup_preempt_rt'
    if len(targets) != 2 or any(v['entries'][0]['source'] != root for v in versions):
        raise ValueError('expected two RT wakeup generations')
    unit, = versions[0]['translation_units']
    _, effects = compile_units(build=a.build.resolve(), recipe=Path(unit['recipe']),
                               units=[('unchanged', Path(unit['source_file']).read_text())],
                               work=work, out=out, run=run)
    s = Session().baseline(root, effects[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_private.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_sched_trace.ko', 'methods=' + ','.join(targets), 'all_tasks=1'])

    def binding(index):
        return [dict(function=root, replacement=targets[index], source=str(effects[0]), source_function=root)]

    def observe(actor):
        s.execute(['/preempt-workload', 'trace'], stdout='/output/' + actor + '.csv')
        s.execute(['/bin/busybox', 'mv', '/output/trace.csv', '/output/' + actor + '-trace.csv'])
        s.execute(['/fair-workload', 'original'], stdout='/output/' + actor + '-identity.csv')

    observe('original')
    s.link('wrong', binding(0), backend='native', module='rt_sched_private', shared_object='fair_sched_class', expect_errno=-95)
    for index, name in enumerate(['first', 'second']):
        s.link(name, binding(index), backend='native', module='rt_sched_private', shared_object='rt_sched_class')
        s.status(name).select(name)
        observe(name)
        s.execute(['/priority-workload', 'pinned']).unlink(name, retirement_wait_ms=10000)
        observe('restored-' + name)
        s.status(name)
    s.execute(['/bin/busybox', 'rmmod', 'rt_sched_trace']).execute(['/priority-workload', 'unload'])
    for name in ['first', 'second']:
        s.status(name, release_wait_ms=5000)
    configuration = dict(sdk=a.source.resolve(), libbpf=a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a',
                         image=a.image.resolve(), binding_ir=a.binding_ir.resolve(),
                         binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(),
                         effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison',
                         memory_mib=4096, timeout_seconds=1800,
                         file=[*[name + '-workload=' + str(work / (name + '-workload')) for name in ['preempt', 'fair', 'priority']],
                               'rt_sched_private.ko=' + str(a.module.resolve()), 'rt_sched_trace.ko=' + str(observer / 'rt_sched_trace.ko')])
    if a.interface == 'library':
        s.run(work=work / 'session', out=out / 'session', **configuration)
    else:
        plan = s.write(work / 'plan.json')
        command = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', plan,
                   '--work', work / 'session', '--out', out / 'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value:
                    command += ['--file', item]
            elif value is True:
                command += ['--' + key.replace('_', '-')]
            else:
                command += ['--' + key.replace('_', '-'), str(value)]
        run('command', command)
    native = out / 'native'
    native.mkdir(exist_ok=True)
    guest(work / 'native', native, a.image.resolve(),
          {name + '-workload': work / (name + '-workload') for name in ['preempt', 'fair']},
          '/preempt-workload native > /output/preempt.csv 2> /output/preempt.log\necho $? > /output/preempt.rc\n'
          '/fair-workload original > /output/identity.csv 2> /output/identity.log\necho $? > /output/identity.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
