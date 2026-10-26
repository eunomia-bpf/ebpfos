#!/usr/bin/env python3
"""Replay one linker off/on over the frozen names without changing the census.

Uses existing source units, drivers, code generation and field analysis. This
host preparation diagnostic does not supply KVM verdicts or binding proofs.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import time

CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path.insert(0, str(CODE)); sys.path.insert(0, str(ROOT))
import run as runner
from scope_btf_compare import compare, extensions, types
from scope_codegen import sections
from scope_object_report import code_sections
from source_callsite_types import SourceCallsiteTypes


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))
    temporary.replace(path)


def memory():
    while True:
        output = subprocess.check_output(['free', '-g'], text=True)
        available = int(next(line for line in output.splitlines() if line.startswith('Mem:')).split()[-1])
        if available >= 6:
            return dict(free_g=output, recorded_at=time.time())
        print('compiler replay waiting:', available, 'GB available; minimum is 6', flush=True)
        time.sleep(10)



def audit_replay(raw, report):
    """Check all frozen replay pairs, including type and field metadata.

    This reads completed host preparation only. No verifier verdict or
    source-body execution follows from an equal pair.
    """
    config = read(raw/'config.json.gz')
    summary = read(raw/'summary.json.gz')
    frozen = read(Path(config['frozen']))
    source = Path(config['source'])
    with gzip.open(source/'compilation-only.jsonl.gz', 'rt') as stream:
        baseline = {row['function']: row for line in stream if (row := json.loads(line))}
    names = set().union(*(set(cohort) for cohort in frozen.values()))
    expected = {int(baseline[name]['id']) for name in names if baseline[name]['compiled']}
    receipts = {int(path.name.split('.')[0]): path for path in (raw/'comparisons').glob('*.json.gz')}
    if expected != receipts.keys() or summary['completed'] != len(expected):
        raise ValueError('completed replay does not cover every compiled frozen name')
    report.mkdir(parents=True, exist_ok=True)
    audit = raw/'audit'; audit.mkdir(exist_ok=True)
    records, failures, changed = [], [], []
    for index in sorted(expected):
        original = read(receipts[index])
        rows = {label: read(raw/label/'rows'/f'{index}.json.gz') for label in ['off', 'on']}
        row = dict(id=index, function=original['function'],
                   off_prepared=rows['off']['verification']=='ready',
                   on_prepared=rows['on']['verification']=='ready',
                   ELF_equal=None, instructions_equal=None, non_BTF_sections_equal=None,
                   BTF_type_graph_equal=None, BTF_extensions_equal=None, field_declarations_equal=None,
                   changed_type_IDs=0, func_records=0, line_records=0, core_records=0)
        for label, prepared in [('off', row['off_prepared']), ('on', row['on_prepared'])]:
            if prepared: continue
            saved = rows[label]
            failures.append(dict(id=index, function=row['function'], case=label,
                                 verification=saved['verification'],
                                 message=saved.get('verifier_message', saved.get('message', '')),
                                 host_preparation_failure=True, verifier_rejection=False))
        if row['off_prepared'] and row['on_prepared']:
            objects = [gzip.decompress((raw/label/'load-objects'/f'{index}.o.gz').read_bytes())
                       for label in ['off', 'on']]
            old, new = [sections(data) for data in objects]
            fields = [gzip.decompress((raw/label/'link'/str(index)/'field-authority.tsv.gz').read_bytes())
                      for label in ['off', 'on']]
            row.update(ELF_equal=objects[0]==objects[1],
                       instructions_equal=code_sections(objects[0])==code_sections(objects[1]),
                       non_BTF_sections_equal={k:v for k,v in old.items() if k not in {'.BTF', '.BTF.ext'}} ==
                                              {k:v for k,v in new.items() if k not in {'.BTF', '.BTF.ext'}},
                       field_declarations_equal=fields[0]==fields[1],
                       BTF_type_graph_equal=True, BTF_extensions_equal=True,
                       changed_type_IDs=0, func_records=0, line_records=0, core_records=0)
            if objects[0] != objects[1]:
                graph = compare(types(old['.BTF']), types(new['.BTF']))
                row['BTF_type_graph_equal'] = graph['exact_bijection']
                if graph['exact_bijection']:
                    before_ext = extensions(old.get('.BTF.ext'), old['.BTF'], graph['mapping'])
                    after_ext = extensions(new.get('.BTF.ext'), new['.BTF'])
                    row['BTF_extensions_equal'] = before_ext == after_ext
                    row['changed_type_IDs'] = graph['changed_type_IDs']
                    for kind in ['func', 'line', 'core']:
                        row[kind+'_records'] = sum(len(items) for label, _, items in (before_ext or []) if label==kind)
                    packed(audit/'extensions'/f'{index}.json.gz', dict(before=before_ext, after=after_ext))
                else:
                    row['BTF_extensions_equal'] = False
                packed(audit/'type-mappings'/f'{index}.json.gz', graph)
                for label in ['off', 'on']:
                    target = audit/'inputs'/str(index)/label; target.mkdir(parents=True, exist_ok=True)
                    for source_path, leaf in [(raw/label/'load-objects'/f'{index}.o.gz', 'object.o.gz'),
                                              (raw/label/'link'/str(index)/'field-authority.tsv.gz', 'field-authority.tsv.gz')]:
                        if not (target/leaf).exists():
                            try: os.link(source_path, target/leaf)
                            except OSError: shutil.copyfile(source_path, target/leaf)
                changed.append(row)
            if not all(row[key] for key in ['instructions_equal', 'non_BTF_sections_equal',
                                           'field_declarations_equal', 'BTF_type_graph_equal', 'BTF_extensions_equal']):
                packed(audit/'failed-pair.json.gz', row)
                raise ValueError('frozen replay pair changed code, fields or resolved metadata: '+str(index))
        records.append(row)
    for name in sorted(names):
        if not baseline[name]['compiled']:
            records.append(dict(id=int(baseline[name]['id']), function=name, baseline_compiled=False,
                                off_prepared=False, on_prepared=False, unchanged_uncompiled=True))
    paired = [r for r in records if r['off_prepared'] and r['on_prepared']]
    result = dict(frozen_names=len(names), compiled_names=len(expected),
                  unchanged_uncompiled=len(names)-len(expected), both_prepared=len(paired),
                  byte_equal_ELFs=sum(r['ELF_equal'] for r in paired), renumbered_ELFs=len(changed),
                  off_ready_on_failure=sum(r['off_prepared'] and not r['on_prepared'] for r in records),
                  off_failure_on_ready=sum(not r['off_prepared'] and r['on_prepared'] for r in records),
                  both_preparation_failure=sum(not r['off_prepared'] and not r['on_prepared'] for r in records if not r.get('unchanged_uncompiled')),
                  **{key:sum(r[key] for r in paired) for key in ['changed_type_IDs', 'func_records', 'line_records', 'core_records']},
                  new_compiler_calls=0, new_KVM_runs=0, binding_replay=False, whole_image_gain_measured=False)
    cohorts = []
    for label, cohort in frozen.items():
        cohort_names = set(cohort)
        selected = [r for r in records if r['function'] in cohort_names]
        common = [r for r in selected if r['off_prepared'] and r['on_prepared']]
        cohorts.append(dict(list=label, names=len(cohort), compiled_names=sum(not r.get('unchanged_uncompiled', False) for r in selected),
                            both_prepared=len(common), ELF_equal=sum(r['ELF_equal'] for r in common),
                            BTF_renumbered=sum(not r['ELF_equal'] for r in common),
                            instructions_equal=sum(r['instructions_equal'] for r in common),
                            field_declarations_equal=sum(r['field_declarations_equal'] for r in common),
                            off_ready_on_failure=sum(r['off_prepared'] and not r['on_prepared'] for r in selected),
                            off_failure_on_ready=sum(not r['off_prepared'] and r['on_prepared'] for r in selected), binding_replay=False))
    def table(name, values):
        keys = list(dict.fromkeys(key for row in values for key in row))
        with (report/name).open('w') as stream:
            writer = csv.DictWriter(stream, keys, lineterminator='\n'); writer.writeheader(); writer.writerows(values)
        if (report/name).stat().st_size > 1000000: raise ValueError('CSV exceeds repository evidence limit')
    table('results.csv', [result]); table('frozen.csv', cohorts)
    table('metadata.csv', changed); table('failures.csv', failures)
    for offset in range(0, len(records), 1000): table(f'functions-{offset//1000:02d}.csv', records[offset:offset+1000])
    packed(audit/'records.json.gz', records); packed(audit/'summary.json.gz', result)
    packed(audit/'failures.json.gz', failures); packed(audit/'frozen.json.gz', cohorts)
    (report/'config.json').write_text(json.dumps(dict(source_replay=str(raw), source_config=config,
        new_compiler_calls=0, new_KVM_runs=0, binding_replay=False, summary=result), indent=2)+'\n')
    print(json.dumps(result), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    for name in ['source', 'frozen', 'linker', 'kernel-build', 'work']:
        parser.add_argument('--'+name, type=Path)
    parser.add_argument('--audit-only', action='store_true')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--wait', action='store_true')
    parser.add_argument('--batch-size', type=int, default=16)
    args = parser.parse_args()
    if args.audit_only:
        if args.report is None: parser.error('--audit-only needs --report')
        while args.wait and not (args.raw/'summary.json.gz').exists():
            print('waiting for complete frozen linker replay', flush=True); time.sleep(30)
        audit_replay(args.raw.resolve(), args.report)
        return
    if any(getattr(args, name.replace('-', '_')) is None for name in ['source', 'frozen', 'linker', 'kernel-build', 'work']):
        parser.error('replay needs --source, --frozen, --linker, --kernel-build and --work')
    if args.batch_size < 1:
        parser.error('batch size must be positive')
    source, work, raw = [path.resolve() for path in (args.source, args.work, args.raw)]
    if work.is_relative_to('/workspaces'):
        parser.error('compiler scratch belongs on node disk')
    start_memory = memory()
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    identity = read(source/'identity.json.gz')
    runner.KERNEL_BUILD = args.kernel_build.resolve()
    for path, key in [(runner.image_binary(), 'image.bzImage'), (runner.image_btf(), 'vmlinux.btf')]:
        if runner.digest(path) != identity['input'][key]:
            raise ValueError('source image changed')
    runner.CACHE = None
    runner.BPF_CPU = identity['bpf_cpu']
    call_types = work/'callsite-types.json'
    call_types.write_bytes(gzip.decompress((source/'source-callsite-types.json.gz').read_bytes()))
    runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(call_types)
    with gzip.open(source/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    with gzip.open(source/'compilation-only.jsonl.gz', 'rt') as stream:
        baseline = {int(row['id']): row for line in stream if (row := json.loads(line))}
    frozen = read(args.frozen)
    names = set().union(*(set(cohort) for cohort in frozen.values()))
    by_name = {row['function']: index for index, row in baseline.items()}
    if names - by_name.keys():
        raise ValueError('frozen names missing from source inventory')
    selected = sorted(by_name[name] for name in names if baseline[by_name[name]]['compiled'])
    config = dict(source=str(source), frozen=str(args.frozen.resolve()),
                  frozen_SHA256=runner.digest(args.frozen),
                  cohorts={label: len(cohort) for label, cohort in frozen.items()},
                  unique_names=len(names), compiled_names=len(selected),
                  unchanged_uncompiled_names=len(names)-len(selected),
                  candidate_linker=str(args.linker.resolve()), candidate_SHA256=runner.digest(args.linker),
                  source_identity=identity, start_memory=start_memory,
                  KVM_runs=0, compiler_default_changed=False, whole_image_gain_measured=False)
    if (raw/'config.json.gz').exists():
        previous = read(raw/'config.json.gz')
        for key in ['source', 'frozen_SHA256', 'candidate_SHA256', 'source_identity']:
            if previous[key] != config[key]:
                raise ValueError('replay input changed: '+key)
    else:
        packed(raw/'config.json.gz', config)
    # Enforce the repository start floor at every compiler subprocess. This
    # wrapper changes scheduling only, not commands or their timeouts.
    invoke = runner.invoke
    def guarded_invoke(*argv, **kwargs):
        memory()
        return invoke(*argv, **kwargs)
    runner.invoke = guarded_invoke
    cases = {}
    for label, enabled in [('off', False), ('on', True)]:
        build = work/label; output = raw/label
        build.mkdir(exist_ok=True); output.mkdir(exist_ok=True)
        for leaf in ['link', 'load-objects']:
            (output/leaf).mkdir(exist_ok=True)
        for leaf in ['units', 'objects']:
            path = output/leaf
            if not path.exists(): path.symlink_to(source/leaf, target_is_directory=True)
        for name, digest in identity['compiler'].items():
            if name == 'linker': continue
            path = build/name
            if not path.exists():
                path.write_bytes(gzip.decompress((source/'compiler'/(name+'.gz')).read_bytes()))
                path.chmod(0o755)
            if runner.digest(path) != digest: raise ValueError('source compiler changed: '+name)
        wrapper = build/'linker'
        wrapper.write_text('#!/usr/bin/python3\nimport os,sys\np='+repr(str(args.linker.resolve()))+
                           '\nos.execv(p,[p,'+repr('--reuse-unit-linker='+str(enabled).lower())+']+sys.argv[1:])\n')
        wrapper.chmod(0o755)
        rows = {index: dict(id=index, function=row['function'], compiled=row['compiled'],
                            admitted=False, verification='pending' if row['compiled'] else 'not_compiled')
                for index, row in baseline.items()}
        cases[label] = build, output, rows
    completed = []
    for offset in range(0, len(selected), args.batch_size):
        chunk = selected[offset:offset+args.batch_size]
        for label, (build, output, rows) in cases.items():
            pending = []
            for index in chunk:
                saved = output/'rows'/f'{index}.json.gz'
                if saved.exists(): rows[index] = read(saved)
                else: pending.append(index)
            if pending:
                packed(raw/'progress.json.gz', dict(stage='preparing', case=label,
                       selected=len(selected), completed=len(completed), chunk=chunk, updated_at=time.time()))
                start = time.monotonic()
                runner.assemble_all(build, output, None, inventory, rows, 1,
                                    indices=pending, retry_resources=False, standalone_units=True)
                for index in pending: packed(output/'rows'/f'{index}.json.gz', rows[index])
                packed(output/'batches'/f'{offset}.json.gz', dict(indices=pending, elapsed_seconds=time.monotonic()-start))
        for index in chunk:
            receipt = raw/'comparisons'/f'{index}.json.gz'
            if receipt.exists():
                completed.append(index)
                continue
            off, on = [cases[label][2][index] for label in ['off', 'on']]
            result = dict(id=index, function=baseline[index]['function'],
                          off_prepared=off['verification']=='ready', on_prepared=on['verification']=='ready',
                          KVM_runs=0, binding_replay=False)
            if result['off_prepared'] and result['on_prepared']:
                old, new = [gzip.decompress((cases[label][1]/'load-objects'/f'{index}.o.gz').read_bytes()) for label in ['off', 'on']]
                before_sections, after_sections = sections(old), sections(new)
                result.update(ELF_equal=old==new, instructions_equal=code_sections(old)==code_sections(new),
                              changed_sections=sorted(name for name in before_sections.keys()|after_sections.keys()
                                                      if before_sections.get(name)!=after_sections.get(name)))
                if before_sections.get('.BTF') == after_sections.get('.BTF'):
                    result['BTF_status'] = 'byte_equal'
                elif '.BTF' in before_sections and '.BTF' in after_sections:
                    graph = compare(types(before_sections['.BTF']), types(after_sections['.BTF']))
                    result['BTF_status'] = graph['status']
                    packed(raw/'type-mappings'/f'{index}.json.gz', graph)
                else: result['BTF_status'] = 'missing'
            packed(receipt, result)
            completed.append(index)
        packed(raw/'progress.json.gz', dict(stage='comparing', selected=len(selected),
               completed=len(completed), updated_at=time.time()))
        print('frozen linker comparisons', len(completed), '/', len(selected), flush=True)
    packed(raw/'summary.json.gz', dict(completed=len(completed), selected=len(selected),
           whole_image_gain_measured=False, KVM_runs=0, binding_replay=False, completed_at=time.time()))


if __name__ == '__main__':
    main()
