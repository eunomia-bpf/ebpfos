#!/usr/bin/env python3
"""Keep unsized C types separate from unique ELF allocation extents."""
from pathlib import Path
import argparse,subprocess,gzip,json
SOURCE='''enum tail_enum {TAIL_A=0,TAIL_B=3}; typedef unsigned long tail_word;
struct char_record {unsigned long count;char tail[];};
struct word_record {unsigned long count;unsigned long tail[];};
struct narrow_record {unsigned long count;unsigned int tail[];};
struct signed_record {unsigned long count;long tail[];};
struct enum_record {unsigned long count;enum tail_enum tail[];};
struct alias_record {unsigned long count;tail_word tail[];};
struct qualified_record {unsigned long count;const unsigned long tail[];};
struct header {unsigned long count;};
struct nested_record {struct header head;char tail[];};
struct zero_record {unsigned long count;char tail[0];};
static struct char_record char_cell={7,{1,2,3,4,5,6,7,8}};
static struct word_record word_cell={7,{1,2}};
static struct narrow_record narrow_cell={7,{1,2}};
static struct signed_record signed_cell={7,{1,2,3}};
static struct enum_record enum_cell={7,{TAIL_A,TAIL_B}};
static struct alias_record alias_cell={7,{1,2}};
static struct qualified_record qualified_cell={7,{1,2}};
static struct nested_record nested_cell={{7},{1,2,3,4,5,6,7,8}};
static struct zero_record zero_cell;
#define OBSERVE(name,field) unsigned long read_##name(void){return name##_cell.field;}
OBSERVE(char,tail[7]) OBSERVE(word,tail[1]) OBSERVE(narrow,tail[1])
OBSERVE(signed,tail[2]) OBSERVE(enum,tail[1]) OBSERVE(alias,tail[1])
OBSERVE(qualified,tail[1]) OBSERVE(nested,tail[7]) OBSERVE(zero,count)
int main(void){return read_char()+read_word()+read_narrow()+read_signed()+read_enum()+read_alias()+read_qualified()+read_nested()+read_zero();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','globals','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--baseline-matches',action='store_true',help='the baseline already supports unsized allocation extents')
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];gen=a.out/'generator';run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',gen]);names=['char','word','narrow','signed','enum','alias','qualified','nested','zero'];allcells={n+'_cell'for n in names}
 for mode in ['poc','fixed-tail','element-sign','record-size','offset','contract','array-contract','short-extent','alias','global','init-data','source-prefix','no-debug']:
  d=a.out/mode;d.mkdir(exist_ok=True);s=SOURCE
  if mode=='alias':s+='extern struct char_record alias_char __attribute__((alias("char_cell")));\n'
  if mode=='global':s=s.replace('static struct char_record char_cell','struct char_record char_cell')
  if mode=='init-data':s=s.replace('char_cell={','char_cell __attribute__((section(".init.data")))={')
  if mode=='source-prefix':s=s.replace('unsigned long count;','long count;')
  (d/'source.c').write_text(s);run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',d/'source.c','-o',d/'native']);run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);run(mode+'-types',[gen,d/'native',mode,d/'old.btf'])
  for arm,encoder in [('before',a.before),('after',a.after)]:
   q=run(mode+'-'+arm,[encoder,d/'native',d/'old.btf',d/(arm+'.btf'),'--retained-storage']);added={x.split(b'\t')[0].decode()for x in q.stdout.splitlines()};expected=set(allcells) if arm=='after'or a.baseline_matches else set()
   if mode in ['fixed-tail','source-prefix','no-debug']:expected=set()
   if mode in ['element-sign','array-contract']:expected-= {'char_cell','nested_cell','zero_cell'}
   if mode in ['record-size','offset','contract','alias','global','init-data']:expected-= {'char_cell'}
   if mode=='short-extent':expected-= {'word_cell'}
   assert added==expected,(mode,arm,added,expected)
   run(mode+'-'+arm+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/(arm+'.btf')),d/'native',d/(arm+'-image')]);q=run(mode+'-'+arm+'-bind',[a.globals,d/'source.bc',d/(arm+'-image'),d/(arm+'.bc')]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'};assert bound==added,(mode,arm,bound,added);run(mode+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc'),*['read_'+n for n in names],'main']);run(mode+'-'+arm+'-repeat',[encoder,d/'native',d/(arm+'.btf'),d/(arm+'-repeat.btf'),'--retained-storage']);assert(d/(arm+'.btf')).read_bytes()==(d/(arm+'-repeat.btf')).read_bytes();rows.append(dict(case=mode,arm=arm,added=len(added),bodies_equal=10,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
