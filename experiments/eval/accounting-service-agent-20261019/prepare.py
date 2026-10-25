"""Offer existing verified accounting graphs to the common measured service loop."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';assert not state_path.exists(),'retain first actual attempt'
 stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());name='wk-accounting-service-'+stamp;work=ROOT/'.build/wk-whole-kernel'/name;raw=ROOT/'results'/name;work.mkdir();raw.mkdir()
 state=dict(build=str(work),raw=str(raw),phase='preparing');state_path.write_text(json.dumps(state));begin=time.monotonic_ns()
 base=ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo';files={}
 for i,path in enumerate([base/'original/entry/functions.json',base/'bulk/source-private-tail/entry/functions.json',base/'bulk/adaptive-source/entry/functions.json']):
  rows=json.loads(path.read_text());assert len(rows)==1 and rows[0]['status']=='emitted';row=rows[0]
  for key,suffix in [('object','.o'),('fields','.tsv')]:
   name='v'+str(i)+suffix;files[name]=row[key];row[key]='/'+name
  catalog=work/('catalog-v'+str(i)+'.json');catalog.write_text(json.dumps(rows));files[catalog.name]=str(catalog)
 files.update({'function-link':str(base/'controller/controller'),'manager.o':str(base/'controller/function_entries.bpf.o'),'task-manager.o':str(base/'controller/task_views.bpf.o'),'observer.o':str(base/'observer.o')})
 measure=build_measurement(work/'measurement',raw/'measurement-build')
 launcher=work/'groups-init.c';launcher.write_text('#define _GNU_SOURCE\n#include <grp.h>\n#include <unistd.h>\nint main(int argc,char **argv){(void)argc;gid_t groups[4097];for(int i=0;i<4097;i++)groups[i]=2*i+1;if(setgroups(4097,groups))return 101;argv[0]="/function-measure-real";execv(argv[0],argv);return 102;}\n')
 calls=work/'getgroups_cost.c';calls.write_text((ROOT/'experiments/eval/accounting-bulk-agent-20261019/getgroups_cost.c').read_text().replace('ids[i]!=i','ids[i]!=2*i+1'))
 commands=[['clang-18','-O2','-static',str(launcher),'-o',str(work/'groups-init')],['clang-18','-O2','-static','-Wall','-Wextra','-Werror',str(calls),'-o',str(work/'getgroups-cost')],['clang-18','-O2','-static','-Wall','-Wextra','-Werror',str(ROOT/'experiments/rt-live/shared-groups/application.c'),'-o',str(work/'group-app')]]
 for i,args in enumerate(commands):
  p=subprocess.run(args,capture_output=True);(raw/(f'build-{i}.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 files.update({'function-measure':str(work/'groups-init'),'function-measure-real':str(measure),'getgroups-cost':str(work/'getgroups-cost'),'group-app':str(work/'group-app')})
 sample=work/'sample-plan.json';sample.write_text(json.dumps([dict(function='__x64_sys_getgroups',slot=0,result_bits=64,scalar_differential=False)]));files[sample.name]=str(sample)
 cost=time.monotonic_ns()-begin;known=work/'known-cost.ns';known.write_text(str(cost));files[known.name]=str(known)
 phases=[]
 for label,index in [('original',0),('proposal',1),('adaptive',2)]:
  phases.append(dict(name='native'));phases.append(dict(name=label,catalog='/catalog-v'+str(index)+'.json'))
 phases.append(dict(name='native'))
 plan=dict(scope='task',resident_versions=True,native_peer=True,functions=['__x64_sys_getgroups'],clock='CLOCK_MONOTONIC',rounds=4,samples=8,warmups=1,reverse_rounds=True,phases=phases,workloads=[dict(name='credential-service',argv=['/group-app','0','@JOB@','4097','256','wire'],peer_argv=['/group-app','1','@JOB@','4097','256','wire']),dict(name='ordinary-getgroups',argv=['/getgroups-cost','@OUTPUT@'])],evolution=dict(proposal='proposal',reference='original',workload='credential-service',future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
 p=work/'plan.json';p.write_text(json.dumps(plan));files[p.name]=str(p);(HERE/p.name).write_text(json.dumps(plan,indent=2)+'\n')
 session=dict(image=str(base.parent/'image-imports71/arch/x86/boot/bzImage'),files=files,controller='function-link',manager='manager.o',task_manager='task-manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=1200)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'preparation',[dict(elapsed_ns=cost,clock='CLOCK_MONOTONIC',scope='current reused-object intake andcommon measurement/application/client build;prior RT source-authoring/build excluded unamortized',kernel_source_recompiles=0,new_source_variants=0,new_linked_names=0)])
 table(HERE,'progress',[dict(stage='prepared;KVM pending',actual_KVM_boots=0,keeps=0,new_linked_names=0)])
 (HERE/'analysis.md').write_text('# Agent deployment to a persistent credential service\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. Preparation only; no execution or benefit is claimed yet. The shared measurement client offers the already compiled original, batch-copy and adaptive graphs at the hook-free getgroups entry. A selected inventory service and native authorization sibling exchange full4097-ID vectors through real pipes;each job handles256 requests andcompatibility checks. The agent uses complete subprocess wall with CLOCK_MONOTONIC,against faster matched native/unchanged windows;fixed5000 future jobs,5% median and75% win thresholds. Adaptive is a retained alternative,not the named proposal orproof that process selection isnecessary. Ordinary syscall-loop and selection API costs are separate. This reuses RT source variants andadds no source target orlinked name. Prior RT authoring/build cost isexcluded andunamortized. [Plan](plan.json),[inputs](inputs.csv),[preparation](preparation.csv).\n\nThe existing shared client gains a basename job token andindependent peer argv to avoid per-job output collisions andallow the applications’ existing rendezvous. The service honors the shared measurement clock;legacy callers still use RAW. Real KVM admission,exact outputs,entry engagement anddeployment decisions remain pending. Image fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13,retained ed435a749 cohort;4CPUs/4096MiB,unchanged1M instruction budget,inherited2048subprogram cap versus upstream256. No kernel/image/verifier/native boundary change orcanonical asset copy.\n')
 (raw/'prepare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));state['phase']='prepared;fixed plan before execution';state_path.write_text(json.dumps(state))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()]+['runtime/link/host/function_measure.cpp','runtime/MEASUREMENT.md','tests/test_runtime_measurement_peers.py','experiments/rt-live/shared-groups/application.c'],note='WK prepares agent deployment to real persistent credential-service fixture:original/batch/adaptive bodies reused,native sibling,full-vector IPC,matched ordinary-call controls,fixed5000-job horizon. Shared client supports basename job IDs/independent peer argv,service honors common clock. KVM execution pending;no new source target/name orimage/verifier/budget change.')
 print(json.dumps(state),flush=True)
if __name__=='__main__':main()
