#!/usr/bin/env python3
"""Retain source declarations in the pinned study without running a guest.

Use the ordinary study frontend and its existing Clang declaration plugin.
Compare every original function body before attributing a metadata gain.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.eval.change_study import Study, read, packed
from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES


def compare_code(before, after, work, reader):
    """Check original definitions; new unused extern declarations add no code."""
    work.mkdir(parents=True, exist_ok=True)
    paths = []
    for side, source in [('before', before), ('after', after)]:
        data = source.read_bytes()
        if source.suffix == '.gz':data = gzip.decompress(data)
        target = work/(side+'.bc');target.write_bytes(data);paths.append(target)
    data=[]
    for index,path in enumerate(paths):
        output=work/(str(index)+'-data.json')
        subprocess.run([reader,'--input',path,'--code-data','--output',output],check=True)
        data.append(json.loads(output.read_text()));output.unlink()
    old,new=data
    for key in ('target','data_layout','module_assembly','functions','aliases'):
        assert old[key]==new[key],('executable module property changed',key,work)
    assert old['globals'].items()<=new['globals'].items(),('original data changed',work)
    assert all(value['declaration'] for name,value in new['globals'].items() if name not in old['globals']),('new data definition',work)
    functions=list(old['functions'])
    result = subprocess.run(['llvm-diff-18', *map(str, paths), *functions], capture_output=True, text=True)
    receipt = dict(before_sha256=hashlib.sha256(paths[0].read_bytes()).hexdigest(),
                   after_sha256=hashlib.sha256(paths[1].read_bytes()).hexdigest(),
                   functions=functions, original_globals=len(old['globals']),added_externs=len(new['globals'])-len(old['globals']),
                   data_unchanged=True, rc=result.returncode, stdout=result.stdout, stderr=result.stderr)
    packed(work/'comparison.json.gz', receipt)
    for path in paths:path.unlink()
    if result.returncode or result.stdout or result.stderr:
        raise RuntimeError('source body changed or LLVM comparison was incomplete: '+str(work))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config','retained-run','work','out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--audit-only', action='store_true',help='audit already retained frontend modules')
    args = parser.parse_args();args.report=args.work/'report'
    args.work.mkdir(parents=True, exist_ok=True);args.out.mkdir(parents=True, exist_ok=True)
    study = Study(args)
    if not args.audit_only:
        study.command('declaration-plugins', ['python3', str(ROOT / 'tools/compiler.py'), 'native-set', 'build-native-contexts', study.tools], timeout=1200)
        study.build_function_spans(ROOT)
    prior=args.retained_run.resolve();instances=[]
    with gzip.open(prior/'per-function.jsonl.gz','rt') as stream:
        for line in stream:
            row=json.loads(line)
            if row['function'].get('versions',{}).get('new',{}).get('compiled'):instances.append(row)
    commits={row['commit'] for row in instances}
    selected=[row for row in read(prior/'selected.json.gz') if row['commit'] in commits]
    frontends={}
    if not args.audit_only:
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures={pool.submit(study.frontend,row):row['commit'] for row in selected}
            for future in as_completed(futures):
                commit=futures[future];frontends[commit]=future.result()
                if allocated(args.work)>CAP_BYTES:raise RuntimeError('source declarations exceeded lane scratch cap')
    pairs=[];checked={};receipts=[]
    for instance in instances:
        function=instance['function'];commit=instance['commit'];pair=dict(commit=commit,function=function['function'])
        for side in ('old','new'):
            group=Path(function['versions'][side]['ir']).parent.name
            source=args.out/commit/group/(side+'-input.bc.gz')
            if not source.exists():raise FileNotFoundError(source)
            key=(commit,group,side)
            if key not in checked:
                receipt=compare_code(prior/commit/group/(side+'-input.bc.gz'),source,args.work/'compare'/commit/group/side,args.reader.resolve())
                packed(args.out/commit/group/(side+'-code-comparison.json.gz'),receipt)
                checked[key]=receipt;receipts.append(dict(commit=commit,group=group,version=side,**receipt))
            pair[side]=dict(ir=str(source.resolve()),source_ir_sha256=checked[key]['before_sha256'],
                code_comparison=str((args.out/commit/group/(side+'-code-comparison.json.gz')).resolve()))
        pairs.append(pair)
    (args.out/'pairs.json').write_text(json.dumps(dict(pairs=pairs),indent=2)+'\n')
    packed(args.out/'code-comparisons.json.gz', receipts)
    packed(args.out/'summary.json.gz',dict(pairs=len(pairs),fixes=len(commits),source_modules=len(checked),
        original_definitions_compared=sum(len(row['functions']) for row in receipts),kvm_runs=0))
    print(json.dumps(dict(pairs=len(pairs),source_modules=len(checked),kvm_runs=0)))


if __name__ == '__main__':
    main()
