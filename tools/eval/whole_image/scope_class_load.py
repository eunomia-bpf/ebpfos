"""Load both compiler variants of a measured class using the saved WK recipe.

Keep original source/compiled closures, authority and actual driver inputs.
Preparation stops remain distinct from verifier attempts and admissions.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

import run as runner
from linked_authority import emit
from scope_fields import FieldTables
from source_callsite_types import SourceCallsiteTypes
from verdict_protocol import VerdictProtocols
from tools.kvm_guest import guest


def save(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n')


def memory(raw, label):
    value = subprocess.check_output(['free', '-g'], text=True)
    (raw/(label+'-memory.txt')).write_text(value)
    if int(value.splitlines()[1].split()[-1]) < 6: raise RuntimeError('insufficient available memory')


def kernel_directory(config):
    # Resolve the directory, not the vmlinux file: retained images commonly
    # give that filename a symlink to a separately named raw artifact.
    return Path(config.get('kernel_build', Path(config['image_BTF']).parent)).resolve()


def variant_facts(facts, extra_facts, mode):
    """A failed variant supersedes its saved successful baseline too."""
    return {row['source_id']: row for row in [*facts, *extra_facts] if row['mode'] == mode}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--phase', choices=['prepare', 'load'], required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    work, raw = args.work.resolve(), args.raw.resolve()
    if work.is_relative_to('/workspaces'): parser.error('scratch belongs on node disk')
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    source = Path(config['source']); compiled = Path(config['class_results'])
    identity = json.load(gzip.open(source/'identity.json.gz', 'rt'))
    runner.CACHE = None; runner.BPF_CPU = identity['bpf_cpu']; runner.FROZEN_STAGES = identity['lowering_stages']
    runner.KERNEL_BUILD = kernel_directory(config)
    if args.phase == 'prepare':
        facts = json.loads((compiled/'compilation.json').read_text())
        extra = Path(config['extra_class_results']) if config.get('extra_class_results') else None
        extra_facts = json.loads((extra/'compilation.json').read_text()) if extra else []
        with gzip.open(source/'functions.tsv.gz', 'rt') as stream:
            inventory = list(csv.DictReader(stream, delimiter='\t'))
        originals = {int(r['id']): r for r in map(json.loads, gzip.open(source/'compilation-only.jsonl.gz', 'rt'))}
        tables, protocols = FieldTables(source), VerdictProtocols(source, {})
        entries = []; stops = []; commands = []
        for mode in config.get('modes', ['before', 'after']):
            build = Path(config['compiler_'+mode]); runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(build/'source-callsite-types.json')
            directory = raw/mode; directory.mkdir(exist_ok=True)
            units, objects = work/(mode+'-units'), work/(mode+'-objects')
            units.mkdir(exist_ok=True); objects.mkdir(exist_ok=True)
            for folder, original in [(units, source/'units'), (objects, source/'objects')]:
                for old in original.glob('*.gz'):
                    target = folder/old.name
                    if not target.exists(): target.symlink_to(old.resolve())
            observations = variant_facts(facts, extra_facts, mode)
            available = [observations[r['source_id']] for r in facts
                         if r['mode']==mode and observations[r['source_id']]['compiled']]
            selected = [r for r in available if not config.get('selected_names') or r['function'] in config['selected_names']]
            providers = [(r, compiled) for r in available]
            providers += [(r, extra) for r in extra_facts if r['mode']==mode and r['compiled']]
            for row, origin in providers:
                index = str(row['source_id'])
                for folder, leaf, suffix in [(units, 'lowered.bc', '.bc.gz'), (objects, 'object.o', '.o.gz')]:
                    target = folder/(index+suffix); target.unlink(missing_ok=True)
                    target.symlink_to((origin/(mode+'-'+index+'-'+leaf+'.gz')).resolve())
            (directory/'units').symlink_to(units); (directory/'objects').symlink_to(objects)
            for leaf in ['functions.tsv.gz', 'field-authority.tsv.gz']:
                shutil.copyfile(source/leaf, directory/leaf)
            rows = {i: dict(r, verification='pending') for i,r in originals.items()}
            for index, row in observations.items():
                rows[index]['compiled'] = row['compiled']
                if not row['compiled']:
                    # These are work-directory symlinks, not saved artifacts.
                    # Keeping a baseline provider would mix compiler variants.
                    (units/(str(index)+'.bc.gz')).unlink(missing_ok=True)
                    (objects/(str(index)+'.o.gz')).unlink(missing_ok=True)
            original_command = runner.cached_command
            def capture(kind, argv, log, inputs, outputs, *extra, **kwargs):
                result = original_command(kind, argv, log, inputs, outputs, *extra, **kwargs)
                if not result[0] and kind in ['lower/codegen', 'link/codegen']:
                    index = Path(log).parent.name
                    for leaf, path in [('driver.bc', inputs['unit']), ('load.o', outputs['object'])]:
                        (raw/(mode+'-'+index+'-'+leaf+'.gz')).write_bytes(gzip.compress(Path(path).read_bytes()))
                return result
            runner.cached_command = capture
            try:
                memory(raw, mode+'-assembly')
                runner.assemble_all(build, directory, config['prepared'], inventory, rows,
                    config.get('jobs', 2), indices=[r['source_id'] for r in selected], retry_resources=False)
            finally: runner.cached_command = original_command
            save(raw/(mode+'-assembly.json'), [rows[r['source_id']] for r in selected])
            def prepare_fields(row):
                index = row['source_id']; obj = raw/(mode+'-'+str(index)+'-load.o.gz')
                if not obj.exists():
                    return None, dict(mode=mode, function=row['function'], source_id=index,
                                      preparation=rows[index]), None
                folder = work/(mode+'-'+str(index)); folder.mkdir(exist_ok=True)
                blob = gzip.decompress(obj.read_bytes()); (folder/'load.o').write_bytes(blob)
                driver = raw/(mode+'-'+str(index)+'-driver.bc.gz')
                (folder/'driver.bc').write_bytes(gzip.decompress(driver.read_bytes()))
                fields = tables.compact_common(blob, protocols)
                if fields is None: raise RuntimeError('cannot preserve original permissions')
                original = folder/'original.fields'; original.write_bytes(fields)
                relocated = folder/'relocated.fields'; mapping = raw/(mode+'-'+str(index)+'-type-map.csv')
                argv = [str(build/'field-relocate'), config['source_image_BTF'], config['image_BTF'],
                        str(original), str(relocated), str(mapping)]
                p = subprocess.run(argv, capture_output=True, text=True)
                command = dict(argv=argv, rc=p.returncode, stdout=p.stdout, stderr=p.stderr)
                if p.returncode:
                    return None, dict(mode=mode, function=row['function'], source_id=index,
                                      preparation=dict(stage='field-relocation', rc=p.returncode,
                                                       diagnostic=p.stderr)), command
                emit(runner, build, folder/'driver.bc', folder, raw/(mode+'-fields-'+str(index)))
                header, _, body = (folder/'linked-fields.tsv').read_bytes().partition(b'\n')
                if header != b'function\tbtf_id\toffset\tsize': raise RuntimeError('invalid fields')
                fields = relocated.read_bytes()+body; (folder/'fields.tsv').write_bytes(fields)
                (raw/(mode+'-'+str(index)+'-fields.tsv.gz')).write_bytes(gzip.compress(fields))
                return dict(mode=mode, function=row['function'], source_id=index), None, command
            with ThreadPoolExecutor(max_workers=config.get('jobs', 2)) as pool:
                for entry, stop, command in pool.map(prepare_fields, selected):
                    if entry is not None: entries.append(dict(entry, index=len(entries)))
                    if stop is not None: stops.append(stop)
                    if command is not None: commands.append(command)
            save(raw/'field-commands.json', commands)
            save(raw/'entries.json', entries); save(raw/'preparation-stops.json', stops)
            print(mode, 'prepared', len([e for e in entries if e['mode']==mode]), flush=True)
        return
    entries = json.loads((raw/'entries.json').read_text()); build = Path(config['compiler_after'])
    files = {'loader': build/'loader'}
    # The saved C-prepared source requires its ordinary native interfaces in
    # both arms, as in the parent census. Reuse the shared cold module loader.
    from tools.componentizer.scope.prepare import stage_native_module
    launch = stage_native_module(source, work)
    if launch:
        files['scope-native.ko'] = work/'scope-native.ko'
    for row in entries:
        n = row['index']; folder = work/(row['mode']+'-'+str(row['source_id']))
        files[str(n)+'.o'] = folder/'load.o'; files[str(n)+'.fields'] = folder/'fields.tsv'
        launch += f'/loader /{n}.o /output/{n} /{n}.fields > /output/{n}.libbpf 2>&1\necho $? > /output/{n}.loader-rc\n'
    launch += 'echo 0 > /output/launch.rc\n'
    memory(raw, 'class-guest')
    guest(work, raw, Path(config['image']), files, launch, 'class', timeout_seconds=config.get('guest_timeout', 1200), retire_staging=True)
    result = []
    for entry in entries:
        prefix = raw/'class'/str(entry['index'])
        def read(suffix): return gzip.decompress(Path(str(prefix)+suffix+'.gz').read_bytes())
        if read('.loader-rc').strip() != b'0': raise RuntimeError('incomplete loader')
        log, libbpf = read('.verifier').decode(), read('.libbpf').decode()
        row = dict(entry, compiled=True, protocol_rule_used='kernel protocol loop state covered' in log)
        runner.apply_verdict(row, json.loads(read('.json')), log, libbpf); result.append(row)
    save(raw/'loads.json', result)
