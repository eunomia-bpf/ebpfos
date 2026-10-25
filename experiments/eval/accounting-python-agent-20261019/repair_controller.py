"""Preserve the observed old-controller stop and rebuild its common exporter."""
from pathlib import Path
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT)); from runtime.measure.measurement import rows,table
sys.path.insert(0,str(ROOT/'experiments/rt-live')); from entry_build import build
sys.path.insert(0,str(ROOT/'tools/eval/whole_image')); from publication import submit


def rebuild_controller(work, raw):
    """Build the producer consumed by the current shared counter reader."""
    base=ROOT/'.build/rt-distinct-components-image-20261018-01/groups-demo'
    source=work/'controller-framework'
    shutil.copytree(base/'framework',source,symlinks=True)
    (source/'runtime/link/host/entry_observer.h').write_bytes((ROOT/'runtime/link/host/entry_observer.h').read_bytes())
    inputs=json.loads((base/'inputs.json').read_text()); sdk=Path(inputs['sdk'])
    includes=['-I'+str(sdk/d) for d in ['include/uapi','tools/include','tools/lib']]
    controller=work/'current-counter-controller'; controller.mkdir()
    authority={}
    for name in ['field_authority','field_authority_load']:
        path=source/'tools/componentizer/idioms'/(name+'.c'); out=controller/(name+'.o')
        argv=['clang-18','-O2',*includes,'-c',str(path),'-o',str(out)]
        p=subprocess.run(argv,capture_output=True)
        (raw/(name+'-build.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
        p.check_returncode(); authority[name]=out
    build(work/'catalog-v0.json',sdk,Path(inputs['libbpf']),authority['field_authority'],
          authority['field_authority_load'],controller,raw/'controller-rebuild',
          source=source/'experiments/rt-live',independent=True)
    return controller


def main():
    begin=time.monotonic_ns(); state_path=ROOT/'.build/wk-whole-kernel/accounting-python-current.json'
    state=json.loads(state_path.read_text()); work,raw=Path(state['build']),Path(state['raw'])
    failed=raw/'preflight'
    assert gzip.decompress((failed/'kvm/counted/controller.rc.gz').read_bytes()).strip()==b'5'
    assert not (failed/'kvm/counted/server/sample-maps.csv.gz').exists()
    assert not rows(failed/'kvm/counted/measurement-jobs.csv.gz')
    host=json.loads(gzip.decompress((failed/'counted-host.json.gz').read_bytes()))
    failed.rename(raw/'failed-preflight-0')
    (raw/'failed-preflight-0/driver.log.gz').write_bytes(gzip.compress((work/'driver.log').read_bytes(),mtime=0))
    controller=rebuild_controller(work,raw)
    session=json.loads((HERE/'session.json').read_text())
    session['files']['function-link']=str(controller/'controller')
    (HERE/'session.json').write_text(json.dumps(session,indent=2)+'\n')
    repair=time.monotonic_ns()-begin
    state['preparation_ns']+=int(host['elapsed_ns'])+repair
    (work/'known-cost.ns').write_text(str(state['preparation_ns']))
    table(HERE,'setup-refusals',[dict(attempt='failed-preflight-0/counted',actual_KVM_boots=1,
        controller_rc=5,application_jobs=0,missing_sample_map_ID_export=1,host_elapsed_ns=host['elapsed_ns'],
        repair_elapsed_ns=repair,charged_to_all_trials_ns=int(host['elapsed_ns'])+repair,
        scope='both graph loads succeed; old controller has no producer map-ID export; no application timing credit')])
    table(HERE,'inputs',[dict(name=n,path=str(p),bytes=Path(p).stat().st_size,
        sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest()) for n,p in session['files'].items()])
    with (HERE/'analysis.md').open('a') as stream:
        stream.write('\nThe first counted KVM attempt stops at controller rc5 before any application jobs: the borrowed old controller lacks the actual map-ID export required by the current serial-job reader. Both candidate loads succeed, but there is no application/price credit. [Setup refusal](setup-refusals.csv). Its complete measured host wall and current rebuild are charged to every primary decision. The same retained controller framework and field-authority C sources are rebuilt with the existing shared entry-observer exporter; original observer, managers, candidate objects, image and checks stay unchanged. The failed archive is retained under `failed-preflight-0/`; the corrected preflight uses fresh staging, without overwriting it.\n')
    lesson=ROOT/'docs/lessons/performance-attribution.md'; text=lesson.read_text()
    anchor='[map controls](../../experiments/eval/accounting-service-agent-20261019/map-identity-controls.csv) retain evidence.'
    assert text.count(anchor)==1
    text=text.replace(anchor,anchor+' The [packaged-interpreter transfer](../../experiments/eval/accounting-python-agent-20261019/analysis.md) recurs when its new measurement client borrows the older controller executable: rc5 before any job, despite both source-derived loads succeeding. Rebuild the matching retained controller with the already landed map-ID exporter before continuing; retain and charge the failed host round and rebuild. An up-to-date reader cannot add metadata to an old producer binary.')
    lesson.write_text(text)
    state.update(phase='controller map export repaired; corrected preflight pending',failed_KVM_boots=1,actual_KVM_boots=1)
    state_path.write_text(json.dumps(state))
    submit(ROOT,[HERE/'session.json',HERE/'inputs.csv',HERE/'setup-refusals.csv',HERE/'analysis.md',Path(__file__),lesson],
        note='WK retains one actual counter-open KVM failure/0jobs andcharges its hostwall pluscurrent rebuild; matching retained controller rebuilt with existing map-ID exporter, kernel/programs/checks unchanged. Updates existing producer/reader drift lesson.')
    print(json.dumps(state),flush=True)


if __name__=='__main__': main()
