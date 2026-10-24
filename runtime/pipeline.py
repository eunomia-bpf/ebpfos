#!/usr/bin/env python3
"""Owned scoped KVM transport for a complete component and separate native arm."""
import argparse,shlex,base64,gzip,hashlib,io,json,shutil,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from kvm_guest import GuestProcess

def packed(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))

def write_serial_artifact(stream,payload,*,binary=False):
    """Send a control-plane artifact; binary needs -monitor none -serial stdio."""
    framed=('WK_OBJECT '+str(len(payload))+'\n').encode()+(payload if binary else payload.hex().encode())+b'\n'
    remaining=memoryview(framed)
    while remaining:
        written=stream.write(remaining)
        if not written:raise OSError('Incomplete artifact delivery')
        remaining=remaining[written:]
    stream.flush()


def isolated_launch(script,status='/output/launch.rc'):
    """Keep a command's exit/errexit/exec out of PID1, then export its failure."""
    target=shlex.quote(str(status))
    return '(\n'+script+'\n)\nrt_launch_result=$?\n'+f'''if [ "$rt_launch_result" -ne 0 ] || [ ! -f {target} ]; then
 /bin/busybox echo "$rt_launch_result" > {target}
fi
'''


def guest_export(directory='/output',archive='/tmp/rt-component-output.tar.gz'):
    """Keep archiver diagnostics outside the encoded evidence frame."""
    target=shlex.quote(str(archive));errors=shlex.quote(str(archive)+'.stderr')
    return f'''(
 set -o pipefail
 /bin/busybox tar -cf - -C {shlex.quote(str(directory))} . 2>{errors} | /bin/busybox gzip -c > {target}
)
rt_archive_result=$?
/bin/busybox cat {errors}
if [ "$rt_archive_result" -ne 0 ]; then
 echo RT_COMPONENT_ARCHIVE_ERROR "$rt_archive_result"
fi
echo RT_COMPONENT_RESULTS_BEGIN
/bin/busybox base64 {target}
echo RT_COMPONENT_RESULTS_END
'''


def guest(work,out,image,files,launch,label,*,memory_mib=2048,extra_qemu_args=(),timeout_seconds=1800,retire_staging=False,on_serial=None):
    fs=work/(label+'-guest/fs');fs.mkdir(parents=True)
    for name in ['bin','dev','proc','sys','output','trace','tmp']:(fs/name).mkdir()
    shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
    for name,source in files.items():
        shutil.copyfile(source,fs/name);(fs/name).chmod(0o755)
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox dmesg -n 1
# TSC calibration may still be completing when PID1 starts.
attempt=0
while [ "$attempt" -lt 60 ]; do
 current=$(/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource)
 [ "$current" = tsc ] && break
 attempt=$((attempt + 1))
 /bin/busybox sleep 1
done
/bin/busybox echo "$attempt" > /output/clock-wait-seconds
/bin/busybox cat /proc/cmdline > /output/cmdline
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-before
current=$(/bin/busybox cat /output/clock-before)
if [ "$current" = tsc ]; then
'''+isolated_launch(launch)+'''
else
 /bin/busybox echo "controller skipped: clocksource $current" > /output/clock-not-ready
fi
/bin/busybox cat /sys/devices/system/clocksource/clocksource0/current_clocksource > /output/clock-after
/bin/busybox dmesg > /output/kernel.log
/bin/busybox cat /proc/cpuinfo > /output/cpuinfo
/bin/busybox cat /proc/version > /output/version
'''+guest_export()+'''
echo RT_COMPONENT_COMPLETE
/bin/busybox sleep 1
/bin/busybox poweroff -f
''');(fs/'init').chmod(0o755)
    listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
    archive=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,input=listing,capture_output=True,check=True)
    initrd=fs.parent/'initramfs.gz';packed(initrd,archive.stdout)
    # Both arms use the same explicit clock contract. Check actual before/after
    # readbacks as well; forcing a clock is not a cross-CPU synchronization proof.
    args=['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m',str(memory_mib),'-kernel',str(image),'-initrd',str(initrd),'-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init','-nographic','-no-reboot']
    args.extend(map(str,extra_qemu_args))
    packed(out/(label+'-command.json.gz'),json.dumps(dict(argv=args,image_sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode())
    serial=fs.parent/'serial.log'
    with serial.open('wb') as stream:
        process=GuestProcess(args,timeout=timeout_seconds,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.PIPE if on_serial else None);start=time.monotonic();serial_offset=0
        try:
            while process.poll() is None and time.monotonic()-start<timeout_seconds:
                with serial.open('rb') as source:
                    if on_serial:
                        source.seek(serial_offset);new=source.read();serial_offset=source.tell()
                    source.seek(max(0,serial.stat().st_size-8192));tail=source.read()
                if on_serial and new:on_serial(process,new)
                if b'RT_COMPONENT_COMPLETE' in tail:break
                if b'Oops:' in tail or b'Kernel panic' in tail:break
                time.sleep(.5)
            process.shutdown(grace=5)
        finally:
            if process.poll() is None:process.kill();process.wait(timeout=10)
            if process.stdin:process.stdin.close()
            # Callback failure must retain the real guest transcript as well.
            packed(out/(label+'-serial.log.gz'),serial.read_bytes())
    body=serial.read_bytes();packed(out/(label+'-serial.log.gz'),body)
    if b'RT_COMPONENT_COMPLETE' not in body:raise RuntimeError(label+' guest incomplete')
    data=base64.b64decode(b''.join(body.split(b'RT_COMPONENT_RESULTS_BEGIN',1)[1].split(b'RT_COMPONENT_RESULTS_END',1)[0].split()),validate=True)
    (out/(label+'-output.tar.gz')).write_bytes(data)
    if b'\nRT_COMPONENT_ARCHIVE_ERROR 'in body:
        raise RuntimeError(label+' guest output archive failed; raw serial/archive retained')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
        for member in archive:
            if member.isfile():packed(out/label/(member.name.removeprefix('./')+'.gz'),archive.extractfile(member).read())
    kernel=gzip.decompress((out/label/'kernel.log.gz').read_bytes())
    if b'Oops:' in kernel or b'Kernel panic' in kernel:raise RuntimeError(label+' kernel fault')
    clocks=[gzip.decompress((out/label/(name+'.gz')).read_bytes()).strip().decode() for name in ['clock-before','clock-after']]
    if clocks!=['tsc','tsc']:raise RuntimeError(label+' did not retain TSC: '+str(clocks))
    if retire_staging:
        # Raw serial/output receipts and original input files remain in out
        # and files. These are duplicate, rebuildable guest launch inputs.
        shutil.rmtree(fs)
        initrd.unlink()
        serial.unlink()


def dispatch(module,arguments):
    import importlib
    previous=sys.argv
    try:
        sys.argv=[module,*arguments]
        importlib.import_module(module).main()
    finally:sys.argv=previous


def stage_native_oracles(work,out,files,sessions):
    """Feed actual separate-native output bytes to the cold exec comparator."""
    if gzip.decompress((out/'native/launch.rc.gz').read_bytes()).strip()!=b'0':
        raise RuntimeError('native oracle launch failed')
    for i in range(len(sessions)):
        target=work/f'commands-{i}.jsonl'
        commands=[json.loads(line)for line in target.read_text().splitlines()if line.strip()]
        for j,command in enumerate(commands):
            if 'native_stdout'not in command:continue
            reference=command.pop('native_stdout')
            if command.get('op')!='exec'or not isinstance(reference,str)or 'expected_stdout'in command:
                raise ValueError('native_stdout requires synchronous exec and one oracle')
            relative=Path(reference)
            if relative.is_absolute()or '..'in relative.parts:
                raise ValueError('native_stdout must name an exported native output')
            payload=gzip.decompress((out/'native'/(reference+'.gz')).read_bytes())
            name=f'native-oracle-{i}-{j}';oracle=work/name;oracle.write_bytes(payload);files[name]=oracle
            command['expected_stdout']='/'+name
            packed(out/(name+'.gz'),payload)
        target.write_text(''.join(json.dumps(command)+'\n'for command in commands))
        packed(out/f'session-{i}-requests.jsonl.gz',target.read_bytes())


def run_plan(arguments):
    parser=argparse.ArgumentParser(description="Run named global or caller-task sessions, then compare declared workload outputs with a separate native boot.")
    for name in ['plan','work','out']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--guest-jobs',type=int,choices=[1,2],default=2,help='parallel independent native/compiled boots; compare only after both finish')
    a=parser.parse_args(arguments);plan=json.loads(a.plan.read_text());base=a.plan.resolve().parent
    def path(value):return (base/value).resolve()
    work=a.work.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError('named run output already contains evidence: '+str(out))
    work.mkdir(parents=True,exist_ok=True)
    files={name:path(value)for name,value in plan.get('files',{}).items()}
    sessions=plan.get('sessions',[])
    for job in sessions:
        if job.get('scope','global')not in ['global','task']:raise ValueError('scope must be global or task')
    from runtime.catalogs import stage_sessions
    stage_sessions(sessions,base,work,files)
    from runtime.nested_sessions import stage_nested_sessions
    stage_nested_sessions(plan,files,out)
    has_oracle=any('native_stdout'in json.loads(line)for i in range(len(sessions))for line in (work/f'commands-{i}.jsonl').read_text().splitlines()if line.strip())
    for i in range(len(sessions)):
        packed(out/f'session-{i}-requests.jsonl.gz',(work/f'commands-{i}.jsonl').read_bytes())
    def launch(arm):
        lines=['/bin/busybox --install -s /bin','mkdir -p /tmp']
        if arm=='native':lines+=[plan['native']]
        elif sessions:
            pids=[];lines+=['session_failed=0']
            for i,job in enumerate(sessions):
                directory=f'/output/session-{i}';scope=job.get('scope','global');manager=plan['task_manager']if scope=='task'else plan['manager']
                prefix=job.get('environment','')
                lines += [f'mkdir -p {directory}',f'{prefix} /{plan["controller"]} {job["_guest_catalog"]} /{manager} commands /commands-{i}.jsonl {directory} {scope} > {directory}/commands.jsonl 2> {directory}/stderr &',f'p{i}=$!'];pids.append(i)
            for i in pids:lines += [f'wait "$p{i}"; result=$?',f'echo "$result" > /output/session-{i}/rc',f'[ "$result" -eq 0 ] || session_failed=1']
        else:lines += [plan['compiled']]
        lines += ['echo "$session_failed" > /output/launch.rc']if arm=='compiled'and sessions else ['echo $? > /output/launch.rc']
        script='\n'.join(lines)+'\n'
        prefix=plan.get('launch_prefix')
        if prefix is not None:
            if not isinstance(prefix,list)or not prefix or not all(isinstance(v,str)for v in prefix):
                raise ValueError('launch_prefix must be a nonempty argv list')
            script=shlex.join([*prefix,'/bin/busybox','sh','-c',script])+'\n'
        return script
    packed(out/'plan.json.gz',json.dumps(plan).encode())
    def run_arm(arm):
        if arm=='compiled'and has_oracle:stage_native_oracles(work,out,files,sessions)
        guest(work,out,path(plan['image']),files,launch(arm),arm,memory_mib=plan.get('memory_mib',2048),timeout_seconds=plan.get('timeout_seconds',600),retire_staging=True)
    from runtime.guest_pool import run_guests
    # Native-derived oracles are a real dependency; independent plans retain concurrency.
    run_guests(['native','compiled'],run_arm,jobs=1 if has_oracle else a.guest_jobs,receipt=out/'guest-throughput.json.gz')
    check_plan(plan,out)


def check_plan(plan,out):
    sessions=plan.get('sessions',[])
    for arm in ['native','compiled']:
        if gzip.decompress((out/arm/'launch.rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError(arm+' launch failed')
    for i,session in enumerate(sessions):
        if gzip.decompress((out/'compiled'/f'session-{i}/rc.gz').read_bytes()).strip()!=b'0':raise RuntimeError('session failed: '+str(i))
        results=[json.loads(line)for line in gzip.decompress((out/'compiled'/f'session-{i}/commands.jsonl.gz').read_bytes()).decode().splitlines()]
        # Read the actual staged requests, so replay does not depend on a
        # retired build tree and publication cannot escape history checking.
        request_file=out/f'session-{i}-requests.jsonl.gz'
        if request_file.is_file():requests=gzip.decompress(request_file.read_bytes()).decode()
        else:
            raise RuntimeError('missing staged named requests: '+str(request_file))
        commands=[json.loads(line)for line in requests.splitlines()if line.strip()]
        expected=session.get('expect',[])
        for index,rule in enumerate(expected):
            if 'errno'in rule:commands[index]['expect_errno']=rule['errno']
            if 'recovery_pending'in rule:commands[index]['expect_recovery_pending']=rule['recovery_pending']
        # Recompute cold comparisons from the actual exported oracle/output bytes.
        # A controller flag alone cannot establish that its workload matched.
        for index,(command,result)in enumerate(zip(commands,results)):
            name=f'native-oracle-{i}-{index}'
            if command.get('expected_stdout')!='/'+name or not result.get('pid'):continue
            stdout=result.get('stdout','')
            if not stdout.startswith('/output/'):raise RuntimeError('oracle workload stdout was not exported')
            expected_bytes=gzip.decompress((out/(name+'.gz')).read_bytes())
            actual_bytes=gzip.decompress((out/'compiled'/(stdout.removeprefix('/output/')+'.gz')).read_bytes())
            actual=dict(checked=True,equal=actual_bytes==expected_bytes,expected_bytes=len(expected_bytes),actual_bytes=len(actual_bytes))
            if result.get('differential')!=actual:raise RuntimeError('workload differential differs from exported bytes')
        from runtime.transactions import check_replies
        receipt=check_replies(commands,results,require_bindings=True,scope=session.get("scope","global"))
        packed(out/f'session-{i}-transactions.json.gz',json.dumps(receipt).encode())
        for index,rule in enumerate(expected):
            row=results[index]
            for key,value in rule.items():
                got=len(row.get('active',[]))if key=='active_count'else row.get(key)
                if got!=value:raise RuntimeError(f'session {i} command {index}: {key}={got}, expected {value}')
    from runtime.nested_sessions import check_nested_sessions
    check_nested_sessions(plan,out)
    comparisons=[]
    for item in plan.get('compare',[]):
        def payload(arm,key):return gzip.decompress((out/arm/(item[key]+'.gz')).read_bytes())
        native=payload('native','native');compiled=payload('compiled','compiled')
        comparisons.append(dict(native=item['native'],compiled=item['compiled'],equal=native==compiled,native_sha256=hashlib.sha256(native).hexdigest(),compiled_sha256=hashlib.sha256(compiled).hexdigest()))
    packed(out/'differential.json.gz',json.dumps(comparisons).encode())
    bad=[r for r in comparisons if not r['equal']]
    import csv
    for rule in plan.get('table_checks',[]):
        data=gzip.decompress((out/rule['arm']/(rule['file']+'.gz')).read_bytes()).decode()
        rows=list(csv.DictReader(data.splitlines()))
        if not rows:raise RuntimeError('empty check table: '+rule['file'])
        for row in rows:
            for key,value in rule['equals'].items():
                if row.get(key)!=str(value):raise RuntimeError('failed table check: '+rule['file']+' '+str(row))
    for rule in plan.get('compare_tables',[]):
        def rows(arm):
            data=gzip.decompress((out/arm/(rule['file']+'.gz')).read_bytes()).decode()
            return [tuple(row[key]for key in rule['columns'])for row in csv.DictReader(data.splitlines())if row.get('kind')not in rule.get('exclude_kinds',[])]
        if rows('native')!=rows('compiled'):raise RuntimeError('table differential: '+rule['file'])
    if bad:raise RuntimeError('differential mismatch: '+str(bad))
    print(json.dumps(dict(sessions=len(sessions),differentials=len(comparisons),failed=len(bad))),flush=True)


def admit(arguments):
    p=argparse.ArgumentParser(description='Scoped admission only; no execution credit.')
    for name in ['work','out','image','object','loader','fields']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(arguments);out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);work=a.work.resolve();work.mkdir(parents=True,exist_ok=True)
    files={'component.o':a.object.resolve(),'loader':a.loader.resolve(),'fields.tsv':a.fields.resolve()}
    guest(work,out,a.image.resolve(),files,'/bin/busybox taskset -c 0 /loader /component.o /output/component /fields.tsv > /output/loader.log 2>&1\necho $? > /output/loader.rc\n','preflight')


def main(arguments=None):
    arguments=list(sys.argv[1:]if arguments is None else arguments)
    if arguments and arguments[0]=='imports':
        return dispatch('runtime.imports',arguments[1:])
    if arguments and arguments[0]=='plan-native-imports':
        return dispatch('runtime.native_imports',arguments[1:])
    commands={'global-file-check':('runtime.global_file_check',None),'check-native-scale':('runtime.native_scale',None),'scheduler-policy':('runtime.scheduler_policy',None),'scheduler-effects':('runtime.scheduler_effects',None),'file-trials':('runtime.file_trials',None),'check-native-objects':('runtime.native_object_check',None),'check-native-unit':('runtime.native_unit_check',None),'check-object-views':('runtime.object_check',None),'report-native':('runtime.native_report',None),'check-task-transition':('runtime.task_transition',None),'check-task-revocation':('runtime.task_revocation',None),'native-build':('runtime.native_build',None),'object-link':('runtime.object_link',None),'native-link':('runtime.native_link',None),'link-units':('runtime.link_units',None),'compatibility':('runtime.compatibility',None),'report-task':('runtime.task_cohort',None),'image':('build_image',None),'report-batch':('runtime.batch_report',None),'intake':('ondemand_intake',None),'source':('runtime.source',None),'compile':('ondemand_prepare',None),'batch':('runtime.batch',None),'build':('entry_build',None),'prepare':('ondemand_prepare',None),'measure':('runtime.measure',None)}
    if not arguments or arguments[0]in ['-h','--help']:
        print('usage: python3 tools/rt.py {global-file-check,check-native-scale,scheduler-policy,scheduler-effects,file-trials,check-native-objects,check-native-unit,object-link,link-units,native-build,native-link,report-native,check-task-transition,check-task-revocation,compatibility,image,report-task,intake,source,compile,prepare,build,run,check,batch,report-batch,admit,measure} ...\nglobal-file-check: source-check a real global update alongside an independent file-object version in KVM\nscheduler-policy: source-check a declared syscall policy and measure native or stock-verified versions in KVM\nscheduler-effects: retain source refusals before building a scheduler policy version\nfile-trials: isolate real application I/O errors through source-built file operations in KVM\ncheck-native-objects: compare source-built file-operation modules, leases and call costs in KVM\ncheck-native-scale: measure image-sized native journal fixtures and paired stop controls in KVM\ncheck-native-unit: run Linux source changes, inline callers and native module retirement in KVM\nobject-link: selected object views; explicit native/verified comparisons; protected admission remains incomplete\nlink-units: prepare native definitions and inline copies from source and image debug information\nnative-build: compile changed C entries into an ordinary native module with the saved Linux build command\nnative-link: trusted native comparisons through the journal; protected mode refuses native bodies\nreport-native: extract native journal controls and retained KVM timings\ncheck-task-transition: check deferred whole-task view publication and rollback in KVM\ncheck-task-revocation: exercise task-local revocation and code retirement through named KVM sessions\ncompatibility: compare shared-state source effects across supplied co-running versions; no verification required\nimage: rebuild landed L1 support and its native header dependency closure\nintake: materialize explicit verified offers for the shared compile/link stages\nsource: lower and verify an explicit original-source list, then prepare and run named entries\ncompile/prepare: compile an explicit retained-source manifest for entry admission\nrun: named global/task JSON-lines sessions and separate native differential\nmeasure: build/run/report matched workloads through the named service\nbatch: snapshot compatibility front end to the same named service (use --interface named)')
        return
    command,*rest=arguments
    sys.path.insert(0,str(ROOT/'experiments/rt-live'))
    if command=='run':return run_plan(rest)
    if command=='check':
        parser=argparse.ArgumentParser(description='Recheck exported KVM outputs without rerunning.')
        parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
        a=parser.parse_args(rest);return check_plan(json.loads(a.plan.read_text()),a.out)
    if command=='admit':return admit(rest)
    if command in commands:return dispatch(commands[command][0],rest)
    raise SystemExit('unknown runtime stage: '+command)

if __name__=='__main__':main()
