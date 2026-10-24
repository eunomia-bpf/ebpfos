#!/usr/bin/env python3
"""Check source bounds, explicit loop escape and unchanged loop-carried SSA."""
import argparse,json,os,re,subprocess
from pathlib import Path

SOURCE=r'''
extern unsigned long next_word(unsigned long);
extern volatile unsigned long flag;
unsigned long fixed(unsigned long x) { for(unsigned i=0;i<7;i++)x=next_word(x);return x; }
unsigned long ranged(unsigned n,unsigned long x) { if(n>16)return x;for(unsigned i=0;i<n;i++)x=next_word(x);return x; }
unsigned long retry(unsigned long x) { while(flag)x=next_word(x);return x; }
unsigned long walk(unsigned long x) { while(x)x=next_word(x);return x; }
unsigned long nested(unsigned long x) { while(x){for(unsigned i=0;i<3;i++)x=next_word(x);if(flag)break;}return x; }
unsigned long two(unsigned long x) { while(x)x=next_word(x);while(flag)x=next_word(x);return x; }
unsigned long multiple(unsigned long x) { for(;;){x=next_word(x);if(!x)return x;if(x&1)continue;x=next_word(x);} }
unsigned long no_loop(unsigned long x) { return next_word(x); }
'''

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ('plugin','bindings','image','out'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--stock-exceptions',action='store_true',help='image has ORC; expect stock bpf_throw on exhaustion')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve()))
 def run(name,args):
  args=list(map(str,args));r=subprocess.run(args,env=env,capture_output=True,text=True);commands.append(dict(argv=args,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands));(a.out/(name+'.log')).write_text(r.stdout+r.stderr);r.check_returncode();return r
 (a.out/'source.c').write_text(SOURCE)
 run('compile',['clang-18','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run('bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify',a.out/'source.bc','-o',a.out/'bound.bc'])
 run('before',['llvm-dis-18',a.out/'bound.bc','-o',a.out/'before.ll'])
 for name,source in [('after','bound.bc'),('again','after.bc')]:
  run(name,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify',a.out/source,'-o',a.out/(name+'.bc')])
  run(name+'-dis',['llvm-dis-18',a.out/(name+'.bc'),'-o',a.out/(name+'.ll')])
 texts={n:(a.out/(n+'.ll')).read_text()for n in ('before','after','again')}
 def body(text,name):return re.sub(r'!\d+|#\d+', 'ID', text.split('@'+name+'(',1)[1].split('\n}',1)[0])
 checks=[]
 for name in ('fixed','ranged','no_loop'):
  assert body(texts['before'],name)==body(texts['after'],name),name
  checks.append(dict(case='proven-or-acyclic-'+name,passed=True))
 for name in ('retry','walk','nested','two','multiple'):
  b=body(texts['after'],name);assert 'callbr void asm sideeffect' in b and 'loop.exhausted' in b,name
  assert ('call void @bpf_throw' in b if a.stock_exceptions else 'unreachable' in b),name
  assert 'alloca ' not in b and 'bpf_iter_' not in b and '__ebpfos_loop' not in b,name
  checks.append(dict(case='whole-loop-register-SSA-'+name,passed=True))
 assert 'edges=0'not in (a.out/'again.log').read_text()
 assert (a.out/'again.log').read_text().strip().endswith('total=0 source_proved=2')
 assert texts['after'].split('\n',1)[1]==texts['again'].split('\n',1)[1]
 checks.append(dict(case='idempotent',passed=True))
 # O2 can merge the empty continuation into the loop header, or merge the
 # gate with its predecessor. Those existing escapes must not be inserted twice.
 run('optimized',['opt-18','-passes=default<O2>,verify',a.out/'after.bc','-o',a.out/'optimized.bc'])
 run('optimized-dis',['llvm-dis-18',a.out/'optimized.bc','-o',a.out/'optimized.ll'])
 run('optimized-replay',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify','-S',a.out/'optimized.bc','-o',a.out/'optimized-replay.ll'])
 optimized=(a.out/'optimized.ll').read_text();replayed=(a.out/'optimized-replay.ll').read_text()
 assert optimized.count('callbr void asm sideeffect')==replayed.count('callbr void asm sideeffect')
 assert optimized.split('\n',1)[1]==replayed.split('\n',1)[1]
 checks.append(dict(case='optimized-escape-idempotent',passed=True))
 # An unsigned OR upper test bounds its no-wrap source induction. Without
 # that source promise a wrapping counter must still get an explicit escape.
 for mode,flag in [('rank','nuw'),('wrapping','')]:
  ir=f"""declare i64 @next_word(i64)
  define i64 @or_{mode}(i64 %x) {{
  entry:
   br label %loop
  loop:
   %i=phi i64 [0,%entry],[%next,%loop]
   %v=phi i64 [%x,%entry],[%word,%loop]
   %word=call i64 @next_word(i64 %v)
   %next=add {flag} i64 %i,1
   %both=or i64 %word,%next
   %exit=icmp ugt i64 %both,7
   br i1 %exit,label %done,label %loop
  done:
   ret i64 %word
  }}
  """
  (a.out/(mode+'.ll')).write_text(ir)
  run(mode+'-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify',a.out/(mode+'.ll'),'-o',a.out/(mode+'.bc')])
  run(mode,['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify','-S',a.out/(mode+'.bc'),'-o',a.out/(mode+'-after.ll')])
  text=(a.out/(mode+'-after.ll')).read_text()
  assert ('callbr void asm sideeffect' in text)==(mode=='wrapping'),mode
  checks.append(dict(case='source-OR-upper-bound-'+mode,passed=True))
 # A newly inserted terminal edge must respect existing numeric iterators.
 # Ambiguous liveness refuses instrumentation; it never guesses a destroy.
 for mode,live,expected in [('one',1,1),('two',2,2),('released',0,0),('conditional',1,None),('proved',1,0)]:
  setup='%a=alloca [2 x i64],align 8\n %b=getelementptr i64,ptr %a,i64 1\n'
  create='%n=call i32 @bpf_iter_num_new(ptr %a,i32 0,i32 16)\n'
  if mode=='conditional':
   setup+='br i1 %q,label %init,label %start\ninit:\n '+create+' br label %start\nstart:\n'
  else:
   setup+=create
  if live==2:setup+='%m=call i32 @bpf_iter_num_new(ptr %b,i32 0,i32 16)\n'
  if mode=='released':setup+='call void @bpf_iter_num_destroy(ptr %a)\n'
  cleanup='call void @bpf_iter_num_destroy(ptr %a)\n' if live else ''
  if live==2:cleanup='call void @bpf_iter_num_destroy(ptr %b)\n'+cleanup
  entry='start' if mode=='conditional' else 'entry'
  condition='icmp ult i64 %next,7' if mode=='proved' else 'icmp ne i64 %word,0'
  ir=f"""declare i32 @bpf_iter_num_new(ptr,i32,i32) section ".ksyms"
  declare void @bpf_iter_num_destroy(ptr) section ".ksyms"
  declare i64 @next_word(i64)
  define i64 @iterator_{mode}(i1 %q,i64 %x) {{
  entry:
   {setup}
   br label %loop
  loop:
   %i=phi i64 [0,%{entry}],[%next,%loop]
   %v=phi i64 [%x,%{entry}],[%word,%loop]
   %word=call i64 @next_word(i64 %v)
   %next=add nuw i64 %i,1
   %again={condition}
   br i1 %again,label %loop,label %done
  done:
   {cleanup}
   ret i64 %word
  }}
  """
  source=a.out/('iterator-'+mode+'.ll');source.write_text(ir)
  bound=a.out/('iterator-'+mode+'.bc');after=a.out/('iterator-'+mode+'-after.ll')
  run(mode+'-iterator-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify',source,'-o',bound])
  run(mode+'-iterator-check',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify','-S',bound,'-o',after])
  text=after.read_text()
  if mode in ('conditional','proved'):
   assert 'callbr void asm sideeffect' not in text,mode
  else:
   failed=text.split('loop.exhausted:',1)[1].split('\n}',1)[0]
   assert failed.count('call void @bpf_iter_num_destroy')==expected,mode
  checks.append(dict(case='iterator-failure-cleanup-'+mode,passed=True))
 if a.stock_exceptions:
  run('stock-without-koperation-bindings',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify','-S',a.out/'source.bc','-o',a.out/'stock-without-bindings.ll'])
  assert 'call void @bpf_throw' in body((a.out/'stock-without-bindings.ll').read_text(),'retry')
  checks.append(dict(case='stock-exit-needs-no-koperation-binding-table',passed=True))
  # Stock exceptions cannot unwind across helper callback frames. An actual
  # address use keeps the terminal refusal for that callback and its callees.
  source=a.out/'callback.c';source.write_text(SOURCE+'\nunsigned long (*callback)(unsigned long)=retry;\n')
  run('callback-source',['clang-18','-O1','-g','-fno-unroll-loops','-emit-llvm','-c',source,'-o',a.out/'callback.bc'])
  run('callback-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify',a.out/'callback.bc','-o',a.out/'callback-bound.bc'])
  run('callback-check',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,verify','-S',a.out/'callback-bound.bc','-o',a.out/'callback-after.ll'])
  callback=body((a.out/'callback-after.ll').read_text(),'retry')
  assert 'bpf_throw'not in callback and '.ebpfos.exceptions'in callback
  checks.append(dict(case='callback-retains-terminal-refusal',passed=True))
  source=a.out/'failure-callers.ll'
  source.write_text('''declare i64 @next_word(i64) memory(none) nounwind willreturn
define i64 @target(i64 %input) noinline memory(none) nounwind willreturn {
entry: br label %loop
loop:
 %value=phi i64 [%input,%entry],[%next,%loop]
 %next=call i64 @next_word(i64 %value)
 %again=icmp ne i64 %next,0
 br i1 %again,label %loop,label %done
done: ret i64 %next
}
define i64 @caller(i64 %input) memory(none) nounwind willreturn {
 %ignored=call i64 @target(i64 %input) memory(none) nounwind willreturn
 ret i64 0
}
!ebpfos.checked.functions=!{!0}
!0=!{!"target"}
''')
  run('failure-callers-bind',['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-passes=ebpfos-koperation-bindings,verify',source,'-o',a.out/'failure-callers.bc'])
  run('failure-callers-check',['opt-18','-load-pass-plugin='+str(a.plugin.resolve()),'-passes=ebpfos-checked-loop-backedges,default<O2>,verify','-S',a.out/'failure-callers.bc','-o',a.out/'failure-callers-after.ll'])
  text=(a.out/'failure-callers-after.ll').read_text()
  assert 'call i64 @target' in body(text,'caller')
  assert 'call void @bpf_throw' in body(text,'target')
  checks.append(dict(case='exceptional-call-survives-unused-result-optimization',passed=True))
 (a.out/'checks.json').write_text(json.dumps(checks));print(json.dumps(dict(checks=len(checks),passed=len(checks))))
if __name__=='__main__':main()
