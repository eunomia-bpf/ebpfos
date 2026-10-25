#!/usr/bin/env python3
"""Bounded record writes coexist with separately checked, closed nested reads."""
import argparse,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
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
extern struct child *unknown_node(void);
word read_write(struct record *p,word n) { p->value+=n;return p->link->value^p->value; }
word guarded(struct record *p,word n) { word v=p->link ? p->link->value : 0;if(n&1)p->value=v;return p->value; }
word nested(struct record *p) { p->value=3;return p->link->next->value; }
word roundtrip(struct record *p) { p->value=7;return *(word *)((word)p->link+8); }
word split_bits(struct record *p,word high) { p->value=7;return *(word *)(((word)p->link&0x000ffffffffffff8UL)|high); }
word keyed_bits(struct record *p,word key) { p->value=7;return *(const volatile word *)((word)p->link^key); }
word dynamic_mask(struct record *p,word mask) { p->value=7;return *(word *)((word)p->link&mask); }
word split_write(struct record *p,word high) { p->value=7;return ++*(word *)(((word)p->link&0x000ffffffffffff8UL)|high); }
word keyed_atomic(struct record *p,word key) { p->value=7;return __atomic_fetch_add((word *)((word)p->link^key),1,__ATOMIC_RELAXED); }
word keyed_unknown(struct record *p,word key) { p->value=7;return unknown((struct child *)((word)p->link^key)); }
word narrow_address(struct record *p,word high,unsigned delta) { p->value=7;unsigned bits=(unsigned)(word)p->link+delta;return *(word *)((word)bits|high); }

__attribute__((noinline)) struct child *typed_cursor_result(struct record *p) { p->value^=1;return p->link; }
word typed_call_cursor(struct record *p) { struct child *q=typed_cursor_result(p);q=(struct child *)((word)q&~7UL);p->link=q;p->value=q?q->value:0;return p->value; }
word typed_call_write(struct record *p) { struct child *q=typed_cursor_result(p);p->link=q;return ++q->value; }
word typed_call_atomic(struct record *p) { struct child *q=typed_cursor_result(p);p->link=q;return __atomic_fetch_add(&q->value,1,__ATOMIC_RELAXED); }
word typed_call_unknown(struct record *p) { struct child *q=typed_cursor_result(p);p->link=q;return unknown(q); }
word saved_cursor(struct record *p) { struct child *q=p->link;word v=q->value;p->link=q->next;p->value=v;return v; }
word decoded_cursor(struct record *p) { struct child *q=(struct child *)((word)p->link&~7UL);p->link=q;p->value=q->value;return p->value; }
word joined_cursor(struct record *p,word n) { struct child *q=p->link;struct child *r=n&1?q:q->next;p->link=r;p->value=r?r->value:0;return p->value; }
word looping_cursor(struct record *p) { word sum=0;for(word i=0;i<4;++i){struct child *q=p->link;if(!q)break;sum+=q->value;p->link=q->next;}p->value=sum;return sum; }
struct child *saved_returned(struct record *p) { struct child *q=(struct child *)((word)p->link&~7UL);p->link=q;p->value=q?q->value:0;return q; }
word call_cursor(struct record *p) { struct child *q=unknown_node();p->link=q;p->value=q->value;return p->value; }
word saved_write(struct record *p) { struct child *q=p->link;p->link=q;return ++q->value; }
word saved_unknown(struct record *p) { struct child *q=p->link;p->link=q;return unknown(q); }
word incoming_join(struct record *p,struct child *input,word n) { struct child *q=n&1?p->link:input;p->link=q;p->value=q->value;return p->value; }
word saved_narrow(struct record *p,word high,unsigned delta) { unsigned bits=(unsigned)(word)p->link+delta;struct child *q=(struct child *)((word)bits|high);p->link=q;p->value=q->value;return p->value; }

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
 accepted=('read_write','guarded','nested','roundtrip','volatile_slot','overlay','returned','returned_nested','returned_join','split_bits','keyed_bits','dynamic_mask','saved_cursor','decoded_cursor','joined_cursor','looping_cursor','saved_returned','typed_cursor_result','typed_call_cursor');excluded=('pointee_write','pointee_atomic','escaped','unknown_call','optional','owned','frozen','tagged_result','type_owned_result','split_write','keyed_atomic','keyed_unknown','narrow_address','saved_write','saved_unknown','incoming_join','saved_narrow','call_cursor','typed_call_write','typed_call_atomic','typed_call_unknown')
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
 # LLVM 18 BPF cannot select atomic loads. Check the atomic-read exclusion
 # and retained ordering in LLVM; code generation above covers the other cases.
 (a.out/'atomic.c').write_text(SOURCE+r'word keyed_atomic_read(struct record *p,word key) { p->value=7;return __atomic_load_n((word *)((word)p->link^key),__ATOMIC_RELAXED); }')
 run('atomic-source',[*common,'-emit-llvm','-c',a.out/'atomic.c','-o',a.out/'atomic.bc'])
 run('atomic-types',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/'atomic.bc','-o',a.out/'atomic-typed.bc'],env)
 atom=run('atomic-ir',['llvm-dis-18',a.out/'atomic-typed.bc','-o','-'])
 original_atom=run('atomic-original-ir',['llvm-dis-18',a.out/'atomic.bc','-o','-'])
 assert '__ebpfos_read_' not in body(atom,'keyed_atomic_read')
 assert 'load atomic' in body(atom,'keyed_atomic_read') and 'monotonic' in body(atom,'keyed_atomic_read')
 for text in (original_atom,atom):
  signature=next(l for l in text.splitlines() if l.startswith('define ') and '@keyed_atomic_read(' in l)
  assert 'ebpfos.record.writer.extent' not in signature
 left=[l.strip().split(', !')[0] for l in body(original_atom,'keyed_atomic_read').splitlines() if not 'llvm.dbg.' in l and l.strip()]
 right=[l.strip().split(', !')[0] for l in body(atom,'keyed_atomic_read').splitlines() if not 'llvm.dbg.' in l and l.strip()]
 assert left==right
 summary=dict(writer_contracts=len(accepted),excluded_views=len(excluded),excluded_atomic_reads=1,all_selected_pointer_reads_outlined=True,volatile_preserved=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
