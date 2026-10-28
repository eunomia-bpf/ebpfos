"""Recover complete copy layouts and inferred reader roles without changing code."""

import argparse,json,os,re,subprocess

from pathlib import Path

commands=[]

def run(label,argv,env=None):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True,env=env);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=argv,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));assert not q.returncode,(label,q.stderr);return q.stdout+q.stderr

source='''typedef unsigned long word;
struct node {struct node *next;word value;};
struct other {struct node *next;word value;};
struct owned {struct node *next __attribute__((btf_decl_tag("owned")));word value;};
extern void observe(const struct node *);
#define N __attribute__((noinline))
N word required_copy(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word nullable_copy(struct node *dst,const struct node *src,word x) {if(src)__builtin_memcpy(dst,src,sizeof(*dst));else __builtin_memset(dst,0,sizeof(*dst));return x;}
N word inferred_untrusted(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word explicit_trusted(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word explicit_untrusted(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word extended_profile(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word partial_profile(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word partial_copy(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,4);return x;}
N word different_record(struct node *dst,const struct other *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word tagged_record(struct owned *dst,const struct owned *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word qualified_source(struct node *dst,const struct node __attribute__((btf_type_tag("rcu"))) *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return x;}
N word const_destination(const struct node *dst,const struct node *src,word x) {__builtin_memcpy((void *)dst,src,sizeof(*dst));return x;}
N word dynamic_copy(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,x);return x;}
N word empty_copy(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,0);return x;}
N word escaping_source(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));observe(src);return x;}
N word dereference_source(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));return src->next->value+x;}
N word stale_reader_extent(struct node *dst,const struct node *src,word x) {__builtin_memcpy(dst,src,sizeof(*dst));observe(src);return x;}
'''

readers={'required_copy','nullable_copy','inferred_untrusted'}

writers={'required_copy','nullable_copy','inferred_untrusted','explicit_untrusted','escaping_source','dereference_source','stale_reader_extent'}


def main():
    global a, arg, arm, attr, count, env, got_readers, got_writers, index, inferred, line, n, name, names, normal, output, p, pattern, plugin, scope, scopes, shared, summary, tag, text
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--shared-plugin',type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('compile',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-emit-llvm','-S',a.out/'source.c','-o',a.out/'plain.ll'])
    run('plain-positive',['llvm-extract-18',a.out/'plain.ll',*['--func='+n for n in sorted(readers)],'-o',a.out/'plain-positive.bc'])
    run('native-btf',['llc-18','-mtriple=bpf','-filetype=obj',a.out/'plain-positive.bc','-o',a.out/'native.o'])
    text=(a.out/'plain.ll').read_text()
    names=re.findall(r'^define[^\n]*@(\w+)\(',text,re.M)
    assert len(names)==17
    scopes={n:re.search(r'^define[^\n]*@'+n+r'\([^\n]*!dbg !(\d+)',text,re.M)[1]for n in names}
    for name,scope in scopes.items():
     for index in [1,2]:
      tag='!900000'
      inferred=index==1 or name not in ['explicit_trusted','explicit_untrusted']
      if index==2:
       if name in ['inferred_untrusted','explicit_untrusted']:tag='!900003'
       elif name=='extended_profile':tag='!900004'
       elif name=='partial_profile':tag='!900005'
      if inferred:
       # Parameter names bind these fixture roles to their actual physical slots.
       arg='dst'if index==1 else'src'
       pattern=r'(^define[^\n]*@'+name+r'\([^\n]*?)(ptr)([^,\n]*%'+arg+r'\b)'
       attr=' "ebpfos.typed.object"'+(' "ebpfos.inferred.read.object"'if index==2 and name=='inferred_untrusted'else'')+(' "ebpfos.record.representation.reader.extent"="16"'if index==2 and name=='stale_reader_extent'else'')
       text,count=re.subn(pattern,lambda m:m[1]+m[2]+attr+m[3],text,flags=re.M);assert count==1,(name,index)
      text,count=re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: '+str(index)+r', scope: !'+scope+r',[^\n]*)(\))$',r'\1, annotations: '+tag+r'\2',text,flags=re.M);assert count==1,(name,index)
    text+='\n!900000 = !{!900001,!900002}\n!900001 = !{!"btf_decl_tag",!"arg:trusted"}\n!900002 = !{!"btf_decl_tag",!"arg:nullable"}\n!900003 = !{!900006}\n!900006 = !{!"btf_decl_tag",!"arg:untrusted"}\n!900004 = !{!900001,!900002,!900007}\n!900007 = !{!"btf_decl_tag",!"arg:readonly"}\n!900005 = !{!900001}\n'
    (a.out/'input.ll').write_text(text)
    for arm,plugin in [('before',a.before),('after',a.after)]:
     output=run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'input.ll','-o',a.out/(arm+'.bc')])
     got_readers=set(re.findall(r'^record_representation_reader (\w+) argument=1 required=[01]$',output,re.M));got_writers=set(re.findall(r'^scalar_object_writer (\w+) argument=0 extent=16 required=1$',output,re.M));assert got_readers==(readers if arm=='after'else set()),(arm,got_readers);assert got_writers==(writers if arm=='after'else set()),(arm,got_writers)
    run('unchanged',['llvm-diff-18',a.out/'before.bc',a.out/'after.bc'])
    output=run('idempotent',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'after.bc','-o',a.out/'again.bc'])
    assert 'record_representation_reader 'not in output and 'scalar_object_writer 'not in output
    run('same-again',['llvm-diff-18',a.out/'after.bc',a.out/'again.bc'])
    env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'native.o').resolve())}
    run('normal',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-object-types,verify',a.out/'plain-positive.bc','-o',a.out/'normal.bc'],env)
    normal=run('normal-ir',['llvm-dis-18',a.out/'normal.bc','-o','-'])
    for name in readers:
     line=re.search(r'^define[^\n]*@'+name+r'\([^\n]*',normal,re.M)[0];assert 'ebpfos.typed.object'not in line,(name,line)
    run('normal-unchanged',['llvm-diff-18',a.out/'plain-positive.bc',a.out/'normal.bc'])
    run('normal-repeat',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-object-types,verify',a.out/'normal.bc','-o',a.out/'normal-again.bc'],env)
    run('normal-same-again',['llvm-diff-18',a.out/'normal.bc',a.out/'normal-again.bc'])
    if a.shared_plugin:
     output=run('shared-plugin',['opt-18','-load-pass-plugin='+str(a.shared_plugin.resolve()),'-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-object-writers,verify',a.out/'input.ll','-o',a.out/'shared.bc'])
     assert set(re.findall(r'^record_representation_reader (\w+) argument=1 required=[01]$',output,re.M))==readers
     assert set(re.findall(r'^scalar_object_writer (\w+) argument=0 extent=16 required=1$',output,re.M))==writers
     run('shared-unchanged',['llvm-diff-18',a.out/'after.bc',a.out/'shared.bc'])
     run('shared-normal',['opt-18','-load-pass-plugin='+str(a.shared_plugin.resolve()),'-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-scalar-arg-packets,ebpfos-btf-object-types,verify',a.out/'plain-positive.bc','-o',a.out/'shared-normal.bc'],env)
     shared=run('shared-normal-ir',['llvm-dis-18',a.out/'shared-normal.bc','-o','-'])
     for name in readers:
      line=re.search(r'^define[^\n]*@'+name+r'\([^\n]*',shared,re.M)[0];assert 'ebpfos.typed.object'not in line,(name,line)
     run('shared-normal-unchanged',['llvm-diff-18',a.out/'plain-positive.bc',a.out/'shared-normal.bc'])
    summary=dict(controls=len(names),inferred_readers_recovered=len(readers),bounded_writers_recovered=len(writers),source_bodies_unchanged=len(names),normal_pipeline_cases=len(readers),idempotent=True,shared_plugin_cases=(len(names)+len(readers))if a.shared_plugin else 0,llvm_pointer_facts_added=0)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
