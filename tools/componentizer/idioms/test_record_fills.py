#!/usr/bin/env python3
"""Fixed scalar record fills keep their source instructions and byte extent."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections

SOURCE=r'''
typedef unsigned long word;
struct record { unsigned words[8]; };
struct pointer_record { void *p; word words[3]; };
struct overlapping { union { struct { void *next,*prev; } links; unsigned number; } data; };
struct overlap_owned { union { void *pointer __attribute__((btf_decl_tag("owner"))); unsigned number; } data; };
struct overlap_const { union { void *const pointer; unsigned number; } data; };
struct overlap_rcu { union { void __attribute__((btf_type_tag("rcu"))) *pointer; unsigned number; } data; };
void overlap_zero(struct overlapping *p) { __builtin_memset(p,0,sizeof(*p)); }
void overlap_zero_tail(struct overlapping *p) { __builtin_memset((char *)p+8,0,8); }
void overlap_nonzero(struct overlapping *p) { __builtin_memset(p,1,sizeof(*p)); }
void overlap_partial(struct overlapping *p) { __builtin_memset((char *)p+4,0,4); }
void overlap_owned_zero(struct overlap_owned *p) { __builtin_memset(p,0,sizeof(*p)); }
void overlap_const_zero(struct overlap_const *p) { __builtin_memset(p,0,sizeof(*p)); }
void overlap_rcu_zero(struct overlap_rcu *p) { __builtin_memset(p,0,sizeof(*p)); };

struct padded { unsigned char first; word rest[3]; };
struct owned { word first __attribute__((btf_decl_tag("owner"))); word rest[3]; };
struct nested { void *p; struct padded numeric; };
struct padded_array { struct padded records[2]; };
union padded_union { struct padded fields; word words[4]; };
struct union_container { union padded_union numeric; };
struct qualified { const unsigned char first; word rest[3]; };
struct floating { unsigned char first; double rest[3]; };
struct bitfield { unsigned first:1; word rest[3]; };
struct mixed_padding { unsigned char first; void *p; };
struct flag_tail { unsigned prefix; unsigned char low:1, high:1; word tail; };
struct const_flag_tail { unsigned prefix; const unsigned char flag:1; word tail; };
struct owner_flag_tail { unsigned prefix; unsigned char flag:1 __attribute__((btf_decl_tag("owner"))); word tail; };
struct shared_owner_flags { unsigned prefix; unsigned char flag:1, owner:1 __attribute__((btf_decl_tag("owner"))); word tail; };
struct pointer_flag_tail { unsigned prefix; unsigned char flag:1; void *tail; };
void clear(struct record *p) { __builtin_memset(p,0,sizeof(*p)); }
void conditional(struct record *p,unsigned n) { if(n)__builtin_memset(p,0,sizeof(*p)); }
void portion(struct record *p) { __builtin_memset(&p->words[2],0,16); }
void nonzero(struct record *p) { __builtin_memset(p,0x5a,sizeof(*p)); }
void dynamic(struct record *p,word n) { __builtin_memset(p,0,n); }
void pointer_bits(struct pointer_record *p) { __builtin_memset(p,1,sizeof(*p)); }
void padding(struct padded *p) { __builtin_memset(p,0,sizeof(*p)); }
void nested_padding(struct nested *p) { __builtin_memset(&p->numeric,0,sizeof(p->numeric)); }
void array_padding(struct padded_array *p) { __builtin_memset(p,0,sizeof(*p)); }
void union_padding(struct union_container *p) { __builtin_memset(&p->numeric,0x5a,sizeof(p->numeric)); }
void qualified_padding(struct qualified *p) { __builtin_memset(p,0,sizeof(*p)); }
void floating_padding(struct floating *p) { __builtin_memset(p,0,sizeof(*p)); }
void bitfield_padding(struct bitfield *p) { __builtin_memset(p,0,sizeof(*p)); }
void mixed_padding(struct mixed_padding *p) { __builtin_memset((char *)p+1,0,7); }
void mixed_prefix(struct mixed_padding *p) { __builtin_memset(p,0x5a,8); }
void mixed_zero(struct mixed_padding *p) { __builtin_memset(p,0,sizeof(*p)); }
void partial_pointer(struct mixed_padding *p) { __builtin_memset((char *)p+1,0,8); }
void mixed_pointer_bits(struct mixed_padding *p) { __builtin_memset(p,0x5a,sizeof(*p)); }
void owned_fields(struct owned *p) { __builtin_memset(p,0,sizeof(*p)); }
void const_fields(const struct record *p) { __builtin_memset((void *)p,0,sizeof(*p)); }
void outside(struct record *p) { __builtin_memset(&p->words[4],0,32); }
void nullable(struct record *p) { if(p)__builtin_memset(p,0,sizeof(*p)); }
void empty(struct record *p) { __builtin_memset(p,0,0); }
void tail_flags(struct flag_tail *p) { __builtin_memset((char *)p+4,0x5a,sizeof(*p)-4); }
void partial_unit(struct flag_tail *p) { *((unsigned char *)p+4)=0x5a; }
void untouched_flag(struct owner_flag_tail *p) { p->tail=1; }
void const_flag_fill(struct const_flag_tail *p) { __builtin_memset((char *)p+4,0x5a,sizeof(*p)-4); }
void owner_flag_fill(struct owner_flag_tail *p) { __builtin_memset((char *)p+4,0x5a,sizeof(*p)-4); }
void shared_owner_fill(struct shared_owner_flags *p) { *((unsigned char *)p+4)=0x5a; }
void pointer_flag_fill(struct pointer_flag_tail *p) { __builtin_memset((char *)p+4,0x5a,sizeof(*p)-4); }
void outside_flag_fill(struct flag_tail *p) { __builtin_memset((char *)p+4,0x5a,sizeof(*p)); }
'''

def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--memory-plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,args,env=None):
        args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env)
        commands.append(dict(argv=args,returncode=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g',
        '-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
    run('image',['clang-18','-target','bpf','-g','-c',a.out/'unrelated.c','-o',a.out/'image.o'])
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
    for before,after in [('source','typed'),('typed','twice')]:
        run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
    run('unchanged-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
    for name in ('source','typed','twice'):
        # Dynamic-length refusal still contains a source memory intrinsic.
        # Expand it equally for object inspection; no verifier claim here.
        run(name+'-memory',['opt-18','-load-pass-plugin='+str(a.memory_plugin.resolve()),
            '-passes=ebpfos-memory-loops,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-memory.bc')])
        run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            a.out/(name+'-memory.bc'),'-o',a.out/(name+'.o')])
    types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
    tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
    accepted=('clear','conditional','portion','nonzero','padding','nested_padding','array_padding','union_padding','mixed_padding','mixed_prefix','mixed_zero',
              'bitfield_padding','tail_flags','partial_unit','untouched_flag','outside','outside_flag_fill','overlap_zero','overlap_zero_tail')
    excluded=('dynamic','pointer_bits','owned_fields','const_fields','nullable','empty',
              'qualified_padding','floating_padding','partial_pointer','mixed_pointer_bits',
              'const_flag_fill','owner_flag_fill','shared_owner_fill','pointer_flag_fill','overlap_nonzero','overlap_partial','overlap_owned_zero','overlap_const_zero','overlap_rcu_zero')
    for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
    for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
    # Existing byte-writer views require the actual accessed suffix, even
    # beyond a declared pointee; its declared size alone cannot satisfy calls.
    for name,required in [('outside',48),('outside_flag_fill',20)]:
        prototype=types[types[functions[name]]['target']]
        pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
        array_type=types[pointer['target']]
        assert array_type['kind']==3 and struct.unpack('<III',array_type['payload'])[2]==required,name
    before=sections((a.out/'source.o').read_bytes())[1]
    for name in ('typed','twice'):
        after=sections((a.out/(name+'.o')).read_bytes())[1]
        assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
    assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
    summary=dict(contracts=len(accepted),exclusions=len(excluded),
        instructions_and_executable_bytes_unchanged=True,idempotent=True,
        stock_admission_claim=False,kvm_execution_claim=False)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
