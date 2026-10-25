"""Select diagnostic roots with their real eBPF callee closure."""
def select(original, inventory, names):
    from collections import deque
    requested=set(names)
    graph={row['function']:row for row in inventory}
    absent=requested-graph.keys()
    if absent:
        raise ValueError('requested roots absent from prepared image: '+', '.join(sorted(absent)))
    pending=deque(sorted(requested));members=set()
    while pending:
        name=pending.popleft()
        if name in members or name not in graph:continue
        members.add(name);row=graph[name]
        native=set(filter(None,row.get('native_callees','').split(',')))
        pending.extend(target for target in row['callees'].split(',')if target and target not in native)
    return ([row for row in original if row['function']in requested],
            [row for row in inventory if row['function']in members])


def extraction_ranges(inventory, window):
    ids=[int(row['id'])for row in inventory]
    if ids!=list(range(len(ids))):
        # Keep the whole-image reader's bounded LLVMContext lifetime even
        # when a diagnostic selects IDs spread over the entire inventory.
        windows={}
        for index in ids:windows.setdefault(index//window*window,[]).append(index)
        return [(start,window,','.join(map(str,members)))for start,members in sorted(windows.items())]
    return [(start,window,None)for start in range(0,len(ids),window)]


def compile_native_selection(runner,build,raw,prepared,original,inventory,jobs):
    """Compile roots first, then every real callee left by their checked imports.

    Only the existing NativeSet compiler decides which edges became native.
    A failed body needs no descendants to establish its own failure. Missing
    bodies remain explicit and the ordinary linker still refuses them.
    """
    import gzip,json
    graph={r['function']:r for r in inventory}
    requested={r['function']for r in original};needed=set(requested);rows={};missing=set()
    while True:
        completed={r['function']for r in rows.values()}
        pending=needed-completed
        missing.update(pending-graph.keys());pending&=graph.keys()
        if not pending:break
        group=[r for r in inventory if r['function']in pending]
        rows=runner.compile_all(build,raw,prepared,group,jobs,len(group),completed=rows)
        for row in group:
            actual=rows[int(row['id'])]
            if actual.get('native_source_graph'):row.update(actual['native_source_graph'])
            if not actual['compiled']:continue
            native=set(filter(None,row.get('native_callees','').split(',')))
            needed.update(n for n in row.get('callees','').split(',')if n and n not in native)
    selected=[r for r in inventory if r['function']in needed]
    runner.NATIVE_UNITS.update_graph(runner,raw,selected,rows)
    path=raw/'selection.json.gz';selection=json.loads(gzip.decompress(path.read_bytes()))
    selection.update(candidate_closure=selection['compiled_closure'],
        compiled_closure=[r['function']for r in selected],outside_prepared_inventory=sorted(missing),
        scope='selected roots and every actual compiled callee left by checked per-root native imports')
    runner.packed(path,json.dumps(selection).encode())
    print(f'named native selection: {len(requested)} roots; {len(selected)} real body candidates; {len(missing)} callees outside prepared inventory (ordinary linker resolves unit-local bodies or refuses)',flush=True)
    return rows,selected


def restore_prepared(runner,build,raw,prior):
    """Resume exact diagnostic inputs after a killed reader, without relowering.

    Only generated IR is borrowed. Compiler bytes, pass recipe and the complete
    image/source/import context must still match the interrupted run.
    """
    import gzip,json,hashlib
    from pathlib import Path
    prior=Path(prior)
    metadata=json.loads(gzip.decompress((prior/'prepared-image.json.gz').read_bytes()))
    identity=json.loads(gzip.decompress((prior/'identity.json.gz').read_bytes()))
    if metadata['context']!=runner.CACHE.context:
        raise ValueError('prepared diagnostic changed its image/source/import context')
    if any(not(build/name).is_file()or runner.digest(build/name)!=value for name,value in identity['compiler'].items()):
        raise ValueError('prepared diagnostic changed compiler artifacts')
    planned=json.loads(json.dumps(runner.stages(build,None,None)))
    recorded=identity['lowering_stages']
    # This measured historical per-root prelude runs only after extraction;
    # it cannot change the generated whole-image preparation borrowed here.
    prelude=['native-root-import',['types'],'ebpfos-native-set,verify']
    def without_prelude(stages):return stages[1:]if stages and stages[0]==prelude else stages
    if without_prelude(planned)!=without_prelude(recorded):
        raise ValueError('prepared diagnostic changed its lowering recipe')
    target=build/'prepared/linked.bc';target.parent.mkdir(parents=True,exist_ok=True)
    existing=runner.ROOT/'.build/wk-whole-kernel'/prior.name.removeprefix('wk-')/'prepared/linked.bc'
    if existing.is_file()and runner.digest(existing)==metadata['sha256']:
        target.symlink_to(existing.resolve())
    else:
        data=runner.CACHE.read_blob(metadata['sha256'])
        if hashlib.sha256(data).hexdigest()!=metadata['sha256']:raise ValueError('invalid prepared diagnostic IR')
        target.write_bytes(data)
    runner.packed(raw/'prepared-resume.json.gz',json.dumps(dict(prior=str(prior),sha256=metadata['sha256'],
        compiler_and_context_matched=True,body_native_prelude_changed=planned!=recorded,canonical_inputs_copied=0)).encode())
    return target
