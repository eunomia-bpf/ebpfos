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
