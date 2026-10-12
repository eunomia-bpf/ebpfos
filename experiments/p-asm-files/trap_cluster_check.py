#!/usr/bin/env python3
"""Compile only WK's TRAP failure family with its recorded lowering recipe.

This is a host diagnostic. WK owns admission and whole-image measurement.
Canonical/prepared IR, BTF and images are read in place, never copied.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
from hub_sources import snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wk-run', type=Path, required=True)
    parser.add_argument('--kernel-build', type=Path, required=True)
    parser.add_argument('--assembly-plugin', type=Path, required=True)
    parser.add_argument('--bindings-plugin', type=Path, required=True)
    parser.add_argument('--dependency-reader', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    raw=args.out.resolve(); raw.mkdir(parents=True, exist_ok=True)
    build=args.build.resolve(); build.mkdir(parents=True, exist_ok=True)
    wk=args.wk_run.resolve()
    wkbuild=ROOT/'.build/wk-whole-kernel'/wk.name.removeprefix('wk-')
    with gzip.open(wk/'identity.json.gz', 'rt') as stream:
        identity=json.load(stream)
    with gzip.open(wk/'compilation-only.jsonl.gz', 'rt') as stream:
        selected=[json.loads(line) for line in stream]
    selected=[row for row in selected if
        (row.get('compiler_diagnostic') or '').startswith('opcode=TRAP;')]
    if not selected:
        raise RuntimeError('WK has no TRAP failure family')
    captured=snapshot(ROOT, store=build/'sources')
    sys.path.insert(0, str(captured.runner.parent))
    runner=importlib.import_module('run')
    runner.ROOT=ROOT
    runner.KERNEL_BUILD=args.kernel_build.resolve()
    runner.FROZEN_STAGES=identity['lowering_stages']
    # These are frozen tools already used by WK, except the verified P family.
    tools=build/'tools'; tools.mkdir(exist_ok=True)
    plugins={name for _, names, _ in runner.FROZEN_STAGES for name in names}
    overrides={'assembly':args.assembly_plugin.resolve(),
               'kop-bindings':args.bindings_plugin.resolve()}
    for name in plugins:
        path=tools/(name+'.so')
        target=overrides.get(name, wkbuild/(name+'.so'))
        if path.is_symlink():
            if path.resolve()!=target.resolve():
                raise RuntimeError('existing diagnostic tool differs: '+str(path))
        else:
            path.symlink_to(target)
    source=wkbuild/'prepared/linked.bc'
    context=dict(wk_run=str(wk), revision=captured.revision,
        prepared_ir=str(source), prepared_ir_sha256=runner.digest(source),
        selected_functions=[row['function'] for row in selected],
        lowering_stages=runner.FROZEN_STAGES,
        plugins={name:runner.digest(tools/(name+'.so')) for name in sorted(plugins)},
        reader_sha256=runner.digest(args.dependency_reader),
        image=str(runner.image_binary()), image_sha256=runner.digest(runner.image_binary()),
        btf=str(runner.image_btf()), btf_sha256=runner.digest(runner.image_btf()),
        llvm=identity['llvm'], admission_measured=False,
        limitation='Prepared units and non-P plugins belong to the recorded WK context; no object is loaded.')
    (raw/'context.json').write_text(json.dumps(context, indent=2)+'\n')
    units=build/'units'; units.mkdir(exist_ok=True)
    argv=[str(wkbuild/'units'), '--input', str(source), '--out', str(units),
          '--select-function='+','.join(context['selected_functions'])]
    (raw/'extraction-command.json').write_text(json.dumps(argv, indent=2)+'\n')
    with (raw/'extraction.log').open('wb') as log:
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True)
    with (units/'functions-0.tsv').open() as stream:
        inventory={row['function']:row for row in csv.DictReader(stream, delimiter='\t')}

    def compile_one(old):
        name=old['function']; index=inventory[name]['id']
        unit=units/(index+'.bc'); work=build/index; work.mkdir(exist_ok=True)
        logs=raw/'compile'/index; logs.mkdir(parents=True, exist_ok=True)
        input_hash=runner.digest(unit)
        (logs/'input.bc.gz').write_bytes(gzip.compress(unit.read_bytes(), mtime=0))
        stage,text,obj=runner.lower(tools, unit, work, logs)
        row=dict(id=index, function=name, input_ir_hash=input_hash,
            same_wk_input=input_hash==old['input_ir_hash'], compiled=bool(obj),
            compiler_stage=stage, compiler_message=runner.message(text),
            instructions=runner.instruction_count(obj, name) if obj else None,
            callees='', admission_measured=False)
        if obj:
            (logs/'program.o.gz').write_bytes(gzip.compress(obj.read_bytes(), mtime=0))
            manifest=work/'objects.tsv'; manifest.write_text(index+'\t'+str(obj)+'\n')
            table=work/'calls.tsv'
            result=subprocess.run([args.dependency_reader, manifest, table], capture_output=True)
            (logs/'dependencies.log').write_bytes(result.stdout+result.stderr)
            row['dependency_reader_rc']=result.returncode
            if result.returncode==0:
                with table.open() as stream:
                    row['callees']=next(csv.DictReader(stream, delimiter='\t'))['callees']
            else:
                row['dependency_error']=result.stderr.decode(errors='replace')
        shutil.rmtree(work)
        return row

    rows=[]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending={pool.submit(compile_one,row):row['function'] for row in selected}
        for future in as_completed(pending):
            row=future.result(); rows.append(row)
            (raw/'rows.json').write_text(json.dumps(sorted(rows,key=lambda row:int(row['id'])),indent=2)+'\n')
            print(len(rows), '/', len(selected), row['function'], row['compiled'], row['compiler_stage'], flush=True)
    summary=dict(selected=len(selected), compiled=sum(row['compiled'] for row in rows),
        same_wk_inputs=sum(row['same_wk_input'] for row in rows),
        dependency_reader_failures=sum(row.get('dependency_reader_rc',0)!=0 for row in rows),
        admission_measured=False)
    (raw/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary), flush=True)


if __name__=='__main__':
    main()
