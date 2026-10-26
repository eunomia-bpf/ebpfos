#!/usr/bin/env python3
"""Replay a saved load preparation before applying an optional IR diagnostic.

Keep the original closure, driver ordering, compiler and codegen input. This
controller changes no default recipe and infers no admission from compilation.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys

CODE = Path(__file__).resolve().parent
ROOT = CODE.parents[2]
sys.path[:0] = [str(CODE), str(ROOT)]
import run as runner
from scope_object_report import code_sections
from source_callsite_types import SourceCallsiteTypes


def measure(config, work, raw):
    from scope_fields import FieldTables
    from verdict_protocol import VerdictProtocols
    from tools.kvm_guest import guest
    source = Path(config['source']).resolve()
    runner.KERNEL_BUILD = Path(config['kernel_build']).resolve()
    identity = json.load(gzip.open(source / 'identity.json.gz', 'rt'))
    if runner.digest(runner.image_btf()) != identity['input']['vmlinux.btf']:
        raise ValueError('saved permissions require their matching image BTF')
    facts = json.loads((raw / 'input-comparison.json').read_text())
    if not all(row['replay_ELF_equal_saved'] for row in facts):
        raise ValueError('load comparison requires exact saved objects')
    tables, protocols = FieldTables(source), VerdictProtocols(source, {})
    additions = {}
    if config.get('F_additions'):
        for line in gzip.decompress(Path(config['F_additions']).read_bytes()).splitlines(keepends=True)[1:]:
            if line.strip(): additions.setdefault(line.split(b'\t')[0].decode(), []).append(line)
    files = {'loader': work / 'compiler/loader'}; entries = []; launch = ''
    for fact in facts:
        index, name = fact['id'], fact['function']
        variants = ['control', 'selectors']
        if name in additions: variants += ['control-F', 'selectors-F']
        for variant in variants:
            number = len(entries); mode = variant.removesuffix('-F')
            data = gzip.decompress((raw / str(index) / (mode + '.o.gz')).read_bytes())
            fields = tables.compact(index, data, protocols)
            if fields is None: raise ValueError('cannot preserve original bound permissions')
            added = additions.get(name, []) if variant.endswith('-F') else []
            fields += b''.join(added)
            obj = work / (str(number) + '.o'); obj.write_bytes(data)
            table = work / (str(number) + '.fields'); table.write_bytes(fields)
            files[obj.name] = obj; files[table.name] = table
            (raw / (str(number) + '-fields.tsv.gz')).write_bytes(gzip.compress(fields))
            entries.append(dict(index=number, source_id=index, function=name, variant=variant,
                                F_added_rows=len(added)))
            launch += f'/loader /{obj.name} /output/{number} /{table.name} > /output/{number}.libbpf 2>&1\necho $? > /output/{number}.loader-rc\n'
    launch += 'echo 0 > /output/launch.rc\n'
    (raw / 'load-entries.json').write_text(json.dumps(entries, indent=2))
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw / 'guest-memory.txt').write_text(memory)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('insufficient available memory for KVM')
    guest(work, raw, runner.image_binary(), files, launch, 'matched',
          timeout_seconds=240, retire_staging=True)
    rows = []
    for entry in entries:
        prefix = raw / 'matched' / str(entry['index'])
        read = lambda suffix: gzip.decompress(Path(str(prefix) + suffix + '.gz').read_bytes())
        if read('.loader-rc').strip() != b'0':
            raise RuntimeError('loader process did not complete: ' + str(prefix))
        row = dict(entry, id=entry['index'], compiled=True)
        runner.apply_verdict(row, json.loads(read('.json')), read('.verifier').decode(), read('.libbpf').decode())
        rows.append(row)
    (raw / 'loads.json').write_text(json.dumps(rows, indent=2))
    print(json.dumps(rows), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--load-only', action='store_true', help='measure a completed exact preparation in KVM')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work, raw = args.work.resolve(), args.raw.resolve()
    if work.is_relative_to('/workspaces'):
        parser.error('scratch belongs on node disk')
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    if args.load_only:
        measure(config, work, raw)
        return
    source = Path(config['source']).resolve()
    identity = json.load(gzip.open(source / 'identity.json.gz', 'rt'))
    build = work / 'compiler'; build.mkdir(exist_ok=True)
    for name, digest in identity['compiler'].items():
        target = build / name
        if not target.exists():
            target.write_bytes(gzip.decompress((source / 'compiler' / (name + '.gz')).read_bytes()))
            target.chmod(0o755)
        if runner.digest(target) != digest:
            raise ValueError('compiler differs from saved input: ' + name)
    runner.CACHE = None
    runner.KERNEL_BUILD = Path(config['kernel_build']).resolve()
    runner.BPF_CPU = identity['bpf_cpu']
    runner.FROZEN_STAGES = identity['lowering_stages']
    if any('ebpfos-checked-' in stage[2] for stage in runner.FROZEN_STAGES):
        raise ValueError('saved recipe contains retired inserted checks')
    call_types = build / 'source-callsite-types.json'
    call_types.write_bytes(gzip.decompress((source / 'source-callsite-types.json.gz').read_bytes()))
    runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(call_types)
    if runner.digest(runner.image_btf()) != identity['input']['vmlinux.btf']:
        raise ValueError('saved input requires its matching image BTF')
    prepared = Path(config['prepared']).resolve()
    expected = json.load(gzip.open(source / 'prepared-image.json.gz', 'rt'))
    if runner.digest(prepared) != expected['sha256']:
        raise ValueError('prepared source differs from saved input')
    with gzip.open(source / 'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    rows = {int(row['id']): dict(row, verification='pending') for row in
            map(json.loads, gzip.open(source / 'compilation-only.jsonl.gz', 'rt'))}
    selected = {row['function']: index for index, row in rows.items()
                if row['function'] in config['functions']}
    if set(selected) != set(config['functions']):
        raise ValueError('selection missing from saved compiler outcomes')
    for name in ['units', 'objects']:
        target = raw / name
        if not target.exists(): target.symlink_to(source / name, target_is_directory=True)
    for name in ['field-authority.tsv.gz', 'functions.tsv.gz']:
        shutil.copyfile(source / name, raw / name)
    commands, comparisons = [], []
    original_command = runner.cached_command
    def capture(kind, argv, log, inputs, outputs, *extra, **kwargs):
        result = original_command(kind, argv, log, inputs, outputs, *extra, **kwargs)
        if result[0] or kind not in ['link/codegen', 'lower/codegen']:
            return result
        index = int(Path(log).parent.name)
        if index not in selected.values(): return result
        before = Path(inputs['unit']); object_path = Path(outputs['object'])
        prefix = raw / str(index)
        prefix.mkdir(exist_ok=True)
        (prefix / 'codegen-input.bc.gz').write_bytes(gzip.compress(before.read_bytes()))
        (prefix / 'replay.o.gz').write_bytes(gzip.compress(object_path.read_bytes()))
        saved = gzip.decompress((source / 'load-objects' / (str(index) + '.o.gz')).read_bytes())
        comparison = dict(id=index, function=rows[index]['function'],
            replay_ELF_equal_saved=object_path.read_bytes() == saved,
            replay_instructions_equal_saved=code_sections(object_path.read_bytes()) == code_sections(saved),
            variants={})
        for mode in ['control', 'selectors']:
            output = work / (str(index) + '-' + mode + '.bc')
            report = raw / str(index) / (mode + '.jsonl')
            command = [str(Path(config['width_tool']).resolve()), str(before), str(runner.image_btf()),
                       str(output), str(report), mode]
            p = subprocess.run(command, capture_output=True, text=True)
            commands.append(dict(argv=command, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
            (raw / 'candidate-commands.json').write_text(json.dumps(commands, indent=2))
            p.check_returncode()
            obj = work / (str(index) + '-' + mode + '.o')
            command = [str(runner.codegen_binary(build)), *runner.codegen_flags(), str(output), '-o', str(obj)]
            p = subprocess.run(command, capture_output=True, text=True)
            commands.append(dict(argv=command, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
            (raw / 'candidate-commands.json').write_text(json.dumps(commands, indent=2))
            p.check_returncode()
            for leaf, data in [('bc', output.read_bytes()), ('o', obj.read_bytes())]:
                (prefix / (mode + '.' + leaf + '.gz')).write_bytes(gzip.compress(data))
            comparison['variants'][mode] = dict(
                instructions_equal_replay=code_sections(obj.read_bytes()) == code_sections(object_path.read_bytes()),
                reports=[json.loads(line) for line in report.read_text().splitlines()])
        comparisons.append(comparison)
        (raw / 'input-comparison.json').write_text(json.dumps(comparisons, indent=2))
        print(json.dumps(comparison), flush=True)
        return result
    runner.cached_command = capture
    memory = subprocess.check_output(['free', '-g'], text=True)
    (raw / 'start-memory.txt').write_text(memory)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('insufficient available memory for preparation')
    runner.assemble_all(build, raw, prepared, inventory, rows, 1,
                        indices=list(selected.values()), retry_resources=False)
    (raw / 'preparation.json').write_text(json.dumps([rows[i] for i in selected.values()], indent=2))
    (raw / 'config.json').write_text(json.dumps(config, indent=2))
    print(json.dumps(dict(selected=len(selected), prepared=len(comparisons),
        exact_saved_instruction_replays=sum(r['replay_instructions_equal_saved'] for r in comparisons),
        new_KVM_runs=0, whole_image_gain=False)), flush=True)


if __name__ == '__main__':
    main()
