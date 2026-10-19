"""Measure the complete canonical fs/pipe.c cut with current committed tools."""
from pathlib import Path
import csv
import gzip
import json
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/pipe-refresh-current.json'


def main():
    assert not STATE.exists(), 'retain the first actual scoped attempt'
    HERE.mkdir(exist_ok=True)
    members=[r for r in csv.DictReader((HERE.parent/'../wk-module-cut/large-members.csv').open()) if r['unit']=='fs/pipe.c']
    assert len(members)==44
    names={r['function'] for r in members}
    with(HERE/'members.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=['module','function','unit'],lineterminator='\n');writer.writeheader()
        writer.writerows(dict(r,module='fs/pipe') for r in members)
    baseline=[]
    parent=ROOT/'results/wk-open-image-20261019T033119Z'
    for line in gzip.open(parent/'per-function.jsonl.gz','rt'):
        row=json.loads(line)
        if row['function'] in names:
            baseline.append(dict(function=row['function'],compiled=bool(row['compiled']),
                own_body_admitted=bool(row['admitted']),complete_load_admitted=row.get('load_verification')=='admitted',
                compiler_stage=row.get('compiler_stage',''),compiler_message=row.get('compiler_message',''),
                verifier_message=row.get('verifier_message',''),instruction=row.get('verifier_instruction','')))
    assert len(baseline)==44
    with(HERE/'baseline.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(baseline[0]),lineterminator='\n');writer.writeheader();writer.writerows(baseline)
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());name='wk-pipe-current-'+stamp
    work=ROOT/'.build/wk-whole-kernel'/name;raw=ROOT/'results'/name;work.mkdir();raw.mkdir()
    controller=ROOT/'.build/wk-whole-kernel'/(name+'-scoped.py')
    controller.write_bytes((ROOT/'experiments/wk-busybox-open/scoped.py').read_bytes())
    image=Path('/workspaces/canonical/wk-live-20261017/runtime358')
    argv=list(map(str,[sys.executable,'-P',controller,'--build',work,'--raw',raw,'--revision',revision,
        '--jobs',4,'--load-jobs',2,'--kernel-build',image/'image',
        '--native-set',image/'selected-compiler-v2.def','--definition-json',image/'selected-candidate-definition-v2.json.gz',
        '--module-members',HERE/'members.csv','--module-name','fs/pipe',
        '--original-inventory','/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv',
        '--inventory-reader',ROOT/'.build/wk-whole-kernel/pinned-inputs/ignored-pointer-eb3ba4d6c/units']))
    state=dict(build=str(work),raw=str(raw),revision=revision,argv=argv,phase='44 canonical pipe roots; preparation pending',
               canonical_inputs_copied=0,new_whole_image_epochs=0)
    STATE.write_text(json.dumps(state))
    for label,value in [('setup.json',json.dumps(state).encode()),('run.py',Path(__file__).read_bytes()),
                        ('scoped.py',controller.read_bytes()),('baseline.csv',(HERE/'baseline.csv').read_bytes())]:
        (raw/(label+'.gz')).write_bytes(gzip.compress(value,mtime=0))
    (HERE/'analysis.md').write_text('# Current compiler on the complete pipe source unit\n\n'
        f'Raw: `{raw.relative_to(ROOT)}/`. Preparation pending; no new compilation, admission, closure, entry or application result is claimed. '
        f'Compiler `{revision}`; the same borrowed aa8331 L1 image,4CPUs/4GiB,unchanged1M instruction limit andinherited2048 subprogram cap versus upstream256. '
        'All44 canonical functions owned by fs/pipe.c are selected,includingdo_pipe2 andpipe_resize_ring,which stop the full census callers at an outside-original boundary. '
        'The current census also rejects alloc_pipe_info/free_pipe_info pointer stores at16/14;get_pipe_info admits. [All starting stops](baseline.csv),[canonical membership](members.csv). '
        'This whole source-unit cut retains real internal compiled callees as global subprograms; unavailable bodies remain dependency-not-compiled. Outside-original calls need the existing checked native contracts. '
        'A different cut andnewer compiler cannot establish an isolated rule effect. Open-boundary per-function gains,full loads andsource closures remain distinct. '
        'The common P9 compile/verdict caches are reused;canonical IR/BTF/images remain in place. No placeholder,new KOperation,verifier/budget change orfull-image rerun. '
        'This is preparation for the unfinished pipe usefulness family,not another application trial orlink gain. The sole full-image controller continues.\n')
    submit(ROOT,[Path(__file__),HERE/'analysis.md',HERE/'members.csv',HERE/'baseline.csv'],
        note='WK starts44-function canonical pipe source-unit current-compiler cut; actual caller/dependency/store barriers fromown logs,real internal globals/P9,no new full epoch orplaceholder. Results pending.')
    begin=time.monotonic_ns()
    with(work/'controller.log').open('wb')as log:p=subprocess.run(argv,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    (raw/'controller.log.gz').write_bytes(gzip.compress((work/'controller.log').read_bytes(),mtime=0))
    state.update(rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin,
        phase='scoped compiler/verifier returned; readback pending'if p.returncode==0 else'actual scoped stop; preserve diagnostic')
    STATE.write_text(json.dumps(state));(raw/'exit.json.gz').write_bytes(gzip.compress(json.dumps(state).encode(),mtime=0))
    print(json.dumps(state),flush=True)


if __name__=='__main__':main()
