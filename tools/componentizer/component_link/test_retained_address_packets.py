"""Closed compiled scopes replay prepared address roles through real packets."""

import argparse,json,re,subprocess,resource

from pathlib import Path

commands=[]

def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);(a.out/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(label=label,argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout+q.stderr

source='''typedef unsigned long word;
#define N __attribute__((noinline))
struct output {void *address;word tag;};
struct owned_output {void *address __attribute__((btf_decl_tag("owned")));word tag;};
extern void consume(void *);
word storage;
N void closed(struct output *p,void *q,word x) {p->address=q;p->tag=x;}
N void volatile_closed(struct output *p,void *q,word x) {*(void *volatile *)&p->address=q;p->tag=x;}
N void unused(struct output *p,void *q,word x) {p->tag=x;}
N void live(struct output *p,void *q,word x) {p->address=q;p->tag=*(word *)q;}
N void atomic(struct output *p,void *q,word x) {__atomic_store_n(&p->address,q,__ATOMIC_RELAXED);p->tag=x;}
N void escape(struct output *p,void *q,word x) {consume(q);p->address=q;p->tag=x;}
N void owned_dest(struct owned_output *p,void *q,word x) {p->address=q;p->tag=x;}
N void owned_input(struct output *p,void *q,word x) {p->address=q;p->tag=x;}
N void unprepared(struct output *p,void *q,word x) {p->address=q;p->tag=x;}
N void fixed_source(struct output *p,void *q,word x) {p->address=q;p->tag=x;}
N void open_user(struct output *p,void *q,word x) {p->address=q;p->tag=x;}
N word caller(struct output *p,word x) {p->tag=0;closed(p,&storage,x);return p->tag;}
N word identity(void) {return (word)open_user;}
'''

positive={'closed','volatile_closed','unused'}

negative={'live','atomic','escape','owned_dest','owned_input','unprepared','fixed_source','open_user'}

def link(label,tool,table):
 args=[tool.resolve(),'--compiled-units','--units',table,'--members',a.out/'members','--out',a.out/(label+'.bc'),'--graph',a.out/(label+'.tsv')]
 for n in names:
  if n!='open_user':args+=['--entry',n]
 return run(label,args)

texts={}

def body(n):return re.search(r'^define[^\n]*@'+n+r'\([^\n]*\{\n(.*?)^}',texts['after'],re.M|re.S)[1]


def main():
    global a, arm, count, l, log, n, names, p, proto, scope, summary, tags, text, texts, tool, value
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before','after','plugin','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('source',['clang-18','-O1','-g','-target','bpf','-fno-delete-null-pointer-checks','-fno-discard-value-names','-emit-llvm','-S',a.out/'source.c','-o',a.out/'source.ll'])
    text=(a.out/'source.ll').read_text()
    names=sorted(positive|negative|{'caller','identity'})
    for n in sorted(positive|negative-{'unprepared'}):
     value='unused'if n=='unused'else'i64'
     text,count=re.subn(r'(^define[^\n]*@'+n+r'\(ptr[^\n]*?, ptr)',r'\1 "ebpfos.address.value"="'+value+'"',text,flags=re.M);assert count==1,n
     scope=re.search(r'^define[^\n]*@'+n+r'\([^\n]*!dbg !(\d+)',text,re.M)[1]
     tags='!900003'if n=='owned_input'else'!900000'
     text,count=re.subn(r'(^!\d+ = !DILocalVariable\([^\n]*arg: 2, scope: !'+scope+r',[^\n]*)(\))$',r'\1, annotations: '+tags+r'\2',text,flags=re.M);assert count==1,n
    text,count=re.subn(r'(^define[^\n]*@fixed_source\([^\n]*\)[^\n]*?)(!dbg)',r'\1 "ebpfos.source.callable-registers" \2',text,flags=re.M)
    assert count==1
    text+='\n!900000 = !{!900001}\n!900001 = !{!"btf_decl_tag",!"arg:untrusted"}\n!900002 = !{!"btf_decl_tag",!"owned"}\n!900003 = !{!900001,!900002}\n'
    (a.out/'input.ll').write_text(text)
    run('assemble',['llvm-as-18',a.out/'input.ll','-o',a.out/'input.bc'])
    (a.out/'members').write_text('\n'.join(names)+'\n')
    for n in names:run('extract-'+n,['llvm-extract-18','--func='+n,a.out/'input.bc','-o',a.out/(n+'.bc')])
    (a.out/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str((a.out/(n+'.bc')).resolve())+'\n'for n in names))
    for arm,tool in [('before',a.before),('after',a.after)]:
     log=link(arm,tool,a.out/'units.tsv');texts[arm]=run(arm+'-ir',['llvm-dis-18',a.out/(arm+'.bc'),'-o','-'])
     assert ('RETAINED_ADDRESS_PACKETS 'in log)==(arm=='after')
     run(arm+'-positive-extract',['llvm-extract-18',*[('--func='+n)for n in sorted(positive|{'caller'})],a.out/(arm+'.bc'),'-o',a.out/(arm+'-positive.bc')])
     run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/(arm+'-positive.bc'),'-o',a.out/(arm+'.o')])
    for n in negative:run('unchanged-'+n,['llvm-diff-18',a.out/'before.bc',a.out/'after.bc',n])
    for n in ['closed','volatile_closed']:
     proto=next(l for l in texts['after'].splitlines()if l.startswith('define ')and '@'+n+'('in l)
     assert 'ptr nocapture readonly %scalar_tail'in proto,n
     assert 'scalar.args.missing'in body(n) and 'inttoptr i64'in body(n),n
     assert 'store'in body(n) and '!ebpfos.scalar-tail.addresses'in proto,n
    proto=next(l for l in texts['after'].splitlines()if l.startswith('define ')and '@unused('in l)
    assert re.search(r'i64[^,]*%q',proto) and 'scalar_tail'not in proto,proto
    assert 'scalar.tail'in body('caller') and 'store i64'in body('caller') and 'llvm.lifetime.end'in body('caller')
    run('again',['opt-18','-load-pass-plugin',a.plugin.resolve(),'-passes=ebpfos-retained-address-packets',a.out/'after.bc','-o',a.out/'again.bc'])
    run('idempotent',['llvm-diff-18',a.out/'after.bc',a.out/'again.bc'])
    summary=dict(controls=len(names),closed_numeric_profiles=2,unused_value_erased=1,unsafe_or_open_profiles_unchanged=len(negative),actual_caller_uses_packet=True,packet_lifetime_preserved=True,fixed_callable_registers_preserved=True,idempotent=True,llvm_pointer_facts_added=0)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
