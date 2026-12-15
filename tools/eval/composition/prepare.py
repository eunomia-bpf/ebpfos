"""Prepare a filesystem component after make updates this tree's Source units."""
import argparse
from contextlib import ExitStack
import csv
import json
import os
import subprocess
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from runtime.link.components import Components
from tools.eval.composition.probe_release import probe_sources, subsystem_sources

SUBSYSTEM_QUERY = ('fromstream(2|truncate_stream(inputs|select(.[0][0]=="components"))) | '
                   'select($wanted[0][.root_function // ""] or '
                   'any(.entry_points[]?; $wanted[0][.]))')


def executable_sections(entries):
    from tools.aot.elf import ELF
    return [{section.name: section.data for section in
             ELF(path, machine=None, load_symbols=False).sections if section.header[2] & 4}
            for path in sorted({entry['object'] for entry in entries})]


def retain_runtime_package(package, out, *, dry_run=False):
    """Keep a measured component's runtime inputs before the next version."""
    import shutil
    from tools.common import thread_map
    from tools.aot.outputs import share
    files=json.loads((package/'files.json').read_text())
    entries=json.loads((package/'entries.json').read_text())
    pools=sorted({e['constant_pool'] for e in entries if e.get('constant_pool')})
    metadata=[p for p in package.iterdir() if p.is_file() and
              p.name in ('entries.json','catalog.json','catalog.json.gz','native.json','option-b-facts.json')]
    estimate=(sum(Path(p).stat().st_size for p in files.values())+
              sum(p.stat().st_size for p in metadata)+sum(Path(p).stat().st_size for p in pools))
    if dry_run:
        print(json.dumps(dict(package=str(package),out=str(out),files=len(files),entries=len(entries),
            estimated_additional_bytes=estimate,load_ir='hard links to closed retained IR',compile=False)))
        return
    before=shutil.disk_usage(out.parent)
    out.mkdir(parents=True,exist_ok=False)
    def copy(row):
        name,source=row;destination=out/name;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,destination)
        return name,str(destination)
    with thread_map(copy,files.items()) as copied:retained=dict(copied)
    with thread_map(copy,[(f'pools/{i}.o',p) for i,p in enumerate(pools)]) as copied:
        pool_files=dict(copied)
    pool_map={p:pool_files[f'pools/{i}.o']for i,p in enumerate(pools)}
    for p in metadata:shutil.copy2(p,out/('original-'+p.name))
    image=[line.split('\t') for line in (package/'image.tsv').read_text().splitlines()]
    objects={(r[1],r[2]):retained[r[0]] for r in image}
    irs=sorted({e['load_ir'] for e in entries if e.get('load_ir')})
    (out/'ir').mkdir()
    def keep_ir(row):
        index,name=row;source=Path(name);destination=out/'ir'/f'{index}.bc'
        if not source.exists():source=source.with_name(source.name+'.zst');destination=destination.with_name(destination.name+'.zst')
        share(source,destination)
        return name,str(out/'ir'/f'{index}.bc')
    with thread_map(keep_ir,enumerate(irs)) as copied:ir_map=dict(copied)
    for e in entries:
        e['object']=objects[(e.get('program') or e['target'],e['target'])]
        if e.get('load_ir'):e['load_ir']=ir_map[e['load_ir']]
        if e.get('constant_pool'):e['constant_pool']=pool_map[e['constant_pool']]
    (out/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    (out/'original-files.json').write_text((package/'files.json').read_text())
    (out/'files.json').write_text(json.dumps(retained,indent=2)+'\n')
    after=shutil.disk_usage(out)
    report=dict(package=str(package),files=len(files),entries=len(entries),load_ir=len(irs),
        estimated_additional_bytes=estimate,disk_before=before._asdict(),disk_after=after._asdict(),
        source_ir='immutable retained inode links; runtime objects and metadata copied',compile=False)
    (out/'retention.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


def restore_runtime_parts(parts, out, *, dry_run=False, package_subdir=None):
    """Restore an existing measured runtime package from its Git transport.

    Only the object's existing data/ELF bytes and path metadata are handled;
    no compiler, producer, image or toolchain build is invoked.
    """
    import io
    import gzip
    import tarfile
    import shutil
    if dry_run:
        print(json.dumps(dict(parts=list(map(str,parts)),out=str(out),package_subdir=package_subdir,
            archive_bytes=sum(p.stat().st_size for p in parts if p.is_file()),image_compile=False,compile=False)))
        return
    out.mkdir(parents=True,exist_ok=False)
    before=shutil.disk_usage(out)
    directory=len(parts)==1 and parts[0].is_dir()
    if directory:
        # Older retained packages use the same maps plus a per-file transport
        # CSV rather than tar parts. Preserve already-compressed source bytes.
        from tools.common import thread_map
        source=parts[0]
        transport=list(csv.DictReader((source/'transport.csv').open()))
        def restore(row):
            payload=(source/row['transport']).read_bytes()
            if row['source_was_gzip'].lower()!='true':payload=gzip.decompress(payload)
            target=out/row['name'];target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(payload)
            return dict(name=row['name'],bytes=len(payload),recorded_source_bytes=int(row['source_bytes']))
        with thread_map(restore,transport) as copied:observed=list(copied)
        (out/'transport-copy.json').write_text(json.dumps(observed,indent=2)+'\n')
        for name in ('files.json','entries.json'):
            (out/name).write_bytes(gzip.decompress((source/(name+'.gz')).read_bytes()))
        members=len(transport)+2
    else:
        with tarfile.open(fileobj=io.BytesIO(b''.join(p.read_bytes() for p in parts))) as archive:
            members=len(archive.getmembers())
            archive.extractall(out,filter='data')
    if package_subdir is not None:out=out/package_subdir
    files=json.loads((out/'files.json').read_text())
    (out/'transport-files.json').write_text(json.dumps(files,indent=2)+'\n')
    common=Path(os.path.commonpath(list(files.values())))
    if common.suffix:common=common.parent
    def rebase(value):
        path=Path(value)
        try:return str(out/path.relative_to(common))
        except ValueError:return value
    files={name:rebase(value) for name,value in files.items()}
    (out/'files.json').write_text(json.dumps(files,indent=2)+'\n')
    entry_path=out/'entries.json'
    entries=json.loads(entry_path.read_text())if entry_path.exists()else None
    if entries is not None:(out/'transport-entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    for entry in entries or []:
        for key in ('object','constant_pool','load_ir'):
            if entry.get(key):entry[key]=rebase(entry[key])
    if directory:
        # The older entry map named producer intermediates; image.tsv names
        # the actual retained merged load objects. Keep original metadata too.
        image=[line.split('\t') for line in (out/'image.tsv').read_text().splitlines()]
        objects={(row[1],row[2]):files[row[0]] for row in image}
        for entry in entries or []:
            actual=objects.get((entry.get('program')or entry['target'],entry['target']))
            if actual:entry['object']=actual
    if entries is not None:entry_path.write_text(json.dumps(entries,indent=2)+'\n')
    missing=[dict(name=name,path=path)for name,path in files.items()if not Path(path).is_file()]
    report=dict(parts=list(map(str,parts)),out=str(out),archive_members=members,
        entries=len(entries)if entries is not None else None,files=len(files),missing=missing,
        image_compile=False,compilation=dict(CC=0,LD=0,AR=0),
        before=before._asdict(),after=shutil.disk_usage(out)._asdict())
    if directory:
        report['transport_byte_differences']=[row for row in observed if row['bytes']!=row['recorded_source_bytes']]
        report['missing_nonruntime_references']=[dict(target=e['target'],field=key,path=e[key])
            for e in entries for key in ('constant_pool','load_ir')if e.get(key)and not Path(e[key]).is_file()]
    (out/'restore.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


def pack_runtime(tree, out, phase):
    """Repackage retained objects, reporting metadata and executable equality."""
    import gzip, time, shutil
    from runtime.link.image import prepare as prepare_image
    from tools.aot.elf import ELF
    from tools.common import thread_map, write_csv
    folder = out/phase
    entries = json.loads((folder/'entries.json').read_text())
    saved = out/('runtime-pack-before-'+str(time.time_ns()))
    saved.mkdir()
    for name in ('entries.json', 'files.json', 'image.tsv', 'operations.tsv', 'functions.tsv'):
        path = folder/name
        if path.exists():
            (saved/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    before = shutil.disk_usage(out)
    prepare_image(entries, folder, pack_objects=True, native_image=tree/'inputs/aot.vmlinux')
    files = json.loads((folder/'files.json').read_text())
    names = list(dict.fromkeys(line.split('\t')[0] for line in (folder/'image.tsv').read_text().splitlines()))
    pairs = list(zip(dict.fromkeys(entry['object'] for entry in entries), names))

    def compare(pair):
        original, name = pair
        left, right = ELF(original, machine=247), ELF(files[name], machine=247)
        def records(image):
            rows = []
            for section in image.sections:
                if section.name == '.BPF.koperations':
                    fields = section.data.split(b'\0')
                    rows.extend(zip(fields[::2], fields[1::2]))
            return rows
        old, new = records(left), records(right)
        def sections(image):
            # The ELF editor's shared string table carries section names;
            # compare symbols semantically and every other section verbatim.
            return [(s.name, s.data) for i, s in enumerate(image.sections)
                    if i != image.shstr and s.name != '.BPF.koperations']
        def symbols(image):
            return [(image.symbol_name(s), *s[1:]) for s in image.symbols]
        def executable(image):
            return [(s.name,s.data)for s in image.sections if s.header[2]&4]
        def btf(image):
            return [(s.name,s.data)for s in image.sections if s.name in ('.BTF','.BTF.ext')]
        def runtime_symbols(image):
            rows=[]
            for index,symbol in enumerate(image.symbols):
                if symbol[1]&15 in (3,4):continue
                owner=image.symbol_sections[index]
                section=image.sections[owner].name if 0<owner<len(image.sections)else owner
                if isinstance(section,str)and section.startswith('.debug'):continue
                rows.append((image.symbol_name(symbol),symbol[1],symbol[2],section,*symbol[4:]))
            return sorted(rows,key=repr)
        return dict(original=original, runtime=files[name], records_before=len(old),
            records_after=len(new), unique_records_before=len(set(old)),
            mappings_equal=list(dict.fromkeys(old)) == new,
            other_sections_equal=sections(left) == sections(right),
            symbols_equal=symbols(left) == symbols(right),
            executable_sections_equal=executable(left)==executable(right),
            btf_sections_equal=btf(left)==btf(right),
            runtime_symbols_equal=runtime_symbols(left)==runtime_symbols(right),
            metadata_bytes_before=sum(len(s.data) for s in left.sections if s.name == '.BPF.koperations'),
            metadata_bytes_after=sum(len(s.data) for s in right.sections if s.name == '.BPF.koperations'))
    with thread_map(compare, pairs, jobs=os.cpu_count() or 1) as values:
        rows = list(values)
    write_csv(saved/'objects.csv', rows)
    result = dict(objects=len(rows), records_before=sum(r['records_before'] for r in rows),
        records_after=sum(r['records_after'] for r in rows),
        metadata_bytes_before=sum(r['metadata_bytes_before'] for r in rows),
        metadata_bytes_after=sum(r['metadata_bytes_after'] for r in rows),
        mappings_changed=sum(not r['mappings_equal'] for r in rows),
        other_sections_changed=sum(not r['other_sections_equal'] for r in rows),
        symbols_changed=sum(not r['symbols_equal'] for r in rows),
        executable_sections_changed=sum(not r['executable_sections_equal']for r in rows),
        btf_sections_changed=sum(not r['btf_sections_equal']for r in rows),
        runtime_symbols_changed=sum(not r['runtime_symbols_equal']for r in rows),
        previous_records=str(saved), volume_before=before._asdict(),
        volume_after=shutil.disk_usage(out)._asdict(), compiler_invocations=0,
        scope='Retained ELF metadata serialization; comparisons report observations, not admission')
    (saved/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


def qualify_storage_adapter(tree,unit,out):
    """Compare the retained failing Source stage with the repaired adapter."""
    import re,shutil
    from tools.common import write_csv
    out.mkdir(parents=True,exist_ok=True)
    source=unit/'constant-data.bc';before=unit/'kernel-globals.bc'
    for path in (source,before):
        shutil.copyfile(path,out/('before-'+path.name))
    recipe=json.loads((tree/'units/kernel-globals.recipe.json').read_text())
    environment={key:value for key,value in os.environ.items() if key not in recipe['unset']}
    environment.update(recipe['environment'])
    command=['opt-18','-load-pass-plugin='+str(tree/'compiler/kernel-globals.so'),
             '-passes='+recipe['passes'],str(source),'-o',str(out/'after.bc')]
    with (out/'worker.log').open('a') as log:
        subprocess.run(command,env=environment,stdout=log,stderr=subprocess.STDOUT,check=True)
    def globals_at(path):
        text=subprocess.check_output(['llvm-dis-18',str(path),'-o','-'],text=True)
        return {line.split(' = ',1)[0]:line for line in text.splitlines()
                if line.startswith('@') and ' = ' in line}
    original,old,new=map(globals_at,(source,before,out/'after.bc'))
    names=[name for name,line in original.items() if 'unnamed_addr constant' in line]
    rows=[dict(symbol=name,source=original[name],before=old.get(name,''),after=new.get(name,''),
               before_ksym='section ".ksyms"' in old.get(name,''),
               after_ksym='section ".ksyms"' in new.get(name,'')) for name in names]
    write_csv(out/'literals.csv',rows)
    result=dict(source=str(source),previous=str(before),command=command,literals=len(rows),
        before_literal_ksyms=sum(row['before_ksym'] for row in rows),
        after_literal_ksyms=sum(row['after_ksym'] for row in rows),
        image_build=False,source_compilation=False,backend_build=False,
        scope='Retained Source-stage diagnostic; guest publication remains unobserved')
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


def repackage_retained(tree,out,phase,components,config,estimate=None):
    """Repackage affected retained driver outputs through the same producer."""
    import time,gzip,shutil
    from runtime.link.image import compile_trusted,prepare as prepare_image
    from tools.aot.outputs import restore_retained
    from tools.aot.bind_koperations import TargetBindings,prepare as bind
    from tools.common import thread_map
    destination=out/phase;compiler=tree/'compiler'
    volume_before=shutil.disk_usage(out)
    old=json.loads((destination/'entries.json').read_text())
    files=json.loads((destination/'files.json').read_text())
    object_names=list(dict.fromkeys(line.split('\t')[0] for line in (destination/'image.tsv').read_text().splitlines()))
    staged={source:Path(files[name]) for source,name in zip(dict.fromkeys(entry['object'] for entry in old),object_names)}
    saved=out/('repackage-before-'+str(time.time_ns()));saved.mkdir()
    for name in ('entries.json','files.json','image.tsv','operations.tsv'):
        path=destination/name
        if path.exists():(saved/(name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    catalog=Components.open(destination/'catalog.json')
    selected=[(index,row) for index,row in enumerate(catalog.list()) if row['id'] in components]
    jobs=int(config.get('jobs') or os.cpu_count() or 1)
    loads=[destination/'source'/('component-'+str(index))/'component-0.load.bc' for index,row in selected]
    missing=[path for path in loads if not path.exists()]
    if missing:restore_retained(missing,saved/'restored-driver-ir',jobs=jobs)
    options=(['--source-invariants'] if phase=='baseline' else
             ['--source-invariants-from='+str(out/'baseline/option-b-facts.json')])
    def one(item):
        index,component=item;scratch=destination/'source'/('component-'+str(index))
        roots=[dict(ir=str(scratch/'component-0.load.bc'),function=name,target=name,
                    tier='trusted',component=component) for name in component['entry_points'] or [component['root_function']]]
        return compile_trusted(roots,scratch,driver=compiler/'driver',codegen=compiler/'bpf-codegen',
            packager=compiler/'native-component',environment={'EBPFOS_TYPE_BTF':str(tree/'inputs/native.vmlinux')},
            codegen_options=options,reuse_driver=True)
    with thread_map(one,selected,jobs=jobs) as values:repaired=[entry for group in values for entry in group]
    resolver=TargetBindings(tree/'inputs/aot.vmlinux',census=compiler/'census-unit',ids=compiler/'koperation-ids')
    # This candidate was emitted directly before. Namespaced target binding
    # gives the repaired objects their own constant pools through the shared path.
    bind(repaired,resolver,destination,codegen=compiler/'bpf-codegen',jobs=jobs,
         original_entries=json.loads((out/'baseline/entries.json').read_text()) if phase=='candidate' else None,
         source_invariants=phase=='baseline',bind_pools=True)
    repaired=json.loads((destination/'entries.json').read_text())
    replacements={(entry['component_id'],entry['program'],entry['target']):entry for entry in repaired}
    combined=[]
    for entry in old:
        key=entry['component_id'],entry['program'],entry['target']
        if key in replacements:entry=replacements[key]
        elif not Path(entry['object']).exists():entry=dict(entry,object=str(staged[entry['object']]))
        combined.append(entry)
    (destination/'entries.json').write_text(json.dumps(combined,indent=2)+'\n')
    prepare_image(combined,destination,pack_objects=True,native_image=tree/'inputs/aot.vmlinux')
    result=dict(components=len(selected),repaired_entries=len(repaired),total_entries=len(combined),
        c_compilation=False,driver_reused=True,previous_records=str(saved),
        disk=dict(estimated_additional_gib=estimate,before=volume_before._asdict(),after=shutil.disk_usage(out)._asdict()))
    (saved/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


def subsystem_catalog(tree, prefixes, out, discovery_input=None, *, reader=None, component_roots=None):
    """Select all compiler-discovered roots in a source subsystem, not one holder."""
    from tools.aot.tree import modules
    from tools.common import thread_map
    out.mkdir(parents=True, exist_ok=True)
    def names(path):
        with path.open() as stream:
            return [r['function'] for r in csv.DictReader(stream, delimiter='\t')
                    if any(prefix in '/'+r.get('source', '').lstrip('/') for prefix in prefixes)]
    if component_roots is not None:
        wanted = json.loads(Path(component_roots).read_text())
    else:
        with thread_map(names, sorted((tree/'inputs/inventory').glob('*/functions.tsv'))) as results:
            wanted = {name: True for group in results for name in group}
    selected = out/'source-functions.json'
    selected.write_text(json.dumps(wanted)+'\n')
    listed = modules(tree)
    command = [str(reader or tree/'compiler/link-units'), str(listed[0]),
        str(tree/'inputs/native.vmlinux'), '--components', '--after-initmem',
        '--inline-inputs', str(tree/'inputs/link.json'),
        '--component-roots', str(selected),
        *[arg for module in listed[1:] for arg in ('--source-module', str(module))]]
    if discovery_input:
        command = (['gzip', '-dc'] if str(discovery_input).endswith('.gz') else ['cat'])+[str(discovery_input)]
    # Stream one discovered component at a time. This avoids loading the full,
    # heavily overlapping catalog into Python just to select a subsystem.
    components = []
    with (out/'discovery.log').open('w') as log:
        with ExitStack() as processes:
            reader = processes.enter_context(subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log))
            stream = reader.stdout
            capture = None
            if not discovery_input:
                # The reader receives the roots before materializing groups.
                # This raw output is complete for those roots, not for other
                # subsystems. Older full-catalog inputs remain readable above.
                capture = processes.enter_context(subprocess.Popen(
                    ['tee', str(out/'root-catalog.json')], stdin=stream, stdout=subprocess.PIPE, stderr=log))
                stream.close()
                stream = capture.stdout
            with subprocess.Popen(['jq', '-nc', '--stream', '--slurpfile', 'wanted', str(selected), SUBSYSTEM_QUERY],
                                  stdin=stream, stdout=subprocess.PIPE, text=True) as selector:
                stream.close()
                for line in selector.stdout:
                    components.append(json.loads(line))
                if selector.wait():
                    raise subprocess.CalledProcessError(selector.returncode, selector.args)
            if capture is not None and capture.wait():
                raise subprocess.CalledProcessError(capture.returncode, capture.args)
            if reader.wait():
                raise subprocess.CalledProcessError(reader.returncode, reader.args)
    catalog = Components(dict(components=components))
    catalog.write(out/'catalog.json')
    (out/'selection.json').write_text(json.dumps(dict(source_prefixes=prefixes,
        component_roots=str(component_roots) if component_roots is not None else None,
        source_functions=len(wanted), components=len(components),
        selection='all matching source roots and holders; no replaceability filter',
        scope='compiler-discovered subsystem closures; actual native exceptions and publication remain measured'))+'\n')
    return catalog


def build_discovery_reader():
    """Update only the requested discovery reader in its existing build."""
    from tools.aot.outputs import point
    from tools.toolchain import HOME, _build
    work = HOME/'llvm-bpf'
    for name in ('link_units.cpp', 'minimal_components.h'):
        path = Path('tools/componentizer/component_link')/name
        point(work/'source'/path, ROOT/path)
    return _build('link-units', work, jobs=os.cpu_count() or 1)


def extractor_products(tree, out, evidence, action):
    """Capture passing raw products, then compare the repaired extractor in place."""
    from tools.common import thread_map
    evidence.mkdir(parents=True,exist_ok=True)
    folders=sorted(p.parent for p in (out/'candidate-units').rglob('proposal.json'))
    def one(folder):
        relative=folder.relative_to(out/'candidate-units')
        archive=evidence/relative/'before.zip'
        products=folder/'extracted'
        if action=='capture':
            if not (products/'functions-0.tsv').exists():
                return dict(source=str(relative),before='missing')
            archive.parent.mkdir(parents=True,exist_ok=True)
            paths=sorted(p for p in products.rglob('*') if p.is_file() and p.suffix in ('.bc','.tsv'))
            with ZipFile(archive,'w',compression=ZIP_DEFLATED) as saved:
                for path in paths:saved.write(path,str(path.relative_to(products)))
            return dict(source=str(relative),before='recorded',products=len(paths))
        proposal=json.loads((folder/'proposal.json').read_text())
        command=[str(tree/'compiler/units'),'--input',str(folder/'source.bc'),
            '--out',str(products),'--native-pointer-results','--native-symbols',
            str(tree/'inputs/native-callable-symbols.txt'),
            '--select-function='+','.join(proposal['functions'])]
        with (folder/'extractor-qualification.log').open('a') as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        matched,changed=[],[]
        if archive.exists():
            with ZipFile(archive) as saved:
                for name in saved.namelist():
                    path=products/name
                    (matched if path.exists() and path.read_bytes()==saved.read(name) else changed).append(name)
        return dict(source=str(relative),returncode=result.returncode,
            compared=len(matched)+len(changed),same=len(matched),changed=changed,
            before='recorded' if archive.exists() else 'missing',log=str(folder/'extractor-qualification.log'))
    with thread_map(one,folders) as results:records=list(results)
    (evidence/(action+'.json')).write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(dict(action=action,units=len(records),
        compared=sum(r.get('compared',0) for r in records),same=sum(r.get('same',0) for r in records),
        changed=sum(len(r.get('changed',[])) for r in records),
        failed=sum(r.get('returncode',0)!=0 for r in records),evidence=str(evidence))))


def release_units(tree, prefixes, releases, out, *, jobs, source_identities=None,retain_intermediates=False,
                  reuse_captured=False,native_formals=None,native_entry_abi=False,native_pointer_fields=None,
                  source_projection=None):
    """Lower changed translation units before composing their shared closures."""
    from runtime.link.source_proposal import prepare as proposal
    from tools.common import thread_map
    projection=json.loads(Path(source_projection).read_text())if source_projection else None
    sources = subsystem_sources(tree, ['/'+path.lstrip('/')for path in projection['source_inputs']]
                                if projection else prefixes)
    if projection:sources={path:names for path,names in sources.items()if path in projection['source_inputs']}
    image_release = subprocess.check_output(['git', '-C', str(ROOT/'kernel'), 'rev-parse', 'HEAD'], text=True).strip()
    if projection:
        chosen={path:dict(source=projection['source_inputs'][path],release=projection['commit'])for path in sources}
    elif reuse_captured:
        chosen=json.loads((out/'release-selection.json').read_text())['per_file']
    else:
        rows, accepted = probe_sources(tree, ROOT/'kernel', sources, releases, out/'release-probe',
                                      image_release=image_release, jobs=jobs)
        chosen = {path: next((r for r in rows if r['source_file'] == path and r['compiles'] == 'yes'),
                            next(r for r in rows if r['source_file'] == path)) for path in sources}
    identity_path=source_identities or out/'source-identities.json'
    identities=json.loads(identity_path.read_text())['functions'] if identity_path.exists() else []
    def one(path):
        recipe = Path(path).parent/('.'+Path(path).with_suffix('.o').name+'.cmd')
        folder=out/'candidate-units'/path
        folder.mkdir(parents=True,exist_ok=True)
        if retain_intermediates and not reuse_captured:
            from tools.aot.outputs import restore_retained
            missing=[path.with_name(path.name[:-4]) for path in folder.rglob('*.bc.zst')
                     if not path.with_name(path.name[:-4]).exists()]
            if missing:restore_retained(missing,folder/'restored-inputs',jobs=jobs)
        aliases=[]
        for row in identities:
            if row['function'] in sources[path] and row['status']=='definition' and row['source_function']!=row['function']:
                proposed=str(Path(chosen[path]['source']).resolve())
                aliases.append(dict(row,original_file=row['file'],original_unit=row['unit'],file=proposed,unit=proposed))
        restoration=None
        if aliases:
            restoration=folder/'source-identity-map.json'
            restoration.write_text(json.dumps(dict(functions=aliases),indent=2)+'\n')
        try:
            captured=None
            if reuse_captured:
                from tools.aot.outputs import share,restore_retained
                captured=folder/'captured-source.bc'
                if not captured.exists() and captured.with_name(captured.name+'.zst').exists():
                    restore_retained([captured],folder/'captured-restoration',jobs=1)
                if not captured.exists():
                    frontend=folder/'source.bc'
                    if not frontend.exists():restore_retained([frontend],folder/'captured-restoration',jobs=1)
                    share(frontend,captured)
            result=proposal(tree, recipe, sources[path], folder,
                            source=None if captured else Path(chosen[path]['source']),
                            overlay=Path(projection['overlay'])if projection and not captured else None,
                            bitcode=captured,lower_only=True,codegen_options=(),
                            source_identities=restoration,native_formals=native_formals,
                            native_entry_abi=native_entry_abi,native_pointer_fields=native_pointer_fields)
            if retain_intermediates:
                from tools.aot.outputs import compress_retained
                required={Path(row['unit']) for row in result}
                unused=[p for p in folder.rglob('*.bc') if p not in required and not p.is_symlink()
                        and p.name!='captured-source.bc']
                if unused:compress_retained(unused,folder/'unused-ir-retention',jobs=jobs)
            return result
        except subprocess.CalledProcessError as error:
            # The failed compiler owns the diagnostic. Keep every selected
            # member in the provider inventory and collect all sibling TUs.
            failure=dict(source_file=path,stage='producer_error',returncode=error.returncode,
                command=list(map(str,error.cmd)),logs=str(folder))
            (folder/'producer-error.json').write_text(json.dumps(failure,indent=2)+'\n')
            return [dict(failure,function=name,unit=str(folder/'unemitted'/name)+'.bc')
                    for name in sources[path]]
    with thread_map(one, sorted(sources), jobs=jobs) as results:
        compiled = [row for group in results for row in group]
    emitted={row['function'] for row in compiled}
    for source,names in sorted(sources.items()):
        for name in names:
            if name not in emitted:
                compiled.append(dict(function=name,source_file=source,stage='source_missing',
                    reason='selected source function absent from extractor output',
                    unit=str(out/'candidate-units/absent'/name)+'.bc',
                    logs=str(out/'candidate-units'/source)))
    from runtime.link.image_source import retained_unit_rows
    shared = tree/'units/compilation.json'
    if not shared.is_file():shared=tree/'inputs/prepared/source-providers.json'
    selected = {name for names in sources.values() for name in names}
    units = {function:str(path)for function,path in retained_unit_rows(shared)if function not in selected}
    # Missing producer products are still handed to the linker, whose actual
    # result remains observable. They never silently acquire the old body.
    units.update({name: str(out/'candidate-units/absent'/name)+'.bc' for name in selected})
    units.update({r['function']: r['unit'] for r in compiled})
    path = out/'candidate-units.tsv'
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'unit'])
        writer.writerows(sorted(units.items()))
    (out/'release-selection.json').write_text(json.dumps(dict(image_release=image_release,
        requested_releases=releases, per_file=chosen, producer_results=compiled,
        source_functions=len(selected), unchanged=('image and Native; proposal headers/declarations are explicit overlays'
            if projection else'image headers, declarations, storage and Native'),
        source_projection=str(source_projection)if projection else None,baseline_unit_index=str(shared),
        unresolved_runtime_stages=projection.get('unresolved_runtime_stages',[])if projection else [],
        captured_frontend_reused=reuse_captured,native_formals=str(native_formals),native_entry_abi=native_entry_abi,
        private_calls='all proposed units replace the shared providers before component composition'), indent=2)+'\n')
    return path


def adapt_retained_units(tree, catalog, source_units, out, *, jobs,
                         native_formals=None, native_pointer_fields=None):
    """Use the existing Native ABI route on retained pre-lowering inputs.

    This experiment-side pool runs no C frontend and changes no image unit.
    All members of the selected component are processed, not just the first
    symbol named by a failed composition.
    """
    from runtime.link.image_source import retained_unit_rows
    from runtime.link.source_proposal import prepare as proposal
    from tools.common import thread_map
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    units={name:str(path)for name,path in retained_unit_rows(source_units)}
    members=sorted({name for group in catalog.list()for name in group['members']})
    def one(item):
        index,name=item
        original=Path(units[name]).with_name('source.bc')
        destination=out/str(index)
        try:
            result=proposal(tree,Path('retained-source'),[name],destination,
                bitcode=original,lower_only=True,codegen_options=(),native_entry_abi=True,
                native_formals=native_formals,native_pointer_fields=native_pointer_fields)
            return dict(function=name,source=str(original),products=result)
        except subprocess.CalledProcessError as error:
            return dict(function=name,source=str(original),products=[],
                returncode=error.returncode,logs=str(destination))
    with thread_map(one,list(enumerate(members)),jobs=jobs)as mapped:records=list(mapped)
    for row in records:
        units[row['function']]=str(out/'unemitted'/(row['function']+'.bc'))
        for product in row['products']:
            if product['function']==row['function']:units[row['function']]=product['unit']
    path=out/'units.tsv'
    with path.open('w',newline='')as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow(['function','unit']);writer.writerows(sorted(units.items()))
    (out/'selection.json').write_text(json.dumps(dict(
        input=str(source_units),records=records,C_frontends=0,image_build=False),indent=2)+'\n')
    return path


def preserve_producer_records(out, *, names=None,extra_paths=()):
    """Keep closed diagnostics before make updates this producer's products."""
    import time,gzip
    from tools.common import thread_map
    out=Path(out)
    names=names or ('baseline','candidate','compiler-baseline','compiler-candidate','candidate-units','release-probe','original-facts')
    records=[p for name in names for p in (out/name).rglob('*')if p.is_file()and not p.is_symlink()
             and(p.suffix in('.json','.log','.csv','.tsv')or p.name=='source.diff')]
    records.extend(p for p in out.glob('*.json')if p.is_file())
    records=sorted(set(records)|set(map(Path,extra_paths)))
    if not records:return None
    previous=out/'previous-runs';previous.mkdir(exist_ok=True)
    archive=previous/(str(time.time_ns())+'.zip')
    # Each member is gzip, compressed independently across host workers.
    # Include only the build outputs actually being replaced.
    def packed(path):return str(path.relative_to(out))+'.gz',gzip.compress(path.read_bytes(),compresslevel=1)
    with ZipFile(archive,'w')as saved:
        with thread_map(packed,records,jobs=os.cpu_count()or 1)as values:
            for name,data in values:saved.writestr(name,data)
    return archive


def current_producer_outputs(directory):
    """Current replaceable products, excluding already-retained generations."""
    records=[]
    for path in directory.iterdir()if directory.exists()else():
        logical=path.with_suffix('')if path.suffix in ('.gz','.zst','.xz')else path
        if logical.suffix not in ('.bc','.o','.json','.log','.csv','.tsv','.entries','.yaml','.txt'):continue
        if path.is_file()and not path.is_symlink():records.append(path)
    return records


def prepare(tree, config, *, catalog=None, out=None, releases=None, prefixes=None, reuse_baseline=False,
            estimated_additional_gib=None,retain_intermediates=False,reuse_captured=False,
            native_formals=None,native_entry_abi=False,retain_load_ir=False,native_pointer_fields=None):
    from runtime.link.image_source import compile_components
    from runtime.link.pipeline import run
    tree = Path(tree).resolve()
    catalog_path = tree/'inputs/components/selection/catalog.json.gz'
    selected = catalog if catalog is not None else Components.open(catalog_path)
    components = selected.list()
    out = Path(out) if out is not None else tree/'inputs/usecases/components'
    out.mkdir(parents=True, exist_ok=True)
    import shutil,gzip
    before=shutil.disk_usage(out)
    # A retry updates build products, but its previous command/diagnostic
    # records remain raw evidence. Compress those records before replacing.
    archive=preserve_producer_records(out)
    selected.report(out/'selection')
    (out/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    original_image = tree/'inputs/native.vmlinux'
    compiler = tree/'compiler'
    packager = compiler/'native-component'
    transforms = []
    if not releases:
        version = compiler/'version-object'
        transforms = [[version, '{input}', '{output}', '', '--unroll-count='+str(config['unroll_count'])],
                      ['opt-18', '-passes=loop-unroll', '-unroll-runtime',
                       '-unroll-allow-partial', '{input}', '-o', '{output}']]
    results, texts = {}, {}
    # Option B: the baseline closure is the unmodified image and records its
    # unchecked field paths; the transformed candidate takes that set.
    facts = out/'baseline'/'option-b-facts.json'
    jobs = int(config.get('jobs') or os.environ.get('JOBS', os.cpu_count() or 1))
    proposed = release_units(tree,prefixes,releases,out,jobs=jobs,retain_intermediates=retain_intermediates,
        reuse_captured=reuse_captured,native_formals=native_formals,native_entry_abi=native_entry_abi,
        native_pointer_fields=native_pointer_fields) if releases else None
    scopes = {'baseline': ['--source-invariants', '--source-invariant-facts='+str(facts)],
              'candidate': ['--source-invariants-from='+str(facts)]}
    if releases:
        scopes['baseline'] = ['--source-invariants']
        from tools.aot.bind_koperations import TargetBindings, prepare as bind
        from runtime.link.source_proposal import original_facts
        resolver = TargetBindings(tree/'inputs/aot.vmlinux', census=compiler/'census-unit',
                                  ids=compiler/'koperation-ids')
    original_entries = None
    baseline_units=tree/'units/compilation.json'
    if not baseline_units.is_file():baseline_units=tree/'inputs/prepared/source-providers.json'
    for phase, commands in [('baseline', []), ('candidate', transforms)]:
        folder = out/('compiler-'+phase if releases else phase)
        if phase == 'baseline' and reuse_baseline:
            entries = json.loads((out/'baseline/entries.json').read_text())
            native = json.loads((out/'baseline/native.json').read_text())
            original_entries = json.loads((folder/'entries.json').read_text())
            facts = out/'original-facts/option-b-facts.json'
            scopes['candidate'] = ['--source-invariants-from='+str(facts)]
            texts[phase] = executable_sections(entries)
            results[phase] = dict(entries=len(entries), objects=len(texts[phase]), native=native,
                code_bytes=sum(len(code) for obj in texts[phase] for code in obj.values()),
                package=str(out/phase/'files.json'), reused=True,
                producer_failures=(json.loads((folder/'producer-failures.json').read_text())
                                   if (folder/'producer-failures.json').exists() else None))
            continue
        entries, native = compile_components(selected, None, folder, codegen_options=scopes[phase],
            units=proposed if releases and phase == 'candidate' else baseline_units,
            linker=compiler/'linker', jobs=jobs,
            driver=compiler/'driver', codegen=compiler/'bpf-codegen', packager=packager,
            native_image=original_image, environment={'EBPFOS_TYPE_BTF': str(original_image)},
            transforms=[] if releases else commands,continue_failures=True,retain_intermediates=retain_intermediates,
            retain_load_ir=retain_load_ir)
        if releases:
            if phase == 'baseline':
                original_entries = entries
                facts = original_facts(entries, compiler/'bpf-codegen', out/'original-facts', jobs=jobs)
                scopes['candidate'] = ['--source-invariants-from='+str(facts)]
            bind(entries, resolver, out/phase, codegen=compiler/'bpf-codegen', jobs=jobs,
                 original_entries=original_entries if phase == 'candidate' else None,
                 source_invariants=phase == 'baseline', bind_pools=True,retain_load_ir=retain_load_ir)
            entries = json.loads((out/phase/'entries.json').read_text())
            (out/phase/'native.json').write_text(json.dumps(native, indent=2)+'\n')
        texts[phase] = executable_sections(entries)
        for index, path in enumerate(sorted({entry['object'] for entry in entries})):
            with Path(path).open('rb') as stream:compressed=stream.read(2)==b'\x1f\x8b'
            run(folder,'disassembly-'+str(index),['llvm-objdump-18','-dr','-' if compressed else path],
                input=gzip.decompress(Path(path).read_bytes()) if compressed else None)
        results[phase] = dict(entries=len(entries), objects=len(texts[phase]), native=native,
            code_bytes=sum(len(code) for obj in texts[phase] for code in obj.values()),
            package=str(out/phase/'files.json'),producer_failures=
                json.loads((folder/'producer-failures.json').read_text()))
    result = dict(catalog=str(out/'selection/catalog.json.gz'), components=[c['id'] for c in components],
        native_entry_abi=native_entry_abi,native_formals=str(native_formals),captured_frontend_reused=reuse_captured,
        implementation='per-file upstream definitions' if releases else 'same-source code-generation control',
        releases=releases,
        members=len({m for c in components for m in c['members']}),
        private_members=len({m for c in components for m in c['private_members']}),
        entry_points=len({m for c in components for m in c['entry_points']}),
        versions=results,
        executable_code_changed=(texts['baseline'] != texts['candidate']
                                 if texts['baseline'] and texts['candidate'] else None))
    after=shutil.disk_usage(out)
    result['disk']=dict(estimated_additional_gib=estimated_additional_gib,
        before=dict(total=before.total,used=before.used,free=before.free),
        after=dict(total=after.total,used=after.used,free=after.free),
        previous_records=str(archive) if archive else None)
    (out/'preparation.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result), flush=True)
    return result


def identity_candidate(tree,out,catalog,prefixes,config):
    """Run image text through the exact candidate frontend and compose path."""
    from runtime.link.image_source import compile_components
    import shutil,gzip,time
    tree=Path(tree).resolve();out.mkdir(parents=True,exist_ok=True)
    before=shutil.disk_usage(out)
    started=time.time_ns()
    previous=out/'identity-result.json'
    if previous.exists():
        saved=out/'previous-results'/str(started);saved.mkdir(parents=True,exist_ok=True)
        for path in [previous,out/'compiler-identity/producer-failures.json']:
            if path.exists():(saved/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    image=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'rev-parse','HEAD'],text=True).strip()
    jobs=int(config.get('jobs') or os.cpu_count() or 1)
    identities=out.parent/'source-identities.json'
    proposed=release_units(tree,prefixes,[image],out,jobs=jobs,
        source_identities=identities if identities.exists() else None)
    compiler=tree/'compiler'
    compile_components(catalog,None,out/'compiler-identity',units=proposed,linker=compiler/'linker',
        jobs=jobs,driver=compiler/'driver',codegen=compiler/'bpf-codegen',packager=compiler/'native-component',
        native_image=tree/'inputs/native.vmlinux',environment={'EBPFOS_TYPE_BTF':str(tree/'inputs/native.vmlinux')},
        continue_failures=True,compose_only=True)
    failures=json.loads((out/'compiler-identity/producer-failures.json').read_text())
    after=shutil.disk_usage(out)
    result=dict(image_release=image,components=len(catalog.list()),producer_failures=len(failures),
        composed=sum(p.stat().st_mtime_ns>=started for p in (out/'compiler-identity').glob('component-*/composition.json')),
        scope='Same per-file release selection, frontend flags, unit extraction and compiled-unit linker; '
              'stop after the source-type comparison and retain successful composition bitcode as zstd.',
        estimated_incremental_bytes=8*1024**3,estimate_basis='retained candidate units plus zstd composed IR; '
              'omit downstream BPF/object packaging, which is after the failing source-type comparison',
        volume_before=dict(total=before.total,used=before.used,free=before.free),
        volume_after=dict(total=after.total,used=after.used,free=after.free))
    (out/'identity-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


def read_source_identities(tree,out,prefixes):
    """Read source declarations from the kept image before restoring names."""
    from runtime.link.pipeline import run
    from tools.toolchain import HOME
    out.mkdir(parents=True,exist_ok=True)
    names=sorted({name for group in subsystem_sources(tree,prefixes).values() for name in group})
    selected=out/'source-identity-names.txt';selected.write_text('\n'.join(names)+'\n')
    report=out/'source-identities.json'
    run(out,'source-identities',[str(HOME/'llvm-bpf/bin/native-source-names'),'--read',
        str(tree/'inputs/linked-ir.preopt.bc'),str(selected),str(report)])
    data=json.loads(report.read_text())
    print(json.dumps(dict(requested=len(names),defined=sum(r['status']=='definition' for r in data['functions']),
        report=str(report))))


def diagnose_register_abi(tree, unit, functions, out, package=None):
    """Compare retained Source, ordinary LLVM promotion and the image ABI."""
    import shutil
    from runtime.link.pipeline import run
    from tools.common import thread_map
    from tools.toolchain import HOME
    out.mkdir(parents=True, exist_ok=True)
    volume_before = shutil.disk_usage(out)
    source = out/'source.bc'
    if package:
        entries=json.loads((package/'entries.json').read_text())
        original=Path(next(row['load_ir']for row in entries if row['target']==functions[0]))
    else:original = unit/'source.bc'
    if original.exists():
        shutil.copyfile(original, source)
    else:
        from tools.aot.outputs import restore_retained
        retained = source.with_name(source.name+'.zst')
        shutil.copyfile(str(original)+'.zst', retained)
        restore_retained([source],out/'restoration',jobs=os.cpu_count() or 1)
    projected = out/'source-register-abi.bc'
    promoted = out/'source-argpromotion.bc'
    inputs=[('loaded-source',source),('native-postopt',tree/'build/vmlinux.o.0.5.precodegen.bc')]
    if not package:
        run(out, 'source-register-abi', [str(HOME/'llvm-bpf/bin/native-source-names'),
            '--source-register-abi', str(source), str(projected), str(out/'projection.json')])
        run(out, 'source-argpromotion', ['opt-18', '-passes=cgscc(argpromotion),verify',
            str(projected), '-o', str(promoted)])
        inputs = [('source', source), ('registers', projected), ('promoted', promoted),
                  ('image', tree/'inputs/linked-ir.preopt.bc'),
                  ('native-postopt', tree/'build/vmlinux.o.0.5.precodegen.bc')]

    def extract(item):
        label, path = item
        selected = out/(label+'-selected.bc')
        run(out, label+'-extract', ['llvm-extract-18',
            *['--func='+name for name in functions], str(path), '-o', str(selected)])
        run(out, label+'-dis', ['llvm-dis-18', str(selected), '-o', str(out/(label+'.ll'))])
        text = (out/(label+'.ll')).read_text()
        return dict(label=label, input=str(path),
            definitions=[line for line in text.splitlines() if line.startswith('define ')],
            calls=[line.strip() for line in text.splitlines()
                   if ('call ' in line or 'invoke ' in line) and any('@'+name+'(' in line for name in functions)])
    with thread_map(extract, inputs, jobs=os.cpu_count() or 1) as values:
        rows = list(values)
    run(out, 'native-disassembly', ['llvm-objdump-18',
        '--disassemble-symbols='+','.join(functions), str(tree/'inputs/native.vmlinux')])
    result = dict(functions=functions, observations=rows, volume_before=volume_before._asdict(),
        volume_after=shutil.disk_usage(out)._asdict(), estimated_additional_bytes=32*1024**2,
        image_build=False, component_compilation=False, production_inputs_changed=False,
        scope='Retained IR and Native disassembly diagnostic; ordinary LLVM argument promotion is not a runtime qualification')
    (out/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))


def qualify_register_abi(tree, functions, out, recipe):
    """Reuse the completed whole-TU projection; emit only its focused cut."""
    import shutil
    from runtime.link.source_proposal import prepare as proposal
    from runtime.link.image import prepare as prepare_image
    before=shutil.disk_usage(out)
    entries=proposal(tree,recipe,functions,out/'qualification',
        bitcode=out/'source-argpromotion.bc',codegen_options=())
    prepare_image(entries,out/'qualification/prepared',pack_objects=True,
                  native_image=tree/'inputs/native.vmlinux')
    result=dict(entries=len(entries),package=str(out/'qualification/prepared'),
        source='retained whole-TU IR after ordinary LLVM argument promotion',
        execution='unobserved; a focused Native guest is required',
        estimated_additional_bytes=96*1024**2,
        estimate_basis='retained full extents_status TU uses49.8MB; two-root cut plus Source/provider records',
        volume_before=before._asdict(),volume_after=shutil.disk_usage(out)._asdict(),
        image_build=False,backend_build=False,c_frontend_invocations=0)
    (out/'qualification-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


def qualify_native_formals(tree, functions, out, recipe):
    """Reuse retained Source and Native IPO facts for the absent-key class."""
    import shutil
    from runtime.link.pipeline import run
    from runtime.link.source_proposal import prepare as proposal
    from runtime.link.image import prepare as prepare_image
    from tools.toolchain import HOME
    before=shutil.disk_usage(out)
    tool=str(HOME/'llvm-bpf/bin/native-source-names')
    native=out/'native-unused-formals.json'
    run(out,'native-unused-formals',[tool,'--unused-native-formals',
        str(tree/'build/vmlinux.o.0.5.precodegen.bc'),str(native)])
    mapped=out/'source-unused-formals.bc';projected=out/'source-native-abi.bc'
    run(out,'source-unused-formals',[tool,'--source-native-formals',
        str(out/'source-register-abi.bc'),str(native),str(mapped),str(out/'unused-formal-changes.json')])
    run(out,'source-native-abi',['opt-18','-passes=cgscc(argpromotion),globaldce,verify',
        str(mapped),'-o',str(projected)])
    entries=proposal(tree,recipe,functions,out/'unused-formal-qualification',
        bitcode=projected,codegen_options=())
    package=out/'unused-formal-qualification/prepared'
    prepare_image(entries,package,pack_objects=True,native_image=tree/'inputs/native.vmlinux')
    result=dict(entries=len(entries),package=str(package),
        changes=json.loads((out/'unused-formal-changes.json').read_text()),
        image_build=False,backend_build=False,c_frontend_invocations=0,
        estimated_additional_bytes=96*1024**2,volume_before=before._asdict(),
        volume_after=shutil.disk_usage(out)._asdict(),guest_execution='unobserved')
    (out/'unused-formal-qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--config', type=Path, default=ROOT/'experiments/usecases/component-composition/config.json')
    parser.add_argument('--source-prefix', action='append', help='all roots of these subsystems from the restored Source inventory')
    parser.add_argument('--component-roots', type=Path,
        help='explicit producer target/root JSON for the same discovery reader, instead of Source-file prefixes')
    parser.add_argument('--changed-component-members', type=Path,
        help='changed member JSON for the existing per-view caller-path discovery, without filtering group roots')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--catalog', type=Path, help='reuse an existing selected compiler catalog')
    parser.add_argument('--discovery-input', type=Path, help='select from retained complete compiler discovery output')
    parser.add_argument('--reuse-baseline', action='store_true', help='reuse this output directory\'s completed baseline and original facts')
    parser.add_argument('--reuse-captured-units',action='store_true',help='reuse retained frontend bitcode and release selections; no C frontend')
    parser.add_argument('--native-formals',type=Path,help='observed unused arguments of unchanged Native callees')
    parser.add_argument('--native-entry-abi',action='store_true',help='ordinary whole-TU LLVM promotion for Native entry callers')
    parser.add_argument('--native-pointer-fields',type=Path,help='actual retained Native pointer-field call operands; project definitions and callers together')
    parser.add_argument('--retain-load-ir',action='store_true',help='compress final component IR between emission and per-IR target binding')
    parser.add_argument('--retain-runtime-package',type=Path,help='retain the actual measured component inputs before preparing the next version')
    parser.add_argument('--restore-runtime-parts',type=Path,nargs='+',help='restore exact runtime bytes from ordered Git tar parts or a retained transport.csv directory')
    parser.add_argument('--runtime-package-subdir',help='existing package directory within a runtime archive')
    parser.add_argument('--pack-runtime', action='store_true',
        help='pack retained runtime objects with distinct symbolic KOperation records; no code generation')
    parser.add_argument('--recover-output-aliases',action='store_true',
        help='recover successful emissions hidden by scratch-copy SameFileError, then bind the complete candidate')
    parser.add_argument('--repackage-component',action='append',
        help='component id with an observed packaging defect; reuse its retained driver output')
    parser.add_argument('--repackage-phase',choices=('baseline','candidate'),default='candidate')
    parser.add_argument('--compress-intermediates',action='store_true',
        help='retain completed package/transform/composition scratch as zstd, keeping final load IR and inputs')
    parser.add_argument('--compress-unbound-objects',action='store_true',
        help='compress unused pre-binding objects; keep bound runtime packages and their load IR')
    parser.add_argument('--compress-identity-units',action='store_true',
        help='retain completed identity-control per-TU bitcode as zstd; runtime inputs remain in place')
    parser.add_argument('--compress-unit-copies',type=Path,
        help='completed per-TU producer directory; retain its unused bitcode copies as zstd')
    parser.add_argument('--compress-records',type=Path,nargs='+',
        help='closed experiment records and data disks; retain their bytes as zstd')
    parser.add_argument('--restore-records',type=Path,nargs='+',
        help='restore missing logical records from retained gzip, xz or zstd bytes')
    parser.add_argument('--record-suffix',action='append',help='selected closed record formats to retain, such as .log; default all record formats')
    parser.add_argument('--retention-codec',choices=('zstd','xz','gzip'),default='zstd',help='codec for explicit closed-input retention')
    parser.add_argument('--retention-level',type=int,help='explicit retention compression level')
    parser.add_argument('--retention-min-bytes',type=int,default=0,help='minimum size of each explicitly selected closed intermediate')
    parser.add_argument('--retention-skip-open',action='store_true',help='leave open descriptors and mapped files in their current representation')
    parser.add_argument('--retention-keep-object-names',action='store_true',help='retain gzip ELF bytes under the existing object names')
    parser.add_argument('--retention-exclude-tree',type=Path,nargs='+',default=[],help='input subtrees still owned by running or upcoming producer steps')
    parser.add_argument('--retention-include-previous',action='store_true',help='include closed previous-runs records even under an excluded producer subtree')
    parser.add_argument('--compress-closed-tree',type=Path,
        help='retain every regular file of an unused completed launch payload as zstd')
    parser.add_argument('--restore-referenced-ir',action='store_true',help='restore every referenced load IR from retained zstd data')
    parser.add_argument('--estimated-additional-gib',type=float,help='record the estimate made from retained preparation sizes')
    parser.add_argument('--retain-intermediates',action='store_true',help='compress unused IR after each completed TU/component; keep every final load input')
    parser.add_argument('--recompress-root',type=Path,help='recompress completed retained zstd data at level19 in place, preserving decoded bytes')
    parser.add_argument('--retain-source-objects',type=Path,help='gzip completed unbound ELF objects in place; existing ELF readers already accept gzip')
    parser.add_argument('--identity-candidate',action='store_true',help='image release through candidate selection/frontend/composition, zstd outputs')
    parser.add_argument('--read-source-identities',action='store_true',help='read original source declarations with the kept native-source-names tool')
    parser.add_argument('--reader', type=Path, help='explicit existing discovery reader')
    parser.add_argument('--build-reader', action='store_true', help='update only link-units in its one existing build')
    parser.add_argument('--build-extractor',action='store_true',help='repair only the requested host units extractor')
    parser.add_argument('--build-packager',action='store_true',help='repair only the host component BTF declaration adapter')
    parser.add_argument('--build-source-reader',action='store_true',help='update only the host source/register adapter')
    parser.add_argument('--build-storage-adapter',action='store_true',help='repair the Source producer storage-import adapter only')
    parser.add_argument('--qualify-storage-adapter',action='store_true',help='compare a retained Source storage stage, without C compilation')
    parser.add_argument('--build-linker-diagnostics',action='store_true',help='update the host linker with source-type diagnostics; comparisons unchanged')
    parser.add_argument('--diagnose-component',help='compose a representative component using retained units')
    parser.add_argument('--source-units',type=Path)
    parser.add_argument('--native-unit-inputs',action='store_true',help='diagnose a whole component using retained pre-lowering IR through the existing Native ABI producer; no C frontend')
    parser.add_argument('--diagnose-register-abi',action='store_true',help='compare retained TU argument promotion with the image, without changing production')
    parser.add_argument('--abi-function',action='append',help='function and caller names for retained ABI diagnosis')
    parser.add_argument('--abi-package',type=Path,help='compare actual retained loaded IR against Native post-LTO, without applying another transformation')
    parser.add_argument('--qualify-register-abi',action='store_true',help='emit the diagnosed component through the existing producer for a focused Native guest')
    parser.add_argument('--qualify-native-formals',action='store_true',help='reuse retained Source/Native IR and qualify the unused-argument relocation repair')
    parser.add_argument('--abi-recipe',type=Path,help='existing image TU command recipe for the qualification')
    parser.add_argument('--extractor-products',choices=('capture','qualify'),help='retain/compare actual passing unit products')
    parser.add_argument('--extractor-evidence',type=Path)
    parser.add_argument('--discover-only', action='store_true', help='retain subsystem catalog without preparing component versions')
    parser.add_argument('--releases', nargs='+', help='ordered upstream pool; image declarations and data remain in place')
    parser.add_argument('--wait-for', type=Path, help='restored-set marker; reuse the shared marker waiter')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.diagnose_register_abi or args.qualify_register_abi or args.qualify_native_formals:
        if args.dry_run:
            print(json.dumps(dict(source=str(args.abi_package or args.source_units),
                functions=args.abi_function, image=str(args.tree/('build/vmlinux.o.0.5.precodegen.bc'if args.abi_package else'inputs/linked-ir.preopt.bc')),
                image_build=False, component_compilation=args.qualify_register_abi or args.qualify_native_formals,
                estimated_additional_bytes=(96 if args.qualify_register_abi or args.qualify_native_formals else 32)*1024**2)))
        else:
            if args.qualify_native_formals:
                qualify_native_formals(args.tree,args.abi_function,args.out,args.abi_recipe)
            elif args.qualify_register_abi:
                qualify_register_abi(args.tree,args.abi_function,args.out,args.abi_recipe)
            else:
                diagnose_register_abi(args.tree,args.source_units,args.abi_function,args.out,args.abi_package)
        return
    if args.restore_runtime_parts:
        restore_runtime_parts(args.restore_runtime_parts,args.out,dry_run=args.dry_run,
                              package_subdir=args.runtime_package_subdir)
        return
    if args.retain_runtime_package:
        retain_runtime_package(args.retain_runtime_package,args.out,dry_run=args.dry_run)
        return
    if args.pack_runtime:
        if args.dry_run:
            entries = json.loads((args.out/args.repackage_phase/'entries.json').read_text())
            print(json.dumps(dict(objects=len({e['object'] for e in entries}),
                phase=args.repackage_phase, compiler_invocations=0, image_build=False,
                workers=os.cpu_count() or 1)))
        else:
            pack_runtime(args.tree, args.out, args.repackage_phase)
        return
    if args.retain_source_objects:
        from tools.aot.outputs import compress_retained,opened_file_ids
        paths=[];opened=set()
        # A paused producer can still own a partially written object. Retain
        # completed files only; do not replace any process's open inode.
        opened=opened_file_ids()
        for path in args.retain_source_objects.rglob('*.o'):
            if not path.is_file():continue
            status=path.stat()
            if (status.st_dev,status.st_ino)in opened:continue
            with path.open('rb') as stream:magic=stream.read(4)
            if magic==b'\x7fELF':paths.append(path)
        if args.dry_run:print(json.dumps(dict(files=len(paths),bytes=sum(p.stat().st_size for p in paths),
            codec='gzip',level=1,keep_name=True,build=False)))
        else:print(json.dumps(compress_retained(paths,args.out,jobs=os.cpu_count()or 1,
            codec='gzip',level=1,keep_name=True)))
        return
    if args.recompress_root:
        from tools.aot.outputs import compress_retained
        paths=sorted(args.recompress_root.rglob('*.zst'))
        if args.dry_run:print(json.dumps(dict(files=len(paths),bytes=sum(p.stat().st_size for p in paths),
            root=str(args.recompress_root),level=19,workers=os.cpu_count()or 1,build=False)))
        else:print(json.dumps(compress_retained(paths,args.out,jobs=os.cpu_count()or 1,level=19,recompress=True)))
        return
    if args.restore_records:
        from tools.aot.outputs import restore_retained
        suffixes=tuple(args.record_suffix or ('.bc',))
        paths=set()
        for root in args.restore_records:
            for suffix in ('.gz','.xz','.zst'):
                for retained in root.rglob('*'+suffix):
                    path=Path(str(retained)[:-len(suffix)])
                    if path.name.endswith(suffixes) and not path.exists():paths.add(path)
        if args.dry_run:print(json.dumps(dict(files=len(paths),roots=list(map(str,args.restore_records)),compile=False)))
        else:print(json.dumps(restore_retained(sorted(paths),args.out,jobs=os.cpu_count()or 1)))
        return
    if args.compress_identity_units or args.compress_unit_copies or args.compress_records or args.compress_closed_tree:
        from tools.aot.outputs import compress_retained,opened_file_ids,closed_record_paths
        roots=args.compress_records or [args.compress_closed_tree or args.compress_unit_copies or args.tree/'raw/final-real-components/ext4/identity/candidate-units']
        suffixes=tuple(args.record_suffix or ('.img','.json','.yaml','.txt','.csv','.log','.d'))if args.compress_records else('.bc',)
        paths=closed_record_paths(roots,suffixes=None if args.compress_closed_tree else suffixes,
            minimum_bytes=args.retention_min_bytes,exclude_trees=args.retention_exclude_tree,
            include_previous=args.retention_include_previous)
        level=args.retention_level if args.retention_level is not None else 3
        opened=opened_file_ids()if args.retention_skip_open else set()
        skipped=[path for path in paths if (path.stat().st_dev,path.stat().st_ino)in opened]
        skip_set=set(skipped);ready=[path for path in paths if path not in skip_set]
        if args.dry_run:print(json.dumps(dict(files=len(ready),bytes=sum(path.stat().st_size for path in ready),
            scope=[str(root)for root in roots],codec=args.retention_codec,level=level,minimum_bytes=args.retention_min_bytes,workers=os.cpu_count() or 1,
            skipped_open=list(map(str,skipped)),keep_object_names=args.retention_keep_object_names)))
        else:print(json.dumps(compress_retained(paths,args.out,jobs=os.cpu_count() or 1,
            codec=args.retention_codec,level=level,skip_open=args.retention_skip_open,
            keep_suffixes=('.o',)if args.retention_keep_object_names else())))
        return
    if args.repackage_component:
        if args.dry_run:
            print(json.dumps(dict(components=args.repackage_component,phase=args.repackage_phase,
                source='retained driver IR',image_build=False,c_compilation=False,driver_reused=True)))
        else:repackage_retained(args.tree,args.out,args.repackage_phase,args.repackage_component,json.loads(args.config.read_text()),args.estimated_additional_gib)
        return
    if args.recover_output_aliases:
        if args.dry_run:
            print(json.dumps(dict(action='recover retained successful codegen and rebind candidate',
                image_build=False,c_compilation=False,estimated_additional_gib=args.estimated_additional_gib)))
        else:
            import shutil,time
            from runtime.link.image_source import recover_output_aliases
            from tools.aot.bind_koperations import TargetBindings,prepare as bind
            jobs=int(json.loads(args.config.read_text()).get('jobs') or os.cpu_count() or 1)
            before=shutil.disk_usage(args.out)
            source=args.out/'compiler-candidate';destination=args.out/'candidate'
            entries,native,failures=recover_output_aliases(source,jobs=jobs)
            compiler=args.tree/'compiler'
            resolver=TargetBindings(args.tree/'inputs/aot.vmlinux',census=compiler/'census-unit',ids=compiler/'koperation-ids')
            bind(entries,resolver,destination,codegen=compiler/'bpf-codegen',jobs=jobs,
                original_entries=json.loads((args.out/'compiler-baseline/entries.json').read_text()),bind_pools=True)
            (destination/'native.json').write_text(json.dumps(native,indent=2)+'\n')
            path=args.out/'preparation.json'
            old=path.read_text();(args.out/('preparation-before-recovery-'+str(time.time_ns())+'.json')).write_text(old)
            result=json.loads(old);bound=json.loads((destination/'entries.json').read_text());texts=executable_sections(bound)
            result['versions']['candidate']=dict(entries=len(bound),objects=len(texts),native=native,
                code_bytes=sum(len(code) for obj in texts for code in obj.values()),
                package=str(destination/'files.json'),producer_failures=failures)
            after=shutil.disk_usage(args.out)
            result['output_copy_recovery']=dict(before=before._asdict(),after=after._asdict(),
                estimated_additional_gib=args.estimated_additional_gib,c_compilation=False)
            path.write_text(json.dumps(result,indent=2)+'\n')
            print(json.dumps(dict(candidate_entries=len(bound),producer_failures=len(failures))))
        return
    if args.diagnose_component:
        if args.dry_run:
            print(json.dumps(dict(component=args.diagnose_component,units=str(args.source_units),
                compile='retained Native ABI preparation and composition'if args.native_unit_inputs else'composition only',
                C_frontends=0,image_build=False)))
        else:
            from runtime.link.image_source import compile_components
            opened=Components.open(args.catalog)
            selected=Components(dict(opened.catalog,components=[r for r in opened.list() if r['id']==args.diagnose_component]))
            compiler=args.tree/'compiler'
            units=(adapt_retained_units(args.tree,selected,args.source_units,args.out/'native-unit-inputs',
                jobs=4,native_formals=args.native_formals,native_pointer_fields=args.native_pointer_fields)
                if args.native_unit_inputs else args.source_units)
            compile_components(selected,None,args.out,units=units,linker=compiler/'linker',
                driver=compiler/'driver',codegen=compiler/'bpf-codegen',packager=compiler/'native-component',
                native_image=args.tree/'inputs/native.vmlinux',
                environment={'EBPFOS_TYPE_BTF':str(args.tree/'inputs/native.vmlinux')},
                jobs=2,continue_failures=True,compose_only=True)
        return
    if args.restore_referenced_ir:
        from tools.aot.outputs import restore_retained
        paths=set()
        for name in ('ext4','loop'):
            root=args.tree/'raw/final-real-components'/name
            for record in root.rglob('entries.json'):
                for entry in json.loads(record.read_text()):
                    value=entry.get('load_ir') or entry.get('ir')
                    if value:
                        path=Path(value)
                        if not path.exists() and path.with_name(path.name+'.zst').exists():paths.add(path)
        if args.dry_run:print(json.dumps(dict(referenced_files=len(paths),action='restore exact retained IR',compile=False)))
        else:print(json.dumps(restore_retained(sorted(paths),args.out,jobs=os.cpu_count() or 1)))
        return
    if args.read_source_identities:
        if args.dry_run:print(json.dumps(dict(source='retained linked-ir.preopt.bc',out=str(args.out),compile=False)))
        else:read_source_identities(args.tree,args.out,args.source_prefix)
        return
    if args.identity_candidate:
        if args.dry_run:
            print(json.dumps(dict(identity_release='current kernel HEAD for every file',catalog=str(args.catalog),
                source_prefix=args.source_prefix,estimated_incremental_bytes=8*1024**3,
                baseline='retained 2075',stop='after compiled-unit composition',image_build=False)))
        else:
            identity_candidate(args.tree,args.out,Components.open(args.catalog),args.source_prefix,
                json.loads(args.config.read_text()))
        return
    if args.compress_intermediates or args.compress_unbound_objects:
        from tools.aot.outputs import compress_retained
        roots=[args.tree/'raw/final-real-components'/name for name in ('ext4','loop')]
        paths=[]
        for root in roots:
            required=set()
            for record in root.rglob('entries.json'):
                for entry in json.loads(record.read_text()):
                    required.update(Path(entry[key]) for key in ('load_ir','ir') if entry.get(key))
            for name in ('compiler-baseline','compiler-candidate','baseline','candidate'):
                for parent in ([root/name/'source',root/name] if args.compress_unbound_objects else [root/name/'source']):
                    for folder in parent.glob('component-*'):
                        paths.extend(p for p in folder.iterdir() if p.is_file() and not p.is_symlink() and p not in required and
                            (p.name=='component-0.o' if args.compress_unbound_objects else
                             (p.name.endswith(('.package.bc','.load.bc')) or p.name=='lowered.bc' or
                              (p.name.startswith('transformed-') and p.suffix=='.bc'))))
        if args.dry_run:
            print(json.dumps(dict(files=len(paths),bytes=sum(p.stat().st_size for p in paths),
                retained='final load IR, per-unit inputs, objects, packages, facts and every log',
                codec='system libzstd, level 3',workers=os.cpu_count() or 1)))
        else:
            print(json.dumps(compress_retained(paths,args.out,jobs=os.cpu_count() or 1)))
        return
    if args.dry_run:
        print(json.dumps(dict(tree=str(args.tree), source_prefix=args.source_prefix,
            component_roots=str(args.component_roots) if args.component_roots is not None else None,
            changed_component_members=str(args.changed_component_members) if args.changed_component_members is not None else None,
            out=str(args.out), compiler='existing component producer only',
            releases=args.releases, implementation='upstream' if args.releases else 'code-generation control',
            catalog=str(args.catalog) if args.catalog else None,
            discovery_input=str(args.discovery_input) if args.discovery_input else None,
            reuse_baseline=args.reuse_baseline,
            reuse_captured_units=args.reuse_captured_units,native_formals=str(args.native_formals),
            native_entry_abi=args.native_entry_abi,retain_load_ir=args.retain_load_ir,
            native_pointer_fields=str(args.native_pointer_fields),
            estimated_additional_gib=args.estimated_additional_gib,
            reader=str(args.reader) if args.reader else None, build_reader=args.build_reader,
            build_extractor=args.build_extractor,extractor_products=args.extractor_products,
            build_storage_adapter=args.build_storage_adapter,
            retain_intermediates=args.retain_intermediates,
            build_linker_diagnostics=args.build_linker_diagnostics,
            discover_only=args.discover_only,
            image_build=False, selection='all subsystem roots, not the largest holder')))
        return
    if args.build_reader:
        print(build_discovery_reader())
        return
    if args.qualify_storage_adapter:
        qualify_storage_adapter(args.tree,args.source_units,args.out)
        return
    if args.build_storage_adapter:
        from tools.aot.outputs import point,share
        from tools.toolchain import HOME,_build
        work=HOME/'llvm-bpf'
        for path in (Path('tools/componentizer/native_set/native_symbol_relocations.h'),
                     Path('tools/componentizer/native_set/kernel_global_storage_pass.cpp')):
            point(work/'source'/path,ROOT/path)
        binary=_build('kernel-globals.so',work,jobs=os.cpu_count() or 1)
        share(binary,args.tree/'compiler/kernel-globals.so')
        print(binary)
        return
    if args.build_source_reader:
        from tools.aot.outputs import point
        from tools.toolchain import HOME,_build
        work=HOME/'llvm-bpf'
        for path in (Path('tools/componentizer/native_set/native_source_names.cpp'),
                     Path('tools/componentizer/native_set/source_declaration_debug.h'),
                     Path('tools/componentizer/component_link/promoted_pointer_debug.h')):
            point(work/'source'/path,ROOT/path)
        print(_build('native-source-names',work,jobs=os.cpu_count() or 1))
        return
    if args.build_packager:
        from tools.aot.outputs import point,share
        from tools.toolchain import HOME,_build
        work=HOME/'llvm-bpf'
        for path in (Path('tools/componentizer/component_link/native_component.cpp'),
                     Path('tools/componentizer/component_link/returning_warnings.h'),
                     Path('tools/componentizer/native_import_names.h')):
            point(work/'source'/path,ROOT/path)
        binary=_build('native-component',work,jobs=os.cpu_count() or 1)
        share(binary,args.tree/'compiler/native-component')
        print(binary)
        return
    if args.build_linker_diagnostics:
        from tools.aot.outputs import point,share
        from tools.toolchain import HOME,_build
        work=HOME/'llvm-bpf'
        for path in (Path('tools/componentizer/component_link/link.cpp'),
                     Path('tools/componentizer/component_link/unit_types.h'),
                     Path('tools/componentizer/component_link/import_abi.h')):
            point(work/'source'/path,ROOT/path)
        binary=_build('linker',work,jobs=os.cpu_count() or 1)
        share(binary,args.tree/'compiler/linker')
        print(binary)
        return
    if args.extractor_products:
        extractor_products(args.tree,args.out,args.extractor_evidence,args.extractor_products)
        return
    if args.build_extractor:
        from tools.aot.outputs import point
        from tools.toolchain import HOME,_build
        work=HOME/'llvm-bpf'
        for path in (Path('tools/componentizer/native_set/source_declaration_debug.h'),
                     Path('tools/componentizer/whole_kernel/batch_units.cpp')):
            point(work/'source'/path,ROOT/path)
        binary=_build('test-whole_kernel-batch_units',work,jobs=os.cpu_count() or 1)
        point(args.tree/'compiler/units',binary)
        print(binary)
        return
    if args.wait_for:
        from tools.aot.tree import wait_and_build
        code = wait_and_build(args.tree, '04-isolation', args.wait_for, args.out/'restore-wait',
                              wait_only=True, kernel_revision='c6426300d8')
        if code:
            return code
    if args.changed_component_members is not None:
        from tools.aot.tree import modules
        listed = modules(args.tree)
        folder = args.out/'discovery'
        folder.mkdir(parents=True, exist_ok=True)
        changed = list(json.loads(args.changed_component_members.read_text()))
        reader_inputs = ['--inline-inputs', str(args.tree/'inputs/link.json')]
        if args.component_roots is not None:
            reader_inputs += ['--component-roots', str(args.component_roots.resolve())]
        catalog = Components.discover(listed[0], args.tree/'inputs/native.vmlinux',
            work=folder, source_modules=listed[1:], reader=args.reader or args.tree/'compiler/link-units',
            remarks=reader_inputs,
            after_initmem=True, changed_members=changed, task_view=True)
        catalog.write(folder/'catalog.json')
        (folder/'selection.json').write_text(json.dumps(dict(
            changed_component_members=str(args.changed_component_members),
            changed_members=changed, components=len(catalog.list()),
            component_roots=str(args.component_roots) if args.component_roots is not None else None,
            selection='Existing per-view needed caller paths; optional root selector limits output groups after closure',
            image_build=False, C_frontends=0))+'\n')
    else:
        catalog = (Components.open(args.catalog) if args.catalog else
               subsystem_catalog(args.tree, args.source_prefix, args.out/'discovery', args.discovery_input,
                                 reader=args.reader, component_roots=args.component_roots)
               if args.source_prefix or args.component_roots is not None else None)
    if args.discover_only:
        print(json.dumps(dict(components=len(catalog.list()), out=str(args.out/'discovery/catalog.json'))))
        return
    prepare(args.tree, json.loads(args.config.read_text()), catalog=catalog, out=args.out,
            releases=args.releases, prefixes=args.source_prefix, reuse_baseline=args.reuse_baseline,
            estimated_additional_gib=args.estimated_additional_gib,retain_intermediates=args.retain_intermediates,
            reuse_captured=args.reuse_captured_units,native_formals=args.native_formals,
            native_entry_abi=args.native_entry_abi,retain_load_ir=args.retain_load_ir,
            native_pointer_fields=args.native_pointer_fields)


if __name__ == '__main__':
    raise SystemExit(main())
