#!/usr/bin/env python3
"""Replay a completed native link for metadata diagnostics; never run providers."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def run(args, log, cwd):
    with log.open('w') as output:
        subprocess.run(list(map(str, args)), cwd=cwd, check=True,
                       stdout=output, stderr=subprocess.STDOUT)


def saved(path):
    return shlex.split(path.read_text().splitlines()[0].split(':=', 1)[1].split(' ; ', 1)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--pahole', type=Path, default=ROOT / 'scripts/pahole-globals.sh')
    args = parser.parse_args()
    build, work, raw = args.build.resolve(), args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    obj = work / 'native.o'
    command = saved(build / '.vmlinux.o.cmd')
    command[0] = ROOT / 'scripts/lld-native-vars.sh'
    command[command.index('-o') + 1] = obj
    command[1:1] = ['--threads=2']
    (raw / 'lto-command.json').write_text(json.dumps(list(map(str, command)), indent=2) + '\n')
    run(['nice', '-n', '10', *command], raw / 'lto.log', build)
    original = (build / '.vmlinux.o.cmd').read_text().splitlines()[0]
    if ' ; ' in original:
        objtool = shlex.split(original.split(' ; ', 1)[1])
        objtool[-1] = obj
        run(objtool, raw / 'objtool.log', build)

    link = saved(build / '.vmlinux.unstripped.cmd')
    source = Path(link[0]).parent.parent
    flags = shlex.split(link[2]) + [f for f in shlex.split(link[3]) if not f.startswith('-Map=')]
    symbols = [p for p in build.glob('.tmp_vmlinux*.syms')
               if p.read_bytes() == (build / 'System.map').read_bytes()]
    if not symbols:
        raise RuntimeError('matching completed kallsyms input unavailable')
    selected = max(symbols, key=lambda p: p.stat().st_mtime_ns)
    image = work / 'native-debug-elf'
    command = [link[1], *flags, '--script=' + str(build / 'arch/x86/kernel/vmlinux.lds'),
               '-o', image, '--whole-archive', obj, '.vmlinux.export.o',
               'init/version-timestamp.o', '--no-whole-archive', '--start-group',
               '--end-group', selected.with_suffix('.kallsyms.o'), '.tmp_vmlinux1.btf.o']
    (raw / 'native-command.json').write_text(json.dumps(list(map(str, command)), indent=2) + '\n')
    run(command, raw / 'native.log', build)
    symbols = subprocess.check_output(['llvm-nm', '-n', str(image)])
    current = subprocess.check_output(['sed', '-f', str(source / 'scripts/mksysmap')], input=symbols)
    if current != (build / 'System.map').read_bytes():
        raise RuntimeError('diagnostic native symbols differ from executed image')

    hashes = {}
    for name, path in [('control', build / 'vmlinux'), ('debug', image)]:
        text = work / (name + '.text')
        copy = work / (name + '-copy')
        subprocess.run(['llvm-objcopy', '--dump-section=.text=' + str(text), str(path),
                        str(copy)], check=True)
        copy.unlink()
        hashes[name] = hashlib.sha256(text.read_bytes()).hexdigest()
        text.unlink()
    if hashes['control'] != hashes['debug']:
        raise RuntimeError('diagnostic native instructions differ')
    (raw / 'native-equivalence.json').write_text(json.dumps({
        'text_sha256': hashes, 'symbols_equal': True,
        'note': 'Metadata diagnostic only; no new native image or provider execution.'
    }, indent=2) + '\n')
    btf = work / 'native.btf'
    run([args.pahole.resolve(), '--btf_encode_detached=' + str(btf),
         '--btf_features=encode_force,var,float,enum64,decl_tag,type_tag,optimized_func,consistent_func,decl_tag_kfuncs',
         '--btf_features=attributes,layout',
         '--lang_exclude=rust', '-j2', image], raw / 'pahole.log', build)
    print(btf, flush=True)


if __name__ == '__main__':
    main()
