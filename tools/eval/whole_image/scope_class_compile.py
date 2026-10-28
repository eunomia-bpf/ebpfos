"""Compare an entire selected compiler class with retained source preparation.

The two compiler directories and prepared image are explicit inputs. Compile
failures, source closure obligations and unmatched census objects remain visible.
This is a class experiment, not a second whole-image census or an admission gate.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import shutil
import json
from pathlib import Path
import subprocess
import threading
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import run as runner
from scope_object_report import code_sections
from source_callsite_types import SourceCallsiteTypes


def save(path, value):
    pending = path.with_name(path.name+'.tmp')
    pending.write_text(json.dumps(value, indent=2)+'\n')
    pending.replace(path)


def canonical_function_ids(source, names):
    """Keep the source census IDs when native imports reorder extraction."""
    with gzip.open(Path(source)/'functions.tsv.gz', 'rt') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    ids = {row['function']: int(row['id']) for row in rows}
    if len(ids) != len(rows):
        raise ValueError('source census has ambiguous function names')
    missing = set(names) - set(ids)
    if missing:
        raise ValueError('class function absent from source census: ' + ','.join(sorted(missing)))
    return {name: ids[name] for name in names}


def saved_baseline(source, raw, names, canonical_ids):
    """Reuse completed baseline artifacts under their original census IDs."""
    with gzip.open(source/'compilation-only.jsonl.gz', 'rt') as stream:
        saved = {r['function']: r for line in stream if (r := json.loads(line))}
    records = []
    for name in names:
        row = saved[name]; index = str(canonical_ids[name])
        records.append(dict(mode='before', function=name, source_id=int(index),
                            compiled=row['compiled'], stage=row['compiler_stage'],
                            diagnostic=row.get('compiler_diagnostic', ''), reused_saved_unit=True))
        if row['compiled']:
            for directory, suffix, leaf in [('units', '.bc.gz', 'lowered.bc'),
                                            ('objects', '.o.gz', 'object.o')]:
                shutil.copyfile(source/directory/(index+suffix), raw/('before-'+index+'-'+leaf+'.gz'))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'work']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    work, raw = args.work.resolve(), args.raw.resolve()
    if work.is_relative_to('/workspaces'): parser.error('scratch belongs on node disk')
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    selected = json.loads(Path(config['selection']).read_text())
    names = [r['function'] for r in selected]
    source = Path(config['source'])
    expected_before = config.get('prepared_before_sha256')
    before_source = Path(config.get('prepared_before', config['prepared']))
    if expected_before and runner.digest(before_source) != expected_before:
        raise ValueError('before prepared source differs from the recorded preparation phase')
    canonical_ids = canonical_function_ids(source, names)
    identity = json.load(gzip.open(source/'identity.json.gz', 'rt'))
    runner.CACHE = None; runner.BPF_CPU = identity['bpf_cpu']
    runner.FROZEN_STAGES = identity['lowering_stages']
    runner.KERNEL_BUILD = Path(config['source_image_BTF']).resolve().parent
    records = []; lock = threading.Lock()

    if config.get('reuse_saved_before'):
        # Reuse a completed compiler phase rather than recompiling identical
        # baseline inputs. The config still identifies its preparation phase.
        records.extend(saved_baseline(source, raw, names, canonical_ids))
        save(raw/'compilation.json', records)

    for mode in (['after'] if config.get('reuse_saved_before') else ['before', 'after']):
        runner.FROZEN_STAGES = config.get('stages_'+mode, identity['lowering_stages'])
        native_set = config.get('native_set_'+mode)
        runner.NATIVE_SET = Path(native_set) if native_set else None
        build = Path(config['compiler_'+mode])
        runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(build/'source-callsite-types.json')
        retained_inputs = config.get('extracted_inputs_'+mode)
        inputs = Path(retained_inputs) if retained_inputs else work/('inputs-'+mode)
        inputs.mkdir(exist_ok=True)
        memory = subprocess.check_output(['free', '-g'], text=True)
        (raw/(mode+'-memory.txt')).write_text(memory)
        if int(memory.splitlines()[1].split()[-1]) < 6: raise RuntimeError('insufficient available memory')
        prepared = config.get('prepared_'+mode, config['prepared'])
        # Repeated list options avoid Linux's per-argument size limit.
        argv = [str(build/'units'), '--input', prepared, '--out', str(inputs),
                *('--select-function='+name for name in names)]
        if not retained_inputs:
            p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True)
            (raw/(mode+'-extract.log.gz')).write_bytes(gzip.compress(
                json.dumps(dict(argv=argv, rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
            p.check_returncode()
        else:
            save(raw/(mode+'-retained-inputs.json'), dict(directory=str(inputs), prepared=prepared))
        inventory = {r['function']: r['id'] for r in csv.DictReader((inputs/'functions-0.tsv').open(), delimiter='\t')}
        if not set(names) <= set(inventory) or (not retained_inputs and set(inventory) != set(names)):
            raise ValueError('incomplete source class extraction')
        def compile_one(name):
            extraction_id = inventory[name]
            index = str(canonical_ids[name])
            folder = work/(mode+'-'+index); folder.mkdir(exist_ok=True)
            logs = raw/(mode+'-'+index); logs.mkdir(exist_ok=True)
            stage, diagnostic, obj = runner.lower(build, inputs/(extraction_id+'.bc'), folder, logs)
            record = dict(mode=mode, function=name, source_id=int(index), extraction_id=int(extraction_id),
                          compiled=obj is not None, stage=stage, diagnostic=diagnostic)
            paths = [('source.bc', inputs/(extraction_id+'.bc'))]
            if obj:
                paths.extend([('lowered.bc', runner.final_lowered_unit(folder, runner.FROZEN_STAGES)),
                              ('object.o', obj)])
            for leaf, path in paths:
                (raw/(mode+'-'+index+'-'+leaf+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
            with lock:
                records.append(record); save(raw/'compilation.json', records)
                print(mode, name, stage, flush=True)
            shutil.rmtree(folder)
            return record
        with ThreadPoolExecutor(max_workers=config.get('jobs', 2)) as pool:
            list(pool.map(compile_one, names))
    pairs = []
    for name in names:
        a = next(r for r in records if r['mode']=='before' and r['function']==name)
        b = next(r for r in records if r['mode']=='after' and r['function']==name)
        pair = dict(function=name, source_id=a['source_id'], before_compiled=a['compiled'],
                    after_compiled=b['compiled'], before_stage=a['stage'], after_stage=b['stage'],
                    instructions_equal='', ELF_equal='', whole_image=False)
        if a['compiled'] and b['compiled']:
            old = gzip.decompress((raw/('before-'+str(a['source_id'])+'-object.o.gz')).read_bytes())
            new = gzip.decompress((raw/('after-'+str(b['source_id'])+'-object.o.gz')).read_bytes())
            pair.update(instructions_equal=code_sections(old)==code_sections(new), ELF_equal=old==new)
        pairs.append(pair)
    save(raw/'pairs.json', pairs)
