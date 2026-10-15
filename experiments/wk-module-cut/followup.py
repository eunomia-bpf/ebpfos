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
from publication import digest,published,submit


def packed(path,value):
    path.write_bytes(gzip.compress(json.dumps(value,sort_keys=True).encode(),mtime=0))


def wait_for_publication(state):
    raw=Path(state['raw']);output=Path(state['output'])
    while True:
        if (raw/'sched/audit.json.gz').is_file() and (output/'analysis.md').is_file():
            paths=[p for p in output.iterdir() if p.is_file()]
            evidence={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in paths}
            if published(ROOT,evidence):return evidence
        time.sleep(30)


def launch(state,revision,evidence):
    import importlib.util
    spec=importlib.util.spec_from_file_location('scoped_publication',ROOT/'experiments/wk-busybox-open/publish_scoped.py')
    report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
    report.retire_intermediates(Path(state['raw'])/'sched',evidence,build=Path(state['build'])/'sched')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    name='wk-sched-compiler-refresh-'+stamp
    build=Path(state['build']).parent/name;raw=ROOT/'results'/name;output=ROOT/'docs/history/wk-runs'/name
    for directory in [build,raw,output]:directory.mkdir(parents=True)
    previous=Path(state['raw'])
    for filename in ['candidate-definition.json.gz','registry.json.gz','registry.serial.log.gz','native-boundary.json.gz']:
        (raw/filename).symlink_to((previous/filename).resolve())
    image=Path(state['image']);image_view=build/'image';image_view.symlink_to(image)
    parent=ROOT/'.build/wk-whole-kernel'/(name+'-run.py')
    parent.write_bytes((ROOT/'experiments/wk-module-cut/run.py').read_bytes())
    controller=ROOT/'.build/wk-whole-kernel'/(name+'-scoped.py')
    controller.write_bytes(subprocess.check_output(['git','show',revision+':experiments/wk-busybox-open/scoped.py'],cwd=ROOT))
    with (Path(state['output'])/'counts.csv').open() as stream:
        baseline=next(row for row in csv.DictReader(stream) if row['module']=='kernel/sched')
    rows=[dict(metric=key,value=value) for key,value in dict(compiler=revision,image=state['image_sha256'],
        baseline_compiled=baseline['compiled'],baseline_own_body=baseline['own_body_admitted'],
        baseline_closure=baseline['closure_complete'],functions=827,compiled='pending',own_body='pending',
        closure='pending',canonical_inputs_copied=0).items()]
    with (output/'setup.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=['metric','value'],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (output/'setup.md').write_text(f'''# Scheduler compiler follow-up\n\nAll827 scheduler originals are selected on committed compiler `{revision}`, using the same registered image `{state['image_sha256']}` and four-CPU/4-GiB verifier configuration. Compilation, own-body and closure are pending. [Setup counts](setup.csv). The audited and pushed predecessor is [{Path(state['output']).name}](../{Path(state['output']).name}/analysis.md).\n\nThis follow-up starts only after that result's analysis/CSV push and generated-unit retirement. It measures the later U/V compiler changes with content-addressed stage/verdict caches; no duplicate scheduler or whole-image batch. Outside calls remain checked native kfuncs, inside calls need real compiled bodies, and limits stay unchanged. Canonical inputs and registered image are borrowed, never copied. Real-entry execution and per-call cost receive no credit from admission loads.\n\nRaw: `results/{name}/`. Native registry metadata references the predecessor's already measured P bootstrap; no fresh registration boot is claimed. The completed publisher will add paired counts, first stops, cause classes/mechanisms and physical load readback.\n''')
    next_state=dict(state,name=name,build=str(build),raw=str(raw),output=str(output),revision=revision,
                    previous_output=state['output'],previous_raw=state['raw'],image=str(image_view))
    packed(raw/'setup.json.gz',next_state)
    argv=['python3','-P',str(parent),'--build',str(build),'--raw',str(raw),'--output',str(output),
        '--kernel-build',str(image_view),'--native-set',state['definition'],'--definition-json',str(raw/'candidate-definition.json.gz'),
        '--module-source-reader',state['source_reader'],'--revision',revision,'--scheduler-only','--previous-output',state['output']]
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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state',type=Path,required=True)
    parser.add_argument('--revision',required=True)
    args=parser.parse_args();state=json.loads(args.state.read_text())
    revision=subprocess.check_output(['git','rev-parse','--verify',args.revision+'^{commit}'],cwd=ROOT,text=True).strip()
    packed(Path(state['raw'])/'queued-followup.json.gz',dict(revision=revision,predecessor=state['name']))
    evidence=wait_for_publication(state)
    launch(state,revision,evidence)


if __name__=='__main__':main()
