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

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('plugin','baseline-plugin','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True)
  commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  (a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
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
if __name__=='__main__':main()
