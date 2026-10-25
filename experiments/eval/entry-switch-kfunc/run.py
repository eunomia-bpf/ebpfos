"""Matched cold kfunc/application measurements through the shared controller."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,hashlib,json,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import build
from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
sys.path.insert(0,str(HERE.parent/'entry-switch-trace'));from run import run as run_boot

def main():
 state_path=ROOT/'.build/wk-whole-kernel/entry-switch-kfunc-current.json'
 if '--resume'in sys.argv:
  state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build'])
 else:
  stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-entry-switch-kfunc-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
  raw.mkdir();work.mkdir();state=dict(raw=str(raw),build=str(work),out=str(HERE),phase='building;no new execution claim',started_UTC=datetime.now(timezone.utc).isoformat());state_path.write_text(json.dumps(state))
 (HERE/'analysis.md').write_text('# Cold entry-switch kfunc timing\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Pending build and matched real KVM controls. Reuses the actual pushed memory original/cap64 bodies and unchanged real-library workload. Optional cold manager observation only;no new kernel/verifier/compiler policy orbudget. No new links,benefit orpause result yet claimed.\n')
 table(HERE,'progress',[dict(raw=str(raw.relative_to(ROOT)),boots=0,status=state['phase'],new_links=0)])
 source=work/'source'
 attempt=len(list(raw.glob('attempt-*.py.gz')))+1
 (raw/f'attempt-{attempt}.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 # Preserve failed build receipts before the shared builder reuses its labels.
 if (raw/'runtime-build').exists():
  prior=raw/f'runtime-build-attempt-{attempt-1}';(raw/'runtime-build').rename(prior)
 for prefix in ['runtime','experiments/rt-live','tools/componentizer/idioms']:
  for n in subprocess.check_output(['git','ls-files',prefix],cwd=ROOT,text=True).splitlines():
   if Path(n).suffix not in {'.c','.h','.cpp','.py'}:continue
   p=source/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 # Include this verified step's new, not-yet-published headers/readers.
 for n in ['runtime/link/include/function_switch_timing.h','runtime/link/kernel_switch.py','runtime/tests/test_kernel_switch.py']:
  p=source/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 files={}
 with zipfile.ZipFile(ROOT/'results/wk-entry-switch-trace-20261019T020607Z/consumed-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('build/'):
    short=n.removeprefix('build/');p=work/short;p.write_bytes(z.read(n));p.chmod(0o755);files[short]=p
 sdk=ROOT/'kernel';lib=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/tools/bpf/resolve_btfids/libbpf/libbpf.a')
 includes=['-I'+str(sdk/d)for d in ['tools/lib','tools/include','include/uapi']]
 for name in ['field_authority','field_authority_load']:
  args=['clang-18','-O2',*includes,'-c',str(source/'tools/componentizer/idioms'/(name+'.c')),'-o',str(work/(name+'.o'))]
  p=subprocess.run(args,capture_output=True);(raw/(name+'-build.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 built=work/'runtime-build'
 build(work/'catalog-v0.json',sdk,lib,work/'field_authority.o',work/'field_authority_load.o',built,raw/'runtime-build',source=source/'experiments/rt-live',independent=True,measure_function_switch=True)
 files['function-link']=built/'controller';files['manager.o']=built/'function_entries.bpf.o'
 files['function-measure']=build_measurement(work/'measurement',raw/'measurement-build',source/'runtime/link/host')
 # Untimed manager consumes the identical protocol/candidates in priced arms.
 recipe=json.loads(gzip.decompress((raw/'runtime-build/function_entries.log.gz').read_bytes()).split(b'\n',1)[0])['argv'];recipe.remove('-DRT_MEASURE_FUNCTION_SWITCH');recipe[recipe.index('-o')+1]=str(work/'untimed-manager.o')
 p=subprocess.run(recipe,capture_output=True);(raw/'untimed-manager-build.log.gz').write_bytes(gzip.compress(json.dumps(recipe).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 # Compare actual default bytecode with the pre-step source at the same flags.
 old=source/'experiments/rt-live/function_entries.before.c';old.write_bytes(subprocess.check_output(['git','show','HEAD:experiments/rt-live/function_entries.bpf.c'],cwd=ROOT))
 before=recipe.copy();before[before.index('-c')+1]=str(old);before[before.index('-o')+1]=str(work/'before-manager.o');p=subprocess.run(before,capture_output=True);(raw/'before-manager-build.log.gz').write_bytes(gzip.compress(json.dumps(before).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 code=[]
 for tag in ['untimed','before']:
  dest=work/(tag+'.syscall');subprocess.run(['llvm-objcopy-18','--dump-section','syscall='+str(dest),str(work/(tag+'-manager.o'))],check=True);code.append(dest.read_bytes())
 assert code[0]==code[1]
 table(HERE,'controls',[dict(check='default manager syscall bytecode unchanged with cold timer disabled',bytes=len(code[0]),result='byte-identical',KVM_calls=0)])
 plan=json.loads((work/'plan.json').read_text());assert plan['clock']=='CLOCK_MONOTONIC'and not plan.get('evolution')
 (HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for n,p in files.items():z.write(p,'build/'+n)
  z.write(work/'untimed-manager.o','build/untimed-manager.o')
  for p in source.rglob('*'):
   if p.is_file():z.write(p,'source/'+str(p.relative_to(source)))
  z.write(__file__,'source/'+str(Path(__file__).relative_to(ROOT)))
 table(HERE,'inputs',[dict(name=n,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())for n,p in files.items()])
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,counted,timed in [('native-before',False,False),('timed-0',False,True),('counted',True,False),('priced',False,False),('timed-1',False,True),('native-after',False,False)]:
  actual=dict(files);actual['manager.o']=files['manager.o']if timed else work/'untimed-manager.o'
  run_boot(state,actual,plan,image,label,False,counted)
  table(HERE,'progress',[dict(raw=str(raw.relative_to(ROOT)),boots=len(list((raw/'kvm').glob('*-command.json.gz'))),status=label+' complete;readback pending',new_links=0)])
 state['phase']='six matched KVM boots finished;readback pending';state_path.write_text(json.dumps(state));print(json.dumps(state),flush=True)

if __name__=='__main__':main()
