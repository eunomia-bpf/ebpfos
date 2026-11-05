#!/usr/bin/env python3
"""Whole-image caller facts and scalar byte profiles settle in one emission."""
from functools import partial
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.common import run_logged
import argparse
import os
from pathlib import Path
import struct
import subprocess

from tools.aot.elf import btf_types
from tests.compiler.btf import storage_size

SOURCE=r'''
typedef unsigned long word;
const word pairs[4]={7,5,9,11};
__attribute__((noinline)) word read_pair(const word *p) {
 return *(const volatile word *)p+*(const volatile word *)(p+1);
}
word select_pair(unsigned take) { return read_pair(take ? pairs : pairs+2); }
__attribute__((noinline)) word read_erased(const void *p) {
 return *(const volatile word *)p;
}
word select_erased(unsigned take) { return read_erased(take ? pairs : pairs+2); }
word optional_pair(const word *p) { return p ? *p+*(p+1) : 9; }
word conditional_pair(const word *p,unsigned enabled) { return enabled ? *p+*(p+1) : 9; }
word probe_pair(const word *p __attribute__((btf_decl_tag("arg:untrusted")))) {
 return *(const volatile word *)p+*(const volatile word *)(p+1);
}
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--source-only',action='store_true')
    parser.add_argument('--forwarded',action='store_true')
    parser.add_argument('--nonnull',action='store_true')
    parser.add_argument('--readonly',action='store_true')
    args=parser.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    def run(name,argv,env=None):
        result=subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True)
        (out/(name+'.log')).write_text(result.stdout+result.stderr)
        result.check_returncode()
        return result.stdout
    run = partial(run_logged, text=True, compress=False)
    forwarded=r'''
typedef unsigned long word;
word read_pair(const word *p);
__attribute__((noinline)) word forward(const void *p) { return read_pair(p); }
__attribute__((noinline)) word forward_offset(const void *p) { return forward((const word *)p+1); }
__attribute__((noinline)) word forward_outer(const void *p) { return forward_offset(p); }
word optional_forward(const void *p) { return p ? forward(p) : 9; }
'''
    text=(forwarded if args.forwarded else '')+SOURCE
    if args.nonnull or args.readonly:
        tag=(' __attribute__((btf_decl_tag("arg:nonnull")))' if args.nonnull else '')
        if args.readonly:tag+=' __attribute__((btf_decl_tag("arg:readonly")))'
        text=text.replace('word read_pair(const word *p) {','word read_pair(const word *p'+tag+') {')
        text=text.replace('word read_erased(const void *p) {','word read_erased(const void *p'+tag+') {')
        if args.nonnull:text+='\nword nonnull_conditional(const void *p'+tag+',unsigned enabled) { return enabled ? *(const volatile word *)p : 9; }\n'
    if args.readonly:
        text+='\nword nullable_read(const void *p __attribute__((btf_decl_tag("arg:readonly")))) { return p ? *(const volatile word *)p : 9; }\n'
    source=out/'source.c';source.write_text(text)
    run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', source, '-o', out / 'source.bc'], out / ('source' + '.log'), label='source', env=None).stdout
    run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'source.bc', '-o', out / 'plain.o'], out / ('plain' + '.log'), label='plain', env=None).stdout
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((out/'plain.o').resolve()))
    opt=['opt-18','-load-pass-plugin='+str(args.plugin.resolve())]
    passes='-passes='+('' if args.source_only else 'ebpfos-closed-image-nonnull,')+'ebpfos-btf-call-types,verify'
    run([*opt, passes, out / 'source.bc', '-o', out / 'once.bc'], out / ('whole-image' + '.log'), label='whole-image', env=env).stdout
    run([*opt, '-passes=ebpfos-btf-call-types,verify', out / 'once.bc', '-o', out / 'twice.bc'], out / ('repeat' + '.log'), label='repeat', env=env).stdout
    run([*opt, '-passes=ebpfos-closed-image-nonnull,ebpfos-btf-call-types,verify', out / 'twice.bc', '-o', out / 'again.bc'], out / ('repeat-image' + '.log'), label='repeat-image', env=env).stdout
    expected={'read_pair':16,'read_erased':8}
    if args.forwarded:expected.update(forward=16,forward_offset=24,forward_outer=24)
    if args.nonnull:expected['nonnull_conditional']=8
    contracts={name:[] for name in expected}
    for label in ('once','twice','again'):
        run(['llvm-diff-18', out / 'source.bc', out / (label + '.bc')], out / (label + '-body' + '.log'), label=label + '-body', env=None).stdout
        if args.nonnull:
            ir=run(['llvm-dis-18', out / (label + '.bc'), '-o', '-'], out / (label + '-ir' + '.log'), label=label + '-ir', env=None).stdout
            for name in ('read_pair','read_erased','nonnull_conditional'):
                definition=next(line for line in ir.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
                assert '"ebpfos.inferred.memory.contract"' not in definition,definition
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / (label + '.bc'), '-o', out / (label + '.o')], out / (label + '-object' + '.log'), label=label + '-object', env=None).stdout
        types=btf_types(out/(label+'.o'))
        for name,extent in expected.items():
            identity=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
            prototype=types[types[identity]['target']]
            pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
            assert pointer['kind']==2 and storage_size(types,pointer['target'])==extent
            contracts[name].append({t['name'] for t in types.values() if t['kind']==17 and
                t['target']==identity and struct.unpack('<i',t['payload'])[0]==0})
        excluded=['optional_pair','conditional_pair','probe_pair']
        if args.forwarded:excluded.append('optional_forward')
        for name in excluded:
            identity=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
            tags={t['name'] for t in types.values() if t['kind']==17 and
                t['target']==identity and struct.unpack('<i',t['payload'])[0]==0}
            assert 'arg:readonly' not in tags and 'arg:nonnull' not in tags,(name,tags)
        if args.readonly:
            identity=next(i for i,t in types.items() if t['kind']==12 and t['name']=='nullable_read')
            tags={t['name'] for t in types.values() if t['kind']==17 and t['target']==identity and
                struct.unpack('<i',t['payload'])[0]==0}
            assert tags=={'arg:readonly'},tags
    for values in contracts.values():
        assert values[0]==values[1]==values[2],contracts
        assert values[0]=={'arg:nonnull','arg:readonly'},contracts

if __name__=='__main__':main()
