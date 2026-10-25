"""Compose checked C register interfaces in their owning native units."""
import gzip
import json
import shlex
import subprocess
from collections import defaultdict
from pathlib import Path


def requested_functions(*, functions=None, classification=None, abi_detail=None,
                        binding_class='native_abi_adapter_required'):
    """Select a binding class and its largest detail from the shared classifier."""
    if functions is not None:
        return sorted(set(Path(functions).read_text().split())), None
    data = Path(classification).read_bytes()
    rows = json.loads(gzip.decompress(data) if str(classification).endswith('.gz') else data)
    if not isinstance(rows, list):raise ValueError('binding classification must be an array')
    rows = [row for row in rows if row['classification'] == binding_class]
    if not rows:return [], None
    if abi_detail is None:
        from collections import Counter
        counts = Counter(row['abi_detail'] for row in rows)
        abi_detail = min(counts, key=lambda detail: (-counts[detail], detail))
    return sorted({row['missing_symbol'] for row in rows if row['abi_detail'] == abi_detail}), abi_detail


def referenced_functions(*, receipts, registry, catalog, image, probe, detail, out, run):
    """Include later imports of the same ABI class, hidden by the first refusal."""
    from runtime.link.imports import compiled_imports, probe_call_abis, call_abi_detail, records, REGISTRATIONS
    symbols = run('native-abi-image-symbols', ['llvm-nm-18', '--defined-only',
                  '--format=posix', image]).decode()
    functions = {parts[0] for line in symbols.splitlines()
                 if len(parts := line.split()) >= 2 and parts[1] in {'t','T','w','W'}}
    wanted, _ = compiled_imports(receipts, Path(registry).read_text(),
        Path(catalog).read_text(), out, functions)
    prototypes = probe_call_abis(probe, image, wanted, out/'referenced-abis.json.gz') if wanted else {}
    if detail == 'checked_native_declaration_not_selected':
        checked = {parts[0] for _, kind, parts in records(Path(catalog).read_text())
                   if kind in REGISTRATIONS}
        return sorted(name for name, row in prototypes.items()
                      if name in checked and call_abi_detail(row) == 'ordinary')
    return sorted(name for name, row in prototypes.items() if call_abi_detail(row) == detail)


def original_contracts(*, functions, catalog, image, registrar, work, run):
    """Select source contracts without reversing an existing ABI projection.

    A prior ABI entry with only function flags carries no parameter contract
    to reverse. Re-export its original body, retaining those flags, through
    the checked source/physical ABI comparer. Other projections still refuse.
    Missing metadata comes from the live native BTF registrar. Its conservative
    declarations are inputs to the checked exporters, never direct imports of
    an unsupported ABI. Existing flags and argument contracts remain exact.
    """
    from runtime.link.imports import records, REGISTRATIONS
    declarations = list(records(Path(catalog).read_text()))
    registrations = {parts[0]: (kind, parts) for _, kind, parts in declarations
                     if kind in REGISTRATIONS}
    annotated = {parts[0] for _, kind, parts in declarations if kind not in REGISTRATIONS}
    annotated.update(parts[1] for _, kind, parts in declarations if kind == 'NATIVE_ALIAS')
    unannotated = {name for name, (kind, parts) in registrations.items()
                   if kind == 'NATIVE_FUNCTION' and parts[1] == '__ebpfos_native_abi_'+name
                   and not {name, parts[1]} & annotated}
    requested = set(functions)
    refused = [dict(function=name, reason='original source contract required for projected binding')
               for name in sorted(requested & registrations.keys())
               if registrations[name][0] != 'NATIVE_FUNCTION' or
               (registrations[name][1][1] != name and name not in unannotated)]
    requested -= {row['function'] for row in refused}
    missing = requested - registrations.keys()
    target = work/'original-contracts.def'
    selected = []
    for line, kind, parts in declarations:
        if kind in REGISTRATIONS:
            if parts[0] in requested:
                selected.append('NATIVE_FUNCTION('+', '.join([parts[0], parts[0], parts[2]])+')'
                                if parts[0] in unannotated else line)
        elif kind not in {'NATIVE_ALIAS', 'NATIVE_PROTOTYPE'} and parts[0] in requested:
            selected.append(line)
    target.write_text('\n'.join(selected)+'\n')
    if missing:
        requests = work/'prototype-requests.txt'
        requests.write_text(''.join(name+'\n' for name in sorted(missing)))
        extended = work/'original-contracts-extended.def'
        run('native-abi-prototypes', [registrar, requests, target, image, image, extended])
        target = extended
    return target, refused


def interface_tools(work, helper, run, *, scalar_results=False, predicate_results=False):
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    result = []
    units = [('export-body-abi', 'export_body_abi.cpp'), ('merge-exports', 'merge_exports.cpp')]
    if predicate_results:
        units = [('export-result-predicates', 'export_result_predicates.cpp'),
                 ('merge-exports', 'merge_exports.cpp'),
                 ('export-scalar-packets', 'export_scalar_packets.cpp')]
    if scalar_results:
        units.append(('export-scalar-results', 'export_scalar_results.cpp'))
    for name, unit in units:
        target = work/name
        run('native-abi-tool-'+name, ['clang++-18', '-O1', *flags, '-std=c++17',
            '-fexceptions', helper/unit, '-o', target])
        result.append(target)
    return result


def compose_interfaces(registry, fragments, work, merge, run):
    combined = work/'native-set.def'
    if fragments:
        run('native-abi-compose', [merge, '--extend', registry, combined, *fragments])
    else:
        combined.write_bytes(Path(registry).read_bytes())
    return combined


def export_interfaces(*, catalog, registry, base, source, work, out, helper,
                      replacements, run, source_registers=False):
    from runtime.link.imports import records, REGISTRATIONS
    from runtime.link.source_names import source_manifest
    declarations = list(records(Path(catalog).read_text()))
    # This input describes original C bodies, before any ABI projection.
    # Reversing a previously projected parameter contract is not justified.
    names = []
    for _, kind, parts in declarations:
        if kind not in REGISTRATIONS:
            continue
        if kind != 'NATIVE_FUNCTION' or parts[0] != parts[1]:
            raise ValueError('native ABI input must declare the original C body')
        if parts[0] in names:
            raise ValueError('ambiguous original native ABI declaration: '+parts[0])
        names.append(parts[0])
    rows = source_manifest(sorted(names), base, (base/'source').resolve())
    units = defaultdict(list)
    for row in rows:
        if row.get('source_error'):
            raise ValueError(row['source_error'])
        command = Path(row['source_command'])
        units[command.parent/command.name.removeprefix('.').removesuffix('.cmd')].append(row['function'])
    work.mkdir(parents=True, exist_ok=True)
    tool, merge = interface_tools(work, helper, run)
    current = dict(item.split('=', 1) for item in replacements)
    combined = Path(registry)
    reports = []
    packet_tool = None
    for index, (member, functions) in enumerate(sorted(units.items())):
        original = str(base/member)
        requests = work/(str(index)+'.functions')
        requests.write_text(''.join(name+'\n' for name in functions))
        exported = work/(str(index)+'.o')
        fragment = work/(str(index)+'.def')
        result = json.loads(run('native-abi-export-'+str(index), [tool,
            current.get(original, original), catalog,
            ('--source-interfaces=' if source_registers else '--interfaces=')+str(requests),
            exported, fragment]))
        reports.append(dict(member=str(member), functions=functions, result=result))
        (out/'native-abi-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
        selected = [row for row in result['entries'] if row['status'] in {'exported', 'retained'}]
        if selected:
            # Each stage consumes the previous checked ABI. Passing both
            # projections in one merge would look like conflicting exports.
            combined = compose_interfaces(combined, [fragment], work, merge, run)
            # C ABI recovery may expose more than five physical arguments.
            # Use the existing checked scalar-packet exporter before BTF
            # registration, just as the native catalogue builder does.
            if any(row.get('physical_arguments', 0) > 5 for row in selected):
                if packet_tool is None:
                    packet_tool = work/'export-scalar-packets'
                    flags = shlex.split(subprocess.check_output(
                        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
                    run('native-abi-packet-tool', ['clang++-18', '-O1', *flags,
                        '-std=c++17', '-fexceptions', helper/'export_scalar_packets.cpp', '-o', packet_tool])
                packet_body = work/(str(index)+'.packet.o')
                packet_fragment = work/(str(index)+'.packet.def')
                packet_result = json.loads(run('native-abi-packets-'+str(index), [packet_tool,
                    exported, combined, '--all', packet_body, packet_fragment]))
                result['scalar_packets'] = packet_result
                if packet_result['exported']:
                    exported = packet_body
                    combined = compose_interfaces(combined, [packet_fragment], work, merge, run)
                (out/'native-abi-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
            current[original] = str(exported)
    if combined == Path(registry):
        combined = compose_interfaces(registry, [], work, merge, run)
    return combined, [name+'='+target for name, target in current.items()]


def export_predicate_interfaces(*, profiles, catalog, registry, base, work, out,
                                helper, replacements, run):
    """Compose scalar observations of native pointer results, retaining calls.

    The LLVM reader accepts only complete, identical pointer-result tests.
    The exporter checks the original parameter ABI/contracts; packet lowering
    subsequently moves only integer tail arguments into initialized storage.
    """
    from runtime.link.source_names import source_manifest
    data = Path(profiles).read_bytes()
    requests = json.loads(gzip.decompress(data) if str(profiles).endswith('.gz') else data)
    if not isinstance(requests, list):raise ValueError('predicate profiles must be an array')
    names = sorted({row['function'] for row in requests})
    source_rows = source_manifest(names, base, (base/'source').resolve())
    units = defaultdict(list)
    for row in source_rows:
        if row.get('source_error'):raise ValueError(row['source_error'])
        command = Path(row['source_command'])
        units[command.parent/command.name.removeprefix('.').removesuffix('.cmd')].append(row['function'])
    work.mkdir(parents=True, exist_ok=True)
    exporter, merge, packets = interface_tools(work, helper, run, predicate_results=True)
    current = dict(item.split('=', 1) for item in replacements)
    combined = Path(registry)
    reports = []
    for index, (member, functions) in enumerate(sorted(units.items())):
        original = str(base/member)
        selected = work/(str(index)+'.profiles.json')
        selected.write_text(json.dumps([row for row in requests if row['function'] in functions]))
        exported = work/(str(index)+'.o');fragment = work/(str(index)+'.def')
        report = work/(str(index)+'.json')
        run('native-predicate-export-'+str(index), [exporter, 'export',
            current.get(original, original), catalog, selected, exported, fragment, report])
        entries = json.loads(report.read_text())
        result = dict(member=str(member), entries=entries)
        if any(row['status'] == 'exported' for row in entries):
            combined = compose_interfaces(combined, [fragment], work, merge, run)
            packet_body = work/(str(index)+'.packet.o')
            packet_fragment = work/(str(index)+'.packet.def')
            packet_result = json.loads(run('native-predicate-packets-'+str(index),
                [packets, exported, combined, '--all', packet_body, packet_fragment]))
            result['scalar_packets'] = packet_result
            wide = {row['source'] for row in entries if row['status'] == 'exported'
                    and row['physical_arguments'] > 5}
            packed = {row['function'] for row in packet_result['entries']
                      if row['status'] == 'exported'}
            if wide - packed:
                raise ValueError('native predicates lack a checked scalar packet: '+
                                 ', '.join(sorted(wide - packed)))
            if packet_result['exported']:
                exported = packet_body
                combined = compose_interfaces(combined, [packet_fragment], work, merge, run)
            current[original] = str(exported)
        reports.append(result)
        (out/'predicate-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
    if combined == Path(registry):combined = compose_interfaces(registry, [], work, merge, run)
    return combined, [name+'='+target for name, target in current.items()]


def export_scalar_imports(*, receipts, registry, image, base, source, work, out,
                          helper, replacements, run):
    """Recover every missing scalar-only provider in a scoped object list.

    ELF distinguishes code imports from data. The C++ exporter derives the
    native contract from the entire body; other imports retain explicit
    refusals. This neither registers arbitrary symbols nor changes a caller.
    """
    from runtime.link.imports import records, REGISTRATIONS
    from runtime.link.source_names import source_manifest
    declarations = list(records(Path(registry).read_text()))
    known = {part for _, kind, parts in declarations
             if kind in REGISTRATIONS or kind == 'NATIVE_ALIAS' for part in parts[:2]}
    contracts = defaultdict(list)
    for _, kind, parts in declarations:
        if kind not in REGISTRATIONS | {'NATIVE_ALIAS', 'NATIVE_PROTOTYPE'}:
            contracts[parts[0]].append((kind, parts))
    # A fresh native TU does not contain yesterday's generated adapter. Reprove
    # pure projections from their original source bodies. Scalar maxima may
    # be rederived; the C++ composer requires the complete original and new
    # contract sets to match exactly. Other declarations stay outside inference.
    def reprovable(target):
        return all(kind == 'NATIVE_ARG' and len(parts) == 3 and
                   parts[2].startswith('arg:max:') and
                   parts[2].removeprefix('arg:max:').isascii() and
                   parts[2].removeprefix('arg:max:').isdecimal()
                   for kind, parts in contracts[target])
    projections = {parts[0]: parts[1] for _, kind, parts in declarations
                   if kind == 'NATIVE_FUNCTION' and parts[2] == 'KF_DESTRUCTIVE'
                   and not contracts[parts[0]] and reprovable(parts[1])
                   and parts[1] in {'__ebpfos_native_abi_'+parts[0],
                                    '__ebpfos_native_result_'+parts[0]}}
    projected_sources = {target: name for name, target in projections.items()}
    symbols = run('scalar-import-image', ['llvm-nm-18', '--defined-only',
                  '--format=posix', image]).decode()
    functions = {fields[0] for line in symbols.splitlines()
                 if len(fields := line.split()) >= 2 and fields[1] in ('t', 'T', 'w', 'W')}
    available = functions-known | {name for name, target in projections.items() if name in functions or target in functions}
    wanted = defaultdict(set)
    # Keeping a declaration in the rebuilt registry also keeps its provider
    # obligation, even when today's caller cut never references that helper.
    for name in projections:
        if name in available:
            wanted[name].add('retained checked interface')
    for receipt in receipts:
        path = Path(receipt)
        data = gzip.decompress(path.read_bytes()) if path.suffix == '.gz' else path.read_bytes()
        for row in json.loads(data):
            dependency = row.get('object') if row.get('ready') else (
                row.get('native_dependency_ir') if row.get('stage') == 'codegen' else None)
            if not dependency:
                continue
            # LLVM's symbol reader also handles the retained pre-codegen IR.
            # Native image membership distinguishes code from data; the same
            # whole-body/effect/ABI checks still decide every export below.
            output = run('scalar-import-object-'+str(row['id']), ['llvm-nm-18',
                '--undefined-only', '--format=posix', dependency]).decode()
            for line in output.splitlines():
                fields = line.split()
                if len(fields) >= 2 and fields[1] == 'U':
                    name = projected_sources.get(fields[0], fields[0])
                    if name in available:
                        wanted[name].add(row['function'])
    work.mkdir(parents=True, exist_ok=True)
    rows = source_manifest(sorted(wanted), base, (base/'source').resolve()) if wanted else []
    units = defaultdict(list)
    reports = []
    for row in rows:
        if row.get('source_error'):
            reports.append(dict(function=row['function'], status='refused', reason=row['source_error']))
        else:
            command = Path(row['source_command'])
            units[command.parent/command.name.removeprefix('.').removesuffix('.cmd')].append(row['function'])
    (out/'scalar-import-requests.json.gz').write_bytes(gzip.compress(json.dumps(
        [dict(function=n, callers=sorted(v), replayed_projection=n in projections)
         for n, v in sorted(wanted.items())]).encode()))
    tool, merge, result_tool = interface_tools(work, helper, run, scalar_results=True)
    current = dict(item.split('=', 1) for item in replacements)
    empty = work/'empty.def'
    empty.write_text('')
    fragments = []
    for index, (member, names) in enumerate(sorted(units.items())):
        original = str(base/member)
        if any(name in projections for name in names):
            symbols = run('scalar-import-projections-'+str(index), ['llvm-nm-18',
                '--defined-only', '--format=posix', current.get(original, original)]).decode()
            defined = {fields[0] for line in symbols.splitlines()
                       if len(fields := line.split()) >= 2 and fields[1] in ('t', 'T', 'w', 'W')}
            present = {name for name in names if projections.get(name) in defined}
            reports.extend(dict(function=name, member=str(member), status='retained',
                native_symbol=projections[name], interface='existing projected source interface')
                for name in sorted(present))
            names = [name for name in names if name not in present]
            if not names:
                continue
        requests = work/(str(index)+'.functions')
        requests.write_text(''.join(n+'\n' for n in names))
        exported, fragment = work/(str(index)+'.o'), work/(str(index)+'.def')
        result = json.loads(run('scalar-import-export-'+str(index), [tool,
            current.get(original, original), empty, '--scalar-interfaces='+str(requests), exported, fragment]))
        if any(row['status'] in {'exported', 'retained'} for row in result['entries']):
            current[original] = str(exported)
            fragments.append(fragment)
        refused = [row['function'] for row in result['entries'] if row['status'] == 'refused']
        recovered = {}
        if refused:
            record_requests = work/(str(index)+'.record-functions')
            record_requests.write_text(''.join(n+'\n' for n in refused))
            record_export, record_fragment = work/(str(index)+'.record.o'), work/(str(index)+'.record.def')
            records_result = json.loads(run('scalar-result-export-'+str(index), [result_tool,
                current.get(original, original), empty, '--scalar-interfaces='+str(record_requests),
                record_export, record_fragment]))
            recovered = {row['function']: row for row in records_result['entries']}
            if records_result['exported']:
                current[original] = str(record_export)
                fragments.append(record_fragment)
        for row in result['entries']:
            record_row = recovered.get(row['function'])
            if record_row and record_row['status'] == 'exported':
                row = dict(record_row, interface='scalar-record-result')
            elif record_row:
                row = dict(row, record_reason=record_row['reason'])
            reports.append(dict(row, member=str(member)))
    (out/'scalar-import-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
    native = compose_interfaces(registry, fragments, work, merge, run)
    return native, [name+'='+target for name, target in current.items()]


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--functions', type=Path)
    selection.add_argument('--classification', type=Path,
                           help='shared binding classification; default to its largest ABI class')
    selection.add_argument('--predicate-profiles', type=Path,
                           help='LLVM inventory of complete pointer-result comparisons')
    parser.add_argument('--abi-detail', help='select this ABI detail instead of the largest class')
    parser.add_argument('--source-registers', action='store_true',
                        help='also retain IPO-erased slots in a checked source register interface')
    parser.add_argument('--binding-class', default='native_abi_adapter_required',
                        help='select this shared binding class (default: native_abi_adapter_required)')
    parser.add_argument('--objects', type=Path, action='append', default=[],
                        help='retained object receipts; include later imports of the selected ABI class')
    parser.add_argument('--function-probe', type=Path, help='shared BTF prototype reader for --objects')
    for name in ['catalog', 'registry', 'base', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ['image', 'registrar', 'source']:
        parser.add_argument('--'+name, type=Path)
    parser.add_argument('--replace', action='append', default=[],
                        help='retain an earlier native member replacement: ORIGINAL=EXPORTED')
    args = parser.parse_args()
    for name, value in vars(args).items():
        if isinstance(value, Path):setattr(args, name, value.resolve())
    args.work.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        (args.out/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=result.returncode, stdout=result.stdout.decode(errors='replace'),
            stderr=result.stderr.decode(errors='replace'))).encode()))
        result.check_returncode()
        return result.stdout
    helper = Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
    if args.predicate_profiles:
        registry, replacements = export_predicate_interfaces(profiles=args.predicate_profiles,
            catalog=args.catalog, registry=args.registry, base=args.base, work=args.work,
            out=args.out, helper=helper, replacements=args.replace, run=run)
        result = dict(native_set=str(registry), replacements=replacements,
                      predicate_profiles=str(args.predicate_profiles))
        (args.out/'selection.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
        print(json.dumps(result));return
    if not all([args.image, args.registrar, args.source]):
        parser.error('ordinary ABI export needs --image, --registrar and --source')
    functions, detail = requested_functions(functions=args.functions,
        classification=args.classification, abi_detail=args.abi_detail,
        binding_class=args.binding_class)
    if args.objects:
        if not args.function_probe or not detail:parser.error('--objects needs --classification and --function-probe')
        functions = sorted(set(functions) | set(referenced_functions(receipts=args.objects,
            registry=args.registry, catalog=args.catalog, image=args.image,
            probe=args.function_probe, detail=detail, out=args.out, run=run)))
    catalog, refusals = original_contracts(functions=functions,
        catalog=args.catalog, image=args.image, registrar=args.registrar, work=args.work, run=run)
    helper = Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
    registry, replacements = export_interfaces(catalog=catalog, registry=args.registry,
        base=args.base, source=args.source, work=args.work, out=args.out, helper=helper,
        replacements=args.replace, run=run, source_registers=args.source_registers)
    result = dict(native_set=str(registry), replacements=replacements, refusals=refusals,
                  functions=functions, abi_detail=detail)
    (args.out/'selection.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
    print(json.dumps(result))


if __name__ == '__main__':main()
