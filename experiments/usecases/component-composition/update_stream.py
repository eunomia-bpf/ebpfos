"""Prepare baseline-preserving upstream component inputs from retained patches.

Changed files are flat proposal artifacts, not another kernel tree. This
command builds no image. Optional lower-stage uses the existing component
producer; neither action performs admission or publication.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.link.source_projection import project_files
from tools.aot.outputs import write_if_changed


def write_source_overlay(tree,sources,folder):
    overlay=folder/'source-overlay.json'
    write_if_changed(overlay,json.dumps(dict(version=0,roots=[dict(type='file',
        name=str(tree/'kernel'/path),**{'external-contents':str(Path(source).resolve()),
            'use-external-name':False})for path,source in sorted(sources.items())]),indent=2)+'\n')
    return overlay


def adapt_source_projection(tree,projection,manifest,out,*,dry_run=False,write_summary=True):
    """Apply a retained component-input port while preserving other providers."""
    original=json.loads(projection.read_text());port=json.loads(manifest.read_text())
    stage=out/projection.parent.name
    result=dict(source_projection=str(projection),input_port=str(manifest),
        changed_paths=list(port['files']),image_build=False,guest=False)
    if dry_run:return result
    stage.mkdir(parents=True,exist_ok=True)
    inputs={name:Path(original['source_inputs'][path])for path,name in port['files'].items()}
    patch=manifest.parent/port['patch']
    applied=project_files(inputs,patch,stage/'input-port',directions=('forward',))
    sources=dict(original['source_inputs'])
    if applied['status']=='projected':
        sources.update({path:str((stage/'input-port/new'/name).resolve())for path,name in port['files'].items()})
    overlay=write_source_overlay(tree,sources,stage)
    record=dict(original,source_inputs=sources,overlay=str(overlay.resolve()),
        input_port=str(manifest),input_port_result=applied)
    write_if_changed(stage/'projection.json',json.dumps(record,indent=2)+'\n')
    result.update(status=applied['status'],projection=str(stage/'projection.json'))
    write_if_changed(stage/'input-port-result.json',json.dumps(result,indent=2)+'\n')
    if write_summary:write_if_changed(out/'summary.json',json.dumps(result,indent=2)+'\n')
    return result


def source_snapshot(tree,plan,out,repository,reference,*,jobs=8,dry_run=False):
    """Read only the series' changed C/header files as flat proposal inputs.

    This avoids mixing successfully applied hunks with missing predecessor
    patches. The branch's other baseline dependencies still need the actual
    compiler and composition results; no compatibility claim follows here.
    """
    from urllib.request import urlopen
    from urllib.error import URLError
    from tools.common import thread_map
    with plan.open() as stream:rows=list(csv.DictReader(stream))
    evidence=plan.parent/'evidence/commits'
    paths=sorted({f['filename'] for row in rows for f in json.loads(
        (evidence/(row['commit']+'.json')).read_text())['files']
        if f['filename'].endswith(('.c','.h'))})
    stage=out/('stage-'+str(max(int(r['order'])for r in rows)).zfill(2))
    result=dict(repository=repository,commit=reference,changed_source_paths=len(paths),
        source_tree=str(tree/'kernel'),image_kernel='c6426300d8',image_build=False,guest=False)
    if dry_run:return result
    stage.mkdir(parents=True,exist_ok=True)
    def one(item):
        index,path=item
        url='https://raw.githubusercontent.com/'+repository+'/'+reference+'/'+path
        target=stage/'inputs'/f'{index:04d}-{Path(path).name}'
        target.parent.mkdir(exist_ok=True)
        try:
            with urlopen(url,timeout=60)as response:body=response.read()
        except URLError as error:
            return dict(path=path,url=url,status='source_read_error',reason=str(error))
        target.write_bytes(body)
        return dict(path=path,url=url,status='read',source=str(target.resolve()),bytes=len(body))
    with thread_map(one,list(enumerate(paths)),jobs=jobs)as mapped:records=list(mapped)
    sources={r['path']:r['source']for r in records if r['status']=='read'}
    overlay=write_source_overlay(tree,sources,stage)
    record=dict(commit=reference,source_inputs=sources,overlay=str(overlay.resolve()),
        source_head=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'rev-parse','HEAD'],text=True).strip(),
        candidate_is_complete_prefix=False,unresolved_runtime_stages=[],
        source_snapshot=True,source_records=records,
        reason='Exact changed-file branch text, not a complete kernel or a demonstrated port to c642; compiler, provider and shared-layout results remain required')
    write_if_changed(stage/'projection.json',json.dumps(record,indent=2)+'\n')
    result.update(source_files_read=len(sources),source_read_errors=len(records)-len(sources),
                  projection=str(stage/'projection.json'),CC=0,LD=0,AR=0,component_frontends=0)
    write_if_changed(out/'summary.json',json.dumps(result,indent=2)+'\n')
    return result


def rebase_source_projection(tree,projection,base_projection,out,*,jobs=8,dry_run=False):
    """Merge the series delta into the frozen source, retaining every conflict.

    Only flat changed-file inputs are written. Unrelated changes between the
    series' base and the image source are therefore not imported wholesale.
    A conflict is an observed input-port result, not an admission decision.
    """
    from tools.common import thread_map
    proposed=json.loads(projection.read_text());base=json.loads(base_projection.read_text())
    absent_at_base={r['path']for r in base.get('source_records',[])
        if r.get('status')=='source_read_error'and r.get('reason')=='HTTP Error 404: Not Found'}
    stage=out/projection.parent.name
    result=dict(source_projection=str(projection),base_projection=str(base_projection),
        source_files=len(proposed['source_inputs']),image_build=False,guest=False,
        research_questions=['RQ2'])
    if dry_run:return result
    stage.mkdir(parents=True,exist_ok=True)
    def one(item):
        index,(path,source)=item
        target=stage/'inputs'/f'{index:04d}-{Path(path).name}'
        target.parent.mkdir(exist_ok=True)
        original=tree/'kernel'/path
        ancestor=base['source_inputs'].get(path)
        if not ancestor and not original.exists()and path in absent_at_base:
            target.write_bytes(Path(source).read_bytes())
            return dict(path=path,status='series_added_file',source=str(target.resolve()))
        if not ancestor:
            return dict(path=path,status='base_source_missing',source=source)
        if not original.exists():
            return dict(path=path,status='image_source_missing',source=source)
        merged=subprocess.run(['git','merge-file','--stdout','--diff3',
            '-L','image','-L','series-base','-L','series-head',
            str(original),ancestor,source],capture_output=True)
        target.write_bytes(merged.stdout)
        diagnostic=target.with_suffix(target.suffix+'.log');diagnostic.write_bytes(merged.stderr)
        return dict(path=path,status='merged'if merged.returncode==0 else
            'merge_conflict'if 0<merged.returncode<128 else'merge_error',
            returncode=merged.returncode,source=str(target.resolve()),diagnostic=str(diagnostic.resolve()))
    with thread_map(one,list(enumerate(sorted(proposed['source_inputs'].items()))),jobs=jobs)as mapped:
        records=list(mapped)
    sources={r['path']:r['source']for r in records}
    overlay=write_source_overlay(tree,sources,stage)
    record=dict(proposed,source_inputs=sources,overlay=str(overlay.resolve()),
        source_rebase=dict(base_projection=str(base_projection),records=records),
        candidate_is_complete_prefix=False,
        reason='Series delta merged into frozen source; conflicts and missing baseline files remain explicit, with no runnable-version claim')
    write_if_changed(stage/'projection.json',json.dumps(record,indent=2)+'\n')
    result.update(merged=sum(r['status']=='merged'for r in records),
        added=sum(r['status']=='series_added_file'for r in records),
        unresolved=[r for r in records if r['status']not in('merged','series_added_file')],
        projection=str(stage/'projection.json'),CC=0,LD=0,AR=0)
    write_if_changed(out/'summary.json',json.dumps(result,indent=2)+'\n')
    return result


def project_stream(tree,plan,out,*,dry_run=False):
    rows=sorted(csv.DictReader(plan.open()),key=lambda row:int(row['order']))
    evidence=plan.parent/'evidence/commits'
    changes={row['commit']:json.loads((evidence/(row['commit']+'.json')).read_text())['files']for row in rows}
    paths=sorted({file['filename']for files in changes.values()for file in files})
    # Names/order identify these data artifacts; no content digest or private
    # source checkout is introduced. Includes still resolve in the shared tree.
    names={path:f'{index:04d}-'+Path(path).name for index,path in enumerate(paths)}
    if dry_run:
        return dict(stages=len(rows),runtime_stages=sum(r['class']=='new_runtime_candidate'for r in rows),
                    changed_paths=len(paths),source_tree=str(tree/'kernel'),output=str(out),
                    source_projection_only=True,compile=False,image_build=False,guest=False)
    out.mkdir(parents=True,exist_ok=True)
    current={};applied=[];gaps=[];records=[]
    source_head=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'rev-parse','HEAD'],text=True).strip()
    for row in rows:
        folder=out/('stage-'+row['order'].zfill(2));folder.mkdir(exist_ok=True)
        record=dict(order=int(row['order']),commit=row['commit'],subject=row['subject'],
            classification=row['class'],changed_paths=[f['filename']for f in changes[row['commit']]],
            source_head=source_head,image_kernel='c6426300d8',prior_unresolved_stages=list(gaps),
            cumulative_prefix_complete=not gaps,compiler_observed=False)
        if row['class']!='new_runtime_candidate':
            record.update(status='baseline_preserved'if row['class']=='already_in_baseline'else'non_runtime_record',
                reason='Keep baseline fixes; no new runtime behavior is claimed for a backport/test/comment row.')
        else:
            files=changes[row['commit']];patch=[];originals={};bindings=[]
            for file in files:
                path=file['filename'];name=names[path]
                originals[name]=Path(current.get(path,tree/'kernel'/path))
                bindings.append(dict(path=path,artifact=name,original=str(originals[name]),change_kind=file['status']))
                if 'patch'not in file:continue
                old='/dev/null'if file['status']=='added'else'a/'+name
                new='/dev/null'if file['status']=='removed'else'b/'+name
                patch.append('--- '+old+'\n+++ '+new+'\n'+file['patch'].rstrip('\n')+'\n')
            patch_path=folder/'change.patch';write_if_changed(patch_path,''.join(patch))
            missing=[file['filename']for file in files if 'patch'not in file]
            result=(dict(status='retained_patch_missing',direction=None,files=list(originals),attempts=[],missing_patches=missing)
                    if missing else project_files(originals,patch_path,folder/'projection',directions=('forward',)))
            record.update(result,bindings=bindings)
            if result['status']=='projected':
                for binding in bindings:
                    current[binding['path']]=str(folder/'projection/new'/binding['artifact'])
                applied.append(row['commit'])
            else:gaps.append(row['commit'])
            record['candidate_is_complete_prefix']=result['status']=='projected'and not gaps
            record['reason']='Exact zero-fuzz retained-patch context result; not a compiler or safety verdict.'
        record.update(applied_runtime_stages=list(applied),unresolved_runtime_stages=list(gaps))
        overlay=write_source_overlay(tree,current,folder)
        record.update(source_inputs=dict(current),overlay=str(overlay))
        write_if_changed(folder/'projection.json',json.dumps(record,indent=2)+'\n');records.append(record)
    write_if_changed(out/'projections.json',json.dumps(records,indent=2)+'\n')
    with(out/'results.csv').open('w',newline='')as stream:
        fields=['order','commit','classification','status','cumulative_prefix_complete','candidate_is_complete_prefix',
                'compiler_observed','changed_paths','unresolved_runtime_stages']
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
        for record in records:writer.writerow({key:json.dumps(record.get(key))if isinstance(record.get(key),(list,dict))else record.get(key)for key in fields})
    return dict(stages=len(rows),runtime_stages=sum(r['class']=='new_runtime_candidate'for r in rows),
        projected_runtime_stages=sum(r['status']=='projected'for r in records),
        complete_prefix_candidates=sum(r.get('candidate_is_complete_prefix',False)for r in records),
        unresolved_runtime_stages=gaps,source_head=source_head,image_kernel='c6426300d8',
        sources='flat changed-file proposal inputs; original tree untouched',CC=0,LD=0,AR=0,
        component_frontends=0,guest=0,output=str(out),research_questions=['RQ2'])


def reusable_stage_outputs(tree,folder,plan,entries_path):
    """Make-style reuse of successful outputs whose inputs have not advanced."""
    path=folder/'production-result.json'
    if not path.is_file():return None
    saved=json.loads(path.read_text());stamp=path.stat().st_mtime_ns
    if saved.get('producer_failures')or not saved.get('source_units'):return None
    projection=json.loads((folder/'projection.json').read_text())
    inputs=[folder/'projection.json',plan,entries_path,Path(saved['source_units']),
        *map(Path,projection['source_inputs'].values()),tree/'inputs/native.vmlinux',
        *[tree/'compiler'/name for name in ('linker','driver','native-component','bpf-codegen')],
        ROOT/'runtime/link/image_source.py',ROOT/'runtime/link/image.py',ROOT/'tools/aot/bind_koperations.py',
        *(folder/'producer/candidate-units').rglob('proposal.json')]
    for source in inputs:
        candidates=[source,*[Path(str(source)+suffix)for suffix in ('.gz','.zst','.xz')]]
        actual=next((p for p in candidates if p.is_file()),None)
        if actual is None or actual.stat().st_mtime_ns>stamp:return None
    index=Path(saved['source_units'])
    with index.open()as stream:units={Path(row['unit'])for row in csv.DictReader(stream,delimiter='\t')}
    for unit in units:
        actual=next((p for p in [unit,*[Path(str(unit)+s)for s in ('.gz','.zst','.xz')]]if p.is_file()),None)
        if actual is not None and actual.stat().st_mtime_ns>stamp:
            # Legacy retention changed the gzip file's time. The producer's
            # own completion record distinguishes that from a new lowering.
            completed=unit.parent/'result.json'
            if actual==unit or not completed.is_file()or completed.stat().st_mtime_ns>stamp:return None
    entries=folder/'component-version/entries.json'
    if not entries.is_file():return None
    for row in json.loads(entries.read_text()):
        if not Path(row['object']).is_file():return None
    return dict(saved,stage_outputs_reused=True,previous_records=None)


def repair_binding_outputs(tree,folder,*,jobs=2,dry_run=False):
    """Rebind retained modules after aliasing or interrupted preparation."""
    from importlib import import_module
    from runtime.link.components import Components
    from runtime.link.image_source import prepare_components
    from tools.aot.bind_koperations import TargetBindings,prepare as bind,next_binding_index
    from tools.aot.prepare import prepare as export
    emitted=folder/'component-version'
    entries=json.loads((emitted/'entries.json').read_text())
    origins={}
    for entry in entries:
        origins.setdefault(entry['object'],set()).add(entry.get('load_ir')or entry.get('ir'))
    affected={path for path,inputs in origins.items()if len(inputs)>1}
    unbound={path for path in origins if Path(path).parent.parent==emitted and
             Path(path).parent.name.startswith('component-')}
    affected.update(unbound)
    pending=[entry for entry in entries if entry['object']in affected]
    result=dict(aliased_objects=sorted(affected-unbound),unbound_objects=sorted(unbound),rebound_entries=len(pending),
        rebound_modules=len({entry.get('load_ir')or entry.get('ir')for entry in pending}),
        image_compilation=dict(CC=0,LD=0,AR=0),Source_frontends=0,guest=False)
    if dry_run:return dict(result,dry_run=True)
    if not pending:return dict(result,reused=True)
    producer=import_module('experiments.usecases.component-composition.prepare')
    previous=producer.preserve_producer_records(folder,names=('component-version',))
    compiler=tree/'compiler'
    bindings=TargetBindings(tree/'inputs/aot.vmlinux',census=compiler/'census-unit',ids=compiler/'koperation-ids')
    bind(pending,bindings,emitted,codegen=compiler/'bpf-codegen',jobs=jobs,
        source_invariants=False,bind_pools=True,retain_load_ir=True,index_offset=next_binding_index(entries,emitted))
    rebound=json.loads((emitted/'entries.json').read_text())
    replacements={(row['component_id'],row['program'],row['target']):row for row in rebound}
    merged=[replacements.get((row['component_id'],row['program'],row['target']),row)for row in entries]
    prepare_components(Components.open(emitted/'catalog.json'),merged,
        json.loads((emitted/'native.json').read_text()),emitted,native_image=tree/'inputs/native.vmlinux')
    export(emitted,emitted/'export')
    result.update(previous_records=str(previous)if previous else None)
    production=folder/'production-result.json'
    if production.exists():
        completed=json.loads(production.read_text())
        completed.update(compiled_entries=len(merged),
            producer_failures=len(json.loads((emitted/'producer-failures.json').read_text())),
            binding_outputs_recovered=True)
        write_if_changed(production,json.dumps(completed,indent=2)+'\n')
    (folder/'binding-alias-repair.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def produce_stage(tree,plan,out,number,entries_path,*,jobs=2,dry_run=False,
                  native_formals=None,native_pointer_fields=None,reuse_source_units=False,
                  native_unit_library=None,component_catalog=None,storage_owners=(),retry_failures=False,
                  refreshed_members=(),coalesce_version=False):
    """Use the existing Source, composition, emission and target-binding paths."""
    from importlib import import_module
    from runtime.link.components import Components
    from runtime.link.image_source import compile_components
    producer=import_module('experiments.usecases.component-composition.prepare')
    projection=out/('stage-'+str(number).zfill(2))/'projection.json'
    record=json.loads(projection.read_text())
    if reuse_source_units and not refreshed_members:
        reused=reusable_stage_outputs(tree,projection.parent,plan,entries_path)
        if reused is not None and(not coalesce_version or reused.get('coalesced_version')):return reused
    versions={r['commit']:r for r in csv.DictReader(plan.open())}
    changed=set()
    for identity in record.get('applied_runtime_stages',[]):
        changed.update(name.rsplit(':',1)[-1]for name in versions[identity].get('functions','').split(';')if name)
    intended=next(r for r in versions.values()if int(r['order'])==number)
    changed.update(name.rsplit(':',1)[-1]for name in intended.get('functions','').split(';')if name)
    if component_catalog is not None:
        sources=producer.subsystem_sources(tree,['/'+path.lstrip('/')for path in record['source_inputs']])
        changed.update(name for path,names in sources.items()if path in record['source_inputs']for name in names)
        all_holders=Components.open(component_catalog)
        groups=all_holders.list()
    else:
        originals=json.loads(entries_path.read_text())
        all_holders=Components.from_entries(originals)
        groups=[g for g in all_holders.list()if changed.intersection(g['members'])]
    represented={name for g in groups for name in g['members']}
    holder_source=component_catalog if component_catalog is not None else entries_path
    catalog=Components(dict(components=groups,source=str(holder_source),
        scope=all_holders.catalog.get('scope','Compiler-discovered selected component catalog')))
    result=dict(research_questions=['RQ2'],stage=number,commit=record['commit'],
        prefix_complete=record.get('candidate_is_complete_prefix',False),
        intended_projection_status=record.get('status'),retained_holder_source=str(holder_source),
        holder_selection='explicit compiler catalog'if component_catalog is not None else'changed members in retained entries',
        selected_components=len(groups),changed_functions=sorted(changed),
        changed_functions_without_retained_holder=sorted(changed-represented),
        native_formals=str(native_formals)if native_formals else None,
        native_pointer_fields=str(native_pointer_fields)if native_pointer_fields else None,
        native_unit_library=str(native_unit_library)if native_unit_library else None,
        source_units_reused=reuse_source_units,
        image_CC=0,image_LD=0,image_AR=0,guest=0)
    if dry_run:return result
    destination=projection.parent/'producer'
    destination.mkdir(exist_ok=True)
    previous=None
    if reuse_source_units:
        retained_result=projection.parent/'production-result.json'
        retained_units=json.loads(retained_result.read_text()).get('source_units')if retained_result.exists()else None
        units=Path(retained_units)if retained_units else destination/'candidate-units.tsv'
        # Explicit closed-input retention may have changed the representation
        # of these exact compiled units. Decode them; never rerun their C
        # frontend or apply the Native ABI adaptation a second time.
        from tools.aot.outputs import restore_retained
        if not units.exists():
            restore_retained([units],destination/'restored-unit-index',jobs=jobs)
        library=out/'native-unit-input-control/native-unit-inputs/units.tsv'
        if library.exists():
            with library.open()as stream:
                providers={row['function']:row['unit']for row in csv.DictReader(stream,delimiter='\t')}
            with units.open()as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
            repaired=[]
            for row in rows:
                old=Path(row['unit']);replacement=providers.get(row['function'])
                if replacement and replacement!=str(old) and old.is_relative_to(tree/'units') and not old.exists()and not any(
                    Path(str(old)+suffix).exists()for suffix in ('.xz','.zst','.gz')):
                    repaired.append(dict(function=row['function'],previous=str(old),unit=replacement))
                    row['unit']=replacement
            if repaired:
                with units.open('w',newline='')as stream:
                    writer=csv.DictWriter(stream,['function','unit'],delimiter='\t',lineterminator='\n')
                    writer.writeheader();writer.writerows(rows)
                result['provider_path_repairs']=repaired
    else:
        units=producer.release_units(tree,None,[record['commit']],destination,jobs=jobs,
            retain_intermediates=True,native_entry_abi=True,source_projection=projection,
            native_formals=native_formals,native_pointer_fields=native_pointer_fields)
    if native_unit_library is not None:
        with Path(native_unit_library).open() as stream:
            providers={row['function']:row['unit']for row in csv.DictReader(stream,delimiter='\t')}
        with units.open() as stream:
            candidate={row['function']:row['unit']for row in csv.DictReader(stream,delimiter='\t')}
        selection=json.loads((destination/'release-selection.json').read_text())
        # Keep every proposed body, including missing-output placeholders.
        # Only unchanged providers come from the explicitly supplied pool.
        for row in selection['producer_results']:
            providers[row['function']]=candidate[row['function']]
        units=destination/'native-library-units.tsv'
        with units.open('w',newline='') as stream:
            writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
            writer.writerow(['function','unit']);writer.writerows(sorted(providers.items()))
    if storage_owners:
        catalog=catalog.with_source_storage(units,storage_owners)
        result['source_storage_owners']=list(storage_owners)
    catalog=catalog.with_source_providers(units,tree/'inputs/native-callable-symbols.txt',
                                         projection.parent/'component-version')
    if coalesce_version:
        with units.open()as stream:available={row['function']for row in csv.DictReader(stream,delimiter='\t')}
        catalog=catalog.coalesced('source-version:'+record['commit'],source_members=changed&available)
        result['coalesced_version']=True
        result['selected_components']=len(catalog.list())
    compiler=tree/'compiler';emitted=projection.parent/'component-version'
    previous_entries=json.loads((emitted/'entries.json').read_text())if (emitted/'entries.json').exists()else[]
    pending=None;retained=[]
    if retry_failures:
        from runtime.link.image_source import retry_inputs
        pending,retained,_=retry_inputs(catalog,emitted,changed_members=refreshed_members)
    if reuse_source_units:
        required={name for group in catalog.list()if pending is None or group['id']in pending
                  for name in group['members']}
        with units.open()as stream:
            packed=sorted({Path(row['unit'])for row in csv.DictReader(stream,delimiter='\t')
                if row['function']in required and not Path(row['unit']).exists()
                and any(Path(row['unit']+suffix).is_file()for suffix in ('.xz','.zst','.gz'))})
        if packed:
            restored=restore_retained(packed,destination/'restored-source-units',jobs=jobs)
            result['restored_source_units']=restored['files']
    replaced=[]
    if (emitted/'catalog.json').exists():
        old_groups=Components.open(emitted/'catalog.json').list()
        ordinals=sorted({i for i,group in enumerate(old_groups)if pending is None or group['id']in pending}|
                        {i for i,group in enumerate(catalog.list())if pending is None or group['id']in pending})
        for ordinal in ordinals:
            for directory in (emitted/f'component-{ordinal}',emitted/'source'/f'component-{ordinal}'):
                replaced.extend(producer.current_producer_outputs(directory))
        if (emitted/'entries.json').exists():
            for entry in json.loads((emitted/'entries.json').read_text()):
                if pending is not None and entry['component_id']not in pending:continue
                for field in ('object','ir','load_ir'):
                    if entry.get(field):
                        path=Path(entry[field])
                        if path.is_file()and not path.is_symlink():replaced.append(path)
    previous=producer.preserve_producer_records(projection.parent,
        names=('producer','component-version'),extra_paths=replaced)
    entries,native=compile_components(catalog,None,emitted,units=units,
        linker=compiler/'linker',jobs=jobs,driver=compiler/'driver',codegen=compiler/'bpf-codegen',
        packager=compiler/'native-component',native_image=tree/'inputs/native.vmlinux',
        environment={'EBPFOS_TYPE_BTF':str(tree/'inputs/native.vmlinux')},
        codegen_options=(),continue_failures=True,retain_intermediates=True,retain_load_ir=True,
        retry_failures=retry_failures,retry_members=refreshed_members)
    to_bind=entries if pending is None else[row for row in entries if row['component_id']in pending]
    if to_bind:
        from tools.aot.bind_koperations import TargetBindings,prepare as bind,next_binding_index
        bindings=TargetBindings(tree/'inputs/aot.vmlinux',census=compiler/'census-unit',ids=compiler/'koperation-ids')
        offset=next_binding_index(retained+previous_entries,emitted)
        bind(to_bind,bindings,emitted,codegen=compiler/'bpf-codegen',jobs=jobs,
             source_invariants=False,bind_pools=True,retain_load_ir=True,index_offset=offset)
        entries=json.loads((emitted/'entries.json').read_text())
        if pending is not None:
            from runtime.link.image_source import prepare_components
            from tools.aot.prepare import prepare as export
            order={group['id']:index for index,group in enumerate(catalog.list())}
            entries=sorted(retained+entries,key=lambda row:order[row['component_id']])
            prepare_components(catalog,entries,native,emitted)
            export(emitted,emitted/'export')
    failures=json.loads((emitted/'producer-failures.json').read_text())
    result.update(compiled_entries=len(entries),native_backend_exceptions=len(native),
        producer_failures=len(failures),package=str(emitted/'files.json')if entries else None,
        source_units=str(units),previous_records=str(previous)if previous else None,
        unresolved_runtime_stages=record.get('unresolved_runtime_stages',[]),
        scope='Actual selected-holder production; prefix gaps and unrepresented holders remain explicit. No verifier verdict or runtime success inferred.')
    write_if_changed(projection.parent/'production-result.json',json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree',type=Path,required=True)
    parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--lower-stage',type=int,help='lower one retained proposal through the existing shared Source producer')
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--snapshot-ref',help='retain exact changed-file branch text instead of applying a partial patch prefix')
    parser.add_argument('--snapshot-repository',help='public GitHub repository for the pinned source snapshot')
    parser.add_argument('--adapt-projection',type=Path,help='retained source projection to port through an input-only patch')
    parser.add_argument('--input-port',type=Path,help='JSON manifest of flat input names and the retained patch')
    parser.add_argument('--rebase-projection',type=Path,help='merge a retained series delta into frozen component source inputs')
    parser.add_argument('--base-projection',type=Path,help='changed-file snapshot at the series merge base')
    parser.add_argument('--produce-stage',type=int,help='produce an update through the existing shared component pipeline')
    parser.add_argument('--catalog-entries',type=Path,help='retained entries supplying actual holder membership and binding records')
    parser.add_argument('--component-catalog',type=Path,help='use every holder in an explicit compiler-discovered selection instead of reconstructing holders from entries')
    parser.add_argument('--native-formals',type=Path,help='existing frozen Native unused-formal facts for component Source adaptation')
    parser.add_argument('--native-pointer-fields',type=Path,help='existing frozen Native pointer-field call facts for component Source adaptation')
    parser.add_argument('--reuse-source-units',action='store_true',help='compose retained candidate units again without a Source frontend')
    parser.add_argument('--retry-failures',action='store_true',help='recompose only retained producer failures and preserve successful bound entries')
    parser.add_argument('--storage-owner',action='append',default=[],help='source owner whose selected holders share one component data instance')
    parser.add_argument('--native-unit-library',type=Path,help='explicit Native ABI unchanged-provider TSV; proposed bodies keep their own units')
    args=parser.parse_args()
    if args.rebase_projection:
        print(json.dumps(rebase_source_projection(args.tree.resolve(),args.rebase_projection.resolve(),
            args.base_projection.resolve(),args.out.resolve(),jobs=args.jobs,dry_run=args.dry_run)))
        return
    if args.produce_stage is not None:
        print(json.dumps(produce_stage(args.tree.resolve(),args.plan.resolve(),args.out.resolve(),
            args.produce_stage,args.catalog_entries.resolve()if args.catalog_entries else None,jobs=args.jobs,dry_run=args.dry_run,
            native_formals=args.native_formals,native_pointer_fields=args.native_pointer_fields,
            reuse_source_units=args.reuse_source_units,native_unit_library=args.native_unit_library,
            component_catalog=args.component_catalog,storage_owners=args.storage_owner,retry_failures=args.retry_failures)))
        return
    if args.adapt_projection:
        print(json.dumps(adapt_source_projection(args.tree.resolve(),args.adapt_projection.resolve(),
            args.input_port.resolve(),args.out.resolve(),dry_run=args.dry_run)))
        return
    if args.snapshot_ref:
        print(json.dumps(source_snapshot(args.tree.resolve(),args.plan.resolve(),args.out.resolve(),
            args.snapshot_repository,args.snapshot_ref,jobs=args.jobs,dry_run=args.dry_run)))
        return
    if args.lower_stage is not None:
        from importlib import import_module
        producer=import_module('experiments.usecases.component-composition.prepare')
        projection=args.out.resolve()/('stage-'+str(args.lower_stage).zfill(2))/'projection.json'
        record=json.loads(projection.read_text());destination=projection.parent/'producer'
        sources=producer.subsystem_sources(args.tree,['/'+path.lstrip('/')for path in record['source_inputs']])
        sources={path:names for path,names in sources.items()if path in record['source_inputs']}
        result=dict(stage=args.lower_stage,commit=record['commit'],source_projection=str(projection),
                    translation_units={path:len(names)for path,names in sources.items()},
                    source_functions=sum(map(len,sources.values())),jobs=args.jobs,image_build=False,guest=False,
                    prefix_complete=record.get('candidate_is_complete_prefix',False))
        if not args.dry_run:
            destination.mkdir(exist_ok=True)
            previous=producer.preserve_producer_records(destination)
            units=producer.release_units(args.tree.resolve(),None,[record['commit']],destination,jobs=args.jobs,
                retain_intermediates=True,native_entry_abi=True,source_projection=projection)
            result.update(units=str(units),selection=str(destination/'release-selection.json'),
                          previous_records=str(previous)if previous else None)
            write_if_changed(destination/'result.json',json.dumps(result,indent=2)+'\n')
        print(json.dumps(result));return
    result=project_stream(args.tree.resolve(),args.plan.resolve(),args.out.resolve(),dry_run=args.dry_run)
    if not args.dry_run:write_if_changed(args.out/'summary.json',json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
