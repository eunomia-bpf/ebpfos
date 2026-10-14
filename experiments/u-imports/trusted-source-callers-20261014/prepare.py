from pathlib import Path
import gzip,json,subprocess,hashlib,os
ROOT=Path('/workspaces/repository');OLD=ROOT/'.build/u-native-trust-contracts-20261014';B=ROOT/'.build/u-trusted-source-callers-20261014';R=ROOT/'results/u-trusted-source-callers-20261014';IMAGE=ROOT/'.build/p-busybox-open-20261014/image';S=Path(__file__).resolve().parent
B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
identity=json.load(gzip.open(ROOT/'results/wk-busybox-open-scope-20261014/identity.json.gz','rt'))
env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode(errors='replace')
run('extract',['llvm-extract-18','--func=ptrace_may_access','--recursive',OLD/'3120/refine.bc','-o',B/'source.bc'])
for control,flags in [('task',[]),('null',['-DINVALID_TASK=0']),('scalar',['-DINVALID_TASK=7'])]:
 run(control+'-cc',['clang-18','-target','bpf','-O1','-g','-fshort-wchar',*flags,'-emit-llvm','-c',S/'task_entry.c','-o',B/(control+'-entry.bc')])
 run(control+'-link',['llvm-link-18',B/'source.bc',B/(control+'-entry.bc'),'-o',B/(control+'-linked.bc')])
 for arm in ['before','after']:
  current=B/(control+'-linked.bc')
  for stage,plugins,passes in identity['lowering_stages'][5:]:
   out=B/(control+'-'+arm+'-'+stage+'.bc');run(control+'-'+arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str(OLD/(arm+'.so') if p=='types' else OLD/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out]);current=out
  run(control+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/(control+'-'+arm+'.o')])
  run(control+'-'+arm+'-authority',[ROOT/'.build/wk-busybox-open-scope-20261014/field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',B/(control+'-'+arm+'.scalar'),'--load-table',B/(control+'-'+arm+'.fields'),'--report',B/(control+'-'+arm+'.sites')])
(R/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(compiler=identity['compiler'],before=hashlib.sha256((OLD/'before.so').read_bytes()).hexdigest(),after=hashlib.sha256((OLD/'after.so').read_bytes()).hexdigest(),source=hashlib.sha256((OLD/'3120/refine.bc').read_bytes()).hexdigest(),image=hashlib.file_digest(open(IMAGE/'arch/x86/boot/bzImage','rb'),'sha256').hexdigest(),btf=hashlib.file_digest(open(IMAGE/'vmlinux','rb'),'sha256').hexdigest(),caller='stock helper 158, same-task PTRACE_MODE_READ_FSCREDS',root='ptrace_may_access',cohort_size=29)).encode()))
print('prepared six paired diagnostic objects',flush=True)
