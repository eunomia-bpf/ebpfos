#!/usr/bin/env python3
"""Original finite index ranges describe checked read-only argument regions."""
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
word masked(const void *,word);
word joined(const void *,word);
word forward_masked(const void *p,word index) { return masked((const word *)p+1,index); }
word forward_joined(const void *p,word choose) { return joined((const word *)p+1,choose); }
word masked(const void *p,word index) { return ((const volatile word *)p)[index&3]; }
word joined(const void *p,word choose) {
 const volatile word *q=choose ? p : (const word *)p+3;
 return *q;
}
word guarded(const void *p __attribute__((btf_decl_tag("arg:nonnull"))),word index) {
 return index<4 ? ((const volatile word *)p)[index] : 9;
}
word nullable(const void *p __attribute__((btf_decl_tag("arg:readonly"))),word index) {
 return p ? ((const volatile word *)p)[index&3] : 9;
}
word loop(const void *p) {
 word result=0;const volatile word *cursor=p;
 for(word i=0;i<4;++i)result+=*cursor++;
 return result;
}
word unknown(const void *p,word index) { return ((const volatile word *)p)[index]; }
word negative(const void *p) { return ((const volatile word *)p)[-1]; }
word foreign(const void *p,const void *other,word choose) {
 return *(const volatile word *)(choose ? p : other);
}
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--readonly',action='store_true')
    args=parser.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    def run(name,argv,env=None):
        result=subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True)
        (out/(name+'.log')).write_text(result.stdout+result.stderr)
        result.check_returncode();return result.stdout
    run = partial(run_logged, text=True, compress=False)
    text=SOURCE
    if args.readonly:
        for name in ('masked','joined','loop','unknown','negative','foreign'):
            text=text.replace('word '+name+'(const void *p',
                'word '+name+'(const void *p __attribute__((btf_decl_tag("arg:readonly")))')
    source=out/'source.c';source.write_text(text)
    run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fno-unroll-loops', '-fno-delete-null-pointer-checks', '-emit-llvm', '-c', source, '-o', out / 'source.bc'], out / ('source' + '.log'), label='source', env=None).stdout
    run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', out / 'source.bc', '-o', out / 'plain.o'], out / ('plain' + '.log'), label='plain', env=None).stdout
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((out/'plain.o').resolve()))
    previous=out/'source.bc';contracts=[]
    for label in ('once','twice'):
        revised=out/(label+'.bc');obj=out/(label+'.o')
        run(['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()), '-passes=ebpfos-btf-call-types,verify', previous, '-o', revised], out / (label + '.log'), label=label, env=env).stdout
        run(['llvm-diff-18', out / 'source.bc', revised], out / (label + '-body' + '.log'), label=label + '-body', env=None).stdout
        run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', revised, '-o', obj], out / (label + '-object' + '.log'), label=label + '-object', env=None).stdout
        types=btf_types(obj);found={}
        for name in ('forward_masked','forward_joined','masked','joined','guarded','nullable','loop','unknown','negative','foreign'):
            identity=next(i for i,t in types.items() if t['kind']==12 and t['name']==name)
            prototype=types[types[identity]['target']]
            pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
            tags={t['name'] for t in types.values() if t['kind']==17 and t['target']==identity and
                struct.unpack('<i',t['payload'])[0]==0}
            if name in ('unknown','negative','foreign'):
                assert 'arg:nonnull' not in tags and ('arg:readonly' in tags)==args.readonly,(name,tags)
                target=pointer['target']
                while target and types[target]['kind'] in (8,9,10,11,18):target=types[target]['target']
                assert pointer['kind']==2 and target==0,(name,pointer)
            else:
                extent=storage_size(types,pointer['target'])
                assert pointer['kind']==2 and extent==(40 if name.startswith('forward_') else 32),(name,extent)
                assert tags==({'arg:readonly'} if name=='nullable' else {'arg:nonnull','arg:readonly'}),(name,tags)
                found[name]=(extent,tags)
        contracts.append(found);previous=revised
    assert contracts[0]==contracts[1]

if __name__=='__main__':main()
