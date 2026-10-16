#!/usr/bin/env python3
"""Stored callbacks retain complete return and parameter types."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''struct plain_record {int (*value)(int);};
struct void_record {void (*value)(void);};
struct qualified_record {int *(*value)(const int *);};
struct tagged_record {int (*value)(int __attribute__((btf_type_tag("rcu"))) *);};
struct variadic_record {int (*value)(int,...);};
struct recursive_record {int (*value)(struct recursive_record *);};
struct array_record {int (*values[2])(int);};
#define OBSERVE(name,type,field) unsigned long name(void){static struct type cell;return (unsigned long)cell.field;}
OBSERVE(plain_cell,plain_record,value)
OBSERVE(void_cell,void_record,value)
OBSERVE(qualified_cell,qualified_record,value)
OBSERVE(tagged_cell,tagged_record,value)
OBSERVE(variadic_cell,variadic_record,value)
OBSERVE(recursive_cell,recursive_record,value)
OBSERVE(array_cell,array_record,values[1])
int main(void){return plain_cell()+void_cell()+qualified_cell()+tagged_cell()+variadic_cell()+recursive_cell()+array_cell();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already supports stored function prototypes')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=[n+'_cell'for n in ['plain','void','qualified','tagged','variadic','recursive','array']];allcells={n+'.cell'for n in names}
 for mode in ['poc','return','void-return','argument','missing','extra','qualifier','tag','variadic','contract','parameter-contract','no-debug','unprototyped','calling-convention']:
  d=a.out/mode;d.mkdir(exist_ok=True);s=SOURCE
  if mode=='unprototyped':s=s.replace('int (*value)(int);','int (*value)();').replace('int (*values[2])(int);','int (*values[2])();')
  if mode=='calling-convention':s=s.replace('int (*value)(int);','int (__attribute__((ms_abi)) *value)(int);').replace('int (*values[2])(int);','int (__attribute__((ms_abi)) *values[2])(int);')
  (d/'source.c').write_text(s);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=allcells if arm=='after'or a.baseline_matches else set()
   if mode in ['return','argument','missing','extra','contract','parameter-contract','unprototyped','calling-convention']:expected=expected-{'plain_cell.cell','array_cell.cell'}
   if mode=='void-return':expected=expected-{'void_cell.cell'}
   if mode=='qualifier':expected=expected-{'qualified_cell.cell'}
   if mode=='tag':expected=expected-{'tagged_cell.cell'}
   if mode=='variadic':expected=expected-{'variadic_cell.cell'}
   if mode=='no-debug':expected=set()
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*names,'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),bodies_equal=8,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
