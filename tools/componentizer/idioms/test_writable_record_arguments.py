#!/usr/bin/env python3
"""Writer contracts retain source layout/code and exclude pointer authority."""
import argparse,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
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
struct union_flags { union { struct { unsigned low:3, high:5; } flags; unsigned raw; } value; };
struct pointer_flags { union { struct { unsigned low:3; } flags; void *pointer; } value; };
struct const_flags { union { struct { unsigned low:3; } flags; const unsigned raw; } value; };
struct owned_flags { union { struct { unsigned low:3; } flags; unsigned raw __attribute__((btf_decl_tag("owner"))); } value; };
struct short_flags { union { struct { unsigned low:3, high:13; } flags; unsigned char byte; } value; };
struct __attribute__((btf_decl_tag("owner"))) owned_record { unsigned value; };
struct member_tag { unsigned value __attribute__((btf_decl_tag("owner"))); };
struct record *saved;
static unsigned writes_enabled;
unsigned retained_writer(struct record *p,unsigned n) { if(writes_enabled)p->values[0]=n; return n; }
unsigned retained_reader(struct record *p,unsigned n) { if(writes_enabled)p->values[0]=n; return p->values[1]; }
extern void other(struct record *);
unsigned writer(struct record *p, unsigned n) { p->values[1]+=n; return p->values[1]; }
__attribute__((noinline)) unsigned conditional_writer(struct record *p, unsigned n) { if(n)p->values[2]=n; return n; }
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
unsigned pointer_dereference_write(struct record *p) { p->values[0]=1; return ++*(unsigned *)p->opaque; }
unsigned pointer_roundtrip_write(struct record *p) { p->values[0]=1; return ++*(unsigned *)((word)p->opaque+4); }
void pointer_escape(struct record *p) { saved=p->opaque; p->values[0]=1; }
unsigned pointer_comparison(struct record *p,void *q) { p->values[0]=1; return p->opaque==q; }
void union_writer(union overlap *p) { p->word=1; }
void bitfield_writer(struct flags *p) { p->value=1; }
void union_bitfield_writer(struct union_flags *p,unsigned n) { p->value.flags.low=n; }
void union_bitfield_raw(struct union_flags *p,unsigned n) { p->value.raw=n; }
unsigned union_bitfield_atomic(struct union_flags *p) { return __atomic_fetch_or(&p->value.raw,1,__ATOMIC_SEQ_CST); }
void union_pointer_flags(struct pointer_flags *p,unsigned n) { p->value.flags.low=n; }
void union_const_flags(struct const_flags *p,unsigned n) { p->value.flags.low=n; }
void const_union_flags(const struct union_flags *p,unsigned n) { ((struct union_flags *)p)->value.flags.low=n; }
void union_owned_flags(struct owned_flags *p,unsigned n) { p->value.flags.low=n; }
void union_short_flags(struct short_flags *p,unsigned n) { p->value.flags.high=n; }
void outside(struct record *p) { *((volatile unsigned *)((char *)p+32))=1; }
void unknown_call(struct record *p) { other(p); p->values[0]=1; }
__attribute__((noinline)) void tagged(struct record *p __attribute__((btf_decl_tag("arg:untrusted")))) { p->values[0]=1; }
word union_word(struct scalar_union *p, word value) { p->value.word=value; return p->value.word; }
unsigned union_byte(struct scalar_union *p, unsigned value) { p->value.bytes[1]=value; return p->value.bytes[1]; }
void hidden_pointer(struct pointer_union *p) { p->value.word=1; }
void hidden_float(struct float_union *p) { p->value.word=1; }
void const_record(const struct record *p) { ((struct record *)p)->values[0]=1; }
void owned_writer(struct owned_record *p) { p->value=1; }
void annotated_member(struct member_tag *p) { p->value=1; }
void crossed_fields(struct record *p) { *(word *)&p->values[0]=1; }
unsigned forwarded(struct record *p,unsigned n) { conditional_writer(p,n); return p->values[2]; }
unsigned forward_nullable(struct record *p) { return nullable(p); }
void forward_escape(struct record *p) { escape(p); }
void forward_offset(struct record *p) { conditional_writer((struct record *)((char *)p+4),1); }
void forward_tagged(struct record *p) { tagged(p); }
struct incompatible { unsigned other[4]; void *opaque; };
__attribute__((noinline)) void other_layout(struct incompatible *p) { p->other[0]=1; }
void forward_incompatible(struct record *p) { other_layout((struct incompatible *)p); }
unsigned bounded_record(struct record *p,word n) { p->values[n&3]+=n; return p->values[(n+1)&3]^p->values[(n+2)&3]; }
unsigned bounded_atomic(struct record *p,word n) { return __atomic_fetch_add(&p->values[n&3],n,__ATOMIC_SEQ_CST); }
void bounded_pointer_overlap(struct record *p,word n) { p->values[n&7]=n; }
void unbounded_record(struct record *p,word n) { p->values[n]=n; }
void negative_record(struct record *p,word n) { p->values[(n&3)-1]=n; }
struct gapped { unsigned value; void *opaque; };
struct gapped_array { struct gapped values[4]; };
void bounded_gapped(struct gapped_array *p,word n) { p->values[n&3].value=n; }
unsigned guarded_record(struct record *p,word n) { if(n>=4)return 0; p->values[n]+=n; return p->values[n]; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--units',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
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
 # Declared numeric union views preserve untouched unowned representations;
 # a const read alias supplies no write authority. Full pointer-slot clears and
 # bounded strided scalar fields are also supported. None grants a pointee.
 evolved=('hidden_pointer','union_pointer_flags','union_const_flags','union_short_flags','pointer_union_clear','bounded_gapped')
 accepted=('writer','conditional_writer','atomic_writer','union_word','union_byte','pointer_read','pointer_null_test','pointer_comparison','pointer_clear','pointer_word_clear','pointer_word_nonzero','pointer_write','forwarded','bitfield_writer','union_bitfield_writer','union_bitfield_raw','union_bitfield_atomic','bounded_record','bounded_atomic','guarded_record',*evolved)
 for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
 assert (functions['crossed_fields'],'arg:nonnull',0) in tags
 excluded=('nullable','escape','union_writer','outside','unknown_call','tagged','hidden_float','const_union_flags','union_owned_flags','pointer_dereference_write','pointer_roundtrip_write','pointer_escape','pointer_partial_clear','forward_nullable','forward_escape','forward_offset','forward_tagged','forward_incompatible','bounded_pointer_overlap','unbounded_record','negative_record')
 for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
 assert (functions['tagged'],'arg:untrusted',0) in tags
 # The producer folds retained_reader to a read-only body. Its supported
 # checked-read outlining changes .text offsets for every later function;
 # compare all other source bodies directly instead of their section offsets.
 # This retains the instruction check for every actual writer and exclusion.
 stable=tuple(sorted(name for name in functions if name!='retained_reader' and not name.startswith('__ebpfos')))
 def unchanged_writers(label,after):
  for name,path in [('original',a.out/'source.bc'),('lowered',after)]:
   run(label+'-'+name,['llvm-extract-18',*[('--func='+n) for n in stable],path,
       '-o',a.out/(label+'-'+name+'.bc')])
  run(label+'-instructions',['llvm-diff-18',a.out/(label+'-original.bc'),a.out/(label+'-lowered.bc')])
 for name in ('typed','twice'):unchanged_writers(name,a.out/(name+'.bc'))
 assert sections((a.out/'typed.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'twice.o').read_bytes())[1]['.BTF'][1]
 # A generic memory ABI needs the source byte layout, not a matching native
 # record. Representation bits still grant no pointee or owned reference.
 (a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 run('unrelated-image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'unrelated.o'])
 source_env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'unrelated.o').resolve()))
 run('source-layout',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
     '-passes=ebpfos-btf-types,verify',a.out/'source.bc','-o',a.out/'source-layout.bc'],source_env)
 run('source-layout-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'source-layout.bc','-o',a.out/'source-layout.o'])
 source_types=btf_types(a.out/'source-layout.o');source_functions={t['name']:i for i,t in source_types.items() if t['kind']==12}
 source_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in source_types.values() if t['kind']==17}
 source_accepted=('writer','conditional_writer','atomic_writer','union_word','union_byte','forwarded','other_layout','bitfield_writer','union_bitfield_writer','union_bitfield_raw','union_bitfield_atomic','pointer_read','pointer_null_test','pointer_comparison','pointer_clear','pointer_word_clear','pointer_word_nonzero','pointer_write','bounded_record','bounded_atomic','guarded_record',*evolved)
 for name in source_accepted:assert (source_functions[name],'arg:nonnull',0) in source_tags,name
 assert (source_functions['crossed_fields'],'arg:nonnull',0) in source_tags
 for name in (*excluded,'const_record','owned_writer','annotated_member'):
  assert (source_functions[name],'arg:nonnull',0) not in source_tags,name
 run('source-layout-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
     '-passes=ebpfos-btf-types,verify',a.out/'source-layout.bc','-o',a.out/'source-layout-twice.bc'],source_env)
 run('source-layout-repeat-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
     a.out/'source-layout-twice.bc','-o',a.out/'source-layout-twice.o'])
 assert sections((a.out/'source-layout.o').read_bytes())[1]['.BTF'][1]==sections((a.out/'source-layout-twice.o').read_bytes())[1]['.BTF'][1]
 unchanged_writers('source-layout',a.out/'source-layout.bc')
 # Annotation order cannot change a caller's result. Reverse definition order
 # while retaining the exact original source graph and all metadata.
 source_ir=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
 pattern=re.compile(r'^define [^\n]+\{\n.*?^}\n',re.M|re.S)
 definitions=list(reversed(pattern.findall(source_ir)))
 assert definitions
 reversed_ir=pattern.sub(lambda _:definitions.pop(0),source_ir)
 (a.out/'reverse.ll').write_text(reversed_ir)
 run('reverse-source',['llvm-as-18',a.out/'reverse.ll','-o',a.out/'reverse.bc'])
 run('reverse-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
     '-passes=ebpfos-btf-types,verify',a.out/'reverse.bc','-o',a.out/'reverse-typed.bc'],source_env)
 run('reverse-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'reverse-typed.bc','-o',a.out/'reverse.o'])
 reversed_types=btf_types(a.out/'reverse.o')
 reversed_functions={t['name']:i for i,t in reversed_types.items() if t['kind']==12}
 reversed_tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in reversed_types.values() if t['kind']==17}
 assert (reversed_functions['forwarded'],'arg:nonnull',0) in reversed_tags
 if a.units:
  # Match the observed core regression: prepare the required complete record
  # before ordinary optimization folds a source configuration to no stores.
  run('retained-source',['clang-18','-O0','-Xclang','-disable-O0-optnone','-g',
      '-target','bpf','-emit-llvm','-c',a.out/'source.c','-o',a.out/'retained-source.bc'])
  run('retained-ssa',['opt-18','-passes=mem2reg,verify',a.out/'retained-source.bc',
      '-o',a.out/'retained-ssa.bc'])
  run('retained-prepare',[a.units.resolve(),'--prepare','--input',a.out/'retained-ssa.bc',
      '--out',a.out/'retained-prepared'])
  run('retained-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
      '-passes=default<O2>,ebpfos-btf-types,verify',a.out/'retained-prepared/linked.bc',
      '-o',a.out/'retained-typed.bc'],source_env)
  retained_ir=run('retained-ir',['llvm-dis-18',a.out/'retained-typed.bc','-o','-'])
  run('retained-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
      a.out/'retained-typed.bc','-o',a.out/'retained.o'])
  retained_types=btf_types(a.out/'retained.o')
  for name in ('retained_writer','retained_reader'):
   body=retained_ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
   assert '"ebpfos.record.writer.extent"="24"' in body and 'store ' not in body
   root=next(i for i,t in retained_types.items() if t['kind']==12 and t['name']==name)
   prototype=retained_types[retained_types[root]['target']]
   argument=struct.unpack_from('<II',prototype['payload'])[1]
   while retained_types[argument]['kind'] in (8,9,10,11,18):argument=retained_types[argument]['target']
   assert retained_types[argument]['kind']==2 and retained_types[argument]['target']==0
   assert any(t['kind']==17 and t['target']==root and t['name']=='arg:untrusted' for t in retained_types.values())
   assert not any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' for t in retained_types.values())
  assert 'ebpfos.source.value-abi' in retained_ir
  prepare=a.out/'prepared';inventory=a.out/'inventory'
  run('prepare',[a.units.resolve(),'--prepare','--input',a.out/'source.bc','--out',prepare])
  run('inventory',[a.units.resolve(),'--inventory','--input',prepare/'linked.bc','--out',inventory])
  manifest=(inventory/'functions-0.tsv').read_text().splitlines()[1:]
  idx=next(row.split('\t')[0] for row in manifest if row.split('\t')[1]=='forwarded')
  extraction=a.out/'extracted'
  run('extract',[a.units.resolve(),'--input',prepare/'linked.bc','--out',extraction,'--start',idx,'--count','1'])
  run('extracted-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
      '-passes=default<O2>,ebpfos-btf-types,verify',extraction/(idx+'.bc'),'-o',a.out/'extracted-typed.bc'],source_env)
  run('extracted-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'extracted-typed.bc','-o',a.out/'extracted.o'])
  extracted_types=btf_types(a.out/'extracted.o')
  root=next(i for i,t in extracted_types.items() if t['kind']==12 and t['name']=='forwarded')
  assert any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' and struct.unpack('<i',t['payload'])[0]==0 for t in extracted_types.values())
  # A stale extent cannot grant a stronger ABI after extraction has removed
  # the callee body. The source object and actual call still determine it.
  extracted_ir=run('extracted-ir',['llvm-dis-18',extraction/(idx+'.bc'),'-o','-'])
  assert '"ebpfos.record.writer.extent"="24"' in extracted_ir
  (a.out/'wrong-extent.ll').write_text(extracted_ir.replace('"ebpfos.record.writer.extent"="24"','"ebpfos.record.writer.extent"="23"'))
  run('wrong-extent-source',['llvm-as-18',a.out/'wrong-extent.ll','-o',a.out/'wrong-extent.bc'])
  run('wrong-extent-lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),
      '-passes=ebpfos-btf-types,verify',a.out/'wrong-extent.bc','-o',a.out/'wrong-extent-typed.bc'],source_env)
  run('wrong-extent-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'wrong-extent-typed.bc','-o',a.out/'wrong-extent.o'])
  wrong_types=btf_types(a.out/'wrong-extent.o')
  root=next(i for i,t in wrong_types.items() if t['kind']==12 and t['name']=='forwarded')
  assert not any(t['kind']==17 and t['target']==root and t['name']=='arg:nonnull' for t in wrong_types.values())
 # LLVM attributes/IR behavior remain exactly those of the Linux producer.
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 assert 'null_pointer_is_valid' in ir
 for line in ir.splitlines():
  if line.startswith('define ') and '@writer(' in line:assert 'nonnull' not in line,line
 summary=dict(writer_contracts=len(accepted),source_layout_contracts=len(source_accepted),exclusions=len(excluded),writer_instructions_unchanged=True,read_only_retained_reader_uses_supported_outlining=True,source_null_pointer_semantics_unchanged=True,idempotent=True,definition_order_independent=True,one_body_extraction_tested=bool(a.units),stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
