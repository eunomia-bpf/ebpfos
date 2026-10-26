#!/usr/bin/env python3
"""Replay exact source units with the existing direct compiler policy.

A measurement controller only: LLVM passes compile the bodies, the existing
whole-image linker retains real callees, and the existing KVM loader measures
admission. No shared census headline or default compiler recipe is changed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import gzip
import json
from pathlib import Path
import shutil
import sys
import time

CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(ROOT))
import run as runner
from runtime.link.source_checks import checked_stages
from source_callsite_types import SourceCallsiteTypes


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))


def source_blob(source, row):
    digest = row['input_ir_hash']
    return source.parent / 'wk-cache/blobs' / digest[:2] / (digest + '.gz')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--work', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--jobs', type=int, default=8)
    p.add_argument('--guest-jobs', type=int, default=1)
    args = p.parse_args()
    config = json.loads(args.config.read_text())
    work = args.work.resolve(); out = args.out.resolve(); source = Path(config['source_run']).resolve()
    if work.is_relative_to(Path('/workspaces')):
        p.error('compiler scratch must be on node disk')
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    image = Path(config['image_btf']).resolve().parent
    identity = json.loads(gzip.decompress((source / 'identity.json.gz').read_bytes()))
    if runner.digest(image/'vmlinux') != identity['input']['vmlinux.btf'] or runner.digest(image/'arch/x86/boot/bzImage') != identity['input']['image.bzImage']:
        raise ValueError('the source snapshot requires its matching image and BTF')
    build = work / 'compiler'; build.mkdir(exist_ok=True)
    for name in identity['compiler']:
        target = build/name
        if not target.exists():
            target.write_bytes(gzip.decompress((source/'compiler'/(name+'.gz')).read_bytes()));target.chmod(0o755)
    runner.KERNEL_BUILD = image;runner.BPF_CPU = identity.get('bpf_cpu', 'v4');runner.CACHE = None
    call_types = source/'source-callsite-types.json.gz'
    if call_types.exists():
        copied = build/'callsite-types.json';copied.write_bytes(gzip.decompress(call_types.read_bytes()))
        runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(copied)
    else:
        runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(identity.get('source_callsite_types'))
    runner.FROZEN_STAGES = checked_stages(identity['lowering_stages'], 'direct', 'whole_image')
    with gzip.open(source/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    original_rows = []
    for leaf in ['per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz']:
        with gzip.open(source/leaf, 'rt') as stream:
            for line in stream:
                row = json.loads(line)
                original_rows.append({key:row[key] for key in ['id','function','input_ir_hash',
                    'native_entry','compiled','verification','compiler_stage'] if key in row})
    before = {int(row['id']):row for row in original_rows}
    if {int(row['id']) for row in inventory} != set(before):
        raise ValueError('source snapshot lacks complete original and helper outcomes')
    missing = [row['function'] for row in original_rows if not row.get('native_entry') and not source_blob(source,row).is_file()]
    if missing:
        packed(out/'missing-source-inputs.json.gz', dict(functions=missing, count=len(missing)))
        raise FileNotFoundError(f'{len(missing)} exact source inputs are unavailable; see missing-source-inputs.json.gz')
    packed(out/'identity.json.gz', dict(source_snapshot=str(source), source_compiler=identity['git'],
        compiler=identity['compiler'], image_sha256=identity['input']['image.bzImage'],
        image_btf_sha256=identity['input']['vmlinux.btf'], lowering_stages=runner.FROZEN_STAGES,
        source_checks_inserted=False, new_scope_options='', started_at=time.time()))
    for leaf in ['units','objects','rows','compile','link','load-objects','kvm']:
        (out/leaf).mkdir(exist_ok=True)
    shutil.copyfile(source/'field-authority.tsv.gz',out/'field-authority.tsv.gz')
    shutil.copyfile(source/'functions.tsv.gz',out/'functions.tsv.gz')
    rows = {}
    def compile_one(record):
        index = int(record['id']); saved = out/'rows'/f'{index}.json.gz'
        if saved.exists():return index,json.loads(gzip.decompress(saved.read_bytes()))
        old = before[index]
        if old.get('native_entry'):
            packed(saved,old);return index,old
        unit_work = work/'units'/str(index);unit_work.mkdir(parents=True,exist_ok=True)
        unit = unit_work/'source.bc';unit.write_bytes(gzip.decompress(source_blob(source,old).read_bytes()))
        stage,text,obj = runner.lower(build,unit,unit_work,out/'compile'/str(index))
        result = dict(id=index,function=old['function'],compiled=bool(obj),compiler_stage=stage,
            compiler_message=runner.message(text),instructions=None,admitted=False,verification='pending',
            input_ir_hash=old['input_ir_hash'])
        if obj:
            result['instructions'] = runner.instruction_count(obj,old['function'])
            (out/'objects'/f'{index}.o.gz').write_bytes(gzip.compress(obj.read_bytes(),mtime=0))
            final = runner.final_lowered_unit(unit_work,runner.FROZEN_STAGES)
            (out/'units'/f'{index}.bc.gz').write_bytes(gzip.compress(final.read_bytes(),mtime=0))
        packed(saved,result);shutil.rmtree(unit_work)
        return index,result
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(compile_one,record) for record in inventory]
        for future in as_completed(futures):
            index,row=future.result();rows[index]=row
            if len(rows)%100==0:print('direct compilation',len(rows),'/',len(inventory),flush=True)
    runner.packed_rows(out/'compilation-only.jsonl.gz',sorted(rows.values(),key=lambda row:row['id']))
    # standalone_units prevents a second whole-image source parse and keeps
    # each real emitted unit, with its ordinary compiled callee dependencies.
    runner.assemble_all(build,out,None,inventory,rows,args.jobs,standalone_units=True)
    ready=[index for index,row in rows.items()if row['verification']=='ready']
    runner.verify_all(build,out,ready,rows,args.jobs,32,guest_jobs=args.guest_jobs)
    with gzip.open(source/'per-function.jsonl.gz','rt')as stream:
        originals={json.loads(line)['function']for line in stream}
    runner.packed_rows(out/'per-function.jsonl.gz',sorted((row for row in rows.values()if row['function']in originals),key=lambda row:row['id']))
    runner.packed_rows(out/'auxiliary-functions.jsonl.gz',sorted((row for row in rows.values()if row['function']not in originals),key=lambda row:row['id']))
    packed(out/'summary.json.gz',dict(originals=len(originals),compiled=sum(row['compiled']for row in rows.values()if row['function']in originals),
        own_body_admitted=sum(row.get('own_body_verdict')=='admitted'for row in rows.values()if row['function']in originals),
        complete_objects_admitted=sum(row['admitted']for row in rows.values()if row['function']in originals),
        in_place_links_measured=False,completed_at=time.time()))


if __name__=='__main__':
    main()
