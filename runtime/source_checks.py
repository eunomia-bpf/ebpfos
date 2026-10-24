"""Select existing compiler checks for a changed source body."""

CHECK_PASSES = {
    'ebpfos-checked-null-uses', 'ebpfos-checked-loop-backedges',
    'ebpfos-checked-global-words', 'ebpfos-checked-percpu-arrays',
}


def source_mode(row, requested):
    return 'direct' if row.get('unchanged_provider') else requested


def checked_stages(planned, mode, function):
    """Keep source proofs first; scope fallback checks to the requested root.

    None preserves the older Python caller interface. Explicit direct mode
    disables fallback checks, including those reached inside other passes.
    Metadata travels with the IR into ordinary entry preparation.
    """
    if mode is None:
        return planned
    if mode not in ('direct', 'checked', 'auto'):
        raise ValueError('unknown source compile mode: ' + str(mode))
    if mode == 'auto':
        mode = 'direct'
    if not function or any(c in function for c in '<>,()\n\r'):
        raise ValueError('function name cannot be represented in a compiler pass')
    name = function if mode == 'checked' else ''
    stages = [('check-scope', ['null-checks'], 'ebpfos-check-scope<' + name + '>,verify')]
    for label, plugins, pipeline in planned:
        if mode == 'direct':
            pipeline = ','.join(p for p in pipeline.split(',') if p not in CHECK_PASSES)
        stages.append((label, plugins, pipeline))
    return stages


def needs_checked_retry(row):
    """Retry a real program rejection, never a missing/incomplete measurement."""
    verdict = row.get('verdict', {})
    return (not row.get('unchanged_provider', False) and row.get('ready', False) and
            verdict.get('verification') == 'verifier_failure' and
            verdict.get('stock_verifier_attempted', False) and
            not verdict.get('admitted', False))


def retry_source(row):
    """Keep source selection, dropping artifacts and verdicts of the failed arm."""
    outputs = {'ready', 'stage', 'diagnostic', 'terminal', 'object', 'fields',
               'elf_sha256', 'authority_sha256', 'verdict', 'load_index',
               'native_dependency_ir', 'compile_mode', 'checked_functions',
               'requested_compile_mode', 'direct_verdict', 'checked_retry'}
    return {key: value for key, value in row.items() if key not in outputs}
