"""Prepare one entry-link transaction from compiler-produced BPF objects.

The input lists object, program, target and tier for each component entry.
Source, closure and component checks precede this operation. LLVM's stack-size
records supply trusted frames; no bound is guessed from BPF instructions.
"""
import argparse
import gzip
import json
import shutil
from pathlib import Path
import subprocess
import struct
import sys
import zlib

from tools.aot.frames import frames
from .pipeline import emit, run, stage


def compile_trusted(entries, out, *, driver, codegen, packager=None, environment=None):
    with stage(out, 'compile'):
        return _compile_trusted(entries, out, driver=driver, codegen=codegen,
                                packager=packager, environment=environment)


def _compile_trusted(entries, out, *, driver, codegen, packager=None, environment=None):
    """Package final compiler-produced component IR, then prepare its entries.

    Component discovery, source lowering and native import binding precede this
    operation. All entry records sharing an IR path belong to that component;
    member bodies and global linkage come from the component compiler.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    components = {}
    for entry in entries:
        components.setdefault(Path(entry['ir']).resolve(strict=True), []).append(entry)
    prepared = []
    for index, (ir, group) in enumerate(components.items()):
        scopes = {}
        contract_recipe = (environment or {}).get('EBPFOS_IMAGE_CONTRACTS')
        if contract_recipe:
            from .image_contracts import prepare_component
            with stage(out, f'component-{index}.contracts'):
                ir, scopes = prepare_component(ir, out, index,
                    json.loads(Path(contract_recipe).read_text()), environment=environment)
        roots = out/f'component-{index}.entries'
        roots.write_text(''.join(e['function']+'\n' for e in group))
        load = out/f'component-{index}.load.bc'
        obj = out/f'component-{index}.o'
        commands = [
            [str(driver), '--input', str(ir), '--entry-list', str(roots), '--trusted-entry', '--out', str(load)],
        ]
        steps = ['driver']
        component = group[0].get('component')
        if component is not None:
            if not packager or any(e.get('component') != component for e in group):
                raise ValueError('component IR requires one component and its shared packager')
            catalog = out/f'component-{index}.json'
            catalog.write_text(json.dumps(component)+'\n')
            packaged = out/f'component-{index}.package.bc'
            commands.append([str(packager), '--ir', str(catalog), str(load), str(packaged)])
            steps.append('package')
            load = packaged
        for step, command in zip(steps, commands):
            run(out, f'component-{index}.{step}', command,
                environment=environment)
        emit(out, load, obj, codegen=codegen, environment=environment,
             name=f'component-{index}.codegen')
        for ordinal, entry in enumerate(group):
            record = {k: v for k, v in entry.items() if k not in ('ir', 'function', 'component')}
            record.update(object=str(obj), program=entry['function'], tier='auto')
            if component is not None:
                record.update(component_id=component['id'], members=component['members'])
                if 'entry_bindings' in component:
                    bindings = [b for b in component['entry_bindings']
                                if b['function'] == entry['function']]
                    record['text_target'] = bool(bindings)
                else:
                    bindings = []
                record['operations_bindings'] = [b for b in component.get('bindings', [])
                                                  if b['function'] == entry['function']]
            else:
                bindings = []
            if scopes:
                record['scope_records'] = scopes
            if bindings:
                # One compiled callable may replace several surviving native
                # definitions. Keep every discovered target in the same link;
                # the loader shares this object/program's actual load.
                for binding_index, binding in enumerate(bindings):
                    alias = {**record, 'target': binding['target']}
                    # Table fields refer to the callable, independently of
                    # how many native entries publish it.
                    if binding_index:
                        alias['operations_bindings'] = []
                    prepared.append(alias)
            else:
                prepared.append(record)
    return prepared


def prepare(entries, out, *, frame_reader=frames, pack_objects=False):
    with stage(out, 'image-prepare'):
        return _prepare(entries, out, frame_reader=frame_reader, pack_objects=pack_objects)


def _prepare(entries, out, *, frame_reader=frames, pack_objects=False):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    objects = {}
    authorities = set()
    targets = set()
    for entry in entries:
        if entry.get('field_authority'):
            authorities.add(Path(entry['field_authority']).resolve(strict=True))
        if entry['tier'] not in ('verified', 'trusted', 'auto'):
            raise ValueError('image entries must be compiled eBPF')
        sections = entry.get('source_sections', [])
        if sections and all(section == '.init.text' or section.startswith('.init.text.')
                            for section in sections):
            # Linux has freed these native bodies after boot. Keep their
            # compiled programs in the load transaction, without a live patch.
            entry = {**entry, 'text_target': False}
        target = (entry['target'], entry.get('target_btf_id', 0))
        if entry.get('text_target', True):
            if target in targets:
                raise ValueError('duplicate target: ' + entry['target'])
            targets.add(target)
        path = Path(entry['object']).resolve(strict=True)
        objects.setdefault(path, []).append(entry)
    if not objects:
        raise ValueError('empty image transaction')
    lines, tables = [], []
    names = {path: f'object-{index}.o'+('.gz' if pack_objects else '')
             for index, path in enumerate(objects)}
    for index, (path, group) in enumerate(objects.items()):
        obj = names[path]
        destination = out / obj
        if pack_objects:
            # Resume completed packed inputs by their original bytes. A
            # partial or stale cache is rebuilt, never offered as a program.
            reused = False
            if destination.is_file() and not destination.is_symlink():
                try:
                    with path.open('rb') as source, gzip.open(destination, 'rb') as packed:
                        while True:
                            original = source.read(1024*1024)
                            if packed.read(len(original) or 1) != original:
                                break
                            if not original:
                                reused = True
                                break
                except (OSError, EOFError, zlib.error):
                    pass
            if not reused:
                if destination.is_symlink():
                    destination.unlink()
                with path.open('rb') as source, destination.open('wb') as output:
                    with gzip.GzipFile(filename='', mode='wb', fileobj=output,
                                       compresslevel=1, mtime=0) as packed:
                        shutil.copyfileobj(source, packed)
        elif destination.is_symlink() and destination.resolve() == path:
            pass
        else:
            destination.symlink_to(path)
        frames = '-'
        if any(e['tier'] in ('trusted', 'auto') for e in group):
            try:
                sizes = frame_reader(path)
                for name, size in sizes.items():
                    if not isinstance(size, int) or not 0 <= size <= 0xffffffff:
                        raise ValueError('invalid compiler stack size: ' + name)
            except (ValueError, KeyError, IndexError, TypeError, StopIteration,
                    struct.error, FileNotFoundError, subprocess.CalledProcessError) as error:
                # This legacy table is optional for normal verification and
                # for C4's complete BTF frame contracts. Never retain partial
                # or guessed sizes after a decoder failure.
                print(f'{path}: legacy compiler frames unavailable: {error}', file=sys.stderr)
                sizes = {}
            # Normal verification computes its own frame sizes. An empty
            # compiler table matters only when trusted loading needs it;
            # the kernel can also consume complete native BTF frame records.
            frames = f'frames-{index}.tsv'
            (out / frames).write_text(''.join(f'{name}\t{size}\n' for name, size in sorted(sizes.items())))
        for entry in group:
            fields = [obj, entry['program'], entry['target'], entry['tier'], frames]
            if not entry.get('text_target', True):
                fields.extend([str(entry.get('target_btf_id', 0)), 'table'])
            elif entry.get('target_btf_id'):
                fields.append(str(entry['target_btf_id']))
            if any(not field or any(c in field for c in '\t\r\n') for field in fields):
                raise ValueError('invalid entry manifest field')
            lines.append('\t'.join(fields) + '\n')
            for binding in entry.get('operations_bindings', []):
                row = [obj, binding['table'], str(binding['slot']), entry['program']]
                if 'native_section' in binding:
                    row.extend([binding.get('marker', binding['table']),
                                binding['native_section'], str(binding['native_offset'])])
                if any(any(c in field for c in '\t\r\n') for field in row):
                    raise ValueError('invalid table binding manifest field')
                tables.append('\t'.join(row) + '\n')
    # Rights belong to the original image, never inferred from proposed writes.
    authority = out/'field-authority.tsv'
    if len(authorities) > 1:
        raise ValueError('one source image must supply one original field-authority table')
    if not authorities:
        authority.unlink(missing_ok=True)
    elif next(iter(authorities)) != authority:
        shutil.copyfile(next(iter(authorities)), authority)
    plan = out / 'image.tsv'
    plan.write_text(''.join(lines))
    (out/'operations.tsv').write_text(''.join(tables))
    # A private source member can occur in several component objects. Keep
    # those copies so the transaction reports the weakest resident tier once
    # per function, rather than counting entry programs as source functions.
    members = []
    for path, group in objects.items():
        for entry in group:
            sections = entry.get('source_sections', [])
            reason = 'retired_init_text' if sections and all(
                section == '.init.text' or section.startswith('.init.text.')
                for section in sections) else ''
            for name in entry.get('members', [entry['target']]):
                scope = entry.get('scope_records', {}).get(name)
                members.append((name, names[path], entry['program'], reason,
                                json.dumps(scope, separators=(',', ':'))))
    native = out/'native.json'
    if native.exists():
        for refusal in json.loads(native.read_text()):
            for name in refusal['members']:
                members.append((name, '-', '-', refusal['reason'], 'null'))
    (out/'functions.tsv').write_text(''.join('\t'.join(row)+'\n' for row in sorted(set(members))))
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entries', type=Path, help='JSON array: object, program, target, tier')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--driver', type=Path, help='shared compiler load driver, required for IR entries')
    parser.add_argument('--codegen', default='llc-18')
    parser.add_argument('--packager', type=Path, help='shared native-component packager for discovered component records')
    parser.add_argument('--pack-objects', action='store_true',
                        help='retain each runtime object compressed until its load')
    args = parser.parse_args()
    entries = json.loads(args.entries.read_text())
    if any('ir' in e for e in entries):
        if not args.driver:
            parser.error('IR entries require --driver')
        entries = compile_trusted(entries, args.out, driver=args.driver.resolve(), codegen=args.codegen,
                                  packager=args.packager.resolve() if args.packager else None)
    print(prepare(entries, args.out, pack_objects=args.pack_objects))


if __name__ == '__main__':
    main()
