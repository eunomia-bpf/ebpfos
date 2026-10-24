#!/usr/bin/env python3
"""Erase wholly unobserved native register words without inventing pointers."""
import argparse,gzip,json,re,subprocess
from pathlib import Path

SOURCE='''struct object { unsigned long value; };
__attribute__((noinline)) long root(struct object *object,char *buffer,unsigned long size,long *position) {
 return -21;
}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','work','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
 def run(argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
  commands.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
  assert q.returncode==0,(argv,q.stdout,q.stderr);return q
 (a.work/'native.c').write_text(SOURCE+'int main(void){return 0;}\n')
 run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',a.work/'native.c','-o',a.work/'native'])
 run(['pahole','-J',a.work/'native'])
 (a.work/'source.c').write_text(SOURCE);run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',a.work/'source.c','-o',a.work/'source.bc'])
 text=run(['llvm-dis-18',a.work/'source.bc','-o','-']).stdout
 declaration=next(x for x in text.splitlines()if x.startswith('define ')and'@root('in x)
 scope=re.search(r'!dbg !(\d+)',declaration)[1]
 record=next(x for x in text.splitlines()if x.startswith('!'+scope+' ='))
 signature=re.search(r'type: !(\d+)',record)[1];next_id=max(map(int,re.findall(r'(?m)^!(\d+) =',text)))+1
 text=text.replace(declaration,declaration.replace(' {',f' !ebpfos.source.value-abi !{next_id} {{'))+f'\n!{next_id} = !{{!{signature}}}\n'
 (a.work/'members').write_text('root\n')
 cases={'unobserved':text,
  'used-address':text.replace('ret i64 -21','%bits = ptrtoint ptr %0 to i64\n  ret i64 %bits'),
  'undefined-body':text.replace('ret i64 -21','ret i64 poison'),
  'escaped-entry':text+'\n@escaped = global ptr @root\n',
  'special-register':text.replace('ptr nocapture noundef readnone %0','ptr inreg nocapture noundef readnone %0'),
 }
 assert cases['special-register']!=text
 for name,source in cases.items():
  w=a.work/name;w.mkdir(exist_ok=True);(w/'source.ll').write_text(source);run(['llvm-as-18',w/'source.ll','-o',w/'source.bc'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   run([tool,w/'source.bc',a.work/'native',a.work/'members',w/(arm+'.bc'),w/(arm+'.json')])
   report=json.loads((w/(arm+'.json')).read_text());status=report[0]['status']
   transformed=run(['llvm-dis-18',w/(arm+'.bc'),'-o','-']).stdout
   header=next(x for x in transformed.splitlines()if x.startswith('define ')and'@root('in x)
   erased='@root()'in header
   assert erased==(name=='unobserved'and arm=='after'),(name,arm,status,header)
   if erased:
    assert status=='registers_restored'and report[0]['erased_native_arguments']==4
    assert '!ebpfos.source.value-abi'in header and '!ebpfos.source.transport-abi'in header
   checks.append(dict(case=name,arm=arm,status=status,erased=erased))
 for name,native_source in [
  ('wrong-result',SOURCE.replace('long root(','int root(')),
  ('nonregister-input',SOURCE.replace('unsigned long value;','unsigned long value,other;').replace('struct object *object','struct object object')),
 ]:
  w=a.work/name;w.mkdir(exist_ok=True);(w/'native.c').write_text(native_source+'int main(void){return 0;}\n')
  run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',w/'native.c','-o',w/'native']);run(['pahole','-J',w/'native'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   run([tool,a.work/'unobserved/source.bc',w/'native',a.work/'members',w/(arm+'.bc'),w/(arm+'.json')])
   report=json.loads((w/(arm+'.json')).read_text());status=report[0]['status']
   transformed=run(['llvm-dis-18',w/(arm+'.bc'),'-o','-']).stdout
   header=next(x for x in transformed.splitlines()if x.startswith('define ')and'@root('in x)
   assert '@root()'not in header,(name,arm,status)
   checks.append(dict(case=name,arm=arm,status=status,erased=False))
 (a.work/'oracle.c').write_text('''struct object {unsigned long value;};
extern long root(struct object *,char *,unsigned long,long *);
int main(void){for(unsigned long i=0;i<257;i++){struct object object={i};char buffer[8]={1,2,3,4,5,6,7,8};long position=i*37;
if(root(&object,buffer,i*18446744073709551557UL,&position)!=-21||object.value!=i||position!=(long)(i*37))return 1;
for(unsigned j=0;j<8;j++)if(buffer[j]!=(char)(j+1))return 2;
if(root(0,0,i,0)!=-21)return 3;}return 0;}\n''')
 run(['clang-18',a.work/'unobserved/after.bc',a.work/'oracle.c','-o',a.work/'oracle']);run([a.work/'oracle'])
 run(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',a.work/'unobserved/after.bc','-o',a.work/'root.o'])
 result=dict(checks=checks,host_return_state_pairs=514,kvm=False)
 (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(dict(controls=len(checks),host_return_state_pairs=514)))
if __name__=='__main__':main()
