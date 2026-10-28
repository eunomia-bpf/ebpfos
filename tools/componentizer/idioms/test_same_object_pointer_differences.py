from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Same-object distances retain scalar offsets and closed output extents."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
SOURCE=r'''
typedef unsigned long word;
struct row { unsigned a,b; };
word direct(struct row *p,word n) { p[2].b=n;return (char *)(p+2)-(char *)p; }
word dynamic(struct row *p,unsigned n) { struct row *q=p+(n&3);q->b=n;return (char *)q-(char *)p; }
word between(struct row *p,unsigned n) { struct row *a=p+(n&3),*b=p+1;a->b=n;return (char *)a-(char *)b; }
word selected(struct row *p,unsigned n) { struct row *q=n&1?p+2:p+4;q->b=n;return (char *)q-(char *)p; }
word joined(struct row *p,unsigned n) { struct row *q;if(n&1){p[1].a=n;q=p+2;}else{p[1].b=n;q=p+4;}q->b=n;return (char *)q-(char *)p; }
word same_base(struct row *p) { return (char *)p-(char *)p; }
word signed_index(struct row *p,int n) { return (char *)(p+n)-(char *)p; }
word different(struct row *p,struct row *q) { p[2].b=1;return (char *)q-(char *)p; }
word foreign_join(struct row *p,struct row *other,unsigned n) { struct row *q=n&1?p+2:other;q->b=n;return (char *)q-(char *)p; }
unsigned truncated(struct row *p,unsigned n) { p[2].b=1;volatile unsigned bits=(unsigned)(word)(p+n);return bits-(unsigned)(word)p; }
word cyclic(struct row *p,unsigned n) { struct row *q=p;while(n--){q->a=n;++q;}return (char *)q-(char *)p; }
word escaped(struct row *p) { p[2].b=1;return (word)(p+2); }
word unbounded(struct row *p,word n) { p[n].b=n;return (char *)(p+n)-(char *)p; }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'image.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 common=['clang-18','-target','bpf','-mcpu=v3','-O1','-Xclang','-disable-llvm-passes','-g','-fno-delete-null-pointer-checks']
 run('source',[*common,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'raw.bc']);run('image',[*common,'-c',a.out/'image.c','-o',a.out/'image.o'])
 run('ssa',['opt-18','-passes=mem2reg,verify',a.out/'raw.bc','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 for before,after in [('source','typed'),('typed','twice')]:
  run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 bodies={s.split('@',1)[1].split('(',1)[0]:s.split('\n}',1)[0] for s in ir.split('define ')[1:]}
 lowered=('direct','dynamic','between','selected','joined','same_base','signed_index','unbounded')
 for name in lowered:assert 'ptrtoint' not in bodies[name],name
 for name in ('different','foreign_join','truncated','cyclic','escaped'):assert 'ptrtoint' in bodies[name],name
 assert 'phi i64' in bodies['joined'] and 'store i32' in bodies['joined']
 assert 'sext i32' in bodies['signed_index']
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'typed.bc','-o',a.out/'typed.o'])
 types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12};tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
 extents={'direct':24,'dynamic':32,'between':32,'selected':40,'joined':40}
 for name,extent in extents.items():
  assert (functions[name],'arg:nonnull',0) in tags,name
  proto=types[types[functions[name]]['target']];pointer=types[struct.unpack_from('<II',proto['payload'])[1]];array=types[pointer['target']]
  assert array['kind']==3 and struct.unpack('<III',array['payload'])[2]==extent,name
 for name in ('different','foreign_join','truncated','cyclic','escaped','unbounded'):assert (functions[name],'arg:nonnull',0) not in tags,name
 for name in extents:assert 'nonnull' not in bodies[name].split('\n',1)[0] and 'dereferenceable' not in bodies[name].split('\n',1)[0]
 # Keep address-width and pointer-model exclusions independent of Clang's
 # own pointer-difference folding. These are test IR, never product parsing.
 for label,layout,pointer,width in [('narrow-address','e-p:64:64','ptr',32),
     ('nonintegral','e-p:64:64-p1:64:64-ni:1','ptr addrspace(1)',64),
     ('narrow-index','e-p:64:64:64:32','ptr',64),('wide-address','e-p:64:64','ptr',128)]:
  text=f'''target datalayout = "{layout}"
target triple = "bpf"
define i{width} @excluded({pointer} %p,i64 %index) {{
 %q = getelementptr i8, {pointer} %p, i64 %index
 %a = ptrtoint {pointer} %p to i{width}
 %b = ptrtoint {pointer} %q to i{width}
 %distance = sub i{width} %b, %a
 ret i{width} %distance
}}
'''
  (a.out/(label+'.ll')).write_text(text)
  result=run(label,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify','-S',a.out/(label+'.ll'),'-o','-'],env)
  assert result.count('ptrtoint')==2,label
 summary=dict(scalar_distance_forms=len(lowered),unlowered_forms=5,writer_extents=extents,unsafe_writer_exclusions=6,pointer_model_exclusions=4,idempotent=True,llvm_nonnull_added=False,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
