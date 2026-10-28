"""Incoming address observations retain code and reject pointer authority."""

import argparse,json,os,re,subprocess

from pathlib import Path

commands=[]

def run(label,argv,env=None):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=argv,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr[-4000:]);return q.stdout+q.stderr

source='''typedef unsigned long word;
struct node {struct node *next;word value;};
struct owned {struct node *next __attribute__((btf_decl_tag("owned")));word value;};
struct tagged {struct node __attribute__((btf_type_tag("rcu"))) *next;word value;};
struct fixed {struct node *const next;word value;};
#define N __attribute__((noinline))
extern void observe(struct node *);
N void plain(struct node *dst,struct node *src){dst->next=src;}
N void inferred(struct node *dst,struct node *src){dst->next=src;}
N void derived(struct node *dst,struct node *src){dst->next=src+1;}
N void volatile_copy(struct node *dst,struct node *src){*(struct node *volatile *)&dst->next=src;}
N void clear_copy(struct node *dst,struct node *src){__builtin_memset(dst,0,sizeof(*dst));dst->next=src;}
N void explicit_dst(struct node *dst,struct node *src){dst->next=src;}
N void explicit_src(struct node *dst,struct node *src){dst->next=src;}
N void extended_src(struct node *dst,struct node *src){dst->next=src;}
N void partial_src(struct node *dst,struct node *src){dst->next=src;}
N void source_deref(struct node *dst,struct node *src){dst->next=src;dst->value=src->value;}
N void source_escape(struct node *dst,struct node *src){dst->next=src;observe(src);}
N void source_write(struct node *dst,struct node *src){dst->next=src;src->value=1;}
N void atomic_copy(struct node *dst,struct node *src){__atomic_store_n(&dst->next,src,__ATOMIC_RELAXED);}
N void partial_copy(struct node *dst,struct node *src){*(unsigned *)&dst->next=(word)src;}
N void owned_copy(struct owned *dst,struct node *src){dst->next=src;}
N void tagged_copy(struct tagged *dst,struct node *src){dst->next=src;}
N void const_copy(struct fixed *dst,struct node *src){*(struct node **)&dst->next=src;}
N void conditional(struct node *dst,struct node *src,word x){if(x)dst->next=src;}
N void optional(struct node *dst,struct node *src){if(dst)dst->next=src;}
N void fabricated(struct node *dst,word src){dst->next=(void *)src;}
'''

selected={'plain','inferred','derived','volatile_copy','clear_copy'}


def main():
    global a, arg, arm, count, env, got, index, line, marker, n, name, names, normal, output, p, pattern, plugin, positive, scope, shared, summary, tag, text, transport
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before','after','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--shared-plugin',type=Path)
    p.add_argument('--address-plugin',type=Path,required=True)
    p.add_argument('--shared-types',type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('compile',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-emit-llvm','-S',a.out/'source.c','-o',a.out/'plain.ll'])
    text=(a.out/'plain.ll').read_text()
    names=re.findall(r'^define[^\n]*@(\w+)\(',text,re.M)
    assert len(names)==20
    for name in names:
     scope=re.search(r'^define[^\n]*@'+name+r'\([^\n]*!dbg !(\d+)',text,re.M)[1]
     for index,arg in [(1,'dst'),(2,'src')]:
      if name=='plain' or (name=='fabricated'and index==2):continue
      marker=not(name=='explicit_dst'and index==1 or name=='explicit_src'and index==2)
      if marker:
       pattern=r'(^define[^\n]*@'+name+r'\([^\n]*?)(ptr)([^,\n]*%'+arg+r'\b)'
       text,count=re.subn(pattern,lambda m:m[1]+m[2]+' "ebpfos.typed.object"'+m[3],text,flags=re.M);assert count==1,(name,index)
      tag='!900004'if index==2 and name=='extended_src'else'!900005'if index==2 and name=='partial_src'else'!900000'
      text,count=re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: '+str(index)+r', scope: !'+scope+r',[^\n]*)(\))$',r'\1, annotations: '+tag+r'\2',text,flags=re.M);assert count==1,(name,index)
    text+='\n!900000 = !{!900001,!900002}\n!900001 = !{!"btf_decl_tag",!"arg:trusted"}\n!900002 = !{!"btf_decl_tag",!"arg:nullable"}\n!900003 = !{!"btf_decl_tag",!"arg:readonly"}\n!900004 = !{!900001,!900002,!900003}\n!900005 = !{!900001}\n'
    (a.out/'input.ll').write_text(text)
    for arm,plugin in [('before',a.before),('after',a.after)]:
     output=run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'input.ll','-o',a.out/(arm+'.bc')]);got=set(re.findall(r'^scalar_object_writer (\w+) argument=0 extent=16 required=1$',output,re.M));assert got==(selected if arm=='after'else set()),(arm,got)
    run('unchanged',['llvm-diff-18',a.out/'before.bc',a.out/'after.bc'])
    output=run('idempotent',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'after.bc','-o',a.out/'again.bc'])
    assert 'scalar_object_writer 'not in output
    run('same-again',['llvm-diff-18',a.out/'after.bc',a.out/'again.bc'])
    positive=sorted(selected)
    run('extract-positive',['llvm-extract-18',a.out/'plain.ll',*['--func='+n for n in positive],'-o',a.out/'positive.bc'])
    run('btf',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'positive.bc','-o',a.out/'native.o'])
    env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
    run('normal',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-object-types,verify',a.out/'positive.bc','-o',a.out/'normal.bc'],env)
    normal=run('normal-ir',['llvm-dis-18',a.out/'normal.bc','-o','-'])
    for n in positive:
     line=re.search(r'^define[^\n]*@'+n+r'\([^\n]*',normal,re.M)[0];assert '"ebpfos.typed.object" %dst'not in line,(n,line)
    run('normal-unchanged',['llvm-diff-18',a.out/'positive.bc',a.out/'normal.bc'])
    if a.shared_plugin:
     output=run('shared',['opt-18','-load-pass-plugin='+str(a.shared_plugin.resolve()),'-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'input.ll','-o',a.out/'shared.bc']);assert set(re.findall(r'^scalar_object_writer (\w+) argument=0 extent=16 required=1$',output,re.M))==selected
     run('shared-same',['llvm-diff-18',a.out/'after.bc',a.out/'shared.bc'])
     run('shared-normal',['opt-18','-load-pass-plugin='+str(a.shared_plugin.resolve()),'-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-arg-packets,ebpfos-btf-object-types,verify',a.out/'positive.bc','-o',a.out/'shared-normal.bc'],env)
     run('packets-only',['opt-18','-load-pass-plugin='+str(a.shared_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'positive.bc','-o',a.out/'packets.bc'])
     run('packets-types',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-object-types,verify',a.out/'packets.bc','-o',a.out/'packets-types.bc'],env)
     run('shared-normal-same',['llvm-diff-18',a.out/'packets-types.bc',a.out/'shared-normal.bc'])
     shared=run('shared-ir',['llvm-dis-18',a.out/'shared-normal.bc','-o','-'])
     for n in positive:
      line=re.search(r'^define[^\n]*@'+n+r'\([^\n]*',shared,re.M)[0];assert '"ebpfos.typed.object"'not in line,(n,line)
    output=run('transport',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-load-pass-plugin='+str(a.address_plugin.resolve()),'-passes=ebpfos-scalar-object-writers,ebpfos-scalar-arg-packets,verify',a.out/'input.ll','-o',a.out/'transport.bc'])
    transport=run('transport-ir',['llvm-dis-18',a.out/'transport.bc','-o','-'])
    for n in names:
     line=re.search(r'^define[^\n]*@'+n+r'\([^\n]*',transport,re.M)[0]
     assert ('%scalar_tail'in line)==(n in selected|{'conditional','optional'}),(n,line)
    run('transport-repeat',['opt-18','-load-pass-plugin='+str(a.address_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'transport.bc','-o',a.out/'transport-again.bc'])
    run('transport-same-again',['llvm-diff-18',a.out/'transport.bc',a.out/'transport-again.bc'])
    if a.shared_types:
     run('shared-transport',['opt-18','-load-pass-plugin='+str(a.shared_types.resolve()),'-load-pass-plugin='+str(a.address_plugin.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.out/'after.bc','-o',a.out/'shared-transport.bc'])
     run('shared-transport-same',['llvm-diff-18',a.out/'transport.bc',a.out/'shared-transport.bc'])
    summary=dict(controls=len(names),selected=len(selected),normal_pipeline_cases=len(positive),transport_cases=len(names),shared_transport_cases=len(names)if a.shared_types else 0,shared_plugin_cases=len(names)+len(positive)if a.shared_plugin else 0,source_instructions_unchanged=True,idempotent=True,llvm_pointer_facts_added=0)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
