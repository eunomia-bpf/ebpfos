#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Mixed native object/buffer contracts retain each argument's own role."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types

COMMON='struct item { long value; struct item *next; }; struct scalar { long value; };\n'
NATIVE=COMMON+r'''
__attribute__((btf_decl_tag("bpf_kfunc"))) long mixed(struct item *object,struct item *buffer,unsigned buffer__sz) { return object->value+buffer__sz; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long reversed(struct item *buffer,unsigned buffer__sz,struct item *object) { return object->value+buffer__sz; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long two_buffers(struct item *left,unsigned left__sz,struct item *object,struct item *right,unsigned right__sz) { return object->value+left__sz+right__sz; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long buffer_only(struct item *buffer,unsigned buffer__sz) { return buffer__sz; }
__attribute__((btf_decl_tag("bpf_kfunc"))) long scalar_mixed(struct scalar *object,struct item *buffer,unsigned buffer__sz) { return object->value+buffer__sz; }
'''
SOURCE=COMMON+r'''
extern long mixed(struct item *,struct item *,unsigned);
extern long reversed(struct item *,unsigned,struct item *);
extern long two_buffers(struct item *,unsigned,struct item *,struct item *,unsigned);
extern long buffer_only(struct item *,unsigned);
extern long scalar_mixed(struct scalar *,struct item *,unsigned);
long direct(struct item *p,struct item *b) { return mixed(p,b,16); }
long reverse(struct item *p,struct item *b) { return reversed(b,16,p); }
long two(struct item *p,struct item *b,struct item *c) { return two_buffers(b,16,p,c,16); }
long guarded(struct item *p,struct item *b) { return p ? mixed(p,b,16) : 7; }
long mandatory(struct item *p,struct item *b,int flag) { long n=*(volatile long *)&p->value;return n+(flag ? mixed(p,b,16) : 0); }
long optional_path(struct item *p,struct item *b,int flag) { return flag ? mixed(p,b,16) : 7; }
long scalar_optional_path(struct scalar *p,struct item *b,int flag) { return flag ? scalar_mixed(p,b,16) : 7; }
long explicit(struct item *p __attribute__((btf_decl_tag("arg:untrusted"))),struct item *b) { return mixed(p,b,16); }
long loaded(struct item *p,struct item *b) { return mixed(p->next,b,16); }
long sized(struct item *b) { return buffer_only(b,16); }
long incoming(struct item *p) { return mixed((struct item *)256,p,16); }
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--plugin',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args,env=None):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,env=env)
  (out/(label+'.log')).write_bytes(q.stdout+q.stderr);commands.append(dict(label=label,argv=args,rc=q.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout.decode()
 for name,source in [('native',NATIVE),('source',SOURCE)]:
  path=out/(name+'.c');path.write_text(source)
  run(name+'-cc',['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',path,'-o',out/(name+'.bc')])
 run('native-object',['llc-18','-mtriple=bpf','-filetype=obj',out/'native.bc','-o',out/'native.o'])
 (out/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n'for n in ['mixed','reversed','two_buffers','buffer_only','scalar_mixed']))
 env={**os.environ,'EBPFOS_TYPE_BTF':str(out/'native.o'),'EBPFOS_NATIVE_SET':str(out/'native.def')}
 plugin='-load-pass-plugin='+str(a.plugin.resolve())
 run('imports',['opt-18',plugin,'-passes=ebpfos-native-set,verify',out/'source.bc','-o',out/'imports.bc'],env)
 run('types',['opt-18',plugin,'-passes=ebpfos-btf-object-types,verify',out/'imports.bc','-o',out/'types.bc'],env)
 run('object',['llc-18','-mtriple=bpf','-filetype=obj',out/'types.bc','-o',out/'program.o'])
 types=btf_types(out/'program.o');names={i:t['name']for i,t in types.items()if t['kind']==12}
 tags={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17}
 # Conditional pointer-bearing native inputs have a nullable checked object
 # contract too. A pointer-free conditional input keeps its memory interface;
 # neither that object nor the neighbouring sized buffer acquires trust.
 positive={'direct','reverse','two','guarded','mandatory','optional_path'}
 negative={'scalar_optional_path','explicit','loaded','sized','incoming'}
 for name in positive|negative:
  assert ((name,'arg:trusted',0)in tags)==(name in positive),(name,sorted(tags))
  assert ((name,'arg:nullable',0)in tags)==(name in positive),(name,sorted(tags))
 for name in positive:
  assert (name,'arg:trusted',1)not in tags,(name,sorted(tags))
 assert ('scalar_optional_path','arg:trusted',1)not in tags
 assert ('scalar_optional_path','arg:untrusted',1)in tags
 assert ('two','arg:trusted',2)not in tags
 assert ('explicit','arg:untrusted',0)in tags
 # Inference describes a checked interface; it must not rewrite a source
 # operation, comparison, branch, packet address or call argument.
 before=run('before',['llvm-dis-18',out/'imports.bc','-o','-'])
 after=run('after',['llvm-dis-18',out/'types.bc','-o','-'])
 import re
 def body(text,name):
  s=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',text,re.M|re.S)[1]
  attrs=dict(re.findall(r'^attributes #(\d+) = (.*)$',text,re.M))
  s=re.sub(r'#(\d+)',lambda m:attrs[m[1]],s)
  s=re.sub(r', !ebpfos\.btf\.(pointee|access) !\d+','',s)
  return re.sub(r'!\d+','!slot',s)
 for name in positive|negative:assert body(before,name)==body(after,name),name
 summary=dict(controls=len(positive|negative),trusted=len(positive),buffer_roles_preserved=True,bodies_unchanged=True)
 (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
