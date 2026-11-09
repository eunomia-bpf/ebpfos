"""Generate and load the private pread chain from the persistent Native input."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
CONFIG = json.loads((HERE/'config.json').read_text())


def command(raw, name, arguments, **kwargs):
    raw.mkdir(parents=True, exist_ok=True)
    arguments = list(map(str, arguments))
    with (raw/(name+'.log')).open('w') as stream:
        stream.write(json.dumps(arguments)+'\n')
        stream.flush()
        subprocess.run(arguments, stdout=stream, stderr=subprocess.STDOUT,
                       check=True, **kwargs)


def generate(tree, arm):
    work = tree/'inputs/usecases/specialization'
    work.mkdir(parents=True, exist_ok=True)
    raw = tree/'raw/specialization/source'/arm
    fact = CONFIG['assumption']
    options = ['--share-data', '--inline-chain='+CONFIG['root'], '--extract-chain']
    if arm == 'specialized':
        options += ['--constant-field='+':'.join(map(str, [fact['function'],
            fact['argument'], fact['byte_offset'], fact['value']]))]
    command(raw, 'generate', [tree/'compiler/version-object',
        tree/'inputs/linked-ir.preopt.bc', work/(arm+'.assumed.bc'), '', *options])
    command(raw, 'optimize', ['opt-18', '-passes=default<O2>',
        work/(arm+'.assumed.bc'), '-o', work/(arm+'.bc')])
    command(raw, 'disassemble', ['llvm-dis-18', work/(arm+'.bc'),
        '-o', work/(arm+'.ll')])


def package(tree):
    from runtime.link.source_proposal import prepare as compile_proposal
    from runtime.link.image import prepare
    from tools.aot.prepare import prepare as prepare_export
    work = tree/'inputs/usecases/specialization'
    for arm in ('generic', 'specialized'):
        out = work/arm
        entries = compile_proposal(tree, None, [CONFIG['root']], out,
            bitcode=work/(arm+'.bc'), direct_call_closure=True)
        prepare(entries, out/'package')
        (out/'package/entries.json').write_text(json.dumps(entries, indent=2)+'\n')
        prepare_export(out/'package', out/'package/export')
        print(arm, 'compiled entries:', len(entries), flush=True)


def admit(tree):
    work = tree/'inputs/usecases/specialization'
    for arm in ('generic', 'specialized'):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--arm', choices=('generic', 'specialized'))
    parser.add_argument('phase', choices=('generate', 'package', 'admit', 'control'))
    args = parser.parse_args()
    tree = args.tree.resolve()
    if args.phase == 'generate':
        generate(tree, args.arm)
    else:
        {'package': package, 'admit': admit, 'control': control}[args.phase](tree)


if __name__ == '__main__':
    main()
