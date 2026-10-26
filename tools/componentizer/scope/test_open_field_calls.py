#!/usr/bin/env python3
"""Exercise source field identity, effects and actual host callback behavior."""
import argparse,contextlib,json,re,subprocess,tempfile
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path)
    a=p.parse_args();tool=a.tool.resolve()
    if a.out:a.out.mkdir(parents=True,exist_ok=True)
    manager=contextlib.nullcontext(str(a.out.resolve()))if a.out else tempfile.TemporaryDirectory(prefix='scope-open-fields-',dir='/var/tmp/ebpfos-p')
    with manager as directory:
        w=Path(directory);source=w/'source.c';bc=w/'source.bc';btf=w/'source.o'
        source.write_text('''
struct object { long value; };
typedef long (*callback)(struct object *, long);
struct operations { callback method; };
struct volatile_operations { callback volatile method; };
long plain(struct operations *ops, struct object *object, long value) {
  return ops->method(object, value);
}
long plain_second(struct operations *ops, struct object *object, long value) {
  return ops->method(object, value+1);
}
long volatile_source(struct volatile_operations *ops, struct object *object, long value) {
  return ops->method(object, value);
}
long effect(struct operations *ops, struct object *object, long value) {
  callback method=ops->method;
  object->value++;
  return method(object, value);
}
long guarded(struct operations *ops, struct object *object, long value) {
  callback method=ops->method;
  return method ? method(object, value) : -1;
}
long parameter(callback method, struct object *object, long value) {
  return method(object, value);
}
int wrong_abi(struct operations *ops, int value) {
  return ((int (*)(int))ops->method)(value);
}
''')
        def run(argv,**kwargs):return subprocess.run(list(map(str,argv)),capture_output=True,check=True,**kwargs)
        run(['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',bc])
        run(['clang-18','-target','bpf','-O1','-g','-c',source,'-o',btf])
        compiled=w/'compiled.bc';native=w/'native.bc';report=w/'report.json'
        q=run([tool,bc,btf,compiled,native,report])
        data=json.loads(report.read_text());print(json.dumps(data),flush=True)
        assert data['changed_calls']==2 and data['native_entries']==1,data
        assert len(data['native_interfaces'])==1 and data['native_interfaces'][0]['flags']=='0',data
        assert (w/'native.bc.def').read_text().count('SCOPE_FIELD_ENTRY(')==1
        by={r['function']:r for r in data['calls']}
        assert {n for n,r in by.items()if r['status']=='candidate_emitted'}=={'plain','plain_second'},data
        assert by['effect']['reason']=='effect_between_target_load_and_call'
        assert by['guarded']['reason']=='target_not_one_plain_field_load'
        assert by['volatile_source']['reason']=='target_not_one_plain_field_load'
        assert by['parameter']['reason']=='target_not_one_plain_field_load'
        assert by['wrong_abi']['reason']=='owner_field_or_prototype_abi'
        run(['llvm-diff-18',bc,compiled,'effect','guarded','volatile_source','parameter','wrong_abi'])
        for path in [compiled,native]:run(['opt-18','-passes=verify',path,'-disable-output'])
        text=run(['llvm-dis-18',native,'-o','-']).stdout.decode()
        assert 'icmp ' not in text and ' br ' not in text and 'llvm.trap' not in text and 'ebpfos_checked_function' not in text,text
        assert text.count('load ptr,')==1 and 'tail call i64 %source.callback' in text,text
        assert 'owner' in text and '!ebpfos.verifier.scope' in text
        # Native architecture/security attributes follow the original call's
        # function; unsafe memory-effect promises must not follow it.
        original_ir=run(['llvm-dis-18',bc,'-o','-']).stdout.decode()
        profiled=w/'profiled.ll'
        profiled.write_text(original_ir.replace('attributes #0 = {', 'attributes #0 = { noredzone',1))
        profile_report=w/'profile.json';profile_native=w/'profile-native.bc'
        run([tool,profiled,btf,w/'profile.bc',profile_native,profile_report])
        profile_text=run(['llvm-dis-18',profile_native,'-o','-']).stdout.decode()
        assert 'noredzone' in profile_text and '"target-features"' in profile_text
        entry_attributes=next(line for line in profile_text.splitlines()if line.startswith('attributes #0 ='))
        assert 'memory(' not in entry_attributes and 'readonly' not in entry_attributes
        # The source BTF and running-image BTF may differ. Reject a shifted
        # owner field rather than reading the old offset in the new object.
        drift=w/'drift.c';drift_btf=w/'drift.o'
        drift.write_text(source.read_text().replace('struct operations { callback method; };',
            'struct operations { long padding; callback method; };'))
        run(['clang-18','-target','bpf','-O1','-g','-c',drift,'-o',drift_btf])
        drift_report=w/'drift.json'
        run([tool,bc,btf,w/'drift.bc',w/'drift-native.bc',drift_report,drift_btf])
        drift_data=json.loads(drift_report.read_text())
        assert drift_data['changed_calls']==0 and drift_data['native_entries']==0,drift_data
        assert [r['reason']for r in drift_data['calls']if r['function'].startswith('plain')]==['owner_layout_mismatch']*2
        pointer_source=w/'pointer.c';pointer_bc=w/'pointer.bc';pointer_btf=w/'pointer.o'
        pointer_source.write_text('struct object {long value;};\nstruct pointer_ops {struct object *(*method)(struct object *);};\nstruct object *pointer_source(struct pointer_ops *owner,struct object *value) {return owner->method(value);}\n')
        run(['clang-18','-O1','-g','-emit-llvm','-c',pointer_source,'-o',pointer_bc])
        run(['clang-18','-target','bpf','-O1','-g','-c',pointer_source,'-o',pointer_btf])
        run([tool,pointer_bc,pointer_btf,w/'pointer-compiled.bc',w/'pointer-native.bc',w/'pointer-report.json'])
        pointer_data=json.loads((w/'pointer-report.json').read_text())
        assert pointer_data['changed_calls']==1 and pointer_data['native_interfaces'][0]['flags']=='KF_RET_NULL',pointer_data
        segment=w/'segment.c';segment_bc=w/'segment.bc'
        segment.write_text('struct object {long value;};\nstruct operations {long (*method)(struct object *,long);};\nlong segment(struct operations __attribute__((address_space(256))) *owner,struct object *value,long n) {return owner->method(value,n);}\n')
        run(['clang-18','-O1','-g','-emit-llvm','-c',segment,'-o',segment_bc])
        run([tool,segment_bc,btf,w/'segment-compiled.bc',w/'segment-native.bc',w/'segment-report.json'])
        segment_data=json.loads((w/'segment-report.json').read_text())
        assert segment_data['changed_calls']==0 and segment_data['calls'][0]['reason']=='owner_address_space',segment_data
        repeated=w/'repeated.c';repeated_bc=w/'repeated.bc';repeated_btf=w/'repeated.o'
        repeated.write_text('''
struct first {long value;}; struct second {long value;};
struct methods {long (*a)(struct first *,long);long (*b)(struct second *,long);};
long first_call(struct methods *m,struct first *v,long n){return m->a(v,n);}
long second_call(struct methods *m,struct second *v,long n){return m->b(v,n);}
''')
        run(['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-emit-llvm','-c',repeated,'-o',repeated_bc])
        run(['clang-18','-target','bpf','-O1','-g','-fno-eliminate-unused-debug-types','-c',repeated,'-o',repeated_btf])
        run([tool,repeated_bc,repeated_btf,w/'repeated-compiled.bc',w/'repeated-native.bc',w/'repeated-report.json'])
        report=json.loads((w/'repeated-report.json').read_text())
        assert report['changed_calls']==2,report
        entry_second=next(row['entry']for row in report['calls']if row['function']=='second_call')
        text=run(['llvm-dis-18',w/'repeated-native.bc','-o','-']).stdout.decode()
        metadata=dict(re.findall(r'^!(\d+) = (.*)$',text,re.M))
        definition=next(line for line in text.splitlines()if line.startswith('define ')and '@'+entry_second+'('in line)
        scope=metadata[re.search(r'!dbg !(\d+)',definition)[1]]
        prototype=metadata[re.search(r'type: !(\d+)',scope)[1]]
        signature=metadata[re.search(r'types: !(\d+)',prototype)[1]]
        arguments=re.findall(r'!(\d+)|\bnull\b',signature)
        pointer=metadata[arguments[2]]
        record=metadata[re.search(r'baseType: !(\d+)',pointer)[1]]
        assert 'name: "second"'in record and 'size: 64'in record and 'DIFlagFwdDecl'not in record,record
        entry=by['plain']['entry']
        # Native fixture only: synthetic callbacks, never an OS execution claim.
        harness=w/'harness.c';harness.write_text('''
#include <stdio.h>
struct object { long value; };
typedef long (*callback)(struct object *, long);
struct operations { callback method; };
extern long ENTRY(struct operations *, struct object *, long);
static long plus(struct object *o,long v) {o->value+=v;return o->value;}
static long minus(struct object *o,long v) {o->value-=v;return o->value;}
int main(void) {
 struct operations ops={plus}; struct object actual={7}, expected={7};
 for(long i=0;i<4096;++i) {
  ops.method=(i&1)?plus:minus;
  long a=ENTRY(&ops,&actual,i), b=ops.method(&expected,i);
  if(a!=b || actual.value!=expected.value)return 1;
 }
 puts("4096 host callback return/state comparisons match");return 0;
}
'''.replace('ENTRY',entry))
        run(['llc-18','-mtriple=x86_64-linux-gnu','-filetype=obj',native,'-o',w/'native.o'])
        run(['clang-18','-no-pie',harness,w/'native.o','-o',w/'check'])
        print(run([w/'check']).stdout.decode().strip())
    print('typed owner-field candidate: two sites; one entry; five exclusions retain; architecture attributes preserved; shifted owner rejected; no native target guard; host controls only')


if __name__=='__main__':main()
