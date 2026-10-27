"""Compare source versions that retain the original public symlink operations."""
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
    reference = table(native / 'symlinks.csv')
    expected = [dict(cpu=str(cpu), created='64', read='64', removed='64',
                     target_bytes='694', mode_0777='64', nlink_one='64') for cpu in range(4)]
    if read(native / 'symlinks.rc').strip() != '0' or reference != expected:
        raise ValueError('native symlink workload failed')
    observations, traces = [], []
    for actor, active in [('original', None), ('first', 0), ('restored-first', None),
                          ('second', 1), ('restored-second', None)]:
        rows = table(output / (actor + '.csv'))
        if rows != reference:
            raise ValueError('native symlinks differ: ' + actor)
        observations.extend(dict(actor=actor, **r) for r in rows)
        hits = table(output / (actor + '-trace.csv'))
        if [(int(r['method']), int(r['cpu'])) for r in hits] != [(m, c) for m in range(2) for c in range(4)]:
            raise ValueError('incomplete generation probes')
        for hit in hits:
            if not int(hit['address']) or int(hit['calls']) != (64 if int(hit['method']) == active else 0):
                raise ValueError('generation execution differs: ' + actor)
            traces.append(dict(actor=actor, **hit))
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
    for name, rows in [('symlinks', observations), ('traces', traces), ('native', reference),
                       ('sessions', [dict(step=e['step'], op=e['op'], name=e.get('name', ''),
                                          errno=e['errno'], code_units_alive=e.get('code_units_alive', ''),
                                          journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract / (name + '.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return dict(operations=len(events), native_comparisons=len(observations),
                symlinks_created=1280, symlinks_read=1280, symlinks_removed=1280,
                replacement_probe_hits=sum(int(r['calls']) for r in traces),
                native_symlinks=256, cpus=4)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--interface', choices=['library', 'command'], default='library')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)

    def run(label, command, cwd=None):
        command = list(map(str, command))
        q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        if q.returncode:
            raise RuntimeError(label + ': ' + q.stderr.decode(errors='replace')[-2500:])
        return q.stdout

    fixture = ROOT / 'tests/inode-views/symlink.c'
    trace = ROOT / 'tests/scheduler-views'
    for path in [Path(__file__), fixture, trace / 'trace.c', trace / 'trace.h']:
        (out / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
    client = work / 'symlink-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', fixture, '-o', client])
    observer = work / 'observer'
    observer.mkdir(exist_ok=True)
    for name in ['trace.c', 'trace.h']:
        shutil.copyfile(trace / name, observer / name)
    (observer / 'Makefile').write_text('obj-m := rt_symlink_trace.o\nrt_symlink_trace-y := trace.o\n')
    run('observer-build', ['make', '-s', '-C', a.source, 'O=' + str(a.build.resolve()),
                           'M=' + str(observer), 'LLVM=-18', 'modules'])
    versions = json.loads((a.module.parent / 'versions.json').read_text())['versions']
    root = 'bpf_symlink'
    if len(versions) != 2 or any(v['entries'][0]['source'] != root for v in versions):
        raise ValueError('expected two symlink generations')
    targets = [v['entries'][0]['target'] for v in versions]
    unit = versions[0]['translation_units'][0]
    _, effects = compile_units(build=a.build.resolve(), recipe=Path(unit['recipe']),
                               units=[('unchanged', Path(unit['source_file']).read_text())],
                               work=work, out=out, run=run)
    s = Session().baseline(root, effects[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_symlink_versions.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_symlink_trace.ko', 'methods=' + ','.join(targets), 'all_tasks=1'])

    def binding(index):
        return [dict(function=root, replacement=targets[index], source=str(effects[0]), source_function=root)]

    def observe(actor):
        s.execute(['/symlink-workload', 'trace'], stdout='/output/' + actor + '.csv')
        s.execute(['/bin/busybox', 'mv', '/output/trace.csv', '/output/' + actor + '-trace.csv'])

    observe('original')
    s.link('wrong', binding(0), backend='native', module='rt_symlink_versions', shared_object='pidfs_inode_operations', expect_errno=-95)
    for index, name in enumerate(['first', 'second']):
        s.link(name, binding(index), backend='native', module='rt_symlink_versions', shared_object='bpf_dir_iops')
        s.status(name).select(name)
        observe(name)
        s.execute(['/symlink-workload', 'pinned']).unlink(name, retirement_wait_ms=10000)
        observe('restored-' + name)
        s.status(name)
    s.execute(['/bin/busybox', 'rmmod', 'rt_symlink_trace']).execute(['/symlink-workload', 'unload'])
    for name in ['first', 'second']:
        s.status(name, release_wait_ms=5000)
    configuration = dict(sdk=a.source.resolve(), libbpf=a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a',
                         image=a.image.resolve(), binding_ir=a.binding_ir.resolve(),
                         binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(),
                         effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison',
                         memory_mib=4096, timeout_seconds=1800,
                         file=['symlink-workload=' + str(client), 'rt_symlink_versions.ko=' + str(a.module.resolve()),
                               'rt_symlink_trace.ko=' + str(observer / 'rt_symlink_trace.ko')])
    if a.interface == 'library':
        s.run(work=work / 'session', out=out / 'session', **configuration)
    else:
        command = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', s.write(work / 'plan.json'),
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
    guest(work / 'native', native, a.image.resolve(), {'symlink-workload': client},
          '/symlink-workload native > /output/symlinks.csv 2> /output/symlinks.log\necho $? > /output/symlinks.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
