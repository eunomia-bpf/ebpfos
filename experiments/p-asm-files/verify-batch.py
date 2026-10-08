#!/usr/bin/env python3
"""Run every emitted assembly definition through WK's compiler and KVM loader."""
import argparse
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--archive', type=Path, required=True, help='complete assembly lifting run')
mode = parser.add_mutually_exclusive_group(required=True)
mode.add_argument('--wk-build', type=Path, help='existing WK compiler/loader build')
mode.add_argument('--rebuild', action='store_true', help='build the current WK tools in the isolated temporary build')
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--build', type=Path, required=True)
parser.add_argument('--jobs', type=int, default=4)
args = parser.parse_args()
args.build = args.build.resolve(); args.out = args.out.resolve()
if args.wk_build: args.wk_build = args.wk_build.resolve()
args.build.mkdir(parents=True, exist_ok=True); args.out.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('wk_batch', ROOT/'experiments/wk-whole-kernel/run.py')
# WK imports its sibling verdict module when the KVM batch completes.
sys.path.insert(0, str(ROOT/'experiments/wk-whole-kernel'))
wk = importlib.util.module_from_spec(spec); spec.loader.exec_module(wk)

# Reuse the actual WK binaries; isolated temporary outputs cannot race its run.
if args.wk_build:
    for file in args.wk_build.iterdir():
        if file.is_file() and (file.suffix == '.so' or file.name in ('units', 'driver', 'linker', 'loader')):
            (args.build/file.name).symlink_to(file)
with tarfile.open(args.archive) as archive:
    prefix = args.archive.name.removesuffix('.tar.gz')
    (args.build/'assembly.bc').write_bytes(archive.extractfile(prefix+'/assembly.bc').read())
    report = json.load(archive.extractfile(prefix+'/report.json'))
try:
    if args.rebuild:
        # This input is already the complete lifted overlay. Build the exact
        # WK lowering stages and loader, without its image-preparation passes.
        required = {name for _, names, _ in wk.stages(args.build, args.build/'assembly.bc', args.build)
                    for name in names}
        wk.PLUGINS = [entry for entry in wk.PLUGINS if entry[0] in required]
        wk.build_all(args.build, args.out, args.jobs)
    rc, text = wk.invoke([args.build/'units', '--input', args.build/'assembly.bc',
                         '--out', args.build/'inventory', '--inventory'], args.out/'inventory.gz')
    if rc: raise RuntimeError(text)
    inventory = list(csv.DictReader((args.build/'inventory/functions-0.tsv').open(), delimiter='\t'))
    source_names=set(report['definitions'])
    auxiliary_names=set(report.get('auxiliary_definitions',[]))
    assert {r['function'] for r in inventory} == source_names | auxiliary_names
    wk.packed(args.out/'functions.tsv.gz', (args.build/'inventory/functions-0.tsv').read_bytes())
    rows = wk.compile_all(args.build, args.out, args.build/'assembly.bc', inventory, args.jobs, 0)
    indices = wk.assemble_all(args.build, args.out, args.build/'assembly.bc', inventory, rows, args.jobs)
    wk.verify_all(args.build, args.out, indices, rows, args.jobs, 128)
    ordered = [rows[int(r['id'])] for r in inventory]
    originals=[row for row in ordered if row['function'] in source_names]
    auxiliaries=[row for row in ordered if row['function'] in auxiliary_names]
    wk.packed(args.out/'per-function.jsonl.gz', ''.join(json.dumps(row)+'\n' for row in ordered).encode())
    summary = dict(scope='all emitted assembly definitions; not a whole-image headline',
                   lifted=len(originals), compiled=sum(r['compiled'] for r in originals),
                   admitted=sum(r['admitted'] for r in originals),
                   auxiliaries=len(auxiliaries),auxiliary_compiled=sum(r['compiled'] for r in auxiliaries),
                   auxiliary_admitted=sum(r['admitted'] for r in auxiliaries),
                   functions=ordered, wk_build=str(args.wk_build or args.build),
                   tools_rebuilt=args.rebuild, assembly_archive=str(args.archive))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='functions'}), flush=True)
finally:
    with tarfile.open(args.out.with_name(args.out.name+'.tar.gz'), 'w:gz') as archive:
        archive.add(args.out, arcname=args.out.name)
    shutil.rmtree(args.build)
    shutil.rmtree(args.out)
