#!/usr/bin/env python3
"""Compiler diagnostics for source DF facts; no Linux/KVM coverage claim."""
import argparse
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CALL = ('%result = call i64 asm sideeffect "call saved_call", '
        '"={ax},{di},~{cx},~{dx},~{si},~{r8},~{r9},~{r10},~{r11},~{memory},~{dirflag},~{flags}"(i64 %seed)\n'
        'ret i64 %result\n')


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--lifter', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, expected=0):
        argv = list(map(str, argv))
        with (out / (label + '.log')).open('w') as log:
            status = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT).returncode
        commands.append({'label': label, 'argv': argv, 'returncode': status})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert status == expected, (label, status, (out / (label + '.log')).read_text())

    run('assemble', ['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
        HERE / 'fixtures/asm_calls.S', '-o', out / 'calls.o'])
    run('effect-ir', ['clang-18', '-O2', '-fPIC', '-emit-llvm', '-c',
        HERE / 'fixtures/asm_call_effect.c', '-o', out / 'effect.bc'])
    (out / 'symbols.txt').write_text('saved_call\n')

    def asm(text):
        return 'call void asm sideeffect "' + text + '", "~{dirflag},~{flags}"()\n'

    def caller(body, convention='', attributes='', name='caller'):
        return ('define ' + convention + 'i64 @' + name + '(i64 %seed) ' + attributes +
                ' {\nentry:\n' + body + '}\n')

    cases = [
        ('c-entry', caller(CALL), True),
        ('empty-clobber', caller(asm('') + CALL), True),
        ('set', caller(asm('std') + CALL), False),
        ('set-clear', caller(asm('std') + asm('cld') + CALL), True),
        ('pop-flags', caller(asm('popfq') + CALL), False),
        ('unknown-clear', caller(asm('popfq') + asm('cld') + CALL), True),
        ('unknown-c-call', caller(asm('popfq') + 'call void @call_effect()\n' + CALL), False),
        ('c-call', caller('call void @call_effect()\n' + CALL), True),
        ('custom-entry', caller(CALL, 'fastcc '), False),
        ('naked-entry', caller(CALL, attributes='naked'), False),
        ('register-entry', caller(CALL, attributes='"ebpfos.asm.register-abi"'), False),
        ('register-callee', caller('call void @register_callee()\n' + CALL) +
            'declare void @register_callee() "ebpfos.asm.register-abi"\n', False),
        ('write-flags', caller('call void @llvm.write_register.i64(metadata !0, i64 %seed)\n' + CALL) +
            'declare void @llvm.write_register.i64(metadata, i64)\n!0 = !{!"rflags"}\n', False),
        ('read-stack', caller('%sp = call i64 @llvm.read_register.i64(metadata !0)\n' + CALL) +
            'declare i64 @llvm.read_register.i64(metadata)\n!0 = !{!"rsp"}\n', True),
        ('metadata', caller(asm('.pushsection .discard; .popsection') + CALL), False),
        ('partial-parse', caller(asm('cld; ebpfos_unknown_opcode') + CALL), False),
        ('asm-branch', caller(asm('jmp 1f; 1: cld') + CALL), False),
        ('multi-call', caller(CALL.replace('call saved_call', 'std; call saved_call; cld')), False),
        ('branch-set', caller('%choose = icmp eq i64 %seed, 0\nbr i1 %choose, label %left, label %right\nleft:\n' + asm('std') +
            'br label %join\nright:\nbr label %join\njoin:\n' + CALL), False),
        ('branch-clear', caller('%choose = icmp eq i64 %seed, 0\nbr i1 %choose, label %left, label %right\nleft:\n' + asm('cld') +
            'br label %join\nright:\nbr label %join\njoin:\n' + CALL), True),
        ('loop-set', caller('br label %loop\nloop:\n' + asm('std') +
            'br i1 false, label %loop, label %exit\nexit:\n' + CALL), False),
        ('loop-backedge', caller('br label %loop\nloop:\n' + CALL.split('ret i64')[0] + asm('std') +
            '%again = icmp eq i64 %seed, 0\nbr i1 %again, label %loop, label %exit\nexit:\nret i64 %result\n'), False),
        ('loop-clear-backedge', caller('br label %loop\nloop:\n' + CALL.split('ret i64')[0] + asm('cld') +
            '%again = icmp eq i64 %seed, 0\nbr i1 %again, label %loop, label %exit\nexit:\nret i64 %result\n'), True),
        ('unreachable-set', caller('br label %join\ndead:\n' + asm('std') +
            'br label %join\njoin:\n' + CALL), True),
        ('mixed-callers', caller(CALL) + caller(asm('std') + CALL, name='other'), False),
        ('arithmetic', caller(asm('incq %gs:0; decq %gs:0; lock; cmpxchgq %rax,(%rdi)') + CALL), True),
        ('bound-memory', caller('call void asm sideeffect "incl $0", "*m,~{dirflag},~{flags}"'
            '(ptr elementtype(i32) @counter)\n' + CALL) + '@counter = global i32 0\n', True),
        ('alternate-dialect', caller('call void asm sideeffect inteldialect "cld", "~{dirflag}"()\n' + CALL), False),
    ]
    results = {}
    for name, source, success in cases:
        (out / (name + '.ll')).write_text('target triple = "x86_64-pc-linux-gnu"\n' +
            'declare void @call_effect()\n' + source)
        run(name + '-ir', ['llvm-as-18', out / (name + '.ll'), '-o', out / (name + '-caller.bc')])
        run(name + '-link', ['llvm-link-18', out / (name + '-caller.bc'), out / 'effect.bc',
            '-o', out / (name + '-input.bc')])
        run(name + '-lift', [args.lifter.resolve(), out / (name + '-input.bc'), out / 'calls.o',
            out / 'symbols.txt', out / (name + '.bc'), out / (name + '.json'), '--no-inline'],
            0 if success else 3)
        run(name + '-verify', ['opt-18', '-passes=verify', '-disable-output', out / (name + '.bc')])
        record = json.loads((out / (name + '.json')).read_text())['functions'][0]
        assert record['lifted'] == success and record['direction_flag_clear_on_entry'] == success, record
        if not success:
            assert 'direction flag' in record['failure'], record
            assert record['rebound_single_call_sites'] == 0, record
        else:
            run(name + '-dis', ['llvm-dis-18', out / (name + '.bc'), '-o', out / (name + '-output.ll')])
            lowered = (out / (name + '-output.ll')).read_text()
            assert 'call i64 @saved_call(i64 %seed)' in lowered, lowered
            assert 'call void @call_effect()' in lowered, lowered
        results[name] = record
    summary = {'compiler_controls': results, 'stock_admission_attempted': False,
               'kvm_execution_attempted': False, 'new_linux_admitted_functions': 0}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PASS:', len(cases), 'source direction-flag controls')


if __name__ == '__main__':
    main()
