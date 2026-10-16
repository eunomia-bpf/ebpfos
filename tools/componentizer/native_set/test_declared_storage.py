#!/usr/bin/env python3
"""Declared stored targets retain kind, identity, qualifiers and contracts."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''struct opaque;
union opaque_union;
typedef struct opaque opaque_alias;
struct plain_record {struct opaque *value;};
struct union_record {union opaque_union *value;};
struct const_record {const struct opaque *value;};
struct alias_record {opaque_alias *value;};
struct tagged_record {struct opaque __attribute__((btf_type_tag("rcu"))) *value;};
struct array_record {struct opaque *values[2];};
struct mixed_record {struct opaque *left;union opaque_union *right;};
#define OBSERVE(name,type,field) unsigned long name(void){static struct type cell;return (unsigned long)cell.field;}
OBSERVE(plain_cell,plain_record,value)
OBSERVE(union_cell,union_record,value)
OBSERVE(const_cell,const_record,value)
OBSERVE(alias_cell,alias_record,value)
OBSERVE(tagged_cell,tagged_record,value)
OBSERVE(array_cell,array_record,values[1])
OBSERVE(mixed_cell,mixed_record,left)
int main(void){return plain_cell()+union_cell()+const_cell()+alias_cell()+tagged_cell()+array_cell()+mixed_cell();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already supports declared pointer targets')
 p.add_argument('--baseline-anchored-targets',action='store_true',help='the baseline also retains the exact native ID fixed by an enclosing field')
 p.add_argument('--forward-targets',action='store_true',help='compare explicit source declarations to native BTF forward declarations')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=[n+'_cell'for n in ['plain','union','const','alias','tagged','array','mixed']];allcells={n+'.cell'for n in names}
 modes=['poc','duplicate','name','kind','qualifier','contract','field-contract','complete-mismatch','no-debug','source-tag','incoming-layout']
 if a.forward_targets:modes+=['target-kind','empty-name','mixed-definition']
 for mode in modes:
  d=a.out/mode;d.mkdir(exist_ok=True);s=SOURCE
  if mode=='complete-mismatch':s=s.replace('struct opaque;', 'struct opaque {unsigned long incompatible;};')
  if mode=='source-tag':s=s.replace('btf_type_tag("rcu")','btf_type_tag("user")')
  if mode=='incoming-layout':s=s.replace('struct plain_record {struct opaque *value;};','struct plain_record {int prefix;struct opaque *value;};')
  (d/'source.c').write_text(s);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf',*(['--forward-targets']if a.forward_targets else[])])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=allcells if arm=='after'or a.baseline_matches else set()
   if mode in ['name','contract','field-contract','complete-mismatch','target-kind','empty-name','mixed-definition']:expected=expected&{'union_cell.cell'}
   if mode=='duplicate'and(a.forward_targets or(arm=='before'and not a.baseline_anchored_targets)):expected=expected&{'union_cell.cell'}
   if mode=='kind':expected=expected-{'union_cell.cell'}
   if mode=='qualifier':expected=expected-{'const_cell.cell'}
   if mode=='no-debug':expected=set()
   if mode=='source-tag':expected=expected-{'tagged_cell.cell'}
   if mode=='incoming-layout':expected=expected-{'plain_cell.cell'}
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*names,'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),bodies_equal=8,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
