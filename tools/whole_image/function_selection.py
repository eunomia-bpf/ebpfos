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
    if json.loads(json.dumps(runner.stages(build,None,None)))!=identity['lowering_stages']:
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
        compiler_and_context_matched=True,canonical_inputs_copied=0)).encode())
    return target
