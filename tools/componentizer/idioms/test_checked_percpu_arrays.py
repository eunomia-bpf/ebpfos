#!/usr/bin/env python3
"""Check a retained scalar-array unit with the product pass and C++ inspector."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['plugin', 'image', 'input', 'inspect', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--function', required=True)
    p.add_argument('--elements', type=int, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, EBPFOS_TYPE_BTF=str(a.image.resolve()))
    commands = []

    def run(label, command):
        command = list(map(str, command))
        r = subprocess.run(command, env=env, capture_output=True)
        (a.out / (label + '.log')).write_bytes(r.stdout + r.stderr)
        commands.append(dict(argv=command, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands))
        r.check_returncode()
        return r.stdout

    command = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()),
               '-passes=ebpfos-checked-percpu-arrays,verify']
    after = a.out / 'after.bc'
    data = json.loads(run('lower', [*command, a.input, '-o', after]))
    assert data['checks'] == 1 and data['sites'][0]['function'] == a.function, data
    assert data['sites'][0]['array_elements'] == a.elements, data
    run('preservation', [a.inspect, 'inspect', a.input, after, a.function, a.elements])
    repeat = a.out / 'repeat.bc'
    assert json.loads(run('repeat', [*command, after, '-o', repeat]))['checks'] == 0
    run('repeat-equal', ['llvm-diff-18', after, repeat])
    for name in ['private', 'wide', 'tied', 'witness', 'index32']:
        fixture = a.out / (name + '.bc')
        target = a.out / (name + '-after.bc')
        run('fixture-' + name, [a.inspect, name, a.input, fixture, a.function, a.elements])
        assert json.loads(run(name, [*command, fixture, '-o', target]))['checks'] == 0
        run('equal-' + name, ['llvm-diff-18', fixture, target])
    print(json.dumps(dict(controls=7, passed=True, kvm_run=False)))


if __name__ == '__main__':
    main()
