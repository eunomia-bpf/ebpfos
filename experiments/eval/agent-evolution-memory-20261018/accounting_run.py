"""Run the accounting proposal through existing per-task measurement and decisions."""
from pathlib import Path
import gzip,json,subprocess,sys,time,zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows
from runtime.measure.measurement_build import build_measurement


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/agent-accounting-current.json').read_text())
    raw,work,out=map(Path,[state['raw'],state['build'],state['out']])
    prepared=json.loads((work/'prepared-corrected/functions.json').read_text())
    assert len(prepared)==2 and all(r['status']=='emitted'for r in prepared)
    # Reuse the public task service/manager/observer, not a new runtime.
    old=ROOT/'results/wk-task-select-timing-20261018T2008Z/replay-inputs.zip'
    with zipfile.ZipFile(old)as archive:
        for name in ['function-link','manager.o','timed-task-manager.o','observer.o']:
            (work/name).write_bytes(archive.read('build/'+name));(work/name).chmod(0o755)
    begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    measure=build_measurement(work/'measurement',raw/'measurement-build')
    # All real BusyBox jobs inherit the same supplementary-group input.
    launcher=work/'groups-init.c'
    launcher.write_text('''#define _GNU_SOURCE
#include <grp.h>
#include <unistd.h>
int main(int argc,char **argv){gid_t groups[257];for(int i=0;i<257;i++)groups[i]=i;
if(setgroups(257,groups))return 101;argv[0]="/function-measure-real";execv(argv[0],argv);return 102;}
''')
    command=['clang-18','-O2','-static',str(launcher),'-o',str(work/'groups-init')]
    result=subprocess.run(command,capture_output=True)
    (raw/'launcher-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr,mtime=0))
    result.check_returncode()
    files={name:str(work/name)for name in ['function-link','manager.o','timed-task-manager.o','observer.o']}
    files.update({'function-measure':str(work/'groups-init'),'function-measure-real':str(measure)})
    for index,row in enumerate(prepared):
        # IDs are read from their actual source directories, not completion order.
        ident=Path(row['object']).parents[1].name
        version=0 if ident=='1'else 1
        obj='v'+str(version)+'.o';fields='v'+str(version)+'.tsv';catalog='catalog-v'+str(version)+'.json'
        files[obj]=row['object'];files[fields]=row['fields']
        (work/catalog).write_text(json.dumps([dict(row,object='/'+obj,fields='/'+fields)]))
        files[catalog]=str(work/catalog)
    (work/'sample-plan.json').write_text(json.dumps([dict(function='__x64_sys_getgroups',slot=0,result_bits=64,scalar_differential=False)]))
    cost=json.loads(gzip.decompress((raw/'command.json.gz').read_bytes()).split(b'\n',1)[0])['elapsed_ns']
    cost+=json.loads(gzip.decompress((raw/'prepare-corrected-command.json.gz').read_bytes()).split(b'\n',1)[0])['elapsed_ns']
    cost+=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)-begin
    (work/'known-cost.ns').write_text(str(cost)+'\n')
    plan=dict(scope='task',resident_versions=True,native_peer=True,functions=['__x64_sys_getgroups'],clock='CLOCK_MONOTONIC_RAW',
        rounds=4,samples=12,warmups=1,reverse_rounds=True,
        phases=[dict(name='native'),dict(name='original',catalog='/catalog-v0.json'),dict(name='native'),dict(name='proposal',catalog='/catalog-v1.json'),dict(name='native')],
        workloads=[dict(name='busybox-id',argv=['/bin/busybox','id','-G'])],
        evolution=dict(proposal='proposal',reference='original',workload='busybox-id',future_jobs=5000,
                       minimum_gain=.05,minimum_win_fraction=.75,known_cost_file='/known-cost.ns'))
    (work/'plan.json').write_text(json.dumps(plan))
    for name in ['sample-plan.json','known-cost.ns','plan.json']:files[name]=str(work/name)
    session=dict(image=str(ROOT/'.build/rt-distinct-components-image-20261018-01/image-imports71/arch/x86/boot/bzImage'),
        files=files,controller='function-link',manager='manager.o',task_manager='timed-task-manager.o',catalog='catalog-v0.json',
        measurement='plan.json',count_environment=dict(RT_LINK_COUNT_PLAN='/sample-plan.json',RT_LINK_COUNT_OBJECT='/observer.o'),
        memory_mib=4096,timeout_seconds=900)
    (out/'measurement-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    (out/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    (raw/'run-source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    for arm in ['counted','native-before','priced','native-after']:
        run_plan(session,ROOT,work/'measurement-runs',raw/'measurement',arm)
        boot=raw/'measurement/kvm'/arm
        for job in rows(boot/'measurement-jobs.csv.gz'):
            for suffix in ['.log.gz','-peer.log.gz']:
                data=gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes()).decode()
                values=list(map(int,data.split()))
                assert sorted(set(values))==list(range(257)),(arm,job['job'],suffix,data)
        print('validated ordinary BusyBox group output '+arm,flush=True)


if __name__=='__main__':main()
