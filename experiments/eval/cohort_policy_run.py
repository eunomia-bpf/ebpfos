#!/usr/bin/env python3
"""Run the existing full-C memory proposal inside RT's already linked cohort."""
import argparse
import csv
import gzip
import io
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
    for name in ['handoff', 'compiler-handoff', 'foundation-run', 'source-run',
                 'old-image', 'image', 'sdk', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--resume', action='store_true')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    inputs, source, tools = work / 'inputs', work / 'source', work / 'tools'
    for folder in [inputs, source, tools, out]:
        folder.mkdir(parents=True, exist_ok=True)
    if a.resume:
        packed(out / 'resume-argv.json.gz', json.dumps(sys.argv).encode())
        run_guests(a, inputs, work, out)
        return
    rows = json.loads(gzip.decompress((a.handoff / 'current-functions.json.gz').read_bytes()))
    packed(out / 'host-manifest.json.gz', json.dumps(rows, indent=2).encode())
    with zipfile.ZipFile(a.handoff / 'inputs.zip') as z:
        for name in ['experiments/rt-live/ondemand_switch.cpp',
                     'experiments/rt-live/function_entries.h',
                     'experiments/rt-live/function_entries.bpf.c',
                     'experiments/rt-live/workload.sh', 'tools/componentizer/idioms/field_authority.h']:
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(z.read('source/' + name))
        functions = []
        for index, row in enumerate(rows):
            item = dict(row)
            for key, filename in [('object', 'component.o'), ('fields', 'fields.tsv')]:
                name = 'artifact-' + str(index) + '-' + filename
                (inputs / name).write_bytes(z.read('canonical-triples/' + row['function'] + '/' + filename))
                item[key] = '/' + name
            functions.append(item)
    with zipfile.ZipFile(a.handoff / 'controller-build-inputs.zip') as z:
        for name in ['field_authority.o', 'field_authority_load.o', 'libbpf.a']:
            member = next(n for n in z.namelist() if n.endswith('/' + name))
            (inputs / name).write_bytes(z.read(member))
    with zipfile.ZipFile(a.compiler_handoff / 'inputs.zip') as z:
        for name in ['image-link-allocated', 'field-relocate-allocated', 'entry-abi', 'entry-points-emitted']:
            dest = tools / name
            dest.write_bytes(z.read('tools/' + name))
            dest.chmod(0o755)
    with tarfile.open(a.foundation_run / 'executed-tools.tar.gz', 'r|gz') as t:
        for m in t:
            if not m.isfile():
                continue
            if m.name.startswith('inputs/') and Path(m.name).name in [
                    'scheduler-load', 'ld-linux-x86-64.so.2', 'libc.so.6', 'libsodium.so.23']:
                (inputs / Path(m.name).name).write_bytes(t.extractfile(m).read())
            elif m.name.startswith('include/'):
                dest = work / m.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(t.extractfile(m).read())

    def run(label, argv, allowed=(0,)):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True)
        packed(out / (label + '.log.gz'), json.dumps(dict(argv=argv, rc=r.returncode)).encode()
               + b'\n' + r.stdout + r.stderr)
        if r.returncode not in allowed:
            raise RuntimeError(label + ': ' + str(r.returncode))
        return r.stdout

    def report_table(name, records):
        data = io.StringIO()
        writer = csv.DictWriter(data, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
        packed(out / (name + '.csv.gz'), data.getvalue().encode())

    prepared, relocation = {}, []
    image = a.image.resolve().with_name('vmlinux')
    for version in ['original', 'revised', 'faulty']:
        old = a.source_run / 'artifacts' / version
        folder = work / 'bodies' / version
        folder.mkdir(parents=True)
        link = json.loads(run(version + '-image-link', [tools / 'image-link-allocated',
                           old / 'component-final.bc', a.old_image.resolve(), image,
                           folder / 'component-final.bc']))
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
        relocation.append(dict(version=version, changed_descriptors=link['changed_descriptors'],
            changed_geps=link['changed_geps'], materialized_instructions=link['materialized_instructions'],
            emitted_object_equal_previous=int((old / 'component.o').read_bytes() == (folder / 'component.o').read_bytes()),
            field_table_equal_previous=int((old / 'fields.tsv').read_bytes() == (folder / 'fields.tsv').read_bytes()),
            native_btf_id=site['native_btf_id'], trace_address=site['trace_address']))
        original_source = a.source_run / 'source-inputs' / version / 'vma.c.gz'
        if original_source.exists():
            dest = out / 'source-inputs' / version / 'vma.c.gz'
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(original_source.read_bytes())
        for name in ['component-final.bc', 'component.o', 'fields.tsv', 'types.csv', 'abi.json']:
            packed(out / 'artifacts' / version / (name + '.gz'), (folder / name).read_bytes())
        for suffix, filename in [('o', 'component.o'), ('tsv', 'fields.tsv')]:
            (inputs / ('body-' + version + '.' + suffix)).write_bytes((folder / filename).read_bytes())
        prepared[version] = dict(object='/body-' + version + '.o', fields='/body-' + version + '.tsv', site=site)
    memory = next(r for r in functions if r['function'] == 'is_mergeable_anon_vma')
    comparisons = []
    for label, first, second in [('original-first', 'original', 'revised'),
                                  ('revised-first', 'revised', 'original'),
                                  ('identical', 'original', 'original')]:
        changed = [dict(r) for r in functions]
        row = next(r for r in changed if r['function'] == memory['function'])
        row.update(prepared[first], next_object=prepared[second]['object'], next_fields=prepared[second]['fields'])
        (inputs / ('functions-' + label + '.json')).write_text(json.dumps(changed, indent=2))
        for entry in changed:
            def content(key):
                return (inputs / entry[key].removeprefix('/')).read_bytes()
            comparisons.append(dict(plan=label, function=entry['function'], module=entry['module'],
                changed_function=int(entry['function'] == memory['function']),
                identical_object_bytes=int(content('object') == content('next_object' if 'next_object' in entry else 'object')),
                identical_field_table_bytes=int(content('fields') == content('next_fields' if 'next_fields' in entry else 'fields'))))
    report_table('version-inputs', comparisons)
    report_table('relocation', relocation)
    (inputs / 'faulty.json').write_text(json.dumps(dict(memory, **prepared['faulty'])))
    (inputs / 'workload').write_bytes((source / 'experiments/rt-live/workload.sh').read_bytes())
    own = ['cohort_policy_control.cpp', 'bench.c', 'invalid.bpf.c', 'coverage/exec_hits.bpf.c',
           'usefulness/sodium_exec.c', 'usefulness/sodium_pool.c']
    own += [str(p.relative_to(ROOT / 'archive/experiments/eval'))
            for p in sorted((ROOT / 'archive/experiments/eval').rglob('*.h'))]
    for name in own:
        dest = source / 'archive/experiments/eval' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / 'archive/experiments/eval' / name).read_bytes())
    (source / 'experiments/rt-live/function_entries_observe.h').write_bytes(
        (ROOT / 'experiments/rt-live/function_entries_observe.h').read_bytes())
    sdk = a.sdk.resolve()
    includes = ['-I' + str(sdk / d) for d in ['include/uapi', 'tools/include', 'tools/lib']]
    defines = ['-DRT_ENTRY_CAPACITY=' + str(len(rows)), '-DRT_INDEPENDENT_OBJECTS']
    llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags',
                                               '--system-libs', '--libs', 'support'], text=True))
    builds = [('controller', ['clang++-18', '-static', '-O2', '-std=c++17', *defines, *includes,
                              '-I/usr/lib/llvm-18/include', source / 'experiments/eval/cohort_policy_control.cpp',
                              inputs / 'field_authority.o', inputs / 'field_authority_load.o',
                              inputs / 'libbpf.a', *llvm, '-lelf', '-lz', '-lzstd']),
              ('bench', ['gcc', '-static', '-O2', '-Wall', '-Wextra', source / 'experiments/eval/bench.c']),
              ('exec-bench', ['gcc', '-O2', '-Wall', '-Wextra', '-I' + str(work / 'include'),
                              source / 'experiments/eval/usefulness/sodium_exec.c',
                              inputs / 'libsodium.so.23', '-Wl,-rpath,/'])]
    for name, path in [('manager.o', 'experiments/rt-live/function_entries.bpf.c'),
                       ('hits.o', 'experiments/eval/coverage/exec_hits.bpf.c'),
                       ('invalid.o', 'experiments/eval/invalid.bpf.c')]:
        builds.append((name, ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *defines,
                              *includes, '-I/usr/include/x86_64-linux-gnu', '-c', source / path]))
    dependencies = set()
    for name, argv in builds:
        run(name + '-build', [*argv, '-MD', '-MF', work / (name + '.d'), '-o', inputs / name])
        dependencies.update(Path(x).resolve() for x in shlex.split(
            (work / (name + '.d')).read_text().replace('\\\n', ' ').split(':', 1)[1]))
    with tarfile.open(out / 'built-source.tar.gz', 'w:gz') as t:
        for path in sorted(dependencies | {Path(__file__).resolve(),
                                            ROOT / 'experiments/rt-live/component_run.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c'}):
            t.add(path, arcname=str(path).lstrip('/'), recursive=False)
    (inputs / 'extra-bench').write_text('#!/bin/busybox sh\nexec /ld-linux-x86-64.so.2 --library-path / /exec-bench "$@"\n')
    packed(out / 'compiler-versions.txt.gz', subprocess.check_output(['clang++-18', '--version'])
           + subprocess.check_output(['gcc', '--version']) + subprocess.check_output(['llc-18', '--version']))
    packed(out / 'method.json.gz', json.dumps(dict(argv=sys.argv, installed_functions=len(rows),
           unchanged_other_functions=len(rows)-1, source_policy='existing complete-C EV16 proposal, EV35 prepared IR',
           relocation='existing C++ image/field tools', healthy_log_level=1,
           refusal_log_level=2, counters='only selected memory entry, named measured exec workers',
           fixed_workload_rounds=1, active_refusals=6, clients='one/four independent exec processes, locked/unlock',
           order={'repeat-00': ['native', 'identical', 'policy'],
                  'repeat-01': ['policy', 'identical', 'native']}), indent=2).encode())
    run_guests(a, inputs, work, out)


def run_guests(a, inputs, work, out):
    plans = [(Path('ordinary/repeat-00'), k + '-plain') for k in ['native', 'identical', 'policy']]
    plans += [(Path('ordinary/repeat-01'), k + '-plain') for k in ['policy', 'identical', 'native']]
    plans += [(Path('coverage'), k + '-counted') for k in ['native', 'policy']]
    for group, arm in plans:
        base = out / group / arm
        if (base / 'summary.json.gz').exists():
            s = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
            if int(gzip.decompress((base / 'controller.rc.gz').read_bytes())) or s['errors']:
                raise RuntimeError('Retain failed guest: ' + str(base))
            print(json.dumps(dict(reused=True, group=str(group), arm=arm, **s)), flush=True)
            continue
        kind, mode = arm.split('-')
        files = {p.name: p for p in inputs.iterdir() if p.is_file()
                 and p.name not in ['field_authority.o', 'field_authority_load.o', 'libbpf.a']}
        files['functions.json'] = inputs / ('functions-identical.json' if kind == 'identical' else
               'functions-revised-first.json' if str(group).endswith('repeat-01') else 'functions-original-first.json')
        launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                  'RT_CPU_HOTPLUG=1 EV_PROGRESS=1 EV_ONE_WORKLOAD_ROUND=1 EV_LIVE_REFUSAL=1 '
                  'EV_RECOVERY_EXTRA=1 EV_OBSERVE_FUNCTION=is_mergeable_anon_vma '
                  '/bin/busybox taskset -c 0 /controller /functions.json /manager.o /hits.o '
                  + ('native' if kind == 'native' else 'compiled') + ' ' + mode
                  + ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
        packed(out / group / (arm + '-launch.sh.gz'), launch.encode())
        guest(work / 'runs' / group / arm, out / group, a.image.resolve(), files, launch, arm)
        rc = int(gzip.decompress((base / 'controller.rc.gz').read_bytes()))
        if rc:
            raise RuntimeError('Controller rc=' + str(rc) + '; retain ' + str(base))
        s = json.loads(gzip.decompress((base / 'summary.json.gz').read_bytes()))
        print(json.dumps(dict(group=str(group), arm=arm, controller_rc=rc, **s)), flush=True)
        if s['errors']:
            raise RuntimeError('Retain failed guest: ' + str(base))


if __name__ == '__main__':
    main()
