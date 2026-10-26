#!/usr/bin/env python3
"""Compare an entire selected compiler class with retained source preparation.

The two compiler directories and prepared image are explicit inputs. Compile
failures, source closure obligations and unmatched census objects remain visible.
This is a class experiment, not a second whole-image census or an admission gate.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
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
    path.write_text(json.dumps(value, indent=2)+'\n')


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
    identity = json.load(gzip.open(source/'identity.json.gz', 'rt'))
    runner.CACHE = None; runner.BPF_CPU = identity['bpf_cpu']
    runner.FROZEN_STAGES = identity['lowering_stages']
    runner.KERNEL_BUILD = Path(config['source_image_BTF']).resolve().parent
    records = []; lock = threading.Lock()

    for mode in ['before', 'after']:
        build = Path(config['compiler_'+mode])
        runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(build/'source-callsite-types.json')
        inputs = work/('inputs-'+mode); inputs.mkdir(exist_ok=True)
        memory = subprocess.check_output(['free', '-g'], text=True)
        (raw/(mode+'-memory.txt')).write_text(memory)
        if int(memory.splitlines()[1].split()[-1]) < 6: raise RuntimeError('insufficient available memory')
        argv = [str(build/'units'), '--input', config['prepared'], '--out', str(inputs),
                '--select-function', ','.join(names)]
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True)
        (raw/(mode+'-extract.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=argv, rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr))
        p.check_returncode()
        inventory = {r['function']: r['id'] for r in csv.DictReader((inputs/'functions-0.tsv').open(), delimiter='\t')}
        if set(inventory) != set(names): raise ValueError('incomplete source class extraction')
        def compile_one(name):
            index = inventory[name]; folder = work/(mode+'-'+index); folder.mkdir(exist_ok=True)
            logs = raw/(mode+'-'+index); logs.mkdir(exist_ok=True)
            stage, diagnostic, obj = runner.lower(build, inputs/(index+'.bc'), folder, logs)
            record = dict(mode=mode, function=name, source_id=int(index),
                          compiled=obj is not None, stage=stage, diagnostic=diagnostic)
            paths = [('source.bc', inputs/(index+'.bc'))]
            if obj:
                paths.extend([('lowered.bc', runner.final_lowered_unit(folder, runner.FROZEN_STAGES)),
                              ('object.o', obj)])
            for leaf, path in paths:
                (raw/(mode+'-'+index+'-'+leaf+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
            with lock:
                records.append(record); save(raw/'compilation.json', records)
                print(mode, name, stage, flush=True)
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


if __name__ == '__main__':
    main()
