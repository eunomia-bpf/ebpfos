#!/usr/bin/env python3
"""Compiler controls; execution is separately recorded by the KVM runner."""
import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    here = Path(__file__).resolve().parent
    def run(argv, **kwargs):
        subprocess.run(list(map(str, argv)), check=True, **kwargs)
    def discover(stem):
        run(['clang', '-O1', '-g', '-emit-llvm', '-c', here/(stem+'.c'), '-o', out/(stem+'.bc')])
        run(['clang', '-target', 'bpf', '-O1', '-g', '-c', here/(stem+'.c'), '-o', out/(stem+'.o')])
        env = {**os.environ, 'EBPFOS_STATIC_CALL_BTF': str(out/(stem+'.o')),
               'EBPFOS_INDIRECT_OUT': str(out/(stem+'.json'))}
        run(['opt', '-passes=verify', out/(stem+'.bc'), '-o', out/'before.bc'])
        run(['opt', '-load-pass-plugin='+str(args.plugin.resolve()),
             '-passes=ebpfos-indirect-discovery,verify', out/(stem+'.bc'), '-o', out/'after.bc'], env=env)
        assert (out/'before.bc').read_bytes() == (out/'after.bc').read_bytes()
        return json.loads((out/(stem+'.json')).read_text())
    data = discover('fixture')
    calls = {c['function']: c for c in data['calls']}
    field = calls['ops_caller']
    assert field['closed'] and field['fields'][0]['name'] == 'struct operations.run'
    assert {t['function'] for t in field['targets']} == {'target_add', 'target_xor'}
    assert field['nullable'] and all(t['btf_compatible'] and t['ir_compatible'] for t in field['targets'])
    assert calls['singleton_caller']['closed'] and len(calls['singleton_caller']['targets']) == 1
    assert not calls['open_caller']['closed'] and 'parameter_flow' in calls['open_caller']['unknown']
    erased = discover('clobber_fixture')
    assert not erased['calls'][0]['closed']
    assert 'unattributed_memory_writes' in erased['calls'][0]['unknown']
    assert erased['unattributed_writes']
    print('Read-only discovery; nominal fields; two/single target sets; null; open parameter and erased-store refusals: pass')


if __name__ == '__main__':
    main()
