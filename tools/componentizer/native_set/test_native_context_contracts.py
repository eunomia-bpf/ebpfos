"""One source-effect family; all execution-context claims require KVM."""

import argparse,hashlib,json,subprocess,os

from pathlib import Path

commands=[]

controls=[]

def run(args,accepted=(0,),env=None):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);commands.append(dict(argv=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(w/'commands.json').write_text(json.dumps(commands,indent=2))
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
struct ref_object { long value; };
extern struct ref_object *create_reference(long key);
struct ref_object *native_recorded_reference(long key) { return create_reference(key); }
struct ref_object *native_recorded_nullable(long key) { return create_reference(key); }
struct ref_object *source_same_pointer(long key) { return create_reference(key); }
struct ref_object *native_reference_caller(long key) { return native_recorded_reference(key); }

long native_sleep_copy(long x) {return x+3;}
long native_rcu_copy(long x) {return x;}
__attribute__((noinline)) long native_contract_leaf(long x) {return x+7;}
long native_contract_forward(long x) {return native_contract_leaf(x);}
long source_conditional(long x) {might_sleep_if(x);return x;}
long source_locked(long x) {lockdep_assert_held(x);return x;}
long source_user(const char __attribute__((btf_type_tag("user"))) *p) {return p!=0;}
long source_rcu(long x) {RCU_LOCKDEP_WARN((!rcu_read_lock_held()), "held");return x;}
long source_rcu_forward(long x) {return source_rcu(x);}
long source_rcu_assert(long x) {lockdep_assert_in_rcu_reader();return x;}
long source_rcu_conditional(long x) {RCU_LOCKDEP_WARN(!rcu_read_lock_held() && x, "conditional");return x;}
static inline void rcu_read_lock(void) {asm volatile("" ::: "memory");}
static inline void rcu_read_unlock(void) {asm volatile("" ::: "memory");}
void enter_wrapper(void) {rcu_read_lock();}
void exit_wrapper(void) {rcu_read_unlock();}
long source_rcu_local(long x) {rcu_read_lock();long y=source_rcu(x);rcu_read_unlock();return y;}
long source_rcu_local_assert(long x) {rcu_read_lock();lockdep_assert_in_rcu_reader();rcu_read_unlock();return x;}
long source_rcu_before(long x) {long y=source_rcu(x);rcu_read_lock();rcu_read_unlock();return y;}
long source_rcu_after(long x) {rcu_read_lock();rcu_read_unlock();return source_rcu(x);}
long source_rcu_merge(long x) {if(x)rcu_read_lock();long y=source_rcu(x);if(x)rcu_read_unlock();return y;}
long source_rcu_nested(long x) {rcu_read_lock();rcu_read_lock();rcu_read_unlock();long y=source_rcu(x);rcu_read_unlock();return y;}
long source_rcu_opaque(long x) {rcu_read_lock();long y=source_atomic(x);y=source_rcu(y);rcu_read_unlock();return y;}
long source_rcu_full_merge(long x) {if(x)rcu_read_lock();else {rcu_read_lock();rcu_read_lock();rcu_read_unlock();}long y=source_rcu(x);rcu_read_unlock();return y;}
long source_rcu_asm(long x) {rcu_read_lock();asm volatile("" ::: "memory");long y=source_rcu(x);rcu_read_unlock();return y;}
long source_rcu_forward_before(long x) {return source_rcu_before(x);}
static __attribute__((always_inline)) inline long pure_leaf(long x) {return x^42;}
static __attribute__((always_inline)) inline long pure_forward(long x) {return pure_leaf(x);}
static __attribute__((always_inline)) inline void balanced_helper(void) {rcu_read_lock();rcu_read_lock();rcu_read_unlock();rcu_read_unlock();}
extern long external_helper(long);
static __attribute__((always_inline)) inline long writing_helper(long *x) {*x=0;return 1;}
static __attribute__((always_inline)) inline void releasing_helper(void) {rcu_read_unlock();}
static __attribute__((always_inline)) inline long recursive_helper(long x) {return x?recursive_helper(x-1):0;}
__attribute__((weak,noinline)) long weak_helper(long x) {return x+1;}
static void cleanup_scope(long *x) {rcu_read_unlock();}
static __attribute__((always_inline)) inline long cleanup_helper(long x) {long local __attribute__((cleanup(cleanup_scope)))=x;return local;}
long source_rcu_pure_forward(long x) {rcu_read_lock();x=pure_forward(x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_balanced_helper(long x) {rcu_read_lock();balanced_helper();x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_external(long x) {rcu_read_lock();x=external_helper(x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_writing(long x) {rcu_read_lock();x=writing_helper(&x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_releasing(long x) {rcu_read_lock();releasing_helper();x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_recursive(long x) {rcu_read_lock();x=recursive_helper(x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_weak(long x) {rcu_read_lock();x=weak_helper(x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_cleanup(long x) {rcu_read_lock();x=cleanup_helper(x);x=source_rcu(x);rcu_read_unlock();return x;}
long source_rcu_cleanup_direct(long x) {rcu_read_lock();{long local __attribute__((cleanup(cleanup_scope)))=x;(void)local;}return source_rcu(x);}
static void sleep_cleanup(long *x) {source_fault(*x);}
long source_implicit_sleep(long x) {long local __attribute__((cleanup(sleep_cleanup)))=x;return local;}

'''

aliases=[]

names=['source_fault','source_forward','source_sleep','source_atomic','source_conditional','source_locked','source_user','source_rcu','source_rcu_forward','source_rcu_assert','source_rcu_conditional','source_rcu_local','source_rcu_local_assert','source_rcu_before','source_rcu_after','source_rcu_merge','source_rcu_nested','source_rcu_opaque','source_rcu_full_merge','source_rcu_forward_before','source_rcu_asm','source_rcu_pure_forward','source_rcu_balanced_helper','source_rcu_external','source_rcu_writing','source_rcu_releasing','source_rcu_recursive','source_rcu_weak','source_rcu_cleanup','source_rcu_cleanup_direct','source_implicit_sleep']

required={'source_rcu','source_rcu_forward','source_rcu_assert','source_rcu_before','source_rcu_after','source_rcu_merge','source_rcu_opaque','source_rcu_forward_before','source_rcu_asm','source_rcu_external','source_rcu_writing','source_rcu_releasing','source_rcu_recursive','source_rcu_weak','source_rcu_cleanup','source_rcu_cleanup_direct'}

preserved={'source_rcu_local','source_rcu_local_assert','source_rcu_nested','source_rcu_full_merge','source_rcu_pure_forward','source_rcu_balanced_helper'}

prelude='#define NATIVE_FUNCTION(...)\n#define NATIVE_POINTEE_TAG(native,index,tag) tag,\nconst char *tags[]={\n'


def main():
    global a, after, alias, args, bad, base, before, by, changes, e, effect, entries, existing, f, fact, facts, infer, initializer, invalid, invalid_result, known, legacy, n, name, named, old, other, p, pending, pending_args, pending_names, r, row, selected, stale, suffix, target, unmatched, variant, w, wrapper, wrong, wrong_scopes, x, y
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['tools','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    (w/'family.c').write_text(source)
    run(['clang-18','-O1','-g','-fvisibility=hidden','-emit-llvm','-c',w/'family.c','-o',w/'native.bc'])
    run(['llc-18','-filetype=obj',w/'native.bc','-o',w/'native.o'])
    run([a.pahole,'-j1','--btf_features=encode_force,var,global_var,optimized_func,consistent_func','--btf_encode_detached='+str(w/'native.btf'),w/'native.o'])
    run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'source.json',w/'family.c'])
    facts=json.loads((w/'source.json').read_text())
    by={x['function']:x for x in facts}
    for wrapper,target in [('enter_wrapper','bpf_rcu_read_lock'),('exit_wrapper','bpf_rcu_read_unlock')]:
     f=by[wrapper]['forwarding_scope'];aliases.append(dict(source_kind='function',source_function=f['function'],stock_function=target,source_md5=f['source_md5'],source_line=f['line'],source_body_sha256=f['configured_body_sha256']))
    (w/'scopes.json').write_text(json.dumps(dict(aliases=aliases)))
    run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'source.json',w/'family.c'],env={**os.environ,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'scopes.json')})
    facts=json.loads((w/'source.json').read_text())
    by={x['function']:x for x in facts}
    check('compiled-out inline fault marker survives',by['source_fault']['effects'][0]['effect']=='may_sleep')
    check('compiled-out sleep marker survives',by['source_sleep']['effects'][0]['effect']=='may_sleep')
    check('conditional diagnostic is not unconditional sleepability',all(e['effect']=='conditional_may_sleep'for e in by['source_conditional']['effects']))
    check('exact RCU warning predicate survives configuration',by['source_rcu']['effects'][0]['effect']=='requires_rcu')
    check('conditional RCU predicate stays unresolved',by['source_rcu_conditional']['effects'][0]['effect']=='conditional_rcu_obligation')
    base=''.join('NATIVE_FUNCTION('+n+', '+n+', KF_DESTRUCTIVE)\n'for n in names)+'NATIVE_POINTEE_TAG(source_user, 0, "user")\n'
    (w/'base.def').write_text(base)
    def infer(label,definition=w/'base.def',facts=w/'source.json',expected=4):
     args=[a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',definition,w/'native.bc',w/(label+'.def'),w/(label+'.json'),facts];run(args);r=json.loads((w/(label+'.json')).read_text());check(label,r['added_sleepable']==expected);return r
    r=infer('inferred')
    check('source call chain propagates duty',{x['function']for x in r['functions']if x['add_sleepable']}=={'source_fault','source_forward','source_sleep','source_implicit_sleep'})
    pending_names={x['function']for x in r['pending_native_contracts']}
    check('unmodeled locking and conditional effects stay pending at matched native boundaries',{'source_locked','source_conditional','source_rcu_conditional'}<=pending_names and 'source_atomic'not in pending_names)
    (w/'pending-alias.def').write_text('NATIVE_FUNCTION(source_locked, native_sleep_copy, KF_DESTRUCTIVE)\n')
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'pending-alias.def','-',w/'pending-alias-out.def',w/'pending-alias.json',w/'source.json'])
    check('unmodeled source duty follows a checked physical ABI alias',{x['function']for x in json.loads((w/'pending-alias.json').read_text())['pending_native_contracts']}=={'native_sleep_copy'})
    stale=json.loads((w/'source.json').read_text())
    for fact in stale:fact['source_md5']='0'*32
    (w/'pending-stale.json').write_text(json.dumps(stale))
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'pending-alias.def','-',w/'pending-stale-out.def',w/'pending-stale-report.json',w/'pending-stale.json'])
    check('a mismatched source scope supplies no pending contract',not json.loads((w/'pending-stale-report.json').read_text())['pending_native_contracts'])
    (w/'alias.def').write_text('NATIVE_FUNCTION(source_sleep, native_sleep_copy, KF_DESTRUCTIVE)\nNATIVE_FUNCTION(native_rcu_copy, native_rcu_copy, KF_DESTRUCTIVE)\nNATIVE_ALIAS(source_rcu, native_rcu_copy)\n')
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'alias.def','-',w/'alias-out.def',w/'alias.json',w/'source.json'])
    alias=json.loads((w/'alias.json').read_text())
    check('physical ABI aliases retain their source sleepability',alias['added_sleepable']==1 and any(x['function']=='native_sleep_copy'and x['require_sleepable']for x in alias['required_contexts']))
    check('source aliases retain RCU duties without granting pointer kinds',alias['added_rcu_protected']==1 and any(x['function']=='native_rcu_copy'and x['require_rcu_protected']for x in alias['required_contexts']))
    (w/'registration-only.def').write_text('NATIVE_FUNCTION(native_sleep_copy, native_sleep_copy, 0)\n')
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'registration-only.def','-',w/'composed-source.def',w/'composed-source.json',w/'source.json','--source-catalog='+str(w/'alias.def')])
    check('compiler-selected origins compose with a full registration catalog',json.loads((w/'composed-source.json').read_text())['added_sleepable']==1 and (w/'composed-source.def').read_text().count('NATIVE_FUNCTION(')==1)
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'composed-source.def','-',w/'composed-repeat.def',w/'composed-repeat.json',w/'source.json','--source-catalog='+str(w/'alias.def')])
    check('composed source contracts reach a stable fixed point',json.loads((w/'composed-repeat.json').read_text())['added_sleepable']==0 and (w/'composed-repeat.def').read_bytes()==(w/'composed-source.def').read_bytes())
    (w/'known-context.def').write_text('NATIVE_FUNCTION(source_sleep, native_sleep_copy, KF_SLEEPABLE | KF_RCU_PROTECTED | KF_RELEASE)\n')
    (w/'known-registration.def').write_text('NATIVE_FUNCTION(native_sleep_copy, native_sleep_copy, 0)\nNATIVE_FUNCTION(source_sleep, source_sleep, 0)\n')
    (w/'empty-source.json').write_text('[]')
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'known-registration.def','-',w/'known-context-out.def',w/'known-context.json',w/'empty-source.json','--effects=sleep','--source-catalog='+str(w/'known-context.def')])
    known=json.loads((w/'known-context.json').read_text())
    named={x['function']:x for x in known['required_contexts']}
    check('selected existing requirements survive effect selection',named['native_sleep_copy']['require_sleepable'] and named['native_sleep_copy']['require_rcu_protected'] and named['native_sleep_copy']['require_release'])
    check('reference release is not propagated across source aliases',not named['source_sleep']['require_release'] and known['inherited_release']==1)
    (w/'known-reference.def').write_text('NATIVE_FUNCTION(source_same_pointer, native_recorded_reference, KF_ACQUIRE | KF_RET_NULL)\nNATIVE_FUNCTION(native_recorded_nullable, native_recorded_nullable, KF_RET_NULL)\n')
    (w/'reference-registration.def').write_text('NATIVE_FUNCTION(native_recorded_reference, native_recorded_reference, 0)\nNATIVE_FUNCTION(source_same_pointer, source_same_pointer, 0)\nNATIVE_FUNCTION(native_reference_caller, native_reference_caller, 0)\nNATIVE_FUNCTION(native_recorded_nullable, native_recorded_nullable, 0)\n')
    for mode in ['sleep', 'rcu']:
     output=w/('recorded-reference-'+mode)
     run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'reference-registration.def','-',str(output)+'.def',str(output)+'.json',w/'empty-source.json','--effects='+mode,'--source-catalog='+str(w/'known-reference.def')])
     recorded=json.loads(Path(str(output)+'.json').read_text())
     check('recorded acquisition survives '+mode+' selection at its Native boundary',
           {row['function'] for row in recorded['required_contexts'] if row.get('require_acquire')}=={'native_recorded_reference'} and
           {row['function'] for row in recorded['required_contexts'] if row.get('require_ret_null')}=={'native_recorded_reference','native_recorded_nullable'})
     check('retention reports actual registration additions for '+mode,
           {row['function'] for row in recorded['functions'] if row['add_acquire']}=={'native_recorded_reference'} and
           {row['function'] for row in recorded['functions'] if row['add_ret_null']}=={'native_recorded_reference','native_recorded_nullable'})
     run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',str(output)+'.def','-',str(output)+'-repeat.def',str(output)+'-repeat.json',w/'empty-source.json','--effects='+mode])
     repeated=json.loads(Path(str(output)+'-repeat.json').read_text())
     check('recorded acquisition retention is idempotent for '+mode,not repeated['functions'] and recorded['required_contexts']==repeated['required_contexts'] and Path(str(output)+'.def').read_bytes()==Path(str(output)+'-repeat.def').read_bytes())
    (w/'existing-context.def').write_text('NATIVE_FUNCTION(native_contract_leaf, native_contract_leaf, KF_SLEEPABLE)\nNATIVE_FUNCTION(native_contract_forward, native_contract_forward, 0)\n')
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'existing-context.def','-',w/'existing-context-out.def',w/'existing-context.json',w/'source.json'])
    existing=json.loads((w/'existing-context.json').read_text())
    check('native call graphs compose previously registered sleepability',existing['added_sleepable']==1 and any(x['function']=='native_contract_forward'and x['require_sleepable']for x in existing['required_contexts']))
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'base.def','-',w/'no-census.def',w/'no-census.json',w/'source.json'])
    check('native construction retains complete requirements without a caller census',(w/'no-census.def').read_bytes()==(w/'inferred.def').read_bytes() and json.loads((w/'no-census.json').read_text())['required_contexts']==r['required_contexts'])
    check('omitted caller census does not invent compiled callers',not json.loads((w/'no-census.json').read_text())['compiled_contexts'] and not json.loads((w/'no-census.json').read_text())['linked_boundaries'])
    check('source RCU duty propagates without granting pointer kinds',r['added_rcu_protected']==len(required) and {x['function']for x in r['functions']if x['add_rcu_protected']}==required)
    run(['llvm-extract-18','--func=source_atomic',w/'native.bc','-o',w/'sparse.bc'])
    run(['llc-18','-filetype=obj',w/'sparse.bc','-o',w/'sparse.o'])
    run([a.pahole,'--btf_encode_detached='+str(w/'sparse.btf'),w/'sparse.o'])
    run([a.tools/'native-context-contracts',w/'native.bc',w/'sparse.btf',w/'reference-registration.def','-',w/'reference-pending.def',w/'reference-pending.json',w/'empty-source.json','--before-export','--effects=sleep','--source-catalog='+str(w/'known-reference.def')])
    reference_pending=json.loads((w/'reference-pending.json').read_text())
    check('recorded reference requirements survive before ABI export',
          {row['function'] for row in reference_pending['required_contexts'] if row['require_acquire']}=={'native_recorded_reference'} and
          all(not row['registration_permitted'] for row in reference_pending['pending_interfaces']) and
          all(not row['prototype_ready'] and row['native_btf_id']==0 for row in reference_pending['functions']))
    pending_args=[a.tools/'native-context-contracts',w/'native.bc',w/'sparse.btf',w/'base.def','-',w/'pending.def',w/'pending.json',w/'source.json']
    run(pending_args)
    before=json.loads((w/'pending.json').read_text())
    check('ordinary mode still requires a matching encoded interface',before['added_sleepable']==before['added_rcu_protected']==0)
    run([*pending_args,'--before-export'])
    pending=json.loads((w/'pending.json').read_text())
    check('pre-export source duties survive absent BTF',pending['added_sleepable']==r['added_sleepable'] and pending['added_rcu_protected']==r['added_rcu_protected'])
    check('pending prototype supplies no registration permission',all(not x['registration_permitted'] for x in pending['pending_interfaces']) and {'source_fault','source_rcu'}<={x['function'] for x in pending['pending_interfaces']})
    check('pending positive duties are not assigned invented BTF IDs',all(x['native_btf_id']==0 and not x['prototype_ready'] for x in pending['functions']))
    check('locally satisfied RCU obligations do not become entry duties',not any(x['function']in preserved for x in r['functions']))
    check('known inline helpers compose without clearing the outer scope',all(any(x['callee']=='source_rcu'and x['local_rcu_held']for x in by[name]['rcu_call_sites'])for name in ['source_rcu_pure_forward','source_rcu_balanced_helper']))
    check('separately callable helpers retain their independent replacement boundary',any(x['callee']=='source_rcu'and not x['local_rcu_held']for x in by['source_rcu_opaque']['rcu_call_sites']))
    check('opaque,writing,unbalanced,recursive and weak helpers grant no preservation',all(any(x['callee']=='source_rcu'and not x['local_rcu_held']for x in by['source_rcu_'+suffix]['rcu_call_sites'])for suffix in ['external','writing','releasing','recursive','weak']))
    check('implicit C cleanup calls grant no preservation',any(x['callee']=='source_rcu'and not x['local_rcu_held']for x in by['source_rcu_cleanup']['rcu_call_sites']))
    check('cleanup on the caller path invalidates local protection',any(x['callee']=='source_rcu'and not x['local_rcu_held']for x in by['source_rcu_cleanup_direct']['rcu_call_sites']))
    check('implicit C cleanup propagates its source context duty','sleep_cleanup'in by['source_implicit_sleep']['calls'])
    legacy=json.loads((w/'source.json').read_text())
    for row in legacy:
     row.pop('rcu_call_sites',None)
     for effect in row.get('effects',[]):effect.pop('local_rcu_held',None)
    (w/'legacy-source.json').write_text(json.dumps(legacy))
    old=infer('legacy source',facts=w/'legacy-source.json')
    check('legacy local scopes cannot erase entry duties',old['added_rcu_protected']==22)
    check('protected nested calls retain the outer scope',any(x['callee']=='source_rcu' and x['local_rcu_held']for x in by['source_rcu_nested']['rcu_call_sites']))
    check('merge requires every predecessor to hold RCU',any(x['callee']=='source_rcu' and not x['local_rcu_held']for x in by['source_rcu_merge']['rcu_call_sites']))
    wrong_scopes=json.loads((w/'scopes.json').read_text())
    for row in wrong_scopes['aliases']:row['source_body_sha256']='0'*64
    (w/'wrong-scopes.json').write_text(json.dumps(wrong_scopes))
    run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/'wrong-scopes-source.json',w/'family.c'],env={**os.environ,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/'wrong-scopes.json')})
    unmatched=infer('unmatched scopes',facts=w/'wrong-scopes-source.json')
    check('unmatched scope identities grant no local protection',unmatched['added_rcu_protected']==22)
    for variant in ['empty','conflicting']:
     invalid=json.loads((w/'scopes.json').read_text())
     if variant=='empty':
      for row in invalid['aliases']:row['source_body_sha256']=''
     else:
      for row in list(invalid['aliases']):
       other=dict(row);other['stock_function']='bpf_rcu_read_unlock'if row['stock_function']=='bpf_rcu_read_lock'else 'bpf_rcu_read_lock';invalid['aliases'].append(other)
     (w/(variant+'-scopes.json')).write_text(json.dumps(invalid))
     run(['clang-18','-fsyntax-only','-Xclang','-load','-Xclang',a.tools/'source-context.so','-Xclang','-add-plugin','-Xclang','ebpfos-source-context-effects','-Xclang','-plugin-arg-ebpfos-source-context-effects','-Xclang',w/(variant+'-source.json'),w/'family.c'],env={**os.environ,'EBPFOS_STOCK_SOURCE_SCOPES':str(w/(variant+'-scopes.json'))})
     invalid_result=infer(variant+' scopes',facts=w/(variant+'-source.json'))
     check(variant+' scope identities grant no protection',invalid_result['added_rcu_protected']==22)
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'base.def',w/'native.bc',w/'rcu-only.def',w/'rcu-only.json',w/'source.json','--effects=rcu'])
    selected=json.loads((w/'rcu-only.json').read_text())
    check('effect selection retains other classes without applying candidates',selected['added_sleepable']==0 and selected['added_rcu_protected']==len(required) and selected['deferred_sleepable_candidates']==4)
    run([a.tools/'native-context-contracts',w/'native.bc',w/'native.btf',w/'base.def',w/'native.bc',w/'invalid.def',w/'invalid.json',w/'source.json','--effects=invalid'],accepted=(2,))
    check('unknown effect selection emits no partial registry',not(w/'invalid.def').exists())
    (w/'tag-literals.c').write_text(prelude+(w/'inferred.def').read_text()+'};\n')
    run(['clang-18','-fsyntax-only',w/'tag-literals.c'])
    check('pointee tags remain C string literals',True)
    check('locking assertion remains an unmodeled obligation',any(x['function']=='source_locked'and not x['enforced']for x in r['unmodeled_source_obligations']))
    infer('repeat',definition=w/'inferred.def',expected=0)
    check('registry repeat is exact',(w/'repeat.def').read_bytes()==(w/'inferred.def').read_bytes())
    wrong=json.loads((w/'source.json').read_text())
    for row in wrong:row['source_md5']='0'*32
    (w/'wrong-source.json').write_text(json.dumps(wrong))
    infer('wrong source',facts=w/'wrong-source.json',expected=0)
    entries=r['functions']
    initializer=','.join('{'+str(x['native_btf_id'])+',0}'for x in entries)
    (w/'metadata.c').write_text('struct pair {unsigned id,flags;}; struct set {unsigned count,flags;struct pair pairs['+str(len(entries))+'];};const struct set ebpfos_native_ids __attribute__((section(".BTF_ids"),used))={'+str(len(entries))+',1,{'+initializer+'}};\n')
    run(['clang-18','-c',w/'metadata.c','-o',w/'metadata.o'])
    run(['llvm-objcopy-18','--add-section','.BTF='+str(w/'native.btf'),w/'native.o',w/'typed.o'])
    run(['ld.lld-18','-r',w/'typed.o',w/'metadata.o','-o',w/'image.o'])
    before=(w/'image.o').read_bytes()
    run([a.tools/'apply-context-flags',w/'image.o',w/'inferred.json',w/'flags.json'])
    after=(w/'image.o').read_bytes()
    changes=[(x,y)for x,y in zip(before,after)if x!=y]
    check('only stock sleepability and RCU-protection bits change',len(before)==len(after)and len(changes)==len(required)+4 and sorted(x^y for x,y in changes)==[8]*len(required)+[32]*4)
    check('RCU pointer-kind acceptance is never added',all(not(x['after_flags']&128)for x in json.loads((w/'flags.json').read_text())['functions']))
    (w/'inherited.o').write_bytes(before)
    run([a.tools/'apply-context-flags',w/'inherited.o',w/'repeat.json',w/'inherited-flags.json'])
    check('relinked old metadata retains every previously required context',json.loads((w/'repeat.json').read_text())['functions']==[] and (w/'inherited.o').read_bytes()==after)
    run([a.tools/'apply-context-flags',w/'image.o',w/'inferred.json',w/'flags-repeat.json'])
    check('flag repeat changes nothing',json.loads((w/'flags-repeat.json').read_text())['changed']==0 and(w/'image.o').read_bytes()==after)
    bad=json.loads((w/'inferred.json').read_text())
    bad['required_contexts'].append(dict(function='missing',require_sleepable=True))
    (w/'bad.json').write_text(json.dumps(bad))
    run([a.tools/'apply-context-flags',w/'image.o',w/'bad.json',w/'bad-report.json'],accepted=(3,4))
    check('unresolved contract writes no partial flags',(w/'image.o').read_bytes()==after)
    (w/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),failures=0)))
