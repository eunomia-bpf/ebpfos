#!/usr/bin/env python3
"""One code-address ABI family, plus pointer/contract/escape refusals."""
import argparse,json,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types

SOURCE=r'''
typedef unsigned long word;
typedef word (*operation)(word);
__attribute__((noinline)) word bits(operation fn,word n,word *out) {
 word value=(word)fn, result=(value>>3)^n;
 if(out)*out=result;return fn?result+value:result+17;
}
__attribute__((noinline)) word forward(operation fn,word n,word *out) {return bits(fn,n,out);}
word null_code(operation fn) {return fn==0;}
word select_code(operation fn,word n) {operation p=n?fn:0;return (word)p;}
word data_bits(void *p) {return (word)p;}
word code_read(operation fn) {return *(volatile word *)(void *)fn;}
word code_call(operation fn,word n) {return fn(n);}
extern word native_forward(operation,word);
word code_native(operation fn,word n) {return native_forward(fn,n);}
operation saved;
word code_save(operation fn) {saved=fn;return 9;}
__attribute__((nonnull(1))) word code_required(operation fn) {return (word)fn;}
word code_tag(operation fn __attribute__((btf_decl_tag("arg:ctx")))) {return (word)fn;}
word code_qualified(operation fn) {return (word)fn;}
word code_other(operation fn,word *p __attribute__((btf_decl_tag("arg:nonnull")))) {return (word)fn^*p;}
word code_address(operation fn) {return (word)fn;}
word code_bound(operation fn) {return (word)fn;}
word (*published)(operation)=code_address;
'''
DRIVER=r'''
#include <stdio.h>
typedef unsigned long word;
typedef word (*operation)(word);
extern word bits(operation,word,word*),forward(operation,word,word*);
extern word null_code(operation),select_code(operation,word),code_other(operation,word*);
word native_forward(operation f,word n){return (word)f^n;}
int main(void){
 word sum=0;
 for(word i=0;i<8192;i++){
  word raw=i?i*0x9e3779b97f4a7c15UL:0,x=raw^0xfedcba9876543210UL,a=0,b=0;
  operation fn=(operation)raw;
  word r=bits(fn,x,&a),s=forward(fn,x,&b);
  word isnull=null_code(fn),selected=select_code(fn,x),other=code_other(fn,&x);
  if(a!=b||r!=s||isnull!=(raw==0)||selected!=(x?raw:0)||other!=(raw^x))return 1;
  printf("%lu,%lu,%lu,%lu,%lu,%lu,%lu,%lu\n",i,r,a,s,b,isnull,selected,other);
  sum^=r+a;
 }
 printf("result_store_pairs,8192\nchecksum,%lu\ndifferences,0\n",sum);return 0;
}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['plugin','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--entry-abi',type=Path)
 a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True)
  (o/(label+'.log')).write_bytes(r.stdout+r.stderr);commands.append(dict(label=label,argv=args,rc=r.returncode))
  (o/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode();return r.stdout.decode()
 (o/'family.c').write_text(SOURCE);(o/'driver.c').write_text(DRIVER)
 run('compile',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',o/'family.c','-o',o/'native.bc'])
 run('bpf',['clang-18','-target','bpf','-g','-O1','-emit-llvm','-c',o/'family.c','-o',o/'before.bc'])
 source=run('bpf-debug',['llvm-dis-18',o/'before.bc','-o','-'])
 # A qualified code-pointer negative is an explicit LLVM metadata control.
 # Clang18 drops btf_type_tag on this callback typedef spelling; a C spelling
 # alone must not be counted as exercising the qualifier refusal.
 nodes={int(m[1]):m[2]for m in re.finditer(r'^!(\d+) = (.*)$',source,re.M)}
 definition=next(x for x in source.splitlines()if x.startswith('define ')and'@code_qualified('in x)
 scope=int(re.search(r'!dbg !(\d+)',definition)[1]);signature=int(re.search(r'type: !(\d+)',nodes[scope])[1])
 array=int(re.search(r'types: !(\d+)',nodes[signature])[1]);args=re.findall(r'!\d+|null',nodes[array])
 pointer=int(args[1][1:])
 while 'DW_TAG_pointer_type' not in nodes[pointer]:pointer=int(re.search(r'baseType: !(\d+)',nodes[pointer])[1])
 i=max(nodes)+1
 source=source.replace('!'+str(scope)+' = '+nodes[scope], '!'+str(scope)+' = '+nodes[scope].replace('type: !'+str(signature)+',','type: !'+str(i+4)+','))
 source+='\n!'+str(i)+' = !{!"btf_type_tag", !"user"}\n!'+str(i+1)+' = !{!'+str(i)+'}\n'
 source+='!'+str(i+2)+' = '+nodes[pointer][:-1]+', annotations: !'+str(i+1)+')\n'
 args[1]='!'+str(i+2);source+='!'+str(i+3)+' = !{'+', '.join(args)+'}\n'
 source+='!'+str(i+4)+' = '+nodes[signature].replace('types: !'+str(array),'types: !'+str(i+3))+'\n'
 for ident,node in nodes.items():
  if node.startswith('!DILocalVariable(')and 'scope: !'+str(scope)+','in node and 'arg: 1,'in node:
   source=source.replace('!'+str(ident)+' = '+node,'!'+str(ident)+' = '+re.sub(r'type: !\d+', 'type: !'+str(i+2),node))
 (o/'qualified-control.ll').write_text(source)
 source='\n'.join(line.replace(' {',' !ebpfos.native.entry !'+str(i+5)+' {')
     if line.startswith('define ')and'@code_bound('in line else line for line in source.splitlines())+'\n'
 source+='!'+str(i+5)+' = !{!"kfunc", !"code_bound", i32 1, i32 2}\n'
 (o/'qualified-control.ll').write_text(source)
 run('qualified-control',['llvm-as-18',o/'qualified-control.ll','-o',o/'before.bc'])
 run('lower',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-code-address-arguments,verify',o/'before.bc','-o',o/'after.bc'])
 text=run('inspect',['llvm-dis-18',o/'after.bc','-o','-']);checks=[]
 for name in ['bits','forward','null_code','select_code','code_other','data_bits','code_read','code_call','code_native','code_save','code_required','code_tag','code_qualified','code_address','code_bound']:
  word=name in ['bits','forward','null_code','select_code','code_other']
  line=next(x for x in text.splitlines()if x.startswith('define ')and'@'+name+'('in x)
  assert re.search('@'+name+r'\(' + ('i64'if word else'ptr')+r'\b',line),(name,line)
  if word:
   assert '!ebpfos.source.value-abi' in line and '!ebpfos.source.transport-abi' in line
   assert '"ebpfos.address.word"' in line,(name,line)
  else:run('unchanged-'+name,['llvm-diff-18',o/'before.bc',o/'after.bc',name])
  checks.append(dict(case=name,code_address_abi=word,passed=True))
 if a.entry_abi:
  # The native register audit must recognize the same address representation
  # as the lowering. Check a real source prototype against its lowered body.
  for arm in ['before','after']:
   run('entry-extract-'+arm,['llvm-extract-18','--func=bits',o/(arm+'.bc'),'-o',o/('entry-'+arm+'.bc')])
  run('entry-native-types',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',o/'entry-before.bc','-o',o/'entry-native.o'])
  (o/'entry-members').write_text('bits\n')
  run('entry-abi',[a.entry_abi.resolve(),o/'entry-after.bc',o/'entry-native.o',o/'entry-members',o/'entry-report.json'])
  report=json.loads((o/'entry-report.json').read_text())
  assert report['compatible']==1 and report['functions'][0]['status']=='compatible'
  checks.append(dict(case='native_register_address_representation',code_address_abi=True,passed=True))
 # Check the actual emitted BTF, rather than the inlined source's debug node.
 run('tagged-source',['llvm-extract-18','--func=code_other',o/'after.bc','-o',o/'tagged.bc'])
 run('tagged-object',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',o/'tagged.bc','-o',o/'tagged.o'])
 types=btf_types(o/'tagged.o');functions={i:t['name']for i,t in types.items()if t['kind']==12}
 tags={(functions.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
 assert ('code_other','arg:nonnull',1) in tags,tags
 run('retarget',['opt-18','-mtriple=x86_64-unknown-linux-gnu','-passes=verify',o/'after.bc','-o',o/'after-native.bc'])
 for label,source in [('before',o/'native.bc'),('after',o/'after-native.bc')]:
  run(label+'-link',['clang-18','-O2','-static',source,o/'driver.c','-o',o/label])
  run(label+'-run',[o/label])
 assert (o/'before-run.log').read_bytes()==(o/'after-run.log').read_bytes()
 run('repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-code-address-arguments,verify',o/'after.bc','-o',o/'twice.bc'])
 run('idempotent',['llvm-diff-18',o/'after.bc',o/'twice.bc'])
 (o/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(controls=len(checks)+1,host_pairs=8192,kvm_claim=False)))
if __name__=='__main__':main()
