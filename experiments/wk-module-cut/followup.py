#!/usr/bin/env python3
"""Run one committed compiler follow-up after its predecessor is pushed."""
import argparse
import csv
from datetime import datetime,timezone
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
sys.path.insert(1,str(ROOT/'experiments/wk-module-cut'))
from publication import digest,published,submit
CANONICAL_ROOT=Path('/workspaces/canonical')


def packed(path,value):
    path.write_bytes(gzip.compress(json.dumps(value,sort_keys=True).encode(),mtime=0))


def coalesced_revision(requested):
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    paths=subprocess.check_output(['git','diff','--name-only',requested,head],cwd=ROOT,text=True).splitlines()
    recipes={'experiments/wk-whole-kernel/run.py','experiments/wk-whole-kernel/pipeline.py',
             'experiments/wk-whole-kernel/hub_sources.py','experiments/wk-busybox-open/scoped.py',
             'experiments/wk-whole-kernel/terminal_authority.py'}
    changed=any(path in recipes or (path.startswith(('tools/componentizer/','tools/ownership/'))
        and Path(path).suffix in {'.c','.cpp','.h','.inc','.def','.py'}
        and not Path(path).name.startswith('test_')) for path in paths)
    return head if changed else requested


def wait_for_publication(state):
    raw=Path(state['raw']);output=Path(state['output'])
    regression_inputs_published=False
    module_inputs_published=False
    while True:
        if (raw/'sched/audit.json.gz').is_file() and (output/'analysis.md').is_file():
            if state.get('previous_raw') and not regression_inputs_published:
                from regression_sources import publish as publish_regression_inputs
                retained=publish_regression_inputs(raw/'sched',Path(state['previous_raw'])/'sched',output)
                submit(ROOT,[str(p.relative_to(ROOT)) for p in retained])
                regression_inputs_published=True
            if not module_inputs_published:
                from module_inputs import publish as publish_module_inputs
                retained=publish_module_inputs(raw/'sched',output,
                    ROOT/'experiments/wk-module-cut/large-members.csv')
                # The measuring parent may have imported an older kind map.
                # Correct only this reporting split before retiring its inputs.
                from scheduler_kinds import refresh as refresh_kinds
                retained += refresh_kinds(output, state.get('previous_output'),
                                          ROOT/'experiments/wk-whole-kernel/STATUS.md')
                submit(ROOT,[str(p.relative_to(ROOT)) for p in retained])
                module_inputs_published=True
            paths=[p for p in output.iterdir() if p.is_file()]
            evidence={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths}
            if published(ROOT,evidence):return evidence
        time.sleep(30)


def carry_native_inline(previous, work, raw, image):
    """Retain native frame source when a derived image omits build objects."""
    source=Path(image)/'kernel/ebpfos/native_inline.o'
    borrowed=source.is_file() and source.resolve().is_relative_to(CANONICAL_ROOT.resolve())
    if source.is_file():
        data=source.read_bytes()
    else:
        source=Path(previous)/'sched/native-inline.bc.gz'
        if not source.is_file():return None
        data=gzip.decompress(source.read_bytes())
    target=Path(work)/'inputs/native-inline.bc'
    target.parent.mkdir(parents=True,exist_ok=True)
    if borrowed:target.symlink_to(source.resolve())
    else:target.write_bytes(data)
    receipt=dict(source=str(source),destination=str(target),bytes=len(data),sha256=digest(data))
    packed(Path(raw)/'native-inline-handoff.json.gz',receipt)
    return receipt


def retire(state,evidence):
    import importlib.util
    spec=importlib.util.spec_from_file_location('scoped_publication',ROOT/'experiments/wk-busybox-open/publish_scoped.py')
    report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
    report.retire_intermediates(Path(state['raw'])/'sched',evidence,build=Path(state['build'])/'sched')


def launch(state,revision,evidence):
    retire(state,evidence)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name='wk-sched-compiler-refresh-'+stamp
    build=Path(state['build']).parent/name;raw=ROOT/'results'/name;output=ROOT/'docs/history/wk-runs'/name
    for directory in [build,raw,output]:directory.mkdir(parents=True)
    previous=Path(state['raw'])
    inputs=state.get('next_inputs',{})
    registration_report=inputs.get('registration_report',state.get('registration_report'))
    metadata=['candidate-definition.json.gz']
    if not registration_report:
        metadata+=['registry.json.gz','registry.serial.log.gz','native-boundary.json.gz']
    for filename in metadata:
        (raw/filename).symlink_to(Path(inputs.get(filename,previous/filename)).resolve())
    if registration_report:
        # A retained RT execution may supply live registration evidence after
        # its raw boot log was retired. Cite that evidence explicitly rather
        # than relabelling an older guest's registry or inventing a serial log.
        packed(raw/'registration-evidence.json.gz',dict(report=registration_report,
            source='published RT KVM execution; no new registration boot'))
    image=Path(inputs.get('image',state['image'])).resolve(strict=True)
    image_view=build/'image';image_view.symlink_to(image)
    carry_native_inline(previous,build/'sched',raw,image)
    definition=inputs.get('definition',state['definition'])
    image_sha=inputs.get('image_sha256',state['image_sha256'])
    compile_jobs=inputs.get('compile_jobs',state.get('compile_jobs',4))
    load_jobs=inputs.get('load_jobs',state.get('load_jobs',4))
    parent=ROOT/'.build/wk-whole-kernel'/(name+'-run.py')
    parent.write_bytes((ROOT/'experiments/wk-module-cut/run.py').read_bytes())
    controller=ROOT/'.build/wk-whole-kernel'/(name+'-scoped.py')
    controller.write_bytes(subprocess.check_output(['git','show',revision+':experiments/wk-busybox-open/scoped.py'],cwd=ROOT))
    with (Path(state['output'])/'counts.csv').open() as stream:
        baseline=next(row for row in csv.DictReader(stream) if row['module']=='kernel/sched')
    rows=[dict(metric=key,value=value) for key,value in dict(compiler=revision,image=image_sha,
        baseline_compiled=baseline['compiled'],baseline_own_body=baseline['own_body_admitted'],
        baseline_closure=baseline['closure_complete'],registry_source=registration_report or str((raw/'registry.json.gz').resolve()),functions=827,compiled='pending',own_body='pending',
        closure='pending',compile_workers=compile_jobs,load_preparation_workers=load_jobs,canonical_inputs_copied=0).items()]
    with (output/'setup.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=['metric','value'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    registration_evidence=(f'Native registration evidence is the published RT KVM report `{registration_report}`; its retired raw serial log is not reconstructed.'
        if registration_report else f'Native registry metadata reuses the measured bootstrap at `{(raw/"registry.json.gz").resolve()}`.')
    (output/'setup.md').write_text(f'''# Scheduler compiler follow-up\n\nAll827 scheduler originals are selected on committed compiler `{revision}`, using registered image `{image_sha}` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [{Path(state['output']).name}](../{Path(state['output']).name}/analysis.md).\n\nThis follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the queued compiler/native-boundary changes with content-addressed stage/verdict caches; a changed image requires fresh matching-image verdicts. No duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.\n\nRaw: `results/{name}/`. {registration_evidence} No fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.\n''')
    next_state=dict(state,name=name,build=str(build),raw=str(raw),output=str(output),revision=revision,
                    compile_jobs=compile_jobs,load_jobs=load_jobs,
                    previous_output=state['output'],previous_raw=state['raw'],image=str(image_view),
                    definition=definition,image_sha256=image_sha,
                    provider_image=inputs.get('provider_image',state.get('provider_image',str(image))))
    next_state.pop('next_inputs',None)
    if registration_report:next_state['registration_report']=registration_report
    packed(raw/'setup.json.gz',next_state)
    argv=['python3','-P',str(parent),'--build',str(build),'--raw',str(raw),'--output',str(output),
        '--kernel-build',str(image_view),'--native-set',definition,'--definition-json',str(raw/'candidate-definition.json.gz'),
        '--revision',revision,'--jobs',str(compile_jobs),'--load-jobs',str(load_jobs),'--scheduler-only','--previous-output',state['output']]
    source_reader=state.get('source_reader')
    if source_reader and Path(source_reader).is_file():
        argv += ['--module-source-reader',source_reader]
    with (build/'controller.log').open('ab') as log:
        process=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    next_state['pid']=process.pid
    packed(raw/'controller-launch.json.gz',dict(argv=argv,pid=process.pid))
    (ROOT/'.build/wk-whole-kernel/scheduler-refresh-current.json').write_text(json.dumps(next_state,indent=2)+'\n')
    status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
    target=next((line for line in text.splitlines() if line.startswith('Target **kernel/sched')),None)
    if target:
        status.write_text(text.replace(target,target+f" Incremental compiler refresh `{revision[:9]}` is pending: [setup](../../{(output/'setup.md').relative_to(ROOT)})."))
    submit(ROOT,[str((output/name).relative_to(ROOT)) for name in ['setup.md','setup.csv']]+['experiments/wk-whole-kernel/STATUS.md'])
    print('launched committed scheduler follow-up',process.pid,revision,flush=True)
    return next_state


def next_revision(state, requested, watch=False):
    selected=coalesced_revision(state['revision'] if watch else requested)
    while (watch and selected==state['revision'] and
           state.get('next_inputs',{}).get('image_sha256',state.get('image_sha256'))
           ==state.get('image_sha256')):
        time.sleep(30)
        selected=coalesced_revision(state['revision'])
    return selected


def follow(state, revision, watch=False):
    while True:
        packed(Path(state['raw'])/'queued-followup.json.gz',dict(revision=revision,predecessor=state['name']))
        evidence=wait_for_publication(state)
        if watch:retire(state,evidence)
        selected=next_revision(state,revision,watch)
        packed(Path(state['raw'])/'queued-followup.json.gz',dict(requested_revision=revision,
            selected_revision=selected,predecessor=state['name']))
        state=launch(state,selected,evidence)
        if not watch:return
        revision=selected


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True)
    parser.add_argument('--revision',required=True)
    parser.add_argument('--watch',action='store_true',help='continue serially when committed compiler inputs change')
    args=parser.parse_args();state=json.loads(args.state.read_text())
    revision=subprocess.check_output(['git','rev-parse','--verify',args.revision+'^{commit}'],cwd=ROOT,text=True).strip()
    follow(state,revision,args.watch)


if __name__=='__main__':main()
