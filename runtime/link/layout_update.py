"""Prepare requested layouts in CO-RE, side-field, then owned-epoch order."""
import json
from pathlib import Path
import subprocess


def prepare(versions, *, work, tools=None, epoch=None, migration_tool=None):
    """Return source IR and, if needed, one publication's epoch callbacks.

    Each version supplies its component and original/new compiler IR. An explicit
    types map selects source/target names; omitting it discovers changed retained
    named structs from matching old/new BTF. New or removed names need explicit
    correspondences from the supplied migration reports, or explicit mode.
    The modules must contain exactly the source scope intended for that version.
    epoch.meaning_changes explicitly requests conversion for types whose field
    meanings change, including unchanged BTF layouts. BTF cannot infer meaning.
    All affected source users
    must be supplied. An epoch additionally needs the existing original-source
    ownership/publication plan and complete, disjoint population adapters.
    With epoch.sources, the catalog, inventory and configured source user
    documents derive the publication for the compiler's changed types instead
    of accepting a supplied plan or manually declared lifetime users.
    Compile the returned IR in its selected tier and publish it with the returned
    callbacks in one ComponentEpoch. This prepares no binding or selection rule.
    """
    from runtime.link.component_version import ComponentVersion, ROOT
    work=Path(work).resolve();work.mkdir(parents=True,exist_ok=True)
    ids=[v['component']['id']for v in versions]
    meaning=epoch.get('meaning_changes',[])if epoch is not None else []
    meaning=set(meaning)
    automatic=any('types'not in v for v in versions)
    correspondences={}
    if automatic and epoch:
        for population in epoch['populations']:
            layout=population['layout']
            if isinstance(layout,(str,Path)):layout=json.loads(Path(layout).read_text())
            name,target=layout['old_type'],layout['new_type']
            correspondences[name]=target
    if tools is None:
        tools=work/'tools'
        subprocess.run(['python3',ROOT/'tools/compiler.py','migrate','build-layout-fields',tools],check=True)
    tools=Path(tools).resolve()
    object_tool=tools/'object-fields'
    if any(v.get('object_fields')for v in versions)and not object_tool.is_file():
        # Supplied/frozen tool directories are inputs, never build into them.
        object_tool=work/'object-fields'
        subprocess.run(['python3',ROOT/'tools/compiler.py','migrate',
                        'build-object-fields',object_tool],check=True)
    receipt=dict(status='preparing',strategy=None,versions=[],attempts=[])
    def save():
        (work/'layout-update.json').write_text(json.dumps(receipt,indent=2)+'\n')
    changes={};requires_epoch=bool(meaning)
    for index,version in enumerate(versions):
        folder=work/str(index);folder.mkdir(exist_ok=True)
        def source_input(value,label):
            if not isinstance(value,dict):return Path(value).resolve()
            import gzip
            from zipfile import ZipFile
            with ZipFile(value['archive'])as saved:data=saved.read(value['member'])
            if value['member'].endswith('.gz'):data=gzip.decompress(data)
            path=folder/(label+'.bc');path.write_bytes(data)
            (folder/(label+'-input.json')).write_text(json.dumps(value,indent=2)+'\n')
            return path
        reference=source_input(version['original_ir'],'original-input')
        source=source_input(version['new_ir'],'candidate-input')
        packed=[path for path in [reference,source]if not path.exists()and any(
            Path(str(path)+suffix).is_file()for suffix in ('.gz','.zst','.xz'))]
        if packed:
            from tools.aot.outputs import restore_retained
            import os
            restore_retained(packed,folder/'source-restoration',jobs=os.cpu_count()or 1)
        discover='types'not in version
        requested=correspondences if discover else version['types']
        report=folder/'types.json'
        btf=[]
        if version.get('old_btf')or version.get('new_btf'):
            btf=['--btf',Path(version['old_btf']).resolve(),Path(version['new_btf']).resolve()]
        subprocess.run([tools/'layout-types',reference,source,report,
                        *(a+'='+b for a,b in sorted(requested.items())),*(['--discover']if discover else[]),*btf],check=True)
        types=json.loads(report.read_text())['types']
        for record in types:
            if record['type']in meaning:
                # A layout hash says nothing about a field's meaning. Offset
                # relocation and side storage cannot implement a declared
                # semantic conversion, even when every byte layout is equal.
                record.update(layout_strategy=record['strategy'],strategy='epoch',
                              reason='declared meaning change requires migration')
        changed={t['type']:t for t in types if t['strategy']!='unchanged'}
        for name,record in changed.items():
            changes[name]=record
        if not changed:
            # Layout preparation has no work for this source scope. In
            # particular, Native/opaque holders need no BPF-only field pass.
            receipt['versions'].append(dict(component=ids[index],ir=str(source),
                source_ir=str(source),types=types))
            continue
        current=source;handled=set();complete=True
        # A stream can request the same record family across versions. An
        # unchanged record keeps its original view and needs no side service.
        objects={name:description for name,description in version.get('object_fields',{}).items()
                 if name in changed}
        descriptions=[]
        if objects:
            # Owner-slot lowering first relocates offset-only records in place.
            # Added fields use the supplied lookup or a cached side view,
            # including Native IR.
            # Other changed types can use the static field passes after this
            # one. Each pass retains the preceding physical views in its IR.
            complete=set(objects)<=set(changed)and all(
                changed[n]['strategy']in ['core','side']and n==changed[n]['target_type']for n in objects)and all(
                t['strategy']in ['core','side']for t in changed.values())
            if not complete:
                receipt['attempts'].append(dict(component=ids[index],stage='object-fields',
                    report=dict(status='inapplicable',reason='owner descriptors need offset-only or added-field types; meaning or representation changes need migration')))
            else:
                for name,description in sorted(objects.items()):
                    target=folder/('object-'+str(len(descriptions)))
                    try:
                        detail=ComponentVersion.prepare_object_fields(reference,current,
                            owner=description.get('owner',''),data_field=description.get('data_field',''),
                            state=name,initializer=description['initializer'],
                            defaults=description['defaults'],work=target,tool=object_tool,
                            lookup=description.get('lookup'),side_map=description.get('map'),
                            map_entries=description.get('map_entries',0),
                            releases=description.get('releases'))
                    except subprocess.CalledProcessError as error:
                        report=target/'object-fields.json'
                        detail=json.loads(report.read_text())if report.exists()else{}
                        receipt['attempts'].append(dict(component=ids[index],stage='object-fields',rc=error.returncode,report=detail))
                        if error.returncode!=1 or detail.get('status')!='unsupported':raise
                        complete=False;current=source;break
                    descriptions.append(detail);current=Path(detail['ir'])
                    receipt['attempts'].append(dict(component=ids[index],stage='object-fields',rc=0,report=detail))
            handled.update(objects if complete else [])
            if not complete or set(changed)<=handled:
                requires_epoch|=not complete
                receipt['versions'].append(dict(component=ids[index],ir=str(current),
                    source_ir=str(source),types=types,object_fields=descriptions if complete else[]))
                save();continue
        for name,key in [('core-fields','relocations'),('side-fields','storage')]:
            if any(t['strategy']=='epoch'for t in changed.values()):
                # Representation changes, removals and renamed records cannot
                # satisfy either earlier alternative, regardless of accesses.
                receipt['attempts'].append(dict(component=ids[index],stage=name,
                    report=dict(status='inapplicable',reason='requested meaning or representation needs migration')))
                complete=False
                continue
            output=folder/(name+'.bc');report=folder/(name+'.json')
            command=list(map(str,[tools/name,reference,current,output,report]))
            result=subprocess.run(command,capture_output=True,text=True)
            (folder/(name+'.stdout')).write_text(result.stdout)
            (folder/(name+'.stderr')).write_text(result.stderr)
            detail=json.loads(report.read_text())if report.exists()else{}
            receipt['attempts'].append(dict(component=ids[index],stage=name,rc=result.returncode,report=detail))
            save()
            if result.returncode:
                if result.returncode!=1 or detail.get('status')!='unsupported':
                    result.check_returncode()
                complete=False
                # Side fields cannot consume a partial CO-RE rewrite. Try the
                # original candidate, retaining the earlier refusal. Its success
                # alone cannot discharge that refused source contract.
                current=source
            else:
                current=output
                handled.update(row['type']for row in detail[key])
        # Empty transformation reports do not establish layout compatibility.
        # In particular, same-offset representation changes can be silent no-ops
        # in the offset/addition passes and must still reach the epoch.
        complete&=set(changed)<=handled and all(t['strategy']in ['core','side']for t in changed.values())
        requires_epoch|=not complete
        prepared=dict(component=ids[index],ir=str(current),source_ir=str(source),types=types)
        if objects:prepared['object_fields']=descriptions if complete else []
        receipt['versions'].append(prepared)
    if not requires_epoch:
        receipt.update(status='prepared',strategy='fields');save();return receipt
    if epoch is None:
        # Retain the compiler's actual unsupported result when no epoch was
        # supplied, instead of losing its diagnostic in a NoneType exception.
        receipt.update(status='unsupported',strategy=None);save();return receipt
    if 'sources' in epoch:
        from runtime.link.layout_users import epoch_publication
        try:
            plan=epoch_publication(epoch['sources'],sorted(changes))
        except ValueError as error:
            refuse(str(error))
    else:
        plan=epoch['plan']
        if isinstance(plan,(str,Path)):plan=json.loads(Path(plan).read_text())
    populations=[]
    for population in epoch['populations']:
        layout=population['layout']
        if isinstance(layout,(str,Path)):layout=json.loads(Path(layout).read_text())
        record=changes.get(population['type'])
        populations.append(dict(population,layout=layout))
    try:
        callbacks=ComponentVersion.build_owned_epoch(plan,populations,forward=epoch['forward'],reverse=epoch['reverse'],
            work=work/'epoch',out=work/'callbacks',tool=migration_tool)
    except ValueError as error:
        refuse(str(error))
    # Migration changes the physical layout. Discard every tentative relocation
    # to the old allocation, even in components whose earlier attempts succeeded.
    for version in receipt['versions']:
        version['ir']=version['source_ir']
        # The initializer belongs to the discarded physical side view. An
        # epoch uses the candidate's real layout, including added fields.
        version.pop('object_fields',None)
    receipt.update(status='prepared',strategy='epoch',publication=plan,
                   callbacks={k:str(v)for k,v in callbacks.items()})
    save();return receipt


def main():
    """Run the existing layout preparation API from a committed JSON input."""
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--tools',type=Path)
    args=parser.parse_args()
    config=json.loads(args.config.read_text())
    result=prepare(config['versions'],work=args.work,tools=args.tools,
                   epoch=config.get('epoch'),migration_tool=config.get('migration_tool'))
    print(json.dumps(dict(status=result['status'],strategy=result.get('strategy'),
                         report=str(args.work.resolve()/'layout-update.json'))))
    return 0 if result['status']=='prepared' else 1


if __name__=='__main__':
    raise SystemExit(main())
