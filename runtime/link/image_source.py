"""Compile discovered source components for a trusted image transaction.

Source transformations run only in the shared C++ compiler tools. Only a BPF
backend refusal keeps a component native, including its private members.
The result lists both executable entries and the explicit native exceptions.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import shutil
import tempfile

from .components import Components
from .image import compile_trusted, prepare
from .pipeline import BackendFailure, run, stage
from tools.kvm_guest import wait_for_guest_memory


def compilation_entries(component):
    return component['entry_points'] or [component.get('root_function', component['members'][0])]


def compile_components(catalog, source, out, *, extractor=None, lowering=(), storage=(),
                       driver, packager, codegen='bpf-codegen', environment=None,
                       target_resolver=None, image_btf=None, native_image=None,
                       jobs=1, changed_members=None, units=None, linker=None, resume=False):
    """Use V's component membership and packager, P's lowering and native data binding.

    ``lowering`` and ``storage`` are compiler command arrays with {input} and
    {output} path placeholders. Every command and raw compiler refusal is kept.
    No failed group contributes entries to the publication transaction.
    ``codegen`` defaults to the shared modified LLVM BPF backend. Its frame
    records preserve the C calling convention at direct function entries.
    ``jobs`` bounds independent compiler processes; results keep catalog order.
    ``native_image`` supplies the matching ELF and its BTF to storage binding,
    including local allocations and source declarations absent in detached BTF.
    ``changed_members`` selects every component holding those source members.
    An update requires all holders to compile before its one L1 transaction.
    ``units`` is the shared component linker's function/unit TSV, or UNITS'
    compilation.json naming retained per-root compiler products. With
    ``linker``, it replaces original-source extraction and lowering; storage
    binding and publication stay shared.
    ``resume`` reuses completed component results only for an explicit same-run
    continuation with unchanged inputs and compiler recipe. Missing objects
    are compiled again; an interrupted component has no completion receipt.
    Supply lowered products before native import packaging, so member calls
    are still source calls rather than deliberately bound native imports.
    """
    if native_image is not None:
        environment = {**(environment or {}),
                       'EBPFOS_NATIVE_IMAGE': str(Path(native_image).resolve(strict=True))}
    if changed_members is not None:
        changed = set(changed_members)
        if not changed:
            raise ValueError('shared-member publication needs changed members')
        selected = [c for c in catalog.list() if changed.intersection(
            set(c['members']) | set(c.get('source_functions', [])))]
        found = {m for c in selected for m in c['members'] + c.get('source_functions', [])}
        if changed - found:
            raise ValueError('changed members absent from catalog: ' + ', '.join(sorted(changed - found)))
        # A shared source body can occur in several independent objects. Select
        # every holder before preparing the single entry transaction.
        catalog = Components({**catalog.catalog, 'components': selected})
    with tempfile.TemporaryDirectory(prefix='wk-source-', dir='/var/tmp') as work:
        return _compile_components(catalog, source, out, Path(work), extractor=extractor,
            lowering=lowering, storage=storage, driver=driver, packager=packager,
            codegen=codegen, environment=environment, target_resolver=target_resolver,
            image_btf=image_btf, jobs=jobs, require_all=changed_members is not None,
            units=units, linker=linker, resume=resume)


def _compile_components(catalog, source, out, work, *, extractor, lowering, storage,
                        driver, packager, codegen, environment, target_resolver, image_btf, jobs, require_all,
                        units, linker, resume):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out/'image.tsv').unlink(missing_ok=True)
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
        if linker is None:
            raise ValueError('retained units require the shared component linker')
        if units.suffix == '.json':
            compilation = units
            units = out/'units.tsv'
            with units.open('w', newline='') as stream:
                writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
                writer.writerow(['function', 'unit'])
                for row in json.loads(compilation.read_text()):
                    # Keep every producer row. A unit's earlier backend result
                    # does not decide emission of its new holder composition.
                    writer.writerow([row['function'],
                        compilation.parent/str(row['id'])/'lowered.bc'])
    def compile_component(item):
        directory = out/f'component-{item[0]}'
        completed = directory/'result.json'
        with stage(directory, 'compile'):
            if resume and completed.is_file():
                result = json.loads(completed.read_text())
                if all(Path(entry['object']).is_file() for entry in result['entries']):
                    return result['entries'], result['native']
            # An interrupted replacement must never expose a previous result
            # as completion of this compilation.
            completed.unlink(missing_ok=True)
            compiled, refusal = compile_one(item)
            temporary = completed.with_suffix('.json.tmp')
            temporary.write_text(json.dumps(dict(entries=compiled, native=refusal))+'\n')
            temporary.replace(completed)
            return compiled, refusal

    def compile_one(item):
        # A long batch can outlive the memory available at its initial launch.
        # Apply the operator's heavy-job prerequisite to each actual compile.
        wait_for_guest_memory('runtime component compile', minimum=12)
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
            commands = [('compose', [str(linker), '--units', str(units), '--compiled-units',
                '--members', str(member_list), '--out', str(lowered), '--graph', str(scratch/'calls.tsv'),
                *[arg for name in names for arg in ('--entry', name)]])]
        if storage:
            commands.append(('storage', [str(arg).replace('{input}', str(lowered)).replace('{output}', str(bound)) for arg in storage]))
        else:
            bound = lowered
        compiled, refusal = [], None
        try:
            for step, command in commands:
                run(directory, step, command, environment=environment)
            # Live entry discovery does not decide whether source can compile.
            # Boot-only or fully private groups still have their real bodies;
            # make those reachable for compilation and let target resolution
            # and the actual loader decide any later publication attempt.
            compilation = {**component, 'entry_points': names}
            roots = [dict(ir=str(bound), function=name, target=name, tier='trusted', component=compilation)
                     for name in names]
            compiled = compile_trusted(roots, scratch, driver=driver, packager=packager,
                                       codegen=codegen, environment=environment)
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
                if path.suffix != '.bc':
                    shutil.copyfile(path, directory/path.name)
            shutil.rmtree(scratch)
        return compiled, refusal

    entries, native = [], []
    # Each compiler owns its directory; merge results in catalog order so
    # scheduling cannot change program order or native exception records.
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for compiled, refusal in pool.map(compile_component, enumerate(catalog.list())):
            entries.extend(compiled)
            if refusal is not None:
                native.append(refusal)
    return prepare_components(catalog, entries, native, out, target_resolver=target_resolver,
                              image_btf=image_btf, require_all=require_all)


def prepare_components(catalog, entries, native, out, *, target_resolver=None,
                       image_btf=None, require_all=False):
    """Resolve compiled component entries and prepare one publication.

    Target lookup supplies optional binding hints, never a native decision.
    Unresolved targets reach the execution image loader with their source name.
    Compiler outputs can be retained while this final link-preparation step runs.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out/'image.tsv').unlink(missing_ok=True)
    native = list(native)
    catalog.write(out/'catalog.json')
    (out/'programs.json').write_text(json.dumps(entries, indent=2)+'\n')
    (out/'native.json').write_text(json.dumps(native, indent=2)+'\n')
    if target_resolver:
        if not image_btf:
            raise ValueError('native target resolution requires the execution image BTF')
        command = [str(target_resolver), str(image_btf), str(out/'programs.json'),
                   str(out/'catalog.json'), str(out/'targets.json')]
        run(out, 'targets', command)
        with stage(out, 'targets-result'):
            resolution = json.loads((out/'targets.json').read_text())
            entries = resolution['entries']
    (out/'native.json').write_text(json.dumps(native, indent=2)+'\n')
    (out/'entries.json').write_text(json.dumps(entries, indent=2)+'\n')
    if require_all and native:
        raise ValueError('shared-member publication has native or refused holders; see native.json')
    if entries:
        from tools.aot.frames import frames
        prepare(entries, out, frame_reader=frames)
    return entries, native


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True,
                        help='catalog, driver, packager; source_ir/extractor/lowering or retained units (TSV or compilation.json)/linker; optional storage/codegen/environment/jobs')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    catalog = Components.open(config.pop('catalog'))
    source = config.pop('source_ir', None)
    compile_components(catalog, source, args.out, **config)


if __name__ == '__main__':
    main()
