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
    args=parser.parse_args(arguments)
    work,out=args.work.resolve(),args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    # The fixture observes one syscall. Refuse a larger recorded unit rather
    # than claiming a task view contains internal or inlined changed members.
    source='__x64_sys_wait4'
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
    guest(work,out,args.image.resolve(),{'controller':work/'controller','manager.o':work/'manager.o','unit.tsv':work/'unit.tsv'},
        '/controller /manager.o /unit.tsv '+' '.join(map(str,args.return_deltas))+' > /output/task.csv 2> /output/task.err\necho $? > /output/controller.rc\n',
        'task',memory_mib=2048,timeout_seconds=180)
    guest(work,out,args.native_image.resolve(),{'controller':work/'controller'},
        '/controller native > /output/native.csv 2> /output/native.err\necho $? > /output/controller.rc\n',
        'native',memory_mib=2048,timeout_seconds=180)
    report(out,args.csv,return_deltas=args.return_deltas)


def report(out,destination,*,return_deltas=(0,0)):
    def unpack(name):return gzip.decompress((out/'task'/(name+'.gz')).read_bytes()).decode()
    assert unpack('controller.rc').strip()=='0'
    assert gzip.decompress((out/'native/controller.rc.gz').read_bytes()).strip()==b'0'
    native=list(csv.reader(gzip.decompress((out/'native/native.csv.gz').read_bytes()).decode().splitlines()))
    assert native and all(r[0]=='check'and r[2]==r[3]for r in native)
    assert sum(r[1]=='wait-child-status'for r in native)==4
    data=list(csv.reader(unpack('task.csv').splitlines()))
    checks=[r for r in data if r[0]=='check'];assert checks and all(r[2]==r[3]for r in checks)
    declared=[r for r in data if r[0]=='source-return-deltas']
    if declared:assert len(declared)==1 and list(map(int,declared[0][1:]))==list(return_deltas)
    elif any(return_deltas):raise ValueError('missing changed-source return observations')
    selected_status=[r[2]for r in checks if r[1]=='wait-child-status']
    native_status=[r[2]for r in native if r[1]=='wait-child-status']
    assert len(selected_status)==6 and selected_status[:4]==native_status
    waits=[r for r in data if r[0]=='wait'];assert [int(r[2])for r in waits]==[1,2,1,0]
    stacks=[r for r in data if r[0]=='stack'];assert len(stacks)==17
    for row in waits[:3]:assert int(row[3])<int(row[4])<int(row[5])
    records=[['source_unit_entries',1,'entries','complete recorded wait4 source unit'],
        ['native_generations',2,'generations','source-built native staged exceptions; no inserted hold or counter'],
        ['boundary_transitions',3,'operations','first to second; rollback to first; restore original'],
        ['completed_wait_calls',6,'calls','four changing-task calls; unchanged selected peer; original native peer'],
        ['separate_native_wait_calls',4,'calls','separate original native Linux boot; returned child and exit status agree'],
        ['stack_observations',len(stacks),'observations','old version before/after queue; next version at next wait; isolated peers'],
        ['control_assertions',len(checks),'checks','real KVM stock manager load and existing task-view API'],
        ['stale_requests_refused',3,'requests','each refusal keeps active and pending views unchanged'],
        ['general_internal_unit_coverage',0,'units','current task table accepts syscall entries only; no general changed-unit claim']]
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
    print(json.dumps(dict(checks=len(checks),waits=6,transitions=3,stacks=len(stacks))))


if __name__=='__main__':main()
