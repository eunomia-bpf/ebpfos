"""Compare expanded BPF zero counts against native C inside KVM."""
from functools import partial
from tools.common import run_logged
import sys
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
from pathlib import Path

import pytest
from tests.toolchain import ROOT, libbpf
from tools.kvm_guest import guest


@pytest.mark.guest
def test_bit_counts_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--direct-signed-ir', action='store_true',
                        help='also compare original signed arithmetic with the source fallback')
    parser.add_argument('--before', type=Path)
    parser.add_argument('--units', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    run = partial(run_logged, commands=commands, record=out / 'commands.json', newline='\n')

    flags = ['clang-18', '-O2', '-g', '-gdwarf-5', '-I'+str(here)]
    # Keep the same native bodies, with an LLVM function alias in the input
    # module so the split product exercises lazy alias-module extraction.
    fixture = work/'fixture.c'
    fixture.write_text((here/'bit_count_fixture.c').read_text()+
        '\nunsigned int pop64_alias(unsigned long) __attribute__((alias("pop64")));\n')
    run([*flags, '-emit-llvm', '-c', fixture, '-o', work / 'source.bc'], out / ('source' + '.log.gz'), label='source')
    lowering = toolchain.path('test-plan-x86_ir_pass-plugin')
    run(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', work / 'source.bc', '-o', work / 'lowered.bc'], out / ('lower' + '.log.gz'), label='lower')
    # Compare the same backend input as a module and as streamed function
    # units; run the reconstructed split product in the existing KVM control.
    units = work/'units'
    extractor = args.units.resolve() if args.units else toolchain.path('test-whole_kernel-batch_units')
    run([extractor, '--input', work / 'lowered.bc', '--out', units], out / ('split' + '.log.gz'), label='split')
    with (units/'functions-0.tsv').open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    run(['llvm-link-18', *[units / (row['id'] + '.bc') for row in rows], '-o', work / 'split.bc'], out / ('join' + '.log.gz'), label='join')
    for label in ['lowered', 'split']:
        run([args.codegen.resolve(), '-mcpu=v4', work / (label + '.bc'), '-o', work / (label + '.o')], out / (label + '-codegen' + '.log.gz'), label=label + '-codegen')
        run(['llvm-objcopy-18', '--dump-section', '.text=' + str(work / (label + '.text')), work / (label + '.o')], out / (label + '-text' + '.log.gz'), label=label + '-text')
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
    run([*flags, '-emit-llvm', '-c', work / 'forms.c', '-o', work / 'forms.bc'], out / ('forms-source' + '.log.gz'), label='forms-source')
    run(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', work / 'forms.bc', '-o', work / 'forms-lowered.bc'], out / ('forms-lower' + '.log.gz'), label='forms-lower')
    forms = work/'forms-units'
    run([extractor, '--input', work / 'forms.bc', '--out', forms], out / ('forms-split' + '.log.gz'), label='forms-split')
    with (forms/'functions-0.tsv').open() as stream:
        forms_rows = list(csv.DictReader(stream, delimiter='\t'))
    run(['llvm-link-18', *[forms / (row['id'] + '.bc') for row in forms_rows], '-o', work / 'forms-split.bc'], out / ('forms-join' + '.log.gz'), label='forms-join')
    run(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', work / 'forms-split.bc', '-o', work / 'forms-split-lowered.bc'], out / ('forms-split-lower' + '.log.gz'), label='forms-split-lower')
    for label in ['forms-lowered', 'forms-split-lowered']:
        run([args.codegen.resolve(), '-mcpu=v4', work / (label + '.bc'), '-o', work / (label + '.o')], out / (label + '-codegen' + '.log.gz'), label=label + '-codegen')
        run(['llvm-objcopy-18', '--dump-section', '.text=' + str(work / (label + '.text')), work / (label + '.o')], out / (label + '-text' + '.log.gz'), label=label + '-text')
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
        run(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,verify', forms / (row['id'] + '.bc'), '-o', lowered], out / (name + '-unit-lower' + '.log.gz'), label=name + '-unit-lower')
        run([args.codegen.resolve(), '-mcpu=v4', lowered, '-o', obj], out / (name + '-unit-codegen' + '.log.gz'), label=name + '-unit-codegen')
        assert body(whole, name) == body(ELF(obj, machine=247), name), name
    if args.before:
        previous = run([args.before.resolve(), work / 'lowered.bc', '-o', work / 'before.o'], out / ('before' + '.log.gz'), check=False, label='before')
        assert previous.returncode != 0 and any(message in previous.stderr for message in
            [b'unimplemented opcode', b'Cannot select'])
    run([*flags, '-target', 'bpf', '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'bit_count_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'), label='entry')
    run(['llvm-link-18', work / 'split.bc', work / 'entry.bc', '-o', work / 'program.bc'], out / ('link' + '.log.gz'), label='link')
    # Runtime and whole-image paths share the backend's division policy;
    # exercise the real ELF preparation pass without a separate IR rewrite.
    preparation = toolchain.path('elf-prepare.so')
    run(['opt-18', '-load-pass-plugin='+str(preparation), '-passes=ebpfos-component-elf,verify',
         work/'program.bc', '-o', work/'runtime-program.bc'],
        out/('runtime-prepare'+'.log.gz'), label='runtime-prepare')
    for cpu in ['v3', 'v4']:
        run([args.codegen.resolve(), '-mcpu=' + cpu, '-stack-size-section', work / 'runtime-program.bc', '-o', work / (cpu + '.o')], out / ('codegen-' + cpu + '.log.gz'), label='codegen-' + cpu)
    labels = ['v3', 'v4']
    if args.direct_signed_ir:
        # Preserve the original C signed quotients, without the x86 Source
        # pass's absolute-value rewrite. This is a target arithmetic control,
        # not a change to the production Source lowering or its v3 fallback.
        run([*flags, '-target', 'bpf', '-emit-llvm', '-c', here/'bit_count_fixture.c',
             '-o', work/'direct-source.bc'], out/'direct-source.log.gz', label='direct-source')
        run(['llvm-link-18', work/'direct-source.bc', work/'entry.bc',
             '-o', work/'direct-program.bc'], out/'direct-link.log.gz', label='direct-link')
        for cpu in ['v3', 'v4']:
            label = 'direct-'+cpu
            run([args.codegen.resolve(), '-mcpu='+cpu, '-stack-size-section',
                 work/'direct-program.bc', '-o', work/(label+'.o')],
                out/(label+'.log.gz'), label=label)
            labels.append(label)
        run([*flags, '-DBIT_COUNT_MIN_SIZE', '-emit-llvm', '-c', fixture,
             '-o', work/'minsize-source.bc'], out/'minsize-source.log.gz', label='minsize-source')
        run(['opt-18', '-load-pass-plugin='+str(lowering), '-passes=p-x86-lower,verify',
             work/'minsize-source.bc', '-o', work/'minsize-lowered.bc'],
            out/'minsize-lower.log.gz', label='minsize-lower')
        run(['llvm-link-18',work/'minsize-lowered.bc',work/'entry.bc','-o',work/'minsize-program.bc'],
            out/'minsize-link.log.gz',label='minsize-link')
        run(['opt-18','-load-pass-plugin='+str(preparation),'-passes=ebpfos-component-elf,verify',
             work/'minsize-program.bc','-o',work/'minsize-runtime-program.bc'],
            out/'minsize-runtime-prepare.log.gz',label='minsize-runtime-prepare')
        for cpu in ['v3','v4']:
            label='minsize-'+cpu
            run([args.codegen.resolve(),'-mcpu='+cpu,'-stack-size-section',
                 work/'minsize-runtime-program.bc','-o',work/(label+'.o')],
                out/(label+'.log.gz'),label=label)
            labels.append(label)
    run([*flags, '-c', here / 'bit_count_fixture.c', '-o', work / 'native.o'], out / ('native' + '.log.gz'), label='native')
    run(['clang++-18', '-O2', '-static', toolchain.path('guest-tools-componentizer-whole_kernel-bit_count_driver.o'), work / 'native.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'), label='driver')
    guest(work / 'guest', out, args.image.resolve(),
        {'driver': work / 'driver', **{label+'.o':work/(label+'.o') for label in labels}},
        '/driver '+' '.join('/'+label+'.o' for label in labels)+
        ' /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
        'bit-counts', memory_mib=1024, timeout_seconds=180)
    raw = out / 'bit-counts'
    branch_names = ('mask32_immediate', 'mask32_register', 'mask64_immediate', 'mask64_register')
    forms = []
    for label in labels:
        image = ELF(work/(label+'.o'), machine=247)
        for _, name, section, start, size in image.functions():
            if name in branch_names:
                words = list(instruction_words(image.sections[section].data[start:start+size]))
                forms.append(dict(program=label, function=name, slots=size//8,
                    bit_tests=sum(word[0] in (0x45,0x4d,0x46,0x4e) for _,word in words),
                    bitwise_ands=sum(word[0] in (0x54,0x5c,0x57,0x5f) for _,word in words)))
    (out/'branch-forms.json').write_text(json.dumps(forms, indent=2)+'\n')
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == len(labels) and all(r['comparisons'] == '4096' and r['errors'] == '0' for r in rows)
    functions = ['clz32_zero', 'ctz32_zero', 'clz64_zero', 'ctz64_zero',
                 'clz32_nonzero', 'ctz32_nonzero', 'clz64_nonzero', 'ctz64_nonzero', 'pop32', 'pop64',
                 'div32_5', 'div32_7', 'div32_high', 'sdiv32_5', 'sdiv32_neg7', 'rem32_5', 'srem32_5',
                 'div32_chain7', 'div32_chain19', 'shrink64', 'shrink32', *branch_names]
    for label in labels:
        log = gzip.decompress((raw / (label + '.verifier.gz')).read_bytes()).decode()
        for name in functions:
            assert log.count('Validating ' + name + '()') == 1
            assert "('" + name + "') is safe for any args that match its prototype" in log
        assert 'relies on verifier option' not in log
