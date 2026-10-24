#!/usr/bin/env python3
"""One whole-image compiler/link census now, then one every twelve hours."""
import argparse,fcntl,gzip,json,os,select,signal,subprocess,sys,threading,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'experiments/wk-whole-kernel';CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT))
DEFAULT_IMAGE=ROOT/'.build/wk-link-image/image'
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def execute(argv,raw,label,state):
    from tools.whole_image.scratch_space import ROOT as scratch_root, allocated, CAP_BYTES, RESERVE_BYTES
    argv=list(map(str,argv));start=time.time();packed(raw/(label+'-command.json.gz'),dict(argv=argv,started_at=start))
    with gzip.open(raw/(label+'.log.gz'),'wb')as log:
        temporary=scratch_root/'tmp';temporary.mkdir(parents=True,exist_ok=True)
        child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,TMPDIR=str(temporary),EBPFOS_WK_CACHE_POLICY='terminal',EBPFOS_WK_SCRATCH_ROOT=str(scratch_root)))
        state.update(child_pid=child.pid,child_argv=argv);save(state)
        checked=0
        while child.poll() is None:
            if time.monotonic()-checked>5:
                used=allocated();checked=time.monotonic()
                state.update(scratch_allocated_bytes=used,external_scratch_bytes=used,scratch_cap_bytes=CAP_BYTES);save(state)
                if used>=CAP_BYTES-RESERVE_BYTES:
                    packed(raw/(label+'-scratch-stop.json.gz'),dict(allocated_bytes=used,cap_bytes=CAP_BYTES,reserve_bytes=RESERVE_BYTES,compiler_or_verifier_failure=False))
                    os.killpg(child.pid,signal.SIGTERM)
                    try:child.wait(timeout=5)
                    except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL)
                    break
            if select.select([child.stdout],[],[],1)[0]:
                block=os.read(child.stdout.fileno(),65536)
                if block:log.write(block);log.flush()
                if label=='source':
                    for line in block.splitlines():
                        if line.startswith(b'run '):state['source_run']=line.decode().split()[1].rstrip(';');save(state)
        remainder=child.stdout.read()
        if remainder:log.write(remainder)
        child.stdout.close()
        code=child.wait()
    packed(raw/(label+'-exit.json.gz'),dict(returncode=code,elapsed_seconds=time.time()-start));return code
STATE=ROOT/'.build/wk-whole-kernel/link-census-current.json'
def save(state):STATE.write_text(json.dumps(state,indent=2)+'\n')
def active(pid):
    try:return Path('/proc',str(pid),'stat').read_text().rsplit(')',1)[1].split()[0]not in {'Z','X'}
    except FileNotFoundError:return False
def retain(state):
    from tools.whole_image.retain_link_inputs import capture
    worker=threading.Thread(target=capture,args=(Path(state['source_run']),ROOT/state['raw']/'source-inputs'),daemon=True)
    worker.start();return worker
def entries(args,state):
    from tools.whole_image.scratch_space import place
    stamp=Path(state['raw']).name.removeprefix('wk-link-census-');raw=ROOT/state['raw'];out=ROOT/state['report']
    place(ROOT/'.build/wk-whole-kernel'/('link-'+stamp))
    state['phase']='whole-image entry preparation and KVM link checks';save(state)
    code=execute([sys.executable,CODE/'link_entries.py','--source-run',state['source_run'],'--kernel-build',args.kernel_build,'--work',ROOT/'.build/wk-whole-kernel'/('link-'+stamp),'--out',raw/'entries','--report',out,'--jobs',args.jobs],raw,'entries',state)
    state.update(phase='completed'if not code else'entry controller failed; raw retained',returncode=code,completed_at=time.time(),next_run_at=state['started_at']+args.interval_seconds);save(state);packed(raw/'census-exit.json.gz',state)
    return state
def recover(args):
    state=json.loads(STATE.read_text());pid=state['child_pid'];raw=ROOT/state['raw']
    if 'image_build'in state:args.kernel_build=Path(state['image_build'])
    if active(state['pid']):raise RuntimeError('recorded supervisor is still running')
    # Preserve the existing worker's pipe before it next prints. The old
    # supervisor owned the read endpoint; opening this fd restores a reader.
    fd=os.open(f'/proc/{pid}/fd/1',os.O_RDONLY|os.O_NONBLOCK)if active(pid)else None
    state.update(pid=os.getpid(),recovered_at=time.time(),recovered_child_pid=pid);save(state)
    worker=retain(state)if state.get('cache_policy')!='terminal'else None
    with gzip.open(raw/'source-recovered.log.gz','wb')as log:
        if fd is not None:
            try:
                while active(pid):
                    if select.select([fd],[],[],1)[0]:
                        block=os.read(fd,65536)
                        if block:log.write(block);log.flush()
                        else:time.sleep(.1)
            finally:os.close(fd)
    source=Path(state['source_run'])
    # No exit status can be recovered for an orphan. Require its actual
    # complete per-function results and summary before attempting entries.
    if not(source/'per-function.jsonl.gz').exists()or not(source/'summary.json.gz').exists():
        if (source/'compiler-checkpoint.json.gz').exists():
            state['phase']='resuming completed compilation and interrupted load preparation';save(state)
            label='source-resume-'+datetime.now(timezone.utc).strftime('%H%M%S')
            code=execute([sys.executable,HERE/'run.py','--resume',source,'--kernel-build',args.kernel_build,'--jobs',args.jobs,'--load-jobs',args.jobs,'--guest-jobs',args.guest_jobs,'--batch-size',32,'--retain-build'],raw,label,state)
            if not code:return entries(args,state)
        state.update(phase='recovered source exited without complete results; checkpoint retained',returncode=2);save(state);return state
    if worker is not None:worker.join(timeout=30)
    if worker is not None and not(raw/'source-inputs/complete.json.gz').exists():
        state.update(phase='generated source inputs incomplete; checkpoint retained',returncode=2);save(state);return state
    packed(raw/'source-recovery.json.gz',dict(exit_status='unavailable: orphaned worker',complete_results=True,canonical_inputs_copied=0))
    return entries(args,state)
def cycle(args):
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-link-census-'+stamp);raw.mkdir();out=HERE/'link-census'/stamp;out.mkdir();state=dict(pid=os.getpid(),started_at=time.time(),raw=str(raw.relative_to(ROOT)),report=str(out.relative_to(ROOT)),phase='current compiler whole-image source census',total=20965,interval_seconds=args.interval_seconds,compiler_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),image_build=str(args.kernel_build.resolve()),canonical_inputs_copied=0,cache_policy='terminal',external_scratch_bytes=0);save(state);packed(raw/'launch.json.gz',state)
    (out/'analysis.md').write_text(f"The current-compiler whole-image link census is running over all 20,965 canonical source functions. Compilation and stock admission precede the shared entry compiler and real KVM link/restore checks; no pending function counts as a new link. The last published verified-link count remains 3,707 (2026-10-19); V's whole-image native relinkability remains unmeasured. Actual image: `{args.kernel_build}`; limits unchanged. Raw: `{state['raw']}/`. One supervisor serializes complete runs every {args.interval_seconds/3600:g} hours; canonical IR, BTF and images are borrowed in place. [CSV](results.csv).\n")
    (out/'results.csv').write_text('metric,value\ntotal_originals,20965\ncompiled,pending\nverified_linked,pending\nprior_verified_linked,3707\nprior_census_date,2026-10-19\nnative_relinkable,unmeasured\ncanonical_inputs_copied,0\n')
    source=[sys.executable,HERE/'run.py','--kernel-build',args.kernel_build,'--jobs',args.jobs,'--load-jobs',args.jobs,'--guest-jobs',args.guest_jobs,'--batch-size',32,'--retain-build']
    code=execute(source,raw,'source',state)
    if code:state.update(phase='source controller failed; raw retained',returncode=code);save(state);return state
    return entries(args,state)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kernel-build',type=Path,default=DEFAULT_IMAGE);p.add_argument('--jobs',type=int,default=int(subprocess.check_output(['nproc'],text=True).strip()));p.add_argument('--guest-jobs',type=int,default=4);p.add_argument('--interval-seconds',type=float,default=43200);p.add_argument('--once',action='store_true');p.add_argument('--resume',action='store_true',help='adopt the recorded orphan worker without recompiling');p.add_argument('--detach',action='store_true',help='keep the supervisor alive after the launching session ends');a=p.parse_args();STATE.parent.mkdir(parents=True,exist_ok=True);(STATE.parent/'tmp').mkdir(exist_ok=True)
    if a.detach:
        with(STATE.parent/'link-census-supervisor.log').open('ab')as log:
            child=subprocess.Popen([sys.executable,__file__,*[arg for arg in sys.argv[1:]if arg!='--detach']],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
        print(json.dumps(dict(supervisor_pid=child.pid,state=str(STATE))));return 0
    with(STATE.parent/'link-census-supervisor.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('A whole-image link supervisor already owns the census')
        while True:
            state=recover(a)if a.resume else cycle(a);a.resume=False
            if a.once:return state.get('returncode',1)
            target=state.get('next_run_at',state['started_at']+a.interval_seconds)
            while time.time()<target:time.sleep(min(30,target-time.time()))
if __name__=='__main__':raise SystemExit(main())
