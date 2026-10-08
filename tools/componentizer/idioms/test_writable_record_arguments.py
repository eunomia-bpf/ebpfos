#!/usr/bin/env python3
"""Writer contracts retain source layout/code and exclude pointer authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned long word;
struct record { unsigned values[4]; void *opaque; };
union overlap { word word; unsigned words[2]; };
struct flags { unsigned value:3; };
struct scalar_union { union { word word; unsigned char bytes[8]; } value; };
struct pointer_union { union { word word; void *pointer; } value; };
struct float_union { union { unsigned word; float fraction; } value; };
struct __attribute__((btf_decl_tag("owner"))) owned_record { unsigned value; };
struct member_tag { unsigned value __attribute__((btf_decl_tag("owner"))); };
struct record *saved;
extern void other(struct record *);
unsigned writer(struct record *p, unsigned n) { p->values[1]+=n; return p->values[1]; }
unsigned conditional_writer(struct record *p, unsigned n) { if(n)p->values[2]=n; return n; }
word atomic_writer(struct record *p) { return __atomic_fetch_add(&p->values[0],1,__ATOMIC_SEQ_CST); }
unsigned nullable(struct record *p) { if(!p)return 9; p->values[0]=7; return 7; }
void escape(struct record *p) { saved=p; p->values[0]=1; }
void pointer_write(struct record *p,void *q) { p->opaque=q; }
void pointer_clear(struct record *p) { p->opaque=0; }
void pointer_word_clear(struct record *p) { *(word *)&p->opaque=0; }
void pointer_partial_clear(struct record *p) { *(unsigned *)&p->opaque=0; }
void pointer_word_nonzero(struct record *p) { *(word *)&p->opaque=1; }
void pointer_union_clear(struct pointer_union *p) { p->value.pointer=0; }
word pointer_read(struct record *p) { p->values[0]=1; return (word)p->opaque; }
unsigned pointer_null_test(struct record *p) { p->values[0]=p->opaque!=0; return p->values[0]; }
unsigned pointer_dereference(struct record *p) { p->values[0]=1; return *(unsigned *)p->opaque; }
unsigned pointer_roundtrip(struct record *p) { p->values[0]=1; return *(unsigned *)((word)p->opaque+4); }
void pointer_escape(struct record *p) { saved=p->opaque; p->values[0]=1; }
unsigned pointer_comparison(struct record *p,void *q) { p->values[0]=1; return p->opaque==q; }
void union_writer(union overlap *p) { p->word=1; }
void bitfield_writer(struct flags *p) { p->value=1; }
void outside(struct record *p) { *((volatile unsigned *)((char *)p+32))=1; }
void unknown_call(struct record *p) { other(p); p->values[0]=1; }
void tagged(struct record *p __attribute__((btf_decl_tag("arg:untrusted")))) { p->values[0]=1; }
word union_word(struct scalar_union *p, word value) { p->value.word=value; return p->value.word; }
unsigned union_byte(struct scalar_union *p, unsigned value) { p->value.bytes[1]=value; return p->value.bytes[1]; }
void hidden_pointer(struct pointer_union *p) { p->value.word=1; }
void hidden_float(struct float_union *p) { p->value.word=1; }
void const_record(const struct record *p) { ((struct record *)p)->values[0]=1; }
void owned_writer(struct owned_record *p) { p->value=1; }
void annotated_member(struct member_tag *p) { p->value=1; }
void crossed_fields(struct record *p) { *(word *)&p->values[0]=1; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True,env=env)
  commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 common=['clang-18','-O2','-g','-fno-delete-null-pointer-checks','-target','bpf','-mcpu=v3']
 run('image',[*common,'-c',a.out/'source.c','-o',a.out/'image.o'])
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 for name in ('source','typed','twice'):
  run(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(name+'.bc'),'-o',a.out/(name+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
 tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 accepted=('writer','conditional_writer','atomic_writer','union_word','union_byte','pointer_read','pointer_null_test','pointer_clear','pointer_word_clear')
 for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
 excluded=('nullable','escape','pointer_write','union_writer','bitfield_writer','outside','unknown_call','tagged','hidden_pointer','hidden_float','pointer_dereference','pointer_roundtrip','pointer_escape','pointer_comparison','pointer_partial_clear','pointer_word_nonzero','pointer_union_clear')
 for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
 assert (functions['tagged'],'arg:untrusted',0) in tags
 before=sections((a.out/'source.o').read_bytes())[1]
 for name in ('typed','twice'):
  after=sections((a.out/(name+'.o')).read_bytes())[1]
  assert all(data==after[section][1] for section,(header,data) in before.items() if header[2]&4)
 run('instructions',['llvm-diff-18',a.out/'source.bc',a.out/'typed.bc'])
 assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
 # A generic memory ABI needs the source byte layout, not a matching native
 # record. Keep pointer representations and all ambiguous views excluded.
 (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 run('unrelated-image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'unrelated.o'])
 source_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'unrelated.o').resolve()))
 run('source-layout',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
     '-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',a.out/'source-layout.bc'],source_env)
 run('source-layout-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'source-layout.bc','-o',a.out/'source-layout.o'])
 source_types=btf_types(a.out/'source-layout.o');source_functions={t['name']:i for i,t in source_types.items() if t['kind']==12}
 source_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in source_types.values() if t['kind']==17}
 source_accepted=('writer','conditional_writer','atomic_writer','union_word','union_byte')
 for name in source_accepted:assert (source_functions[name],'arg:nonnull',0) in source_tags,name
 for name in (*excluded,'pointer_read','pointer_null_test','pointer_clear','pointer_word_clear',
              'const_record','owned_writer','annotated_member','crossed_fields'):
  assert (source_functions[name],'arg:nonnull',0) not in source_tags,name
 run('source-layout-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
     '-passes=ebpfos-btf-types,verify',a.out/'source-layout.bc','-o',a.out/'source-layout-twice.bc'],source_env)
 run('source-layout-repeat-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
     a.out/'source-layout-twice.bc','-o',a.out/'source-layout-twice.o'])
 assert sections((a.out/'source-layout.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'source-layout-twice.o').read_bytes())[1]['.BTF'][1]
 run('source-layout-instructions',['llvm-diff-18',a.out/'source.bc',a.out/'source-layout.bc'])
 source_sections=sections((a.out/'source-layout.o').read_bytes())[1]
 assert all(data==source_sections[section][1] for section,(header,data) in before.items() if header[2]&4)
 # LLVM attributes/IR behavior remain exactly those of the Linux producer.
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 assert 'null_pointer_is_valid' in ir
 for line in ir.splitlines():
  if line.startswith('define ') and '@writer(' in line:assert 'nonnull' not in line,line
 summary=dict(writer_contracts=len(accepted),source_layout_contracts=len(source_accepted),exclusions=len(excluded),source_instructions_and_executable_bytes_unchanged=True,source_null_pointer_semantics_unchanged=True,idempotent=True,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
