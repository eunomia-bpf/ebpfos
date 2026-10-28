"""A local record's address bits permit checked scalar observations only."""

import argparse,json,os,subprocess

from pathlib import Path

commands=[]

def run(label,cmd):
 cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve())));commands.append(dict(label=label,argv=cmd,rc=q.returncode,stdout=q.stdout.decode(errors='replace'),stderr=q.stderr.decode(errors='replace')));(a.out/'commands.json').write_text(json.dumps(commands));q.check_returncode();return q.stdout.decode()

cases=[]

records=[]


def main():
    global a, again, arm, attrs, bc, bits, c, cases, count, data, expected, kind, ll, n, name, outs, p, path, plugin, source, tmp, volatile, word
    p=argparse.ArgumentParser()
    for n in ['before','after','image','out']:p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--pointer-reads',action='store_true')
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for bits,kind in [(8,'unsigned char'),(16,'unsigned short'),(32,'unsigned int'),(64,'unsigned long')]:
     for volatile in [False,True]:
      cases.append((f'write{bits}'+('_volatile'if volatile else''),f'struct leaf {{ {"volatile "if volatile else""}{kind} value; }};struct local_packet {{ struct leaf *node; }}; unsigned long worker(struct local_packet *p){{unsigned long v=p->node->value;p->node->value=9;return v;}}',1))
    cases += [('native_parent','struct leaf { unsigned long value; }; struct task_struct { struct leaf *node; }; unsigned long worker(struct task_struct *p){unsigned long v=p->node->value;p->node->value=9;return v;}',0),('atomic','struct leaf { _Atomic unsigned long value; }; struct local_packet {struct leaf *node;}; unsigned long worker(struct local_packet *p){unsigned long v=__c11_atomic_load(&p->node->value,2);__c11_atomic_store(&p->node->value,9,3);return v;}',0),('escape','struct leaf {unsigned long value;};struct local_packet {struct leaf *node;};extern void consume(struct leaf*);unsigned long worker(struct local_packet *p){unsigned long v=p->node->value;consume(p->node);return v;}',1),('pointer_value','struct leaf {struct leaf *next;};struct local_packet {struct leaf *node;};struct leaf *worker(struct local_packet *p){struct leaf *v=p->node->next;p->node->next=0;return v;}',int(a.pointer_reads))]
    cases.append(('barrier','struct leaf {unsigned long value;};struct local_packet {struct leaf *node;};unsigned long worker(struct local_packet *p){unsigned long v=p->node->value;__asm__ volatile(""::"r"(p->node):"memory");return v;}',1))
    cases.append(('native_bounded',cases[8][1],1))
    cases.append(('native_typed',cases[8][1],0))
    cases.append(('const_observation','struct leaf {const unsigned long value;unsigned long other;};struct local_packet {struct leaf *node;};unsigned long worker(struct local_packet *p){unsigned long v=p->node->value;p->node->other=9;return v;}',1))
    for name,source,expected in cases:
     c=a.out/(name+'.c');bc=a.out/(name+'.bc');c.write_text(source);run(name+'-source',['clang-18','-target','bpf','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',c,'-o',bc]);outs={}
     if name in ['native_bounded','native_typed']:
      ll=run(name+'-source-ir',['llvm-dis-18',bc,'-o','-']);attrs='\"ebpfos.required.memory.extent\"=\"8\"'
      if name=='native_typed':attrs+=' \"ebpfos.typed.object\"=\"yes\"'
      ll=ll.replace('readonly %p','readonly '+attrs+' %p');assert attrs in ll
      tmp=a.out/(name+'-contract.ll');tmp.write_text(ll);run(name+'-contract',['llvm-as-18',tmp,'-o',bc])
     for arm,plugin in [('before',a.before),('after',a.after)]:
      path=a.out/(name+'-'+arm+'.ll');data=run(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-read-chains,verify',bc,'-S','-o',path]);outs[arm]=path.read_text();count=json.loads(data)['read_chain_loads']
      if arm=='before':assert count==0,(name,count)
      else:assert count==expected,(name,count)
      # All actual stores/calls outside the reader keep their source operation.
     for word in ['store volatile','store atomic','store i','call void @consume']:
      assert outs['before'].count(word)==outs['after'].count(word),(name,word)
     if expected:
      assert '"ebpfos.checked.read"'in outs['after']
      again=a.out/(name+'-repeat.ll');assert json.loads(run(name+'-repeat',['opt-18','-load-pass-plugin='+str(a.after.resolve()),'-passes=ebpfos-btf-read-chains,verify',a.out/(name+'-after.ll'),'-S','-o',again]))['read_chain_loads']==0
      run(name+'-same',['llvm-diff-18',a.out/(name+'-after.ll'),again])
     records.append(dict(case=name,new_scalar_reads=expected,passed=True))
    (a.out/'summary.json').write_text(json.dumps(dict(cases=records,controls=len(records),passed=True)))
    print(json.dumps(dict(controls=len(records),passed=True)))
