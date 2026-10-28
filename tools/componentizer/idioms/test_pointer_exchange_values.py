from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Full-slot pointer exchange keeps bits, ordering and source restrictions."""
import argparse,json,os,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct slot { char *value; };
struct owned { char *value __attribute__((btf_decl_tag("owner"))); };
struct frozen { char *const value; };
union overlap { char *value; word bits; };
char *saved;
__attribute__((noinline)) void incoming(struct slot *d,char *p) { (void)__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
__attribute__((noinline)) void tagged(struct slot *d,char *p,word flag) { (void)__atomic_exchange_n(&d->value,flag ? (char *)((word)p|1) : p,__ATOMIC_ACQ_REL); }
void literal(struct slot *d) { (void)__atomic_exchange_n(&d->value,(char *)3,__ATOMIC_RELAXED); }
void volatile_exchange(volatile struct slot *d,char *p) { (void)__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
void calls(struct slot *d,char *p,word flag) { tagged(d,p,flag); }
void owned(struct owned *d,char *p) { (void)__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
void frozen(struct frozen *d,char *p) { (void)__atomic_exchange_n((char **)&d->value,p,__ATOMIC_SEQ_CST); }
void mixed(union overlap *d,char *p) { (void)__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
void partial(struct slot *d,char *p) { (void)__atomic_exchange_n((char **)((char *)d+4),p,__ATOMIC_SEQ_CST); }
void unbounded(struct slot *d,char *p,word n) { (void)__atomic_exchange_n(&d[n].value,p,__ATOMIC_SEQ_CST); }
void annotated(struct slot *d,char *p __attribute__((btf_decl_tag("owner")))) { (void)__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
void loaded(struct slot *d,const struct slot *s) { (void)__atomic_exchange_n(&d->value,s->value,__ATOMIC_SEQ_CST); }
void global_address(struct slot *d) { (void)__atomic_exchange_n(&d->value,(char *)&saved,__ATOMIC_SEQ_CST); }
word old_followed(struct slot *d,char *p) { return *__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
void old_escaped(struct slot *d,char *p) { saved=__atomic_exchange_n(&d->value,p,__ATOMIC_SEQ_CST); }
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
 llvm=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter'],text=True).split()
 run('adapter-build',['clang++-18',*llvm,'-std=c++17',Path(__file__).with_suffix('.cpp'),'-o',a.out/'adapter'])
 run('adapter',[a.out/'adapter',a.out/'source.bc',a.out/'pointer.bc'])
 for before,after in [('pointer','typed'),('typed','twice')]:run(after,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-btf-types,verify',a.out/(before+'.bc'),'-o',a.out/(after+'.bc')],env)
 ir=run('ir',['llvm-dis-18',a.out/'typed.bc','-o','-'])
 def body(name):return ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
 accepted=('incoming','tagged','literal','volatile_exchange','mixed');excluded=('owned','frozen','partial','unbounded','annotated','loaded','global_address','old_followed','old_escaped')
 for n in accepted:assert 'atomicrmw' in body(n) and ', i64 ' in body(n) and 'ebpfos.pointer.representation.exchange' in body(n),n
 for n in excluded:assert 'ebpfos.pointer.representation.exchange' not in body(n),n
 assert 'seq_cst' in body('incoming') and 'acq_rel' in body('tagged') and 'monotonic' in body('literal') and 'atomicrmw volatile xchg' in body('volatile_exchange')
 assert assert_same_ir(a.out/'typed.bc', a.out/'twice.bc') is None
 run('packet',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'typed.bc','-o',a.out/'packet.bc'])
 packed=run('packet-ir',['llvm-dis-18',a.out/'packet.bc','-o','-'])
 assert '__ebpfos_scalar_tail_1' in packed and 'ebpfos.source.value-abi' in packed
 assert 'scalar.args' in packed and 'call void @tagged(ptr' in packed
 run('packet-twice',['opt-18','-load-pass-plugin='+str(a.packet_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'packet.bc','-o',a.out/'packet-twice.bc'])
 assert assert_same_ir(a.out/'packet.bc', a.out/'packet-twice.bc') is None
 summary=dict(lowered=len(accepted),excluded=len(excluded),ordering_and_volatile_retained=True,idempotent=True,logical_source_abi_retained=True,stock_admission_claim=False,kvm_execution_claim=False)
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
