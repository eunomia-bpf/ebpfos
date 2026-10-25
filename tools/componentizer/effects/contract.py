"""Python entry point to the same C++ comparison used by RT's host linker."""
import functools
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent


@functools.cache
def static_link_flags():
    """Static RT consumers include the IR resolver and its target parsers."""
    return shlex.split(subprocess.check_output([
        'llvm-config-18', '--link-static', '--ldflags', '--system-libs', '--libs',
        'core', 'irreader', 'analysis', 'object', 'bitwriter', 'all-targets'], text=True))


@functools.cache
def compiler_dependencies():
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                                '--system-libs', '--libs', 'support'], text=True))
    libraries = shlex.split(subprocess.check_output(['llvm-config-18', '--link-shared', '--libfiles', 'support'], text=True))
    # The shared checker now includes the IR matcher and source resolver.
    # Ask the compiler for their transitive headers; a contract.h-only key
    # would silently reuse stale field or dependence analysis.
    dependencies = subprocess.check_output(['clang++-18', '-MM', '-MT', 'checker',
        str(HERE / 'contract.cpp'), *flags, '-std=c++17'], stderr=subprocess.DEVNULL, text=True)
    sources = shlex.split(dependencies.replace('\\\n', ' ').split(':', 1)[1])
    return flags,libraries,sources


@functools.cache
def checker():
    flags,libraries,sources=compiler_dependencies()
    key = hashlib.sha256()
    for path in [*map(Path, sources), *map(Path, libraries)]:
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1 << 20), b''):
                key.update(block)
    key.update(json.dumps(flags).encode())
    build = Path(os.environ.get('EBPFOS_EFFECTS_CACHE', '/var/tmp/ebpfos-effects-cache')) / 'contract'
    build.mkdir(parents=True, exist_ok=True)
    binary = build / key.hexdigest()
    if not binary.exists():
        temporary = binary.with_name(binary.name + '.' + str(os.getpid()))
        subprocess.run(['clang++-18', '-O2', str(HERE / 'contract.cpp'), *flags, '-std=c++17', '-o', str(temporary)], check=True)
        os.replace(temporary, binary)
    return binary


def compare(old, new, extensions=None):
    result = subprocess.run([str(checker())], input=json.dumps(dict(old=old, new=new, extensions=extensions)),
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old', type=Path, required=True, help='original source-derived effects JSON')
    parser.add_argument('--new', type=Path, required=True, help='candidate source-derived effects JSON')
    parser.add_argument('--extensions', type=Path, help='declared write_ranges: path, bits, minimum, maximum')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = compare(json.loads(args.old.read_text()), json.loads(args.new.read_text()),
                     json.loads(args.extensions.read_text()) if args.extensions else None)
    text = json.dumps(result, sort_keys=True) + '\n'
    if args.output:
        args.output.write_text(text)
    print(text, end='')
    if not result['allowed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
