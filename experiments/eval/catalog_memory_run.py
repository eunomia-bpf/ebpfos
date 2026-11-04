#!/usr/bin/env python3
"""Relocate the existing full-C memory proposal and exercise live callers.

Only existing C++ relocation tools transform the prepared IR. No policy is
generated here; both input bodies came from the complete Linux C source.
"""
import argparse
import gzip
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'archive/experiments/rt-live'))
from component_run import guest, packed


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['foundation-run', 'runtime-handoff', 'source-run', 'old-image',
                 'image', 'sdk', 'libbpf', 'work', 'out', 'fault-run']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--resume', action='store_true', help='reuse prepared inputs and completed passing guests')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source, tools = work / 'inputs', work / 'source', work / 'tools'
    for d in [inputs, source, tools, out]:
        d.mkdir(parents=True, exist_ok=True)

    def run(label, argv, allowed=(0,)):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True)
        packed(out / (label + '.log.gz'), json.dumps(dict(argv=argv, rc=r.returncode)).encode()
               + b'\n' + r.stdout + r.stderr)
        if r.returncode not in allowed:
            raise RuntimeError(label + ': ' + str(r.returncode))
        return r.stdout

    if a.resume:
        packed(out / 'resume-argv.json.gz', json.dumps(sys.argv).encode())
        run_guests(a, inputs, work, out)
        return

    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile():
                continue
            if m.name.startswith('inputs/') and '/' not in m.name[7:]:
                name = Path(m.name).name
                if (name.startswith(('artifact-', 'functions-')) or name.endswith('.json')
                        or name in ['controller', 'exec-bench', 'concurrency-bench',
                                    'extra-bench', 'pool-bench', 'manager.o', 'hits.o',
                                    'field_authority.o', 'field_authority_load.o']):
                    continue
                (inputs / name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/'):
                dest = work / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())
    with zipfile.ZipFile(a.runtime_handoff / 'inputs.zip') as z:
        for name in ['experiments/rt-live/ondemand_switch.cpp',
                     'experiments/rt-live/function_entries.h',
                     'experiments/rt-live/function_entries.bpf.c',
                     'experiments/rt-live/workload.sh',
                     'tools/componentizer/idioms/field_authority.h']:
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read('source/' + name))
        for name in ['field_authority.o', 'field_authority_load.o']:
            (inputs / name).write_bytes(z.read('tools/' + name))
        for name in ['image-link-allocated', 'field-relocate-allocated',
                     'entry-abi', 'entry-points-emitted']:
            dest = tools / name
            dest.write_bytes(z.read('tools/' + name))
            dest.chmod(0o755)

    image = a.image.resolve().with_name('vmlinux')
    prepared = {}
    for version in ['original', 'revised']:
        old = a.source_run.resolve() / 'checked' / version
        folder = work / 'bodies' / version
        folder.mkdir(parents=True)
        for name in ['component-final.bc', 'vma.c']:
            packed(out / 'source-inputs' / version / (name + '.gz'), (old / name).read_bytes())
        run(version + '-image-link', [tools / 'image-link-allocated', old / 'component-final.bc',
                                      a.old_image.resolve(), image, folder / 'component-final.bc'])
        run(version + '-fields', [tools / 'field-relocate-allocated', a.old_image.resolve(), image,
                                  old / 'fields.tsv', folder / 'fields.tsv', folder / 'types.csv',
                                  '--percpu-symbols'])
        run(version + '-emit', ['llc-18', '-march=bpf', '-mcpu=v4', '-filetype=obj',
                                folder / 'component-final.bc', '-o', folder / 'component.o'])
        (folder / 'entries').write_text('is_mergeable_anon_vma\n')
        run(version + '-abi', [tools / 'entry-abi', folder / 'component-final.bc', image,
                               folder / 'entries', folder / 'abi.json'], (0, 6))
        sites = json.loads(run(version + '-sites', [tools / 'entry-points-emitted', image,
                                                    folder / 'abi.json', folder / 'component.o']))
        site = next(r for r in sites['entries'] if r['function'] == 'is_mergeable_anon_vma')
        for name in ['component-final.bc', 'component.o', 'fields.tsv', 'types.csv', 'abi.json']:
            dest = out / 'artifacts' / version / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((folder / name).read_bytes())
        for ext, original in [('o', 'component.o'), ('tsv', 'fields.tsv')]:
            (inputs / ('body-' + version + '.' + ext)).write_bytes((folder / original).read_bytes())
        prepared[version] = dict(function='is_mergeable_anon_vma', module='mm', status='emitted',
                                 object='/body-' + version + '.o', fields='/body-' + version + '.tsv',
                                 site=site)
    for label, first, second in [('original-first', 'original', 'revised'),
                                  ('revised-first', 'revised', 'original'),
                                  ('identical', 'original', 'original')]:
        row = dict(prepared[first], next_object=prepared[second]['object'],
                   next_fields=prepared[second]['fields'])
        (inputs / ('functions-' + label + '.json')).write_text(json.dumps([row], indent=2))
    fault = a.fault_run.resolve() / 'rebased-faulty'
    folder = work / 'bodies/faulty'
    folder.mkdir(parents=True)
    packed(out / 'source-inputs/faulty/component-final.bc.gz', (fault / 'component-final.bc').read_bytes())
    run('faulty-image-link', [tools / 'image-link-allocated', fault / 'component-final.bc',
                             a.old_image.resolve(), image, folder / 'component-final.bc'])
    run('faulty-fields', [tools / 'field-relocate-allocated', a.old_image.resolve(), image,
                         fault / 'fields.tsv', folder / 'fields.tsv', folder / 'types.csv', '--percpu-symbols'])
    run('faulty-emit', ['llc-18', '-march=bpf', '-mcpu=v4', '-filetype=obj',
                        folder / 'component-final.bc', '-o', folder / 'component.o'])
    for ext, name in [('o', 'component.o'), ('tsv', 'fields.tsv')]:
        (inputs / ('faulty.' + ext)).write_bytes((folder / name).read_bytes())
    for name in ['component-final.bc', 'component.o', 'fields.tsv', 'types.csv']:
        dest = out / 'artifacts/faulty' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((folder / name).read_bytes())
    (inputs / 'faulty.json').write_text(json.dumps(dict(prepared['original'], object='/faulty.o',
                                                       fields='/faulty.tsv')))
    (inputs / 'workload').write_bytes((source / 'experiments/rt-live/workload.sh').read_bytes())
    for name in ['catalog_memory_control.cpp', 'usefulness/protected_stream.c',
                 'usefulness/protected_stream.h', 'usefulness/lifecycle.h',
                 'usefulness/sodium_pool.c', 'coverage/exec_hits.bpf.c']:
        dest = source / 'archive/experiments/eval' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    defines = ['-DRT_ENTRY_CAPACITY=1', '-DRT_INDEPENDENT_OBJECTS']
    llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags',
                                               '--system-libs', '--libs', 'support'], text=True))
    builds = [('controller', ['clang++-18', '-static', '-O2', '-std=c++17', *defines, *includes,
                              '-I/usr/lib/llvm-18/include', source / 'experiments/eval/catalog_memory_control.cpp',
                              inputs / 'field_authority.o', inputs / 'field_authority_load.o',
                              a.libbpf.resolve(), *llvm, '-lelf', '-lz', '-lzstd']),
              ('stream-worker', ['gcc', '-O2', '-Wall', '-Wextra', '-I' + str(work / 'include'),
                                  source / 'experiments/eval/usefulness/protected_stream.c',
                                  inputs / 'libsodium.so.23', '-Wl,-rpath,/'])]
    for name, path in [('manager.o', 'experiments/rt-live/function_entries.bpf.c'),
                       ('hits.o', 'experiments/eval/coverage/exec_hits.bpf.c')]:
        builds.append((name, ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *defines,
                              *includes, '-I/usr/include/x86_64-linux-gnu', '-c', source / path]))
    dependencies = set()
    for label, argv in builds:
        argv += ['-MD', '-MF', work / (label + '.d'), '-o', inputs / label]
        run(label + '-build', argv)
        dependencies.update(Path(x).resolve() for x in shlex.split(
            (work / (label + '.d')).read_text().replace('\\\n', ' ').split(':', 1)[1]))
    with tarfile.open(out / 'built-source.tar.gz', 'w:gz') as t:
        for path in sorted(dependencies | {Path(__file__).resolve(),
                                            ROOT / 'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):
            t.add(path, arcname=str(path).lstrip('/'), recursive=False)
    packed(out / 'compiler-versions.txt.gz', subprocess.check_output(['clang++-18', '--version'])
           + subprocess.check_output(['gcc', '--version']) + subprocess.check_output(['llc-18', '--version']))
    packed(out / 'method.json.gz', json.dumps(dict(argv=sys.argv, installed_functions=1,
           source_policy='unchanged full-C-source EV16 proposal', relocation='existing RT C++ tools',
           body_isa='BPFv4', manager_observer_isa='BPFv3', capacity=1, workers=4, trials=32,
           faulty_object='prior real faulty replacement generically relocated to this image; require actual scalar-memory refusal',
           controller='EV33 evaluation control; current RT source/authority; entry-byte CSV header extended'), indent=2).encode())
    run_guests(a, inputs, work, out)


def run_guests(a, inputs, work, out):
    plans = [(Path('ordinary/repeat-00'), kind + '-plain', False) for kind in ['native', 'identical', 'policy']]
    plans += [(Path('ordinary/repeat-01'), kind + '-plain', False) for kind in ['policy', 'identical', 'native']]
    plans += [(Path('coverage'), kind + '-counted', False) for kind in ['native', 'policy']]
    plans += [(Path('locked'), 'policy-counted', True)]
    for group, arm, locked in plans:
        prior = out / group / arm
        if (prior / 'summary.json.gz').exists():
            summary = json.loads(gzip.decompress((prior / 'summary.json.gz').read_bytes()))
            assert int(gzip.decompress((prior / 'controller.rc.gz').read_bytes())) == summary['errors'] == 0
            print(json.dumps(dict(reused=True, group=str(group), arm=arm, **summary)), flush=True)
            continue
        kind, obs = arm.split('-')
        files = {p.name: p for p in inputs.iterdir() if p.is_file()
                 and p.name not in ['field_authority.o', 'field_authority_load.o']}
        files['functions.json'] = inputs / ('functions-identical.json' if kind == 'identical'
               else 'functions-revised-first.json' if str(group).endswith('repeat-01') else 'functions-original-first.json')
        launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                  + ('EV_STREAM_LOCKED=1 ' if locked else '')
                  + 'RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /functions.json '
                    '/manager.o /hits.o ' + ('native' if kind == 'native' else 'compiled') + ' ' + obs
                  + ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
        packed(out / group / (arm + '-launch.sh.gz'), launch.encode())
        guest(work / 'runs' / group / arm, out / group, a.image.resolve(), files, launch, arm)
        base = out / group / arm
        rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
        summary_path = base / 'summary.json.gz'
        if rc or not summary_path.exists():
            raise RuntimeError('Controller rc=' + str(rc) + '; retain ' + str(base))
        s = json.loads(gzip.decompress(summary_path.read_bytes()))
        print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **s)), flush=True)
        if s['errors']:
            raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
