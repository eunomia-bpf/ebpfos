from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Enclosing source views describe required tail extents, without pointee authority."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
from test_elf_types import sections
SOURCE=r'''
typedef unsigned long word;
struct node { word tag; struct node *next; };
struct enclosing { word prefix[2]; struct node node; word value,guard; };
struct zero { struct node node; word value; };
struct frozen { word prefix[2]; struct node node; const word value; };
struct owned { word prefix[2]; struct node node; word value __attribute__((btf_decl_tag("owner"))); };
struct wrong_node { word tag; struct node *next; };
struct wrong { word prefix[2]; struct wrong_node node; word value; };
#define VIEW(p,T,field) ((T *)((char *)(p)-__builtin_offsetof(T,field)))
word tail_write(struct node *p,word n) { struct enclosing *v=VIEW(p,struct enclosing,node); v->value+=n;return v->value; }
word zero_write(struct node *p,word n) { struct zero *v=VIEW(p,struct zero,node); v->value+=n;return v->value; }
word tail_atomic(struct node *p,word n) { struct enclosing *v=VIEW(p,struct enclosing,node); return __atomic_fetch_or(&v->value,n,__ATOMIC_SEQ_CST); }
word tail_volatile(struct node *p,word n) { struct enclosing *v=VIEW(p,struct enclosing,node); *(volatile word *)&v->value=n;return *(volatile word *)&v->value; }
word nested_read(struct node *p,word n) { struct enclosing *v=VIEW(p,struct enclosing,node); word child=p->next ? p->next->tag : 0;v->value+=n+child;return v->value; }
void negative_access(struct node *p) { struct enclosing *v=VIEW(p,struct enclosing,node);v->prefix[0]=1;v->value=2; }
void optional(struct node *p) { if(p) { struct enclosing *v=VIEW(p,struct enclosing,node);v->value=1; } }
void frozen_field(struct node *p) { struct frozen *v=VIEW(p,struct frozen,node);*(word *)&v->value=1; }
void owned_field(struct node *p) { struct owned *v=VIEW(p,struct owned,node);v->value=1; }
void wrong_member(struct node *p) { struct wrong *v=VIEW(p,struct wrong,node);v->value=1; }
void wrong_offset(struct node *p) { struct enclosing *v=(void *)((char *)p-8);v->value=1; }
void const_root(const struct node *p) { struct enclosing *v=VIEW(p,struct enclosing,node);v->value=1; }
void pointer_write(struct node *p,struct node *q) { struct enclosing *v=VIEW(p,struct enclosing,node);v->node.next=q;v->value=1; }
void pointee_write(struct node *p) { struct enclosing *v=VIEW(p,struct enclosing,node);p->next->tag=2;v->value=1; }
extern void external(struct enclosing *);
void unknown_call(struct node *p) { struct enclosing *v=VIEW(p,struct enclosing,node);v->value=1;external(v); }
struct enclosing *saved;
void escape_view(struct node *p) { struct enclosing *v=VIEW(p,struct enclosing,node);saved=v;v->value=1; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--driver',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'unrelated.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 flags=['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks']
 run('source',[*flags,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('original-object',[*flags,'-c',a.out/'source.c','-o',a.out/'source.o']);run('image',[*flags,'-c',a.out/'unrelated.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
  run(after+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(after+'.bc'),'-o',a.out/(after+'.o')])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12};tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 positive={'tail_write':32,'zero_write':24,'tail_atomic':32,'tail_volatile':32,'nested_read':32}
 excluded=('negative_access','optional','frozen_field','owned_field','wrong_member','wrong_offset','const_root','pointer_write','pointee_write','unknown_call','escape_view')
 for name,extent in positive.items():
  assert (functions[name],'arg:nonnull',0) in tags,name
  prototype=types[types[functions[name]]['target']];pointer=types[struct.unpack_from('<II',prototype['payload'])[1]];storage=types[pointer['target']]
  assert storage['kind']==3 and struct.unpack('<III',storage['payload'])[2]==extent,(name,storage)
 # Required-memory inference can also annotate these source dereferences.
 ir=run('typed-ir',['llvm-dis-18',a.out/'typed.bc','-o','-']);assert 'atomicrmw or' in ir and 'seq_cst' in ir and 'load volatile' in ir and 'store volatile' in ir
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 # Pointer reads are outlined through the existing word readers. Scalar-only
 # writers retain their original executable sections; symbol offsets may move.
 def function_bytes(label,path):
  table=sections(path.read_bytes())[1];symbols=run(label,['llvm-readelf-18','--symbols','--wide',path]);result={}
  for line in symbols.splitlines():
   fields=line.split()
   if len(fields)>=8 and fields[3]=='FUNC' and fields[6].isdigit():
    # All these C functions are in .text; take the actual ELF symbol interval.
    start=int(fields[1],16);size=int(fields[2]);result[fields[-1]]=table['.text'][1][start:start+size]
  return result
 original=function_bytes('original-symbols',a.out/'source.o');typed=function_bytes('typed-symbols',a.out/'typed.o')
 for name in ('tail_write','zero_write','tail_atomic','tail_volatile'):assert original[name]==typed[name],name
 for name in positive:
  line=next(x for x in ir.splitlines() if x.startswith('define ') and '@'+name+'(' in x);assert 'nonnull' not in line and 'dereferenceable' not in line
 if a.driver:
  # The image's native pointer names one node; the compiled ABI names the
  # suffix containing its enclosing scalar fields. The never-run entry must
  # allocate the latter before requesting independent stock verification.
  for source,name in [('source','tail_write'),('typed','tail_write'),('typed','zero_write')]:
   destination=a.out/(source+'-'+name+'-entry.bc')
   run(source+'-'+name+'-driver',[a.driver.resolve(),'--input',a.out/(source+'.bc'),'--entry',name,'--btf',a.out/'source.o','--out',destination])
   driver=run(source+'-'+name+'-entry',['llvm-dis-18',destination,'-o','-'])
   extent=positive[name];assert '@__wk_arg_0 = internal global ['+str(extent)+' x i8] zeroinitializer' in driver,driver
 (a.out/'summary.json').write_text(json.dumps(dict(enclosing_writers=len(positive),other_source_views=len(excluded),original_tail_extents=positive,stock_test_entry_extents_checked=bool(a.driver),scalar_writer_executable_bytes_identical=True,atomic_and_volatile_preserved=True,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False),indent=2)+'\n');print((a.out/'summary.json').read_text())
