"""Compare catalog re-offers with selection of the same owned verified versions."""
from pathlib import Path
from datetime import datetime,timezone
import gzip,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from entry_build import build
from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
from runtime.link.pipeline import guest
sys.path.insert(0,str(HERE.parent/'entry-switch-trace'));from run import run as run_boot

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-global-resident-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
 raw.mkdir();work.mkdir();state=dict(raw=str(raw),build=str(work),out=str(HERE),phase='building;no execution claim',started_UTC=datetime.now(timezone.utc).isoformat())
 state_path=ROOT/'.build/wk-whole-kernel/global-resident-current.json';state_path.write_text(json.dumps(state))
 (HERE/'analysis.md').write_text('# Retained global function versions\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Shared global selection of already verified/owned versions is under test. Pending real KVM controls and matched application measurements; no new benefit,admission orlink claim. No kernel/verifier orbudget change.\n')
 table(HERE,'progress',[dict(raw=str(raw.relative_to(ROOT)),boots=0,status=state['phase'],new_links=0)])
 source=work/'source'
 for prefix in ['runtime','experiments/rt-live','tools/componentizer/idioms']:
  for name in subprocess.check_output(['git','ls-files',prefix],cwd=ROOT,text=True).splitlines():
   if Path(name).suffix not in {'.py','.cpp','.h','.c'}:continue
   p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/name).read_bytes())
 files={}
 previous=ROOT/'results/wk-entry-switch-kfunc-20261019T023516Z'
 with zipfile.ZipFile(previous/'consumed-inputs.zip')as z:
  for name in z.namelist():
   if name.startswith('build/')and name!='build/untimed-manager.o':
    short=name.removeprefix('build/');p=work/short;p.write_bytes(z.read(name));p.chmod(0o755);files[short]=p
 with zipfile.ZipFile(previous/'build-inputs.zip')as z:
  for name in ['field_authority.o','field_authority_load.o']:(work/name).write_bytes(z.read(name))
 built=work/'runtime';begin=time.monotonic_ns()
 build(work/'catalog-v0.json',ROOT/'kernel',Path('/workspaces/canonical/wk-live-20261017/runtime358/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'),work/'field_authority.o',work/'field_authority_load.o',built,raw/'runtime-build',source=source/'experiments/rt-live',independent=True)
 files['function-link']=built/'controller';files['manager.o']=built/'function_entries.bpf.o';files['function-measure']=build_measurement(work/'measurement',raw/'measurement-build',source/'runtime/link/host')
 table(HERE,'preparation',[dict(stage='shared controller/manager/measurement builds',elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC',scope='host build wall;not a new policy proposal orcomplete agent-round cost')])
 original=json.loads((work/'plan.json').read_text());assert not original.get('evolution')
 for mode in ['offer','resident']:
  plan=dict(original,resident_versions=mode=='resident');(work/('plan-'+mode+'.json')).write_text(json.dumps(plan));(HERE/('plan-'+mode+'.json')).write_text(json.dumps(plan,indent=2)+'\n')
 with zipfile.ZipFile(raw/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as z:
  for name,p in files.items():z.write(p,'build/'+name)
  for mode in ['offer','resident']:z.write(work/('plan-'+mode+'.json'),'build/plan-'+mode+'.json')
  for p in source.rglob('*'):
   if p.is_file():z.write(p,'source/'+str(p.relative_to(source)))
  z.write(__file__,'source/'+str(Path(__file__).relative_to(ROOT)))
 image=Path('/workspaces/canonical/wk-live-20261017/runtime358/image/arch/x86/boot/bzImage')
 for label,mode,counted in [('native-before','offer',False),('offer-counted','offer',True),('resident-counted','resident',True),('offer-priced','offer',False),('resident-priced','resident',False),('native-after','offer',False)]:
  actual=dict(files);actual['plan.json']=work/('plan-'+mode+'.json');plan=json.loads(actual['plan.json'].read_text())
  run_boot(state,actual,plan,image,label,False,counted)
  table(HERE,'progress',[dict(raw=str(raw.relative_to(ROOT)),boots=len(list((raw/'kvm').glob('*-command.json.gz'))),status=label+' complete;readback pending',new_links=0)])
 # Exercise the real service's selector refusal and rollback paths as well.
 name='is_mergeable_anon_vma';commands=[dict(op='link',functions=[name],catalog='/catalog-v0.json'),dict(op='link',functions=[name],catalog='/catalog-v1.json')]
 for value in [0,-1,999999]:commands.append(dict(op='link',functions=[name],candidates={name:value}))
 commands += [dict(op='link',functions=[name],candidates={}),dict(op='link',functions=['not_owned'],candidates={'not_owned':1}),dict(op='link',functions=[name],candidates=[],expect_errno=-22),dict(op='link',functions=[name],candidates={name:1},catalog='/catalog-v0.json',expect_errno=-22),dict(op='unlink',functions=[name],candidates={name:1},expect_errno=-22),dict(op='link',functions=[name],candidates={name:1}),dict(op='rollback'),dict(op='unlink',functions=[name]),dict(op='rollback')]
 (work/'commands.jsonl').write_text(''.join(json.dumps(c)+'\n'for c in commands));(HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 actual=dict(files);actual['commands.jsonl']=work/'commands.jsonl'
 launch='/bin/busybox --install -s /bin\nmkdir -p /output/control\n/function-link /catalog-v0.json /manager.o commands /commands.jsonl /output/control > /output/replies.jsonl 2> /output/controller.log\necho $? > /output/controller.rc\n'
 guest(work/'controls',raw/'kvm',image,actual,launch,'controls',memory_mib=4096,timeout_seconds=600,retire_staging=True)
 (raw/'commands.jsonl.gz').write_bytes(gzip.compress((work/'commands.jsonl').read_bytes(),mtime=0))
 state['phase']='seven real KVM boots complete;readback pending';state_path.write_text(json.dumps(state));print(json.dumps(state),flush=True)

if __name__=='__main__':main()
