"""Compile approved verifier scopes at the measured image stage.

LLVM transformations stay in the C++ compiler. This module only invokes it
and returns its source and scope reports to compiler drivers.
"""
import json
from pathlib import Path


def prepare_c(source, tool, out, command):
    """Preserve source indirect calls as callx."""
    source, out = Path(source), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    compiled, report = out/'C-source.bc', out/'C.json'
    for path in (compiled, report):
        path.unlink(missing_ok=True)
    command('verifier-scope-C', [tool, source, compiled, report])
    result = json.loads(report.read_text())
    return dict(source=compiled, report=report,
                options=['C'], preserved_calls=result['preserved_calls'])


def validate_options(args):
    """Callx needs no generated native interface or target enumeration."""
    options = getattr(args, 'verifier_scope', [])
    if not set(options) <= {'A', 'B', 'C', 'D', 'E', 'F'}:
        raise ValueError('verifier scope options are A-F; E/F are enabled by default')


def direct_stages(planned):
    """Scope narrowing never inserts the retired fallback checks."""
    return [stage for stage in planned if stage[0] != 'check-scope']


def context_records(report, rows):
    """Attach D assumptions while preserving unknown historical scope."""
    seen = set()
    for record in report:
        index = int(record['id'])
        row = rows[index]
        if index in seen or row['function'] != record['function'] or not row['compiled']:
            raise ValueError('scope context record does not match a compiled function')
        seen.add(index)
        preparation = record['preparation_scope_record']
        options = preparation['verifier_scope_options']
        context = ['D'] if record['D_candidate'] else []
        argument_record = preparation.get('scope_argument_contracts') or {}
        argument_options = argument_record.get('options')
        row['verifier_scope_enabled'] = preparation.get('verifier_scope_enabled')
        row['scope_unit_members'] = preparation.get('scope_unit_members')
        row['scope_unit_options'] = preparation.get('scope_unit_options')
        row['scope_argument_options'] = argument_options
        row['scope_argument_status'] = argument_record.get('status', 'unrecorded')
        row['scope_argument_details'] = argument_record.get('arguments')
        row['scope_preparation_options'] = options
        row['scope_preparation_status'] = preparation['scope_record_status']
        row['scope_context_options'] = context
        row['scope_context_sources'] = record['D_context_sources']
        # Partial historical metadata cannot become a fully proven tier.
        row['verifier_tier'] = '+'.join(sorted(set((options or []) + (argument_options or []) + context))) or 'unrecorded'
        row['verifier_tier_complete'] = False
        # A tighter observation can invalidate an earlier derived empty tier.
        # Do not leave that cached value visible to the ordinary tier reader.
        row['verifier_scope_options'] = None
        # This is a new complete emitted-body observation, independent of
        # whether the historical preparation metadata was written.
        derived = ((preparation.get('scope_body_without_narrowing', False)
                    or preparation.get('scope_closed_scalar_candidate', False))
                   and preparation['scope_record_status'] in ('absent', 'recorded')
                   and not options and not argument_options and not context)
        row['scope_derived_options'] = [] if derived else None
        row['scope_derived_basis'] = (
            'scalar_instructions' if preparation.get('scope_body_without_narrowing', False)
            else 'closed_scalar_body') if derived else None
        row['scope_body_stop'] = preparation.get('scope_closed_scalar_stop')
        current = (row['verifier_scope_enabled'] == ['E', 'F']
                   and preparation['scope_record_status'] == 'recorded'
                   and isinstance(options, list)
                   and argument_record.get('status') == 'observed'
                   and isinstance(argument_options, list)
                   and preparation.get('scope_unit_complete') is True)
        row['scope_metadata_complete'] = current
        if current:
            combined = set(options + argument_options + context + (row['scope_unit_options'] or []))
            row['verifier_scope_options'] = sorted(combined)
            row['verifier_tier'] = '+'.join(sorted(combined)) or 'no_scope_options'
            # Actual E/F use is appended by the verifier. Admission, rather
            # than compilation alone, completes this new source record.
            row['verifier_tier_complete'] = False
        if derived and not current:
            row['verifier_scope_options'] = []
            row['verifier_tier'] = 'no_scope_options'
            row['verifier_tier_complete'] = True
    if seen != {index for index, row in rows.items() if row['compiled']}:
        raise ValueError('scope context report omitted compiled functions')


def record_context(build, run, btf, rows, command):
    """Read all emitted units in one compiler process; never rewrite them."""
    build, run = Path(build), Path(run)
    folder = build/'scope-context'
    folder.mkdir(exist_ok=True)
    manifest = folder/'functions.tsv'
    manifest.write_text(''.join(
        f"{index}\t{row['function']}\t{(run/'units'/(str(index)+'.bc.gz')).resolve()}\n"
        for index, row in sorted(rows.items()) if row['compiled']))
    print('recording D context for', sum(row['compiled'] for row in rows.values()),
          'compiled functions', flush=True)
    output = command('verifier-scope-D', [build/'scope-arguments', btf, manifest, 'D', folder])
    records = [json.loads(line) for line in output.splitlines()]
    # D previously had a metadata-writing prototype. Refuse a recurrence:
    # changing serialized input can change register allocation and admission.
    if any(folder.glob('*.bc')):
        raise ValueError('scope D must not rewrite compiled inputs')
    context_records(records, rows)
    return records
