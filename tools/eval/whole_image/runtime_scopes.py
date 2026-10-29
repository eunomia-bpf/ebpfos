"""Attribute verifier-used options to named functions in each loaded program."""
import re
from collections import defaultdict

try:
    from .subprograms import source_name
except ImportError:
    from subprograms import source_name

USE = re.compile(r"^func#(\d+) relies on verifier option ([A-F]); name='([^']+)'$", re.M)
LEGACY_USE = re.compile(r'^func#(\d+) relies on verifier option ([A-F])(?:\n|$)', re.M)
START = re.compile(r'^Validating (.*?)\(\) func#(\d+)\.\.\.$', re.M)
NATIVE_SCALAR_USE = re.compile(r"^func '([^']+)' relies on verifier option B: native scalar context object \([1248] bytes\)$", re.M)


def record_runtime_scopes(row, raw):
    names = {int(m[2]): source_name(m[1]) for m in START.finditer(raw)}
    uses = defaultdict(set)
    unmapped = set()
    # This source invariant belongs to the native entry whose original store
    # supplies it, rather than the synthetic load-only BPF caller.
    for match in NATIVE_SCALAR_USE.finditer(raw):
        uses[source_name(match[1])].add('B')
    for match in USE.finditer(raw):
        index, option, spelling = int(match[1]), match[2], match[3]
        name = source_name(spelling) if spelling != '<unknown>' else None
        if name is None:
            unmapped.add((index, option))
        else:
            uses[name].add(option)
    for match in LEGACY_USE.finditer(raw):
        index, option = int(match[1]), match[2]
        name = names.get(index)
        if name is None:
            unmapped.add((index, option))
        else:
            uses[name].add(option)
    row['function_verifier_scope_options'] = {name: sorted(options) for name, options in sorted(uses.items())}
    row['scope_runtime_unmapped'] = [dict(subprogram=index, option=option) for index, option in sorted(unmapped)]
    row['scope_own_runtime_options'] = sorted(uses.get(row['function'], ()))
    apply_function_scope(row, function_options(row, uses), bool(unmapped))


def function_options(row, uses):
    members = row.get('scope_unit_members')
    if not isinstance(members, list):
        members = [row['function']]
    return set().union(*(set(uses.get(name, ())) for name in members))


def apply_function_scope(row, options, incomplete=False):
    row['scope_runtime_options'] = sorted(set(options))
    # Keep the compiler part stable when the selected body evidence comes
    # from another load. A caller's use must not be attached to its callee.
    incomplete |= bool(row.get('verifier_log_full'))
    complete = bool(row.get('scope_metadata_complete') and row.get('admitted') and not incomplete)
    if isinstance(row.get('verifier_scope_options'), list):
        base = set(row.setdefault('scope_runtime_base_options', list(row['verifier_scope_options'])))
        if complete:
            base -= {'E', 'F'}
        row['verifier_scope_options'] = sorted(base | set(options))
        row['verifier_tier'] = '+'.join(row['verifier_scope_options']) or 'no_scope_options'
    if row.get('scope_metadata_complete'):
        row['verifier_tier_complete'] = complete
    if incomplete:
        row['verifier_tier_complete'] = False
