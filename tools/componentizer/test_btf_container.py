#!/usr/bin/env python3
"""Measure enclosing-record LLVM recovery and read-only address preservation."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import subprocess
import random
import tempfile
from test_elf_types import sections

ROOT = Path(__file__).resolve().parents[2]
SOURCE = r'''
typedef unsigned long word;
struct opaque;
#ifdef NATIVE_BTF
struct opaque { word state; struct opaque *next; };
word expose_opaque(struct opaque *p) { return p->state; }
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#endif
struct child { word value; struct opaque *other; };
struct parent { word prefix; struct child child; word tail; };
struct front { struct child child; word tail; };
struct farther { struct child child; word extra, tail; };
word expose_parent(struct parent *p) { return p->tail; }
word expose_front(struct front *p) { return p->tail; }
word expose_farther(struct farther *p) { return p->tail; }
static __attribute__((always_inline)) inline word inline_tail(struct parent *p) {
    return p->tail;
}
word via_inline(struct child *c) {
    return inline_tail((void *)((char *)c-__builtin_offsetof(struct parent,child)));
}
word inline_guarded(struct child *c) {
    if (!c) return 123;
    return inline_tail((void *)((char *)c-__builtin_offsetof(struct parent,child)));
}
#ifdef NATIVE_BTF
word parameter_mismatch(struct child *p) { return p->value; }
#else
word parameter_mismatch(struct parent *p) { return p->tail; }
#endif
word ambiguous_view(struct child *c) {
    struct front *p=(void *)c; struct farther *q=(void *)c;
    return p->tail+q->extra;
}
word nonzero(struct child *c) {
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    return p->tail;
}
word zero(struct child *c) { struct front *p=(void *)c; return p->tail; }
word guarded(struct child *c) {
    if (!c) return 123;
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    return p->tail;
}
word integer(struct child *c) {
    word bits=(word)c-__builtin_offsetof(struct parent,child);
    struct parent *p=(void *)bits; return p->tail;
}
word volatile_read(struct child *c) {
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    return *(volatile word *)&p->tail;
}
word ordinary(struct child *c) {
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    return p->child.value;
}
void store(struct child *c) {
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    p->tail=123;
}
word scalar(word bits) { struct parent *p=(void *)(bits-8);return p->tail; }
word wrong_offset(struct child *c) { struct parent *p=(void *)((char *)c-3);return p->tail; }
word variable(struct child *c,word n) { struct parent *p=(void *)((char *)c-n);return p->tail; }
word narrow(struct child *c) { struct parent *p=(void *)(word)((unsigned)(word)c-8);return p->tail; }
#ifndef NATIVE_BTF
word atomic_read(struct child *c) {
    struct parent *p=(void *)((char *)c-__builtin_offsetof(struct parent,child));
    return __atomic_load_n(&p->tail,__ATOMIC_ACQUIRE);
}
#endif
'''

def run(*args, **kwargs):
    result = subprocess.run(list(map(str,args)), capture_output=True,text=True,**kwargs)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--types',type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='container-types-',dir=a.plugin.resolve().parent) as tmp:
        w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
        run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
        run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
        env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
        run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',
            w/'source.bc','-o',w/'facts.bc',env=env)
        plugin='-load-pass-plugin='+str(a.plugin.resolve())
        measured=run('opt',plugin,'-passes=ebpfos-btf-container-reads,verify',
            w/'facts.bc','-o',w/'typed.bc',env=env)
        print(measured.stderr,flush=True)
        first=json.loads(measured.stdout)
        if first['container_reads']!=7:
            for name in ['facts.bc','native.o']:
                (a.plugin.resolve().parent/('container-fixture-'+name)).write_bytes((w/name).read_bytes())
        assert first['container_reads']==7,first
        assert first['ambiguous_reads']>0,first
        second=json.loads(run('opt',plugin,'-passes=ebpfos-btf-container-reads,verify',
            w/'typed.bc','-o',w/'twice.bc',env=env).stdout)
        assert second['container_reads']==0,second
        flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter').stdout.split()
        lib=ROOT/'.build/libbpf-syscall-probe/build'
        run('clang++','-O1',ROOT/'tools/componentizer/test_btf_container.cpp','-I',ROOT/'kernel/tools/lib',
            '-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
        run(w/'inspect',w/'facts.bc',w/'typed.bc',w/'native.o','7')
        for mode,expected in [('missing-helper',0),('wrong-helper',0),('helper-tag',0),
                              ('bad-layout',1),('duplicate-parent',7),('recursive-parent',7),
                              ('ambiguous-parent',1),('tagged-parent',1)]:
            run(w/'inspect','--mutate',w/'native.o',w/(mode+'.btf'),mode)
            changed_env={**env,'EBPFOS_TYPE_BTF':str(w/(mode+'.btf'))}
            report=json.loads(run('opt',plugin,'-passes=ebpfos-btf-container-reads,verify',
                w/'facts.bc','-o',w/(mode+'.bc'),env=changed_env).stdout)
            assert report['container_reads']==expected,(mode,report)
            run(w/'inspect',w/'facts.bc',w/(mode+'.bc'),w/(mode+'.btf'),str(expected))
            print(mode,'PASS',report,flush=True)
        for mode in ['facts','typed','twice']:
            target=w/(mode+'-codegen.bc');target.write_bytes((w/(mode+'.bc')).read_bytes())
            run(w/'inspect',target,w/(mode+'.bc'),w/'native.o','codegen')
            run('llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',target,'-o',w/(mode+'.o'))
        after=sections((w/'typed.o').read_bytes())[1];twice=sections((w/'twice.o').read_bytes())[1]
        assert all(data==twice[name][1] for name,(header,data) in after.items() if header[2]&4)
        (w/'cast.c').write_text('void *bpf_rdonly_cast(const void *p,unsigned id) { return (void *)p; }\n')
        libraries=[]
        for mode in ['facts','typed']:
            run('clang','-O2','-shared','-fPIC',w/(mode+'.bc'),w/'cast.c','-o',w/(mode+'.so'))
            lib=ctypes.CDLL(str(w/(mode+'.so')))
            for name in ['nonzero','zero','guarded','integer','volatile_read','atomic_read','via_inline','inline_guarded']:
                fn=getattr(lib,name);fn.argtypes=[ctypes.c_void_p];fn.restype=ctypes.c_ulong
            libraries.append(lib)
        class Child(ctypes.Structure):
            _fields_=[('value',ctypes.c_ulong),('other',ctypes.c_void_p)]
        class Parent(ctypes.Structure):
            _fields_=[('prefix',ctypes.c_ulong),('child',Child),('tail',ctypes.c_ulong)]
        class Front(ctypes.Structure):
            _fields_=[('child',Child),('tail',ctypes.c_ulong)]
        generator=random.Random(6531)
        for _ in range(2000):
            value=generator.getrandbits(64)
            parent=Parent(123,Child(9,None),value);front=Front(Child(11,None),value)
            child=ctypes.addressof(parent)+Parent.child.offset
            for name in ['nonzero','guarded','integer','volatile_read','atomic_read','via_inline','inline_guarded']:
                assert getattr(libraries[0],name)(child)==getattr(libraries[1],name)(child)==value
            assert libraries[0].zero(ctypes.addressof(front))==libraries[1].zero(ctypes.addressof(front))==value
        assert libraries[0].guarded(None)==libraries[1].guarded(None)==123
        assert libraries[0].inline_guarded(None)==libraries[1].inline_guarded(None)==123
        print(json.dumps(first),flush=True)
        print('nonzero and zero-offset containers, incomplete nested graph, integer view, volatile read and inlined source parameters recovered; raw comparisons, stores, atomics and read addresses preserved; entry parameter mismatch, scalar, narrowing, variable and wrong offsets excluded; idempotent')
        print('2000 native differential inputs and original null guard PASS; host diagnostic only')

if __name__=='__main__':main()
