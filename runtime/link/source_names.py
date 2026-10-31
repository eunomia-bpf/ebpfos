"""Resolve a named C cut through its retained Linux archive and Kbuild recipes."""
import shlex
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from tools.componentizer.native_set.compile_original_unit import configured_command, configured_source_root


def missing_source_providers(names, failures):
    """One finite wave from selected callers' unavailable native-call stops.

    These are source requests, not native registrations or admission claims.
    The ordinary archive intake, compiler, full load and ABI join still apply.
    Do not recursively grow a scoped cut while the pipeline is running.
    """
    selected = set(names)
    providers = defaultdict(set)
    for row in failures:
        if row.get('function') not in selected:
            continue
        verdict = row.get('verdict', {})
        if verdict.get('load_verification') == 'admitted':
            continue
        reason = verdict.get('load_verifier_message', '')
        unavailable = re.findall(r"failed to find BTF for extern '([^']+)'", reason)
        unavailable += re.findall(r'calling kernel function (\S+) is not allowed', reason)
        for name in unavailable:
            if name not in selected:
                providers[name].add(row['function'])
    return [dict(function=name, callers=sorted(callers))
            for name, callers in sorted(providers.items())]


def extend_source_manifest(rows, failures, build, source_tree):
    """Retain explicit source versions and IDs while requesting real providers."""
    providers = missing_source_providers([row['function'] for row in rows], failures)
    requests = {row['function']: set(row['callers']) for row in providers}
    # A selected function from a different fix cannot supply an unchanged
    # callee. Keep the linker's refusal and request the actual image version
    # in this next finite wave, rather than borrowing that other edit.
    for failure in failures:
        if failure.get('stage') != 'provider-selection' or failure.get('reason') != 'provider_version_unavailable':
            continue
        callers = [row for row in rows if str(row['id']) == str(failure.get('id'))]
        if len(callers) != 1 or callers[0]['function'] != failure.get('function'):
            continue
        caller = callers[0]
        name = failure['provider']
        available = [row for row in rows if row['function'] == name and
                     row.get('version', '') in ('', caller.get('version', ''))]
        if not available and name != caller['function']:
            requests.setdefault(name, set()).add(caller['function'])
    providers = [dict(function=name, callers=sorted(callers)) for name, callers in sorted(requests.items())]
    result = [dict(row) for row in rows]
    if providers:
        added = source_manifest([row['function'] for row in providers], build, source_tree)
        last = max((int(row['id']) for row in rows), default=0)
        for index, row in enumerate(added, last + 1):
            row['id'] = index
            row['unchanged_provider'] = True
        result.extend(added)
    return result, providers


def resolve_source_manifest(rows, directory):
    """Move a manifest without retargeting relative source or Kbuild inputs."""
    result = [dict(row) for row in rows]
    for row in result:
        for key in ['source', 'source_build']:
            if key in row:
                row[key] = str((Path(directory) / row[key]).resolve())
    return result


def _member_recipe(member, build):
    """Recover one original translation unit, preserving lexical object paths."""
    if member.is_absolute():
        try:
            member = member.relative_to(build)
        except ValueError:
            return None
    command = member.with_name('.' + member.name + '.cmd')
    path = build / command
    if not path.is_file():
        return None
    declaration = next((line.split(':=', 1)[1].strip()
        for line in path.read_text().splitlines()
        if line.startswith('source_') and ':=' in line), None)
    arguments = shlex.split(declaration) if declaration else []
    if len(arguments) != 1:
        return None
    old = Path(arguments[0])
    old = old if old.is_absolute() else build / old
    try:
        argv = configured_command(build, command)
        original = configured_source_root(build, argv)
    except (ValueError, IndexError):
        original = (build / 'source').resolve()
    try:
        return old.resolve().relative_to(original), command, original
    except ValueError:
        return None


def _source_row(relative, command, build, source_tree, available_sources):
    row = dict(source=str(source_tree / relative), module=str(relative.parent),
               source_build=str(build), source_command=str(command))
    available = (Path(row['source']).is_file() if available_sources is None
                 else relative in available_sources)
    if relative.suffix != '.c' or not available:
        row['source_error'] = 'configured C source absent from selected tree'
    return row


def source_manifest(names, build, source_tree, *, nm='llvm-nm-18', available_sources=None,
                    source_identities=None, include_users=False, symbol_text=None):
    """Keep an intake refusal for every name lacking one configured definition.

    The native archive identifies the actual TU, including header definitions.
    Nothing is inferred from a function spelling or a census's source location.
    Only the resulting selected TUs enter compilation. A builder extracting
    source lazily can supply the selected revision's file list for availability.
    ``include_users`` also recovers referring translation units from the image
    archive. These are conservative source candidates, not inferred callees or
    compiler admissions. ``symbol_text`` reuses that same archive scan across
    successive caller waves. Scoped requests may carry ``native_symbol`` in
    their source identity so equal static spellings keep distinct owners.
    """
    build = Path(build).resolve()
    source_tree = Path(source_tree).resolve()
    available_sources = (None if available_sources is None else
                         {Path(path) for path in available_sources})
    requested = list(dict.fromkeys(names))
    source_identities = source_identities or {}
    if not requested:
        raise ValueError('empty function-name list')
    output = symbol_text if symbol_text is not None else subprocess.check_output(
        [str(nm), *([] if include_users else ['--defined-only']),
         '--format=posix', str(build / 'vmlinux.a')], text=True)
    owners = defaultdict(set)
    weak_owners = defaultdict(set)
    public_owners = defaultdict(set)
    users = defaultdict(set)
    member = None
    import_prefix = '__ebpfos_native_import_'
    native_symbols = {name: source_identities.get(name, {}).get('native_symbol', name)
                      for name in requested}
    wanted = set(native_symbols.values()) | {import_prefix+name for name in native_symbols.values()
                               if not name.startswith(import_prefix)}
    wanted.update(row['source_function'] for name,row in source_identities.items()
                  if name in requested)
    for line in output.splitlines():
        if line.endswith('.o:'):
            member = Path(line[:-1])
            continue
        fields = line.split()
        if not member or len(fields) < 2 or fields[0] not in wanted:
            continue
        if include_users and fields[1] in ('U', 'w', 'v'):
            users[fields[0]].add(member)
        elif fields[1] in ('t', 'T', 'w', 'W'):
            (weak_owners if fields[1] in ('w', 'W') else owners)[fields[0]].add(member)
            if fields[1] in ('T','W'):
                public_owners[fields[0]].add(member)
    # Match ordinary ELF resolution: a real definition overrides a weak
    # fallback, even when the strong definition lacks a usable C recipe.
    for name in wanted:
        if not owners[name]:
            owners[name] = weak_owners[name]
    symbols = dict(native_symbols)
    for name in requested:
        symbol = symbols[name]
        if not owners[symbol] and name in source_identities:
            fallback = source_identities[name]['source_function']
            if owners[fallback]:
                symbols[name] = symbol = fallback
        alias = import_prefix+symbol
        if not owners[symbol] and not symbol.startswith(import_prefix) and owners[alias]:
            # GlobalOpt can retain the original definition under its existing
            # export alias. This chooses a C source unit only; the exporter
            # still requires the requested original C definition and ABI.
            symbols[name] = alias
    rows = []
    for ident, name in enumerate(requested, 1):
        recipes = set()
        recipe_roots = {}
        selected_owners = set()
        for member in owners[symbols[name]]:
            recipe = _member_recipe(member, build)
            if recipe is None:
                continue
            relative, command, original = recipe
            if name in source_identities:
                try:
                    unit = Path(source_identities[name]['unit']).resolve().relative_to(original)
                except ValueError:
                    continue
                if relative != unit:
                    continue
            recipes.add((relative, command))
            recipe_roots[relative, command] = original
            selected_owners.add(member)
        row = dict(id=ident, function=name, source='', module='')
        if name in source_identities:
            row['source_function'] = source_identities[name]['source_function']
            row['source_entry'] = (native_symbols[name] if selected_owners.intersection(
                public_owners[native_symbols[name]]) else row['source_function'])
            row['source_identity'] = source_identities[name]
        if symbols[name] != name:
            row['source_symbol'] = symbols[name]
        if not owners[symbols[name]]:
            row['source_error'] = 'no native archive definition'
        elif not recipes:
            row['source_error'] = 'no configured C source recipe'
        elif len(recipes) != 1:
            row['source_error'] = 'ambiguous configured C source recipes'
        else:
            relative, command = next(iter(recipes))
            row.update(_source_row(relative, command, build, source_tree, available_sources))
        if include_users:
            if len(recipes) == 1:
                relative, command = next(iter(recipes))
                row['source_original'] = str(recipe_roots[relative, command] / relative)
            row['source_users'] = []
            # A local function's spelling is not an external binding. Same-
            # named locals in other units must not acquire its references.
            for member in sorted(users[symbols[name]] if selected_owners.intersection(public_owners[symbols[name]]) else ()):
                user = dict(member=str(member), source='', module='')
                recipe = _member_recipe(member, build)
                if recipe is None:
                    user['source_error'] = 'no configured C source recipe'
                else:
                    relative, command, original = recipe
                    user.update(_source_row(relative, command, build, source_tree, available_sources))
                    user['source_original'] = str(original / relative)
                row['source_users'].append(user)
        rows.append(row)
    return rows
