#!/usr/bin/env python3
"""Decoded fixed-width atomics retain scalar writer contracts after lifting."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE = r'''
struct record { unsigned count; void *link; };
struct bank { unsigned counts[4]; void *link; };
struct enclosing { unsigned long prefix[2]; struct record node; unsigned count; };
struct zero { struct record node; unsigned count; };
struct frozen_enclosing { unsigned long prefix[2]; struct record node; const unsigned count; };
struct __attribute__((btf_decl_tag("owner"))) owned { unsigned count; };
#define ADD(p,n) __asm__ volatile("lock xaddl %0,%1" : "+r"(n), "+m"(*(p)) : : "memory", "cc")
unsigned scalar(unsigned *p,unsigned n) { ADD(p,n); return n; }
unsigned record(struct record *p,unsigned n) { ADD(&p->count,n); return n; }
unsigned array(unsigned *p,unsigned n) { ADD(&p[2],n); return n; }
unsigned indexed(struct bank *p,unsigned n) { ADD(&p->counts[n&3],n); return n; }
unsigned enclosed(struct record *p,unsigned n) { struct enclosing *v=(void *)((char *)p-__builtin_offsetof(struct enclosing,node)); ADD(&v->count,n); return n; }
unsigned zero_enclosed(struct record *p,unsigned n) { struct zero *v=(void *)p; ADD(&v->count,n); return n; }
unsigned optional_enclosed(struct record *p,unsigned n) { if(!p)return n; struct enclosing *v=(void *)((char *)p-__builtin_offsetof(struct enclosing,node)); ADD(&v->count,n); return n; }
unsigned preceding_enclosed(struct record *p,unsigned n) { struct enclosing *v=(void *)((char *)p-__builtin_offsetof(struct enclosing,node)); ADD((unsigned *)&v->prefix[0],n); return n; }
unsigned frozen_enclosed(struct record *p,unsigned n) { struct frozen_enclosing *v=(void *)((char *)p-__builtin_offsetof(struct frozen_enclosing,node)); ADD((unsigned *)&v->count,n); return n; }
unsigned long wide(unsigned long *p,unsigned long n) { __asm__ volatile("lock xaddq %0,%1" : "+r"(n), "+m"(*p) : : "memory", "cc"); return n; }
unsigned nullable(struct record *p,unsigned n) { if(!p)return n; ADD(&p->count,n); return n; }
unsigned frozen(const struct record *p,unsigned n) { ADD((unsigned *)&p->count,n); return n; }
unsigned owned(struct owned *p,unsigned n) { ADD(&p->count,n); return n; }
unsigned pointer_slot(struct record *p,unsigned n) { ADD((unsigned *)&p->link,n); return n; }
unsigned outside(struct record *p,unsigned n) { ADD((unsigned *)((char *)p+32),n); return n; }
extern void escape(struct record *);
unsigned escaping(struct record *p,unsigned n) { ADD(&p->count,n); escape(p); return n; }
unsigned optional(unsigned *p __attribute__((btf_decl_tag("arg:untrusted"))),unsigned n) { ADD(p,n); return n; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    for name in ('instruction-plugin','operation-plugin','type-plugin','btf','out'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,text=True,env=env)
        commands.append(dict(argv=argv,returncode=result.returncode))
        (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (out/(label+'.log')).write_text(result.stdout+result.stderr)
        result.check_returncode();return result.stdout
    (out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks',
        '-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    # Binding is installed by the existing production pass, not by this test.
    (out/'table.tsv').write_text('')
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()),P_X86_TABLE=str(out/'table.tsv'))
    run('lift',['opt-18','-load-pass-plugin='+str(a.operation_plugin.resolve()),
        '-load-pass-plugin='+str(a.instruction_plugin.resolve()),
        '-passes=ebpfos-koperation-bindings,p-x86-lower,verify',out/'source.bc','-o',out/'lifted.bc'],env)
    lifted=run('lifted-ir',['llvm-dis-18',out/'lifted.bc','-o','-'])
    assert lifted.count('!ebpfos.koperation.memory !')==17
    (out/'image.c').write_text('unsigned unrelated(unsigned n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',out/'image.c','-o',out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str(out/'image.o'))
    for before,after in [('lifted','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.type_plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',out/(before+'.bc'),'-o',out/(after+'.bc')],env)
    for name in ('lifted','typed','twice'):
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/(name+'.bc'),'-o',out/(name+'.o')])
    types=btf_types(out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    for name in ('scalar','record','array','indexed','wide','enclosed','zero_enclosed'):
        assert (functions[name],'arg:nonnull',0) in tags,name
    for name,extent in [('enclosed',24),('zero_enclosed',24)]:
        prototype=types[types[functions[name]]['target']]
        pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
        storage=types[pointer['target']]
        assert storage['kind']==3 and struct.unpack('<III',storage['payload'])[2]==extent,(name,storage)
    for name in ('nullable','frozen','owned','pointer_slot','outside','escaping','optional',
                 'optional_enclosed','preceding_enclosed','frozen_enclosed'):
        assert (functions[name],'arg:nonnull',0) not in tags,name
    before=sections((out/'lifted.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((out/'twice.o').read_bytes())[1]['.BTF'][1]
    run('instructions',['llvm-diff-18',out/'lifted.bc',out/'typed.bc'])
    print('native atomic writer contracts: 7 positive including enclosing views, 10 excluded; instructions unchanged; repeat pass stable')

if __name__=='__main__':main()
