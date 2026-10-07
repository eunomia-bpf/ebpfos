#!/usr/bin/env python3
"""Linker storage compiler checks; host comparisons are diagnostics only."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import struct
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--lower', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT).returncode
        commands.append({'label': label, 'argv': argv, 'returncode': status})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert status == 0, (label, (out / (label + '.log')).read_text())

    source = HERE / 'linker-storage-fixture.c'
    script = HERE / 'linker-storage-fixture.lds'
    run('source-ir', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c', source,
        '-o', out / 'source.bc'])
    run('native', ['clang-18', '-O2', '-g', '-fPIC', '-shared', '-fuse-ld=lld', source,
        '-Wl,-Bsymbolic', '-Wl,-T,' + str(script), '-Wl,-Map,' + str(out / 'native.map'),
        '-o', out / 'native.so'])

    def lower(label, bitcode=None, image=None, mapfile=None):
        run(label, [args.lower.resolve(), bitcode or out / 'source.bc', image or out / 'native.so',
            mapfile or out / 'native.map', out / (label + '.bc'), out / (label + '.json')])
        run(label + '-verify', ['opt-18', '-passes=verify', '-disable-output', out / (label + '.bc')])
        return json.loads((out / (label + '.json')).read_text())['bindings']

    bindings = lower('owned')
    assert {b['symbol']: b['offset'] for b in bindings} == {
        'fixture_begin': 0, 'fixture_mid': 8, 'fixture_end': 16}, bindings
    assert len({b['storage'] for b in bindings}) == 1 and all(b['bytes'] == 16 for b in bindings)
    run('lifted', ['clang-18', '-O2', '-fPIC', '-shared', out / 'owned.bc', '-o', out / 'lifted.so'])
    libraries = [ctypes.CDLL(str(out / name)) for name in ('native.so', 'lifted.so')]
    for lib in libraries:
        lib.region_reset.argtypes = [ctypes.c_uint64]
        lib.region_put.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        lib.region_get.argtypes = [ctypes.c_uint32]
        lib.region_get.restype = ctypes.c_uint32
        lib.region_mid_get.argtypes = [ctypes.c_uint32]
        lib.region_mid_get.restype = ctypes.c_uint32
        lib.region_span.restype = ctypes.c_uint64
        assert lib.region_span() == 16
        assert [lib.region_get(i) for i in range(16)] == [0] * 16
    rng = random.Random(0x4c494e4b)
    for _ in range(10_000):
        seed, index, value = rng.getrandbits(64), rng.getrandbits(32), rng.getrandbits(32)
        for lib in libraries:
            lib.region_reset(seed)
            lib.region_put(index, value)
        states = [[lib.region_get(i) for i in range(16)] for lib in libraries]
        expected = [(seed >> ((i & 7) * 8) ^ i * 17) & 255 for i in range(16)]
        expected[8 + (index & 7)] = value & 255
        assert states == [expected, expected]
        assert [lib.region_mid_get(index) for lib in libraries] == [value & 255] * 2
    failures = {}
    (out / 'empty.map').write_text('')
    failures['no-reservation'] = lower('no-reservation', mapfile=out / 'empty.map')
    assert not failures['no-reservation']
    original = (out / 'native.map').read_text()
    reservation = next(line for line in original.splitlines() if '. = . + 16' in line)
    (out / 'ambiguous.map').write_text(original + reservation + '\n')
    failures['ambiguous'] = lower('ambiguous', mapfile=out / 'ambiguous.map')
    assert not failures['ambiguous']
    parts = reservation.split(maxsplit=4)
    parts[2] = '8'
    (out / 'short.map').write_text(original.replace(reservation, ' '.join(parts)))
    failures['short'] = lower('short', mapfile=out / 'short.map')
    assert not failures['short']
    (out / 'padding.map').write_text(original.replace('. = . + 16', '. = ALIGN ( 32 )'))
    failures['padding'] = lower('padding', mapfile=out / 'padding.map')
    assert not failures['padding']
    # No stronger alignment is manufactured from the native address.
    run('source-dis', ['llvm-dis-18', out / 'source.bc', '-o', out / 'source.ll'])
    ir = (out / 'source.ll').read_text()
    boundary = ir.replace('@fixture_begin = external global [16 x i8], align 8',
        '@fixture_begin = external global [0 x i8], align 1')
    assert boundary != ir
    (out / 'boundary.ll').write_text(boundary)
    run('boundary-ir', ['llvm-as-18', out / 'boundary.ll', '-o', out / 'boundary-input.bc'])
    failures['section-start'] = lower('section-start', bitcode=out / 'boundary-input.bc')
    assert 'fixture_begin' not in {b['symbol'] for b in failures['section-start']}
    lines = ir.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('@fixture_begin = '):
            lines[i] = line.replace('align 8', 'align 16')
            assert 'align 16' in lines[i]
    (out / 'aligned.ll').write_text('\n'.join(lines) + '\n')
    run('aligned-ir', ['llvm-as-18', out / 'aligned.ll', '-o', out / 'aligned-input.bc'])
    failures['alignment'] = lower('alignment', bitcode=out / 'aligned-input.bc')
    assert 'fixture_begin' not in {b['symbol'] for b in failures['alignment']}
    filled_script = (out / 'filled.lds')
    filled_script.write_text(script.read_text().replace('fixture_end = .;', 'fixture_end = .; BYTE(0);')
        .replace('}\n} INSERT', '} = 0x7f\n} INSERT'))
    run('filled-native', ['clang-18', '-O2', '-g', '-fPIC', '-shared', '-fuse-ld=lld', source,
        '-Wl,-Bsymbolic', '-Wl,-T,' + str(filled_script), '-Wl,-Map,' + str(out / 'filled.map'),
        '-o', out / 'filled.so'])
    failures['nonzero-fill'] = lower('nonzero-fill', image=out / 'filled.so', mapfile=out / 'filled.map')
    assert not failures['nonzero-fill']
    # Structural failed controls only; these edited ELFs are never executed.
    raw = bytearray((out / 'native.so').read_bytes())
    assert raw[:6] == b'\x7fELF\x02\x01'  # The fixture is ELF64 little-endian.
    table = struct.unpack_from('<Q', raw, 40)[0]
    entry_size, count, names_index = struct.unpack_from('<HHH', raw, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', raw, table + i * entry_size) for i in range(count)]
    names_section = sections[names_index]
    names = raw[names_section[4]:names_section[4] + names_section[5]]
    section = {bytes(names[s[0]:names.find(0, s[0])]).decode(): s for s in sections}
    symbols = section['.symtab']
    strings_section = sections[symbols[6]]
    strings = raw[strings_section[4]:strings_section[4] + strings_section[5]]
    for index in range(symbols[5] // symbols[9]):
        position = symbols[4] + index * symbols[9]
        name, _, _, _, address, _ = struct.unpack_from('<IBBHQQ', raw, position)
        if strings[name:strings.find(0, name)] == b'fixture_begin':
            offset, begin_address = position + 16, address
            break
    else:
        raise AssertionError('fixture_begin not in the ELF symbol table')
    relocation_offset = section['.rela.dyn'][4]
    sized = bytearray(raw)
    struct.pack_into('<Q', sized, offset, 16)
    (out / 'sized.so').write_bytes(sized)
    failures['existing-object'] = lower('existing-object', image=out / 'sized.so')
    assert not failures['existing-object']
    relocated = bytearray(raw)
    struct.pack_into('<Q', relocated, relocation_offset, begin_address)
    (out / 'relocated.so').write_bytes(relocated)
    failures['relocated-padding'] = lower('relocated-padding', image=out / 'relocated.so')
    assert not failures['relocated-padding']
    summary = {'host_cases': 10_000, 'differences': 0, 'bindings': bindings,
        'controls': failures, 'stock_admission_attempted': False, 'kvm_execution_attempted': False}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PASS: 10000 host comparisons;', len(failures), 'reservation controls')


if __name__ == '__main__':
    main()
