#!/usr/bin/env python3
"""Compiler diagnostics for full barriers; no KVM execution claim."""
import argparse
import json
from pathlib import Path
import resource
import struct
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plugin', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def run(label, command, failure=False):
        command = list(map(str, command))
        with (out / (label + '.log')).open('w') as log:
            r = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        commands.append({'label': label, 'argv': command, 'returncode': r.returncode})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if failure:
            assert r.returncode, label
        else:
            r.check_returncode()

    original = (HERE / 'fixtures/hardware_fences.ll').read_text()
    # Keep negative cases separate: unsupported barriers must stay visible.
    supported = original.split('define void @nonzero()')[0]
    (out / 'input.ll').write_text(original)
    (out / 'supported.ll').write_text(supported)
    (out / 'native.ll').write_text(supported.replace('@lift_', '@native_'))
    plugin = args.plugin.resolve()
    opt = ['opt-18', '-load-pass-plugin', plugin]
    run('lift', [*opt, '-passes=ebpfos-hardware-fences,verify', out / 'input.ll', '-S', '-o', out / 'lifted.ll'])
    ir = (out / 'lifted.ll').read_text()
    assert ir.count(' asm ') == 11
    assert ir.count('fence seq_cst') == 3
    assert 'nosync' not in ir and 'memory(none)' not in ir
    run('lower', [*opt, '-passes=ebpfos-bpf-fences,verify', out / 'lifted.ll', '-S', '-o', out / 'lowered.ll'])
    ir = (out / 'lowered.ll').read_text()
    assert ir.count('atomicrmw xchg') == 3
    assert ir.count('alloca i32') == 2
    stack = ir.split('define i64 @lift_stack')[1].split('\n}')[0]
    assert stack.count('alloca i32') == 1 and stack.count('atomicrmw xchg') == 2
    assert ir.count(' asm sideeffect "", "~{memory}"') == 6
    assert 'fence syncscope("singlethread") seq_cst' in ir
    assert all('fence ' + ordering in ir for ordering in ('acquire', 'release', 'acq_rel'))
    run('idempotence', [*opt, '-passes=ebpfos-hardware-fences,ebpfos-bpf-fences,verify', out / 'lowered.ll', '-S', '-o', out / 'twice.ll'])
    assert (out / 'twice.ll').read_text().splitlines()[1:] == ir.splitlines()[1:]
    run('supported-lift', [*opt, '-passes=ebpfos-hardware-fences,verify', out / 'supported.ll', '-o', out / 'fences.bc'])
    run('supported-lower', [*opt, '-passes=ebpfos-bpf-fences,verify', out / 'fences.bc', '-o', out / 'supported.bc'])
    run('native-codegen', ['llc-18', '-filetype=obj', out / 'native.ll', '-o', out / 'native.o'])
    run('lowered-codegen', ['llc-18', '-filetype=obj', out / 'supported.bc', '-o', out / 'lowered.o'])
    run('bpf-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'supported.bc', '-o', out / 'bpf.o'])
    run('disassemble', ['llvm-objdump-18', '-dr', out / 'bpf.o'])
    # LLVM 18's disassembler prints this supported stock opcode as <unknown>.
    # Inspect the original instruction bytes; do not change the object/log.
    run('text', ['llvm-objcopy-18', '--dump-section', '.text=' + str(out / 'text.bin'), out / 'bpf.o', '/dev/null'])
    text = (out / 'text.bin').read_bytes()
    code = [struct.unpack('<BBhi', text[i:i + 8]) for i in range(0, len(text), 8)]
    assert sum(op == 0xc3 and immediate == 0xe1 for op, _, _, immediate in code) == 3
    run('plain-fence-rejection', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'fences.bc', '-o', out / 'unsupported.o'], failure=True)
    run('link', ['clang-18', '-O2', HERE / 'fixtures/hardware_fences_compare.c', out / 'native.o', out / 'lowered.o', '-o', out / 'compare'])
    run('compare', [out / 'compare'])
    summary = {'host_paired_cases': 200000, 'differences': 0, 'unsupported_assembly_forms_retained': 11,
               'weaker_and_singlethread_fences_retained': 4, 'full_order_exchanges': 3,
               'scratch_words': 2, 'shared_scratch_in_multiple_fence_function': True,
               'bpf_codegen': True, 'idempotent': True, 'stock_admission': False, 'kvm_execution': False}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
