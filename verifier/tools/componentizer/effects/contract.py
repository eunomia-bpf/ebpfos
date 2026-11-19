"""Python entry point to the same C++ comparison used by RT's host linker."""
import functools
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
    return flags


@functools.cache
def checker(cache_root=None):
    flags=compiler_dependencies()
    build = Path(cache_root if cache_root is not None else '/var/tmp/ebpfos-effects-cache') / 'contract'
    build.mkdir(parents=True, exist_ok=True)
    binary = build / 'contract'
    temporary = binary.with_name(binary.name + '.' + str(os.getpid()))
    subprocess.run(['clang++-18', '-O2', str(HERE / 'contract.cpp'), *flags, '-std=c++17', '-o', str(temporary)], check=True)
    os.replace(temporary, binary)
    return binary


def compare(old, new, extensions=None, *, binary=None, cache_root=None):
    selected = binary or (checker(cache_root) if cache_root is not None else checker())
    result = subprocess.run([str(selected)], input=json.dumps(dict(old=old, new=new, extensions=extensions)),
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old', type=Path, required=True, help='original source-derived effects JSON')
    parser.add_argument('--new', type=Path, required=True, help='candidate source-derived effects JSON')
    parser.add_argument('--extensions', type=Path, help='declared write_ranges: path, bits, minimum, maximum')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--cache-root', type=Path, help='standalone checker cache (default /var/tmp/ebpfos-effects-cache)')
    args = parser.parse_args(argv)
    result = compare(json.loads(args.old.read_text()), json.loads(args.new.read_text()),
                     json.loads(args.extensions.read_text()) if args.extensions else None,
                     cache_root=args.cache_root)
    text = json.dumps(result, sort_keys=True) + '\n'
    if args.output:
        args.output.write_text(text)
    print(text, end='')
    if not result['allowed']:
        raise SystemExit(1)
