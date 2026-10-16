#!/usr/bin/env python3
"""Check complete cyclic C graphs beyond the old compiler recursion limit."""
from pathlib import Path
import argparse,subprocess,gzip,json
NAMES=['plain','qualified','tagged','callback','array','enumerated','unioned']
def source(mode='poc'):
 lines=['enum leaf_enum {LEAF_A=0,LEAF_B=3};']
 for name in NAMES:
  lines += [f'struct {name}_{n};'for n in range(80)]
  for n in range(80):
   target=f'struct {name}_{(n+1)%80}';value='enum leaf_enum'if name=='enumerated'else'unsigned long'
   if name=='plain'and n==79:
    if mode=='sign':value='long'
    if mode=='width':value='unsigned int'
    if mode=='cycle':target='struct plain_79'
   field=f'{target} *next;'
   if name=='qualified':field=f'const {target} *next;'
   if name=='tagged':field=f'{target} __attribute__((btf_type_tag("'+('user'if mode=='tag'and n==79 else'rcu')+'"))) *next;'
   if name=='callback':field=f'int (*next)({target} *);'
   if name=='array':field=f'{target} *next[1];'
   if name=='unioned':field=f'union {{{target} *left;{target} *right;}} next;'
   members=f'{field}{value} value;'
   if mode=='offset'and name=='plain'and n==79:members=f'{value} value;{field}'
   lines.append(f'struct {name}_{n} {{{members}}};')
  lines.append(f'static struct {name}_0 {name}_cell;')
  if name=='callback':body=f'return (unsigned long){name}_cell.next;'
  else:
   suffix='next[0]'if name=='array'else'next.left'if name=='unioned'else'next'
   body=f'return {name}_cell.{suffix}'+('->'+suffix)*78+'->value;'
  lines.append(f'unsigned long observe_{name}(void){{{body}}}')
 lines+=['struct shallow {struct shallow *next;unsigned long value;};','static struct shallow shallow_cell;','unsigned long observe_shallow(void){return shallow_cell.value;}']
 lines.append('int main(void){return '+'+'.join('observe_'+n+'()'for n in NAMES+['shallow'])+';}')
 return '\n'.join(lines)+'\n'
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already compares complete type graphs')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);allcells={n+'_cell'for n in NAMES+['shallow']}
 for mode in ['poc','sign','width','offset','cycle','tag','contract','parameter-contract','duplicate','deep-ambiguity','no-debug']:
  d=a.out/mode;d.mkdir(exist_ok=True);(d/'source.c').write_text(source());(d/'native-types.c').write_text(source(mode)+'\n'.join(f'static struct {name}_{n} force_{name}_{n} __attribute__((used));'for name in NAMES for n in range(80)))
  run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5','-fstandalone-debug']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-fstandalone-debug','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-type-source',['clang-18','-O0','-g','-fstandalone-debug','-target','bpf','-c',d/'native-types.c','-o',d/'types.o']);run(mode+'-vocabulary',[gen,d/'native',d/'types.o',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=set(allcells)if arm=='after'or a.baseline_matches else {'shallow_cell'}
   if mode in ['sign','width','offset','cycle','contract','duplicate']:expected-= {'plain_cell'}
   if mode=='tag':expected-= {'tagged_cell'}
   if mode=='parameter-contract':expected-= {'callback_cell'}
   if mode=='deep-ambiguity'and(arm=='after'or a.baseline_matches):expected-= {'shallow_cell'}
   if mode=='no-debug':expected=set()
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*['observe_'+n for n in NAMES+['shallow']],'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),records_per_graph=80,bodies_equal=9,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
