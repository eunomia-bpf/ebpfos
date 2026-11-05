"""Check complete integer-result observations against the existing ABI fixture."""

import argparse

import ctypes

import json

from pathlib import Path

import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from functools import partial
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[3]

def run(label, command, expected=0):
    with (args.out / (label + '.log')).open('w') as log:
        rc = subprocess.run(list(map(str, command)), stdout=log, stderr=subprocess.STDOUT).returncode
    assert rc == expected, (label, rc, expected)
run = partial(run_logged, stream=True, check=__debug__, failure=lambda result, label, expected: AssertionError((label, result.returncode, expected)))

pairs = 0


def main():
    global args, bit, call, domain, entry, expected, flags, frame, global_call, global_name, label, library, mask, mixed, mixed_call, name, observed_flags, observed_frame, options, pairs, parser, request, source, value, word, words, wrapped_call, x
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / 'fixture.c'
    source.write_text((ROOT / 'tools/componentizer/idioms/fixtures/integer_result.c').read_text() + '''
struct pointers { void *p; unsigned long long value; };
struct floats { double x, y; };
struct oversized { unsigned long long word[6]; };
struct sret { unsigned long long word[3]; };
unsigned long long pointer_scalar(void *p) { return 0; }
volatile unsigned long long diagnostic_word;
struct scalar_wrapper { struct { unsigned int counter; } key; };
volatile struct scalar_wrapper wrapped_scalar;
struct scalar_pair { unsigned int first, second; };
volatile struct scalar_pair multiple_scalars;
struct padded_scalar { unsigned int counter; } __attribute__((aligned(64)));
volatile struct padded_scalar padded_scalar;
unsigned long long wrapped_read(void) { return wrapped_scalar.key.counter; }
unsigned long long multiple_read(void) { return multiple_scalars.first + multiple_scalars.second; }
unsigned long long padded_read(void) { return padded_scalar.counter; }
unsigned long long global_bit(unsigned int bit) { return (diagnostic_word >> (bit & 63)) & 1; }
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
    run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', source, '-o', args.out / 'source.bc'], args.out / ('source' + '.log'), label='source', expected=0)
    for name in ('pointer_result', 'float_result', 'oversized_result'):
        run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', name, '--out', args.out / (name + '.bc')], args.out / (name + '.log'), label=name, expected=2)
    for name in ('integer_compact', 'integer_seed', 'sret_result', 'integer_observe', 'integer_compact_masked'):
        entry = 'integer_compact' if name == 'integer_compact_masked' else name
        domain = ['--scalar-argument-mask=1=15', '--scalar-argument-mask=2=7'] if name.endswith('_masked') else []
        run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', entry, *domain, '--out', args.out / (name + '.bc')], args.out / (name + '.log'), label=name, expected=0)
        library = (args.out / (name + '.so')).resolve()
        run(['clang-18', '-O2', '-fPIC', '-shared', args.out / (name + '.bc'), '-o', library], args.out / (name + '-build' + '.log'), label=name + '-build', expected=0)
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
        run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'integer_seed', *domain, '--out', args.out / (label + '.bc')], args.out / (label + '.log'), label=label, expected=1)
    run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'pointer_scalar', '--out', args.out / 'unused-pointer.bc'], args.out / ('unused_pointer' + '.log'), label='unused_pointer', expected=0)
    run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'pointer_scalar', '--scalar-argument-mask=0=15', '--out', args.out / 'pointer-argument.bc'], args.out / ('pointer_argument' + '.log'), label='pointer_argument', expected=1)
    run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'global_bit', '--scalar-global-word=diagnostic_word=1', '--scalar-argument-mask=0=63', '--out', args.out / 'global-word.bc'], args.out / ('global_word' + '.log'), label='global_word', expected=0)
    run(['clang-18', '-O2', '-fPIC', '-shared', args.out / 'global-word.bc', '-o', args.out / 'global-word.so'], args.out / ('global_word_build' + '.log'), label='global_word_build', expected=0)
    global_call = ctypes.CDLL(str((args.out / 'global-word.so').resolve())).__v_scalar_driver
    global_call.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
    global_call.restype = ctypes.c_int
    for word in (0, 1, 0xffffffffffffffff, 0x0123456789abcdef):
        for bit in range(128):
            request = (ctypes.c_uint64 * 6)(bit, word, 0, 0, 0, 0)
            assert global_call(request) == 0
            assert request[5] == ((word >> (bit & 63)) & 1)
            pairs += 1
    for label, options in [('unknown_global', ['missing=1']),
                           ('bad_global_word', ['diagnostic_word=5']),
                           ('duplicate_global', ['diagnostic_word=1', 'diagnostic_word=2'])]:
        run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'global_bit', *['--scalar-global-word=' + x for x in options], '--out', args.out / (label + '.bc')], args.out / (label + '.log'), label=label, expected=1)
    for name,global_name in [('multiple_read','multiple_scalars'),('padded_read','padded_scalar')]:
        run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', name, '--scalar-global-word=' + global_name + '=1', '--out', args.out / (name + '.bc')], args.out / (name + '.log'), label=name, expected=1)
    run([args.driver, '--native', '--input', args.out / 'source.bc', '--entry', 'wrapped_read', '--scalar-global-word=wrapped_scalar=1', '--out', args.out / 'wrapped.bc'], args.out / ('wrapped_scalar' + '.log'), label='wrapped_scalar', expected=0)
    run(['clang-18', '-O2', '-shared', '-fPIC', args.out / 'wrapped.bc', '-o', args.out / 'wrapped.so'], args.out / ('wrapped_build' + '.log'), label='wrapped_build', expected=0)
    wrapped_call=ctypes.CDLL(str((args.out/'wrapped.so').resolve())).__v_scalar_driver
    wrapped_call.argtypes=[ctypes.POINTER(ctypes.c_uint64)]
    wrapped_call.restype=ctypes.c_int
    for word in (0,1,0xffffffff,0xffffffffffffffff,0x0123456789abcdef):
        request=(ctypes.c_uint64*6)(0,word,0,0,0,0)
        assert wrapped_call(request)==0 and list(request)==[0,word,0,0,0,word&0xffffffff]
        pairs += 1
    mixed = args.out / 'other-unit.c'
    mixed.write_text('extern volatile unsigned long long diagnostic_word;\n'
                     'unsigned long long mixed_cu_leaf(void){return diagnostic_word;}\n')
    run(['clang-18', '-O2', '-g', '-emit-llvm', '-c', mixed, '-o', args.out / 'other-unit.bc'], args.out / ('mixed_source' + '.log'), label='mixed_source', expected=0)
    run(['llvm-link-18', args.out / 'source.bc', args.out / 'other-unit.bc', '-o', args.out / 'mixed.bc'], args.out / ('mixed_link' + '.log'), label='mixed_link', expected=0)
    run([args.driver, '--native', '--input', args.out / 'mixed.bc', '--entry', 'mixed_cu_leaf', '--scalar-global-word=diagnostic_word=1', '--out', args.out / 'mixed-driver.bc'], args.out / ('mixed_driver' + '.log'), label='mixed_driver', expected=0)
    run(['clang-18', '-O2', '-shared', '-fPIC', args.out / 'mixed-driver.bc', '-o', args.out / 'mixed.so'], args.out / ('mixed_build' + '.log'), label='mixed_build', expected=0)
    mixed_call=ctypes.CDLL(str((args.out/'mixed.so').resolve())).__v_scalar_driver
    mixed_call.argtypes=[ctypes.POINTER(ctypes.c_uint64)]
    mixed_call.restype=ctypes.c_int
    for word in (0,1,0xffffffff,0xffffffffffffffff,0x0123456789abcdef):
        request=(ctypes.c_uint64*6)(0,word,0,0,0,0)
        assert mixed_call(request)==0 and list(request)==[0,word,0,0,0,word]
        pairs += 1
    (args.out / 'summary.json').write_text(json.dumps({
        'host_diagnostic_pairs': pairs, 'differences': 0,
        'rejected_result_kinds': ['pointer', 'floating', 'over_five_output_words'],
        'controls': ['union_and_bitfield_payload_with_padding', 'two_integer_words', 'existing_sret_result', 'existing_scalar_result', 'masked_scalar_domain'],
        'rejected_mask_options': ['unknown_argument', 'duplicate_argument', 'pointer_argument'],
        'scalar_global_pairs': 517,
        'rejected_aggregate_globals': ['multiple_fields', 'padded_singleton'],
        'rejected_global_options': ['unknown_global', 'bad_global_word', 'duplicate_global'],
    }, indent=2) + '\n')
    print(f'{pairs} host diagnostic pairs; zero differences; three unsupported result kinds refused')
