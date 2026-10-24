"""Select existing compiler checks for a changed source body."""

CHECK_PASSES = {
    'ebpfos-checked-null-uses', 'ebpfos-checked-loop-backedges',
    'ebpfos-checked-global-words', 'ebpfos-checked-percpu-arrays',
}


def checked_stages(planned, mode, function):
    """Keep source proofs first; scope fallback checks to the requested root.

    None preserves the older Python caller interface. Explicit direct mode
    disables fallback checks, including those reached inside other passes.
    Metadata travels with the IR into ordinary entry preparation.
    """
    if mode is None:
        return planned
    if mode not in ('direct', 'checked'):
        raise ValueError('unknown source compile mode: ' + str(mode))
    if not function or any(c in function for c in '<>,()\n\r'):
        raise ValueError('function name cannot be represented in a compiler pass')
    name = function if mode == 'checked' else ''
    stages = [('check-scope', ['null-checks'], 'ebpfos-check-scope<' + name + '>,verify')]
    for label, plugins, pipeline in planned:
        if mode == 'direct':
            pipeline = ','.join(p for p in pipeline.split(',') if p not in CHECK_PASSES)
        stages.append((label, plugins, pipeline))
    return stages
