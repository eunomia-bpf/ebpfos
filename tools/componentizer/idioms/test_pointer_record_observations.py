"""Pointer observations return bits; writes, native consumers and tags retain obligations."""

import argparse,json,os,subprocess,re

from pathlib import Path

commands=[]

def run(label,cmd):
 q=subprocess.run(list(map(str,cmd)),capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve())));commands.append(dict(label=label,argv=list(map(str,cmd)),rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()

cases=[]

records=[]


def main():
    global a, again, arm, bc, c, cases, code, consumer, count, data, expected, ll, n, name, new, old, outs, p, path, plugin, qualifier, source, tag, word
    p=argparse.ArgumentParser()
    for n in ['before','after','image','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for qualifier in ['', 'volatile ']:
     for consumer in ['return','store','native']:
      code={'return':'return value;','store':'p->node->next=0;return value;','native':'consume(value);return value;'}[consumer]
      cases.append((qualifier.strip()+'_'+consumer,'struct leaf {struct leaf *'+qualifier+'next;unsigned long other;};struct packet {struct leaf *node;};extern void consume(struct leaf *);struct leaf *worker(struct packet *p){struct leaf *value=p->node->next;p->node->other=9;'+code+'}',0,1))
    for tag in ['user','rcu','percpu','owner','kptr']:
     cases.append((tag,'struct leaf {struct leaf __attribute__((btf_type_tag("'+tag+'"))) *next;};struct packet {struct leaf *node;};struct leaf *worker(struct packet *p){struct leaf *value=p->node->next;p->node->next=0;return value;}',0,0))
    cases += [('atomic','struct leaf {_Atomic(struct leaf *) next;};struct packet {struct leaf *node;};struct leaf *worker(struct packet *p){struct leaf *v=__c11_atomic_load(&p->node->next,2);__c11_atomic_store(&p->node->next,0,3);return v;}',0,0),('native_parent','struct leaf {struct leaf *next;};struct task_struct {struct leaf *node;};struct leaf *worker(struct task_struct *p){struct leaf *v=p->node->next;p->node->next=0;return v;}',0,0),('typed_parent','struct leaf {struct leaf *next;};struct packet {struct leaf *node;};struct leaf *worker(struct packet *p){struct leaf *v=p->node->next;p->node->next=0;return v;}',0,0)]
    for name,source,old,new in cases:
     c=a.out/(name+'.c');bc=a.out/(name+'.bc');c.write_text(source);run(name+'-source',['clang-18','-target','bpf','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',c,'-o',bc])
     if name=='typed_parent':
      ll=run(name+'-dis',['llvm-dis-18',bc,'-o','-']);ll=ll.replace('readonly %p','readonly "ebpfos.typed.object"="yes" %p');assert '"ebpfos.typed.object"="yes"'in ll
      path=a.out/(name+'-contract.ll');path.write_text(ll);run(name+'-contract',['llvm-as-18',path,'-o',bc])
     outs={}
     for arm,plugin,expected in [('before',a.before,old),('after',a.after,new)]:
      path=a.out/(name+'-'+arm+'.ll');data=run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',bc,'-S','-o',path]);count=json.loads(data)['read_chain_loads'];assert count==expected,(name,arm,count,expected);outs[arm]=path.read_text()
     for word in ['store ptr','store volatile ptr','store atomic ptr','call void @consume']:
      assert outs['before'].count(word)==outs['after'].count(word),(name,word)
     if new:
      assert re.search(r'inttoptr i64 %[^ ]+ to ptr',outs['after'])
      assert 'arg:untrusted'in outs['after']and'arg:nonnull'not in outs['after']
      again=a.out/(name+'-repeat.ll');assert json.loads(run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/(name+'-after.ll'),'-S','-o',again]))['read_chain_loads']==0
      run(name+'-same',['llvm-diff-18',a.out/(name+'-after.ll'),again])
     records.append(dict(case=name,before_reads=old,after_reads=new,passed=True))
    (a.out/'summary.json').write_text(json.dumps(dict(cases=records,controls=len(records),passed=True)))
    print(json.dumps(dict(controls=len(records),passed=True)))
