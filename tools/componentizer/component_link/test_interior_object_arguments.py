#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compose checked compiled interior-object requirements without pointer facts."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
SHAPES='''struct leaf {long value;};
struct item {long value;struct leaf *next;};
struct enclosing {long prefix;struct item member;};
struct outer {long lead;struct enclosing inner;};
struct slot {struct enclosing *value;};
struct other {long prefix;struct item member;};
'''
N='__attribute__((btf_decl_tag("arg:nonnull")))'
T='__attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:offset:8")))'
CONSUMER='''__attribute__((noinline)) long consume(struct enclosing *p TAG) {
 return ((struct enclosing *)((char *)p-8))->prefix;
}
'''
CAST='(struct enclosing *)((char *)p+8)'

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['plugin','before_plugin','out']:p.add_argument('--'+n.replace('_','-'),type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);cmds=[]
 def run(label,argv,env=None):
  q=subprocess.run(list(map(str,argv)),capture_output=True,env=env);cmds.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(cmds,indent=2)+'\n');(a.out/(label+'.log')).write_bytes(q.stdout+q.stderr);q.check_returncode();return q.stdout
 (a.out/'image.c').write_text(SHAPES+'long leaf_type(struct leaf *p){return p->value;}\nlong parent_type(struct enclosing *p){return p->prefix;}\nlong outer_type(struct outer *p){return p->lead;}\nlong slot_type(struct slot *p){return p->value!=0;}\nlong other_type(struct other *p){return p->prefix;}\n')
 run('image',['clang-18','-target','bpf','-g','-O1','-c',a.out/'image.c','-o',a.out/'image.o']);env={k:v for k,v in os.environ.items()if not k.startswith('EBPFOS_')};env['EBPFOS_TYPE_BTF']=str((a.out/'image.o').resolve());cases=[]
 def case(name,body,wanted,tag=T,consumer=CONSUMER,shapes=SHAPES):cases.append((name,shapes+consumer.replace('TAG',tag)+body+'\n',wanted))
 case('direct',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',True)
 case('guarded',f'long root(struct enclosing *p){{return p?consume({CAST}):0;}}',True)
 case('nested',f'long root(struct outer *p {N}){{return consume((struct enclosing *)((char *)&p->inner+8));}}',True)
 case('transitive',f'__attribute__((noinline)) long middle(struct enclosing *p){{return p?consume({CAST}):0;}}\nlong root(struct enclosing *p){{return p?middle(p):0;}}',True)
 case('zero',f'long root(struct enclosing *p {N}){{return consume(p);}}',True,T.replace('offset:8','offset:0'),CONSUMER.replace('-8','-0'))
 case('below-offset',f'long root(struct enclosing *p {N}){{return consume(p);}}',False)
 case('wrong-offset',f'long root(struct enclosing *p {N}){{return consume((struct enclosing *)((char *)p+16));}}',False)
 case('negative-offset',f'long root(struct enclosing *p {N}){{return consume((struct enclosing *)((char *)p-8));}}',False)
 case('dynamic-offset',f'long root(struct enclosing *p {N},long n){{return consume((struct enclosing *)((char *)p+n));}}',False)
 case('loaded-pointer',f'long root(struct slot *p {N}){{struct enclosing *q=p->value;return q?consume((struct enclosing *)((char *)q+8)):0;}}',False)
 case('explicit-untrusted',f'long root(struct enclosing *p {N} __attribute__((btf_decl_tag("arg:untrusted")))){{return consume({CAST});}}',False)
 case('different-layout',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,shapes=SHAPES.replace('long prefix;struct item member;','long prefix;struct item member;long extra;'))
 case('different-record',f'long root(struct other *p {N}){{return consume({CAST});}}',False)
 case('nullable-interior',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T[:-2]+',btf_decl_tag("arg:nullable")))')
 case('duplicate-offset',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T[:-2]+',btf_decl_tag("arg:offset:16")))')
 case('outside-object',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T.replace('offset:8','offset:24'))
 case('overflow-offset',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T.replace('offset:8','offset:2147483648'))
 case('negative-contract',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T.replace('offset:8','offset:-1'))
 case('unknown-contract',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,T[:-2]+',btf_decl_tag("arg:ctx")))')
 case('declaration',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,consumer='extern long consume(struct enclosing *p TAG);\n')
 case('unused-pointer-target',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',True,shapes=SHAPES.replace('struct leaf {long value;};','struct leaf {long value;long unused;};'))
 case('wrong-pointer-target',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,shapes=SHAPES.replace('struct leaf','struct other_leaf'))
 case('qualified-pointer',f'long root(struct enclosing *p {N}){{return consume({CAST});}}',False,consumer=CONSUMER.replace('struct enclosing *p TAG','struct enclosing __attribute__((btf_type_tag("rcu"))) *p TAG'))
 case('integer-roundtrip',f'long root(struct enclosing *p {N}){{volatile unsigned long bits=(unsigned long)p+8;return consume((struct enclosing *)bits);}}',False)
 rows=[]
 for name,source,wanted in cases:
  d=a.out/name;d.mkdir(exist_ok=True);(d/'source.c').write_text(source);run(name+'-source',['clang-18','-target','bpf','-O1','-fno-inline','-fno-delete-null-pointer-checks','-g','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  for arm,plugin in [('before',a.before_plugin),('after',a.plugin)]:
   run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',d/'source.bc','-o',d/(arm+'.bc')],env)
   run(name+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')]);types=btf_types(d/(arm+'.o'));names={i:t['name']for i,t in types.items()if t['kind']==12};tags={(names.get(t['target']),t['name'],struct.unpack('<i',t['payload'])[0])for t in types.values()if t['kind']==17};trusted=('root','arg:trusted',0)in tags;expected=wanted and arm=='after';assert trusted==expected,(name,arm,tags)
   if name in ['guarded','transitive']and expected:assert('root','arg:nullable',0)in tags
   run(name+'-'+arm+'-bodies',['llvm-diff-18',d/'source.bc',d/(arm+'.bc')]);rows.append(dict(case=name,arm=arm,expected_trusted=expected,actual_trusted=trusted,bodies_equal=True))
  run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-component-subprograms,verify',d/'after.bc','-o',d/'repeat.bc'],env);run(name+'-repeat-bodies',['llvm-diff-18',d/'after.bc',d/'repeat.bc'])
 (a.out/'controls.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(dict(cases=len(cases),paired_checks=len(rows),passed=len(rows))))
if __name__=='__main__':main()
