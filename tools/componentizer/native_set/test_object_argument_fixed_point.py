#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Settle inferred read and consumer contracts before source uses are captured."""
from pathlib import Path
import argparse,json,os,struct,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types

def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--counterexample',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(name,args,env=None):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env);(a.out/(name+'.log')).write_bytes(q.stdout+q.stderr);commands.append(dict(name=name,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');q.check_returncode();return q.stdout
 (a.out/'native.c').write_text('''struct scalar { long value; };
__attribute__((btf_decl_tag("bpf_kfunc"))) long consume(struct scalar *p) { return p->value; }
''')
 (a.out/'source.c').write_text('''struct scalar { long value; };
extern long consume(struct scalar *);
long unseeded(struct scalar *p,int flag) { return flag ? consume(p) : 3; }
long outer(struct scalar *p,int flag) { return unseeded(p,flag); }
long read_only(struct scalar *p) { return p->value; }
long explicit_read(struct scalar *p __attribute__((btf_decl_tag("arg:untrusted"))),int flag) { return flag ? consume(p) : 3; }
''')
 (a.out/'native.def').write_text('NATIVE_FUNCTION(consume, consume, 0)\n')
 run('native',['clang-18','-target','bpf','-g','-O2','-c',a.out/'native.c','-o',a.out/'native.o'])
 run('source',['clang-18','-target','bpf','-g','-O1','-fno-inline','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'native.o').resolve()),EBPFOS_NATIVE_SET=str((a.out/'native.def').resolve()));plugin='-load-pass-plugin='+str(a.plugin.resolve())
 run('imports',['opt-18',plugin,'-passes=ebpfos-native-set,verify',a.out/'source.bc','-o',a.out/'imports.bc'],env)
 tags=[];counts=[]
 for label,source in [('first',a.out/'imports.bc'),('repeat',a.out/'first.bc')]:
  reply=run(label,['opt-18',plugin,'-passes=ebpfos-btf-native-object-arguments,verify',source,'-o',a.out/(label+'.bc')],env)
  counts.append(json.loads(reply)['native_object_arguments'])
  run(label+'-object',['llc-18','-mtriple=bpf','-filetype=obj',a.out/(label+'.bc'),'-o',a.out/(label+'.o')])
  records=btf_types(a.out/(label+'.o'));names={i:x['name']for i,x in records.items()if x['kind']==12};tags.append({(names.get(x['target']),x['name'],struct.unpack('<i',x['payload'])[0])for x in records.values()if x['kind']==17})
 expected={('unseeded','arg:trusted',0),('outer','arg:trusted',0)}
 assert expected<=tags[1],tags
 assert ('read_only','arg:nonnull',0)in tags[1]and('read_only','arg:readonly',0)in tags[1]
 assert ('explicit_read','arg:untrusted',0)in tags[1]
 assert ('read_only','arg:trusted',0)not in tags[1]
 assert ('explicit_read','arg:trusted',0)not in tags[1]
 if a.counterexample:
  assert not expected<=tags[0]and counts[1]>0,(counts,tags)
 else:
  assert expected<=tags[0]and tags[0]==tags[1]and counts[1]==0,(counts,tags)
 result=dict(counterexample=a.counterexample,first_changes=counts[0],repeat_changes=counts[1],checks=7,passed=True);(a.out/'result.json').write_text(json.dumps(result)+'\n');print(json.dumps(result))
