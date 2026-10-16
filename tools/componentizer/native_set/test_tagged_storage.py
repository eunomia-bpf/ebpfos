#!/usr/bin/env python3
"""Match native pointer tags without erasing any storage contract."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''struct pair_record {void __attribute__((btf_type_tag("rcu"),btf_type_tag("user"))) *value;};
struct rcu_record {void __attribute__((btf_type_tag("rcu"))) *value;};
struct user_record {int __attribute__((btf_type_tag("user"))) *value;};
struct cpu_record {int __attribute__((btf_type_tag("percpu"))) *value;};
struct qualified_record {const int __attribute__((btf_type_tag("rcu"))) *value;};
struct nested_record {struct rcu_record values[2];};
struct array_record {void __attribute__((btf_type_tag("rcu"))) *values[2];};
#define OBSERVE(name,type,field) unsigned long name(void){static struct type cell;return (unsigned long)cell.field;}
OBSERVE(pair_cell,pair_record,value)
OBSERVE(rcu_cell,rcu_record,value)
OBSERVE(user_cell,user_record,value)
OBSERVE(cpu_cell,cpu_record,value)
OBSERVE(qualified_cell,qualified_record,value)
OBSERVE(nested_cell,nested_record,values[1].value)
OBSERVE(array_cell,array_record,values[1])
int main(void){return pair_cell()+rcu_cell()+user_cell()+cpu_cell()+qualified_cell()+nested_cell()+array_cell();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already supports exact pointer tags')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=[n+'_cell'for n in ['pair','rcu','user','cpu','qualified','nested','array']];allcells={n+'.cell'for n in names}
 for mode in ['poc','reordered','missing','changed','extra','contract','field-contract','no-debug','source-missing','source-changed','qualifier']:
  d=a.out/mode;d.mkdir(exist_ok=True);s=SOURCE
  if mode=='source-missing':s=s.replace('__attribute__((btf_type_tag("rcu")))','')
  if mode=='source-changed':s=s.replace('btf_type_tag("rcu")','btf_type_tag("user")')
  if mode=='qualifier':s=s.replace('const int __attribute__','int __attribute__')
  (d/'source.c').write_text(s);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=allcells if arm=='after'or a.baseline_matches else set()
   if mode in ['missing','changed','extra','no-debug']:expected=set()
   if mode=='source-missing':expected=expected&{'pair_cell.cell','user_cell.cell','cpu_cell.cell'}
   if mode=='source-changed':expected=expected&{'user_cell.cell','cpu_cell.cell'}
   if mode=='contract':expected=expected&{'pair_cell.cell','user_cell.cell','cpu_cell.cell','qualified_cell.cell'}
   if mode=='field-contract':expected=expected-{'rcu_cell.cell','nested_cell.cell'}
   if mode=='reordered':expected=expected-{'pair_cell.cell'}
   if mode=='qualifier':expected=expected-{'qualified_cell.cell'}
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bindings=json.loads(q.stdout);bound={x['symbol']for x in bindings if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bindings,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*names,'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),bodies_equal=8,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
