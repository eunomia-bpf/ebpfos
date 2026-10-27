#!/usr/bin/env python3
"""Measure a complete selected protocol-loop class with frozen compiler inputs.

The source contract and verifier rule are inputs, not changes made by this
controller. Keep tagged/untagged code and permissions separately comparable.
An optional reference directory supplies an option's saved units, callees,
load objects and fields; the source census still supplies inventory identities.
An optional ordinary module supplies C's native interfaces in each guest.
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
from linked_authority import emit
from scope_fields import FieldTables
from scope_object_report import code_sections
from source_callsite_types import SourceCallsiteTypes
from verdict_protocol import VerdictProtocols
from tools.kvm_guest import guest


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def memory(raw, label):
    value = subprocess.check_output(['free', '-g'], text=True)
    (raw / (label + '-memory.txt')).write_text(value)
    if int(value.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('insufficient available memory; no job started: ' + label)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'raw']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--phase', choices=['prepare', 'effects', 'recompile', 'matched', 'compile', 'fields', 'load'], required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    work, raw = args.work.resolve(), args.raw.resolve()
    if work.is_relative_to('/workspaces'):
        parser.error('scratch belongs on node disk')
    work.mkdir(parents=True, exist_ok=True); raw.mkdir(parents=True, exist_ok=True)
    source, images = Path(config['source']), Path(config['images'])
    reference = Path(config.get('reference', source))
    canonical, build = Path(config['canonical']), work / 'compiler'
    selected = json.loads(Path(config['selection']).read_text())
    identity = json.load(gzip.open(source / 'identity.json.gz', 'rt'))
    runner.CACHE = None; runner.BPF_CPU = identity['bpf_cpu']
    runner.FROZEN_STAGES = identity['lowering_stages']
    runner.SOURCE_CALLSITE_TYPES = SourceCallsiteTypes(build / 'source-callsite-types.json')
    commands = []
    def command(argv, data=None):
        p = subprocess.run(list(map(str, argv)), input=data, capture_output=True, text=True)
        commands.append(dict(argv=p.args, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        save(raw / (args.phase + '-commands.json'), commands)
        p.check_returncode()
        return p.stdout
    if args.phase == 'prepare':
        # Reuse the original image preparation, including source assembly and
        # closed call bindings. Merely extracting a native root changes that
        # source and the placement of the measurement entry.
        sys.path.insert(0, str(ROOT / 'experiments/p-asm-files'))
        from image_input import read_original_elf
        runner.KERNEL_BUILD = Path(config['source_image_BTF']).resolve().parent
        memory(raw, 'global-preparation')
        image = read_original_elf(ROOT / 'results/p-asm-files-20261007.tar.gz',
                                 'p-asm-files-20261007/image.elf', canonical / 'image.bzImage')
        for mode, key in [('plain', 'plain_source'), ('E', 'tagged_source')]:
            memory(raw, mode + '-global-preparation')
            folder = work / ('global-' + mode); folder.mkdir(exist_ok=True)
            logs = raw / ('global-' + mode); logs.mkdir(exist_ok=True)
            for name in ['kop-bindings.so', 'asm-files.so', 'bindings.so', 'loop-counts.so', 'units']:
                if not (folder / name).exists():
                    (folder / name).symlink_to(build / name)
            shutil.copyfile(config['assembly_catalog'], folder / 'assembly-catalog.json')
            environment = dict(runner.environment(),
                EBPFOS_ASM_FILES_CATALOG=str(folder / 'assembly-catalog.json'),
                EBPFOS_ASM_FILES_FEATURES=str(canonical / 'feature-bits.tsv'),
                EBPFOS_ASM_FILES_IMAGE='-', EBPFOS_ASM_FILES_REPORT=str(folder / 'assembly-report.json'))
            rc, text = runner.invoke(['opt-18', '-load-pass-plugin=' + str(build / 'kop-bindings.so'),
                '-load-pass-plugin=' + str(build / 'asm-files.so'),
                '-passes=ebpfos-image-nonnull-source,ebpfos-koperation-bindings,ebpfos-asm-file-batch,verify',
                config[key], '-o', folder / 'assembly.bc'], logs / 'assembly.gz',
                env=environment, timeout=1800, input_bytes=image)
            if rc: raise RuntimeError(text[-2000:])
            bindings = runner.prepare_call_bindings(folder, logs)
            command([build / 'units', '--input', bindings, '--out', folder / 'prepared',
                     '--prepare', '--linker-map', canonical / 'linker.map'])
            print(mode, 'global preparation complete', flush=True)
        return
    if args.phase == 'effects':
        names = [row['function'] for row in selected]; models = {}; decisions = []
        def derive(mode, key, roots, *, closure=False):
            label = mode + ('-complete' if closure else '')
            memory(raw, label + '-effects-extract')
            folder = work / ('effects-native-' + label)
            command([build / 'units', '--input', config[key], '--out', folder,
                     '--select-function', ','.join(roots), '--preserve-root-inlining',
                     *(['--direct-call-closure'] if closure else []),
                     '--linker-map', canonical / 'linker.map'])
            inventory = {row['function']: row['id'] for row in
                         csv.DictReader((folder / 'functions-0.tsv').open(), delimiter='\t')}
            for name in roots:
                unit = folder / (inventory[name] + '.bc'); model = work / (label + '-' + name + '-model.json')
                command([config['reader'], '--input', unit, '--function', name,
                         '--shared-state', '--differential', '--output', model])
                models[mode, name] = json.loads(model.read_text())
                for leaf, data in [('source.bc', unit.read_bytes()), ('model.json', model.read_bytes())]:
                    if closure:
                        previous = raw / (mode + '-' + name + '-' + leaf + '.gz')
                        shutil.copyfile(previous, raw / (mode + '-' + name + '-initial-' + leaf + '.gz'))
                    (raw / (mode + '-' + name + '-' + leaf + '.gz')).write_bytes(gzip.compress(data))
        def check(name):
            return dict(function=name, **{label: json.loads(command([config['checker']],
                json.dumps(dict(old=models['plain', name], new=models[mode, name]))))
                for label, mode in [('unchanged_source', 'plain'), ('tagged_preparation', 'E')]})
        for mode, key in [('plain', 'plain_source'), ('E', 'tagged_source')]:
            derive(mode, key, names)
        decisions = [check(name) for name in names]
        save(raw / 'effects-initial.json', decisions)
        # An extracted declaration cannot justify normalizing its definition's
        # progress record. Supply the real callees from the same source image;
        # the unchanged checker still checks their code and every contract.
        retry = [row['function'] for row in decisions
                 if row['unchanged_source']['allowed'] and
                 row['tagged_preparation'].get('reason') == 'source_interface_differs']
        if retry:
            for mode, key in [('plain', 'plain_source'), ('E', 'tagged_source')]:
                derive(mode, key, retry, closure=True)
            complete = {name: check(name) for name in retry}
            decisions = [complete.get(row['function'], row) for row in decisions]
        save(raw / 'effects-source-preparation.json', dict(direct_call_closure=retry))
        save(raw / 'effects.json', decisions)
        return
    if args.phase == 'recompile':
        # A saved control object can match while its candidate is compiled
        # through a different extracted input. Lower both preparations with
        # the same frozen compiler before attributing a bytecode difference.
        runner.KERNEL_BUILD = Path(config['source_image_BTF']).resolve().parent
        indices = [int(r['image_id']) for r in selected]
        outputs = {}; comparisons = []
        for mode in ['plain', 'E']:
            memory(raw, mode + '-recompile-extract')
            inputs = work / ('recompile-input-' + mode)
            command([build / 'units', '--input', config['prepared_' + mode],
                     '--out', inputs, '--select', ','.join(map(str, indices))])
            for row in selected:
                index = int(row['image_id']); label = mode + '-' + str(index)
                folder = work / ('recompile-' + label); folder.mkdir(exist_ok=True)
                logs = raw / ('recompile-' + label); logs.mkdir(exist_ok=True)
                stage, diagnostic, obj = runner.lower(build, inputs / (str(index) + '.bc'), folder, logs)
                if obj is None: raise RuntimeError(stage + ': ' + diagnostic)
                final = runner.final_lowered_unit(folder, runner.FROZEN_STAGES)
                for leaf, path in [('input.bc', inputs / (str(index) + '.bc')),
                                   ('lowered.bc', final), ('object.o', obj)]:
                    (raw / ('recompile-' + label + '-' + leaf + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
                outputs[mode, index] = obj.read_bytes()
                print('recompiled', label, flush=True)
        for row in selected:
            index = int(row['image_id'])
            old = gzip.decompress((source / 'objects' / (str(index) + '.o.gz')).read_bytes())
            plain, tagged = outputs['plain', index], outputs['E', index]
            comparisons.append(dict(function=row['function'], source_id=index,
                fresh_plain_ELF_equal_saved=plain == old,
                fresh_plain_instructions_equal_saved=code_sections(plain) == code_sections(old),
                fresh_plain_E_instructions_equal=code_sections(plain) == code_sections(tagged),
                whole_image=False, causal_rule_attribution=False))
        save(raw / 'recompile-comparison.json', comparisons)
        return
    if args.phase == 'matched':
        # The complete native source received E before any image preparation.
        # Replay both that preparation and the census's actual load recipe.
        # Successful standalone units keep their real compiled callees; closed
        # roots keep their source closure and driver-before-lowering order.
        with gzip.open(source / 'functions.tsv.gz', 'rt') as stream:
            inventory = list(csv.DictReader(stream, delimiter='\t'))
        original_rows = {int(r['id']): r for r in map(json.loads,
            gzip.open(source / 'compilation-only.jsonl.gz', 'rt'))}
        indices = [int(r['image_id']) for r in selected]
        facts = []
        for mode in config.get('matched_modes', ['plain', 'E']):
            prepared = Path(config['prepared_' + mode])
            if mode == 'plain':
                saved = json.load(gzip.open(source / 'prepared-image.json.gz', 'rt'))
                save(raw / 'prepared-comparison.json', dict(
                    replayed_SHA256=runner.digest(prepared), saved_SHA256=saved['sha256'],
                    bytes_equal=runner.digest(prepared) == saved['sha256']))
            inputs = work / ('input-' + mode)
            per_image = config.get('per_image_unit_lowering', False)
            if mode == 'E' or per_image:
                memory(raw, 'matched-' + mode + '-extract')
                command([build / 'units', '--input', prepared, '--out', inputs,
                         '--select', ','.join(map(str, indices))])
            unit_folder, object_folder = work / ('units-' + mode), work / ('objects-' + mode)
            unit_folder.mkdir(exist_ok=True); object_folder.mkdir(exist_ok=True)
            for folder, original in [(unit_folder, reference / 'units'), (object_folder, reference / 'objects')]:
                for old in original.glob('*.gz'):
                    target = folder / old.name
                    if not target.exists(): target.symlink_to(old.resolve())
            if mode == 'E' and not per_image:
                runner.KERNEL_BUILD = Path(config['source_image_BTF']).resolve().parent
                for index in indices:
                    folder = work / ('compiled-E-' + str(index)); folder.mkdir(exist_ok=True)
                    logs = raw / ('compiled-E-' + str(index)); logs.mkdir(exist_ok=True)
                    stage, diagnostic, obj = runner.lower(build, inputs / (str(index) + '.bc'), folder, logs)
                    if obj is None: raise RuntimeError('matched E compilation: ' + stage + ': ' + diagnostic)
                    final = runner.final_lowered_unit(folder, runner.FROZEN_STAGES)
                    for target, data in [(unit_folder / (str(index) + '.bc.gz'), final.read_bytes()),
                                         (object_folder / (str(index) + '.o.gz'), obj.read_bytes())]:
                        target.unlink(missing_ok=True); target.write_bytes(gzip.compress(data))
            for arm in config.get('matched_images', ['baseline', 'candidate']):
                runner.KERNEL_BUILD = work / (arm + '-image')
                memory(raw, arm + '-' + mode + '-matched')
                if per_image:
                    # Terminal KOperation packets contain numeric image BTF
                    # IDs. Recompile prepared source for this image rather
                    # than reuse or edit packets emitted for another image.
                    unit_folder = work / (arm + '-units-' + mode)
                    object_folder = work / (arm + '-objects-' + mode)
                    for folder, original in [(unit_folder, reference / 'units'),
                                             (object_folder, reference / 'objects')]:
                        folder.mkdir(exist_ok=True)
                        for old in original.glob('*.gz'):
                            target = folder / old.name
                            if not target.exists(): target.symlink_to(old.resolve())
                    for index in indices:
                        label = arm + '-' + mode + '-' + str(index)
                        folder = work / ('compiled-' + label); folder.mkdir(exist_ok=True)
                        logs = raw / ('compiled-' + label); logs.mkdir(exist_ok=True)
                        stage, diagnostic, obj = runner.lower(build, inputs / (str(index) + '.bc'), folder, logs)
                        if obj is None:
                            raise RuntimeError('per-image compilation: ' + stage + ': ' + diagnostic)
                        final = runner.final_lowered_unit(folder, runner.FROZEN_STAGES)
                        for target, data in [(unit_folder / (str(index) + '.bc.gz'), final.read_bytes()),
                                             (object_folder / (str(index) + '.o.gz'), obj.read_bytes())]:
                            target.unlink(missing_ok=True); target.write_bytes(gzip.compress(data))
                run = raw / (arm + '-' + mode); run.mkdir(exist_ok=True)
                (run / 'units').symlink_to(unit_folder)
                (run / 'objects').symlink_to(object_folder)
                for leaf in ['field-authority.tsv.gz', 'functions.tsv.gz']:
                    shutil.copyfile((source if leaf == 'functions.tsv.gz' else reference) / leaf, run / leaf)
                rows = {i: dict(r, verification='pending') for i, r in original_rows.items()}
                original_command = runner.cached_command
                def capture(kind, argv, log, inputs, outputs, *extra, **kwargs):
                    result = original_command(kind, argv, log, inputs, outputs, *extra, **kwargs)
                    if not result[0] and kind in ['lower/codegen', 'link/codegen']:
                        index = int(Path(log).parent.name)
                        folder = work / (arm + '-' + rows[index]['function'] + '-' + mode)
                        folder.mkdir(exist_ok=True)
                        for leaf, path in [('driver.bc', inputs['unit']), ('load.o', outputs['object'])]:
                            data = Path(path).read_bytes(); (folder / leaf).write_bytes(data)
                            (raw / (arm + '-' + str(index) + '-' + mode + '-' + leaf + '.gz')).write_bytes(
                                gzip.compress(data))
                    return result
                runner.cached_command = capture
                try:
                    runner.assemble_all(build, run, prepared, inventory, rows, 1,
                                        indices=indices, retry_resources=False)
                finally:
                    runner.cached_command = original_command
                for index in indices:
                    name = rows[index]['function']
                    obj = work / (arm + '-' + name + '-' + mode) / 'load.o'
                    if not obj.exists(): raise RuntimeError('matched preparation failed: ' + str(rows[index]))
                    old = gzip.decompress((reference / 'load-objects' / (str(index) + '.o.gz')).read_bytes())
                    facts.append(dict(image=arm, variant=mode, function=name, source_id=index,
                        ELF_equal_saved_WK=obj.read_bytes() == old,
                        instructions_equal_saved_WK=code_sections(obj.read_bytes()) == code_sections(old)))
                save(raw / 'matched-comparison.json', facts)
                print(arm, mode, 'matched preparation complete', flush=True)
        return
    if args.phase == 'compile':
        names = [r['function'] for r in selected]; manifest = {}; records = []
        for variant, key in [('plain', 'plain_source'), ('E', 'tagged_source')]:
            memory(raw, variant + '-extract')
            folder = work / ('native-' + variant)
            command([build / 'units', '--input', config[key], '--out', folder,
                '--select-function', ','.join(names), '--preserve-root-inlining',
                '--linker-map', canonical / 'linker.map'])
            manifest[variant] = {r['function']: r['id'] for r in
                csv.DictReader((folder / 'functions-0.tsv').open(), delimiter='\t')}
            if set(manifest[variant]) != set(names): raise ValueError('incomplete extraction')
            for name, index in manifest[variant].items():
                (raw / ('native-' + variant + '-' + name + '.bc.gz')).write_bytes(
                    gzip.compress((folder / (index + '.bc')).read_bytes()))
        save(raw / 'native-manifest.json', manifest)
        for arm in ['baseline', 'candidate']:
            memory(raw, arm + '-compile')
            runner.KERNEL_BUILD = work / (arm + '-image')
            for name in names:
                for variant in ['plain', 'E']:
                    folder = work / (arm + '-' + name + '-' + variant)
                    folder.mkdir(exist_ok=True)
                    logs = raw / (arm + '-compile-' + name + '-' + variant)
                    logs.mkdir(exist_ok=True)
                    stage, diagnostic, obj = runner.lower(build,
                        work / ('native-' + variant) / (manifest[variant][name] + '.bc'), folder, logs)
                    row = dict(image=arm, function=name, variant=variant,
                               compiled=obj is not None, stage=stage, diagnostic=diagnostic)
                    if obj:
                        final = runner.final_lowered_unit(folder, runner.FROZEN_STAGES)
                        command([build / 'driver', '--input', final, '--entry', name,
                            '--btf', canonical / 'vmlinux.btf', '--out', folder / 'driver.bc',
                            '--published-contracts'])
                        command([build / 'bpf-codegen', *runner.codegen_flags(),
                                 folder / 'driver.bc', '-o', folder / 'load.o'])
                        for leaf in ['driver.bc', 'load.o']:
                            (raw / (arm + '-' + name + '-' + variant + '-' + leaf + '.gz')).write_bytes(
                                gzip.compress((folder / leaf).read_bytes()))
                    records.append(row); save(raw / 'compilation.json', records)
                    print(arm, name, variant, stage, flush=True)
        return
    if args.phase == 'fields':
        tables, protocols = FieldTables(reference), VerdictProtocols(reference, {})
        entries, comparisons = [], []
        for arm in ['baseline', 'candidate']:
            runner.KERNEL_BUILD = work / (arm + '-image')
            for n, row in enumerate(selected):
                name, index = row['function'], row['image_id']
                objects = [(work / (arm + '-' + name + '-' + mode) / 'load.o').read_bytes()
                           for mode in ['plain', 'E']]
                saved = gzip.decompress((reference / 'load-objects' / (str(index) + '.o.gz')).read_bytes())
                comparisons.append(dict(image=arm, function=name,
                    plain_E_instructions_equal=code_sections(objects[0]) == code_sections(objects[1]),
                    instructions_equal_saved_WK=code_sections(objects[0]) == code_sections(saved)))
                for v, mode in enumerate(['plain', 'E']):
                    number = 2*n + v; folder = work / (arm + '-' + name + '-' + mode)
                    fields = tables.compact_common(objects[v], protocols)
                    if fields is None: raise ValueError('cannot preserve original permissions')
                    original = work / (arm + '-' + str(number) + '.original.fields')
                    original.write_bytes(fields)
                    relocated = work / (arm + '-' + str(number) + '.relocated.fields')
                    command([build / 'field-relocate', config['source_image_BTF'],
                        images / (arm + '.vmlinux'), original, relocated,
                        raw / (arm + '-' + str(number) + '-type-map.csv')])
                    emit(runner, build, folder / 'driver.bc', folder,
                         raw / (arm + '-compile-' + name + '-' + mode))
                    extra = (folder / 'linked-fields.tsv').read_bytes()
                    header, _, body = extra.partition(b'\n')
                    if header != b'function\tbtf_id\toffset\tsize': raise ValueError('invalid fields')
                    fields = relocated.read_bytes() + body
                    (work / (arm + '-' + str(number) + '.fields')).write_bytes(fields)
                    (raw / (arm + '-' + str(number) + '-fields.tsv.gz')).write_bytes(gzip.compress(fields))
                    entries.append(dict(image=arm, index=number, source_id=index,
                                        function=name, variant=mode))
        save(raw / 'input-comparison.json', comparisons); save(raw / 'entries.json', entries)
        return
    entries = json.loads((raw / 'entries.json').read_text()); receipts = []
    for arm in ['baseline', 'candidate']:
        memory(raw, arm + '-guest')
        files = {'loader': build / 'loader'}; launch = ''
        module = config.get('module')
        if module:
            files['scope_fields.ko'] = Path(module)
            launch += ('/bin/busybox insmod /scope_fields.ko > /output/module.log 2>&1\n'
                       'module_result=$?\necho "$module_result" > /output/module.rc\n'
                       '[ "$module_result" -eq 0 ] || exit "$module_result"\n'
                       '/bin/busybox cat /sys/kernel/btf/scope_fields > /output/module.btf\n')
        for entry in (e for e in entries if e['image'] == arm):
            n = entry['index']
            files[str(n) + '.o'] = work / (arm + '-' + entry['function'] + '-' + entry['variant']) / 'load.o'
            files[str(n) + '.fields'] = work / (arm + '-' + str(n) + '.fields')
            launch += f'/loader /{n}.o /output/{n} /{n}.fields > /output/{n}.libbpf 2>&1\necho $? > /output/{n}.loader-rc\n'
        if module:
            launch += ('/bin/busybox rmmod scope_fields > /output/unload.log 2>&1\n'
                       'echo $? > /output/unload.rc\n')
        launch += 'echo 0 > /output/launch.rc\n'
        guest(work, raw, images / (arm + '.bzImage'), files, launch, arm,
              timeout_seconds=240, retire_staging=True)
        if module:
            for action in ['module', 'unload']:
                if gzip.decompress((raw / arm / (action + '.rc.gz')).read_bytes()).strip() != b'0':
                    raise RuntimeError('C interface module ' + action + ' failed: ' + arm)
        for entry in (e for e in entries if e['image'] == arm):
            prefix = raw / arm / str(entry['index'])
            read = lambda suffix: gzip.decompress(Path(str(prefix) + suffix + '.gz').read_bytes())
            if read('.loader-rc').strip() != b'0': raise RuntimeError('incomplete loader: ' + str(prefix))
            log, libbpf = read('.verifier').decode(), read('.libbpf').decode()
            row = dict(entry, id=entry['index'], compiled=True,
                       protocol_rule_used='kernel protocol loop state covered' in log)
            runner.apply_verdict(row, json.loads(read('.json')), log, libbpf)
            receipts.append(row)
        save(raw / 'loads.json', receipts)
        print(arm, 'completed', len(receipts), flush=True)


if __name__ == '__main__':
    main()
