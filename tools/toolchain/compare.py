"""Replay committed pre-migration recipes for the toolchain byte comparison.

This is a migration diagnostic, never part of a compiler or acceptance run.
Both recipes consume the same source tree and libbpf archive. Historical
recipes are read from Git rather than copied into another builder.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import re
import shutil
import shutil
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools/eval/whole_image'))
from tools import toolchain


def historical(revision, relative, source_root):
    source = subprocess.check_output(['git', 'show', revision + ':' + relative], cwd=ROOT)
    namespace = dict(__file__=str(source_root / relative), __name__='toolchain_baseline')
    exec(compile(source, str(ROOT / relative), 'exec'), namespace)
    return namespace


def compare_shells(source, output):
    recipes = output / 'source'
    shutil.copytree(source, recipes, symlinks=True, dirs_exist_ok=True)
    archive = toolchain.path('libbpf', source_root=source)
    library = recipes / '.build/libbpf-syscall-probe/build'
    library.mkdir(parents=True, exist_ok=True)
    shutil.copy2(archive, library / 'libbpf.a')
    for name in ('libbpf.so', 'libbpf.so.1'):
        link = library / name
        if not link.is_symlink():
            link.symlink_to('/usr/lib/x86_64-linux-gnu/libbpf.so.1')
    commands = []
    project = recipes / 'tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt'
    originals = {project: project.read_bytes()}
    project.write_bytes(subprocess.check_output(['git', 'show',
        '13be06041c^:tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt'], cwd=ROOT))
    with toolchain.configured(source_root=source) as work:
        backend = next(work.glob('native-BPF-*/BPF.td')).parent
    for inventory in sorted((recipes / 'tools/componentizer').glob('*/commands.json')):
        for operation, entry in json.loads(inventory.read_text()).items():
            if entry['kind'] != 'shell':
                continue
            script = inventory.parent / entry['source']
            current = script.read_bytes()
            if b'-m tools.toolchain ' not in current or b'compiler_command()' not in current:
                continue
            relative = str(script.relative_to(recipes))
            old = subprocess.run(['git', 'show', '13be06041c^:' + relative], cwd=ROOT,
                                 capture_output=True)
            if old.returncode:
                continue
            originals[script] = current
            script.write_bytes(old.stdout)
            name = inventory.parent.name + '-' + operation
            destination = output / name
            arguments = [str(destination)]
            if entry['source'] == 'build-native-backend.sh':
                arguments += [str(backend), str(output / 'backend-build'), '2']
            if b'${2:?libbpf static archive required}' in current:
                arguments.append(str(archive))
            commands.append((name, inventory.parent.name.replace('_', '-'), operation, arguments))
    encoder = recipes / 'scripts/build-pahole-globals.sh'
    originals[encoder] = encoder.read_bytes()
    encoder.write_bytes(subprocess.check_output(['git', 'show',
        '13be06041c^:scripts/build-pahole-globals.sh'], cwd=ROOT))
    commands.append(('pahole', None, 'scripts/build-pahole-globals.sh',
                     [str(output / 'pahole')]))
    snapshots = {}
    results = []
    for phase in ('old', 'new'):
        if phase == 'new':
            for script, contents in originals.items():
                script.write_bytes(contents)
        for name, area, operation, arguments in commands:
            log = output / (name + '-' + phase + '.log')
            with log.open('w') as stream:
                command = ([sys.executable, recipes / 'tools/compiler.py', area, operation]
                           if area else ['sh', recipes / operation])
                completed = subprocess.run([*command, *arguments], cwd=recipes, stdout=stream,
                                           stderr=subprocess.STDOUT)
            if completed.returncode:
                results.append(dict(command=name, phase=phase, error=completed.returncode, log=str(log)))
                (output / 'shells.json').write_text(json.dumps(results, indent=2) + '\n')
                continue
            destination = Path(arguments[0])
            binaries = ([destination / 'build/pahole'] if area is None else
                        [destination] if destination.is_file() else sorted(destination.rglob('*')))
            for binary in binaries:
                if not binary.is_file() or binary.read_bytes()[:4] != b'\x7fELF':
                    continue
                key = (name, str(binary.relative_to(destination)) if binary != destination else binary.name)
                if phase == 'old':
                    saved = output / 'retained-old' / name / key[1]
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(binary, saved)
                    snapshots[key] = saved
                elif key in snapshots:
                    old = snapshots[key]
                    a, b = old.read_bytes(), binary.read_bytes()
                    results.append(dict(command=name, tool=key[1], old=str(old), new=str(binary),
                        identical=a == b, old_sha256=hashlib.sha256(a).hexdigest(),
                        new_sha256=hashlib.sha256(b).hexdigest()))
            (output / 'shells.json').write_text(json.dumps(results, indent=2) + '\n')


def compare_shells(source, output):
    recipes = output / 'source'
    shutil.copytree(source, recipes, symlinks=True, dirs_exist_ok=True)
    commands = []
    originals = {}
    for inventory in sorted((recipes / 'tools/componentizer').glob('*/commands.json')):
        for operation, entry in json.loads(inventory.read_text()).items():
            if entry['kind'] != 'shell':
                continue
            script = inventory.parent / entry['source']
            current = script.read_bytes()
            if b'-m tools.toolchain ' not in current or b'compiler_command()' not in current:
                continue
            if entry['source'] == 'build-native-backend.sh':
                continue
            relative = str(script.relative_to(recipes))
            old = subprocess.run(['git', 'show', '13be06041c^:' + relative], cwd=ROOT,
                                 capture_output=True)
            if old.returncode:
                continue
            originals[script] = current
            script.write_bytes(old.stdout)
            name = inventory.parent.name + '-' + operation
            destination = output / name
            arguments = [str(destination)]
            if b'${2:?libbpf static archive required}' in current:
                arguments.append(str(toolchain.path('libbpf', source_root=source)))
            commands.append((name, inventory.parent.name.replace('_', '-'), operation, arguments))
    snapshots = {}
    results = []
    for phase in ('old', 'new'):
        if phase == 'new':
            for script, contents in originals.items():
                script.write_bytes(contents)
        for name, area, operation, arguments in commands:
            log = output / (name + '-' + phase + '.log')
            with log.open('w') as stream:
                completed = subprocess.run([sys.executable, recipes / 'tools/compiler.py',
                    area, operation, *arguments], cwd=recipes, stdout=stream,
                    stderr=subprocess.STDOUT)
            destination = Path(arguments[0])
            binaries = [destination] if destination.is_file() else sorted(destination.rglob('*'))
            for binary in binaries:
                if not binary.is_file() or binary.read_bytes()[:4] != b'\x7fELF':
                    continue
                key = (name, str(binary.relative_to(destination)) if binary != destination else binary.name)
                if phase == 'old':
                    saved = output / 'retained-old' / name / key[1]
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(binary, saved)
                    snapshots[key] = saved
                elif key in snapshots:
                    old = snapshots[key]
                    a, b = old.read_bytes(), binary.read_bytes()
                    results.append(dict(command=name, tool=key[1], old=str(old), new=str(binary),
                        identical=a == b, old_sha256=hashlib.sha256(a).hexdigest(),
                        new_sha256=hashlib.sha256(b).hexdigest()))
            if completed.returncode:
                results.append(dict(command=name, phase=phase, error=completed.returncode, log=str(log)))
            (output / 'shells.json').write_text(json.dumps(results, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--source-root', type=Path, default=ROOT)
    parser.add_argument('--shells', action='store_true', help='compare the original shell entrypoints')
    parser.add_argument('--shells', action='store_true', help='compare the original shell entrypoints')
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    source = args.source_root.resolve()
    if args.shells:
        compare_shells(source, output)
        return
    archive = toolchain.path('libbpf', source_root=source)
    with toolchain.configured(source_root=source) as work:
        database = json.loads(subprocess.check_output(['ninja', '-C', str(work), '-t', 'compdb']))
        specifications = {}
        for row in database:
            if ' -c ' not in row['command'] or '/source/' not in row['file']:
                continue
            name = row['output'].split('.dir/')[0].removeprefix('CMakeFiles/')
            if not name.startswith('test-'):
                continue
            item = specifications.setdefault(name, dict(sources=[], defines=[]))
            item['sources'].append(source / row['file'].split('/source/', 1)[1])
            for flag in shlex.split(row['command']):
                if flag.startswith('-D') and flag[2:] not in (
                        '_GNU_SOURCE', '__STDC_CONSTANT_MACROS', '__STDC_FORMAT_MACROS',
                        '__STDC_LIMIT_MACROS'):
                    item['defines'].append(flag[2:])
        subprocess.run(['ninja', '-C', str(work), '-j2', '-k0', *specifications], check=False)
        baseline = historical('8642968589^', 'tests/toolchain.py', source)
        baseline['ROOT'] = source
        baseline['WORK'] = output / 'old-tests'
        baseline['WORK'].mkdir(exist_ok=True)
        if not (baseline['WORK'] / 'uapi').exists():
            (baseline['WORK'] / 'uapi').symlink_to(work / 'uapi', target_is_directory=True)
        baseline['libbpf'] = lambda: archive

        def compare(item):
            name, specification = item
            sources = specification['sources']
            primary = next(p for p in sources if p.name != 'btf_model.cpp')
            others = [os.path.relpath(p, source / 'tools/componentizer')
                      for p in sources if p != primary]
            result = dict(tool=name, sources=list(map(str, sources)),
                          revision='8642968589^', new=str(work / 'bin' / name))
            try:
                old = baseline['build'](os.path.relpath(primary, source / 'tools/componentizer'),
                    companions=tuple(others), plugin='-plugin' in name,
                    defines=tuple(specification['defines']))
                result['old'] = str(old)
                a, b = old.read_bytes(), Path(result['new']).read_bytes()
                result.update(identical=a == b, old_sha256=hashlib.sha256(a).hexdigest(),
                              new_sha256=hashlib.sha256(b).hexdigest())
            except Exception as error:
                result['error'] = str(error)
            print(json.dumps(result), flush=True)
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compare, sorted(specifications.items())))
        (output / 'tests.json').write_text(json.dumps(results, indent=2) + '\n')

    production = historical('13be06041c^', 'tools/eval/whole_image/run.py', source)
    production['ROOT'] = source
    production['TOOLS'] = source / 'tools/componentizer'
    production['libbpf_archive'] = lambda: archive
    old = output / 'old-production'
    old.mkdir(exist_ok=True)
    try:
        production['build_all'](old, output / 'production-logs', 2)
    except Exception as error:
        (output / 'production-error.txt').write_text(str(error) + '\n')
    results = []
    for binary in sorted(old.iterdir()):
        if not binary.is_file() or binary.suffix == '.o':
            continue
        try:
            new = toolchain.path(binary.name, source_root=source)
            a, b = binary.read_bytes(), new.read_bytes()
            results.append(dict(tool=binary.name, old=str(binary), new=str(new), identical=a == b,
                old_sha256=hashlib.sha256(a).hexdigest(), new_sha256=hashlib.sha256(b).hexdigest()))
        except Exception as error:
            results.append(dict(tool=binary.name, error=str(error)))
    (output / 'production.json').write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
