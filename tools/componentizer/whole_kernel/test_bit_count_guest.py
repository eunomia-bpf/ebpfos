"""Compare expanded BPF zero counts against native C inside KVM."""
from functools import partial
from tools.common import run_labeled
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_bit_counts_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--units', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    def run(label, argv, failed=False):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if not failed:
            result.check_returncode()
        return result
    run = partial(run_labeled, commands=commands, out=out)

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-I'+str(here)]
    # Keep the same native bodies, with an LLVM function alias in the input
    # module so the split product exercises lazy alias-module extraction.
    fixture = work/'fixture.c'
    fixture.write_text((here/'bit_count_fixture.c').read_text()+
        '\nunsigned int pop64_alias(unsigned long) __attribute__((alias("pop64")));\n')
    run('source', [*flags, '-emit-llvm', '-c', fixture, '-o', work / 'source.bc'])
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run('lower', ['opt-18', '-load-pass-plugin=' + str(lowering),
        '-passes=p-x86-lower,verify', work / 'source.bc', '-o', work / 'lowered.bc'])
    # Compare the same backend input as a module and as streamed function
    # units; run the reconstructed split product in the existing KVM control.
    units = work/'units'
    extractor = args.units.resolve() if args.units else toolchain.path('test-whole_kernel-batch_units')
    run('split', [extractor, '--input', work/'lowered.bc',
                  '--out', units])
    with (units/'functions-0.tsv').open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    run('join', ['llvm-link-18', *[units/(row['id']+'.bc') for row in rows],
                 '-o', work/'split.bc'])
    for label in ['lowered', 'split']:
        run(label+'-codegen', [args.codegen.resolve(), '-mcpu=v4',
                              work/(label+'.bc'), '-o', work/(label+'.o')])
        run(label+'-text', ['llvm-objcopy-18', '--dump-section',
                           '.text='+str(work/(label+'.text')), work/(label+'.o')])
    assert (work/'lowered.text').read_bytes() == (work/'split.text').read_bytes()
    # Include storage and trusted source instruction forms in the byte
    # comparison without executing a synthetic per-CPU address in the guest.
    (work/'forms.c').write_text(r"""
static volatile struct source_state { unsigned long value; } state = {7};
__attribute__((noinline)) unsigned long statics(unsigned long x) {
    state.value += x; return state.value;
}
__attribute__((noinline)) unsigned long assembly(unsigned long x) {
    asm volatile("addq $3, %0" : "+r"(x) : : "cc"); return x;
}
__attribute__((noinline)) unsigned long percpu(void) {
    unsigned long x; asm volatile("movq %%gs:0, %0" : "=r"(x)); return x;
}
""")
    run('forms-source', [*flags, '-emit-llvm', '-c', work/'forms.c', '-o', work/'forms.bc'])
    run('forms-lower', ['opt-18', '-load-pass-plugin='+str(lowering),
                       '-passes=p-x86-lower,verify', work/'forms.bc', '-o', work/'forms-lowered.bc'])
    forms = work/'forms-units'
    run('forms-split', [extractor, '--input', work/'forms.bc',
                        '--out', forms])
    with (forms/'functions-0.tsv').open() as stream:
        forms_rows = list(csv.DictReader(stream, delimiter='\t'))
    run('forms-join', ['llvm-link-18', *[forms/(row['id']+'.bc') for row in forms_rows],
                       '-o', work/'forms-split.bc'])
    run('forms-split-lower', ['opt-18', '-load-pass-plugin='+str(lowering),
                             '-passes=p-x86-lower,verify', work/'forms-split.bc',
                             '-o', work/'forms-split-lowered.bc'])
    for label in ['forms-lowered', 'forms-split-lowered']:
        run(label+'-codegen', [args.codegen.resolve(), '-mcpu=v4', work/(label+'.bc'),
                              '-o', work/(label+'.o')])
        run(label+'-text', ['llvm-objcopy-18', '--dump-section',
                           '.text='+str(work/(label+'.text')), work/(label+'.o')])
    assert (work/'forms-lowered.text').read_bytes() == (work/'forms-split-lowered.text').read_bytes()
    # Compare independently lowered/backend-compiled units too. Local BPF
    # calls use layout-relative offsets, so compare their called instruction
    # bodies and clear only that placement displacement in the diagnostic.
    from tools.aot.elf import ELF
    import struct
    from tools.eval.whole_image.helper_closure import instruction_words, call_offsets
    # Immediate halves can spell EXIT or CALL bytes without being instructions.
    wide_exit = struct.pack('<BBhi', 0x18, 1, 0, 7) + struct.pack('<BBhi', 0x95, 0, 0, 0)
    wide_call = struct.pack('<BBhi', 0x18, 2, 0, 9) + struct.pack('<BBhi', 0x85, 0x10, 0, 0)
    call = struct.pack('<BBhi', 0x85, 0x10, 0, 1)
    exit_ = struct.pack('<BBhi', 0x95, 0, 0, 0)
    encoded = wide_exit + wide_call + call + exit_
    assert list(instruction_words(encoded)) == [
        (0, wide_exit), (16, wide_call), (32, call), (40, exit_)]
    assert call_offsets(encoded) == [32]

    whole = ELF(work/'forms-lowered.o', machine=247)
    def body(image, name):
        _, _, section, start, size = next(row for row in image.functions() if row[1] == name)
        text = image.sections[section].data
        def instructions(begin, end):
            result = []
            for relative, instruction in instruction_words(text[begin:end]):
                offset = begin + relative
                if instruction[0] == 0x85 and instruction[1] >> 4 == 1:
                    target = offset+8+8*struct.unpack_from('<i', instruction, 4)[0]
                    # This fixture's generated private assembly helper has a
                    # straight body; its first exit marks the function end.
                    stop = next((target + at + len(word)
                        for at, word in instruction_words(text[target:])
                        if word[0] == 0x95), None)
                    assert stop is not None
                    callee = instructions(target, stop)
                    result.append((instruction[:4]+b'\0'*4, callee))
                else:
                    result.append(instruction)
            return result
        return instructions(start, start+size)
    for row in forms_rows:
        name = row['function']
        lowered = work/(name+'-unit.bc')
        obj = work/(name+'-unit.o')
        run(name+'-unit-lower', ['opt-18', '-load-pass-plugin='+str(lowering),
            '-passes=p-x86-lower,verify', forms/(row['id']+'.bc'), '-o', lowered])
        run(name+'-unit-codegen', [args.codegen.resolve(), '-mcpu=v4', lowered, '-o', obj])
        assert body(whole, name) == body(ELF(obj, machine=247), name), name
    if args.before:
        previous = run('before', [args.before.resolve(), work / 'lowered.bc', '-o', work / 'before.o'], check=False)
        assert previous.returncode != 0 and any(message in previous.stderr for message in
            [b'unimplemented opcode', b'Cannot select'])
    run('entry', [*flags, '-target', 'bpf', '-I/usr/include/x86_64-linux-gnu',
        '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'bit_count_program.c', '-o', work / 'entry.bc'])
    run('link', ['llvm-link-18', work / 'split.bc', work / 'entry.bc', '-o', work / 'program.bc'])
    for cpu in ['v3', 'v4']:
        run('codegen-' + cpu, [args.codegen.resolve(), '-mcpu=' + cpu, '-stack-size-section', work / 'program.bc', '-o', work / (cpu + '.o')])
    run('native', [*flags, '-c', here / 'bit_count_fixture.c', '-o', work / 'native.o'])
    run('driver', ['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), toolchain.path('guest-tools-componentizer-whole_kernel-bit_count_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'])
    guest(work / 'guest', out, args.image.resolve(),
        {'driver': work / 'driver', 'v3.o': work / 'v3.o', 'v4.o': work / 'v4.o'},
        '/driver /v3.o /v4.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
        'bit-counts', memory_mib=1024, timeout_seconds=180)
    raw = out / 'bit-counts'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 2 and all(r['comparisons'] == '4096' and r['errors'] == '0' for r in rows)
    functions = ['clz32_zero', 'ctz32_zero', 'clz64_zero', 'ctz64_zero',
                 'clz32_nonzero', 'ctz32_nonzero', 'clz64_nonzero', 'ctz64_nonzero', 'pop32', 'pop64']
    for cpu in ['v3', 'v4']:
        log = gzip.decompress((raw / (cpu + '.verifier.gz')).read_bytes()).decode()
        for name in functions:
            assert log.count('Validating ' + name + '()') == 1
            assert "('" + name + "') is safe for any args that match its prototype" in log
        assert 'relies on verifier option' not in log
