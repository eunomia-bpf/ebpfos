#!/usr/bin/env python3
"""Host diagnostics for private scalar facts; no stock-admission claim."""
import argparse
import json
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        (out / (label + '.log')).write_text(result.stdout + result.stderr)
        result.check_returncode()
        return result.stdout + result.stderr
    run('compile', ['clang-18', '-O1', '-g', '-emit-llvm', '-c',
                    here / 'private_scalar_ranges_fixture.c', '-o', out / 'before.bc'])
    recovered = run('recover', ['opt-18', '-load-pass-plugin', args.plugin.resolve(),
        '-passes=ebpfos-private-scalar-ranges,verify', out / 'before.bc', '-o', out / 'after.bc'])
    names = {line.split()[1] for line in recovered.splitlines()
             if line.startswith('private_scalar_range ')}
    assert {'bounded_read', 'guarded_read', 'coupled_read', 'uncoupled_read'} <= names, names
    maxima = {line.split()[1]: int(line.split('maximum=')[1].split()[0])
              for line in recovered.splitlines() if line.startswith('private_scalar_range ')}
    assert maxima['coupled_read'] == 64, maxima
    assert maxima['uncoupled_read'] == 79, maxima
    assert maxima.get('wrapping_read', 2**32-1) > 64, maxima
    excluded = {'escaped_read', 'address_read', 'volatile_read', 'atomic_read',
                'public_read', 'undefined_read'}
    assert not names & excluded, names & excluded
    again = run('repeat', ['opt-18', '-load-pass-plugin', args.plugin.resolve(),
        '-passes=ebpfos-private-scalar-ranges,verify', out / 'after.bc', '-o', out / 'repeat.bc'])
    assert 'private_scalar_ranges recovered=0' in again, again
    # An opaque writer and callback publication live in a separate native unit;
    # LLVM cannot mistake their declarations for harmless calls in the proof.
    support = here / 'private_scalar_ranges_support.c'
    outputs = []
    for stem in ('before', 'after'):
        run('link-' + stem, ['clang-18', '-O2', out / (stem + '.bc'), support,
                            '-o', out / stem])
        outputs.append(run('execute-' + stem, [out / stem]).strip())
    assert outputs[0] == outputs[1], outputs
    summary = {'host_inputs': 8192, 'differences': 0, 'digest': outputs[0],
               'recovered_functions': sorted(names), 'excluded_functions': sorted(excluded),
               'idempotent': True, 'stock_admission_claim': False}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
