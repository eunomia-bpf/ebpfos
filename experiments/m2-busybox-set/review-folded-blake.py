#!/usr/bin/env python3
"""Review saved stock loads and arithmetic cases; emit reports, never code."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
from canonical import selection
from closure_evidence import cases


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execution(path, arm, status):
    kvm = (path / (arm + '-kvm.log')).read_text()
    if 'ASM_CPUS=4' not in kvm or f'ASM_RC={status}\n' not in kvm:
        raise ValueError('guest did not complete with the recorded status: ' + arm)
    encoded = kvm.split('EXECUTION_BEGIN', 1)[1].split('EXECUTION_END', 1)[0]
    output = gzip.decompress(base64.b64decode(encoded)).decode()
    if output != (path / (arm + '-execution.log')).read_text():
        raise ValueError('execution file differs from actual guest output: ' + arm)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    manifest, _ = selection()
    oracle_path = raw / 'frozen-producers/d19f47bb/experiments/p-asm-files/blake_review.py'
    spec = importlib.util.spec_from_file_location('frozen_blake_oracle', oracle_path)
    oracle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(oracle)
    rows = []
    for arm, function in [('avx', 'blake2s_compress_avx512'),
                          ('sse', 'blake2s_compress_ssse3')]:
        path = raw / arm
        loaded = path / 'canonical-load'
        replay = {}
        for name in ['final.bc', 'closure.o']:
            if (path / name).read_bytes() != (path / ('replayed-' + name)).read_bytes():
                raise ValueError('compiler replay differs: ' + arm + '/' + name)
            replay[name] = {'byte_identical': True, 'sha256': digest(path / name)}
        if (path / 'closure.o').read_bytes() != (loaded / 'closure.o').read_bytes():
            raise ValueError('canonical guest loaded another object')
        if json.loads((loaded / 'canonical.json').read_text())['image_sha256'] != manifest['image_sha256']:
            raise ValueError('canonical admission used another image')
        kvm = (loaded / 'load-kvm.log').read_text()
        if any(marker not in kvm for marker in ['M2_CPUS=4', 'M2_LOAD_RC=0', 'LOAD_COMPLETE']):
            raise ValueError('fresh stock load did not complete')
        bodies = json.loads((loaded / 'verified-bodies.json').read_text())
        if set(bodies.get('write_closure_driver', [])) != {function, 'write_closure_driver'}:
            raise ValueError('stock loaded body records differ')
        bpf = cases(execution(path, 'bpf', 0))
        if set(bpf) != {(mode, seed) for mode in range(2) for seed in range(512)}:
            raise ValueError('incomplete BPF input banks')
        for (mode, seed), words in bpf.items():
            if words != tuple([0, 0, *oracle.expected_case(seed + mode * 512)]):
                raise ValueError(f'integer oracle differs: {arm}/{mode}/{seed}')
        if arm == 'avx':
            native = execution(path, 'native', 132)
            if native.strip() != 'Illegal instruction' or cases(native):
                raise ValueError('original AVX native trap differs')
            control = json.loads((path / 'bpf-control.json').read_text())
            if control['qualified_closure'] or control['same_function_native_differential']:
                raise ValueError('AVX diagnostic incorrectly qualified')
            pairs = 0
        else:
            native = cases(execution(path, 'native', 0))
            if native != bpf:
                raise ValueError('repeated SSE native/BPF states differ')
            pairs = len(bpf)
        rows.append({
            'function': function, 'canonical_stock_load': True,
            'verified_program_bodies': bodies, 'object_sha256': digest(path / 'closure.o'),
            'verifier_statistics': (loaded / 'stock-verifier.log').read_text().strip(),
            'replayed_from_recorded_lifted_ir': replay,
            'bpf_execution_cases': len(bpf), 'independently_checked_words': len(bpf) * 50,
            'numeric_review_differences': 0, 'paired_cases': pairs,
            'same_function_native_differential': bool(pairs),
            'headline_new_source_functions': 0,
            'disposition': 'native oracle traps; original CPU-feature/FPU context unproved' if arm == 'avx'
                           else 'repeated admitted SSE control; no additional source root or cases',
            'scope': 'Private 128-byte state/256-byte source, blocks1..4, increments0/1/64/UINT32_MAX, carry and finalization. Bounded arithmetic review only; source lift, general entry contracts, ownership, concurrency and switching not proved.',
        })
    (raw / 'review.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
