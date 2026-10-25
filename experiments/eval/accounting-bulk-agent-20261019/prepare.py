"""Offer the already compiled batched accounting algorithm to a real application."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,time,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
from runtime.measure.measurement_build import build_measurement
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/accounting-bulk-current.json').read_text());work,raw=Path(state['build']),Path(state['raw']);begin=time.monotonic_ns()
 base=ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo'
 catalogs=[base/'original/entry/functions.json',ROOT/'results/rt-groups-bulk-20261019-01/source-private-tail/prepared.json.gz']
 files={}
 for version,path in enumerate(catalogs):
  row=json.loads(gzip.decompress(path.read_bytes())if path.suffix=='.gz'else path.read_bytes())[0]
  assert row['status']=='emitted'
  for key,suffix in [('object','.o'),('fields','.tsv')]:
   name='v'+str(version)+suffix;files[name]=row[key];row[key]='/'+name
  name='catalog-v'+str(version)+'.json';p=work/name;p.write_text(json.dumps([row]));files[name]=str(p)
  (raw/('prepared-v'+str(version)+'.json.gz')).write_bytes(gzip.compress(path.read_bytes(),mtime=0))
 files.update({'function-link':str(base/'controller/controller'),'manager.o':str(base/'controller/function_entries.bpf.o'),'task-manager.o':str(base/'controller/task_views.bpf.o'),'observer.o':str(base/'observer.o')})
 measure=build_measurement(work/'measurement',raw/'measurement-build')
 launcher=work/'groups-init.c';launcher.write_text('#define _GNU_SOURCE\n#include <grp.h>\n#include <unistd.h>\nint main(int argc,char **argv){(void)argc;gid_t groups[4097];for(int i=0;i<4097;i++)groups[i]=i;if(setgroups(4097,groups))return101;argv[0]="/function-measure-real";execv(argv[0],argv);return102;}\n'.replace('return101','return 101').replace('return102','return 102'))
 commands=[['clang-18','-O2','-static',str(launcher),'-o',str(work/'groups-init')],['clang-18','-O2','-static','-Wall','-Wextra','-Werror',str(HERE/'getgroups_cost.c'),'-o',str(work/'getgroups-cost')]]
 for i,args in enumerate(commands):
  p=subprocess.run(args,capture_output=True);(raw/(f'build-{i}.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0));p.check_returncode()
 files.update({'function-measure':str(work/'groups-init'),'function-measure-real':str(measure),'getgroups-cost':str(work/'getgroups-cost')})
 (work/'sample-plan.json').write_text(json.dumps([dict(function='__x64_sys_getgroups',slot=0,result_bits=64,scalar_differential=False)]))
 cost=time.monotonic_ns()-begin;(work/'known-cost.ns').write_text(str(cost))
 plan=dict(scope='task',resident_versions=True,native_peer=True,functions=['__x64_sys_getgroups'],clock='CLOCK_MONOTONIC',rounds=4,samples=12,warmups=1,reverse_rounds=True,phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],workloads=[dict(name='busybox-id',argv=['/bin/busybox','id','-G']),dict(name='ordinary-getgroups',argv=['/getgroups-cost','@OUTPUT@'])],evolution=dict(proposal='proposal',reference='original',workload='busybox-id',future_jobs=5000,minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
 (work/'plan.json').write_text(json.dumps(plan));(HERE/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
 for name in ['sample-plan.json','known-cost.ns','plan.json']:files[name]=str(work/name)
 session=dict(image=str(ROOT/'.build/rt-distinct-components-image-20261018-01/image-imports71/arch/x86/boot/bzImage'),files=files,controller='function-link',manager='manager.o',task_manager='task-manager.o',catalog='catalog-v0.json',measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),memory_mib=4096,timeout_seconds=900)
 (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
 table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest())for n,p in files.items()])
 table(HERE,'preparation',[dict(elapsed_ns=cost,clock='CLOCK_MONOTONIC',scope='incremental prepared-object intake andcommon measurement/client build;prior RT authored-source build excluded andunamortized',kernel_source_recompiles=0,new_source_variants=0,new_linked_names=0)])
 (raw/'prepare.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 with locked(ROOT)as phase:submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in HERE.iterdir()if p.is_file()],note='WK offers real original/batched accounting graphs to unchanged BusyBox id-G/4097 groups via shared per-task measurement. Fixed5000-job horizon,5%/75% acceptance,native sibling andordinary syscall controls;CLOCK_MONOTONIC costs. Reuses RT source variant;no new source compile/name,image/verifier/budget change. Actual execution pending.')

if __name__=='__main__':main()
