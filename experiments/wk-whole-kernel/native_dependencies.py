"""Account for actual compiler-marked native kfunc edges, per caller."""


def ebpf_callees(record):
    native = set(filter(None, record.get('native_callees', '').split(',')))
    return tuple(name for name in record['callees'].split(',') if name and name not in native)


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
