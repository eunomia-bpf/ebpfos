#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One source-effect family; all execution-context claims require KVM."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for name in ['tools','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);commands=[];controls=[]
def run(args,accepted=(0,)):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);commands.append(dict(argv=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(w/'commands.json').write_text(json.dumps(commands,indent=2))
 assert r.returncode in accepted,(args,r.returncode,r.stderr);return r
def check(name,value):
 assert value,name;controls.append(dict(control=name,passed=True))
source='''static inline void might_fault(void) {}
#define might_sleep() do {} while (0)
#define might_sleep_if(x) do { if (x) might_sleep(); } while (0)
#define lockdep_assert_held(x) ((void)0)
#define RCU_LOCKDEP_WARN(condition,message) ((void)0)
#define lockdep_assert_in_rcu_reader() ((void)0)
__attribute__((noinline)) long source_fault(long x) {might_fault();return x+1;}
long source_forward(long x) {return source_fault(x);}
long source_sleep(long x) {might_sleep();return x+3;}
long source_atomic(long x) {return x^42;}
long source_conditional(long x) {might_sleep_if(x);return x;}
long source_locked(long x) {lockdep_assert_held(x);return x;}
long source_user(const char __attribute__((btf_type_tag("user"))) *p) {return p!=0;}
long source_rcu(long x) {RCU_LOCKDEP_WARN((!rcu_read_lock_held()), "held");return x;}
long source_rcu_forward(long x) {return source_rcu(x);}
long source_rcu_assert(long x) {lockdep_assert_in_rcu_reader();return x;}
long source_rcu_conditional(long x) {RCU_LOCKDEP_WARN(!rcu_read_lock_held() && x, "conditional");return x;}
void rcu_read_lock(void);void rcu_read_unlock(void);
long source_rcu_local(long x) {rcu_read_lock();long y=source_rcu(x);rcu_read_unlock();return y;}
long source_rcu_local_assert(long x) {rcu_read_lock();lockdep_assert_in_rcu_reader();rcu_read_unlock();return x;}
'''
(w/'family.c').write_text(source)
run(['clang-18','-O1','-g','-fvisibility=hidden','-emit-llvm','-c',w/'family.c','-o',w/'native.bc'])
run(['llc-18','-filetype=obj',w/'native.bc','-o',w/'native.o'])
run([a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func','--btf_encode_detached='+str(w/'native.btf'),w/'native.o'])
run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'source.json',w/'family.c'])
facts=json.loads((w/'source.json').read_text());by={x['function']:x for x in facts}
check('compiled-out inline fault marker survives',by['source_fault']['effects'][0]['effect']=='may_sleep')
check('compiled-out sleep marker survives',by['source_sleep']['effects'][0]['effect']=='may_sleep')
check('conditional diagnostic is not unconditional sleepability',all(e['effect']=='conditional_may_sleep'for e in by['source_conditional']['effects']))
check('exact RCU warning predicate survives configuration',by['source_rcu']['effects'][0]['effect']=='requires_rcu')
check('conditional RCU predicate stays unresolved',by['source_rcu_conditional']['effects'][0]['effect']=='conditional_rcu_obligation')
names=['source_fault','source_forward','source_sleep','source_atomic','source_conditional','source_locked','source_user','source_rcu','source_rcu_forward','source_rcu_assert','source_rcu_conditional','source_rcu_local','source_rcu_local_assert'];base=''.join('NATIVE_FUNCTION('+n+', '+n+', KF_DESTRUCTIVE)\n'for n in names)+'NATIVE_POINTEE_TAG(source_user, 0, "user")\n';(w/'base.def').write_text(base)
def infer(label,definition=w/'base.def',facts=w/'source.json',expected=3):
 args=[a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',definition,w/'native.bc',w/(label+'.def'),w/(label+'.json'),facts];run(args);r=json.loads((w/(label+'.json')).read_text());check(label,r['added_sleepable']==expected);return r
r=infer('inferred');check('source call chain propagates duty',{x['function']for x in r['functions']if x['add_sleepable']}=={'source_fault','source_forward','source_sleep'})
check('source RCU duty propagates without granting pointer kinds',r['added_rcu_protected']==3 and {x['function']for x in r['functions']if x['add_rcu_protected']}=={'source_rcu','source_rcu_forward','source_rcu_assert'})
check('locally satisfied RCU obligations do not become entry duties',not any(x['function'].startswith('source_rcu_local')for x in r['functions']))
run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'base.def',w/'native.bc',w/'rcu-only.def',w/'rcu-only.json',w/'source.json','--effects=rcu'])
selected=json.loads((w/'rcu-only.json').read_text())
check('effect selection retains other classes without applying candidates',selected['added_sleepable']==0 and selected['added_rcu_protected']==3 and selected['deferred_sleepable_candidates']==3)
run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'base.def',w/'native.bc',w/'invalid.def',w/'invalid.json',w/'source.json','--effects=invalid'],accepted=(2,))
check('unknown effect selection emits no partial registry',not(w/'invalid.def').exists())
prelude='#define NATIVE_FUNCTION(...)\n#define NATIVE_POINTEE_TAG(native,index,tag) tag,\nconst char *tags[]={\n'
(w/'tag-literals.c').write_text(prelude+(w/'inferred.def').read_text()+'};\n')
run(['clang-18','-fsyntax-only',w/'tag-literals.c']);check('pointee tags remain C string literals',True)
check('locking assertion remains an unmodeled obligation',any(x['function']=='source_locked'and not x['enforced']for x in r['unmodeled_source_obligations']))
infer('repeat',definition=w/'inferred.def',expected=0);check('registry repeat is exact',(w/'repeat.def').read_bytes()==(w/'inferred.def').read_bytes())
wrong=json.loads((w/'source.json').read_text())
for row in wrong:row['source_md5']='0'*32
(w/'wrong-source.json').write_text(json.dumps(wrong));infer('wrong source',facts=w/'wrong-source.json',expected=0)
# The same family supplies actual ELF registration storage for the metadata
# encoder. No mock verifier or generated kernel function is involved.
entries=r['functions'];initializer=','.join('{'+str(x['native_btf_id'])+',0}'for x in entries)
(w/'metadata.c').write_text('struct pair {unsigned id,flags;}; struct set {unsigned count,flags;struct pair pairs['+str(len(entries))+'];};const struct set ebpfos_native_ids __attribute__((section(".BTF_ids"),used))={'+str(len(entries))+',1,{'+initializer+'}};\n')
run(['clang-18','-c',w/'metadata.c','-o',w/'metadata.o']);run(['llvm-objcopy-18','--add-section','.BTF='+str(w/'native.btf'),w/'native.o',w/'typed.o']);run(['ld.lld-18','-r',w/'typed.o',w/'metadata.o','-o',w/'image.o'])
before=(w/'image.o').read_bytes();run([a.tools/'apply-context-flags',w/'image.o',w/'inferred.json',w/'flags.json']);after=(w/'image.o').read_bytes();changes=[(x,y)for x,y in zip(before,after)if x!=y]
check('only stock sleepability and RCU-protection bits change',len(before)==len(after)and len(changes)==6 and sorted(x^y for x,y in changes)==[8,8,8,32,32,32])
check('RCU pointer-kind acceptance is never added',all(not(x['after_flags']&128)for x in json.loads((w/'flags.json').read_text())['functions']))
(w/'inherited.o').write_bytes(before);run([a.tools/'apply-context-flags',w/'inherited.o',w/'repeat.json',w/'inherited-flags.json'])
check('relinked old metadata retains every previously required context',json.loads((w/'repeat.json').read_text())['functions']==[] and (w/'inherited.o').read_bytes()==after)
run([a.tools/'apply-context-flags',w/'image.o',w/'inferred.json',w/'flags-repeat.json']);check('flag repeat changes nothing',json.loads((w/'flags-repeat.json').read_text())['changed']==0 and(w/'image.o').read_bytes()==after)
bad=json.loads((w/'inferred.json').read_text());bad['required_contexts'].append(dict(function='missing',require_sleepable=True));(w/'bad.json').write_text(json.dumps(bad));run([a.tools/'apply-context-flags',w/'image.o',w/'bad.json',w/'bad-report.json'],accepted=(3,4));check('unresolved contract writes no partial flags',(w/'image.o').read_bytes()==after)
(w/'controls.json').write_text(json.dumps(controls,indent=2));print(json.dumps(dict(controls=len(controls),failures=0)))
