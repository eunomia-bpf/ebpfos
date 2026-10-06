#!/usr/bin/env python3
"""Refresh one private Kbuild snapshot and retain its native image and LTO IR."""
import argparse
import io
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
BUILD_LOCK = Path('/workspaces/.agent-state/locks/kernel-build.lock')


def locked(argv):
    BUILD_LOCK.parent.mkdir(parents=True, exist_ok=True)
    return ['flock', BUILD_LOCK, *argv]


def run(argv, log, cwd=None):
    with log.open('w') as output:
        subprocess.run([str(arg) for arg in argv], cwd=cwd, stdout=output,
                       stderr=subprocess.STDOUT, check=True)


def refresh_source(work, commit, raw):
    source = work / 'kernel-src'
    marker = work / 'gitlink.txt'
    previous = marker.read_text().strip() if marker.exists() else commit
    changes = subprocess.check_output([
        'git', '-C', str(ROOT / 'kernel'), 'diff', '--name-only', '-z',
        previous, commit]).split(b'\0')
    paths = [path.decode() for path in changes if path]
    (raw / 'changed-source.txt').write_text('\n'.join(paths) + '\n')
    if not source.exists():
        # Completed Kbuild trees may be retired to reclaim shared disk space.
        # Bootstrap directly from the committed kernel, without a worktree.
        source.mkdir(parents=True)
        process = subprocess.Popen(['git', '-C', str(ROOT / 'kernel'), 'archive', commit],
                                   stdout=subprocess.PIPE)
        try:
            subprocess.run(['tar', '-x', '-C', str(source)], stdin=process.stdout, check=True)
        finally:
            process.stdout.close()
        if process.wait():
            raise RuntimeError('kernel source archive failed')
        marker.write_text(commit + '\n')
        (work / 'kernel-revision.txt').write_text(commit + '\n')
        return source
    existing = set(subprocess.check_output([
        'git', '-C', str(ROOT / 'kernel'), 'ls-tree', '-r', '--name-only', '-z',
        commit]).decode().split('\0'))
    retained = [path for path in paths if path in existing]
    if retained:
        archive = subprocess.check_output([
            'git', '-C', str(ROOT / 'kernel'), 'archive', commit, '--', *retained])
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            files.extractall(source, filter='data')
    for path in set(paths) - existing:
        (source / path).unlink()
    (work / 'gitlink.txt').write_text(commit + '\n')
    (work / 'kernel-revision.txt').write_text(commit + '\n')
    return source


def saved_command(path):
    return shlex.split(path.read_text().splitlines()[0].split(':=', 1)[1].split(' ; ', 1)[0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True,
                        help='private Kbuild directory; retired sources can be rebuilt from git')
    parser.add_argument('--config', type=Path,
                        help='retained native config for a fresh build directory')
    parser.add_argument('--commit', required=True)
    parser.add_argument('--pin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--linker', default=str(ROOT / 'scripts/lld-native-vars.sh'),
                        help='native linker command; use ld.lld to exclude the metadata plugin')
    parser.add_argument('--pahole', type=Path,
                        help='use this encoder and regenerate native BTF, even on an unchanged kernel')
    parser.add_argument('--native-var-plugin', type=Path,
                        help='reuse this frozen LLVM plugin for both image and retained-IR links')
    parser.add_argument('--force-native-link', action='store_true',
                        help='regenerate native BTF after changing the pahole encoder')
    args = parser.parse_args()
    if not 1 <= args.jobs <= 4:
        parser.error('--jobs must be between 1 and 4')
    work, pin, raw = args.work.resolve(), args.pin.resolve(), args.out.resolve()
    pin.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output([
        'git', '-C', str(ROOT / 'kernel'), 'rev-parse', args.commit + '^{commit}'],
        text=True).strip()
    source = refresh_source(work, commit, raw)
    build = work / 'build'
    build.mkdir(exist_ok=True)
    if args.config and not (build / '.config').exists():
        shutil.copyfile(args.config, build / '.config')
    if args.pahole:
        os.environ['PAHOLE_BINARY'] = str(args.pahole.resolve())
        # Retained encoders include their libdwarves dependencies. Prefer
        # those to a build-directory RPATH that another lane can replace.
        directory = str(args.pahole.resolve().parent)
        inherited = os.environ.get('LD_LIBRARY_PATH', '')
        os.environ['LD_LIBRARY_PATH'] = directory + (':' + inherited if inherited else '')
    if args.native_var_plugin:
        os.environ['EBPFOS_NATIVE_VAR_DEBUG_PLUGIN'] = str(args.native_var_plugin.resolve())
        # Native metadata lives in the full-LTO object as well as final BTF.
        (build / 'vmlinux.o').unlink(missing_ok=True)
    if args.force_native_link or args.pahole or args.native_var_plugin:
        # Removing the stripped vmlinux only copies cached native BTF. Force
        # its upstream link target instead when the encoder has changed.
        (build / 'vmlinux.unstripped').unlink(missing_ok=True)
    make = ['nice', '-n', '10', 'make', '-C', source, f'O={build}', 'LLVM=1',
            'PAHOLE=' + str(ROOT / 'scripts/pahole-globals.sh'),
            'LD=' + args.linker]
    run(locked([*make, 'olddefconfig']), raw / 'config.log')
    run(locked([*make, f'-j{args.jobs}', 'bzImage']), raw / 'build.log')

    # Replay the upstream LTO link solely to retain its optimized IR.
    command = saved_command(build / '.vmlinux.o.cmd')
    command.insert(1, '--save-temps')
    linked = work / 'lto-vmlinux.o'
    command[command.index('-o') + 1] = str(linked)
    command = locked(command)
    (raw / 'lto-link-command.txt').write_text(shlex.join(map(str, command)) + '\n')
    run(command, raw / 'lto-link.log', build)
    optimized = sorted(work.glob('lto-vmlinux.o.*.opt.bc'))
    if len(optimized) != 1:
        raise RuntimeError('expected one upstream full-LTO optimized IR')
    shutil.copyfile(optimized[0], pin / 'linked-ir.bc')

    # The compressed image also links a vmlinux and overwrites -Map outputs.
    # Replay only the final native link, using the same retained native objects.
    command = saved_command(build / '.vmlinux.unstripped.cmd')
    ld, flags, native_flags = command[1:4]
    flags = shlex.split(flags) + [flag for flag in shlex.split(native_flags)
                                  if not flag.startswith('-Map=')]
    candidates = [path for path in build.glob('.tmp_vmlinux*.syms')
                  if path.read_bytes() == (build / 'System.map').read_bytes()]
    if not candidates:
        raise RuntimeError('final native kallsyms input is unavailable')
    symbols = max(candidates, key=lambda path: path.stat().st_mtime_ns)
    replay = work / 'map-vmlinux'
    command = [ld, *flags, f'--script={build}/arch/x86/kernel/vmlinux.lds',
               f'-Map={pin}/linker.map', '-o', replay, '--whole-archive',
               'vmlinux.o', '.vmlinux.export.o', 'init/version-timestamp.o',
               '--no-whole-archive', '--start-group', '--end-group',
               symbols.with_suffix('.kallsyms.o'), '.tmp_vmlinux1.btf.o']
    command = locked(command)
    (raw / 'map-link-command.txt').write_text(shlex.join(map(str, command)) + '\n')
    run(command, raw / 'map-link.log', build)
    native_map = subprocess.check_output(['llvm-nm', '-n', str(replay)])
    filtered = subprocess.check_output(['sed', '-f', str(source / 'scripts/mksysmap')],
                                       input=native_map)
    if filtered != (build / 'System.map').read_bytes():
        raise RuntimeError('replayed linker map differs from the native image')
    for source_file, name in ((build / 'arch/x86/boot/bzImage', 'image.bzImage'),
                              (build / 'vmlinux', 'vmlinux'),
                              (build / '.config', 'kernel.config'),
                              (build / 'System.map', 'System.map')):
        shutil.copyfile(source_file, pin / name)
    run(['llvm-objcopy', '--dump-section', f'.BTF={pin}/vmlinux.btf',
         pin / 'vmlinux', work / 'btf-copy'], raw / 'btf.log')
    (work / 'btf-copy').unlink()
    replay.unlink()
    for path in work.glob('lto-vmlinux.o*'):
        path.unlink()
    (raw / 'kernel-commit.txt').write_text(commit + '\n')
    print(f'pin={pin} kernel={commit}')


if __name__ == '__main__':
    main()
