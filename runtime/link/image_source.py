"""Compile discovered source components for a trusted image transaction.

Source transformations run only in the shared C++ compiler tools. Only a BPF
backend refusal keeps a component native, including its private members.
The result lists both executable entries and the explicit native exceptions.
"""
import argparse
import csv
import json
from pathlib import Path
import shutil
import tempfile

from .components import Components
from .image import compile_trusted, prepare
from .pipeline import BackendFailure, PipelineBug, run, stage
from tools.common import thread_map


def compilation_entries(component):
    return component['entry_points'] or [component.get('root_function', component['members'][0])]


def retained_unit_rows(path):
    """Read the full compilation index or its retained provider/unit index."""
    path=Path(path);record=json.loads(path.read_text())
    if isinstance(record,dict):
        root=Path(record['source_root'])
        return [(function,root/str(unit[0])/'lowered.bc')for function,unit in record['units'].items()]
    return [(row['function'],path.parent/str(row['id'])/'lowered.bc')for row in record]


def compile_components(catalog, source, out, *, extractor=None, lowering=(), transforms=(), storage=(),
                       driver, packager, codegen='bpf-codegen', environment=None,
                       target_resolver=None, image_btf=None, native_image=None,
                       jobs=1, changed_members=None, units=None, linker=None, codegen_options=None,
                       contracts=None, continue_failures=False, compose_only=False,
                       retain_intermediates=False, retain_load_ir=False, retry_failures=False,
                       retry_members=()):
    """Use V's component membership and packager, P's lowering and native data binding.

    ``lowering`` and ``storage`` are compiler command arrays with {input} and
    {output} path placeholders. Every command and raw compiler refusal is kept.
    ``transforms`` is a sequence of compiler command arrays with the same
    placeholders. Each transforms the whole composed closure, before storage
    binding and program packaging, on both source and retained-unit routes.
    No failed group contributes entries to the publication transaction.
    ``codegen`` defaults to the shared modified LLVM BPF backend. Its frame
    records preserve the C calling convention at direct function entries.
    ``jobs`` bounds independent compiler processes; results keep catalog order.
    ``native_image`` supplies the matching ELF and its BTF to storage binding,
    including local allocations and source declarations absent in detached BTF.
    ``contracts`` names the existing compiler contract recipe JSON, when selected.
    ``changed_members`` selects every component holding those source members.
    An update requires all holders to compile before its one L1 transaction.
    ``retry_members`` refreshes all such holders during an incremental retry,
    while retaining completed components outside that Source change.
    ``units`` is the shared component linker's function/unit TSV, or UNITS'
    compilation.json naming retained per-root compiler products. With
    ``linker``, it replaces original-source extraction and lowering; storage
    binding and publication stay shared.
    Supply lowered products before native import packaging, so member calls
    are still source calls rather than deliberately bound native imports.
    ``codegen_options`` are extra backend options, such as option B's scope:
    --source-invariants for the unmodified image, --source-invariants-from
    for a changed version. By default a closure compiled without
    ``transforms`` is the unmodified image and passes --source-invariants;
    a transformed one is a changed version and passes neither.
    """
    if codegen_options is None:
        codegen_options = () if transforms else ('--source-invariants',)
    if native_image is not None:
        environment = {**(environment or {}),
                       'EBPFOS_NATIVE_IMAGE': str(Path(native_image).resolve(strict=True))}
    if changed_members is not None:
        changed = set(changed_members)
        selected = [c for c in catalog.list() if changed.intersection(
            set(c['members']) | set(c.get('source_functions', [])))]
        found = {m for c in selected for m in c['members'] + c.get('source_functions', [])}
        # A shared source body can occur in several independent objects. Select
        # every holder before preparing the single entry transaction.
        catalog = Components({**catalog.catalog, 'components': selected})
    work = Path(out).resolve()/'source'
    work.mkdir(parents=True, exist_ok=True)
    return _compile_components(catalog, source, out, work, extractor=extractor,
        lowering=lowering, transforms=transforms, storage=storage, driver=driver, packager=packager,
        codegen=codegen, environment=environment, target_resolver=target_resolver,
        image_btf=image_btf, jobs=jobs, require_all=changed_members is not None,
        units=units, linker=linker, codegen_options=codegen_options, contracts=contracts,
        continue_failures=continue_failures,compose_only=compose_only,retain_intermediates=retain_intermediates,
        retain_load_ir=retain_load_ir,retry_failures=retry_failures,retry_members=retry_members)


def retry_inputs(catalog,out,*,changed_members=()):
    """Retry failed,repartitioned or Source-changed groups; retain the others."""
    out=Path(out)
    old={row['id']:row for row in Components.open(out/'catalog.json').list()}
    current={row['id']:row for row in catalog.list()}
    pending={row['component']for row in json.loads((out/'producer-failures.json').read_text())if row['component']in current}
    pending.update(name for name,row in current.items()if old.get(name)!=row)
    changed=set(changed_members)
    pending.update(name for name,row in current.items()if changed.intersection(
        row['members']+row.get('source_functions',[])))
    saved=json.loads((out/'entries.json').read_text())
    positions={index:row['id']for index,row in enumerate(catalog.list())}
    for row in saved:
        if not row.get('load_ir'):continue
        directory=Path(row['load_ir']).parent
        ordinal=directory.name.removeprefix('component-')
        if row['component_id']in current and directory.parent==out/'source' and ordinal.isdigit() and positions.get(int(ordinal))!=row['component_id']:
            pending.add(row['component_id'])
    reused=[row for row in saved
            if row['component_id']in current and row['component_id']not in pending]
    native=[row for row in json.loads((out/'native.json').read_text())
            if row['component']in current and row['component']not in pending]
    return pending,reused,native


def _compile_components(catalog, source, out, work, *, extractor, lowering, transforms, storage,
                        driver, packager, codegen, environment, target_resolver, image_btf, jobs, require_all,
                        units, linker, codegen_options=(), contracts=None, continue_failures=False,compose_only=False,
                        retain_intermediates=False, retain_load_ir=False,retry_failures=False,retry_members=()):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    pending=None;reused=[];retained_native=[]
    if retry_failures:
        pending,reused,retained_native=retry_inputs(catalog,out,changed_members=retry_members)
    description = out/'catalog.json'
    catalog.write(description)
    if units is None:
        source = Path(source).resolve(strict=True)
        extraction = [str(extractor), '--catalog', str(source), str(description), str(work)]
        run(out, 'extract', extraction, environment=environment)
        with stage(out, 'extract-status'):
            shutil.copyfile(work/'source-status.json', out/'source-status.json')
            extracted_status = {s['index']: s['returncode'] for s in json.loads((out/'source-status.json').read_text())}
    else:
        units = Path(units).resolve(strict=True)
        if units.suffix == '.json':
            compilation = units
            units = out/'units.tsv'
            with units.open('w', newline='') as stream:
                writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
                writer.writerow(['function', 'unit'])
                for function,path in retained_unit_rows(compilation):
                    # Keep every producer row. A unit's earlier backend result
                    # does not decide emission of its new holder composition.
                    writer.writerow([function,path])
    def compile_component(item):
        directory = out/f'component-{item[0]}'
        try:
            with stage(directory, 'compile'):
                entries,refusal=compile_one(item)
            return entries,refusal,None
        except PipelineBug as error:
            if not continue_failures:
                raise
            # A producer failure is separate from a backend native exception.
            # Preserve its diagnostic and all siblings' real compiler output.
            return [],None,dict(component=item[1]['id'],members=item[1]['members'],
                stage='producer_error',reason=str(error),logs=str(directory))

    def compile_one(item):
        ordinal, component = item
        members = component['members']
        directory = out/f'component-{ordinal}'
        directory.mkdir(exist_ok=True)
        if units is None:
            with stage(directory, 'extract'):
                if extracted_status[ordinal]:
                    raise RuntimeError(f'source extraction failed: {extracted_status[ordinal]}; see {out}/extract.log')
        description = directory/'component.json'
        description.write_text(json.dumps(component)+'\n')
        scratch = work/f'component-{ordinal}'
        scratch.mkdir(exist_ok=True)
        extracted, lowered, bound = (scratch/(n+'.bc') for n in ('source', 'lowered', 'bound'))
        names = compilation_entries(component)
        if units is None:
            commands = [('lower', [str(arg).replace('{input}', str(extracted)).replace('{output}', str(lowered)) for arg in lowering])]
        else:
            member_list = scratch/'members.txt'
            member_list.write_text(''.join(name+'\n' for name in members))
            # Retained unit indexes keep their canonical decoded paths. Restore
            # only this component's selected products before the existing linker
            # reads them; no frontend or unrelated unit is rebuilt.
            from tools.aot.outputs import restore_retained
            with units.open()as stream:
                selected=[Path(row['unit'])for row in csv.DictReader(stream,delimiter='\t')
                          if row['function']in members and not Path(row['unit']).exists()]
            if selected:
                restore_retained(selected,directory/'unit-input-restoration',jobs=jobs)
            commands = [('compose', [str(linker), '--units', str(units), '--compiled-units',
                '--members', str(member_list), '--out', str(lowered), '--graph', str(scratch/'calls.tsv'),
                *(['--native-symbols',str(Path(environment['EBPFOS_NATIVE_IMAGE']).with_name('native-callable-symbols.txt'))]
                  if environment and environment.get('EBPFOS_NATIVE_IMAGE') and
                    Path(environment['EBPFOS_NATIVE_IMAGE']).with_name('native-callable-symbols.txt').is_file()else[]),
                *[arg for name in names for arg in ('--entry', name)]])]
        for index, transform in enumerate(transforms):
            transformed = scratch/('transformed-'+str(index)+'.bc')
            commands.append(('transform-'+str(index), [str(arg).replace(
                '{input}', str(lowered)).replace('{output}', str(transformed)) for arg in transform]))
            lowered = transformed
        if storage:
            commands.append(('storage', [str(arg).replace('{input}', str(lowered)).replace('{output}', str(bound)) for arg in storage]))
        else:
            bound = lowered
        compiled, refusal = [], None
        try:
            for step, command in commands:
                run(directory, step, command, environment=environment)
            if compose_only:
                from tools.aot.outputs import compress_retained
                retained=compress_retained([bound],directory/'retention',jobs=1)
                (directory/'composition.json').write_text(json.dumps(dict(
                    component=component['id'],members=len(members),entries=names,
                    composed=True,retained=retained))+'\n')
                return [],None
            # Live entry discovery does not decide whether source can compile.
            # Boot-only or fully private groups still have their real bodies;
            # make those reachable for compilation and let target resolution
            # and the actual loader decide any later publication attempt.
            compilation = {**component, 'entry_points': names}
            roots = [dict(ir=str(bound), function=name, target=name, tier='trusted', component=compilation)
                     for name in names]
            compiled = compile_trusted(roots, scratch, driver=driver, packager=packager,
                                       codegen=codegen, environment=environment,
                                       codegen_options=codegen_options, contracts=contracts)
        except BackendFailure as error:
            refusal = dict(component=component['id'], members=members,
                               reason='BPF backend cannot emit component', command=list(map(str, error.cmd)),
                               returncode=error.returncode, logs=str(directory))
        else:
            for entry in compiled:
                entry['object'] = str(directory/Path(entry['object']).name)
        finally:
            # Keep reusable objects and raw diagnostics; bitcode is scratch.
            for path in scratch.iterdir() if scratch.exists() else ():
                if path.suffix != '.bc' and not compose_only:
                    if path.suffix=='.o':
                        from tools.aot.outputs import share
                        share(path,directory/path.name)
                    else:
                        from tools.aot.outputs import publish
                        publish(path, directory/path.name)
            if retain_intermediates and scratch.exists():
                from tools.aot.outputs import compress_retained
                required={Path(entry[key]) for entry in compiled for key in ('ir','load_ir') if entry.get(key)}
                unused=[path for path in scratch.glob('*.bc') if retain_load_ir or path not in required]
                if unused:compress_retained(unused,directory/'unused-ir-retention',jobs=1)
                if retain_load_ir:
                    objects=[p for parent in (scratch,directory) for p in parent.glob('*.o')
                             if not p.is_symlink() and p.open('rb').read(4)==b'\x7fELF']
                    if objects:compress_retained(objects,directory/'object-retention',jobs=1,
                        codec='gzip',level=1,keep_name=True)
        return compiled, refusal

    entries, native, failures = reused, retained_native, []
    # Each compiler owns its directory; merge results in catalog order so
    # scheduling cannot change program order or native exception records.
    selected=[item for item in enumerate(catalog.list())if pending is None or item[1]['id']in pending]
    with thread_map(compile_component, selected, jobs=jobs) as mapped_results:
        for compiled, refusal, failure in mapped_results:
            entries.extend(compiled)
            if refusal is not None:
                native.append(refusal)
            if failure is not None:
                failures.append(failure)
    order={row['id']:index for index,row in enumerate(catalog.list())}
    entries.sort(key=lambda row:order[row['component_id']])
    if continue_failures:
        (out/'producer-failures.json').write_text(json.dumps(failures,indent=2)+'\n')
    return prepare_components(catalog, entries, native, out, target_resolver=target_resolver,
                              image_btf=image_btf, require_all=require_all,native_image=environment.get('EBPFOS_NATIVE_IMAGE') if environment else None)


def prepare_components(catalog, entries, native, out, *, target_resolver=None,
                       image_btf=None, require_all=False,native_image=None):
    """Resolve compiled component entries and prepare one publication.

    Target lookup supplies optional binding hints, never a native decision.
    Unresolved targets reach the execution image loader with their source name.
    Compiler outputs can be retained while this final link-preparation step runs.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    native = list(native)
    catalog.write(out/'catalog.json')
    (out/'programs.json').write_text(json.dumps(entries, indent=2)+'\n')
    (out/'native.json').write_text(json.dumps(native, indent=2)+'\n')
    if target_resolver:
        command = [str(target_resolver), str(image_btf), str(out/'programs.json'),
                   str(out/'catalog.json'), str(out/'targets.json')]
        run(out, 'targets', command)
        with stage(out, 'targets-result'):
            resolution = json.loads((out/'targets.json').read_text())
            entries = resolution['entries']
    (out/'native.json').write_text(json.dumps(native, indent=2)+'\n')
    (out/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    if entries:
        from tools.aot.frames import frames
        prepare(entries, out, frame_reader=frames, pack_objects=True,native_image=native_image)
    return entries, native


def recover_output_aliases(out, *, jobs):
    """Recover completed emission hidden by the old scratch-copy SameFileError.

    This reads the producer's actual final codegen status and its retained
    component input. A failed emission remains a producer outcome. It does
    not run a compiler or make a load/admission decision.
    """
    from .image import compiled_entry_records
    from tools.aot.outputs import share,restore_retained
    import gzip,time
    out=Path(out)
    failures=json.loads((out/'producer-failures.json').read_text())
    original=json.loads((out/'entries.json').read_text())
    if not failures:return original,json.loads((out/'native.json').read_text()),[]
    saved=out/('output-copy-recovery-'+str(time.time_ns()));saved.mkdir()
    for name in ('producer-failures.json','entries.json'):
        (saved/(name+'.gz')).write_bytes(gzip.compress((out/name).read_bytes()))
    def one(failure):
        directory=Path(failure['logs']);scratch=out/'source'/directory.name
        diagnostic=json.loads((directory/'compile.pipeline-bug.json').read_text())
        log=scratch/'component-0.codegen.log'
        terminal=json.loads(log.read_text().splitlines()[-1]) if log.exists() else {}
        if diagnostic.get('error')!='SameFileError' or terminal.get('event')!='end' or terminal.get('returncode')!=0:
            return [],failure
        component=json.loads((scratch/'component-0.json').read_text())
        group=[dict(function=name,target=name,tier='trusted',component=component)
               for name in compilation_entries(component)]
        obj=scratch/'component-0.o';load=scratch/'component-0.package.bc'
        share(obj,directory/obj.name)
        return compiled_entry_records(group,directory/obj.name,load),None
    with thread_map(one,failures,jobs=jobs) as results:observed=list(results)
    recovered=[entry for entries,failure in observed for entry in entries]
    remaining=[failure for entries,failure in observed if failure is not None]
    entries=original+recovered
    missing={Path(entry['load_ir']) for entry in recovered if not Path(entry['load_ir']).exists()}
    if missing:restore_retained(sorted(missing),saved/'restored-ir',jobs=jobs)
    # Keep the compiler catalog order after merging the recovered records.
    catalog=Components.open(out/'catalog.json')
    order={row['id']:index for index,row in enumerate(catalog.list())}
    entries.sort(key=lambda row:order[row['component_id']])
    native=json.loads((out/'native.json').read_text())
    prepare_components(catalog,entries,native,out)
    (out/'producer-failures.json').write_text(json.dumps(remaining,indent=2)+'\n')
    (saved/'result.json').write_text(json.dumps(dict(recovered_entries=len(recovered),
        recovered_components=len(failures)-len(remaining),remaining_failures=len(remaining),
        c_compilation=False,emission=False),indent=2)+'\n')
    return entries,native,remaining


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True,
                        help='catalog, driver, packager; optional whole-closure transforms; source_ir/extractor/lowering or retained units (TSV or compilation.json)/linker; optional storage/codegen/environment/jobs/contracts')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    catalog = Components.open(config.pop('catalog'))
    source = config.pop('source_ir', None)
    # Retained recipes may name the retired lower-level resume layer. Its
    # removal does not make those compiler inputs invalid; compile normally.
    config.pop('resume', None)
    compile_components(catalog, source, args.out, **config)


if __name__ == '__main__':
    main()
