from tests.compiler.ir import assert_same_ir
from tests.compiler.btf import storage_size
#!/usr/bin/env python3
"""KOperation reads must retain their bounded input ABI and reject escapes."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--assembly', type=Path)
    parser.add_argument('--bindings', type=Path)
    parser.add_argument('--image-btf', type=Path)
    args = parser.parse_args()
    if any((args.assembly,args.bindings,args.image_btf)) and not all((args.assembly,args.bindings,args.image_btf)):
        parser.error('MC controls require --assembly, --bindings and --image-btf together')
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True, env=env)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, returncode=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    variants = ('bounded', 'scalar', 'aggregate', 'writer', 'pointer_clobber', 'scalar_clobber',
                'pointer_result', 'unknown', 'wrong_operand', 'wrong_size', 'plain_asm',
                'escaped_input', 'stored_input')
    source = ''.join('unsigned long ' + name + '(' +
                     ('const unsigned long *p' if name == 'bounded' else 'const void *p') + ') '
                     '{return *(const volatile unsigned long *)p;}\n'
                     for name in variants)
    (args.out / 'source.c').write_text(source)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                   args.out / 'source.c', '-o', args.out / 'source.bc'])
    text = run('source-ir', ['llvm-dis-18', args.out / 'source.bc', '-o', '-'])
    # Host IR controls retain source debug types and the production tied-register
    # shape. They do not execute a fabricated operation or claim L1 admission.
    text = re.sub(r'\b(?:nocapture|readonly)\b|memory\([^\n)]*\)', '', text)
    metadata = {
        'read': '!9000 = !{i32 101}\n!9001 = !{i32 0, i32 8, i1 false}\n',
        'write': '!9002 = !{i32 0, i32 8, i1 true}\n',
        'wrong': '!9003 = !{i32 1, i32 8, i1 false}\n',
        'size': '!9004 = !{i32 0, i32 3, i1 false}\n'}

    def replace(match):
        header, old = match.group(1), match.group(2)
        name = re.search(r'@([^(]+)', header)[1]
        debug = next(line for line in old.splitlines() if '@llvm.dbg.value' in line)
        result_type = 'i64' if name == 'scalar' else '{ i64, ptr, i64 }'
        if name == 'pointer_result':
            result_type = '{ ptr, ptr }'
        constraints = '=r,r' if name == 'scalar' else '=r,=r,=r,r'
        if name == 'pointer_result':
            constraints = '=r,=r,r'
        descriptor = {'writer': '!9002', 'wrong_operand': '!9003',
                      'wrong_size': '!9004'}.get(name, '!9001')
        tags = '' if name == 'plain_asm' else ', !ebpfos.koperation.func !9000'
        if name not in ('unknown', 'plain_asm'):
            tags += ', !ebpfos.koperation.memory ' + descriptor
        call = f'  %kop = call {result_type} asm sideeffect "", "{constraints}"(ptr %0){tags}\n'
        body = debug + '\n' + call
        if name == 'scalar':
            body += '  ret i64 %kop\n'
        elif name in ('pointer_clobber', 'pointer_result'):
            index = 1 if name == 'pointer_clobber' else 0
            body += (f'  %pointer = extractvalue {result_type} %kop, {index}\n'
                     '  %address = ptrtoint ptr %pointer to i64\n  ret i64 %address\n')
        else:
            index = 2 if name == 'scalar_clobber' else 0
            body += f'  %value = extractvalue {result_type} %kop, {index}\n'
            if name == 'escaped_input':
                body += '  store ptr %0, ptr @saved\n'
            if name == 'stored_input':
                body += '  store i64 %value, ptr %0\n'
            body += '  ret i64 %value\n'
        return header + '{\n' + body + '}'

    text = re.sub(r'(^define[^\n]*?)\{\n(.*?)^}', replace, text, flags=re.M | re.S)
    text += '\n@saved = global ptr null\n' + ''.join(metadata.values())
    (args.out / 'input.ll').write_text(text)
    run('input', ['llvm-as-18', args.out / 'input.ll', '-o', args.out / 'input.bc'])
    run('before', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                   args.out / 'input.bc', '-o', args.out / 'before.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((args.out / 'before.o').resolve())}
    lower = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
             '-passes=ebpfos-btf-call-types,verify']
    first = json.loads(run('types', [*lower, args.out / 'input.bc', '-o', args.out / 'typed.bc'], env))
    second = json.loads(run('repeat', [*lower, args.out / 'typed.bc', '-o', args.out / 'twice.bc'], env))
    # Per-function BTF and body assertions below define the contract; totals can grow.
    assert second['call_parameters'] == 0, second
    assert assert_same_ir(args.out / 'typed.bc', args.out / 'twice.bc') is None
    run('unchanged-instructions', ['llvm-diff-18', args.out / 'input.bc', args.out / 'typed.bc'])
    run('after', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                  args.out / 'typed.bc', '-o', args.out / 'after.o'])
    types = btf_types(args.out / 'after.o')
    functions = {t['name']: i for i, t in types.items() if t['kind'] == 12}
    tagged = {t['target'] for t in types.values() if t['kind'] == 17 and
              t['name'] == 'arg:untrusted' and struct.unpack('<i', t['payload'])[0] == 0}
    assert not any(identity in tagged for identity in functions.values())
    prototype = types[types[functions['bounded']]['target']]
    pointer = types[struct.unpack_from('<II', prototype['payload'])[1]]
    assert pointer['kind'] == 2
    pointee = types[pointer['target']]
    while pointee['kind'] in (8, 9, 10, 11):
        pointee = types[pointee['target']]
    assert storage_size(types, pointer['target']) == 8
    before, after = [sections((args.out / (name + '.o')).read_bytes())[1] for name in ('before', 'after')]
    assert all(payload == after[name][1] for name, (header, payload) in before.items() if header[2] & 4)
    summary = dict(bounded_input_bytes=8, void_inputs_not_promoted=2, excluded=10,
                   idempotent=True, instructions_unchanged=True,
                   executable_bytes_unchanged=True, stock_admission_claim=False)
    if args.assembly:
        # Also check the actual MC-produced operand and tied-output metadata,
        # rather than only the deliberately fabricated shapes above. Read
        # effects alone cannot erase the callee's eight-byte input footprint.
        assembly = r'''__asm__ volatile("1: mov %1,%0\n2:\n"
            ".pushsection __ex_table,\"a\"\n.balign 4\n"
            ".long (1b)-.\n.long (2b)-.\n.long 20\n.popsection\n"
            : "=r"(value) : "m"(*(const unsigned long *)p));'''
        source = ''.join('unsigned long '+name+'('+pointer+'p) {\n'
                         'if (!p) return 13; unsigned long value;\n'+assembly+'\nreturn value;}\n'
                         for name,pointer in (('mc_bounded','const unsigned long *'),
                                              ('mc_void','const void *')))
        (args.out/'mc.c').write_text(source)
        run('mc-source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',
                         args.out/'mc.c','-o',args.out/'mc.bc'])
        run('mc-lift',['opt-18','-load-pass-plugin='+str(args.assembly.resolve()),
                       '-load-pass-plugin='+str(args.bindings.resolve()),
                       '-passes=ebpfos-koperation-bindings,p-x86-lower,verify',args.out/'mc.bc',
                       '-o',args.out/'mc-lifted.bc'],dict(os.environ,EBPFOS_TYPE_BTF=str(args.image_btf.resolve())))
        text=run('mc-lifted-ir',['llvm-dis-18',args.out/'mc-lifted.bc','-o','-'])
        assert text.count('!ebpfos.koperation.memory !')==2
        assert text.count('!ebpfos.koperation.func !')==2
        run('mc-before',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                         args.out/'mc-lifted.bc','-o',args.out/'mc-before.o'])
        run('mc-types',[*lower,args.out/'mc-lifted.bc','-o',args.out/'mc-typed.bc'],
            dict(os.environ,EBPFOS_TYPE_BTF=str((args.out/'mc-before.o').resolve())))
        run('mc-unchanged',['llvm-diff-18',args.out/'mc-lifted.bc',args.out/'mc-typed.bc'])
        run('mc-after',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                        args.out/'mc-typed.bc','-o',args.out/'mc-after.o'])
        types=btf_types(args.out/'mc-after.o')
        functions={t['name']:i for i,t in types.items() if t['kind']==12}
        tagged={t['target'] for t in types.values() if t['kind']==17 and t['name']=='arg:untrusted'}
        assert not any(identity in tagged for identity in functions.values())
        prototype=types[types[functions['mc_bounded']]['target']]
        pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
        assert pointer['kind']==2
        pointee=types[pointer['target']]
        while pointee['kind'] in (8,9,10,11):pointee=types[pointee['target']]
        assert pointee['kind']==1 and pointee['target']==8
        before,after=[sections((args.out/name).read_bytes())[1] for name in ('mc-before.o','mc-after.o')]
        assert all(payload==after[name][1] for name,(header,payload) in before.items() if header[2]&4)
        summary.update(mc_read_operands=2,mc_bounded_input_bytes=8,mc_void_not_promoted=True)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
