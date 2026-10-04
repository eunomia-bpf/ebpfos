# SPDX-License-Identifier: GPL-2.0-only
"""x86-64 direct-ftrace glue emitted alongside BTF-derived C route stubs."""
import json

HEADERS = [
    '#include <linux/ebpfos_function_direct.h>',
    '#include <asm/ibt.h>', '#include <asm/nospec-branch.h>',
    '#include <asm/unwind_hints.h>',
]


def trampoline(number):
    # x86 reserves bit 0 of the direct target for an alternate entry ABI.
    # Alignment is required for the ordinary fentry return-address ABI.
    assembly = [
        '.pushsection .text, "ax", @progbits', '.p2align 4',
        f'.type direct_{number}, @function', f'.globl direct_{number}',
        f'direct_{number}:',
    ]
    lines = [f'unsigned long fallback_begin_{number}, fallback_size_{number};',
             f'extern void direct_{number}(void);', 'asm (']
    lines += [json.dumps(item + '\n') for item in assembly]
    lines += ['ASM_ENDBR']
    # The fentry direct call puts its own return address above the native
    # caller. Preserve all six argument registers and all stack arguments.
    # Calls originating in the native fallback stub resume the source body.
    # Unsigned subtraction rejects callers below the stub by underflow;
    # comparing the offset with its size also rejects the upper endpoint.
    assembly = [
        'movq 8(%rsp), %r10',
        f'subq fallback_begin_{number}(%rip), %r10',
        f'cmpq fallback_size_{number}(%rip), %r10', 'jae 1f',
    ]
    lines += [json.dumps(item + '\n') for item in assembly]
    lines += ['ASM_RET', json.dumps('1: addq $8, %rsp\n'), 'UNWIND_HINT_FUNC',
              json.dumps(f'jmp stub_{number}\n'),
              json.dumps(f'.size direct_{number}, .-direct_{number}\n'),
              json.dumps('.popsection\n'), ');']
    return lines


def registration(symbol, number):
    return '\n'.join([
        '\tunsigned long end;',
        f'\tint error = ebpfos_function_route_register_direct("{symbol}", '
        f'stub_{number}, direct_{number}, &fallback_begin_{number}, '
        f'&end, &route_{number});',
        '\tif (!error)',
        f'\t\tfallback_size_{number} = end - fallback_begin_{number};',
        '\treturn error;',
    ])
