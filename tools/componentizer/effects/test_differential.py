#!/usr/bin/env python3
"""Actual C/LLVM controls for change-dependent effects and RT co-running checks."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

BASE='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x,void (*opaque)(void)) {
 opaque();p->value=x&7;return 1;}
'''
CALL='''extern void native_unknown(unsigned);
int entry(unsigned x){native_unknown(x);return 1;}
'''
MEMORY='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x,void (*opaque)(unsigned)) {
 p->value=x&7;opaque(p->value);return 1;}
'''
ATOMIC='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){__atomic_fetch_add(&p->value,1,5);return 1;}
'''
LOOP='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned n){for(unsigned j=0;j<n;j++)__atomic_fetch_add(&p->value,1,5);return 1;}
'''
ASM='''int entry(unsigned x){asm volatile("pause":::"memory");return 1;}
'''
ESCAPE='''struct ops {int(*callback)(unsigned);};
struct ops *shared;
int entry(unsigned x){shared->callback=entry;return 1;}
'''
GLOBAL_CALLBACK='''struct ops {int (*callback)(unsigned);};
int entry(unsigned x);
struct ops published_ops={entry};
int entry(unsigned x){return 1;}
'''
REGISTERED_CALLBACK='''int entry(unsigned x);
extern void register_callback(int (*callback)(unsigned));
void initialize(void){register_callback(entry);}
int entry(unsigned x){return 1;}
'''
DIRECT_CALLER='''int entry(unsigned x){return 1;}
int caller(unsigned x){return entry(x);}
'''
ASM_CALLBACK='''asm(".pushsection .data\\n.globl callback_slot\\ncallback_slot: .quad entry\\n.popsection\\n");
int entry(unsigned x){return 1;}
'''
ASM_ALIAS_CALLBACK=ASM_CALLBACK.replace('callback_slot: .quad entry',
    '.set callback_alias, entry\\ncallback_slot: .quad callback_alias')
ASM_WEAK_CALLBACK=ASM_CALLBACK.replace('callback_slot: .quad entry',
    '.weakref callback_alias, entry\\ncallback_slot: .quad callback_alias')
ASM_UNRELATED=ASM_CALLBACK.replace('.quad entry', '.quad entry_other')+'''int entry_other(unsigned x){return x;}
'''
READ='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){p->value=p->other&7;return 1;}
'''
PHI='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){unsigned y;if(x)y=1;else y=2;p->value=y;return 1;}
'''
CALLEE='''struct state {unsigned value,other;};
__attribute__((noinline)) void helper(struct state *p){p->value=1;}
int entry(struct state *p,unsigned x){helper(p);return 1;}
'''
GLOBAL='''struct state {unsigned value,other;};struct state shared;
int entry(unsigned x){shared.value=x&7;return 1;}
'''
OVERWRITE='''struct state {unsigned value,other;};extern void native_unknown(unsigned);
int entry(struct state *p,unsigned x){p->value=x&7;p->value=9;native_unknown(p->value);return 1;}
'''
PARTIAL=OVERWRITE.replace('p->value=9;','((unsigned char *)&p->value)[0]=9;')
MAY_ALIAS=OVERWRITE.replace('unsigned x)','unsigned x,unsigned *q)').replace('p->value=9;','*q=9;')
CONDITIONAL=OVERWRITE.replace('unsigned x)','unsigned x,unsigned y)').replace('p->value=9;','if(y)p->value=9;')
PUBLISH='''struct state {unsigned value,other;};struct state shared;struct state *published;
int entry(unsigned x){shared.value=x&7;published=&shared;return 1;}
'''
READ_LOCAL='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){char text[4]="abc";p->value=x&7;p->other=__builtin_strlen(text);return 1;}
'''
DIRECT_READ=OVERWRITE.replace('p->value=9;','')
FIELD_COPY=DIRECT_READ.replace('native_unknown(p->value);','p->other=p->value;')
CYCLE='''struct state {unsigned value,other;};
int entry(struct state *p,unsigned x){for(unsigned i=0;i<x;i++){p->value=p->other;p->other=p->value;}return 1;}
'''
PURE_SOURCE='''struct state {unsigned value,other;};
__attribute__((noinline)) unsigned helper(unsigned x){return x+1;}
int entry(struct state *p,unsigned x){p->value=x&7;p->other=helper(x);return 1;}
'''
READONLY_SOURCE='''struct state {unsigned value,other;};
__attribute__((noinline)) unsigned helper(struct state *p){return p->other;}
int entry(struct state *p,unsigned x){helper(p);p->other=p->value;return 1;}
'''
WRITEONLY_SOURCE='''struct state {unsigned value,other;};
__attribute__((noinline)) void helper(struct state *p,unsigned x){p->other=x;}
int entry(struct state *p,unsigned x){p->value=x&7;helper(p,x);p->value=p->other;return 1;}
'''
PUBLISH_SOURCE='''struct state {unsigned value,other;};struct state *published;
__attribute__((noinline)) void helper(struct state *p){published=p;}
int entry(struct state *p,unsigned x){p->value=x&7;helper(p);return 1;}
'''
WRAPPED_PUBLISH=PUBLISH_SOURCE.replace('int entry(', '__attribute__((noinline)) void wrapper(struct state *p){helper(p);}\nint entry(').replace('helper(p);return 1;', 'wrapper(p);return 1;')
WORD_PUBLISH=PUBLISH_SOURCE.replace('struct state *published;', 'unsigned long published;').replace('published=p;', 'published=(unsigned long)p;')
MUTUAL_SOURCE='''struct state {unsigned value,other;};
static unsigned other(struct state *p,unsigned n);
__attribute__((noinline)) static unsigned helper(struct state *p,unsigned n){if(n)return other(p,n-1);return p->value;}
__attribute__((noinline)) static unsigned other(struct state *p,unsigned n){if(n)return helper(p,n-1);return p->value;}
int entry(struct state *p,unsigned x){helper(p,x&3);p->other=p->value;return 1;}
'''
MUTUAL_WRITE=MUTUAL_SOURCE.replace('if(n)return helper(p,n-1);return p->value;','p->value=n;if(n)return helper(p,n-1);return p->value;')
FRAME_SOURCE='''unsigned long shared;
__attribute__((noinline)) static unsigned long helper(void){unsigned long x;asm volatile("mov %%rsp,%0":"=r"(x));return x;}
int entry(unsigned x){volatile char scratch[8];scratch[0]=x;shared=helper();return 1;}
'''

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','checker','host','out']:parser.add_argument('--'+name,type=Path,required=True)
 parser.add_argument('--before-checker',type=Path,help='compare the same captured C IR with the previous engine')
 parser.add_argument('--framework',type=Path,default=Path(__file__).resolve().parents[3],help='captured Python framework and transitive checker headers')
 args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];rows=[];reports={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));p=subprocess.run(argv,input=data,capture_output=True,text=True)
  commands.append(dict(label=label,argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));p.check_returncode();return p.stdout
 def model(name,source,optimized=False):
  work=out/name;work.mkdir(exist_ok=True);(work/'source.c').write_text(source)
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names',*([] if optimized else ['-Xclang','-disable-llvm-passes']),'-emit-llvm','-c',work/'source.c','-o',work/'frontend.bc'])
  run(name+'-promote',['opt-18','-passes=function(sroa,mem2reg,simplifycfg),inferattrs',work/'frontend.bc','-o',work/'source.bc'])
  if name.startswith('extern-inline-'):
   definition=run(name+'-linkage',['llvm-dis-18',work/'source.bc','-o','-'])
   assert any(line.startswith('define available_externally ')and'@helper('in line for line in definition.splitlines()),name
  run(name+'-model',[args.reader,'--input',work/'source.bc','--function','entry','--shared-state','--differential','--output',work/'model.json'])
  return json.loads((work/'model.json').read_text())
 cases=[
 ('identical','base',BASE,True),('return-only','base',BASE.replace('return 1;','return 9;'),True),
 ('narrow','base',BASE.replace('x&7','x&3'),True),('wide','base',BASE.replace('x&7','x&15'),False),
 ('other-field','base',BASE.replace('p->value=','p->other='),False),
 ('opaque-added','base',BASE.replace('opaque();','opaque();opaque();'),False),
 ('opaque-removed','base',BASE.replace('opaque();',''),False),
 ('guarded-ordinary','base',BASE.replace('p->value=x&7;','if(x)p->value=x&7;'),True),
 ('memory-original','memory',MEMORY,True),('memory-dependent','memory',MEMORY.replace('x&7','x&3'),False),
 ('call-original','call',CALL,True),('call-return','call',CALL.replace('return 1;','return 9;'),True),
 ('call-guard','call',CALL.replace('native_unknown(x);','if(x)native_unknown(x);'),True),
 ('call-argument','call',CALL.replace('native_unknown(x);','native_unknown(x+1);'),False),
 ('asm-original','asm',ASM,True),('asm-return','asm',ASM.replace('return 1;','return 9;'),True),
 ('asm-location','asm','\n/* moved */\n'+ASM,True),
 ('asm-changed','asm',ASM.replace('pause','mfence'),False),
 ('atomic-original','atomic',ATOMIC,True),('atomic-value','atomic',ATOMIC.replace('value,1,5','value,2,5'),False),
 ('atomic-added','atomic',ATOMIC.replace('return 1;','__atomic_fetch_add(&p->value,1,5);return 1;'),False),
 ('loop-original','loop',LOOP,True),('loop-bound','loop',LOOP.replace('j<n;','j<=n;'),False),
 ('escaped-original','escaped',ESCAPE,True),('escaped-return','escaped',ESCAPE.replace('return 1;','return 9;'),False),
 ('global-callback-original','global-callback',GLOBAL_CALLBACK,True),
 ('global-callback-return','global-callback',GLOBAL_CALLBACK.replace('return 1;','return 9;'),False),
 ('registered-callback-original','registered-callback',REGISTERED_CALLBACK,True),
 ('registered-callback-return','registered-callback',REGISTERED_CALLBACK.replace('return 1;','return 9;'),False),
 ('direct-caller-original','direct-caller',DIRECT_CALLER,True),
 ('direct-caller-return','direct-caller',DIRECT_CALLER.replace('return 1;','return 9;'),True),
 ('asm-callback-original','asm-callback',ASM_CALLBACK,True),
 ('asm-callback-return','asm-callback',ASM_CALLBACK.replace('return 1;','return 9;'),False),
 ('asm-alias-original','asm-alias',ASM_ALIAS_CALLBACK,True),
 ('asm-alias-return','asm-alias',ASM_ALIAS_CALLBACK.replace('return 1;','return 9;'),False),
 ('asm-weak-original','asm-weak',ASM_WEAK_CALLBACK,True),
 ('asm-weak-return','asm-weak',ASM_WEAK_CALLBACK.replace('return 1;','return 9;'),False),
 ('asm-unrelated-original','asm-unrelated',ASM_UNRELATED,True),
 ('asm-unrelated-return','asm-unrelated',ASM_UNRELATED.replace('return 1;','return 9;'),True),
 ('read-original','read',READ,True),('read-field','read',READ.replace('p->other&7','p->value&7'),False),
 ('read-narrow','read',READ.replace('&7','&3'),False),
 ('phi-original','phi',PHI,True),('phi-condition','phi',PHI.replace('if(x)','if(x==3)'),True),
 ('phi-widening','phi',PHI.replace('else y=2','else y=3'),False),
 ('callee-original','callee',CALLEE,True),('callee-body','callee',CALLEE.replace('p->value=1','p->other=1'),False),
 ('global-original','global',GLOBAL,True),('global-source-type','global',GLOBAL.replace('struct state','struct renamed'),False),
 ('overwrite-original','overwrite',OVERWRITE,True),
 ('overwrite-guard','overwrite',OVERWRITE.replace('p->value=x&7;','if(x)p->value=x&7;'),True),
 ('partial-original','partial',PARTIAL,True),
 ('partial-guard','partial',PARTIAL.replace('p->value=x&7;','if(x)p->value=x&7;'),False),
 ('alias-original','alias',MAY_ALIAS,True),
 ('alias-guard','alias',MAY_ALIAS.replace('p->value=x&7;','if(x)p->value=x&7;'),False),
 ('conditional-original','conditional',CONDITIONAL,True),
 ('conditional-guard','conditional',CONDITIONAL.replace('p->value=x&7;','if(x)p->value=x&7;'),False),
 ('publish-original','publish',PUBLISH,True),('publish-narrow','publish',PUBLISH.replace('x&7','x&3'),False),
 ('local-read-original','local-read',READ_LOCAL,True),
 ('local-read-guard','local-read',READ_LOCAL.replace('p->value=x&7;','if(x)p->value=x&7;'),True),
 ('direct-read-original','direct-read',DIRECT_READ,True),
 ('direct-read-narrow','direct-read',DIRECT_READ.replace('x&7','x&3'),False),
 ('field-copy-original','field-copy',FIELD_COPY,True),
 ('field-copy-narrow','field-copy',FIELD_COPY.replace('x&7','x&3'),False),
 ('cycle-original','cycle',CYCLE,True),
 ('cycle-value','cycle',CYCLE.replace('p->value=p->other;','p->value=p->other&3;'),False),
 ('cycle-bound','cycle',CYCLE.replace('i<x;','i<=x;'),False),
 ('pure-source-original','pure-source',PURE_SOURCE,True),
 ('pure-source-guard','pure-source',PURE_SOURCE.replace('p->value=x&7;','if(x)p->value=x&7;'),True),
 ('readonly-source-original','readonly-source',READONLY_SOURCE,True),
 ('readonly-source-guard','readonly-source',READONLY_SOURCE.replace('helper(p);','if(x)helper(p);'),True),
 ('writeonly-source-original','writeonly-source',WRITEONLY_SOURCE,True),
 ('writeonly-source-independent','writeonly-source',WRITEONLY_SOURCE.replace('p->value=x&7;','if(x)p->value=x&7;'),True),
 ('writeonly-source-guard','writeonly-source',WRITEONLY_SOURCE.replace('helper(p,x);','if(x)helper(p,x);'),False),
 ('source-publish-original','source-publish',PUBLISH_SOURCE,True),
 ('source-publish-narrow','source-publish',PUBLISH_SOURCE.replace('x&7','x&3'),False),
 ('wrapped-publish-original','wrapped-publish',WRAPPED_PUBLISH,True),
 ('wrapped-publish-narrow','wrapped-publish',WRAPPED_PUBLISH.replace('x&7','x&3'),False),
 ('word-publish-original','word-publish',WORD_PUBLISH,True),
 ('word-publish-narrow','word-publish',WORD_PUBLISH.replace('x&7','x&3'),False),
 ('weak-source-original','weak-source',PURE_SOURCE.replace('__attribute__((noinline))','__attribute__((noinline,weak))'),True),
 ('weak-source-guard','weak-source',PURE_SOURCE.replace('__attribute__((noinline))','__attribute__((noinline,weak))').replace('p->value=x&7;','if(x)p->value=x&7;'),False),
 ('extern-inline-original','extern-inline',PURE_SOURCE.replace('__attribute__((noinline)) unsigned helper','inline __attribute__((visibility("hidden"))) unsigned helper'),True),
 ('extern-inline-guard','extern-inline',PURE_SOURCE.replace('__attribute__((noinline)) unsigned helper','inline __attribute__((visibility("hidden"))) unsigned helper').replace('p->value=x&7;','if(x)p->value=x&7;'),False),
 ('mutual-source-original','mutual-source',MUTUAL_SOURCE,True),
 ('mutual-source-guard','mutual-source',MUTUAL_SOURCE.replace('helper(p,x&3);','if(x)helper(p,x&3);'),True),
 ('mutual-write-original','mutual-write',MUTUAL_WRITE,True),
 ('mutual-write-guard','mutual-write',MUTUAL_WRITE.replace('helper(p,x&3);','if(x)helper(p,x&3);'),False),
 ('wrapped-frame-original','wrapped-frame',FRAME_SOURCE,True),
 ('wrapped-frame-size','wrapped-frame',FRAME_SOURCE.replace('scratch[8]','scratch[16]'),False),
 ]
 for name,family,source,allowed in cases:
  after=model(name,source);reports.setdefault(family,after);old=reports[family];payload=dict(old=old,new=after)
  actual=json.loads(run(name+'-checker',[args.checker],json.dumps(payload)))
  before=json.loads(run(name+'-before-checker',[args.before_checker],json.dumps(payload)))if args.before_checker else None
  host=json.loads(run(name+'-host',[args.host],json.dumps(payload)))
  assert actual['allowed']==host['allowed']==allowed,(name,actual,host)
  if name in ('direct-read-narrow','field-copy-narrow'):assert actual['checkable'],(name,actual)
  own=json.loads(run(name+'-self',[args.checker],json.dumps(dict(old=after,new=after))))
  assert own['allowed']and own['checkable'],(name,own)
  rows.append(dict(case=name,allowed=int(allowed),checkable=int(actual['checkable']),reason=actual['reason'],affected_old=actual.get('affected_old_effects',0),affected_new=actual.get('affected_new_effects',0),passed=1,kvm_runs=0,
                   before_allowed=''if before is None else int(before['allowed']),before_checkable=''if before is None else int(before['checkable'])))
  with(out/'controls.csv').open('w')as f:
   writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 asm_read='void *slot __attribute__((section(".data..percpu.test"))); int entry(void){unsigned long p;asm("movq %%gs:%a1,%0":"=r"(p):"i"(&slot));return p&7;}\n'
 for label,source,expected in [('decoded-load',asm_read,True),('volatile-load',asm_read.replace('asm(', 'asm volatile('),False)]:
  before=model(label+'-old',source,True)
  after=model(label+'-new','int entry(void){return 7;}\n'+'void *slot __attribute__((section(".data..percpu.test")));\n',True)
  payload=json.dumps(dict(old=before,new=after));actual=json.loads(run(label+'-checker',[args.checker],payload));host=json.loads(run(label+'-host',[args.host],payload))
  assert actual['allowed']==host['allowed']==expected,(label,actual,host)
  rows.append(dict(case=label,allowed=int(expected),checkable=int(actual['checkable']),reason=actual['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 # Recompilation changes inferred memory/capture/termination guarantees.
 # The effect graph still rejects a new store; caller ABI stays exact.
 optimized='struct state {unsigned value;}; int entry(struct state *p){return p->value;}\n'
 before=model('optimized-read',optimized,True)
 for label,source,expected in [('optimized-pure',optimized.replace('p->value','7'),True),
     ('optimized-write',optimized.replace('return p->value;','p->value=7;return 7;'),False),
     ('optimized-noalias',optimized.replace('state *p','state *restrict p'),False)]:
  after=model(label,source,True);payload=json.dumps(dict(old=before,new=after))
  actual=json.loads(run(label+'-checker',[args.checker],payload));host=json.loads(run(label+'-host',[args.host],payload))
  assert actual['allowed']==host['allowed']==expected,(label,actual,host)
  rows.append(dict(case=label,allowed=int(expected),checkable=int(actual['checkable']),reason=actual['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 # Every actual resident participates; checking only the global original
 # would wrongly allow a widening relative to the narrower resident.
 base=reports['base'];narrow=json.loads((out/'narrow/model.json').read_text())
 result=json.loads(run('co-running-widening',[args.host],json.dumps(dict(old=base,new=base,resident=[narrow]))))
 assert not result['allowed'] and result['compared']==2,result
 rows.append(dict(case='co-running-widening',allowed=0,checkable=1,reason=result['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 result=json.loads(run('co-running-narrowing',[args.host],json.dumps(dict(old=base,new=narrow,resident=[base]))))
 assert result['allowed'] and result['compared']==2,result
 rows.append(dict(case='co-running-narrowing',allowed=1,checkable=1,reason=result['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 extension=dict(format=1,write_ranges=[dict(path='/instructions/3/effect/0',bits=32,minimum='0',maximum='15')])
 for label,case,expected in [('declared-range','wide',True),('range-cannot-change-field','other-field',False)]:
  candidate=json.loads((out/case/'model.json').read_text())
  payload=json.dumps(dict(old=base,new=candidate,extensions=extension))
  result=json.loads(run(label+'-checker',[args.checker],payload));host=json.loads(run(label+'-host',[args.host],payload))
  assert result['allowed']==host['allowed']==expected,(label,result,host)
  if expected:assert result['extension_used'],result
  rows.append(dict(case=label,allowed=int(expected),checkable=int(result['checkable']),reason=result['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 for label,new in [('missing-source',dict(base,ir='')),('missing-function',dict(base,function='missing')),
                   ('mixed-format',dict(format=1,complete=True,comparison='shared-state',function='$entry'))]:
  payload=json.dumps(dict(old=base,new=new))
  result=json.loads(run(label+'-checker',[args.checker],payload));host=json.loads(run(label+'-host',[args.host],payload))
  assert not result['allowed'] and not host['allowed'],(label,result,host)
  rows.append(dict(case=label,allowed=0,checkable=int(result['checkable']),reason=result['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 sys.path.insert(0,str(args.framework.resolve()))
 from runtime.link.compatibility_batch import SourceBatches
 def source(case):return dict(ir=str(out/case/'source.bc'),function='entry')
 for label,olds,new,missing,expected in [('batch-narrow',['identical'],'narrow',False,True),
                                       ('batch-resident',['identical','narrow'],'identical',False,False),
                                       ('batch-missing',['identical'],'narrow',True,False)]:
  batch=SourceBatches(args.reader,out/label)
  plan=dict(format=1,functions=['entry','missing']if missing else ['entry'],members=[dict(function='entry',old=[source(case)for case in olds],new=source(new))])
  receipt=batch.check(plan);assert receipt['allowed']==expected,(label,receipt)
  rows.append(dict(case=label,allowed=int(expected),checkable='',reason=receipt['reason'],affected_old='',affected_new='',passed=1,kvm_runs=0))
 with(out/'controls.csv').open('w')as f:
  writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))
