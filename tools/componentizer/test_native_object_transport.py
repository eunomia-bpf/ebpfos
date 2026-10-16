#!/usr/bin/env python3
"""Checked object roles survive unrelated argument-word lowering; host/LLVM only."""
import argparse, importlib.util, json, os, re, subprocess, time
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct node { struct node *next; word value; };
struct leaf { word value; };
void transported(struct node *p __attribute__((btf_decl_tag("arg:nonnull"))),const void *unused) {p->value=7;}
void untrusted(struct node *p __attribute__((btf_decl_tag("arg:untrusted"))),const void *unused) {p->value=7;}
void scalar_only(struct leaf *p __attribute__((btf_decl_tag("arg:nonnull"))),const void *unused) {p->value=7;}
void opaque(void *p __attribute__((btf_decl_tag("arg:nonnull"))),const void *unused) {*(word *)p=7;}
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--packet',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  start=time.time();q=subprocess.run(list(map(str,args)),capture_output=True,text=True,env=env);commands.append(dict(label=label,argv=list(map(str,args)),rc=q.returncode,seconds=time.time()-start,stdout=q.stdout,stderr=q.stderr));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert not q.returncode,(label,q.stderr[-2400:]);return q.stdout
 here=Path(__file__).resolve().parent
 spec=importlib.util.spec_from_file_location('object_arguments',here/'test_btf_object_arguments.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 def tags(path):
  import struct
  types=helper.btf_types(path);names={i:t['name']for i,t in types.items()if t['kind']==12}
  return {(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
 (w/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-O2','-g','-emit-llvm','-c',w/'source.c','-o',w/'source.bc'])
 run('native-types',['clang-18','-target','bpf','-O2','-g','-c',w/'source.c','-o',w/'native.o'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
 run('packet',['opt-18','-load-pass-plugin='+str(a.packet.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',w/'source.bc','-o',w/'packet.bc'],env)
 packed=run('packet-text',['llvm-dis-18',w/'packet.bc','-o','-'])
 definition=next(x for x in packed.splitlines()if x.startswith('define ')and'@transported('in x)
 assert 'ptr 'in definition and 'i64 'in definition and 'source.transport-abi'in definition,definition
 cases=[]
 def lower(label,plugin,input,native,expected):
  env={**os.environ,'EBPFOS_TYPE_BTF':str(native)};output=w/(label+'.bc')
  run(label,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-native-object-arguments,verify',input,'-o',output],env)
  run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',output,'-o',w/(label+'.o')])
  found=tags(w/(label+'.o'));assert (('transported','arg:trusted',0)in found)==expected,(label,found)
  assert ('transported','arg:nonnull',0)in found,(label,found)
  for name in ['untrusted','scalar_only','opaque']:assert (name,'arg:trusted',0)not in found,(label,name,found)
  run(label+'-body-diff',['llvm-diff-18',input,output]);cases.append(dict(case=label,typed_object=expected,body_differences=0,untrusted_scalar_and_opaque_preserved=True))
 lower('baseline',a.before,w/'packet.bc',w/'native.o',False)
 lower('candidate',a.after,w/'packet.bc',w/'native.o',True)
 erased=re.sub(r' !ebpfos.source.transport-abi !\d+','',packed);(w/'missing.ll').write_text(erased)
 lower('missing-transport',a.after,w/'missing.ll',w/'native.o',False)
 # Mismatch only the saved physical slot, preserving the current declaration.
 ident=re.search(r'!ebpfos.source.transport-abi !(\d+)',definition).group(1)
 record=re.search(r'^!'+ident+r' = !\{!(\d+)\}',packed,re.M).group(1)
 array=re.search(r'^!'+record+r' = !DISubroutineType\(types: !(\d+)\)',packed,re.M).group(1)
 line=re.search(r'^!'+array+r' = !\{[^\n]+',packed,re.M).group(0)
 ids=re.findall(r'!\d+',line.split(' = ',1)[1]);assert len(ids)==2,line
 wrong=line.replace(ids[0],ids[1],1);(w/'changed-slot.ll').write_text(packed.replace(line,wrong))
 lower('changed-pointer-slot',a.after,w/'changed-slot.ll',w/'native.o',False)
 for label,text in [('changed-layout',SOURCE.replace('word value; };','word value; word padding; };',1)),('changed-nominal',SOURCE.replace('struct node','struct other_node'))]:
  path=w/(label+'.c');path.write_text(text);native=w/(label+'.native.o');run(label+'-native',['clang-18','-target','bpf','-O2','-g','-c',path,'-o',native]);lower(label,a.after,w/'packet.bc',native,False)
 result=dict(cases=cases,controls=len(cases)*6,source_instructions_changed=0,KVM=False);(w/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
