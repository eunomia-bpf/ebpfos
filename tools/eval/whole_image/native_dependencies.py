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
        if not record or not record.get('compiled') or record.get('native_entry'):
            continue
        members.add(name)
        edges = ebpf_callees(graph[name])
        if required is not None:
            actual = required(name)
            edges = (target for target in edges if target in actual)
        pending.extend(edges)
    return members


def native_rows(inventory):
    # These are declarations recorded by the NativeSet compiler pass, not
    # compiled or admitted eBPF bodies. They keep the original denominator.
    return {int(record['id']): dict(id=int(record['id']), function=record['function'],
        native_entry=record['native_entry'], compiled=False, admitted=False,
        own_body_verdict='native', verification='native_entry',
        compiler_stage='native_entry', compiler_message='original native body; kfunc call boundary',
        compiler_cause='native_entry: original native body; kfunc call boundary',
        compiler_diagnostic='original native body; kfunc call boundary',
        instructions=None, shared_state_external=True)
        for record in inventory if record.get('native_entry')}
