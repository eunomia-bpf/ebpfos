from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""User address copies preserve their domain and require closed numeric uses."""
import argparse,json,os,subprocess
from pathlib import Path
SOURCE=r'''
#define USER __attribute__((btf_type_tag("user")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct slot { char USER *value; unsigned size; };
struct plain { char *value; };
struct rcu { char RCU *value; };
struct owned { char USER *value __attribute__((btf_decl_tag("owner"))); };
struct frozen { char USER *const value; };
union overlap { char USER *value; unsigned long bits; };
char USER *escaped;
__attribute__((noinline)) unsigned copy(struct slot *d,char USER *p) { d->value=p; d->size=7; return p!=0; }
void volatile_copy(volatile struct slot *d,char USER *p) { d->value=p; }
void required_copy(struct slot *d __attribute__((btf_decl_tag("arg:nonnull"))),char USER *p) { d->value=p; }
void required_owned(struct owned *d __attribute__((btf_decl_tag("arg:nonnull"))),char USER *p) { d->value=p; }
void explicit_object(struct slot *d __attribute__((btf_decl_tag("arg:trusted"))),char USER *p) { d->value=p; }
void inferred_copy(struct slot *d __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),char USER *p) { d->value=p; }
void inferred_owned(struct owned *d __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable"))),char USER *p) { d->value=p; }
void calls(struct slot *d,char USER *p) { copy(d,p); }
void kernel_domain(struct plain *d,char USER *p) { d->value=p; }
void rcu_domain(struct rcu *d,char USER *p) { d->value=p; }
void different_type(struct slot *d,int USER *p) { d->value=(char USER *)p; }
void owned(struct owned *d,char USER *p) { d->value=p; }
void frozen(struct frozen *d,char USER *p) { *(char USER **)&d->value=p; }
void mixed(union overlap *d,char USER *p) { d->value=p; }
void partial(struct slot *d,char USER *p) { *(char USER **)((char *)d+4)=p; }
void unbounded(struct slot *d,char USER *p,unsigned long n) { d[n].value=p; }
void annotated(struct slot *d,char USER *p __attribute__((btf_decl_tag("owner")))) { d->value=p; }
char follow(struct slot *d,char USER *p) { d->value=p; return *p; }
void escape(struct slot *d,char USER *p) { d->value=p; escaped=p; }
void atomic_copy(struct slot *d,char USER *p) { __atomic_store_n(&d->value,p,__ATOMIC_SEQ_CST); }
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--packet-plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE);(a.out/'image.c').write_text('unsigned long unrelated(unsigned long n){return n;}\n')
 flags=['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks']
 run('source',[*flags,'-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']);run('image',[*flags,'-c',a.out/'image.c','-o',a.out/'image.o'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
 llvm=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','analysis','transformutils'],text=True).split()
 run('prepare-build',['clang++-18',*llvm,'-std=c++17','-I'+str(Path('kernel/tools/lib').resolve()),'-I'+str(Path('kernel/tools/include').resolve()),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'prepare'])
 run('prepare',[a.out/'prepare',a.out/'source.bc',a.out/'prepared.bc'])
 for before,after in [('prepared','typed'),('typed','twice')]:run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 def body(text,name):
  start=next(line for line in text.splitlines() if line.startswith('define ') and '@'+name+'(' in line)
  return text.split(start,1)[1].split('\n}',1)[0]+start
 accepted=('copy','volatile_copy','required_copy','inferred_copy');excluded=('kernel_domain','rcu_domain','different_type','owned','frozen','mixed','partial','unbounded','annotated','follow','escape','atomic_copy','required_owned','explicit_object','inferred_owned')
 for n in accepted:assert 'ebpfos.user.address.copy' in body(ir,n),n
 for n in excluded:assert 'ebpfos.user.address.copy' not in body(ir,n),n
 assert 'store volatile i64' in body(ir,'volatile_copy') and 'btf_type_tag' in ir
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 run('packet',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'typed.bc','-o',a.out/'packet.bc'])
 packed=run('packet-ir',['llvm-dis-18',a.out/'packet.bc','-o','-'])
 assert 'ebpfos.source.value-abi' in body(packed,'copy') and '__ebpfos_scalar_tail_1' in packed
 assert 'scalar.tail = alloca [1 x i64]' in body(packed,'calls') and 'call i32 @copy' in body(packed,'calls')
 run('packet-twice',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'packet.bc','-o',a.out/'packet-twice.bc'])
 assert assert_same_ir(a.out/'packet.bc', a.out/'packet-twice.bc') is None
 summary=dict(lowered=len(accepted),excluded=len(excluded),volatile_retained=True,idempotent=True,logical_source_abi_retained=True,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
