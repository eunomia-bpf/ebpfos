#!/usr/bin/env python3
"""Generic adjacent-field controls; host execution is diagnostic only."""
import argparse,ctypes,json,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct words { unsigned a,b; };
struct padded { unsigned char a; unsigned b; };
struct pointer { void *p; };
struct flags { unsigned a:3,b:5; };
struct bytes { unsigned char a,b,c,d; };
word write_words(struct words *p,word n) { *(word *)p=n; return *(word *)p; }
word read_words(struct words *p) { return *(word *)p; }
unsigned write_bytes(struct bytes *p,unsigned n) { *(unsigned *)p=n; return *(unsigned *)p; }
word volatile_words(struct words *p,word n) { *(volatile word *)p=n; return *(volatile word *)p; }
void atomic_words(struct words *p,word n) { __atomic_store_n((word *)p,n,__ATOMIC_RELAXED); }
void padding(struct padded *p,word n) { *(word *)p=n; }
void pointer_bits(struct pointer *p,word n) { *(word *)p=n; }
void bitfields(struct flags *p,unsigned n) { *(unsigned *)p=n; }
void const_view(const struct words *p,word n) { *(word *)p=n; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,args):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-O2','-g','-fno-strict-aliasing','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    changes=json.loads(run('lower',['opt-18','-mtriple=bpf','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-wide-integers,verify',a.out/'source.bc','-o',a.out/'lowered.bc']))
    assert changes['coalesced_scalar_accesses']==3,changes
    twice=json.loads(run('twice',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
        '-passes=ebpfos-wide-integers,verify',a.out/'lowered.bc','-o',a.out/'twice.bc']))
    assert twice['coalesced_scalar_accesses']==0,twice
    exclusions=['volatile_words','atomic_words','padding','pointer_bits','bitfields','const_view']
    for name in ('source','lowered'):
        run(name+'-exclusions',['llvm-extract-18',*['--func='+function for function in exclusions],
            a.out/(name+'.bc'),'-o',a.out/(name+'-exclusions.bc')])
    run('unchanged-exclusions',['llvm-diff-18',a.out/'source-exclusions.bc',a.out/'lowered-exclusions.bc'])
    libraries=[]
    for name in ('source','lowered'):
        run(name+'-host',['clang-18','-target','x86_64-linux-gnu','-shared','-fPIC',a.out/(name+'.bc'),'-o',a.out/(name+'.so')])
        libraries.append(ctypes.CDLL(str((a.out/(name+'.so')).resolve())))
    # Compare complete source storage, including original integer byte order.
    for name,width in [('write_words',8),('write_bytes',4)]:
        functions=[getattr(library,name) for library in libraries]
        result_type=ctypes.c_uint64 if width==8 else ctypes.c_uint32
        for function in functions:function.argtypes=[ctypes.c_void_p,result_type];function.restype=result_type
        for n in range(4096):
            value=(n*0x9e3779b97f4a7c15)&((1<<(width*8))-1)
            data=[ctypes.create_string_buffer(bytes([0xa5])*width,width) for _ in functions]
            results=[function(buffer,value) for function,buffer in zip(functions,data)]
            assert results[0]==results[1]==value
            assert data[0].raw==data[1].raw==value.to_bytes(width,'little')
    for n in range(4096):
        value=(n*0xd1b54a32d192ed03)&((1<<64)-1)
        data=ctypes.create_string_buffer(value.to_bytes(8,'little'),8)
        for library in libraries:
            function=library.read_words;function.argtypes=[ctypes.c_void_p];function.restype=ctypes.c_uint64
            assert function(data)==value
    run('extract-bpf',['llvm-extract-18','--func=write_words','--func=write_bytes','--func=read_words',
        a.out/'lowered.bc','-o',a.out/'positive.bc'])
    run('bpf',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'positive.bc','-o',a.out/'lowered.o'])
    summary=dict(split_accesses=3,excluded_forms=6,idempotent=True,host_cases=12288,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
