#!/usr/bin/env python3
"""An unused native word keeps nominal type, not an inaccessible old layout."""
import argparse,gzip,json,re,subprocess
from pathlib import Path
SOURCE='''struct object {unsigned long value;};
__attribute__((noinline)) long root(struct object *unused,unsigned command,unsigned long tail){return command==21520?-25:-5;}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['before','after','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
 def run(argv,expected=0):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
  commands.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
  assert q.returncode==expected,(argv,q.returncode,q.stdout,q.stderr);return q
 (a.work/'native.c').write_text(SOURCE.replace('unsigned long value;','unsigned long value,extension;')+'int main(void){return 0;}\n')
 run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',a.work/'native.c','-o',a.work/'native']);run(['pahole','-J',a.work/'native'])
 (a.work/'source.c').write_text(SOURCE);run(['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-emit-llvm','-c',a.work/'source.c','-o',a.work/'source.bc'])
 source=run(['llvm-dis-18',a.work/'source.bc','-o','-']).stdout;header=next(x for x in source.splitlines()if x.startswith('define ')and'@root('in x)
 nodes={m[1]:m[2]for line in source.splitlines()if(m:=re.match(r'!(\d+) = (.*)',line))};scope=re.search(r'!dbg !(\d+)',header)[1]
 signature=re.search(r'type: !(\d+)',nodes[scope])[1];array=re.search(r'types: !(\d+)',nodes[signature])[1];types=re.findall(r'!(\d+)',nodes[array]);pointer=types[1]
 next_id=max(map(int,nodes))+1;logical,word,physical_array,physical_signature=map(str,range(next_id,next_id+4))
 # Fixture only: retain the C pointer signature while representing its
 # unobserved incoming register as the existing compiler scalar word.
 changed=re.sub(r'ptr [^,]* %0,','i64 %0,',header)
 assert changed!=header
 changed=changed.replace(' {',f' !ebpfos.source.value-abi !{logical} {{')
 source=source.replace(header,changed).replace('metadata ptr %0,','metadata ptr poison,')
 old_scope='!'+scope+' = '+nodes[scope];source=source.replace(old_scope,old_scope.replace('type: !'+signature+',','type: !'+physical_signature+','))
 physical=list(types);physical[1]=word
 source+=f'\n!{logical} = !{{!{signature}}}\n!{word} = !DIBasicType(name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_unsigned)\n!{physical_array} = !{{'+', '.join('!'+x for x in physical)+f'}}\n!{physical_signature} = !DISubroutineType(types: !{physical_array})\n'
 tagged=source.replace('!'+pointer+' = '+nodes[pointer],'!'+pointer+' = '+nodes[pointer][:-1]+f', annotations: !{next_id+4})')
 tagged+=f'\n!{next_id+4} = !{{!{next_id+5}}}\n!{next_id+5} = !{{!"btf_type_tag", !"nonnull"}}\n'
 cases={'unused-word':source,'used-word':re.sub(r'ret i64 %\d+','ret i64 %0',source),
  'physical-pointer':source.replace('@root(i64 %0,','@root(ptr %0,'),
  'wrong-nominal':source.replace('name: "object"','name: "another_object"'),
  'tagged-pointer':tagged,'short-word':source.replace('@root(i64 %0,','@root(i32 %0,')}
 assert cases['used-word']!=source and cases['tagged-pointer']!=source
 (a.work/'members').write_text('root\n')
 for name,text in cases.items():
  w=a.work/name;w.mkdir(exist_ok=True);(w/'input.ll').write_text(text);run(['llvm-as-18',w/'input.ll','-o',w/'input.bc'])
  for arm,tool in [('before',a.before),('after',a.after)]:
   accepted=(name=='unused-word'and arm=='after')or name=='physical-pointer'
   run([tool,w/'input.bc',a.work/'native',a.work/'members',w/(arm+'.json')],0 if accepted else 6)
   report=json.loads((w/(arm+'.json')).read_text());v=report['functions'][0]
   assert (v['status']=='compatible')==accepted,(name,arm,v)
   if name=='unused-word'and accepted:assert v['unused_object_address_formals']==v['erased_address_formals']==1 and v['compiled_arguments']==v['native_arguments']==3
   checks.append(dict(case=name,arm=arm,status=v['status'],accepted=accepted))
 (a.work/'oracle.c').write_text('''struct object {unsigned long value;};
extern long root(struct object *,unsigned,unsigned long);
int main(void){for(unsigned i=0;i<257;i++){struct object object={i};unsigned command=i?i*16777619U:21520U;long expected=command==21520?-25:-5;
if(root(&object,command,~(unsigned long)i)!=expected||object.value!=i)return 1;
if(root(0,command,0)!=expected)return 2;}return 0;}\n''')
 run(['clang-18',a.work/'unused-word/input.bc',a.work/'oracle.c','-o',a.work/'oracle']);run([a.work/'oracle'])
 run(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',a.work/'unused-word/input.bc','-o',a.work/'root.o'])
 result=dict(checks=checks,host_return_state_pairs=514,kvm=False)
 (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()));print(json.dumps(dict(controls=len(checks),host_return_state_pairs=514)))
if __name__=='__main__':main()
