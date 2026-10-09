#!/usr/bin/env python3
"""Bounded record writes coexist with separately checked, closed nested reads."""
import argparse,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_abi_frame_types import btf_types
SOURCE=r'''
typedef unsigned long word;
struct child { volatile word value; struct child *next; };
struct record { word value; struct child *link; };
struct owned { word value; struct child *link __attribute__((btf_decl_tag("owner"))); };
struct frozen { word value; struct child *const link; };
union mixed { struct child *link; word bits; };
struct overlay { word value; union mixed link; };
struct child *saved;
extern word unknown(struct child *);
word read_write(struct record *p,word n) { p->value+=n;return p->link->value^p->value; }
word guarded(struct record *p,word n) { word v=p->link ? p->link->value : 0;if(n&1)p->value=v;return p->value; }
word nested(struct record *p) { p->value=3;return p->link->next->value; }
word roundtrip(struct record *p) { p->value=7;return *(word *)((word)p->link+8); }
word volatile_slot(volatile struct record *p) { p->value=9;return p->link->value; }
word pointee_write(struct record *p) { p->value=1;return ++p->link->value; }
word pointee_atomic(struct record *p) { p->value=1;return __atomic_fetch_add(&p->link->value,1,__ATOMIC_RELAXED); }
word escaped(struct record *p) { struct child *q=p->link;saved=q;p->value=1;return q->value; }
word unknown_call(struct record *p) { struct child *q=p->link;p->value=1;return unknown(q); }
struct child *returned(struct record *p) { p->value=1;return p->link; }
struct child *returned_nested(struct record *p) { p->value=2;return p->link->next; }
struct child *returned_join(struct record *p,word n) { p->value=n;struct child *q=p->link;return n&1 ? q : q->next; }
struct child *readonly_return(const struct record *p) { return p->link; }
__attribute__((btf_decl_tag("owner"))) struct child *tagged_result(struct record *p) { p->value=1;return p->link; }
struct child __attribute__((btf_type_tag("owner"))) *type_owned_result(struct record *p) { p->value=1;return p->link; }
word optional(struct record *p) { if(!p)return 0;p->value=1;return p->link->value; }
word owned(struct owned *p) { p->value=1;return p->link->value; }
word frozen(struct frozen *p) { p->value=1;return p->link->value; }
word overlay(struct overlay *p) { p->value=1;return p->link.link->value; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 common=['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks']
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('image',[*common,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
  run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12};tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 accepted=('read_write','guarded','nested','roundtrip','volatile_slot','overlay','returned','returned_nested','returned_join');excluded=('pointee_write','pointee_atomic','escaped','unknown_call','optional','owned','frozen','tagged_result','type_owned_result')
 for name in accepted:assert (functions[name],'arg:nonnull',0) in tags,name
 for name in excluded:assert (functions[name],'arg:nonnull',0) not in tags,name
 ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-']);original=run('source-ir',['llvm-dis-18',a.out/'source.bc','-o','-'])
 def body(text,name):return re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S).group(1)
 for name in accepted:
  b=body(ir,name)
  assert 'call i64 @__ebpfos_read_' in b,name
  assert 'load ptr,' not in b and 'load volatile ptr,' not in b,name
  assert 'store' in b,name
  signature=next(l for l in ir.splitlines() if l.startswith('define ') and '@'+name+'(' in l)
  assert 'nonnull' not in signature and 'dereferenceable' not in signature
 assert 'call i64 @__ebpfos_read_' in body(ir,'readonly_return')
 assert 'load ptr,' not in body(ir,'readonly_return')
 assert 'load volatile i64' in ir and '__ebpfos_read_64_a8_volatile' in ir
 assert (a.out/'typed.bc').read_bytes()==(a.out/'twice.bc').read_bytes()
 # No source operations are removed from rejected write/escape graphs.
 for name in excluded:
  left=[re.sub(r' #\d+', '', l.strip().split(', !')[0]) for l in body(original,name).splitlines() if not 'llvm.dbg.' in l and l.strip()]
  right=[re.sub(r' #\d+', '', l.strip().split(', !')[0]) for l in body(ir,name).splitlines() if not 'llvm.dbg.' in l and l.strip()]
  assert left==right,name
 summary=dict(writer_contracts=len(accepted),excluded_views=len(excluded),all_selected_pointer_reads_outlined=True,volatile_preserved=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
