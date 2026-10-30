"""Account for actual compiler-marked native kfunc edges, per caller."""


def ebpf_callees(record):
    native = set(filter(None, record.get('native_callees', '').split(',')))
    return tuple(name for name in record['callees'].split(',') if name and name not in native)


def available_compiled_members(root, graph, rows, required=None):
    """Stop at unavailable bodies; never link their unrelated descendants."""
    pending, members = [root], set()
    while pending:
        name = pending.pop()
        if name in members or name not in graph:
            continue
        record = rows.get(int(graph[name]['id']))
        if not record or not record.get('compiled'):
            continue
        members.add(name)
        edges = ebpf_callees(graph[name])
        if required is not None:
            actual = required(name)
            edges = (target for target in edges if target in actual)
        pending.extend(edges)
    return members
