"""Build, run and read matched workloads through the shared named service."""
from pathlib import Path
import argparse,gzip,hashlib,json,shlex,sys,time,zipfile
from runtime.measure.measurement import report
from runtime.measure.measurement_build import build_measurement,build_count_observer
ROOT=Path(__file__).resolve().parents[2]
ARMS=['native-before','counted','priced','native-after']

def run_plan(plan,base,work,out,arm=None,*,execution_directory='kvm'):
    from runtime.link.pipeline import guest
    base=Path(base).resolve();work=Path(work).resolve();out=Path(out).resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    files={name:(base/path).resolve()for name,path in plan['files'].items()}
    if 'function-measure'not in files:files['function-measure']=build_measurement(work,out)
    measurement=json.loads(files[plan['measurement']].read_text())
    # Match the shared runtime plan: a task service consumes the task-view
    # manager, while the global service consumes the native-entry manager.
    # Legacy measurement plans already put their selected object in manager.
    manager=plan.get('task_manager',plan['manager'])if measurement.get('scope')=='task'else plan['manager']
    # Preserve the exact first inputs across separately invoked arms. A later
    # build must not replace the executable behind an earlier timing claim.
    archive=out/'consumed-inputs.zip'
    if archive.exists():
        with zipfile.ZipFile(archive)as z:
            for name,path in files.items():
                if z.read('build/'+name)!=path.read_bytes():raise ValueError('measurement input changed between arms: '+name)
    else:
        with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED)as z:
            for name,path in files.items():z.write(path,'build/'+name)
            for path in ['runtime/measure/measure.py','runtime/measure/measurement.py','runtime/link/kernel_switch.py','runtime/measure/measurement_build.py','runtime/link/host/function_measure.cpp','runtime/link/host/job_counts.h','runtime/link/pipeline.py','tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c']:
                z.write(ROOT/path,'source/'+path)
            # The common reader consumes this standard name independently of
            # the workload's guest plan filename.
            if plan['measurement']!='plan.json':z.writestr('build/plan.json',json.dumps(measurement))
    (out/'launch-plan.json.gz').write_bytes(gzip.compress(json.dumps(plan).encode(),mtime=0))
    clock=measurement.get('clock','CLOCK_MONOTONIC_RAW')
    clockid={'CLOCK_MONOTONIC_RAW':time.CLOCK_MONOTONIC_RAW,'CLOCK_MONOTONIC':time.CLOCK_MONOTONIC}[clock]
    kvm=out/execution_directory;kvm.mkdir(exist_ok=True)
    for selected in [arm]if arm else ARMS:
        if (kvm/selected).exists():raise ValueError('retain the first actual measurement attempt: '+selected)
        env=dict(plan.get('count_environment',{}))if selected=='counted'else{}
        if selected=='counted'and measurement.get('evolution'):env['RT_MEASURE_OBSERVED']='1'
        prefix=' '.join(key+'='+shlex.quote(str(value))for key,value in env.items())
        mode='native'if selected.startswith('native')else'resident'
        argv=['/'+name for name in ['function-measure',plan['controller'],plan['catalog'],manager]]+['/output',mode,'/'+plan['measurement']]
        launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+prefix+' '+shlex.join(argv)+' > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
        begin=time.clock_gettime_ns(clockid)
        try:
            guest(work/'guests',kvm,(base/plan['image']).resolve(),files,launch,selected,
                  memory_mib=plan.get('memory_mib',2048),timeout_seconds=plan.get('timeout_seconds',300),retire_staging=True)
        finally:
            (out/(selected+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.clock_gettime_ns(clockid)-begin,clock=clock)).encode(),mtime=0))
        rc=int(gzip.decompress((kvm/selected/'controller.rc.gz').read_bytes()))
        if rc:raise RuntimeError('named measurement failed: '+selected+' rc='+str(rc))
        if selected=='counted'and measurement.get('scope')=='task':
            from runtime.measure.measurement import checked_task_measurement_boot
            receipt=checked_task_measurement_boot(kvm/selected,measurement)
            (out/'counted-task-preflight.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode(),mtime=0))
        print(selected+' passed',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='stage',required=True)
    b=sub.add_parser('build');b.add_argument('--work',type=Path,required=True);b.add_argument('--out',type=Path,required=True);b.add_argument('--observer-sdk',type=Path)
    run=sub.add_parser('run');run.add_argument('--plan',type=Path,required=True);run.add_argument('--work',type=Path,required=True);run.add_argument('--out',type=Path,required=True);run.add_argument('--arm',choices=ARMS)
    read=sub.add_parser('report');read.add_argument('--raw',type=Path,required=True);read.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.stage=='build':
        print(build_measurement(a.work,a.out))
        if a.observer_sdk:print(build_count_observer(a.work,a.out,a.observer_sdk))
        return
    if a.stage=='report':print(json.dumps(report(a.raw.resolve(),a.out.resolve())));return
    run_plan(json.loads(a.plan.read_text()),a.plan.resolve().parent,a.work,a.out,a.arm)
if __name__=='__main__':main()
