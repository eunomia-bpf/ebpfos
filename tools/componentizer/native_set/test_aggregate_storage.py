#!/usr/bin/env python3
"""Prove structured flexible tails against native types and real allocations."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''typedef struct upid {int nr;unsigned long *ns;} pid_element;
struct pair {unsigned long a,b;}; union choice {unsigned long a;long b;};
struct pid_record {unsigned long count;struct upid tail[];};
struct pair_record {unsigned long count;struct pair tail[];};
struct union_record {unsigned long count;union choice tail[];};
struct alias_record {unsigned long count;pid_element tail[];};
struct qualified_record {unsigned long count;const struct upid tail[];};
struct vector {unsigned long values[2];};
struct array_record {unsigned long count;struct vector tail[];};
struct pointer_record {unsigned long count;unsigned long *tail[];};
static unsigned long target;
static struct pid_record pid_cell={7,{{1,&target},{2,&target}}};
static struct pair_record pair_cell={7,{{1,2},{3,4}}};
static struct union_record union_cell={7,{{1},{2}}};
static struct alias_record alias_cell={7,{{1,&target}}};
static struct qualified_record qualified_cell={7,{{1,&target}}};
static struct array_record array_cell={7,{{{1,2}},{{3,4}}}};
static struct pointer_record pointer_cell={7,{&target,&target}};
unsigned long read_pid(void){return pid_cell.tail[1].nr;}
unsigned long read_pair(void){return pair_cell.tail[1].b;}
unsigned long read_union(void){return union_cell.tail[1].a;}
unsigned long read_alias(void){return alias_cell.tail[0].nr;}
unsigned long read_qualified(void){return qualified_cell.tail[0].nr;}
unsigned long read_array(void){return array_cell.tail[1].values[1];}
unsigned long read_pointer(void){return pointer_cell.tail[1]!=0;}
int main(void){return read_pid()+read_pair()+read_union()+read_alias()+read_qualified()+read_array()+read_pointer();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before','after','before-globals','globals','out']:p.add_argument('--'+name,type=Path,required=True)
 for name in ['before-prepare','prepare']:p.add_argument('--'+name,type=Path)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already supports structured flexible tails')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];rows=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=['pid','pair','union','alias','qualified','array','pointer'];cells={x+'_cell'for x in names}
 for mode in ['poc','field-type','field-offset','element-bound','element-contract','fixed-tail','short-extent','alias','source-prefix','no-debug']:
  d=a.out/mode;d.mkdir(exist_ok=True);source=SOURCE
  if mode=='alias':source+='extern struct pid_record another_pid __attribute__((alias("pid_cell")));\n'
  if mode=='source-prefix':source=source.replace('unsigned long count;','long count;')
  (d/'source.c').write_text(source);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder,inspector in [('before',a.before,a.before_globals),('after',a.after,a.globals)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=set(cells)if arm=='after'or a.baseline_matches else set()
   if mode in ['fixed-tail','source-prefix','no-debug']:expected=set()
   if mode in ['field-type','field-offset','element-contract']:expected-={'pid_cell','alias_cell','qualified_cell'}
   if mode=='element-bound':expected-={'array_cell'}
   if mode in ['short-extent','alias']:expected-={'pid_cell'}
   if mode!='no-debug':expected.add('target')
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[inspector,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*['read_'+n for n in names],'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),flexible_bindings=len(added&cells),bodies_equal=8,executed=False))
 # A native allocation may exist while its source consumer still fails proof.
 complete=a.out/'poc/after-image'
 for label,body,accepted in [('inside','return pid_cell.tail[1].nr;',True),('overrun','return pid_cell.tail[2].nr;',False),('dynamic','return pid_cell.tail[i].nr;',False),('pointer-store','pid_cell.tail[1].ns=p;return 0;',True),('pointer-store-overrun','pid_cell.tail[2].ns=p;return 0;',False)]:
  d=a.out/label;d.mkdir(exist_ok=True);source=SOURCE+'unsigned long observe(unsigned long i,unsigned long *p){'+body+'}\n';(d/'source.c').write_text(source);run(label+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);q=run(label+'-bind',[a.globals,d/'source.bc',complete,d/'after.bc']);bound=next(x for x in json.loads(q.stdout)if x['symbol']=='pid_cell')['status']=='typed kernel symbol';assert bound==accepted,(label,q.stdout);run(label+'-bodies',['llvm-diff-18',d/'source.bc',d/'after.bc','observe']);rows.append(dict(case=label,arm='after',added=int(bound),bodies_equal=1,executed=False))
 # A byte array of the same extent supplies no aggregate element proof.
 text=run('raw-input',['llvm-dis-18',a.out/'poc/source.bc','-o','-']).stdout.decode()
 line=next(x for x in text.splitlines()if x.startswith('@pid_cell ='))
 replacement=line.split(' { i64 7,',1)[0].replace('[2 x %struct.upid]','[32 x i8]')+' { i64 7, [32 x i8] zeroinitializer },'+line.rsplit('},',1)[1]
 text=text.replace(line,replacement)
 (a.out/'raw.ll').write_text(text);run('raw-assemble',['llvm-as-18',a.out/'raw.ll','-o',a.out/'raw.bc'])
 q=run('raw-bind',[a.globals,a.out/'raw.bc',complete,a.out/'raw-out.bc'])
 refusal=next(x for x in json.loads(q.stdout)if x['symbol']=='pid_cell')['status'];assert refusal!='typed kernel symbol'
 rows.append(dict(case='raw-byte-tail',arm='after',added=0,refusal=refusal,executed=False))
 if a.prepare or a.before_prepare:
  assert a.prepare and a.before_prepare
  import ctypes as c
  lib=c.CDLL('libbpf.so.1');lib.btf__parse.argtypes=[c.c_char_p,c.c_void_p];lib.btf__parse.restype=c.c_void_p;lib.btf__type_cnt.argtypes=[c.c_void_p];lib.btf__type_cnt.restype=c.c_uint;lib.btf__type_by_id.argtypes=[c.c_void_p,c.c_uint];lib.btf__type_by_id.restype=c.c_void_p;lib.btf__free.argtypes=[c.c_void_p]
  for arm,tool in [('before',a.before_prepare),('after',a.prepare)]:
   out=a.out/('prepared-'+arm+'.btf');out.write_bytes((a.out/'poc/after.btf').read_bytes());run('prepare-'+arm,[tool,a.out/'poc/native',out,'--typed-storage'])
   b=lib.btf__parse(str(out).encode(),None);assert b and b<2**63;allocated=0
   for i in range(1,lib.btf__type_cnt(b)):
    v=c.cast(lib.btf__type_by_id(b,i),c.POINTER(c.c_uint))
    if(v[1]>>24)&31==15:allocated+=v[1]&65535
   lib.btf__free(b);assert allocated==(8 if arm=='after'or a.baseline_matches else 1),(arm,allocated)
   rows.append(dict(case='prepare',arm=arm,added=allocated,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
