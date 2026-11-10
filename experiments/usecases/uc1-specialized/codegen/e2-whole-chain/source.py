"""Generate and load the private pread chain from the persistent Native input."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
# One code path serves every scope. Defaults reproduce the pread scope
# exactly, so existing targets keep their inputs and their bytes.
CONFIG = {}
SCOPE = 'specialization'
ARMS = ('generic', 'specialized')


def load(config_path, scope, arms):
    """Bind the config, the tree subdirectory and the arm names."""
    global CONFIG, SCOPE, ARMS
    CONFIG = json.loads(Path(config_path).read_text())
    SCOPE, ARMS = scope, tuple(arms)


def command(raw, name, arguments, **kwargs):
    raw.mkdir(parents=True, exist_ok=True)
    arguments = list(map(str, arguments))
    with (raw/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(arguments)+'\n')
        stream.flush()
        subprocess.run(arguments, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, **kwargs)


def generate(tree, arm):
    from tools.aot.outputs import replace_if_changed
    work = tree/'inputs/usecases'/SCOPE
    work.mkdir(parents=True, exist_ok=True)
    raw = tree/'raw/specialization/source'/arm
    # An arm is specialized exactly when its config records an assumption to
    # substitute; a scope that freezes nothing generates one plain chain.
    fact = CONFIG.get('assumption')
    options = ['--share-data', '--inline-chain='+CONFIG['root'], '--extract-chain']
    if arm == 'specialized' and fact:
        options += ['--constant-field='+':'.join(map(str, [fact['function'],
            fact['argument'], fact['byte_offset'], fact['value']]))]
    command(raw, 'generate', [tree/'compiler/version-object',
        tree/'inputs/linked-ir.preopt.bc', work/(arm+'.assumed.next.bc'), '', *options])
    replace_if_changed(work/(arm+'.assumed.next.bc'), work/(arm+'.assumed.bc'))
    command(raw, 'optimize', ['opt-18', '-passes=default<O2>',
        work/(arm+'.assumed.bc'), '-o', work/(arm+'.next.bc')])
    replace_if_changed(work/(arm+'.next.bc'), work/(arm+'.bc'))
    command(raw, 'disassemble', ['llvm-dis-18', work/(arm+'.bc'),
        '-o', work/(arm+'.ll')])


def package(tree, arm=None):
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare
    from tools.aot.prepare import prepare as prepare_export
    work = tree/'inputs/usecases'/SCOPE
    for arm in (ARMS if arm is None else (arm,)):
        out = work/arm
        entries = compile_proposal(tree, None, [CONFIG['root']], out,
            bitcode=work/(arm+'.bc'), direct_call_closure=True)
        prepare(entries, out/'package')
        (out/'package/entries.json').write_text(json.dumps(entries, indent=2)+'\n')
        prepare_export(out/'package', out/'package/export')
        print(arm, 'compiled entries:', len(entries), flush=True)


def admit(tree):
    work = tree/'inputs/usecases'/SCOPE
    for arm in ARMS:
        package = work/arm/'package/export'
        raw = tree/'raw/specialization/admission'/arm
        command(raw, 'export', [sys.executable, '-u', '-m', 'tools.aot.export',
            '--files', package/'files.json', '--constant-pools', package/'pools.json',
            '--driver', tree/'inputs/exporter/image_export',
            '--kernel-image', tree/'inputs/native.bzImage', '--run', raw/'guest',
            '--output', work/arm/'admission', '--native', tree/'inputs/native.o',
            '--objtool', tree/'build/tools/objtool/objtool',
            '--config', tree/'kernel.config', '--source-config', tree/'kernel.config'])
        print(arm, 'admission completed', flush=True)


def control(tree):
    work = tree/'inputs/usecases/specialization/control'
    raw = tree/'raw/specialization/control'
    work.mkdir(parents=True, exist_ok=True)
    command(raw, 'original-build', ['clang-18', HERE/'chain.ll', '-o', work/'original'])
    command(raw, 'generate', [tree/'compiler/version-object', HERE/'chain.ll',
        work/'chain.bc', '', '--share-data', '--extract-chain', '--inline-chain=main',
        '--constant-field=root:0:8:selected_ops',
        '--constant-field=volatile_root:0:8:selected_ops'])
    command(raw, 'optimize', ['opt-18', '-passes=default<O2>', work/'chain.bc',
        '-o', work/'optimized.bc'])
    command(raw, 'changed-build', ['clang-18', work/'optimized.bc', '-o', work/'changed'])
    command(raw, 'original-run', [work/'original'])
    command(raw, 'changed-run', [work/'changed'])
    command(raw, 'disassemble', ['llvm-dis-18', work/'optimized.bc',
        '-o', work/'optimized.ll'])
    print('Existing selected/peer/volatile fixture completed', flush=True)




def preflight(tree):
    from tools.kvm_guest import guest
    command(tree/'raw/specialization/preflight', 'assets', ['make', '-f',
        ROOT/'runtime/measure/Makefile', 'T='+str(tree), 'all'])
    work = tree/'inputs/usecases'/SCOPE
    cohort = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    for arm in ARMS:
        raw = tree/'raw/specialization/preflight'/cohort/arm
        files = {'low-level': tree/'inputs/workloads/low-level',
                 'image-link': tree/'toolchain/llvm-bpf/bin/image-link'}
        for path in (work/arm/'package').iterdir():
            if path.is_file():
                files['candidate/'+path.name] = path.resolve()
        launch = chr(10).join([
            'exec 2>/output/controller.stderr', 'set -e',
            '/bin/busybox ln -s busybox /bin/sh',
            '/bin/busybox mkdir -p /tmp /sys/fs/cgroup',
            '/bin/busybox mount -t tmpfs none /tmp',
            '/bin/busybox mount -t cgroup2 none /sys/fs/cgroup',
            '/bin/busybox mkdir /sys/fs/cgroup/selected',
            '/low-level file-read > /output/before.csv', 'set +e',
            '/image-link --result /output/publication.json --cgroup /sys/fs/cgroup/selected /candidate/image.tsv -- /low-level file-read > /output/selected.stdout',
            'rc=$?', 'echo "$rc" > /output/selected.rc',
            '/low-level file-read > /output/after.csv',
            '/bin/busybox dmesg > /output/dmesg', 'exit "$rc"', ''])
        command(raw, 'memory', ['free', '-g'])
        guest(tree/'raw/specialization/staging'/arm, raw, tree/'inputs/native.bzImage',
              files, launch, 'guest', kernel_args='pti=off', retire_staging=True)
        rc = int(gzip.decompress((raw/'guest/selected.rc.gz').read_bytes()))
        subprocess.CompletedProcess(['image-link', arm], rc).check_returncode()
        print(arm, 'live preflight completed', flush=True)


def report(tree):
    rows = []
    work = tree/'inputs/usecases'/SCOPE
    for arm in ARMS:
        raw = tree/'raw/specialization/admission'/arm/'guest/run/objects'
        def read(name):
            return list(csv.DictReader(io.StringIO(gzip.decompress(
                (raw/name).read_bytes()).decode())))
        load = read('loads.csv.gz')[0]
        root = next(row for row in read('objects.csv.gz') if row['index'] == '0')
        manifest = json.loads((work/arm/'admission/manifest.json').read_text())
        admitted = next(row for row in manifest if row['function'] == CONFIG['root'])
        entry = json.loads((work/arm/'package/entries.json').read_text())[0]
        origins = entry['scope_records'][CONFIG['root']]['source_origins'][CONFIG['root']]
        inlined = {row['name'] for row in origins['inlined']}
        rows.append(dict(arm=arm, root=CONFIG['root'], tier=admitted['tier'],
            load_error=load['load_error'], verified_error=load['verified_error'],
            normal_diagnostic=admitted.get('verifier_rejection', {}).get('cause', ''),
            private_bodies=load['bodies'], root_jit_bytes=root['bytes'],
            vfs_read_inlined=int('vfs_read' in inlined),
            shmem_read_inlined=int('shmem_file_read_iter' in inlined)))
    with (HERE/'admission.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator=chr(10))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(rows), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--arm')
    parser.add_argument('--config', type=Path, default=HERE/'config.json')
    parser.add_argument('--scope', default='specialization')
    parser.add_argument('--arms', default='generic,specialized')
    parser.add_argument('phase', choices=('generate', 'package', 'admit', 'control', 'report', 'preflight'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    load(args.config, args.scope, args.arms.split(','))
    if args.phase == 'generate':
        generate(tree, args.arm)
    elif args.phase == 'package':
        package(tree, args.arm)
    else:
        {'package': package, 'admit': admit, 'control': control, 'report': report, 'preflight': preflight}[args.phase](tree)


if __name__ == '__main__':
    main()
