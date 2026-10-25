"""Compose checked literal variadic interfaces in their original native units."""
import gzip
import json
import shlex
import subprocess
from collections import defaultdict
from pathlib import Path


def build_tool(*, source, helper, work, run):
    work.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    tool = work / 'variadic-word-entries'
    run('variadic-tool', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        '-I'+str(source/'tools/lib'), '-I'+str(source/'tools/include'),
        helper/'variadic_word_entries.cpp', '-l:libbpf.so.1', '-lelf', '-lz', '-lzstd', '-o', tool])
    return tool


def inventory_interfaces(*, replay, compiler_work, work, out, source, helper, run):
    """Use the shared LLVM reader on actual direct-mode compiler outputs.

    Retained direct and checked work have different load indices. Read the
    direct compilation receipts and their per-function terminal IR, preserving
    every refused profile instead of selecting only the first loader failure.
    """
    data = (replay/'compiled.json.gz').read_bytes()
    rows = json.loads(gzip.decompress(data))
    tool = build_tool(source=source, helper=helper, work=work, run=run)
    profiles = []
    for row in rows:
        if not row.get('ready'):
            continue
        unit = compiler_work/'compile'/str(row['id'])/Path(row['terminal']).name
        target = work/(str(row['id'])+'.profiles.json')
        run('variadic-inventory-'+str(row['id']), [tool, 'inventory-module', unit, target])
        for profile in json.loads(target.read_text()):
            profiles.append(dict(profile, source_id=row['id'], version=row.get('version', ''),
                                 selected_function=row['function']))
    target = out/'profiles.json'
    target.write_text(json.dumps(profiles, indent=2)+'\n')
    return target


def export_interfaces(*, profiles, registry, catalog, base, source, work, out,
                      helper, replacements, run, register_prototypes=None, image=None,
                      functions=None):
    from runtime.link.source_names import source_manifest
    data = Path(profiles).read_bytes()
    rows = json.loads(gzip.decompress(data) if str(profiles).endswith('.gz') else data)
    if not isinstance(rows, list):
        raise ValueError('variadic profiles must be an array')
    groups = defaultdict(list)
    from runtime.link.imports import records,REGISTRATIONS
    existing={parts[0] for _,kind,parts in records(Path(registry).read_text())
              if kind in REGISTRATIONS or kind=='NATIVE_ALIAS'}
    retained=[]
    for row in rows:
        if row.get('reason') == '' and isinstance(row.get('callee'), str):
            name=row['callee'].removeprefix('__ebpfos_direct_varargs_')
            if functions is None or name in functions:
                key=row.get('source','')+'.literal-format'
                if key in existing or '__ebpfos_direct_varargs_'+key in existing:
                    retained.append(row)
                else:groups[name].append(row)
    work.mkdir(parents=True, exist_ok=True)
    if register_prototypes:
        if image is None:raise ValueError('native prototype metadata needs its image')
        from runtime.link.imports import records, REGISTRATIONS
        known = {name for _, kind, parts in records(Path(catalog).read_text())
                 if kind in REGISTRATIONS for name in parts[:2]}
        missing = set(groups)-known
        if missing:
            requests = work/'prototype-requests.txt'
            requests.write_text(''.join(name+'\n' for name in sorted(missing)))
            extended = work/'prototype-catalog.def'
            # These are original native contracts for the exporter, not
            # registrations of an unsupported variadic BPF call interface.
            run('variadic-prototypes', [register_prototypes, requests, catalog,
                image, image, extended])
            catalog = extended
    selected = source_manifest(sorted(groups), base, (base/'source').resolve()) if groups else []
    units = defaultdict(list)
    refusals = []
    for row in selected:
        if row.get('source_error'):
            refusals.append(dict(function=row['function'], reason=row['source_error']))
            continue
        command = Path(row['source_command'])
        member = command.parent / command.name.removeprefix('.').removesuffix('.cmd')
        units[member].append(row['function'])
    tool = build_tool(source=source, helper=helper, work=work, run=run)
    current = {item.split('=', 1)[0]: item.split('=', 1)[1] for item in replacements}
    fragments = []
    reports = []
    for index, (member, names) in enumerate(sorted(units.items())):
        original = str(base/member)
        body = Path(current.get(original, original))
        requests = work / (str(index)+'.profiles.json')
        requests.write_text(json.dumps([row for name in names for row in groups[name]]))
        exported = work / (str(index)+'.o')
        fragment = work / (str(index)+'.def')
        report = work / (str(index)+'.json')
        run('variadic-export-'+str(index), [tool, 'export-all-literal', body,
            requests, catalog, exported, fragment, report])
        result = json.loads(report.read_text())
        reports.append(dict(member=str(member), functions=names, result=result))
        if any(row['status'] == 'selected' for row in result['entries']):
            current[original] = str(exported)
            fragments.append(fragment.read_text())
    combined = work/'native-set.def'
    combined.write_text(Path(registry).read_text().rstrip()+'\n'+''.join(fragments))
    (out/'variadic-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(units=reports, refusals=refusals, retained_profiles=retained,
             copied_canonical_inputs=False)).encode()))
    return combined, [name+'='+target for name, target in current.items()]


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    inventory = commands.add_parser('inventory', help='read actual call profiles from retained compiler output')
    export = commands.add_parser('export', help='export checked interfaces in their original native units')
    for command in [inventory, export]:
        for name in ['work', 'out', 'source']:
            command.add_argument('--'+name, type=Path, required=True)
    for name in ['replay', 'compiler-work']:
        inventory.add_argument('--'+name, type=Path, required=True)
    for name in ['profiles', 'registry', 'catalog', 'base']:
        export.add_argument('--'+name, type=Path, required=True)
    export.add_argument('--register-prototypes', type=Path,
        help='existing BTF registrar; fill missing original catalog metadata only')
    export.add_argument('--image', type=Path, help='native ELF/BTF for prototype metadata')
    export.add_argument('--classification', type=Path,
        help='select the variadic functions in the shared binding classification')
    export.add_argument('--replace', action='append', default=[],
        help='retain an earlier native member replacement: ORIGINAL=EXPORTED')
    args = parser.parse_args()
    for name, value in vars(args).items():
        if isinstance(value, Path):setattr(args, name, value.resolve())
    args.out.mkdir(parents=True, exist_ok=True)
    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        (args.out/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, rc=result.returncode, stdout=result.stdout.decode(errors='replace'),
            stderr=result.stderr.decode(errors='replace'))).encode()))
        result.check_returncode()
    helper = Path(__file__).resolve().parents[2]/'tools/componentizer/native_set'
    if args.command == 'inventory':
        target = inventory_interfaces(replay=args.replay, compiler_work=args.compiler_work,
            work=args.work, out=args.out, source=args.source, helper=helper, run=run)
        print(target)
    else:
        functions=None
        if args.classification:
            from runtime.native.native_abi import requested_functions
            functions,_=requested_functions(classification=args.classification,abi_detail='variadic')
        registry, replacements = export_interfaces(profiles=args.profiles,
            registry=args.registry, catalog=args.catalog, base=args.base, source=args.source,
            work=args.work, out=args.out, helper=helper, replacements=args.replace, run=run,
            register_prototypes=args.register_prototypes, image=args.image,functions=functions)
        result = dict(native_set=str(registry), replacements=replacements,functions=functions)
        (args.out/'selection.json.gz').write_bytes(gzip.compress(json.dumps(result).encode()))
        print(json.dumps(result))


if __name__ == '__main__':main()
