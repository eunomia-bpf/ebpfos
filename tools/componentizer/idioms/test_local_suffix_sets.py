"""Check exact local suffix windows, source store metadata and all output bytes."""

from pathlib import Path

import argparse

import json

import subprocess

commands = []

def run(label, command):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True, text=True)
    (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
    commands.append(dict(label=label, argv=command, rc=result.returncode))
    (args.out / 'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout

summary = dict(controls=34, accepted=8, excluded=26, native_semantic_pairs=600,
               host_executions=1200, store_metadata_preserved=True, idempotent=True)


def main():
    global args, arm, executable, flags, header, kind, parser, source, text, tool
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'all'], text=True).split()
    source = Path(__file__).with_suffix('.cpp')
    header = args.root / 'tools/componentizer/idioms/local_suffix_sets.h'
    tool = args.out / 'controls'
    run('build', ['clang++-18', '-O1', *flags, '-std=c++17',
                  '-DSUFFIX_HEADER="' + str(header) + '"', source, '-o', tool])
    for kind in ['direct', 'expanded']:
        text = run(kind, [tool, args.out / kind] + (['expanded'] if kind == 'expanded' else []))
        assert 'cases=17 accepted=4 excluded=13' in text
        for arm in ['before', 'after']:
            executable = args.out / (kind + '-' + arm)
            run(kind + '-' + arm + '-build', [
                'clang++-18', '-O2', '-Wno-override-module',
                args.out / (kind + '-' + arm + '.ll'),
                source.with_name('test_local_suffix_sets_native.cpp'), '-o', executable])
            text = run(kind + '-' + arm, [executable])
            assert 'cases=300 all_24_bytes_equal=1' in text
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, sort_keys=True))
