"""Prepare the task-labelled filemap pair through the existing source producer.

The sources/plan actions are host preparation. Only USECASE invokes produce
on phobos; it compiles component versions, never an image or toolchain.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
HERE=ROOT/'experiments/usecases/component-composition'
sys.path.insert(0,str(HERE))
from tools.eval.composition.alternate import scan,splice

REVISION='c6426300d83284b1a41d6fc039ca20944912e017'
FUNCTIONS=('filemap_splice_read','splice_folio_into_pipe')


def trace(event,version,object_):
    fmt='M10V1 event='+event+' version='+str(version)+' task=%px pid=%d tgid=%d object=%px\\n'
    # The frozen image exports this fixed-prototype formatter. Keep the
    # requested fields while avoiding trace_printk's new format-table symbol
    # and the variadic Native call which the retained loader cannot express.
    return ('do { extern unsigned long long bpf_trace_vprintk(unsigned long long, '
            'unsigned long long, unsigned long long, unsigned long long, unsigned long long); '
            'unsigned long long m10_args[] = {(unsigned long long)current, '
            '(unsigned long long)current->pid, (unsigned long long)current->tgid, '
            '(unsigned long long)'+object_+'}; '
            'bpf_trace_vprintk((unsigned long long)"'+fmt+'", sizeof("'+fmt+'"), '
            '(unsigned long long)m10_args, sizeof(m10_args), 0); } while (0);')


def instrument(body,name,version):
    event='outer_enter' if name==FUNCTIONS[0] else 'inner_enter'
    object_='pipe'
    if name==FUNCTIONS[1]:
        body=body.replace('size_t splice_folio_into_pipe(', 'noinline size_t splice_folio_into_pipe(',1)
    brace=body.index('{')
    body=body[:brace+1]+'\n\t'+trace(event,version,object_)+'\n'+body[brace+1:]
    if name==FUNCTIONS[0]:
        for statement,expression in [('return 0;','0'),('return total_spliced ? total_spliced : error;','total_spliced ? total_spliced : error')]:
            if body.count(statement)!=1:
                raise ValueError('pinned outer return changed: '+statement)
            body=body.replace(statement,'return ({ ssize_t m10_result = ('+expression+'); '+
                trace('outer_exit',version,object_)+' m10_result; });')
    return body


def source_text(kernel,revision):
    return subprocess.run(['git','--no-lazy-fetch','-C',str(kernel),'show',revision+':mm/filemap.c'],
        check=True,capture_output=True,text=True).stdout


def sources(kernel,revision,destination):
    original=source_text(kernel,revision)
    spans=scan(original)
    result=[]
    for label,version in (('A',1),('B',2)):
        folder=destination/label;folder.mkdir(parents=True,exist_ok=True)
        for function in FUNCTIONS:
            found=[span for span in spans if span[0]==function]
            if len(found)!=1:raise ValueError('one pinned function definition is required: '+function)
            _,start,end=found[0]
            body=instrument(original[start:end],function,version)
            path=folder/(function+'.c')
            path.write_text('// SPDX-License-Identifier: GPL-2.0-only\n'+body.strip()+'\n')
            result.append(dict(label=label,version=version,function=function,path=str(path),
                source='mm/filemap.c',revision=revision,start_line=original.count('\n',0,start)+1))
    (destination/'sources.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def produce(tree,sources_dir,out,label=None,estimated_additional_gib=None):
    import shutil
    out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('composition_versions',HERE/'versions.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    original=(tree/'kernel/mm/filemap.c').read_text()
    result={}
    for current in ((label,) if label else ('A','B')):
        volume_before=shutil.disk_usage(out)
        replacement='\n'.join((sources_dir/current/(name+'.c')).read_text() for name in FUNCTIONS)
        updated,replaced,missing=splice(original,replacement,FUNCTIONS)
        if missing or set(replaced)!=set(FUNCTIONS):raise ValueError('pair splice is incomplete: '+str(missing))
        entries,work=module.build(tree,out,'mm/filemap.c',list(FUNCTIONS),updated,current)
        from runtime.link.image import prepare as prepare_image
        prepare_image(entries,work/'prepared',pack_objects=True,native_image=tree/'inputs/aot.vmlinux')
        result[current]=dict(entries=entries,files=str(work/'prepared/files.json'),
                           packages={'aot':str(work/'prepared/files.json')},
                           image=str(work/'prepared/image.tsv'),execution_tier='read from actual load receipt',
                           disk=dict(estimated_additional_gib=estimated_additional_gib,
                               volume_before=volume_before._asdict(),volume_after=shutil.disk_usage(out)._asdict(),
                               retained_bytes=sum(p.stat().st_size for p in (out/current).rglob('*') if p.is_file())))
        (out/('pair-'+current+'.json')).write_text(json.dumps(result[current],indent=2)+'\n')
    from tools.common import file_lock
    with file_lock(out/'pair.lock'):
        versions={name:json.loads((out/('pair-'+name+'.json')).read_text())
                  for name in ('A','B') if (out/('pair-'+name+'.json')).exists()}
        (out/'pair.json').write_text(json.dumps(dict(versions=versions,functions=FUNCTIONS,
            image_build=False,component_producer=True),indent=2)+'\n')
    return result


def bind_image(tree,out,label,image):
    """Reuse captured component IR with the selected frozen image's bindings."""
    from tools.aot.bind_koperations import TargetBindings,prepare as bind
    from tools.common import file_lock
    result={}
    for current in ((label,)if label else('A','B')):
        source=json.loads((out/('pair-'+current+'.json')).read_text())
        destination=out/current/image
        original=json.loads((out/current/'mm/filemap.c/original/prepared/entries.json').read_text())
        resolver=TargetBindings(tree/('inputs/'+image+'.vmlinux'),
            census=tree/'compiler/census-unit',ids=tree/'compiler/koperation-ids')
        bind(source['entries'],resolver,destination,codegen=tree/'compiler/bpf-codegen',
             original_entries=original,bind_pools=True,jobs=4)
        with file_lock(out/'pair.lock'):
            source=json.loads((out/('pair-'+current+'.json')).read_text())
            source.setdefault('packages',{'aot':source['files']})[image]=str(destination/'files.json')
            (out/('pair-'+current+'.json')).write_text(json.dumps(source,indent=2)+'\n')
            pair=json.loads((out/'pair.json').read_text());pair['versions'][current]=source
            (out/'pair.json').write_text(json.dumps(pair,indent=2)+'\n')
        result[current]=dict(image=image,files=str(destination/'files.json'),
            component_source_compilations=0,image_build=False)
    return result


def application_arm(args):
    import importlib
    from tools.eval.workloads.applications import runtime_dependencies
    from runtime.measure.native_trace import capture_start,capture_end
    from tools.toolchain import HOME
    case=importlib.import_module('tools.eval.workloads.application_cases')
    run=args.run or 'm10-high-frequency-'+args.image+'-'+args.arm
    out=args.tree/'raw/usecase-applications'/run;out.mkdir(parents=True,exist_ok=True)
    files={};pair=json.loads((args.out/'pair.json').read_text())
    for label in ('A','B'):
        version=pair['versions'][label]
        package=version['packages'][args.image]if'packages'in version else version['files']
        files.update({label+'/'+name:Path(path) for name,path in json.loads(Path(package).read_text()).items()})
    work=HERE/'high-frequency-20261123'
    files.update({'m10-controller.py':work/'controller.py','m10-probe.py':work/'probe.py','hold.sh':work/'hold.sh',
        'image-link':HOME/'llvm-bpf/bin/image-link','libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so',
        'usr/local/bin/trace-drain':HOME/'llvm-bpf/bin/trace-drain'})
    files.update(runtime_dependencies({k:v for k,v in files.items() if k.endswith('.so')},()))
    events=['sched/sched_process_fork','sched/sched_process_exit','workqueue/workqueue_queue_work',
        'workqueue/workqueue_execute_start','workqueue/workqueue_execute_end','timer/hrtimer_start',
        'timer/hrtimer_expire_entry','timer/hrtimer_expire_exit','timer/hrtimer_cancel',
        'bpf_trace/bpf_trace_printk']
    stats='''for source in "$trace_root"/per_cpu/cpu*/stats; do
 target=/output/trace-stats/@MOMENT@/${source#"$trace_root/"}
 /bin/busybox mkdir -p "${target%/*}"
 /bin/busybox cat "$source" > "$target"
done
'''
    setup='''set +e
trace_root=/sys/kernel/tracing
/bin/busybox mkdir -p "$trace_root"
[ -e "$trace_root/tracing_on" ] || /bin/busybox mount -t tracefs tracefs "$trace_root"
/bin/busybox gzip -1 < "$trace_root/trace" > /output/previous.trace.gz
'''+stats.replace('@MOMENT@','before')+capture_start(events,buffer_kb=32768,stream_prefix='witness',parallel=True)+'''
for side in selected peer; do
 group=nginx
 [ "$side" != peer ] || group=peer
 for tid in $(/bin/busybox cat /sys/fs/cgroup/case4-$group/cgroup.threads); do
  echo "M10V1 event=scope pid=$tid scope=$side" > "$trace_root/trace_marker"
 done
 (
 /bin/busybox sh -c 'echo 0 > "$1/cgroup.procs"; echo $$ > /output/$2-producer.pid; echo "M10V1 event=scope pid=$$ scope=$2" > /sys/kernel/tracing/trace_marker; exec /usr/bin/python3.12 -u /m10-probe.py --scope "$2" --seconds 3600 --interval-ms 1 --timer-ms 100' sh /sys/fs/cgroup/case4-$group "$side" | /bin/busybox gzip -1 > /output/$side-probe.jsonl.gz
 /bin/busybox touch /output/$side-probe.done
 ) &
done
echo "$trace_reader_pids" > /output/trace-reader-pids
'''
    setup_path=out/'setup-observation.sh';setup_path.write_text(setup)
    controller='''set +e
bb=/bin/busybox
trace_root=/sys/kernel/tracing
$bb mkdir -p /run /sys/fs/cgroup/stage-A /sys/fs/cgroup/stage-B
$bb mkfifo /run/release-A /run/release-B
/image-link --result /output/A.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-A /A/image.tsv -- $bb sh /hold.sh /output/A.ready /run/release-A > /output/A.load.log 2> /output/A.load.stderr &
first=$!
/image-link --result /output/B.tx.json --jit-metadata --cgroup /sys/fs/cgroup/stage-B /B/image.tsv -- $bb sh /hold.sh /output/B.ready /run/release-B > /output/B.load.log 2> /output/B.load.stderr &
second=$!
while [ ! -e /output/A.ready ] || [ ! -e /output/B.ready ]; do
 kill -0 "$first" 2>/dev/null && kill -0 "$second" 2>/dev/null || break
 $bb sleep 0.05
done
/usr/bin/python3.12 /m10-controller.py --library /libcomponent.so --a-plan /A/image.tsv --a-log /output/A.load.log --b-plan /B/image.tsv --b-log /output/B.load.log --cgroup /sys/fs/cgroup/case4-nginx --cycles @CYCLES@ --hold-ms 20 --fixed-seconds 80 > /output/policy.json 2> /output/policy.stderr
status=$?
echo "$status" > /output/policy.rc
$bb sleep 2
trace_reader_pids=$($bb cat /output/trace-reader-pids)
'''+capture_end('witness',streamed=True,parallel=True)+stats.replace('@MOMENT@','after')+'''
for side in selected peer; do
 kill "$($bb cat /output/$side-producer.pid)"
 while [ ! -e /output/$side-probe.done ]; do $bb sleep 0.05; done
done
kill -0 "$first" 2>/dev/null && echo release > /run/release-A
kill -0 "$second" 2>/dev/null && echo release > /run/release-B
wait "$first"; echo $? > /output/A.rc
wait "$second"; echo $? > /output/B.rc
exit "$status"
'''
    controller=setup+controller.replace('@CYCLES@','0' if args.arm=='fixed' else '2000')
    control_path=out/'controller.sh';control_path.write_text(controller)
    mapped=out/'controller-files.json';mapped.write_text(json.dumps({k:str(v) for k,v in files.items()},indent=2)+'\n')
    for path in (setup_path,control_path):subprocess.run(['sh','-n',path],check=True)
    argv=['--tree',str(args.tree),'--image',args.image,'--run',run,'--peer-services','--repeat-clients',
        '--guest-memory-mib','6144','--service-data-disk',str(args.service_data_disk or args.tree/'inputs/workloads/e4/disk.raw'),
        '--workload-controller',str(control_path),'--workload-files',str(mapped),'switch-run']
    return case.switch_workload(case.argument_parser().parse_args(argv),execute=not args.dry_run)


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('action',choices=['sources','produce','bind','run'])
    parser.add_argument('--image',choices=('native','aot'),default='native')
    parser.add_argument('--arm',choices=('fixed','switch'),default='switch')
    parser.add_argument('--run')
    parser.add_argument('--kernel',type=Path,default=ROOT/'kernel')
    parser.add_argument('--revision',default=REVISION)
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--service-data-disk',type=Path,help='existing ext4 workload device; defaults to the tree e4 fixture')
    parser.add_argument('--sources',type=Path,default=HERE/'high-frequency-20261123/versions')
    parser.add_argument('--label',choices=('A','B'),help='one independent producer job per version')
    parser.add_argument('--estimated-additional-gib',type=float,help='pre-job estimate from retained producer sizes')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.action=='run':
        application_arm(args)
        return
    if args.dry_run:
        print(json.dumps(dict(action=args.action,functions=FUNCTIONS,revision=args.revision,
            existing_producer='experiments/usecases/component-composition/versions.py:build',
            source_directory=str(args.sources),output=str(args.out),image_build=False,
            label=args.label,estimated_additional_gib=args.estimated_additional_gib,
            producer_would_run=args.action=='produce',producer_ran=False,compile_ran=False)))
        return
    result=(sources(args.kernel,args.revision,args.out)if args.action=='sources'else
            bind_image(args.tree,args.out,args.label,args.image)if args.action=='bind'else
            produce(args.tree,args.sources,args.out,args.label,args.estimated_additional_gib))
    print(json.dumps(result))


if __name__=='__main__':main()
