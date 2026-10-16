#!/usr/bin/env python3
"""Exact native enum descriptions recover omitted local storage; mismatches refuse."""
import argparse,gzip,json,subprocess
from pathlib import Path
SOURCE='''enum positive {POS_ZERO=0,POS_LAST=7};
enum negative {NEG_FIRST=-3,NEG_LAST=5};
enum high {HIGH_ZERO=0,HIGH_LAST=0x80000000U};
enum wide_signed {WIDE_NEG=-1,WIDE_POS=0x100000000LL};
enum wide_unsigned {WIDE_ZERO=0,WIDE_HIGH=0x8000000000000000ULL};
struct enum_record {enum positive positive;enum negative negative;};
struct enum_cycle {enum positive value;struct enum_cycle *next;};
struct enum_anonymous {enum {ANON_FIRST=0,ANON_LAST=9} value;};
#define CELL(fn,type,init) unsigned long long fn(void) {static type value=init;return *(volatile unsigned char *)&value;}
CELL(positive,enum positive,POS_LAST)
CELL(negative,enum negative,NEG_FIRST)
CELL(high,enum high,HIGH_LAST)
CELL(negative_wide,enum wide_signed,WIDE_NEG)
CELL(positive_wide,enum wide_unsigned,WIDE_HIGH)
CELL(record,struct enum_record, {0})
CELL(qualified,const enum positive,POS_LAST)
CELL(cycle,struct enum_cycle, {0})
CELL(anonymous,struct enum_anonymous, {0})
int main(void){return positive()+negative()+high()+negative_wide()+positive_wide()+record()+qualified()+cycle()+anonymous();}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['encoder','globals','out']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--before',type=Path)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd):
  cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True);commands.append(dict(label=label,argv=cmd,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(a.out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q
 root=Path(__file__).resolve().parents[3];generator=a.out/'vocabulary'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
 names=['positive','negative','high','negative_wide','positive_wide','record','qualified','cycle','anonymous']
 for mode in ['poc','value','sign','name','width','enumerator','count','contract','field-contract','no-debug']:
  f=a.out/mode;f.mkdir(exist_ok=True);(f/'source.c').write_text(SOURCE)
  run(mode+'-native',['clang-18','-O0',*(['-g','-gdwarf-5']if mode!='no-debug'else[]),'-no-pie',f/'source.c','-o',f/'native'])
  run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',f/'source.c','-o',f/'source.bc'])
  run(mode+'-vocabulary',[generator,f/'native',mode,f/'vocabulary.btf'])
  run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(f/'vocabulary.btf'),f/'native',f/'input-image'])
  expected=set()if mode=='no-debug'else {name+'.value'for name in names}
  if mode in ['value','sign','name','width','enumerator','count','contract']:expected-={x+'.value'for x in ['positive','record','qualified','cycle']}
  if mode=='field-contract':expected.remove('record.value')
  for arm,encoder in ([('before',a.before)]if a.before else [])+[('after',a.encoder)]:
   target=f/(arm+'.btf');image=f/(arm+'-image');output=f/(arm+'.bc')
   run(mode+'-'+arm+'-complete',[encoder,f/'input-image',f/'vocabulary.btf',target])
   run(mode+'-'+arm+'-output',['llvm-objcopy-18','--update-section=.BTF='+str(target),f/'input-image',image])
   q=run(mode+'-'+arm+'-bind',[a.globals,f/'source.bc',image,output]);bound={x['symbol']for x in json.loads(q.stdout)if x['status']=='typed kernel symbol'}
   assert bound==(expected if arm=='after'else set()),(mode,arm,bound,expected)
   run(mode+'-'+arm+'-bodies',['llvm-diff-18',f/'source.bc',output,*names,'main'])
   # Retained completion must be byte-for-byte stable, including enum IDs.
   repeat=f/(arm+'-repeat.btf');run(mode+'-'+arm+'-repeat',[encoder,image,target,repeat]);assert repeat.read_bytes()==target.read_bytes()
   rows.append(dict(case=mode,arm=arm,typed_bindings=len(bound),bodies_equal=10,executed=False))
 (a.out/'checks.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
