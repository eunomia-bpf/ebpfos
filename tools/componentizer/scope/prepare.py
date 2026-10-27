"""Compile approved verifier scopes at the measured image stage.

LLVM transformations stay in the C++ compiler. This module only invokes it
and returns its source and native-interface artifacts to compiler drivers.
"""
import csv
import gzip
import json
from pathlib import Path


def prepare_c(source, source_btf, image_btf, tool, out, command):
    source, out = Path(source), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    compiled = out/'C-source.bc'
    native = out/'C-native.bc'
    report = out/'C.json'
    # The C++ compiler emits bitcode only when it transforms a call. A later
    # source with no eligible call must never reuse an earlier source's output.
    for path in (compiled, native, Path(str(native)+'.def'), report):
        path.unlink(missing_ok=True)
    command('verifier-scope-C', [tool, source, source_btf, compiled, native,
                                  report, image_btf])
    result = json.loads(report.read_text())
    changed = bool(result['changed_calls'])
    return dict(source=compiled if changed else source,
                native=native if changed else None,
                registrations=Path(str(native)+'.def') if changed else None,
                report=report, options=['C'], changed_calls=result['changed_calls'])


def validate_options(args):
    """C needs source preparation and a module for its real native imports."""
    options = getattr(args, 'verifier_scope', [])
    module = getattr(args, 'scope_native_module', None)
    if not options:
        if module is not None:
            raise ValueError('--scope-native-module requires --verifier-scope C')
        return
    if not set(options) <= {'A', 'B', 'C', 'D'}:
        raise ValueError('only the measured A-D rules are available here')
    if 'C' in options:
        if getattr(args, 'compiler_snapshot', None):
            raise ValueError('C requires the current compiler: historical snapshots lack the measured native scalar return ABI repair')
        if not getattr(args, 'kernel_build', None) or module is None:
            raise ValueError('C requires --kernel-build and --scope-native-module')
        if not Path(module).is_file():
            raise FileNotFoundError(module)
    elif module is not None:
        raise ValueError('--scope-native-module requires --verifier-scope C')


def stage_native_module(run, fs):
    """An unavailable native interface prevents the entire verification load."""
    module = Path(run)/'scope-native.ko.gz'
    if not module.is_file():
        return ''
    (Path(fs)/'scope-native.ko').write_bytes(gzip.decompress(module.read_bytes()))
    return ('if ! /bin/busybox insmod /scope-native.ko; then\n'
            '  echo WK_SCOPE_NATIVE_MODULE_FAILED\n'
            '  /bin/busybox poweroff -f\n'
            '  exit 1\n'
            'fi\n')


def mark_native_interfaces(path, interfaces):
    """Keep generated open imports distinct from missing compiled callees.

    The C++ pass supplies these interface names and source prototypes. The
    ordinary module loader and verifier still check every actual import.
    """
    path = Path(path)
    with path.open() as stream:
        reader = csv.DictReader(stream, delimiter='\t')
        fields = reader.fieldnames
        rows = list(reader)
    for row in rows:
        calls = set(filter(None, row['callees'].split(',')))
        native = set(filter(None, row['native_callees'].split(',')))
        row['native_callees'] = ','.join(sorted(native | (calls & set(interfaces))))
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def direct_stages(planned):
    """Scope narrowing never inserts the retired fallback checks."""
    from runtime.link.source_checks import checked_stages
    return checked_stages([stage for stage in planned if stage[0] != 'check-scope'],
                          'direct', 'whole_image')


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
        if derived:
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
