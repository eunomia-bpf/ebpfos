#!/usr/bin/env python3
"""Structured compiler controls; does not claim KVM execution."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixture = Path(__file__).with_name('fixture.c')
    def run(argv, **kwargs):
        subprocess.run(list(map(str, argv)), check=True, **kwargs)
    run(['clang', '-O1', '-g', '-emit-llvm', '-c', fixture, '-o', out/'fixture.bc'])
    run(['clang', '-target', 'bpf', '-O1', '-g', '-c', fixture, '-o', out/'fixture.o'])
    env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/'fixture.o'),
           'EBPFOS_STATIC_CALL_OUT': str(out/'discovery.json')}
    run(['opt', '-passes=verify', out/'fixture.bc', '-o', out/'before.bc'])
    run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
         '-passes=ebpfos-static-call-discovery,verify', out/'fixture.bc',
         '-o', out/'after.bc'], env=env)
    assert (out/'before.bc').read_bytes() == (out/'after.bc').read_bytes()
    records = {r['key']: r for r in json.loads((out/'discovery.json').read_text())['bindings']}
    known, unknown = records['__SCK__sample'], records['__SCK__open']
    assert {r['function'] for r in known['known_targets']} == {'target_add', 'target_xor'}
    assert known['btf_prototype'] and not known['unknown']
    assert len(known['call_sites']) == len(known['update_sites']) == 1
    assert 'parameter_flow' in unknown['unknown']
    assert unknown['update_sites'][0]['value']['origins'][0]['kind'] == 'argument'
    print('Read-only discovery, both select targets, prototype, callers, updates, open parameter: pass')

if __name__ == '__main__':
    main()
