"""One whole-image compiler/link census now, then one every twelve hours."""
import argparse,csv,fcntl,gzip,json,os,re,select,signal,subprocess,sys,threading,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=ROOT/'experiments/wk-whole-kernel';CODE=Path(__file__).resolve().parent
sys.path.insert(0,str(CODE));sys.path.insert(0,str(ROOT))
DEFAULT_IMAGE=ROOT/'.build/wk-link-image/image'
from tools.eval.cli import command as evaluation_command

def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
class SourceProgress:
    """Source admission is progress, never the in-place link headline."""
    def __init__(self,state):self.state=state;self.pending=b''
    def feed(self,block,final=False):
        lines=(self.pending+block).split(b'\n');self.pending=b''if final else lines.pop()
        changed=False
        for line in lines:
            values={}
            if line.startswith(b'run '):values['source_run']=line.decode().split()[1].rstrip(';')
            if match:=re.fullmatch(rb'compiled attempts (\d+)/(\d+); emitted (\d+)',line):
                values.update(phase='source compilation',source_compile_attempts=int(match[1]),source_compile_total=int(match[2]),source_emitted_units=int(match[3]))
            if match:=re.fullmatch(rb'load preparation (\d+)/(\d+)',line):
                values.update(phase='source load preparation',source_load_prepared=int(match[1]),source_preparation_total=int(match[2]))
            if match:=re.fullmatch(rb'retry (\d+) killed/timed-out preparations with the saved compiler',line):
                values.update(phase='source preparation resource retries',source_resource_retries=int(match[1]))
            if match:=re.fullmatch(rb'compiled (\d+); stock-load candidates (\d+)',line):
                values.update(phase='source global verification in KVM',source_compiled_units=int(match[1]),source_load_candidates=int(match[2]))
            if match:=re.fullmatch(rb'stock verdict cache: (\d+) reused; (\d+) need KVM',line):
                values.update(phase='source global verification in KVM',source_verdicts_reused=int(match[1]),source_need_kvm=int(match[2]))
            if match:=re.fullmatch(rb'KVM batch complete; admitted (\d+)',line):
                values.update(phase='source global verification in KVM',source_admitted_programs=int(match[1]))
            if values:self.state.update(values,progress_observed_at=time.time());changed=True
        return changed
def child_started(state,pid,argv=None):
    if 'returncode'in state:state['previous_returncode']=state.pop('returncode')
    state.pop('child_returncode',None)
    state.update(child_pid=pid,child_running=active(pid),child_observed_at=time.time())
    if argv is not None:state['child_argv']=argv
    save(state)
def execute(argv,raw,label,state):
    from tools.eval.whole_image.scratch_space import ROOT as scratch_root, allocated, CAP_BYTES, RESERVE_BYTES
    argv=list(map(str,argv));start=time.time();packed(raw/(label+'-command.json.gz'),dict(argv=argv,started_at=start))
    with gzip.open(raw/(label+'.log.gz'),'wb')as log:
        temporary=scratch_root/'tmp';temporary.mkdir(parents=True,exist_ok=True)
        pythonpath=str(ROOT)+(os.pathsep+os.environ['PYTHONPATH']if os.environ.get('PYTHONPATH')else'')
        child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,env=dict(os.environ,PYTHONPATH=pythonpath,TMPDIR=str(temporary),EBPFOS_WK_CACHE_POLICY='terminal',EBPFOS_WK_SCRATCH_ROOT=str(scratch_root)))
        child_started(state,child.pid,argv)
        progress=SourceProgress(state)if label.startswith('source')else None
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
                if progress is not None and progress.feed(block):save(state)
        remainder=child.stdout.read()
        if remainder:log.write(remainder)
        if progress is not None and progress.feed(remainder,final=True):save(state)
        child.stdout.close()
        code=child.wait()
        state.update(child_running=False,child_returncode=code);save(state)
    packed(raw/(label+'-exit.json.gz'),dict(returncode=code,elapsed_seconds=time.time()-start));return code
STATE=ROOT/'.build/wk-whole-kernel/link-census-current.json'
def save(state):
    temporary=STATE.with_name(STATE.name+'.'+str(os.getpid())+'.tmp')
    temporary.write_text(json.dumps(state,indent=2)+'\n');temporary.replace(STATE)
def active(pid):
    try:return Path('/proc',str(pid),'stat').read_text().rsplit(')',1)[1].split()[0]not in {'Z','X'}
    except FileNotFoundError:return False
def retain(state):
    from tools.eval.whole_image.retain_link_inputs import capture
    worker=threading.Thread(target=capture,args=(Path(state['source_run']),ROOT/state['raw']/'source-inputs'),daemon=True)
    worker.start();return worker
def entries(args,state):
    from tools.eval.whole_image.scratch_space import place
    stamp=Path(state['raw']).name.removeprefix('wk-link-census-');raw=ROOT/state['raw'];out=ROOT/state['report']
    place(ROOT/'.build/wk-whole-kernel'/('link-'+stamp))
    state['phase']='whole-image entry preparation and KVM link checks';save(state)
    code=execute([*evaluation_command(CODE/'link_entries.py'),'--source-run',state['source_run'],'--kernel-build',args.kernel_build,'--work',ROOT/'.build/wk-whole-kernel'/('link-'+stamp),'--out',raw/'entries','--report',out,'--jobs',args.jobs],raw,'entries',state)
    state.update(phase='completed'if not code else'entry controller failed; raw retained',returncode=code,completed_at=time.time(),next_run_at=state['started_at']+args.interval_seconds);save(state);packed(raw/'census-exit.json.gz',state)
    return state
def recover(args):
    state=json.loads(STATE.read_text());raw=ROOT/state['raw']
    if 'image_build'in state:args.kernel_build=Path(state['image_build'])
    if active(state['pid']):raise RuntimeError('recorded supervisor is still running')
    if state.get('returncode')==0 and state.get('next_run_at')and not state.get('child_running'):
        state.update(pid=os.getpid(),phase='waiting for next scheduled census');save(state);return state
    pid=state['child_pid']
    # Preserve the existing worker's pipe before it next prints. The old
    # supervisor owned the read endpoint; opening this fd restores a reader.
    fd=os.open(f'/proc/{pid}/fd/1',os.O_RDONLY|os.O_NONBLOCK)if active(pid)else None
    state.update(pid=os.getpid(),recovered_at=time.time(),recovered_child_pid=pid)
    if fd is not None:state['phase']='following existing source worker'
    child_started(state,pid)
    progress=SourceProgress(state)
    prior=max(raw.glob('source*.log.gz'),key=lambda path:path.stat().st_mtime,default=None)
    if prior is not None:
        try:
            with gzip.open(prior,'rb')as saved:
                while block:=saved.read(65536):progress.feed(block)
        except EOFError:pass # A lost reader can leave the old gzip trailer incomplete.
        progress.feed(b'',final=True);save(state)
    worker=retain(state)if state.get('cache_policy')!='terminal'else None
    label='source-recovered-'+datetime.now(timezone.utc).strftime('%H%M%S')+'-'+str(os.getpid())
    scratch_stopped=False
    with gzip.open(raw/(label+'.log.gz'),'wb')as log:
        if fd is not None:
            from tools.eval.whole_image.scratch_space import allocated,CAP_BYTES,RESERVE_BYTES
            checked=0
            try:
                while active(pid):
                    if time.monotonic()-checked>5:
                        used=allocated();checked=time.monotonic()
                        state.update(scratch_allocated_bytes=used,external_scratch_bytes=used,scratch_cap_bytes=CAP_BYTES);save(state)
                        if used>=CAP_BYTES-RESERVE_BYTES:
                            packed(raw/(label+'-scratch-stop.json.gz'),dict(allocated_bytes=used,cap_bytes=CAP_BYTES,reserve_bytes=RESERVE_BYTES,compiler_or_verifier_failure=False))
                            os.killpg(pid,signal.SIGTERM);scratch_stopped=True
                            deadline=time.monotonic()+5
                            while active(pid)and time.monotonic()<deadline:time.sleep(.1)
                            if active(pid):os.killpg(pid,signal.SIGKILL)
                            break
                    if select.select([fd],[],[],1)[0]:
                        block=os.read(fd,65536)
                        if block:
                            log.write(block);log.flush()
                            if progress.feed(block):save(state)
                        else:time.sleep(.1)
                while select.select([fd],[],[],0)[0]:
                    block=os.read(fd,65536)
                    if not block:break
                    log.write(block)
                    progress.feed(block)
                progress.feed(b'',final=True);state['child_running']=False;save(state)
            finally:os.close(fd)
    if scratch_stopped:
        state.update(phase='scratch cap stopped adopted worker; checkpoint retained',returncode=2);save(state);return state
    source=Path(state['source_run'])
    # No exit status can be recovered for an orphan. Require its actual
    # complete per-function results and summary before attempting entries.
    if not(source/'per-function.jsonl.gz').exists()or not(source/'summary.json.gz').exists():
        if (source/'compiler-checkpoint.json.gz').exists():
            state['phase']='resuming completed compilation and interrupted load preparation';save(state)
            label='source-resume-'+datetime.now(timezone.utc).strftime('%H%M%S')
            code=execute([*evaluation_command(CODE/'run.py'),'--resume',source,'--kernel-build',args.kernel_build,'--jobs',args.jobs,'--load-jobs',args.jobs,'--guest-jobs',args.guest_jobs,'--batch-size',32,'--retain-build'],raw,label,state)
            if not code:return entries(args,state)
        state.update(phase='recovered source exited without complete results; checkpoint retained',returncode=2);save(state);return state
    if worker is not None:worker.join(timeout=30)
    if worker is not None and not(raw/'source-inputs/complete.json.gz').exists():
        state.update(phase='generated source inputs incomplete; checkpoint retained',returncode=2);save(state);return state
    packed(raw/'source-recovery.json.gz',dict(exit_status='unavailable: orphaned worker',complete_results=True,canonical_inputs_copied=0))
    return entries(args,state)
def pending_report(args,state,out):
    with(HERE/'link-census/current.csv').open()as stream:prior=next(csv.DictReader(stream))
    count=int(prior['verified_ebpf_running']);date=prior['census_date']
    (out/'analysis.md').write_text(f"The current-compiler whole-image link census is running over all 20,965 canonical source functions. Compilation and stock admission precede shared entry preparation and real KVM link/restore checks; pending functions do not count as new links. The last published count remains {count:,} ({date}); V's native relinkability is unmeasured. Image: `{args.kernel_build}`; limits unchanged. Raw: `{state['raw']}/`. One supervisor runs every {args.interval_seconds/3600:g} hours; canonical inputs are borrowed in place. [CSV](results.csv).\n")
    (out/'results.csv').write_text(f'metric,value\ntotal_originals,20965\ncompiled,pending\nverified_linked,pending\nprior_verified_linked,{count}\nprior_census_date,{date}\nnative_relinkable,unmeasured\ncanonical_inputs_copied,0\n')

def cycle(args):
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-link-census-'+stamp);raw.mkdir();out=HERE/'link-census'/stamp;out.mkdir();state=dict(pid=os.getpid(),started_at=time.time(),raw=str(raw.relative_to(ROOT)),report=str(out.relative_to(ROOT)),phase='current compiler whole-image source census',total=20965,interval_seconds=args.interval_seconds,compiler_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),image_build=str(args.kernel_build.resolve()),canonical_inputs_copied=0,cache_policy='terminal',external_scratch_bytes=0);save(state);packed(raw/'launch.json.gz',state)
    pending_report(args,state,out)
    source=[*evaluation_command(CODE/'run.py'),'--kernel-build',args.kernel_build,'--jobs',args.jobs,'--load-jobs',args.jobs,'--guest-jobs',args.guest_jobs,'--batch-size',32,'--retain-build']
    code=execute(source,raw,'source',state)
    if code:state.update(phase='source controller failed; raw retained',returncode=code);save(state);return state
    return entries(args,state)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kernel-build',type=Path,default=DEFAULT_IMAGE);p.add_argument('--jobs',type=int,default=int(subprocess.check_output(['nproc'],text=True).strip()));p.add_argument('--guest-jobs',type=int,default=4);p.add_argument('--interval-seconds',type=float,default=43200);p.add_argument('--once',action='store_true');p.add_argument('--resume',action='store_true',help='adopt the recorded orphan worker without recompiling');p.add_argument('--detach',action='store_true',help='keep the supervisor alive after the launching session ends');a=p.parse_args();STATE.parent.mkdir(parents=True,exist_ok=True);(STATE.parent/'tmp').mkdir(exist_ok=True)
    if a.detach:
        with(STATE.parent/'link-census-supervisor.log').open('ab')as log:
            child=subprocess.Popen([*evaluation_command(__file__),*[arg for arg in sys.argv[1:]if arg!='--detach']],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
        print(json.dumps(dict(supervisor_pid=child.pid,state=str(STATE))));return 0
    with(STATE.parent/'link-census-supervisor.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('A whole-image link supervisor already owns the census')
        while True:
            state=recover(a)if a.resume else cycle(a);a.resume=False
            if a.once:return state.get('returncode',1)
            target=state.get('next_run_at',state['started_at']+a.interval_seconds)
            while time.time()<target:time.sleep(min(30,target-time.time()))
