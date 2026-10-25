#!/usr/bin/env python3
"""Adjacent scalar fields grant a bounded ABI without rewriting instructions."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct words { unsigned a,b; };
struct padded { unsigned char a; unsigned b; };
struct pointer { void *p; };
struct bytes { unsigned char a,b,c,d; };
struct mixed { unsigned a; void *p; };
struct tagged { unsigned a __attribute__((btf_decl_tag("owner"))); unsigned b; };
word write_words(struct words *p,word n) { *(word *)p=n; return *(word *)p; }
word read_words(struct words *p) { return *(word *)p; }
unsigned write_bytes(struct bytes *p,unsigned n) { *(unsigned *)p=n; return *(unsigned *)p; }
word volatile_words(struct words *p,word n) { *(volatile word *)p=n; return *(volatile word *)p; }
word atomic_words(struct words *p,word n) { return __atomic_fetch_add((word *)p,n,__ATOMIC_RELAXED); }
void padding(struct padded *p,word n) { *(word *)p=n; }
void pointer_bits(struct pointer *p,word n) { *(word *)p=n; }
void mixed_fields(struct mixed *p,word n) { *(word *)((char *)p+4)=n; }
void tagged_fields(struct tagged *p,word n) { *(word *)p=n; }
void const_view(const struct words *p,word n) { *(word *)p=n; }
void outside(struct words *p,word n) { *(word *)((char *)p+4)=n; }
void nullable(struct words *p,word n) { if(p)*(word *)p=n; }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O2','-g',
        '-fno-delete-null-pointer-checks','-fno-strict-aliasing','-emit-llvm','-c',
        a.out/'source.c','-o',a.out/'source.bc'])
    # Source-only recovery, as on an image lacking a matching native type.
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    for name in ('source','typed','twice'):
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0])
          for t in types.values() if t['kind']==17}
    accepted=('write_words','write_bytes','volatile_words','atomic_words','padding')
    excluded=('read_words','pointer_bits','mixed_fields','tagged_fields',
              'const_view','outside','nullable')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    summary=dict(contracts=len(accepted),exclusions=len(excluded),
        volatile_and_atomic_instructions_unchanged=True,all_executable_bytes_unchanged=True,
        idempotent=True,stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
