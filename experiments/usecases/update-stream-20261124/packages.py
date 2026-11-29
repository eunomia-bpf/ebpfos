"""Package the 14 update-stream candidates for live publication (USECASE, 2026-11-25).

Item 21: apply and roll back, at run time, each of the update stream's
`new_runtime_candidate` commits on the Native image with the three services
running. VERIFY's stages already hold each stage's bound entries
(`stage-NN/component-version/entries.json`); this tool turns those entries into
the package folder shape the switch runner's `--switch-package` takes
(`files.json` + the tables it names), through the same
`runtime.link.image.prepare` every other arm uses.

A stage with no bound entry is not an error here: it is a recorded outcome
(stage-01's 45 components all failed at link with
`component unit source type mismatch: _raw_spin_lock`, so it has an empty
`entries.json` - the candidate exists in source but has nothing to load).

usage: packages.py --tree T --out DIR [--stage 12 ...]
"""
import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

STREAM = 'raw/update-stream-c642-20261124'


def compare_stream_packages(manifest, baseline_steps, out, *, dry_run=False):
    """Report composed-entry counts beside the saved guest input counts."""
    current = json.loads(manifest.read_text())
    by_stage = {row['stage']: row for row in current['records']}
    rows = []
    for old in csv.DictReader(baseline_steps.open()):
        record = by_stage.get(old['stage'])
        plan = Path(record['package'])/'image.tsv' if record and record.get('package') else None
        fields = [line.split('\t') for line in plan.read_text().splitlines() if line] if plan and plan.is_file() else []
        tables = sum(len(row) > 6 and row[6] == 'table' for row in fields)
        available = record is not None and (not record.get('entries') or bool(plan and plan.is_file()))
        before = int(old['requested_entries'])
        rows.append(dict(stage=old['stage'], commit=old['commit'], baseline_entries=before,
            baseline_text_entries=int(old['produced_text_entries']),
            baseline_table_only_entries=int(old['table_only_entries']),
            current_record_present=record is not None, current_package_available=available,
            current_entries=len(fields), current_text_entries=len(fields)-tables,
            current_table_only_entries=tables, entry_delta=len(fields)-before,
            at_least_baseline=available and len(fields) >= before))
    result = dict(baseline_steps=str(baseline_steps), manifest=str(manifest),
        complete_production=current.get('complete_production', False), records=rows,
        all_records_at_least_baseline=all(row['at_least_baseline'] for row in rows),
        scope='Host composition counts only; no loading, publication, execution or safety verdict.',
        dry_run=dry_run)
    if not dry_run:
        out.mkdir(parents=True, exist_ok=True)
        with (out/'entry-comparison.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
        (out/'entry-comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def prepare_stream_layouts(tree,out,config,stages,*,jobs=2,dry_run=False):
    """Prepare the same record family in each retained Source TU/version."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.link.layout_update import prepare
    definition=json.loads(Path(config).read_text())
    template=json.loads(Path(definition['template']).read_text())['versions'][0]
    stages=stages or definition['stages'];records=[]
    for number in stages:
        for logical in definition['inputs']:
            proposal=tree/STREAM/f'stage-{number:02}'/'producer/candidate-units'/logical
            folder=out/f'stage-{number:02}'/'layouts'/logical
            version=dict(template,component=dict(id=f'stage-{number:02}:'+logical),
                original_ir=str(tree/'build'/Path(logical).with_suffix('.bc')),
                new_ir=str(proposal/'source.bc'))
            records.append(dict(stage=number,source=logical,proposal=str(proposal),
                work=str(folder),version=version,layout_report=str(folder/'layout-update.json')))
    if dry_run:return dict(records=records,dry_run=True,Source_frontends=0,image_build=False)
    out.mkdir(parents=True,exist_ok=True)
    def one(record):
        folder=Path(record['work']);folder.mkdir(parents=True,exist_ok=True)
        try:
            result=prepare([record['version']],work=folder,
                tools=Path(definition['tools']))
            return dict(record,status=result['status'],strategy=result.get('strategy'))
        except Exception as error:
            import traceback
            (folder/'preparation-error.txt').write_text(traceback.format_exc())
            return dict(record,status='compiler_preparation_failure',error=str(error))
    with ThreadPoolExecutor(max_workers=jobs)as pool:records=list(pool.map(one,records))
    for number in stages:
        manifest=out/f'stage-{number:02}'/'prepared-source.json'
        manifest.write_text(json.dumps(dict(proposals=[
            {key:row[key]for key in ['proposal','layout_report']}
            for row in records if row['stage']==number]),indent=2)+'\n')
    result=dict(records=records,Source_frontends=0,image_build=False,
        scope='Retained Source preparation only;all compiler failures remain,no publication or application claim')
    (out/'layout-preparations.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def refresh_stream_inputs(tree,out,stages,functions,*,jobs=2,dry_run=False,source_identities=None,input_port=None,
                          include_changed_providers=False,prepared_ir=None):
    """Refresh selected retained Source products in their original make trees."""
    import lzma
    from concurrent.futures import ThreadPoolExecutor
    from tools.aot.outputs import restore_retained
    identities=json.loads(Path(source_identities).read_text())['functions']if source_identities else []
    stream_rows={row['commit']:row for row in csv.DictReader((ROOT/'experiments/usecases/update-stream-20261124/stream.csv').open())}
    # Macro-generated definitions can be absent from the original Native
    # function inventory and the patch's named C functions. A source-qualified
    # request selects its existing retained TU without guessing a provider.
    qualified={}
    for value in functions:
        if ':'in value:
            logical,name=value.rsplit(':',1)
            qualified.setdefault(logical,set()).add(name)
    functions={value for value in functions if ':'not in value}
    grouped={};indexes=set();ports={}
    if input_port:
        from importlib import import_module
        adapter=import_module('experiments.usecases.component-composition.update_stream')
        requested=json.loads(Path(input_port).read_text())['files']
        def port(number):
            folder=tree/STREAM/f'stage-{number:02}'
            result=adapter.adapt_source_projection(tree,folder/'projection.json',Path(input_port),
                tree/STREAM,dry_run=dry_run,write_summary=False)
            return str(folder),result
        with ThreadPoolExecutor(max_workers=jobs)as pool:ports=dict(pool.map(port,stages))
    def port_fields(proposal,folder):
        if not input_port:return {}
        logical=str(proposal.relative_to(folder/'producer/candidate-units'))
        if logical not in requested:
            recipe=Path(logical).parent/('.'+Path(logical).with_suffix('.o').name+'.cmd')
            header_names={spelling for name in requested if name.endswith('.h')
                for spelling in (str(tree/'kernel'/name),str((tree/'kernel'/name).resolve()))}
            dependencies=(tree/'build'/recipe).read_text().replace('\\\n',' ').split()
            if not header_names.intersection(dependencies):return None
        projected=json.loads((folder/'projection.json').read_text())
        source=str(folder/'input-port/new'/requested[logical])if logical in requested else projected['source_inputs'][logical]
        return dict(replacement_source=source,source_overlay=projected['overlay'])
    for number in stages:
        folder=tree/STREAM/f'stage-{number:02}'
        record=json.loads((folder/'production-result.json').read_text())
        index=Path(record['source_units'])
        indexes.add(index)
        data=index.read_text()if index.exists()else lzma.decompress(Path(str(index)+'.xz').read_bytes()).decode()
        rows=list(csv.DictReader(data.splitlines(),delimiter='\t'))
        additions={}
        if include_changed_providers:
            projection=json.loads((folder/'projection.json').read_text())
            for commit in set(projection.get('applied_runtime_stages',[]))|{projection['commit']}:
                for spelling in stream_rows[commit].get('functions','').split(';'):
                    if ':'not in spelling:continue
                    logical,name=spelling.rsplit(':',1)
                    additions.setdefault(logical,set()).add(name)
        selected={str(Path(row['unit']).parent.parent.parent)for row in rows
                  if (not functions and not qualified)or row['function']in functions}
        for row in rows:
            path=Path(row['unit'])
            if not path.is_relative_to(folder/'producer'):continue
            unit=path.parent;proposal=unit.parent.parent
            if not proposal.is_relative_to(folder/'producer/candidate-units'):continue
            logical=str(proposal.relative_to(folder/'producer/candidate-units'))
            if str(proposal)not in selected and not(include_changed_providers and
                functions.intersection(additions.get(logical,set()))):continue
            if not (proposal/'proposal.mk').exists():continue
            extra=[]
            if include_changed_providers:
                logical=str(proposal.relative_to(folder/'producer/candidate-units'))
                description=json.loads((proposal/'proposal.json').read_text());known=set(description['functions'])
                alias_file=proposal/'source-identity-map.json'
                if alias_file.exists():known.update(row['source_function']for row in json.loads(alias_file.read_text())['functions'])
                extra=sorted(additions.get(logical,set())-known)
                if functions:extra=sorted(set(extra)&functions)
                if not extra:continue
            replacement=port_fields(proposal,folder)
            if replacement is None:continue
            item=grouped.setdefault(str(proposal),dict(proposal=str(proposal),units=[],functions=[]))
            item.update(replacement)
            if extra:item['additional_functions']=extra
            if extra and functions and not functions.intersection(known):
                item['lower_functions']=extra;item['functions']=extra
            else:item['units'].append(str(unit));item['functions'].append(row['function'])
        for logical,names in qualified.items():
            proposal=folder/'producer/candidate-units'/logical
            definition=proposal/'proposal.json'
            if not definition.exists():continue
            description=json.loads(definition.read_text());known=set(description['functions'])
            additional=names-known
            existing=[row for row in rows if row['function']in names and
                      Path(row['unit']).is_relative_to(proposal)]
            item=grouped.setdefault(str(proposal),dict(proposal=str(proposal),units=[],functions=[]))
            item['units']=sorted(set(item['units'])|{str(Path(row['unit']).parent)for row in existing})
            item['functions']=sorted(set(item['functions'])|names)
            item['lower_functions']=sorted(set(item.get('lower_functions',item['functions']))|names)
            if additional:
                item['additional_functions']=sorted(set(item.get('additional_functions',[]))|additional)
        if input_port:
            # A failed frontend has a retained proposal but no extracted unit
            # path in the inventory. Refresh its requested source too; successful
            # roots must not determine which failed providers can be repaired.
            for definition in (folder/'producer/candidate-units').rglob('proposal.json'):
                proposal=definition.parent
                if str(proposal)in grouped:continue
                description=json.loads(definition.read_text())
                if functions and not functions.intersection(description['functions']):continue
                replacement=port_fields(proposal,folder)
                if replacement is None:continue
                grouped[str(proposal)]=dict(proposal=str(proposal),units=[],
                    functions=description['functions'],**replacement)
    if prepared_ir:
        replacements=json.loads(Path(prepared_ir).read_text())['proposals']
        for replacement in replacements:
            if not replacement.get('layout_report'):continue
            layout=json.loads(Path(replacement['layout_report']).read_text())
            version=layout['versions'][replacement.get('version',0)]
            replacement['ir']=version['ir']
            replacement['generated_functions']=sorted(set(replacement.get('generated_functions',[]))|
                {record[key]for record in version.get('object_fields',[])
                 for key in ['initializer','lookup','forget']if record.get(key)})
        selected={str(Path(row['proposal']).resolve()):row for row in replacements}
        grouped={key:dict(item,prepared_ir=selected[key]['ir'],
            generated_functions=selected[key].get('generated_functions',[]))
            for key,item in grouped.items()if key in selected}
    records=list(grouped.values())
    if dry_run:return dict(records=records,ports=ports,Source_frontends_requested=bool(input_port),
        image_compilation=dict(CC=0,LD=0,AR=0),dry_run=True)
    out.mkdir(parents=True,exist_ok=True)
    # Several translation units name the same projected input. Restore that
    # shared input once before dispatching independent make trees: restoration
    # replaces its compressed representation, so two readers cannot consume it.
    flat=set()
    for item in records:
        overlay=Path(item['proposal'])/'effective-source-overlay.json'
        if not overlay.exists():continue
        for row in json.loads(overlay.read_text())['roots']:
            if not row.get('external-contents'):continue
            path=Path(row['external-contents']).resolve()
            if not path.exists()and any(Path(str(path)+suffix).exists()for suffix in ['.xz','.zst']):
                flat.add(path)
    if flat:restore_retained(sorted(flat),out/'flat-input-restoration',jobs=jobs)
    def one(item):
        proposal=Path(item['proposal']);paths=set()
        for directory in [proposal,*map(Path,item['units'])]:
            for packed in directory.iterdir():
                if packed.name.endswith(('.bc.zst','.bc.xz','.bc.gz')):
                    decoded=Path(str(packed).rsplit('.',1)[0])
                    if not decoded.exists():paths.add(decoded)
        for unit in map(Path,item['units']):
            source=(unit/'source.bc').resolve()
            if not source.exists()and any(Path(str(source)+suffix).exists()for suffix in ['.xz','.zst','.gz']):paths.add(source)
        if paths:restore_retained(sorted(paths),proposal/'named-fault-restoration',jobs=jobs)
        description=json.loads((proposal/'proposal.json').read_text())
        if item.get('prepared_ir'):
            from runtime.link.source_proposal import prepare
            from importlib import import_module
            producer=import_module('experiments.usecases.component-composition.prepare')
            previous=producer.preserve_producer_records(proposal,names=('compiled','extracted'),
                extra_paths=[*producer.current_producer_outputs(proposal),
                    *[p for p in (proposal/'compiled').rglob('*.bc')if p.is_file()and not p.is_symlink()]])
            # This input already has its Native ABI projection and layout
            # lowering. Feed it to the same TU make tree without projecting
            # it twice or invoking another C frontend.
            units=prepare(tree,Path(description['recipe']),
                sorted(set(description['functions'])|set(item['generated_functions'])),proposal,
                bitcode=Path(item['prepared_ir']),lower_only=True,
                direct_call_closure=description.get('direct_call_closure',False),
                codegen_options=())
            return dict(item,returncode=0,units=units,previous_records=str(previous),Source_frontends=0)
        source=item.get('replacement_source',description['source'])
        aliases=[dict(row,file=source,unit=source,
                      original_file=row['file'],original_unit=row['unit'])
                 for row in identities if row['status']=='definition' and
                 row['function']in description['functions'] and row['source_function']!=row['function']]
        existing_aliases=proposal/'source-identity-map.json'
        if not aliases and existing_aliases.exists():aliases=json.loads(existing_aliases.read_text())['functions']
        if aliases or input_port or item.get('additional_functions'):
            from runtime.link.source_proposal import prepare
            mapping=proposal/'source-identity-map.json'
            mapping.write_text(json.dumps(dict(functions=aliases),indent=2)+'\n')
            units=prepare(tree,Path(description['recipe']),sorted(set(description['functions'])|set(item.get('additional_functions',[]))),proposal,
                source=Path(source),
                overlay=Path(item['source_overlay'])if input_port else
                    Path(description['requested_overlay'])if description.get('requested_overlay')else None,
                source_identities=mapping if aliases else None,reuse_frontend=not bool(input_port),lower_only=True,
                native_entry_abi=description.get('native_entry_abi',False),
                native_formals=Path(description['native_formals'])if description.get('native_formals')else None,
                native_pointer_fields=Path(description['native_pointer_fields'])if description.get('native_pointer_fields')else None,
                direct_call_closure=description.get('direct_call_closure',False),
                lower_functions=item.get('lower_functions'))
            return dict(item,returncode=0,units=units,source_name_restoration=str(mapping))
        argv=['make','-f',str(proposal/'proposal.mk'),'T='+str(tree),
              'C='+str(tree/'compiler'),'NATIVE='+str(tree/'inputs/native.vmlinux'),
              'FEATURES='+str(tree/'inputs/feature-bits.tsv'),'PYTHON='+sys.executable,
              '-j'+str(jobs),*[str(Path(u)/'result.json')for u in sorted(set(item['units']))]]
        with (proposal/'named-fault-refresh.log').open('a')as log:
            print(json.dumps(dict(command=argv)),file=log,flush=True)
            rc=subprocess.run(argv,cwd=tree/'build',env=dict(os.environ,PYTHONPATH=str(ROOT)),
                              stdout=log,stderr=subprocess.STDOUT).returncode
            print(json.dumps(dict(returncode=rc)),file=log,flush=True)
        return dict(item,returncode=rc,log=str(proposal/'named-fault-refresh.log'))
    with ThreadPoolExecutor(max_workers=jobs)as pool:records=list(pool.map(one,records))
    # Extraction can gain a previously absent static root and renumber its
    # neighbours. Update that TU's actual products, retaining every unrelated
    # provider and every still-missing proposed body in the shared inventory.
    replacements={row['function']:row['unit']for item in records for row in item.get('units',[])}
    if replacements:
        for index in indexes:
            rows=list(csv.DictReader(index.open(),delimiter='\t'))
            local={row['function']:row['unit']for item in records if item.get('units') and
                   Path(item['proposal']).is_relative_to(index.parent/'candidate-units')
                   for row in item['units']}
            for row in rows:
                if row['function']in local:row['unit']=local[row['function']]
            known={row['function']for row in rows}
            rows.extend(dict(function=name,unit=path)for name,path in sorted(local.items())if name not in known)
            with index.open('w',newline='')as stream:
                writer=csv.DictWriter(stream,['function','unit'],delimiter='\t',lineterminator='\n')
                writer.writeheader();writer.writerows(rows)
    result=dict(records=records,ports=ports,Source_frontends_requested=bool(input_port),
                image_compilation=dict(CC=0,LD=0,AR=0))
    (out/'refresh-result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def repair_stream(tree,out,*,jobs=2,dry_run=False,retry_failures=False,stages=(),package_only=False,
                  changed_inputs=(),repair_output_aliases=False,coalesce_version=False):
    """Named-fault continuation of the existing ordered stream producer."""
    from importlib import import_module
    from runtime.link.image import prepare
    manifest=json.loads((ROOT/'experiments/usecases/update-stream-20261124/continuous-20261128/upstream-ext4.json').read_text())
    if stages:manifest['records']=[row for row in manifest['records']if row['order']in stages]
    numbers=[r['order']for r in manifest['records']]
    changed_by_stage={}
    for path in changed_inputs:
        for record in json.loads(Path(path).read_text())['records']:
            for number in numbers:
                if Path(record['proposal']).is_relative_to(tree/STREAM/f'stage-{number:02}'):
                    completed=tree/STREAM/f'stage-{number:02}'/'production-result.json'
                    if completed.exists()and completed.stat().st_mtime_ns>=Path(path).stat().st_mtime_ns:
                        continue
                    changed_by_stage.setdefault(number,set()).update(record['functions'])
                    changed_by_stage[number].update(row['function']for row in record.get('units',[]))
    # Constant-pool preservation belongs to every retained Source provider,
    # including super.c callees in a fast-commit composition. Refresh the
    # existing TU products as a class instead of only the named entry roots.
    functions=set()
    if dry_run:
        if repair_output_aliases:
            producer=import_module('experiments.usecases.component-composition.update_stream')
            return dict(records=[dict(stage=row['stage'],repair=producer.repair_binding_outputs(
                tree,tree/STREAM/row['stage'],jobs=jobs,dry_run=True))for row in manifest['records']],
                image_compilation=dict(CC=0,LD=0,AR=0),guest=False,dry_run=True)
        return dict(stages=numbers,refresh={}if retry_failures or package_only else refresh_stream_inputs(tree,out,numbers,functions,jobs=jobs,dry_run=True),
                    storage_owners=['fs/ext4/fast_commit.c'],Source_frontends_requested=False,
                    image_compilation=dict(CC=0,LD=0,AR=0),guest=False,dry_run=True,retry_failures=retry_failures,package_only=package_only,
                    refreshed_members={number:sorted(names)for number,names in changed_by_stage.items()})
    out.mkdir(parents=True,exist_ok=True)
    refreshed={}if retry_failures or package_only else refresh_stream_inputs(tree,out,numbers,functions,jobs=jobs)
    producer=import_module('experiments.usecases.component-composition.update_stream')
    from tools.aot.outputs import closed_record_paths,compress_retained
    def retain_closed(root):
        paths=closed_record_paths([root],suffixes=('.bc','.o'),include_previous=True)
        return compress_retained(paths,root/'closed-stage-retention',jobs=os.cpu_count()or 1,
            codec='gzip',level=1,skip_open=True,keep_suffixes=('.o',))if paths else dict(files=0)
    def one(row):
        produced=json.loads((tree/STREAM/row['stage']/'production-result.json').read_text())if package_only else producer.produce_stage(tree,
            ROOT/'experiments/usecases/update-stream-20261124/stream.csv',tree/STREAM,row['order'],
            tree/'raw/ext4-native-runtime-inputs-2470/entries.json',jobs=jobs,reuse_source_units=True,
            storage_owners=['fs/ext4/fast_commit.c'],retry_failures=retry_failures,
            refreshed_members=changed_by_stage.get(row['order'],()),coalesce_version=coalesce_version)
        alias_repair=producer.repair_binding_outputs(tree,tree/STREAM/row['stage'],jobs=jobs)if repair_output_aliases else None
        if alias_repair and package_only:
            produced=json.loads((tree/STREAM/row['stage']/'production-result.json').read_text())
        folder=tree/STREAM/row['stage']/'component-version'
        entries=json.loads((folder/'entries.json').read_text())
        package=tree/'raw/update-stream-packages-20261125'/row['stage']/'package'
        if entries:prepare(entries,package,pack_objects=True)
        retention=retain_closed(tree/STREAM/row['stage'])
        return dict(row,entries=len(entries),package=str(package)if entries else None,
            cause=''if entries else'no emitted entry after named-fault repair',repair_producer=produced,
            binding_alias_repair=alias_repair,closed_output_retention=retention)
    from concurrent.futures import ThreadPoolExecutor
    records=[]
    # Versions emit independently; the manifest and guest still follow commit
    # order. Each version retains the existing bounded component worker pool.
    with ThreadPoolExecutor(max_workers=jobs)as pool:
        for row in pool.map(one,manifest['records']):
            records.append(row)
            (out/'upstream-repaired.json').write_text(json.dumps(dict(manifest,records=records,
                startup_seconds=1800,named_fault_rerun_of=2317,
                complete_production=len(records)==len(numbers)),indent=2)+'\n')
    shared_retention=retain_closed(tree/STREAM/'native-unit-input-control')
    result=dict(records=records,refresh=refreshed,shared_input_retention=shared_retention,manifest=str(out/'upstream-repaired.json'),
                image_compilation=dict(CC=0,LD=0,AR=0),guest=False)
    (out/'repair-result.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def retained_object_inputs(entries,*,jobs):
    from concurrent.futures import ThreadPoolExecutor
    from tools.aot.outputs import retained_gzip_path,open_retained_gzip
    objects=list(dict.fromkeys(retained_gzip_path(row['object'])for row in entries))
    def size(path):
        total=0
        with open_retained_gzip(path)as stream:
            while block:=stream.read(1024*1024):total+=len(block)
        return total
    with ThreadPoolExecutor(max_workers=jobs)as pool:sizes=list(pool.map(size,objects))
    return objects,sizes


def replace_produced_components(manifest,out,*,jobs=2,dry_run=False):
    """Replace emitted components in retained versions through image.prepare."""
    from concurrent.futures import ThreadPoolExecutor
    from runtime.link.image import prepare
    source=json.loads(Path(manifest).read_text())
    def one(row):
        prior=Path(row['prior_version_package'])
        old=json.loads((prior.parent/'entries.json').read_text())
        replacements=json.loads((Path(row['package'])/'entries.json').read_text())
        components={entry['component_id']for entry in replacements}
        retained=[entry for entry in old if entry.get('component_id')not in components]
        entries=[*retained,*replacements]
        objects,sizes=retained_object_inputs(entries,jobs=jobs)
        record=dict(row,entries=len(entries),retained_entries=len(retained),
            replaced_entries=len(old)-len(retained),replacement_entries=len(replacements),
            input_objects=len(objects),input_bytes=sum(sizes),
            estimated_additional_bytes=8*sum(sizes)+128*1024*1024,
            Source_frontends=0,LLVM_emissions=0,image_compilation=0,guest=False,
            scope='retained full version with only the named emitted components replaced')
        if not dry_run:
            folder=Path(out)/row['stage'];folder.mkdir(parents=True,exist_ok=True)
            (folder/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
            prepare(entries,folder/'package',pack_objects=True)
            record.update(package=str(folder/'package'),cause='')
        return record
    with ThreadPoolExecutor(max_workers=jobs)as pool:records=list(pool.map(one,source['records']))
    result=dict(source,records=records,component_only=False,dry_run=dry_run,
                scope='five retained full versions with named Source component repairs;original complete streams are not replayed')
    if not dry_run:
        (Path(out)/'upstream-repaired.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def link_produced_stream(tree,out,stages,*,jobs=2,dry_run=False):
    """Repackage emitted ELF only; do not restore Source or regenerate stages."""
    from runtime.link.image import link_objects,prepare
    from tools.toolchain import path as tool_path
    records=[]
    base=json.loads((ROOT/'experiments/usecases/update-stream-20261124/continuous-20261128/upstream-ext4.json').read_text())
    original={row['order']:row for row in base['records']}
    for number in stages:
        folder=tree/STREAM/f'stage-{number:02}'/'component-version'
        entries=json.loads((folder/'entries.json').read_text())
        objects,sizes=retained_object_inputs(entries,jobs=jobs)
        record=dict(original[number],stage_number=number,input_objects=len(objects),input_bytes=sum(sizes),
            estimated_additional_bytes=8*sum(sizes)+128*1024*1024,
            estimate='eight input byte sets plus128MiB metadata allowance; actual linked output reported separately',
            Source_frontends=0,LLVM_emissions=0,image_compilation=0,guest=False)
        if not dry_run:
            destination=out/f'stage-{number:02}';destination.mkdir(parents=True,exist_ok=True)
            linked=link_objects(entries,destination/'elf-link',linker=tool_path('elf-link'),jobs=jobs)
            (destination/'entries.json').write_text(json.dumps(linked,indent=2)+'\n')
            prepare(linked,destination/'package',pack_objects=True)
            record.update(entries=len(linked),cause='',linked_object_bytes=Path(linked[0]['object']).stat().st_size,
                          package=str(destination/'package'))
            (destination/'result.json').write_text(json.dumps(record,indent=2)+'\n')
        records.append(record)
    result=dict(records=records,dry_run=dry_run)
    if not dry_run:
        (out/'elf-link-result.json').write_text(json.dumps(result,indent=2)+'\n')
        (out/'upstream-repaired.json').write_text(json.dumps(dict(base,records=records,
            named_fault_rerun_of=2317,complete_production=True),indent=2)+'\n')
    return result


def load_linked_packages(tree,out,packages,*,dry_run=False,map_create_package=None,controller_plan=None):
    """Focused Native KVM load/publication/withdrawal; no application timing."""
    import tempfile,gzip
    from tools.kvm_guest import guest
    from tools.toolchain import path as tool_path
    files={};commands=[]
    prefix='stream'if controller_plan else'packages'
    for index,package in enumerate(packages):
        manifest=json.loads((Path(package)/'files.json').read_text())
        files.update({prefix+'/'+str(index)+'/'+name:Path(source)for name,source in manifest.items()})
        commands.append('/bin/busybox mkdir -p /sys/fs/cgroup/focus-'+str(index)+"\n"+
            '/bin/busybox cat /proc/meminfo > /output/before-'+str(index)+'.meminfo\n'+
            '/image-link --result /output/focus-'+str(index)+'.json --compact-receipt --jit-metadata '+
            '--cgroup /sys/fs/cgroup/focus-'+str(index)+' /packages/'+str(index)+'/image.tsv '+
            '-- /bin/busybox true > /output/focus-'+str(index)+'.log 2>&1\n'+
            '/bin/busybox echo $? > /output/focus-'+str(index)+'.rc\n'+
            '/bin/busybox cat /proc/meminfo > /output/after-'+str(index)+'.meminfo\n'+
            '/bin/busybox gzip -1 /output/focus-'+str(index)+'.json /output/focus-'+str(index)+'.log\n')
    if dry_run:return dict(packages=list(map(str,packages)),payload_bytes=sum(p.stat().st_size for p in files.values()),
        map_create_package=str(map_create_package)if map_create_package else None,
        controller_plan=str(controller_plan)if controller_plan else None,
        memory_mib=2048,cpus=4,application_timing=False,image_compilation=0,dry_run=True)
    files['image-link']=tool_path('image-link')
    script='/bin/busybox mkdir -p /sys/fs/cgroup\n/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'+''.join(commands)
    timeout=600
    if controller_plan:
        from tools.toolchain import HOME
        from experiments.perf.attribution.applications import python_runtime_files,runtime_dependencies
        files.update(python_runtime_files())
        runtime={'libcomponent.so':HOME/'llvm-bpf/bin/libcomponent.so',
                 'usr/local/bin/bpftool':tree/'build/tools/bpf/bpftool/bpftool'}
        files.update(runtime);files.update(runtime_dependencies(runtime,()))
        files['segment-control.py']=ROOT/'experiments/usecases/component-composition/high-frequency-20261123/controller.py'
        files['stream-plan.json']=Path(controller_plan)
        script=('/bin/busybox mkdir -p /sys/fs/cgroup\n/bin/busybox mount -t cgroup2 none /sys/fs/cgroup\n'
            '/usr/bin/python3.12 -X faulthandler /segment-control.py --library /libcomponent.so '
            '--update-stream /stream-plan.json --segment-seconds 0 --switch-markers --marker /dev/console '
            '--result /output/segment-controller.json > /output/controller.stdout 2> /output/controller.stderr\n'
            'controller_rc=$?\necho "$controller_rc" > /output/controller.rc\nexit "$controller_rc"\n')
        timeout=max(timeout,json.loads(Path(controller_plan).read_text()).get('startup_seconds',1800))
    out.mkdir(parents=True,exist_ok=True)
    if map_create_package:
        from types import SimpleNamespace
        from importlib import import_module
        script=import_module('experiments.usecases.uc1-specialized.application_cases').with_map_create_version(
            SimpleNamespace(map_create_package=Path(map_create_package)),out,files,script)
    result=guest(Path(tempfile.gettempdir())/'linked-load-focus',out,tree/'inputs/native.bzImage',files,script,
        'load',memory_mib=2048,cpus=4,timeout_seconds=timeout,retire_staging=True)
    (out/'guest-result.json').write_text(json.dumps(dict(result=result,packages=list(map(str,packages)),
        scope='focused load/publication/withdrawal in empty cgroups; no application execution or timing claim',
        controller_plan=str(controller_plan)if controller_plan else None),indent=2)+'\n')
    return dict(output=str(out),packages=list(map(str,packages)),application_timing=False)


def stream_plans(tree,out,repairs=()):
    """Describe retained inputs without recompiling or hashing their objects."""
    from concurrent.futures import ThreadPoolExecutor
    sources=list(csv.DictReader((ROOT/'experiments/usecases/update-stream-20261124/stream.csv').open()))
    by_order={int(row['order']):row for row in sources}
    packaged=json.loads((tree/'raw/update-stream-packages-20261125/packages.json').read_text())
    records=[]
    for row in packaged:
        if row['order']in (19,20):continue
        source=by_order[row['order']]
        records.append(dict(row,subsystem=source['subsystem'],subject=source['subject'],
            aliases=[dict(order=n,commit=by_order[n]['commit'])for n in (19,20)]if row['order']==18 else[],
            cause='component unit source type mismatch: _raw_spin_lock'if not row.get('package')else''))
    fixes=json.loads((tree/'raw/update-stream-real-fixes-20261126/real-fix-packages.json').read_text())['records']
    replacements={r['commit']:dict(r,result=str(path))for path in repairs
                  for r in json.loads(Path(path).read_text())['records']}
    for row in records:
        if row['commit']in replacements:
            repair=replacements[row['commit']]
            row.update(package=repair['package'],entries=repair['entries'],
                       cause=''if repair.get('package')and repair.get('entries')else repair.get('cause',''),
                       layout_repair_result=repair['result'])
    for row in fixes:
        if row['commit']in replacements and 'source_kernel'in replacements[row['commit']]:
            repair=replacements[row['commit']]
            row.update(historical_package=row.get('package'),historical_source_kernel=row.get('source_kernel'),
                package=repair.get('package'),source_kernel=repair['source_kernel'],
                entries=len(repair['entries']),layout_repair_result=repair['result'],
                preparation='current-source repair: '+repair['status'])
    # The completed stream retains the exact commit-time ordering already
    # used for these inputs. Reading an upstream object from the partial
    # kernel clone can lazily download a large pack, even for just a date.
    saved=json.loads((ROOT/'experiments/usecases/update-stream-20261124/continuous-20261128/real-fixes.json').read_text())
    timestamps={row['commit']:row['commit_unix']for row in saved['records']}
    def dated(row):
        return dict(row,commit_unix=timestamps[row['commit']],cause=row.get('preparation',''))
    with ThreadPoolExecutor(max_workers=16)as pool:fixes=list(pool.map(dated,fixes))
    fixes.sort(key=lambda row:(row['commit_unix'],row['commit']))
    out.mkdir(parents=True,exist_ok=True)
    for name,rows in [('upstream-ext4',records),('real-fixes',fixes)]:
        value=dict(records=rows,segment_seconds=30,order='existing upstream ancestry projection'if name=='upstream-ext4'else'upstream commit timestamp, commit ID tie break',
            image='native',kernel='c6426300d83284b1a41d6fc039ca20944912e017',
            C_frontends=0,image_compilation=dict(CC=0,LD=0,AR=0),
            limitations='Source-prefix and historical source/layout limitations remain per record; successful entry selection is not proof of complete patch closure or execution of every entry.')
        if name=='upstream-ext4'and repairs:
            value.update(startup_seconds=1800,named_fault_rerun_of=2317,complete_production=True)
        (out/(name+'.json')).write_text(json.dumps(value,indent=2)+'\n')
    return dict(upstream_candidates=len(packaged),upstream_distinct_records=len(records),
                virtio_new_runtime_candidates=sum(r['class']=='new_runtime_candidate'and r['subsystem']=='virtio-net'for r in sources),
                fix_commits=len(fixes),fix_pairs=sum(len(r['pairs'])for r in fixes))


def real_fix_records(inputs, pairs):
    """Read the producer's post-fix entry maps, keeping absent roots explicit."""
    groups = {}
    for row in csv.DictReader(pairs.open()):
        groups.setdefault(row['commit'], []).append(row)
    records = []
    for commit, requested in groups.items():
        result = inputs/commit/'current-admission/result.json'
        captured = json.loads(result.read_text()) if result.is_file() else {}
        maps, observations = [], []
        for observation in captured.get('observations', []):
            if observation.get('version') != 'new':
                continue
            observations.append(observation)
            if observation.get('stage') == 'packaged' and observation.get('guest_label'):
                maps.append(result.parent/observation['guest_label']/'prepared/entries.json')
        entries, missing_maps = [], []
        for path in maps:
            if path.is_file():
                entries.extend(json.loads(path.read_text()))
            else:
                missing_maps.append(str(path))
        targets = {entry['target'] for entry in entries}
        records.append(dict(commit=commit,
            pairs=[dict(pair=row['pair'], function=row['function']) for row in requested],
            producer_result=str(result), producer_result_present=result.is_file(),
            source_kernel=captured.get('projection', {}).get('kernel'),
            entry_maps=list(map(str, maps)), missing_entry_maps=missing_maps,
            functions_without_entries=[row['function'] for row in requested
                                       if row['function'] not in targets],
            missing_objects=[entry['object'] for entry in entries
                             if not Path(entry['object']).is_file()],
            entries=len(entries), observations=observations))
    return records


def prepare_real_fixes(inputs, pairs, out, *, dry_run=False):
    """Repackage retained fixed versions; never recover, compile or publish."""
    records = real_fix_records(inputs, pairs)
    if dry_run:
        return dict(research_questions=['RQ2'], requested_pairs=sum(len(r['pairs']) for r in records),
                    records=records, C_frontends=0, image_CC=0, image_LD=0, image_AR=0,
                    guest=False, scope='Retained producer maps only; historical source kernels and missing inputs remain explicit')
    from runtime.link.image import prepare
    from tools.common import thread_map

    def one(record):
        target = out/record['commit']/'package'
        entries = []
        try:
            for path in record['entry_maps']:
                entries.extend(json.loads(Path(path).read_text()))
            if entries:
                prepare(entries, target, pack_objects=False)
            return dict(record, package=str(target) if entries else None,
                        preparation='packaged' if entries else 'no retained post-fix entry',
                        normal_load='unobserved in this run', publication='unobserved',
                        baseline_compatibility='historical source kernels retained; current binding/layout correspondence not established')
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            return dict(record, package=None, preparation='package preparation failed',
                        error=str(error), normal_load='unobserved', publication='unobserved')

    out.mkdir(parents=True, exist_ok=True)
    with thread_map(one, records, jobs=os.cpu_count() or 1) as values:
        built = list(values)
    result = dict(research_questions=['RQ2'], records=built,
                  requested_pairs=sum(len(r['pairs']) for r in records),
                  C_frontends=0, image_CC=0, image_LD=0, image_AR=0, guest=False,
                  scope='Host packaging of existing post-fix objects, not admission, execution or a current-baseline safety verdict')
    (out/'real-fix-packages.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


def produce_missing_real_fixes(tree, inventory, out, *, dry_run=False):
    """Produce only the named post-fix components with the configured producer."""
    from runtime.link.source_projection import project_files
    from runtime.link.source_proposal import prepare as proposal
    from runtime.link.image import prepare as package
    from tools.common import thread_map

    tree, out = tree.resolve(), out.resolve()
    records = json.loads(inventory.read_text())['records']
    kernel = subprocess.check_output(['git', '-C', tree/'kernel', 'rev-parse', 'HEAD'], text=True).strip()
    if dry_run:
        return dict(research_questions=['RQ2'], requested_commits=len(records),
                    requested_functions=sum(len(r['pairs']) for r in records), source_kernel=kernel,
                    inputs=str(inventory), out=str(out), workers=2, component_producer=True,
                    image_compilation=dict(CC=0, LD=0, AR=0), guest=False, dry_run=True)
    out.mkdir(parents=True, exist_ok=True)

    def one(record):
        folder = out/record['commit']
        folder.mkdir(exist_ok=True)
        result = dict(commit=record['commit'], pairs=record['pairs'], source_kernel=kernel,
                      attempts=[], entries=[], package=None,
                      image_compilation=dict(CC=0, LD=0, AR=0), guest=False)
        try:
            names = [row['source'] for row in record['files']]
            projection = project_files({name: tree/'kernel'/name for name in names},
                                       Path(record['patch']), folder/'projection')
            result['projection'] = projection
            (folder/'projection.json').write_text(json.dumps(dict(kernel=kernel, **projection), indent=2)+'\n')
            if projection['status'] == 'projected':
                overlay = folder/'source-overlay.json'
                overlay.write_text(json.dumps(dict(version=0, roots=[dict(type='file',
                    name=str(tree/'kernel'/name), **{'external-contents': str(folder/'projection/new'/name),
                    'use-external-name': False}) for name in names
                    if (folder/'projection/new'/name).is_file()]), indent=2)+'\n')
                requested = [p['function'] for p in record['pairs']]
                for source in [name for name in names if name.endswith('.c')]:
                    path = Path(source)
                    recipe = path.parent/('.'+path.with_suffix('.o').name+'.cmd')
                    work = folder/('component-'+str(len(result['attempts'])))
                    attempt = dict(source=source, recipe=str(tree/'build'/recipe),
                                   recipe_present=(tree/'build'/recipe).is_file(), output=str(work))
                    result['attempts'].append(attempt)
                    try:
                        # The change receives no blanket original-site field
                        # relaxation. Normal admission and trusted retry are
                        # later observations, never decisions of this adapter.
                        entries = proposal(tree, recipe, requested, work, overlay=overlay,
                                           codegen_options=(),
                                           native_entry_abi=record.get('native_entry_abi',False),
                                           native_formals=record.get('native_formals'))
                        result['entries'].extend(dict(entry, tier='auto') for entry in entries)
                        attempt.update(status='prepared' if entries else 'no emitted entry',
                                       targets=[entry['target'] for entry in entries])
                    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
                        attempt.update(status='producer failed', error=str(error))
                    attempt['frontend_output_present'] = (work/'source.bc').is_file()
                    compilation = work/'compiled/compilation.json'
                    if compilation.is_file():
                        attempt['compilation'] = json.loads(compilation.read_text())
                if result['entries']:
                    package(result['entries'], folder/'package', pack_objects=False)
                    result.update(status='packaged', package=str(folder/'package'))
                else:
                    result['status'] = 'no post-fix entry produced'
            else:
                result['status'] = 'patch did not apply to current source'
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            result.update(status='preparation failed', error=str(error))
        targets = {entry['target'] for entry in result['entries']}
        result['functions_without_entries'] = [p['function'] for p in record['pairs']
                                               if p['function'] not in targets]
        (folder/'result.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps(dict(commit=record['commit'], status=result['status'],
                              entries=len(result['entries']), package=result['package'])), flush=True)
        return result

    with thread_map(one, records, jobs=2) as values:
        results = list(values)
    result = dict(research_questions=['RQ2'], records=results, source_kernel=kernel,
                  requested_commits=len(records), requested_functions=sum(len(r['pairs']) for r in records),
                  successful_component_frontend_outputs=sum(a['frontend_output_present']
                      for r in results for a in r['attempts']),
                  image_compilation=dict(CC=0, LD=0, AR=0), guest=False,
                  scope='Current-source post-fix component production only. No caller rediscovery, image build, '
                        'normal admission, publication, execution or closure proof.')
    (out/'missing-component-packages.json').write_text(json.dumps(result, indent=2)+'\n')
    return result



def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', action='append', default=[])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--compare-stream-packages', type=Path,
                        help='report current composed-entry counts without a guest or publication gate')
    parser.add_argument('--stream-baseline-steps', type=Path,
                        default=ROOT/'experiments/usecases/update-stream-20261124/continuous-20261128/ext4-2317/stream-steps.csv')
    parser.add_argument('--refresh-stream-inputs',action='store_true',help='resume selected Source stages in their existing proposal make trees')
    parser.add_argument('--include-changed-providers',action='store_true',help='extract changed Source definitions omitted from the Native holder selection')
    parser.add_argument('--repair-stream',action='store_true',help='refresh and recompose the named-fault stream through the existing producer')
    parser.add_argument('--retry-stream-failures',action='store_true',help='repair retained provider paths and re-emit only failed components')
    parser.add_argument('--package-produced-stream',action='store_true',help='refresh manifest and packages from current producer records without emission')
    parser.add_argument('--repair-output-aliases',action='store_true',help='rebind collided retained module outputs without Source compilation')
    parser.add_argument('--load-linked-package',type=Path,action='append',default=[],help='focused load of retained packages in one Native guest; no workload timing')
    parser.add_argument('--map-create-package',type=Path,help='reuse the existing Native map_create component bootstrap for focused loading')
    parser.add_argument('--load-linked-controller-plan',type=Path,help='diagnose the existing stream controller on these retained packages without applications or timed windows')
    parser.add_argument('--link-produced-stream',action='store_true',help='link retained emitted objects without Source or LLVM emission')
    parser.add_argument('--replace-produced-components',type=Path,help='manifest of repaired component packages and their retained prior version packages; no compilation')
    parser.add_argument('--coalesce-version',action='store_true',help='emit each version as one existing multi-entry component/BTF module')
    parser.add_argument('--refresh-function',action='append',default=[],help='existing provider name or source/path.c:name for a new definition in a retained TU')
    parser.add_argument('--stream-source-identities',type=Path,help='retained Native C declarations for static-name restoration before lowering')
    parser.add_argument('--stream-input-port',type=Path,help='apply a retained input-only port and refresh only its proposed translation units')
    parser.add_argument('--stream-prepared-ir',type=Path,help='feed compiler-prepared Source IR and generated definitions into the existing retained TU make trees')
    parser.add_argument('--prepare-stream-layouts',type=Path,help='prepare a record family across retained Source TUs and versions using the existing layout compiler')
    parser.add_argument('--stream-changed-inputs',type=Path,action='append',default=[],help='refresh results whose changed Source members need every holding component re-emitted')
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--stream-plans',action='store_true',help='write ordered retained manifests for the continuous stream harness')
    parser.add_argument('--stream-repair-result',type=Path,action='append',default=[],help='replace a known historical-layout package with its current producer result')
    parser.add_argument('--holder-files', type=Path,
                        help='write the existing version-holder payload map from already packaged real fixes; no packaging or compilation')
    parser.add_argument('--produce-missing-real-fixes', type=Path,
                        help='inventory of missing commits to produce as post-fix single-component versions; no image build or guest')
    parser.add_argument('--real-fix-inputs', type=Path,
                        help='retained real-fix producer outputs; package recorded post-fix entry maps without compiling')
    parser.add_argument('--real-fix-pairs', type=Path,
                        default=ROOT/'experiments/usecases/uc2-agent-self-change/real-bugs/pairs.csv')
    args = parser.parse_args()
    if args.prepare_stream_layouts:
        print(json.dumps(prepare_stream_layouts(args.tree.resolve(),args.out.resolve(),
            args.prepare_stream_layouts,list(map(int,args.stage)),jobs=args.jobs,dry_run=args.dry_run)))
        return
    if args.replace_produced_components:
        print(json.dumps(replace_produced_components(args.replace_produced_components,
            args.out.resolve(),jobs=args.jobs,dry_run=args.dry_run)))
        return
    if args.compare_stream_packages is not None:
        result = compare_stream_packages(args.compare_stream_packages, args.stream_baseline_steps,
                                        args.out, dry_run=args.dry_run)
        print(json.dumps(result))
        return
    if args.load_linked_package or args.load_linked_controller_plan:
        print(json.dumps(load_linked_packages(args.tree.resolve(),args.out.resolve(),
            args.load_linked_package,dry_run=args.dry_run,map_create_package=args.map_create_package,
            controller_plan=args.load_linked_controller_plan)))
        return
    if args.link_produced_stream:
        print(json.dumps(link_produced_stream(args.tree.resolve(),args.out.resolve(),
            list(map(int,args.stage)),jobs=args.jobs,dry_run=args.dry_run)))
        return
    if args.repair_stream:
        result=repair_stream(args.tree.resolve(),args.out.resolve(),jobs=args.jobs,dry_run=args.dry_run,
                             retry_failures=args.retry_stream_failures,stages=list(map(int,args.stage)),
                             package_only=args.package_produced_stream,changed_inputs=args.stream_changed_inputs,
                             repair_output_aliases=args.repair_output_aliases,coalesce_version=args.coalesce_version)
        print(json.dumps(result))
        return
    if args.refresh_stream_inputs:
        result=refresh_stream_inputs(args.tree.resolve(),args.out.resolve(),
            list(map(int,args.stage)),set(args.refresh_function),jobs=args.jobs,dry_run=args.dry_run,
            source_identities=args.stream_source_identities,input_port=args.stream_input_port,
            include_changed_providers=args.include_changed_providers,prepared_ir=args.stream_prepared_ir)
        print(json.dumps(result))
        return
    if args.stream_plans:
        print(json.dumps(stream_plans(args.tree,args.out,args.stream_repair_result)))
        return
    if args.produce_missing_real_fixes is not None:
        result = produce_missing_real_fixes(args.tree, args.produce_missing_real_fixes,
                                           args.out, dry_run=args.dry_run)
        print(json.dumps({key: value for key, value in result.items() if key != 'records'}))
        return
    if args.holder_files is not None:
        from experiments.perf.realtime.run import loop_binding
        records = json.loads((args.out/'real-fix-packages.json').read_text())['records']
        package = next(row['package'] for row in records if row.get('package'))
        binding = loop_binding(dict(loop_package=package, tree=str(args.tree),
                                    retain_loop_version=True))
        files = {name: str(path) for name, path in binding['files'].items()
                 if not name.startswith('rt-version/')}
        if not args.dry_run:
            args.holder_files.parent.mkdir(parents=True, exist_ok=True)
            args.holder_files.write_text(json.dumps(files, indent=2)+'\n')
        print(json.dumps(dict(holder_files=str(args.holder_files), files=len(files),
                              C_frontends=0, image_CC=0, image_LD=0, image_AR=0,
                              guest=False, dry_run=args.dry_run)))
        return
    if args.real_fix_inputs is not None:
        result = prepare_real_fixes(args.real_fix_inputs.resolve(), args.real_fix_pairs.resolve(),
                                   args.out.resolve(), dry_run=args.dry_run)
        print(json.dumps(dict(requested_pairs=result['requested_pairs'],
            commits=len(result['records']),
            entry_maps=sum(len(r['entry_maps']) for r in result['records']),
            entries=sum(r['entries'] for r in result['records']),
            result=str(args.out.resolve()/'real-fix-packages.json'), dry_run=args.dry_run,
            C_frontends=0, image_CC=0, image_LD=0, image_AR=0, guest=False)))
        return

    results = {r['order']: r for r in
               csv.DictReader((args.tree/STREAM/'results.csv').open())}
    if args.stage:
        wanted = [int(s) for s in args.stage]
    else:
        wanted = [int(o) for o, r in results.items()
                  if r['status'] in ('projected', 'patch_did_not_apply')]
    record = []
    for order in sorted(wanted):
        stage = f'stage-{order:02d}'
        result = results[str(order)]
        entries_path = args.tree/STREAM/stage/'component-version/entries.json'
        entries = json.loads(entries_path.read_text()) if entries_path.is_file() else []
        record.append(dict(order=order, stage=stage, commit=result['commit'],
                           status=result['status'], entries=len(entries),
                           prefix_complete=result['candidate_is_complete_prefix']))
    if args.dry_run:
        print(json.dumps(record, indent=1))
        return

    from runtime.link.image import prepare
    built = []
    for item in record:
        stage = item['stage']
        entries = json.loads((args.tree/STREAM/stage/'component-version/entries.json').read_text())
        target = args.out/stage/'package'
        if entries:
            prepare(entries, target, pack_objects=False)
        item['package'] = str(target) if entries else None
        item['files'] = sum(1 for _ in (target/'files.json').open()) if entries else 0
        built.append(item)
    (args.out/'packages.json').write_text(json.dumps(built, indent=1) + '\n')
    for b in built:
        print(b['stage'], b['commit'][:10], 'entries', b['entries'],
              'package', 'yes' if b['package'] else 'none')


if __name__ == '__main__':
    main()
