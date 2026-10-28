from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Bounded integer record sequences require their actual writable byte extent."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned long word;
struct row { unsigned a,b; };
struct instruction { unsigned char code; unsigned char dst:4,src:4; short off; int imm; };
struct padded { unsigned char flag; word tail; };
struct union_row { union { word a; unsigned b[2]; } value; };
struct owned { unsigned a; unsigned b __attribute__((btf_decl_tag("owner"))); };
struct frozen { unsigned a; const unsigned b; };
struct pointers { unsigned a; void *tail; };
struct fractions { unsigned a; float tail; };
struct row *saved;
extern void consume(struct row *);
void records(struct row *p,word n) { p[0].a=n;p[4].b=n>>32; }
unsigned instructions(struct instruction *p,unsigned n) { p[1].code=n;p[2].imm=n;p[2].dst=n;return p[2].imm; }
void padded_records(struct padded *p,unsigned n) { p[1].flag=n; }
void bounded_records(struct row *p,unsigned n) { p[n&3].b=n; }
void guarded_records(struct row *p,unsigned n) { if(n<4)p[n].a=n; }
unsigned atomic_records(struct row *p,unsigned n) { return __atomic_fetch_add(&p[2].b,n,__ATOMIC_SEQ_CST); }
void volatile_records(volatile struct row *p,unsigned n) { p[2].a=n; }
void union_records(struct union_row *p,word n) { p[2].value.a=n; }
void fill_records(struct row *p,unsigned n) { __builtin_memset(p+1,n,32); }
void one_record(struct row *p,unsigned n) { p->a=n; }
void optional_records(struct row *p) { if(p)p[2].a=1; }
void negative_records(struct row *p) { p[-1].a=1; }
void unknown_records(struct row *p,word n) { p[n].b=1; }
void unguarded_records(struct row *p,unsigned n) { if(n<4)p[0].a=n;p[n].b=1; }
void const_records(const struct row *p) { ((struct row *)p)[2].a=1; }
void owned_records(struct owned *p) { p[2].a=1; }
void frozen_records(struct frozen *p) { p[2].a=1; }
void pointer_records(struct pointers *p) { p[2].a=1; }
void float_records(struct fractions *p) { p[2].a=1; }
void escaped_records(struct row *p) { p[2].a=1;saved=p; }
void called_records(struct row *p) { p[2].a=1;consume(p); }
word identity_records(struct row *p) { p[2].a=1;return (word)p; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 common=['clang-18','-target','bpf','-mcpu=v3','-O2','-g','-fno-delete-null-pointer-checks']
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('source-object',[*common,'-c',a.out/'source.c','-o',a.out/'source.o']);run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
  run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12};tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 extents={'records':40,'instructions':24,'padded_records':17,'bounded_records':32,'guarded_records':28,'atomic_records':24,'volatile_records':20,'union_records':24,'fill_records':40}
 accepted=tuple(extents)
 excluded=('optional_records','negative_records','unknown_records','unguarded_records','const_records','owned_records','frozen_records','pointer_records','float_records','escaped_records','called_records','identity_records')
 for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
 for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
 for name,extent in extents.items():
  proto=types[types[functions[name]]['target']]
  pointer=types[struct.unpack_from('<II',proto['payload'])[1]]
  array=types[pointer['target']];assert array['kind']==3,name
  element,index,count=struct.unpack('<III',array['payload']);assert count==extent,(name,count,extent)
 proto=types[types[functions['one_record']]['target']]
 pointer=types[struct.unpack_from('<II',proto['payload'])[1]];assert types[pointer['target']]['kind']==4
 before=sections((a.out/'source.o').read_bytes())[1]
 for name in ('typed','twice'):
  after=sections((a.out/(name+'.o')).read_bytes())[1];assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 assert 'atomicrmw add' in ir and 'seq_cst' in ir  and 'store volatile' in ir
 for line in ir.splitlines():
  if line.startswith('define ') and any('@'+name+'(' in line for name in accepted):assert 'nonnull' not in line and 'dereferenceable' not in line
 summary=dict(record_sequence_contracts=len(accepted),excluded_views=len(excluded),required_extents=extents,identical_executable_bytes=True,atomic_and_volatile_preserved=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
