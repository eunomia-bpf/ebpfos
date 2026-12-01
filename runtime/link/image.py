"""Prepare one entry-link transaction from compiler-produced BPF objects.

The input lists object, program, target and tier for each component entry.
Source, closure and component checks precede this operation. LLVM's stack-size
records supply trusted frames; no bound is guessed from BPF instructions.
"""
import argparse
import gzip
import json
import os
import re
import shutil
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
import zlib
import time

from tools.aot.elf import rename_repeated_sections
from tools.aot.frames import frames
from tools.aot.outputs import point,retained_gzip_path,open_retained_gzip
from .components import source_identity
from .live_entries import require_live_entries
from .pipeline import codegen_flags, emit, run, stage


def compile_trusted(entries, out, *, driver, codegen, packager=None, environment=None,
                    codegen_options=(), contracts=None, reuse_driver=False):
    with stage(out, 'compile'):
        return _compile_trusted(entries, out, driver=driver, codegen=codegen,
                                packager=packager, environment=environment,
                                codegen_options=codegen_options, contracts=contracts,reuse_driver=reuse_driver)


def _compile_trusted(entries, out, *, driver, codegen, packager=None, environment=None,
                     codegen_options=(), contracts=None,reuse_driver=False):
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
        if contracts:
            from .image_contracts import prepare_component
            with stage(out, f'component-{index}.contracts'):
                ir, scopes = prepare_component(ir, out, index,
                    json.loads(Path(contracts).read_text()), environment=environment)
        roots = out/f'component-{index}.entries'
        roots.write_text(''.join(e['function']+'\n' for e in group))
        load = out/f'component-{index}.load.bc'
        obj = out/f'component-{index}.o'
        commands = [
            [str(driver), '--input', str(ir), '--entry-list', str(roots), '--trusted-entry', '--out', str(load)],
        ]
        steps = ['driver']
        if reuse_driver:commands=[];steps=[]
        component = group[0].get('component')
        if component is not None:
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
             name=f'component-{index}.codegen',
             flags=[*codegen_flags(), '-stack-size-section', *codegen_options] if codegen_options else None)
        prepared.extend(compiled_entry_records(group,obj,load,scopes))
    return prepared


def compiled_entry_records(group, obj, load, scopes=None):
    """Describe an emitted object using the compiler's retained component input."""
    prepared=[]
    component=group[0].get('component')
    for ordinal, entry in enumerate(group):
        record = {k: v for k, v in entry.items() if k not in ('ir', 'function', 'component')}
        record.update(object=str(obj), program=entry['function'], tier='auto',
                      load_ir=str(load))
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


def retired_init_text(sections):
    """Only complete compiler section evidence establishes a retired copy."""
    return bool(sections) and all(section == '.init.text' or section.startswith('.init.text.')
                                  for section in sections)


def retired_image_functions(native):
    """Read the final Linux init allocation, including linked built-in exit text."""
    from tools.aot.elf import ELF
    image = ELF(native, relocatable=False, machine=None, load_data=False)
    boundaries = {image.symbol_name(symbol): symbol[4] for symbol in image.symbols
                  if image.symbol_name(symbol) in ('__init_begin', '__init_end')}
    begin, end = boundaries['__init_begin'], boundaries['__init_end']
    return {name for _, name, _, address, _ in image.functions() if begin <= address < end}


def source_copies(entries, catalog):
    """Join emitted C owners to the existing native holder/binding graph.

    Candidate programs remain load inputs. Only actual emitted owners become
    member copies, and missing observations remain required-copy evidence gaps.
    """
    if not isinstance(catalog, dict):
        catalog = json.loads(Path(catalog).read_text())
    definitions = {row['function']: row for row in catalog['functions']
                   if row.get('native_definitions')}
    sources = {}
    for name, row in definitions.items():
        for origin in row.get('native_definition_sources', []):
            key = source_identity(origin)
            if all(key): sources.setdefault(key, set()).add(name)
    placement = {row['symbol']: row for row in catalog['entries']}
    holders, roots = {}, {}
    for component in catalog['components']:
        bindings = {(row['function'], row['target']) for row in component.get('entry_bindings', [])}
        for function, target in bindings:
            roots.setdefault(function, set()).add((function, target))
        for member in component['members']:
            holders.setdefault(member, set()).update(bindings)
    required, gaps = {}, {}
    for name, row in definitions.items():
        required[name], gaps[name] = set(), set()
        for native in row.get('native_copies', []):
            entry = placement.get(native)
            if entry and retired_init_text([entry.get('section', '')]):
                continue
            bindings = holders.get(native, set())
            required[name].update(bindings)
            if not bindings:
                gaps[name].add('missing_native_holder_binding:'+native)
        if row.get('unresolved_native_ranges') or row.get('unresolved_inline_records'):
            gaps[name].add('unresolved_native_copy_origins')
    annotated, observed = [], {}
    for original in entries:
        holder = original['target']
        origins = original.get('scope_records', {}).get(holder, {}).get('source_origins', {})
        members, origin_gaps = set(), set()
        if not origins: origin_gaps.add('missing_emitted_source_origins')
        for symbol, record in origins.items():
            owners = ([record['definition']] if record.get('definition') else [])
            owners += record.get('inlined', []) + record.get('source_owners', [])
            if record.get('compiler_generated'):
                if not record.get('source_owners'):
                    origin_gaps.add('missing_generated_source_owners')
                before = record.get('outlined_source_gaps')
                if before is None:
                    origin_gaps.add('missing_generated_source_ownership_observations')
                elif (before.get('unavailable', True) or
                      before.get('instructions_without_location') != 0 or
                      before.get('locations_without_source_scope') != 0):
                    origin_gaps.add('incomplete_outlined_source_locations')
            elif record.get('instructions_without_location') or record.get('locations_without_source_scope'):
                origin_gaps.add('incomplete_emitted_source_locations')
            for origin in owners:
                names = sources.get(source_identity(origin, 'name'), set())
                if len(names) == 1: members.update(names)
                elif len(names) > 1:
                    for name in names: gaps[name].add('ambiguous_emitted_source_identity')
        bindings = roots.get(holder, set())
        # The same existing planner owns physical publication targets. A
        # standalone private program still reaches the loader/JIT below.
        targets = sorted(bindings) or [(holder, original['target'])]
        for binding_index, (program, target) in enumerate(targets):
            entry = dict(original, target=target,
                         text_target=original.get('text_target', True) and bool(bindings) and
                         not retired_init_text(original.get('source_sections', [])))
            if binding_index:
                entry['operations_bindings'] = []
            bound = (entry['text_target'] or bool(entry.get('operations_bindings'))) and not retired_init_text(original.get('source_sections', []))
            entry['members'] = sorted(members | {holder})
            scopes = {name: dict(value) for name, value in original.get('scope_records', {}).items()}
            entry['scope_records'] = scopes
            for name in entry['members']:
                scope = scopes.setdefault(name, {})
                scope['source_copy'] = dict(holder=holder, target=target,
                    candidate_only=not bound, observed=name in members)
                if name in definitions:
                    observed.setdefault(name, []).append(entry)
                    if bound and name in members:
                        required[name].add((holder, target))
                    if name in members:
                        gaps[name].update(origin_gaps)
            annotated.append(entry)
    # One carrier per definition avoids repeating a large required set in
    # every holder copy. A carrier is evidence storage, never a success flag.
    for name, copies in observed.items():
        found = {(copy['scope_records'][name]['source_copy']['holder'], copy['target'])
                 for copy in copies if not copy['scope_records'][name]['source_copy']['candidate_only'] and
                 copy['scope_records'][name]['source_copy']['observed']}
        for holder, target in required[name]-found:
            gaps[name].add('missing_emitted_holder_copy:'+holder+'/'+target)
        baseline = {key: catalog.get(key) for key in ('optimization_inline_records',
            'inline_record_input_modules', 'unresolved_inline_record_owners',
            'ir_instructions_without_location', 'inline_record_failures')}
        capture = catalog.get('inline_input_coverage')
        if capture:
            baseline['inline_input_coverage'] = {key: capture.get(key) for key in (
                'producer', 'expected_frontend', 'observed_frontend', 'expected_lto', 'observed_lto', 'consumed_pairs')}
            baseline['inline_input_coverage']['gap_count'] = len(capture.get('gaps', []))
        carrier = next((copy for copy in copies
                        if copy['scope_records'][name]['source_copy']['holder'] == name), copies[0])
        carrier['scope_records'][name]['source_copy_coverage'] = dict(
            required=[dict(holder=holder, target=target) for holder, target in sorted(required[name])],
            gaps=sorted(gaps[name]), baseline=baseline)
    return annotated


def link_objects(entries,out,*,linker,jobs):
    """Link existing runtime objects with libbpf; retain each entry's scope."""
    from tools.common import thread_map
    from tools.aot.outputs import compress_retained
    out=Path(out)/str(time.time_ns());out.mkdir(parents=True,exist_ok=True)
    objects=list(dict.fromkeys(retained_gzip_path(row['object'])for row in entries))
    if len(objects)==1:
        return [dict(row,object=str(objects[0]))for row in entries]
    exports={path:{row['program']for row in entries if retained_gzip_path(row['object'])==path}
             for path in objects}
    inputs=[out/('input-'+str(index)+'.o')for index in range(len(objects))]
    def unpack(item):
        source,destination=item
        pack_object(source,destination,compress=False,exported_functions=exports[source],
                    symbol_namespace='object'+str(objects.index(source)))
    linked=out/'linked.o'
    try:
        with thread_map(unpack,list(zip(objects,inputs)),jobs=jobs)as work:list(work)
        run(out,'elf-link',[linker,linked,*inputs])
        return [dict(row,object=str(linked.resolve()),source_program=row.get('source_program',row['program']),
                     program=row['program']+'___object'+str(objects.index(retained_gzip_path(row['object']))))
                for row in entries]
    finally:
        compress_retained([p for p in [*inputs,linked]if p.exists()],out/'retention',
                          jobs=jobs,codec='gzip',level=1,keep_name=True)


def pack_object(path, destination, *, compress=True,exported_functions=None,symbol_namespace=None):
    """Retain runtime ELF bytes, optionally packed, without changing its plan."""
    path, destination = retained_gzip_path(path), Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # DWARF belongs to the retained compiler/native inputs. The loader
    # needs code, symbols, BTF and stack records in its runtime copy.
    with tempfile.TemporaryDirectory(prefix='ebpfos-image-object-', dir='/var/tmp') as folder:
        stripped = Path(folder)/'object.o'
        with path.open('rb') as source:
            compressed = source.read(2) == b'\x1f\x8b'
        if compressed:
            original = Path(folder)/'input.o'
            with open_retained_gzip(path) as source, original.open('wb') as output:
                shutil.copyfileobj(source, output)
        else:
            original = path
        subprocess.run(['llvm-objcopy-18', '--strip-debug', original, stripped], check=True)
        if exported_functions is not None:
            # Separately emitted components own their implementation copies.
            # Keep only their publication roots externally visible at ELF link.
            from tools.aot.elf import ELF,btf_records
            image=ELF(stripped,machine=247)
            function_names={name for _,name,*_ in image.functions()}
            private=[name for _,name,*_ in image.functions()
                     if name not in exported_functions]
            renamed={name:name+'___'+symbol_namespace for name in function_names}if symbol_namespace else{}
            private.extend(image.symbol_name(symbol)for index,symbol in enumerate(image.symbols)
                           if 0<image.symbol_sections[index]<len(image.sections)and
                           image.sections[image.symbol_sections[index]].name in ('license','version')and
                           symbol[1]>>4 and image.symbol_name(symbol))
            if private or symbol_namespace:
                # ELF and BTF describe the same private implementation symbols.
                # Keep BTF references (including declaration tags) remappable.
                names=set(private)
                for section in image.sections:
                    if section.name!='.BTF':continue
                    strings,records,_=btf_records(section.data)
                    native_names=set();native_imports={};tagged=set()
                    for offset,info,reference,payload in records:
                        if (info>>24)&31==15 and strings[offset:strings.index(0,offset)]==b'.ksyms':
                            for identity,_,_ in struct.iter_unpack('<III',payload):
                                name=records[identity-1][0]
                                spelling=strings[name:strings.index(0,name)].decode()
                                native_names.add(spelling);native_imports[identity]=spelling
                        if (info>>24)&31==17 and strings[offset:strings.index(0,offset)].startswith(b'ksym:name:'):
                            tagged.add(reference)
                    if symbol_namespace:
                        undefined={image.symbol_name(symbol)for index,symbol in enumerate(image.symbols)
                                   if image.symbol_sections[index]==0 and symbol[1]>>4}
                        renamed.update({name:name+'___'+symbol_namespace for name in native_names&undefined})
                    data=bytearray(section.data)
                    string_start=struct.unpack_from('<I',data,4)[0]+struct.unpack_from('<I',data,16)[0]
                    offsets={}
                    position=struct.unpack_from('<I',data,4)[0]+struct.unpack_from('<I',data,8)[0]
                    for name,info,target,payload in records:
                        spelling=strings[name:strings.index(0,name)].decode()
                        kind=(info>>24)&31
                        identity=spelling
                        if kind==12 and spelling.startswith('__wk_btf_'):
                            try:identity=bytes.fromhex(spelling.removeprefix('__wk_btf_')).decode()
                            except (ValueError,UnicodeError):pass
                        if identity in names:
                            if kind==12:
                                struct.pack_into('<I',data,position+4,info&~0xffff)
                            elif kind==14:struct.pack_into('<I',data,position+12,0)
                        value=renamed.get(identity,identity)
                        if kind in(12,14) and (identity in function_names or spelling in native_names)and value!=spelling:
                            if value not in offsets:
                                length=struct.unpack_from('<I',data,20)[0]
                                encoded=value.encode()+b'\0'
                                data[string_start+length:string_start+length]=encoded
                                struct.pack_into('<I',data,20,length+len(encoded));offsets[value]=length
                            struct.pack_into('<I',data,position,offsets[value])
                        position+=12+len(payload)
                    # Data imports deliberately keep exact names in libbpf.
                    # Carry their original target through the existing tag
                    # interface when assigning a per-object ELF alias.
                    tags=bytearray()
                    for identity,spelling in native_imports.items():
                        if (records[identity-1][1]>>24)&31!=14 or spelling not in renamed or identity in tagged:continue
                        length=struct.unpack_from('<I',data,20)[0]
                        value=('ksym:name:'+spelling).encode()+b'\0'
                        data[string_start+length:string_start+length]=value
                        struct.pack_into('<I',data,20,length+len(value))
                        tags.extend(struct.pack('<IIII',length,17<<24,identity,0xffffffff))
                    if tags:
                        header=struct.unpack_from('<I',data,4)[0]
                        type_offset,type_length=struct.unpack_from('<II',data,8)
                        data[header+type_offset+type_length:header+type_offset+type_length]=tags
                        struct.pack_into('<I',data,12,type_length+len(tags))
                        struct.pack_into('<I',data,16,struct.unpack_from('<I',data,16)[0]+len(tags))
                    section.data=bytes(data)
                image.write(stripped)
                if private:
                    subprocess.run(['llvm-objcopy-18',*['--localize-symbol='+name for name in private],
                                    stripped],check=True)
                if renamed:
                    subprocess.run(['llvm-objcopy-18',*['--redefine-sym='+name+'='+value
                                    for name,value in renamed.items()],stripped],check=True)
            from tools.aot.frames import symbolize_relocations
            symbolize_relocations(stripped)
        # llvm-objcopy keeps both sections a module emitted under the same
        # name. libbpf derives one map per .rodata/.data/.bss name and
        # rejects the object when a name repeats (-EINVAL on
        # object_0.rodata), so the first keeps its name and the rest are
        # told apart by index; nothing but libbpf reads a section by name.
        rename_repeated_sections(stripped)
        from tools.aot.sections import coalesce_koperation_records
        coalesce_koperation_records(stripped)
        if not compress:
            shutil.copyfile(stripped, destination)
            return
        # Resume completed packed inputs by their runtime ELF bytes. A
        # partial or stale cache is rebuilt, never offered as a program.
        reused = False
        if destination.is_file() and not destination.is_symlink():
            try:
                with stripped.open('rb') as source, gzip.open(destination, 'rb') as packed:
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
            pending = destination.with_name(destination.name+'.new')
            with stripped.open('rb') as source, pending.open('wb') as output:
                with gzip.GzipFile(filename='', mode='wb', fileobj=output,
                                   compresslevel=1, mtime=0) as packed:
                    shutil.copyfileobj(source, packed)
            os.replace(pending, destination)


def prepare(entries, out, *, frame_reader=frames, pack_objects=False, component_catalog=None,native_image=None):
    if native_image is not None:
        # The one place every publication's entry list meets the image:
        # a target the image never reaches would replace code that never runs.
        require_live_entries(
            [e['target'] for e in entries
             if e.get('text_target', True) and not retired_init_text(e.get('source_sections', []))],
            native_image, Path(native_image).with_name('linked-ir.opt.yaml'))
    with stage(out, 'image-prepare'):
        if component_catalog is not None:
            entries = source_copies(entries, component_catalog)
        return _prepare(entries, out, frame_reader=frame_reader, pack_objects=pack_objects,native_image=native_image)


def _prepare(entries, out, *, frame_reader=frames, pack_objects=False,native_image=None):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    objects = {}
    authorities = set()
    targets = set()
    for entry in entries:
        if entry.get('field_authority'):
            authorities.add(Path(entry['field_authority']).resolve(strict=True))
        sections = entry.get('source_sections', [])
        if retired_init_text(sections):
            # Linux has freed these native bodies after boot. Keep their
            # compiled programs in the load transaction, without a live patch.
            entry = {**entry, 'text_target': False}
        target = (entry['target'], entry.get('target_btf_id', 0))
        if entry.get('text_target', True):
            targets.add(target)
        path = retained_gzip_path(entry['object'])
        objects.setdefault(path, []).append(entry)
    lines, tables = [], []
    variable_names={};storage_variables={}
    if native_image:
        from tools.aot.tasks import btf_types
        for identity,name,kind,size,payload in btf_types(native_image):
            if kind==14:variable_names.setdefault(name,[]).append(identity)
            if kind==15:
                storage_variables[name]={row[0] for row in struct.iter_unpack('<III',payload)}
    runtime_files = {}
    # A tree's objects sit in their units' folders (module_number). Names
    # follow those units, so adding or removing one unit leaves the other
    # names, and the export batches holding them, unchanged.
    folders = [path.parent.name for path in objects]
    units = len(set(folders)) == len(folders) and all(re.fullmatch(r'\d+_\d+', folder) for folder in folders)
    keys = dict(zip(objects, folders if units else map(str, range(len(objects)))))
    names = {path: f'object-{keys[path]}.o'+('.gz' if pack_objects else '')
             for path in objects}
    if pack_objects:
        from tools.common import thread_map
        with thread_map(lambda path: pack_object(path, out/names[path]), objects,
                        jobs=os.cpu_count() or 1) as packed:
            list(packed)
    for index, (path, group) in enumerate(objects.items()):
        obj = names[path]
        destination = out / obj
        runtime_files[obj] = str(destination)
        if pack_objects or destination.resolve() == path:
            pass
        else:
            # Re-preparing a transaction replaces its old staged object, even
            # when the previous producer was retired or its snapshot was local.
            point(destination, path)
        frames = '-'
        if any(e['tier'] in ('trusted', 'auto') for e in group):
            # The table belongs to its object and is read again only when the
            # object is newer, as make would: an unchanged object keeps its
            # table and its time, so the batches loading it stay current.
            table = path.parent/(path.name+'.frames.tsv')
            if not os.access(path.parent, os.W_OK):
                table = out/f'frames-{keys[path]}.table.tsv'
            if not table.is_file() or table.stat().st_mtime < path.stat().st_mtime:
                try:
                    sizes = frame_reader(path)
                except (ValueError, KeyError, IndexError, TypeError, StopIteration,
                        struct.error, FileNotFoundError, subprocess.CalledProcessError) as error:
                    # This legacy table is optional for normal verification and
                    # for C4's complete BTF frame contracts. Never retain partial
                    # or guessed sizes after a decoder failure.
                    print(f'{path}: legacy compiler frames unavailable: {error}', file=sys.stderr)
                    sizes = {}
                table.write_text(''.join(f'{name}\t{size}\n' for name, size in sorted(sizes.items())))
            # Normal verification computes its own frame sizes. An empty
            # compiler table matters only when trusted loading needs it;
            # the kernel can also consume complete native BTF frame records.
            frames = f'frames-{keys[path]}.tsv'
            point(out / frames, table)
            runtime_files[frames] = str(out / frames)
        for entry in group:
            fields = [obj, entry['program'], entry['target'], entry['tier'], frames]
            if not entry.get('text_target', True):
                fields.extend([str(entry.get('target_btf_id', 0)), 'table'])
            elif entry.get('target_btf_id'):
                fields.append(str(entry['target_btf_id']))
            lines.append('\t'.join(fields) + '\n')
            for binding in entry.get('operations_bindings', []):
                row = [obj, binding['table'], str(binding['slot']), entry['program']]
                named_provider=(native_image and len(variable_names.get(binding['table'],[]))==1
                    and binding.get('marker',binding['table'])==binding['table']
                    and variable_names[binding['table']][0] not in storage_variables.get(binding.get('native_section'),set()))
                if 'native_section' in binding and not named_provider:
                    row.extend([binding.get('marker', binding['table']),
                                binding['native_section'], str(binding['native_offset'])])
                tables.append('\t'.join(row) + '\n')
    # Rights belong to the original image, never inferred from proposed writes.
    authority = out/'field-authority.tsv'
    # Without authorities files.json names no authority file; one left from
    # an earlier preparation is never read.
    if authorities and next(iter(authorities)) != authority:
        pending = authority.with_name(authority.name+'.new')
        shutil.copyfile(next(iter(authorities)), pending)
        pending.replace(authority)
    plan = out / 'image.tsv'
    # Older replay bundles linked metadata to their producer. Replace these
    # owned outputs instead of writing through those links into old inputs.
    pending = plan.with_name(plan.name+'.new')
    pending.write_text(''.join(lines))
    pending.replace(plan)
    pending = out/'operations.tsv.new'
    pending.write_text(''.join(tables))
    pending.replace(out/'operations.tsv')
    # A private source member can occur in several component objects. Keep
    # those copies so the transaction reports the weakest resident tier once
    # per function, rather than counting entry programs as source functions.
    members = []
    for path, group in objects.items():
        for entry in group:
            sections = entry.get('source_sections', [])
            reason = 'retired_init_text' if retired_init_text(sections) else ''
            for name in entry.get('members', [entry['target']]):
                scope = entry.get('scope_records', {}).get(name)
                members.append((name, names[path], entry['program'], reason, entry['target'],
                                json.dumps(scope, separators=(',', ':'))))
    native = out/'native.json'
    if native.exists():
        for refusal in json.loads(native.read_text()):
            for name in refusal['members']:
                members.append((name, '-', '-', refusal['reason'], '-', 'null'))
    pending = out/'functions.tsv.new'
    pending.write_text(''.join('\t'.join(row)+'\n' for row in sorted(set(members))))
    pending.replace(out/'functions.tsv')
    # Delivery follows the prepared transaction, even when its directory also
    # retains original compiler objects, diagnostics or an older preparation.
    for name in ('image.tsv', 'functions.tsv', 'operations.tsv'):
        runtime_files[name] = str(out / name)
    if authorities:
        runtime_files['field-authority.tsv'] = str(authority)
    (out/'files.json').write_text(json.dumps(runtime_files, indent=2)+'\n')
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entries', type=Path, help='JSON array: object, program, target, tier')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--component-catalog', type=Path, help='original source and actual entry-image holder catalog')
    parser.add_argument('--driver', type=Path, help='shared compiler load driver, required for IR entries')
    parser.add_argument('--codegen', default='llc-18')
    parser.add_argument('--packager', type=Path, help='shared native-component packager for discovered component records')
    parser.add_argument('--contracts', type=Path, help='existing compiler contract recipe JSON')
    parser.add_argument('--pack-objects', action='store_true',
                        help='retain each runtime object compressed until its load')
    args = parser.parse_args()
    entries = json.loads(args.entries.read_text())
    if any('ir' in e and not e.get('object') for e in entries):
        entries = compile_trusted(entries, args.out, driver=args.driver.resolve(), codegen=args.codegen,
                                  packager=args.packager.resolve() if args.packager else None,
                                  contracts=args.contracts)
    print(prepare(entries, args.out, pack_objects=args.pack_objects, component_catalog=args.component_catalog))


if __name__ == '__main__':
    main()
