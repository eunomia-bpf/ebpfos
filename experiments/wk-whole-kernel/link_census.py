#!/usr/bin/env python3
"""One whole-image compiler/link census now, then one every twelve hours."""
import argparse,fcntl,gzip,json,os,signal,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
DEFAULT_IMAGE=Path('/var/tmp/wk-native-zero-suite-20261024-02/image-build/image')
def packed(path,value):path.write_bytes(gzip.compress(json.dumps(value).encode()))
def execute(argv,raw,label,state):
    argv=list(map(str,argv));start=time.time();packed(raw/(label+'-command.json.gz'),dict(argv=argv,started_at=start))
    with gzip.open(raw/(label+'.log.gz'),'wb')as log:
        child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
        state.update(child_pid=child.pid,child_argv=argv);save(state)
        for line in iter(child.stdout.readline,b''):
            log.write(line);log.flush()
            if label=='source'and line.startswith(b'run '):
                state['source_run']=line.decode().split()[1].rstrip(';');save(state)
        code=child.wait()
    packed(raw/(label+'-exit.json.gz'),dict(returncode=code,elapsed_seconds=time.time()-start));return code
STATE=ROOT/'.build/wk-whole-kernel/link-census-current.json'
def save(state):STATE.write_text(json.dumps(state,indent=2)+'\n')
def cycle(args):
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');raw=ROOT/'results'/('wk-link-census-'+stamp);raw.mkdir();out=HERE/'link-census'/stamp;out.mkdir();state=dict(pid=os.getpid(),started_at=time.time(),raw=str(raw.relative_to(ROOT)),report=str(out.relative_to(ROOT)),phase='current compiler whole-image source census',total=20965,interval_seconds=args.interval_seconds,compiler_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),image_build=str(args.kernel_build.resolve()),canonical_inputs_copied=0);save(state);packed(raw/'launch.json.gz',state)
    (out/'analysis.md').write_text(f"The current-compiler whole-image link census is running over all 20,965 canonical source functions. Compilation and stock admission precede the shared entry compiler and real KVM link/restore checks; no pending function counts as a new link. The last published verified-link count remains 3,707 (2026-10-19); V's whole-image native relinkability remains unmeasured. Actual image: `{args.kernel_build}`; limits unchanged. Raw: `{state['raw']}/`. One supervisor serializes complete runs every {args.interval_seconds/3600:g} hours; canonical IR, BTF and images are borrowed in place. [CSV](results.csv).\n")
    (out/'results.csv').write_text('metric,value\ntotal_originals,20965\ncompiled,pending\nverified_linked,pending\nprior_verified_linked,3707\nprior_census_date,2026-10-19\nnative_relinkable,unmeasured\ncanonical_inputs_copied,0\n')
    source=[sys.executable,HERE/'run.py','--kernel-build',args.kernel_build,'--jobs',args.jobs,'--load-jobs',args.jobs,'--guest-jobs',args.guest_jobs,'--batch-size',32,'--retain-build']
    code=execute(source,raw,'source',state)
    if code:state.update(phase='source controller failed; raw retained',returncode=code);save(state);return state
    state['phase']='whole-image entry preparation and KVM link checks';save(state)
    code=execute([sys.executable,HERE/'link_entries.py','--source-run',state['source_run'],'--kernel-build',args.kernel_build,'--work',ROOT/'.build/wk-whole-kernel'/('link-'+stamp),'--out',raw/'entries','--report',out,'--jobs',args.jobs],raw,'entries',state)
    state.update(phase='completed'if not code else'entry controller failed; raw retained',returncode=code,completed_at=time.time(),next_run_at=state['started_at']+args.interval_seconds);save(state);packed(raw/'census-exit.json.gz',state)
    return state
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--kernel-build',type=Path,default=DEFAULT_IMAGE);p.add_argument('--jobs',type=int,default=int(subprocess.check_output(['nproc'],text=True).strip()));p.add_argument('--guest-jobs',type=int,default=4);p.add_argument('--interval-seconds',type=float,default=43200);p.add_argument('--once',action='store_true');a=p.parse_args();STATE.parent.mkdir(parents=True,exist_ok=True)
    with(STATE.parent/'link-census-supervisor.lock').open('a')as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('A whole-image link supervisor already owns the census')
        while True:
            state=cycle(a)
            if a.once:return state.get('returncode',1)
            target=state.get('next_run_at',state['started_at']+a.interval_seconds)
            while time.time()<target:time.sleep(min(30,target-time.time()))
if __name__=='__main__':raise SystemExit(main())
