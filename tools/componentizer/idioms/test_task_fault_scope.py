"""Task failure exits cannot abandon source effects or change other bodies."""
import argparse,gzip,json,os,re,resource,subprocess,csv
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['scope','loops','image','work','out']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--callback',action='store_true',help='effect-free callback return; supervisor owns object revocation')
 p.add_argument('--file',action='store_true',help='typed live-file argument; revoke before returning')
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.image.resolve()));commands=[];rows=[]
 def run(name,argv,allowed=True):
  argv=list(map(str,argv));q=subprocess.run(argv,env=env,capture_output=True,text=True);commands.append(dict(name=name,argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));assert (q.returncode==0)==allowed,(name,q.stderr);return q.stdout
 def source(name,text):
  c=w/(name+'.c');c.write_text(text);bc=w/(name+'.bc');run(name+'-compile',['clang-18','-O1','-fno-unroll-loops','-g','-emit-llvm','-c',c,'-o',bc]);return bc
 def scope(name,src,root='entry',allowed=True,normal=False):
  target=w/(name+'.bc');pipeline=('ebpfos-check-scope<' if normal else 'ebpfos-file-fault-scope<' if a.file else 'ebpfos-callback-fault-scope<' if a.callback else 'ebpfos-task-fault-scope<')+root+'>,verify'
  run(name,['opt-18','-load-pass-plugin='+str(a.scope.resolve()),'-passes='+pipeline,src,'-o',target],allowed);return target
 def loops(name,src):
  target=w/(name+'.bc');run(name,['opt-18','-load-pass-plugin='+str(a.loops.resolve()),'-passes=ebpfos-checked-loop-backedges,verify',src,'-o',target]);return target
 def ir(path):return run(path.stem+'-ir',['llvm-dis-18',path,'-o','-'])
 def body(text,name):
  match=re.search(r'^define [^\n]*@'+name+r'\(.*?^}',text,re.M|re.S);assert match,name
  return re.sub(r'!\d+|#\d+','ID',match[0])
 def passed(name,allowed=True):rows.append(dict(case=name,allowed=int(allowed),passed=1))
 code='long entry(unsigned long x){for(;;){}}\nlong provider(unsigned long x){for(;;){}}\nlong finite(unsigned long x){for(unsigned i=0;i<7;++i)x=(x<<1)^i;return x;}\n'
 if a.file:code='struct file;\n'+code.replace('entry(unsigned long','entry(struct file *file,unsigned long').replace('finite(unsigned long','finite(struct file *file,unsigned long')
 src=source('pure',code)
 old=ir(src);scoped=scope('task-scope',src);guarded=loops('guarded',scoped);text=ir(guarded);b=body(text,'entry')
 assert ('call i32 @bpf_ebpfos_task_view_revoke' in b)==(not a.callback and not a.file) and 'call void @bpf_throw' not in b and 'ret i64' in b
 if a.file:assert 'call i32 @bpf_ebpfos_file_view_revoke' in b and 'arg:trusted' in text
 if a.callback:assert 'ret i64 -40' in b
 header=next(line for line in text.splitlines() if line.startswith('define ') and '@entry(' in line);attrs=re.search(r'#(\d+)',header)
 if attrs:assert 'noreturn' not in next(line for line in text.splitlines() if line.startswith('attributes #'+attrs[1]+' ='))
 passed('checked-file-revokes-before-return' if a.file else 'checked-callback-returns-error' if a.callback else 'checked-exit-returns-after-revoke')
 assert body(old,'provider')==body(text,'provider');passed('unchanged-provider-body')
 again=loops('again',guarded);assert body(text,'entry')==body(ir(again),'entry');passed('idempotent-backedge-check')
 finite=loops('finite-checked',scope('finite-scope',src,'finite'));assert body(old,'finite')==body(ir(finite),'finite');assert '@bpf_ebpfos_task_view_revoke' not in ir(finite);passed('source-bound-needs-no-failure-operation')
 default=loops('default',scope('default-scope',src,normal=True));assert 'call void @bpf_throw' in body(ir(default),'entry');assert '@bpf_ebpfos_task_view_revoke' not in ir(default);passed('default-exception-path-unchanged')
 reset=loops('reset',scope('reset-scope',scoped,normal=True));assert 'call void @bpf_throw' in body(ir(reset),'entry');assert '@bpf_ebpfos_task_view_revoke' not in ir(reset);passed('normal-scope-clears-task-fault-mode')
 for name,code in [
  ('read','long entry(volatile long *p){return *p;}'),
  ('write','long entry(volatile long *p){*p=1;for(;;){}}'),
  ('atomic','long entry(long *p){__atomic_store_n(p,1,5);for(;;){}}'),
  ('call','extern void lock(void);long entry(void){lock();for(;;){}}'),
  ('void','void entry(void){for(;;){}}'),
  ('pointer-result','long *entry(void){for(;;){}}')]:
  scope(name+'-scope',source(name,code),allowed=False);passed(name,False)
 for name,root in [('empty-name',''),('missing-name','absent')]:scope(name,src,root,allowed=False);passed(name,False)
 wrong=w/'wrong-prototype.ll';wrong.write_text(old+ ('\ndeclare i64 @bpf_ebpfos_file_view_revoke(ptr)\n' if a.file else '\ndeclare i64 @bpf_ebpfos_task_view_revoke()\n'));wrong_scope=scope('wrong-prototype-scope',wrong)
 run('wrong-prototype',['opt-18','-load-pass-plugin='+str(a.loops.resolve()),'-passes=ebpfos-checked-loop-backedges,verify',wrong_scope,'-o',w/'wrong.bc'],a.callback);passed('callback-needs-no-task-revoke' if a.callback else 'actual-revoke-prototype-required',a.callback)
 opposite='ebpfos-task-fault-scope<entry>' if a.callback else 'ebpfos-callback-fault-scope<entry>'
 switched=w/'switched.bc';run('switch-domain',['opt-18','-load-pass-plugin='+str(a.scope.resolve()),'-passes='+opposite+',verify',scoped,'-o',switched])
 switched_text=ir(loops('switch-checked',switched));assert ('call i32 @bpf_ebpfos_task_view_revoke' in body(switched_text,'entry'))==a.callback;passed('fault-domain-switch-clears-previous-mode')
 if a.file:assert '@bpf_ebpfos_file_view_revoke' not in switched_text
 for path in w.iterdir():
  if path.suffix in ['.bc','.c','.ll']:(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
 with (out/'results.csv').open('w') as stream:
  table=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');table.writeheader();table.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))

if __name__=='__main__':main()
