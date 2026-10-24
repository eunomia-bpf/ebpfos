#!/usr/bin/env python3
"""Private argument layout stays checked when fastcc binds to a C export."""
import argparse,gzip,importlib.util,json,subprocess
from pathlib import Path

spec=importlib.util.spec_from_file_location('layouts',Path(__file__).with_name('test_packet_layout_imports.py'))
layouts=importlib.util.module_from_spec(spec);spec.loader.exec_module(layouts)

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['tool','previous','export','previous-export','work','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True);records=[];checks=[];pairs=0
 def run(argv):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
  records.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr))
  (a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
  return q
 def checked(argv):
  q=run(argv);assert q.returncode==0,(argv,q.stdout,q.stderr);return q
 def join(name,caller,provider,accept,tool):
  w=a.work/name;w.mkdir(exist_ok=True)
  for n,t in [('caller',caller),('provider',provider)]:
   (w/(n+'.ll')).write_text(t);checked(['llvm-as-18',w/(n+'.ll'),'-o',w/(n+'.bc')])
  q=run([tool,'--replace-native','--link',w/'caller.bc',w/'joined.bc',w/'provider.bc'])
  assert(q.returncode==0)==accept,(name,q.stdout,q.stderr)
  checks.append(dict(case=name,accepted=not q.returncode,diagnostic=q.stdout+q.stderr))
  if accept:checked(['opt-18','-passes=verify',w/'joined.bc','-disable-output'])
  return w
 for count in [3,4,5]:
  for width in [32,64]:
   caller,provider,chosen=layouts.sources(count,[0],[0],width)
   caller=caller.replace(' i64 @provider(',' fastcc i64 @provider(')
   name=f'{count}-{width}'
   join(name+'-before',caller,provider,False,a.previous)
   w=join(name,caller,provider,True,a.tool)
   text=checked(['llvm-dis-18',w/'joined.bc','-o','-']).stdout
   root=text.split('define i64 @root(',1)[1].split('\n}',1)[0]
   assert 'inttoptr'not in root and 'call fastcc'not in root
   ctype='unsigned int'if width==32 else'unsigned long'
   params=','.join(['unsigned long *','unsigned long *']+[ctype]*(count-2))
   args=','.join(['&first','&second']+['('+ctype+')(raw+'+str(i)+')'for i in range(2,count)])
   total='+'.join(['old','(unsigned long)&first','(unsigned long)&second']+['('+ctype+')(raw+'+str(i)+')'for i in range(2,count)])
   (w/'oracle.c').write_text('extern unsigned long root('+params+'); static unsigned calls; unsigned long produce(unsigned long x){++calls;return x;}\nint main(void){for(unsigned long i=0;i<257;i++){unsigned long raw=i*18446744073709551557UL,old=i*37,first=old,second=i*59;calls=0;unsigned long result=root('+args+');if(result!=('+total+')||first!=old+1||second!=i*59||calls!=1)return 1;}return 0;}\n')
   checked(['clang-18','-O2','-Wno-override-module',w/'joined.bc',w/'oracle.c','-o',w/'host']);checked([w/'host']);pairs+=257
 caller,provider,_=layouts.sources(3,[0],[0],64);caller=caller.replace(' i64 @provider(',' fastcc i64 @provider(')
 controls={
  'escaped-packet':caller.replace(' %result = call',' call void @escape(ptr %packet)\n %result = call')+'\ndeclare void @escape(ptr)\n',
  'arbitrary-address-bits':caller.replace('store i64 %word1','store i64 %produced'),
  'missing-store':caller.replace(' store i64 %word1, ptr %slot0, align 8',''),
  'volatile-store':caller.replace('store i64 %word1','store volatile i64 %word1'),
  'mismatched-call-convention':caller.replace('call fastcc i64 @provider','call i64 @provider'),
  'native-boundary':caller.replace(') #0\ndeclare i64 @produce',') #0 section ".ksyms"\ndeclare i64 @produce'),
  'source-conflict':caller.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),
 }
 for n,c in controls.items():join(n,c,provider,False,a.tool)
 assert controls['native-boundary']!=caller
 join('reverse-transition',caller.replace('fastcc ',''),provider.replace('define i64 @provider','define fastcc i64 @provider'),False,a.tool)
 # The C exporter must retain the existing packet representation in its own
 # scope, even when the physical packet formal has debug type void*.
 provider=provider.replace('define i64 @provider','define fastcc i64 @provider')
 caller=caller.replace('!ebpfos.source.value-abi !13','!ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !13')
 provider=provider.replace('!ebpfos.source.value-abi !13','!ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !13')
 provider=provider.replace('type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition','type: !115, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition')
 provider+='\n!115 = !DISubroutineType(types: !116)\n!116 = !{!5, !10, !117}\n!117 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)\n'
 w=a.work/'export';w.mkdir(exist_ok=True);(w/'provider.ll').write_text(provider);(w/'members').write_text('provider\n')
 checked(['llvm-as-18',w/'provider.ll','-o',w/'provider.bc'])
 for label,tool,accept in [('before',a.previous_export,False),('after',a.export,True)]:
  checked([tool,w/'provider.bc',w/(label+'.bc'),'--inline-entry',w/'members'])
  text=checked(['llvm-dis-18',w/(label+'.bc'),'-o','-']).stdout
  exported=next(line for line in text.splitlines()if line.startswith('define ')and'@provider('in line)
  assert('!ebpfos.source.transport-abi'in exported)==accept
  join('export-'+label,caller,text,accept,a.tool)
 result=dict(checks=checks,host_return_state_pairs=pairs,kvm=False)
 (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(dict(checks=len(checks),host_return_state_pairs=pairs)))
if __name__=='__main__':main()
