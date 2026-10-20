#!/usr/bin/env python3
"""Repeat the successful batches with the retained inputs in reproduction.json.gz."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from runtime.batch import build_runtime


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(gzip.decompress(args.config.read_bytes()))
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    source = Path(__file__).resolve().parent

    def run(label, argv):
        argv = list(map(str, argv))
        process = subprocess.run(argv, capture_output=True)
        record = dict(argv=argv, rc=process.returncode,
                      stdout=process.stdout.decode(errors='replace'),
                      stderr=process.stderr.decode(errors='replace'))
        (out / (label + '-command.json.gz')).write_bytes(gzip.compress(json.dumps(record).encode()))
        if process.returncode:
            print(record['stderr'], file=sys.stderr)
        process.check_returncode()

    for label in ('complete-entry', 'credential-regression'):
        argv = list(config[label])
        for flag, value in (('--work', work / label), ('--out', out / label),
                            ('--koperation-pass', config['bindings'])):
            argv[argv.index(flag) + 1] = str(value)
        run(label, argv)
    prepared = json.loads((work / 'complete-entry/functions.json').read_text())
    credentials = json.loads((work / 'credential-regression/functions.json').read_text())
    catalog = [v for v in credentials if v['function'] in ('__x64_sys_getuid', '__x64_sys_geteuid')]
    catalog += [v for v in prepared if v['function'] == 'int_pow']
    assert len(catalog) == 3 and all(v['status'] == 'emitted' for v in catalog)
    (work / 'catalog.json').write_text(json.dumps(catalog))

    sdk = Path(config['sdk'])
    run('probe-compile', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g',
        '-fshort-wchar', '-I', sdk / 'include/uapi', '-I', sdk / 'tools/include',
        '-I', sdk / 'tools/lib', '-I', '/usr/include/x86_64-linux-gnu', '-emit-llvm',
        '-c', source / 'math_probe.bpf.c', '-o', work / 'probe.bc'])
    math = next(v for v in prepared if v['function'] == 'int_pow')
    run('extract-math', ['llvm-extract-18', '--func=int_pow', '--recursive',
        work / f'complete-entry/{math["id"]}/component/component-final.bc',
        '-o', work / 'component-math.bc'])
    run('join-probe', [config['compiled_imports'], '--source-closure', work / 'probe.bc',
        work / 'probe-linked.bc', work / 'component-math.bc'])
    run('probe-codegen', ['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj',
        work / 'probe-linked.bc', '-o', work / 'math-probe.o'])
    run('native-extract', ['llvm-extract-18', '--func=int_pow', '--recursive',
        config['native_math'], '-o', work / 'native-math.bc'])
    run('native-object', ['clang-18', '-O2', '-c', work / 'native-math.bc',
        '-o', work / 'native-math.o'])
    run('math-driver', ['clang-18', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-static',
        '-I', 'kernel/tools/lib', '-I', 'kernel/tools/include', source / 'math_driver.c',
        work / 'native-math.o', config['libbpf'], '-lelf', '-lz', '-lzstd',
        '-o', work / 'math-test'])
    controller, manager = build_runtime([catalog], Path(config['runtime_inputs']),
                                       work / 'runtime', out / 'runtime')
    names = [v['function'] for v in catalog]
    commands = [dict(op='link', functions=names[:2], require_all=True),
        dict(op='exec', argv=['/credential-workload'], stdout='/output/credential.txt',
             native_stdout='credential.txt'),
        dict(op='link', functions=['int_pow'], require_all=True),
        dict(op='exec', argv=['/math-test', 'bpf'], stdout='/output/math-first.csv',
             native_stdout='math.csv'),
        dict(op='unlink', functions=names, require_all=True), dict(op='rollback'),
        dict(op='exec', argv=['/math-test', 'bpf'], stdout='/output/math-restored.csv',
             native_stdout='math.csv'), dict(op='unlink', functions=names, require_all=True)]
    (work / 'commands.jsonl').write_text(''.join(json.dumps(v) + '\n' for v in commands))
    samples = [dict(function=v['function'], slot=i, result_bits=v['site']['result_bits'],
                    scalar_differential=False) for i, v in enumerate(catalog)]
    (work / 'samples.json').write_text(json.dumps(samples))
    plan = dict(image=config['image'], controller='controller', manager='manager.o',
        files={'controller': str(controller), 'manager.o': str(manager),
               'math-test': str(work / 'math-test'), 'math-probe.o': str(work / 'math-probe.o'),
               'credential-workload': config['credential_workload'],
               'sample-plan.json': str(work / 'samples.json'),
               'sample-observer.o': config['observer']},
        sessions=[dict(catalog=str(work / 'catalog.json'), commands=str(work / 'commands.jsonl'),
                       environment='RT_LINK_COUNT_PLAN=/sample-plan.json RT_LINK_COUNT_OBJECT=/sample-observer.o')],
        native='/credential-workload > /output/credential.txt && /math-test native > /output/math.csv',
        compare=[dict(native='credential.txt', compiled='credential.txt'),
                 dict(native='math.csv', compiled='math-first.csv'),
                 dict(native='math.csv', compiled='math-restored.csv')])
    (work / 'plan.json').write_text(json.dumps(plan, indent=2))
    run('run', ['python3', 'tools/rt.py', 'run', '--plan', work / 'plan.json',
               '--work', work / 'guest', '--out', out / 'guest', '--guest-jobs', '1'])


if __name__ == '__main__':
    main()
