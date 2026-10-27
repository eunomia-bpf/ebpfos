"""Observe resident native task views using the source's ordinary blocking wait."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

from runtime.link.pipeline import ROOT, guest
from runtime.link.link_units import read, units, transactions
from runtime.link.sdk import sdk_includes


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['sdk','libbpf','image','native-image','manifest','inventory','work','out','csv']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--return-deltas',type=int,nargs=2,default=[0,0],
                        help='Declared integer-return changes of the two source versions')
    parser.add_argument('--changed-function', action='append', default=[],
                        help='Source change whose entire task unit must be covered')
    parser.add_argument('--resident-manifest', type=Path, action='append', default=[],
                        help='Existing resident source/provider mappings for this image')
    parser.add_argument('--pressure-workload', type=Path,
                        help='Ready-acknowledged userspace integrity workload held across transitions')
    parser.add_argument('--route-plan', type=Path,
                        help='Two compiler caller-path receipts and actual helper contracts')
    parser.add_argument('--stack-functions', nargs=2,
                        help='Expected separate helper bodies during the blocking calls')
    parser.add_argument('--workers', type=int, default=1,
                        help='Independent changing tasks sharing the two prepared views')
    args=parser.parse_args(arguments)
    if args.workers<1:parser.error('positive worker count required')
    work,out=args.work.resolve(),args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    # This observer handles one syscall root. The optional task planner also
    # accounts for every containing body of a fully inlined source change.
    source='__x64_sys_wait4'
    if args.route_plan:
        from runtime.process.task_units import prepare_routes
        document=json.loads(args.route_plan.read_text())
        plan=prepare_routes(read(args.inventory),args.changed_function,
            document['generations'],document['contracts'],
            [args.manifest.read_text(),*[p.read_text() for p in args.resident_manifest]])
        if plan['status']!='prepared' or plan['roots']!=[source]:
            raise ValueError('wait4 observation does not cover the private route: '+json.dumps(plan))
    elif args.changed_function:
        from runtime.process.task_units import prepare
        plan=prepare(read(args.inventory),args.changed_function,
                     [args.manifest.read_text(),*[p.read_text() for p in args.resident_manifest]])
        if plan['status']!='prepared' or plan['roots']!=[source]:
            raise ValueError('wait4 observation does not cover the changed task unit: '+json.dumps(plan))
    else:
        plan,=transactions(units(read(args.inventory)),[[source]])
        if plan['status']!='prepared' or plan['symbols']!=[source]:
            raise ValueError('wait4 is not a complete singleton source unit: '+json.dumps(plan))
    rows=[line for line in args.manifest.read_text().splitlines()if line.split()[0]==source]
    if len(rows)!=1:raise ValueError('need one resident source/version manifest row')
    (work/'unit.tsv').write_text(rows[0]+'\n')
    (out/'unit.json').write_text(json.dumps(plan,indent=2)+'\n')
    (out/'unit.tsv').write_text(rows[0]+'\n')
    def run(label,command):
        command=list(map(str,command));result=subprocess.run(command,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        if result.returncode:raise RuntimeError(label+': '+result.stderr.decode(errors='replace'))
        return result.stdout
    includes=sdk_includes(args.sdk.resolve(),work,run)
    run('manager',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,
        '-I/usr/include/x86_64-linux-gnu','-c',ROOT/'experiments/rt-live/task_views.bpf.c','-o',work/'manager.o'])
    run('controller',['cc','-static','-O2','-Wall','-Wextra',*includes,
        ROOT/'runtime/link/host/task_image.c',args.libbpf.resolve(),'-lelf','-lz','-lzstd','-o',work/'controller'])
    task_files={'controller':work/'controller','manager.o':work/'manager.o','unit.tsv':work/'unit.tsv'}
    native_files={'controller':work/'controller'}
    task_command='/controller /manager.o /unit.tsv '+' '.join(map(str,args.return_deltas))+' > /output/task.csv 2> /output/task.err\necho $? > /output/controller.rc\n'
    if args.stack_functions:
        import shlex
        task_command=task_command.replace(' > /output/task.csv', ' '+' '.join(map(shlex.quote,args.stack_functions))+' > /output/task.csv')
    if args.workers!=1:
        task_command='RT_TASK_WORKERS='+str(args.workers)+' '+task_command
    native_command='/controller native > /output/native.csv 2> /output/native.err\necho $? > /output/controller.rc\n'
    if args.pressure_workload:
        from runtime.measure.native_pressure import launch
        task_files['native-pressure']=args.pressure_workload.resolve()
        native_files['native-pressure']=args.pressure_workload.resolve()
        task_command,native_command=map(launch,[task_command,native_command])
    guest(work,out,args.image.resolve(),task_files,task_command,
        'task',memory_mib=2048,timeout_seconds=180)
    guest(work,out,args.native_image.resolve(),native_files,native_command,
        'native',memory_mib=2048,timeout_seconds=180)
    report(out,args.csv,return_deltas=args.return_deltas,workers=args.workers)
    if args.pressure_workload:
        from runtime.measure.native_pressure import report as pressure_report
        with args.csv.open('a') as stream:
            writer=csv.writer(stream,lineterminator='\n')
            for arm in ['task','native']:
                writer.writerow(['pressure_'+arm+'_integrity_rounds',pressure_report(out,arm),
                    'rounds','file/pipe/mapped bytes and child status; ready PID and successful drain checked'])


def report(out,destination,*,return_deltas=(0,0),workers=1):
    def unpack(name):return gzip.decompress((out/'task'/(name+'.gz')).read_bytes()).decode()
    assert unpack('controller.rc').strip()=='0'
    assert gzip.decompress((out/'native/controller.rc.gz').read_bytes()).strip()==b'0'
    native=list(csv.reader(gzip.decompress((out/'native/native.csv.gz').read_bytes()).decode().splitlines()))
    assert native and all(r[0]=='check'and r[2]==r[3]for r in native)
    assert sum(r[1]=='wait-child-status'for r in native)==4
    data=list(csv.reader(unpack('task.csv').splitlines()))
    declared_workers=[r for r in data if r[0]=='changing-tasks']
    if workers!=1:assert declared_workers==[['changing-tasks',str(workers)]]
    checks=[r for r in data if r[0]=='check'];assert checks and all(r[2]==r[3]for r in checks)
    queued_checks=[r for r in checks if r[1]=='queue-while-waiting']
    stale_checks=[r for r in checks if r[1]=='stale-view']
    assert len(queued_checks)==3*workers and len(stale_checks)==3*workers
    declared=[r for r in data if r[0]=='source-return-deltas']
    if declared:assert len(declared)==1 and list(map(int,declared[0][1:]))==list(return_deltas)
    elif any(return_deltas):raise ValueError('missing changed-source return observations')
    selected_status=[r[2]for r in checks if r[1]=='wait-child-status']
    native_status=[r[2]for r in native if r[1]=='wait-child-status']
    assert len(selected_status)==4*workers+2 and selected_status[:4*workers]==[status for status in native_status for _ in range(workers)]
    waits=[r for r in data if r[0]=='wait'];assert [int(r[2])for r in waits]==[generation for generation in [1,2,1,0]for _ in range(workers)]
    stacks=[r for r in data if r[0]=='stack'];assert len(stacks)==7*workers+10
    for row in waits[:3*workers]:assert int(row[3])<int(row[4])<int(row[5])
    unit=json.loads((out/'unit.json').read_text())
    internal=bool(unit.get('containing_bodies'))
    records=[['source_unit_entries',1,'entries','complete recorded wait4 task root'],
        ['native_generations',2,'generations','source-built native staged exceptions; no inserted hold or counter'],
        ['boundary_transitions',len(queued_checks),'operations','first to second; rollback to first; restore original'],
        ['completed_wait_calls',4*workers+2,'calls',
         'four changing-task calls; unchanged selected peer; original native peer' if workers==1 else
         'four calls per changing task; unchanged selected peer; original native peer'],
        ['separate_native_wait_calls',4,'calls','separate original native Linux boot; returned child and exit status agree'],
        ['stack_observations',len(stacks),'observations','old version before/after queue; next version at next wait; isolated peers'],
        ['control_assertions',len(checks),'checks','real KVM stock manager load and existing task-view API'],
        ['stale_requests_refused',len(stale_checks),'requests','each refusal keeps active and pending views unchanged'],
        ['fully_inlined_internal_units',len(unit['functions']) if internal and not unit.get('out_of_line_private_routes') else 0,'source units',
         'all containing native bodies map to the selected syscall root; no out-of-line internal routing'],
        ['containing_native_bodies',len(unit.get('containing_bodies',[])),'bodies',
         'original and resident providers accounted at cold preparation'],
        ['closed_private_out_of_line_routes',int(bool(unit.get('out_of_line_private_routes'))),'units',
         'actual separate changed helpers; unchanged read-only callers and accepted helper contracts'],
        ['general_out_of_line_internal_unit_coverage',0,'units','public or indirect callers remain refused']]
    if workers!=1:records.append(['changing_tasks',len({r[3]for r in stacks if r[1]=='before'}),
                               'tasks','distinct tasks observed in their blocked helper stacks'])
    for index,delta in enumerate(return_deltas,1):
        records.append(['source_return_delta_'+str(index),delta,'integer return','declared source change; child/status effects remain unchanged'])
    for row in waits:
        records.append(['wait_elapsed_generation_'+row[2],int(row[5])-int(row[3]),'ns','includes fixture coordination; not per-call cost'])
    frozen=out.parent/'fixture-frozen-plans.csv'
    if frozen.is_file():
        for row in csv.DictReader(frozen.read_text().splitlines()):
            for metric in ['names','before_prepared','after_prepared','lost','gained']:
                records.append(['fixture_'+row['cohort']+'_'+metric,int(row[metric]),'source plans',
                    'one-root test image; prandom reservation not requested; not verifier admissions or default F1 coverage'])
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(records)
    print(json.dumps(dict(checks=len(checks),waits=4*workers+2,transitions=3*workers,stacks=len(stacks))))


if __name__=='__main__':main()
