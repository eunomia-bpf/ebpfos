#!/usr/bin/env python3
"""Qualified and aliased void pointer targets retain their exact contracts."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''typedef void void_alias;
typedef const void const_void_alias;
struct plain_record {void *value;};
struct constant_record {const void *value;};
struct volatile_record {volatile void *value;};
struct combined_record {const volatile void *value;};
struct alias_record {void_alias *value;};
struct qualified_alias_record {const_void_alias *value;};
struct tagged_record {const void __attribute__((btf_type_tag("rcu"))) *value;};
struct array_record {const void *value[2];};
#define OBSERVE(name,type,field) unsigned long name(void){static struct type cell;return (unsigned long)cell.field;}
OBSERVE(plain_cell,plain_record,value)
OBSERVE(constant_cell,constant_record,value)
OBSERVE(volatile_cell,volatile_record,value)
OBSERVE(combined_cell,combined_record,value)
OBSERVE(alias_cell,alias_record,value)
OBSERVE(qualified_alias_cell,qualified_alias_record,value)
OBSERVE(tagged_cell,tagged_record,value)
OBSERVE(array_cell,array_record,value[1])
int main(void){return plain_cell()+constant_cell()+volatile_cell()+combined_cell()+alias_cell()+qualified_alias_cell()+tagged_cell()+array_cell();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=[n+'_cell'for n in ['plain','constant','volatile','combined','alias','qualified_alias','tagged','array']];allcells={n+'.cell'for n in names}
 for mode in ['poc','target','qualifier','alias','tag','source-tag','contract','field-contract','extent','array','no-debug']:
  d=a.out/mode;d.mkdir(exist_ok=True);s=SOURCE.replace('btf_type_tag("rcu")','btf_type_tag("user")')if mode=='source-tag'else SOURCE
  (d/'source.c').write_text(s);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=set(allcells)if arm=='after'or a.baseline_matches else {'plain_cell.cell'}
   if mode in ['target','qualifier','contract','field-contract','extent']:expected-={'constant_cell.cell'}
   if mode=='alias':expected-={'alias_cell.cell'}
   if mode in ['tag','source-tag']:expected-={'tagged_cell.cell'}
   if mode=='array':expected-={'array_cell.cell'}
   if mode=='no-debug':expected=set()
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*names,'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),bodies_equal=9,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
