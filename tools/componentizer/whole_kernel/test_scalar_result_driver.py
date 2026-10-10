#!/usr/bin/env python3
"""Check complete integer-result observations against the existing ABI fixture."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
parser = argparse.ArgumentParser(__doc__)
parser.add_argument('--driver', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)


def run(label, command, expected=0):
    with (args.out / (label + '.log')).open('w') as log:
        rc = subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT).returncode
    assert rc == expected, (label, rc, expected)


source = args.out / 'fixture.c'
source.write_text((ROOT / 'tools/componentizer/idioms/fixtures/integer_result.c').read_text() + '''
struct pointers { void *p; unsigned long long value; };
struct floats { double x, y; };
struct oversized { unsigned long long word[6]; };
struct sret { unsigned long long word[3]; };
unsigned long long pointer_scalar(void *p) { return 0; }
__attribute__((noinline)) struct sret sret_result(unsigned long long x, unsigned long long y) {
  return (struct sret){{x,y,x^y}};
}
__attribute__((noinline)) struct pointers pointer_result(unsigned long long x) {
  return (struct pointers){(void *)x, x};
}
__attribute__((noinline)) struct floats float_result(unsigned long long x) {
  return (struct floats){x, x};
}
__attribute__((noinline)) struct oversized oversized_result(unsigned long long x) {
  return (struct oversized){{x,x,x,x,x,x}};
}
''')
run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', args.out / 'source.bc'])
for name in ('pointer_result', 'float_result', 'oversized_result'):
    run(name, [args.driver, '--native', '--input', args.out / 'source.bc',
               '--entry', name, '--out', args.out / (name + '.bc')], expected=2)

pairs = 0
for name in ('integer_compact', 'integer_seed', 'sret_result', 'integer_observe', 'integer_compact_masked'):
    entry = 'integer_compact' if name == 'integer_compact_masked' else name
    domain = ['--scalar-argument-mask=1=15', '--scalar-argument-mask=2=7'] if name.endswith('_masked') else []
    run(name, [args.driver, '--native', '--input', args.out / 'source.bc',
               '--entry', entry, *domain, '--out', args.out / (name + '.bc')])
    library = (args.out / (name + '.so')).resolve()
    run(name + '-build', ['clang-18', '-O2', '-fPIC', '-shared',
                         args.out / (name + '.bc'), '-o', library])
    call = ctypes.CDLL(str(library)).__v_scalar_driver
    call.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
    call.restype = ctypes.c_int
    mask = (1 << 64) - 1
    for value in (0, 1, (1 << 63), mask, 0x0123456789ABCDEF, 0xFEDCBA9876543210):
        for frame in (0, 1, 127, 128, 255):
            for flags in (0, 1, 7, 8, 31, 128, 255):
                words = [value, frame, flags, 0xDEADBEEF, mask, 0]
                expected = words.copy()
                if entry == 'integer_compact':
                    observed_frame = frame & 15 if domain else frame
                    observed_flags = flags & 7 if domain else flags
                    expected[0:2] = [value, observed_frame | (observed_flags << 8)]
                    expected[5] = 16
                elif name == 'integer_seed':
                    expected[0:2] = [value, ((value << 13) | (value >> 51)) & mask]
                    expected[5] = 16
                elif name == 'sret_result':
                    expected[0:3] = [value, frame, value ^ frame]
                    expected[5] = 24
                request = (ctypes.c_uint64 * 6)(*words)
                assert call(request) == 0
                assert list(request) == expected, (name, words, list(request), expected)
                pairs += 1
for label, domain in [('unknown_argument', ['--scalar-argument-mask=999=15']),
                      ('duplicate_argument', ['--scalar-argument-mask=0=15', '--scalar-argument-mask=0=7'])]:
    run(label, [args.driver, '--native', '--input', args.out / 'source.bc',
                '--entry', 'integer_seed', *domain, '--out', args.out / (label + '.bc')], expected=1)
run('unused_pointer', [args.driver, '--native', '--input', args.out / 'source.bc',
                       '--entry', 'pointer_scalar', '--out', args.out / 'unused-pointer.bc'])
run('pointer_argument', [args.driver, '--native', '--input', args.out / 'source.bc',
                        '--entry', 'pointer_scalar', '--scalar-argument-mask=0=15',
                        '--out', args.out / 'pointer-argument.bc'], expected=1)
(args.out / 'summary.json').write_text(json.dumps({
    'host_diagnostic_pairs': pairs, 'differences': 0,
    'rejected_result_kinds': ['pointer', 'floating', 'over_five_output_words'],
    'controls': ['union_and_bitfield_payload_with_padding', 'two_integer_words', 'existing_sret_result', 'existing_scalar_result', 'masked_scalar_domain'],
    'rejected_mask_options': ['unknown_argument', 'duplicate_argument', 'pointer_argument'],
}, indent=2) + '\n')
print(f'{pairs} host diagnostic pairs; zero differences; three unsupported result kinds refused')
