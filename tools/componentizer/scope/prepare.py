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
    if set(options) != {'C'}:
        raise ValueError('only the measured C source rule is available here')
    if not getattr(args, 'kernel_build', None) or module is None:
        raise ValueError('C requires --kernel-build and --scope-native-module')
    if not Path(module).is_file():
        raise FileNotFoundError(module)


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
