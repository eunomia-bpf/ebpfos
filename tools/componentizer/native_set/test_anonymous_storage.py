#!/usr/bin/env python3
"""Anonymous native records must match through existing named field edges."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path

SOURCE='''typedef struct {int counter;} atomic;
struct wrapped {atomic enabled;};
struct nested {union {atomic val;struct {unsigned char locked,pending;};};};
struct reference {const struct {int value;} *item;};
struct matrix {struct {int value;} cells[2];};
struct recursive {struct {struct recursive *next;int value;} link;};
typedef struct owner {struct {int value;} cell;} owned;
static struct wrapped one;
static struct nested two;
static struct reference three;
static struct matrix four;
static struct recursive five;
static owned six;
static struct {int orphan;} orphan_value;
static struct {int orphan;} orphan_array[2];
typedef struct {int orphan;} *orphan_pointer;
static orphan_pointer orphan_ptr;
int first(int x){one.enabled.counter=x;return one.enabled.counter;}
int second(int x){two.val.counter=x;return two.locked;}
int third(int x){return three.item?three.item->value:x;}
int fourth(int x){four.cells[1].value=x;return four.cells[1].value;}
int fifth(int x){five.link.value=x;return five.link.next?five.link.next->link.value:x;}
int sixth(int x){six.cell.value=x;return six.cell.value;}
int outsiders(int x){return orphan_value.orphan+orphan_array[x&1].orphan+(orphan_ptr?orphan_ptr->orphan:0);}
int main(void){return first(1)+second(2)+third(3)+fourth(4)+fifth(5)+sixth(6)+outsiders(0);}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','encoder','globals','fields','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen])
 wanted={'one','two','three','four','five','six'}
 refused={'poc':set(),'duplicate-anonymous':set(),'duplicate-root':{'one'},'anonymous-name':{'one','two'},'union-name':{'two'},'union-size':{'two'},'union-offset':{'two'},'member-name':{'two'},'pointer-qualifier':{'three'},'array-bound':{'four'},'type-contract':{'one','two'},'field-contract':{'two'},'bitfield':{'one','two'}}
 for case,missing in refused.items():
  folder=a.out/case;folder.mkdir(exist_ok=True);source=folder/'source.c';source.write_text(SOURCE.replace('int counter;','unsigned int counter:3;')if case=='bitfield'else SOURCE)
  run(case+'-native',['clang-18','-O0','-g','-gdwarf-5','-no-pie',source,'-o',folder/'native'])
  run(case+'-types',[gen,folder/'native',case,folder/'types.btf'])
  run(case+'-input-image',['llvm-objcopy-18','--add-section=.BTF='+str(folder/'types.btf'),folder/'native',folder/'input-image'])
  run(case+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',source,'-o',folder/'source.bc'])
  for arm,encoder in [('before',a.before),('after',a.encoder)]:
   target=folder/(arm+'.btf');q=run(case+'-'+arm+'-metadata',[encoder.resolve(),folder/'input-image',folder/'types.btf',target])
   added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=wanted-missing if arm=='after'else set();assert added==expected,(case,arm,added,expected)
   run(case+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(target),folder/'native',folder/(arm+'-image')])
   q=run(case+'-'+arm+'-bind',[a.globals.resolve(),folder/'source.bc',folder/(arm+'-image'),folder/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==expected,(case,arm,bound,expected)
   run(case+'-'+arm+'-bodies',['llvm-diff-18',folder/'source.bc',folder/(arm+'.bc'),'first','second','third','fourth','fifth','sixth','outsiders','main'])
   if case=='poc':
    table=folder/(arm+'-loads.tsv');run(arm+'-writes',[a.fields.resolve(),'--input',folder/(arm+'.bc'),'--btf',folder/(arm+'-image'),'--table',folder/(arm+'-facts.tsv'),'--report',folder/(arm+'-sites.tsv'),'--load-table',table]);declarations=list(csv.DictReader(table.open(),delimiter='\t'))
    assert {(x['function'],int(x['offset']),int(x['size']))for x in declarations}=={('first',0,4),('second',0,4),('fourth',4,4),('fifth',8,4),('sixth',0,4)},declarations
    if arm=='before':previous_declarations=declarations
    else:assert declarations==previous_declarations,(declarations,previous_declarations)
   repeat=folder/(arm+'-repeat.btf');run(case+'-'+arm+'-repeat',[encoder.resolve(),folder/(arm+'-image'),folder/'types.btf',repeat]);assert repeat.read_bytes()==target.read_bytes()
   rows.append(dict(case=case,arm=arm,bindings=len(bound),unanchored_refused=3,bodies_equal=8,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
