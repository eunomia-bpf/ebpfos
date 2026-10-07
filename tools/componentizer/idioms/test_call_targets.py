#!/usr/bin/env python3
"""Host-only checks of conservative target sets and unchanged IR."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    fixture = Path(__file__).with_name('call_targets_fixture.ll')
    known = {'select_known': ['a', 'b'], 'phi_known': ['a', 'b'],
             'load_fixed': ['b'], 'select_alias': ['a', 'b']}
    unknown = {'load_mutable': 'mutable_global',
               'load_weak': 'nondefinitive_initializer',
               'load_initialized': 'nondefinitive_initializer',
               'load_volatile': 'ordered_load', 'load_atomic': 'ordered_load',
               'load_null': 'null_target', 'load_bad_signature': 'signature_mismatch',
               'select_partial': 'unknown_operand', 'select_poison': 'undefined_target',
               'phi_cycle': 'cyclic_value_flow', 'dynamic_slot': 'nonconstant_load_address'}
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        subprocess.run(['opt-18', '-S', '-passes=verify', fixture,
                        '-o', work/'before.ll'], check=True)
        subprocess.run(['opt-18', '-S', '-load-pass-plugin='+str(args.plugin.resolve()),
                        '-passes=ebpfos-call-target-census,verify', fixture,
                        '-o', work/'after.ll'], check=True,
                       env={**os.environ, 'EBPFOS_CALL_TARGETS_OUT': str(work/'targets.json')})
        assert (work/'before.ll').read_bytes() == (work/'after.ll').read_bytes(), 'IR changed'
        records = {r['function']: r['sites'] for r in json.loads((work/'targets.json').read_text())['functions']}
        for name, targets in known.items():
            assert len(records[name]) == 1
            site = records[name][0]
            assert site['resolved'] and site['targets'] == targets, (name, site)
            assert not site['unknown_reasons']
        for name, reason in unknown.items():
            assert len(records[name]) == 1
            site = records[name][0]
            assert not site['resolved'] and site['targets'] == [], (name, site)
            assert reason in site['unknown_reasons'], (name, site)
    print(f'{len(known)} complete target sets, {len(unknown)} unresolved controls, unchanged IR: pass')


if __name__ == '__main__':
    main()
