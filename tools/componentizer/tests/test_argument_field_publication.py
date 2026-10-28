from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Source pointer publications impose checked inputs, never stored-value facts."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

SOURCE=r'''
typedef unsigned long word;
struct item { word value; };
struct other { word value; };
struct slot { struct item *pointer; word value; };
struct nested { struct slot slot; };
struct slot permanent_slot;
void explicit_global(struct item *value __attribute__((btf_decl_tag("arg:untrusted")))){permanent_slot.pointer=value;}
void direct(struct slot *out,struct item *value){out->pointer=value;}
void guarded(struct slot *out,struct item *value){if(out)out->pointer=value;}
void nested(struct nested *out,struct item *value){out->slot.pointer=value;}
void self(struct slot *out,struct slot *value){out->value=(word)value;}
void repeat(struct slot *out,struct item *value){out->pointer=value;out->value=1;}
void observed(struct slot *out,struct item *value){out->pointer=value;if(value)out->value=value->value;}
void annotated(struct slot *out,struct item *value __attribute__((btf_decl_tag("arg:untrusted")))){out->pointer=value;}
void wrong_type(struct slot *out,struct other *value){out->pointer=(struct item *)value;}
void interior(struct slot *out,struct item *value){out->pointer=value+1;}
void indexed(struct slot *out,struct item *value,unsigned n){out[n].pointer=value;}
void atomic_slot(struct slot *out,struct item *value){__atomic_store_n(&out->pointer,value,__ATOMIC_RELEASE);}
void scalar_slot(word *out,struct item *value){*out=(word)value;}
void reader(struct slot *out,struct item *value){out->value=value->value;}
'''


def main():
    p=argparse.ArgumentParser(__doc__)
    for n in ('after','out'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    from tools.componentizer.tests.test_abi_frame_types import btf_types
    from tests.compiler.ir import assert_same_ir
    commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(label=label,argv=args,rc=r.returncode))
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode();assert 'ignoring invalid debug info' not in r.stderr
        return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    native=SOURCE.replace('__atomic_store_n(&out->pointer,value,__ATOMIC_RELEASE);','out->pointer=value;')
    (a.out/'native.c').write_text(native)
    run('source',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run('native',['clang-18','-O2','-g','-target','bpf','-c',a.out/'native.c','-o',a.out/'native.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()))
    lower=['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-publication-arguments,verify']
    run('publication',[*lower,a.out/'source.bc','-o',a.out/'after.bc'],env)
    run('body',['llvm-diff-18',a.out/'source.bc',a.out/'after.bc'])
    run('repeat',[*lower,a.out/'after.bc','-o',a.out/'twice.bc'],env)
    assert_same_ir(a.out/'after.bc',a.out/'twice.bc')
    run('emit',['llvm-extract-18','--delete','--func=atomic_slot',a.out/'after.bc','-o',a.out/'emitted.bc'])
    run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'emitted.bc','-o',a.out/'after.o'])
    types=btf_types(a.out/'after.o');names={i:t['name']for i,t in types.items()if t['kind']==12}
    tags={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
    positive={'direct','guarded','nested','repeat','observed'}
    for name in positive:
        assert (name,'arg:trusted',1)in tags,name
        assert (name,'arg:nullable',1)in tags,name
    for name in ('self','annotated','wrong_type','interior','indexed','scalar_slot','reader'):
        assert (name,'arg:trusted',1)not in tags,name
    assert ('annotated','arg:untrusted',1)in tags
    assert ('explicit_global','arg:untrusted',0)in tags
    assert ('explicit_global','arg:trusted',0)not in tags
    # Source annotations remain explicit. Only the separately marked compiler
    # read profile may be strengthened by the publication pass.
    ir=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
    header=next(l for l in ir.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    (a.out/'inferred.ll').write_text(ir.replace(header,header.replace('%0','"ebpfos.inferred.read.object" %0',1)))
    run('inferred',[*lower,a.out/'inferred.ll','-o',a.out/'inferred.bc'],env)
    run('inferred-body',['llvm-diff-18',a.out/'source.bc',a.out/'inferred.bc'])
    inferred=run('inferred-ir',['llvm-dis-18',a.out/'inferred.bc','-o','-'])
    header=next(l for l in inferred.splitlines()if l.startswith('define ')and '@explicit_global('in l)
    assert 'ebpfos.typed.object'in header,header
    print(json.dumps(dict(publication_inputs=len(positive),explicit_annotations_preserved=True,
        source_operations_unchanged=True,idempotent=True,stock_admission_claim=False)))
