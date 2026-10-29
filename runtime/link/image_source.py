"""Compile discovered source components for a trusted image transaction.

Source transformations run only in the shared C++ compiler tools. A failed
component stays native as a whole, including its private members.
The result lists both executable entries and the explicit native exceptions.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from .components import Components
from .image import compile_trusted, prepare


def compilation_entries(component):
    return component['entry_points'] or [component.get('root_function', component['members'][0])]


def compile_components(catalog, source, out, *, extractor, lowering, storage,
                       driver, packager, codegen='llc-18', environment=None,
                       target_resolver=None, image_btf=None, native_image=None,
                       jobs=1, changed_members=None):
    """Use V's component membership and packager, P's lowering and native data binding.

    ``lowering`` and ``storage`` are compiler command arrays with {input} and
    {output} path placeholders. Every command and raw compiler refusal is kept.
    No failed group contributes entries to the publication transaction.
    ``jobs`` bounds independent compiler processes; results keep catalog order.
    ``native_image`` supplies the matching ELF and its BTF to storage binding,
    including local allocations and source declarations absent in detached BTF.
    ``changed_members`` selects every component holding those source members.
    An update requires all holders to compile before its one L1 transaction.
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
            image_btf=image_btf, jobs=jobs, require_all=changed_members is not None)


def _compile_components(catalog, source, out, work, *, extractor, lowering, storage,
                        driver, packager, codegen, environment, target_resolver, image_btf, jobs, require_all):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out/'image.tsv').unlink(missing_ok=True)
    source = Path(source).resolve(strict=True)
    description = out/'catalog.json'
    description.write_text(json.dumps(catalog.catalog)+'\n')
    extraction = [str(extractor), '--catalog', str(source), str(description), str(work)]
    (out/'extract.json').write_text(json.dumps(extraction)+'\n')
    with (out/'extract.log').open('wb') as log:
        subprocess.run(extraction, env={**os.environ, **(environment or {})},
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    shutil.copyfile(work/'source-status.json', out/'source-status.json')
    extracted_status = {s['index']: s['returncode'] for s in json.loads((out/'source-status.json').read_text())}
    def compile_component(item):
        ordinal, component = item
        members = component['members']
        directory = out/f'component-{ordinal}'
        directory.mkdir(exist_ok=True)
        if extracted_status[ordinal]:
            return [], dict(component=component['id'], members=members,
                               reason='source extraction refused component',
                               returncode=extracted_status[ordinal], logs=str(out/'extract.log'))
        description = directory/'component.json'
        description.write_text(json.dumps(component)+'\n')
        scratch = work/f'component-{ordinal}'
        extracted, lowered, bound = (scratch/(n+'.bc') for n in ('source', 'lowered', 'bound'))
        commands = [
            ('lower', [str(arg).replace('{input}', str(extracted)).replace('{output}', str(lowered)) for arg in lowering]),
            ('storage', [str(arg).replace('{input}', str(lowered)).replace('{output}', str(bound)) for arg in storage]),
        ]
        compiled, refusal = [], None
        try:
            for step, command in commands:
                (directory/(step+'.json')).write_text(json.dumps(command)+'\n')
                with (directory/(step+'.log')).open('wb') as log:
                    subprocess.run(command, env={**os.environ, **(environment or {})},
                                   stdout=log, stderr=subprocess.STDOUT, check=True)
            # Live entry discovery does not decide whether source can compile.
            # Boot-only or fully private groups still have their real bodies;
            # make those reachable for compilation and let target resolution
            # and the actual loader decide any later publication attempt.
            names = compilation_entries(component)
            compilation = {**component, 'entry_points': names}
            roots = [dict(ir=str(bound), function=name, target=name, tier='trusted', component=compilation)
                     for name in names]
            compiled = compile_trusted(roots, scratch, driver=driver, packager=packager,
                                       codegen=codegen, environment=environment)
        except subprocess.CalledProcessError as error:
            refusal = dict(component=component['id'], members=members,
                               reason='compiler refused component', command=list(map(str, error.cmd)),
                               returncode=error.returncode, logs=str(directory))
        else:
            for entry in compiled:
                entry['object'] = str(directory/Path(entry['object']).name)
        finally:
            # Keep reusable objects and raw diagnostics; bitcode is scratch.
            for path in scratch.iterdir():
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

    Missing native BTF entries leave their entire component native. Other
    components continue; an update of a shared member still needs every holder.
    Compiler outputs can be retained while this final link-preparation step runs.
    """
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out/'image.tsv').unlink(missing_ok=True)
    native = list(native)
    (out/'catalog.json').write_text(json.dumps(catalog.catalog)+'\n')
    (out/'programs.json').write_text(json.dumps(entries, indent=2)+'\n')
    (out/'native.json').write_text(json.dumps(native, indent=2)+'\n')
    if target_resolver:
        if not image_btf:
            raise ValueError('native target resolution requires the execution image BTF')
        command = [str(target_resolver), str(image_btf), str(out/'programs.json'),
                   str(out/'catalog.json'), str(out/'targets.json')]
        (out/'targets-command.json').write_text(json.dumps(command)+'\n')
        with (out/'targets.log').open('wb') as log:
            result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
        if result.returncode not in (0, 1):
            raise subprocess.CalledProcessError(result.returncode, command)
        resolution = json.loads((out/'targets.json').read_text())
        unbound = resolution['unbound']
        if result.returncode and not unbound:
            raise subprocess.CalledProcessError(result.returncode, command)
        by_entry = {name: c for c in catalog.list() for name in compilation_entries(c)}
        refused = {}
        for row in unbound:
            component = by_entry[row['source']]
            refused.setdefault(component['id'], []).append(row)
        bad_objects = {e['object'] for e in entries
                       if by_entry[e['target']]['id'] in refused}
        for component in catalog.list():
            if component['id'] in refused:
                native.append(dict(component=component['id'], members=component['members'],
                    reason='native target resolution refused component',
                    targets=refused[component['id']], logs=str(out/'targets.log')))
        entries = [e for e in resolution['entries'] if e['object'] not in bad_objects]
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
                        help='source_ir, catalog, extractor, lowering/storage command arrays, driver, packager, optional codegen/environment/jobs')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    catalog = Components.open(config.pop('catalog'))
    source = config.pop('source_ir')
    compile_components(catalog, source, args.out, **config)


if __name__ == '__main__':
    main()
