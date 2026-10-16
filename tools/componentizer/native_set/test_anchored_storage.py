#!/usr/bin/env python3
"""Matched fields and unique aliases retain their exact native child IDs."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''struct opaque;
struct plain_record {struct opaque *value;};
struct tagged_record {struct opaque __attribute__((btf_type_tag("rcu"))) *value;};
struct array_record {struct opaque *value[2];};
struct callback_record {int (*value)(struct opaque *);};
typedef struct {int counter;} atomic_cell_t;
typedef atomic_cell_t atomic_alias_t;
typedef struct {void *link;int counter;} node_alias_t;
#define OBSERVE(name,type,field) unsigned long name(void){static type cell;return (unsigned long)cell.field;}
OBSERVE(plain_cell,struct plain_record,value)
OBSERVE(tagged_cell,struct tagged_record,value)
OBSERVE(array_cell,struct array_record,value[1])
OBSERVE(callback_cell,struct callback_record,value)
OBSERVE(atom_cell,atomic_cell_t,counter)
OBSERVE(constant_cell,const atomic_cell_t,counter)
OBSERVE(nested_cell,atomic_alias_t,counter)
OBSERVE(node_cell,node_alias_t,link)
unsigned long alias_array_cell(void){static atomic_cell_t cell[2];return cell[1].counter;}
unsigned long loose_cell(void){static struct opaque *cell;return (unsigned long)cell;}
int main(void){return plain_cell()+tagged_cell()+array_cell()+callback_cell()+atom_cell()+constant_cell()+nested_cell()+node_cell()+alias_array_cell()+loose_cell();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=[n+'_cell'for n in ['plain','tagged','array','callback','atom','constant','nested','node','alias_array','loose']];allcells={n+'.cell'for n in names if n!='loose_cell'};opaque={n+'.cell'for n in names[:4]};aliases={n+'.cell'for n in ['atom_cell','constant_cell','nested_cell','alias_array_cell']}
 for mode in ['poc','opaque-name','opaque-kind','opaque-contract','alias-duplicate','alias-name','alias-layout','outer-duplicate','pointer-tag','field-contract','no-debug']:
  d=a.out/mode;d.mkdir(exist_ok=True);(d/'source.c').write_text(SOURCE);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=set(allcells)if arm=='after'or a.baseline_matches else set()
   if mode in ['opaque-name','opaque-kind','opaque-contract']:expected-=opaque
   if mode in ['alias-name','alias-layout']:expected-=aliases
   if mode=='alias-duplicate':expected-=aliases-{'nested_cell.cell'}
   if mode in ['outer-duplicate','field-contract']:expected-={'plain_cell.cell'}
   if mode=='pointer-tag':expected-={'tagged_cell.cell'}
   if mode=='no-debug':expected=set()
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*names,'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),unanchored_refused=True,bodies_equal=11,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
