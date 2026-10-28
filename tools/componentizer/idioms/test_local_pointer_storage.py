from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Local address copies need complete unowned source slots, never pointee trust."""
import argparse,json,re,subprocess
from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct input { const word *value; };
struct slot { word guard; const word *value; };
struct frozen { word guard; const word *const value; };
struct owned { word guard; const word *value __attribute__((btf_decl_tag("owner"))); };
struct rcu { word guard; const word __attribute__((btf_type_tag("rcu"))) *value; };
union view { const word *value; word bits; };
extern word observe(const void *);
word local(const struct input *p) {struct slot s;s.value=p->value;return observe(&s);}
word volatile_slot(const struct input *p) {volatile struct slot s;s.value=p->value;return observe((const void *)&s);}
word array(const struct input *p) {struct slot s[2];s[1].value=p->value;return observe(s);}
word union_slot(const struct input *p) {union view s;s.value=p->value;return observe(&s);}
word owned_slot(const struct input *p) {struct owned s;s.value=p->value;return observe(&s);}
word rcu_slot(const struct input *p) {struct rcu s;s.value=p->value;return observe(&s);}
word const_slot(const struct input *p) {struct frozen s;*(const word **)&s.value=p->value;return observe(&s);}
word partial(const struct input *p) {struct slot s;*(const word **)((char *)&s+4)=p->value;return observe(&s);}
word outside(const struct input *p) {struct slot s;*(const word **)((char *)&s+sizeof(s))=p->value;return observe(&s);}
word dynamic(const struct input *p,word n) {struct slot s[2];s[n&1].value=p->value;return observe(s);}
word untyped(const struct input *p) {char s[16];*(const word **)(s+8)=p->value;return observe(s);}
word atomic_slot(const struct input *p) {struct slot s;__atomic_store_n(&s.value,p->value,__ATOMIC_RELEASE);return observe(&s);}
word atomic_input(const struct input *p) {struct slot s;s.value=__atomic_load_n(&p->value,__ATOMIC_ACQUIRE);return observe(&s);}
'''

READ_SLICES=r'''
typedef unsigned long word;
struct slot { word guard; const word *value; };
struct nested { word guard; const struct slot *value; };
struct owned { word guard; const word *value __attribute__((btf_decl_tag("owner"))); };
struct rcu { word guard; const word __attribute__((btf_type_tag("rcu"))) *value; };
struct user { word guard; const word __attribute__((btf_type_tag("user"))) *value; };
struct percpu { word guard; const word __attribute__((btf_type_tag("percpu"))) *value; };
struct code { word guard; word (*value)(void); };
struct code_parent { word guard; const struct code *value; };
struct rcu_parent { word guard; const struct rcu *value; };
extern word escape(const void *);
word mixed(struct slot *s) {s->guard++;escape(s);return s->value ? *s->value : 7;}
word nested(struct nested *s) {s->guard++;escape(s);return s->value && s->value->value ? *s->value->value : 7;}
word code_bits(struct code *s) {s->guard++;escape(s);return s->value!=0;}
word code_leaf(struct code_parent *s) {s->guard++;escape(s);return s->value->value!=0;}
word nested_rcu(struct rcu_parent *s) {s->guard++;escape(s);return s->value->value ? *s->value->value : 7;}
word owned(struct owned *s) {s->guard++;escape(s);return s->value ? *s->value : 7;}
word rcu(struct rcu *s) {s->guard++;escape(s);return s->value ? *s->value : 7;}
word user(struct user *s) {s->guard++;escape(s);return s->value ? *s->value : 7;}
word percpu(struct percpu *s) {s->guard++;escape(s);return s->value ? *s->value : 7;}
word writer(struct slot *s) {s->guard++;escape(s);*(word *)s->value=7;return *s->value;}
word atomic_slot(struct slot *s) {s->guard++;escape(s);const word *v=__atomic_load_n(&s->value,__ATOMIC_ACQUIRE);return v ? *v : 7;}
word atomic_value(struct slot *s) {s->guard++;escape(s);return __atomic_load_n(s->value,__ATOMIC_ACQUIRE);}
word escaped(struct slot *s) {s->guard++;escape(s);return escape(s->value);}
word invoked(struct code *s) {s->guard++;escape(s);return s->value();}
word partial(struct slot *s) {s->guard++;escape(s);const word *v=*(const word **)((char *)s+4);return v ? *v : 7;}
word untyped(char *s) {s[0]++;const word *v=*(const word **)(s+8);return v ? *v : 7;}
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('plugin','baseline-plugin','out'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--read-slices-only',action='store_true')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(READ_SLICES if a.read_slices_only else SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 if a.read_slices_only:
  positive={'mixed':1,'nested':2,'code_leaf':1}
  excluded=('code_bits','nested_rcu','owned','rcu','user','percpu','writer','atomic_slot','atomic_value','escaped','invoked','partial','untyped')
  counts={}
  for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
   dst=a.out/(label+'.bc')
   run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'source.bc','-o',dst])
   text=run(label+'-ir',['llvm-dis-18',dst,'-o','-']);counts[label]={}
   for n in (*positive,*excluded):
    body=re.search(r'^define[^\n]*@'+n+r'\(.*?^}',text,re.M|re.S).group()
    counts[label][n]=len(re.findall(r'call .*@__ebpfos_read_',body))
  for n,expected in positive.items():assert counts['repaired'][n]-counts['baseline'][n]==expected,(n,counts)
  for n in excluded:assert counts['repaired'][n]==counts['baseline'][n],(n,counts)
  run('strip',['opt-18','-passes=strip,verify',a.out/'source.bc','-o',a.out/'stripped.bc'])
  for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
   run('stripped-'+label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'stripped.bc','-o',a.out/('stripped-'+label+'.bc')])
  assert assert_same_ir(a.out/'stripped-baseline.bc', a.out/'stripped-repaired.bc') is None
  result=dict(counts=counts,missing_source_layout_excluded=True,stock_admission_claim=False)
  (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result));return
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-I'+str(Path(__file__).resolve().parents[1]),Path(__file__).with_suffix('.cpp'),'-o',a.out/'check'])
 checked=run('check',[a.out.resolve()/'check',a.out/'source.bc'])
 slots={n:(int(total),int(closed)) for n,total,closed in (line.split() for line in checked.splitlines())}
 positive=('local','volatile_slot','array','union_slot')
 excluded=('owned_slot','rcu_slot','const_slot','partial','outside','dynamic','untyped','atomic_slot','atomic_input')
 for n in positive:assert slots[n]==(1,1),(n,slots[n])
 for n in ('owned_slot','rcu_slot','const_slot','partial','dynamic','untyped'):assert slots[n]==(1,0),(n,slots[n])
 for label,plugin in [('baseline',a.baseline_plugin),('repaired',a.plugin)]:
  dst=a.out/(label+'.bc')
  run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/'source.bc','-o',dst])
  text=run(label+'-ir',['llvm-dis-18',dst,'-o','-'])
  for n in (*positive,*excluded):
   body=re.search(r'^define[^\n]*@'+n+r'\(.*?^}',text,re.M|re.S).group()
   assert ('call i64 @__ebpfos_read_' in body)==(label=='repaired' and n in positive),(label,n)
 run('strip',['opt-18','-passes=strip,verify',a.out/'source.bc','-o',a.out/'stripped.bc'])
 checked=run('stripped-check',[a.out.resolve()/'check',a.out/'stripped.bc'])
 assert all(int(closed)==0 for n,total,closed in (line.split() for line in checked.splitlines()))
 result=dict(positive_slots=list(positive),excluded_graphs=list(excluded),missing_source_layout_excluded=True,stock_admission_claim=False)
 (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
