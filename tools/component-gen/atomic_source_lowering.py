"""Authenticate exact source atomic operations; LLVM proves operand relationships."""
import hashlib
import re

ATTRIBUTE = 'ebpfos.source.atomic'
PREFIX = r'.pushsection .smp_locks,\22a\22\0A.balign 4\0A.long 671f - .\0A.popsection\0A671:\0A\09lock '
CONTRACTS = {
    'add64': ('addq $1, $0', '=*m,er,*m,~{memory},~{dirflag},~{fpsr},~{flags}', 'void(ptr,i64,ptr)', 64),
    'subzero64': ('subq $2, $0', '=*m,={@cce},er,*m,~{memory},~{dirflag},~{fpsr},~{flags}', 'i8(ptr,i64,ptr)', 64),
    'xadd32': ('xaddl $0, $1', '=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}', 'i32(ptr,i32,ptr)', 32),
    'cmpxchg64': ('cmpxchgq $3, $1', '={@ccz},=*m,={ax},r,*m,2,~{memory},~{dirflag},~{fpsr},~{flags}', 'sret:{ i8, i64 }(ptr,i64,ptr,i64)', 64),
}


def annotate_accesses(text, providers):
    if ATTRIBUTE in text:
        raise ValueError('reserved source atomic annotation already exists')
    annotations = {}
    for provider in providers:
        d = provider.get('semantic_descriptor', {})
        if provider.get('provider_kind') != 'verified-koperation-leaf' or d.get('abi') != 'direct' or d.get('qualifiers') != 'sideeffect':
            continue
        if any(d.get(k + '_sha256') != 'sha256:' + hashlib.sha256(d.get(k, '').encode()).hexdigest() for k in ('template', 'constraints')):
            continue
        for mode, (operation, constraints, signature, bits) in CONTRACTS.items():
            args = d.get('arguments', [])
            if (d.get('template') != PREFIX + operation or d.get('constraints') != constraints or d.get('signature') != signature or len(args) != (4 if mode == 'cmpxchg64' else 3)):
                continue
            if any(args[i].get('type') != 'ptr' or args[i].get('llvm_prefix') != f'ptr elementtype(i{bits})' or args[i].get('value_kind') != 'dynamic' for i in (0, 2)):
                continue
            if any(args[i].get('type') != f'i{bits}' for i in range(1, len(args), 2)):
                continue
            annotations[provider['symbol']] = mode
    output = []
    for line in text.splitlines():
        match = re.match(r'^(?:define|declare)\b.*?@([\w.$-]+)\(', line)
        if match and match[1] in annotations:
            attr = f' "{ATTRIBUTE}"="{annotations[match[1]]}"'
            line = line.rstrip()[:-1] + attr + ' {' if line.rstrip().endswith('{') else line + attr
        output.append(line)
    return '\n'.join(output) + '\n'
