"""Reserve native entry instructions before Linux's ordinary native link."""
import gzip
import json
import shlex
import subprocess
from pathlib import Path


def source_entry_tool(work, helper, run):
    """Use the reservation reader to retain original C ABIs before native IPO."""
    work.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    tool = work/'reserve-entry-slots'
    run('source-entry-abi-tool', ['clang++-18', '-O1', *flags, '-std=c++17',
        '-fexceptions', helper/'reserve_entry_slots.cpp', '-o', tool])
    return tool


def source_type_tool(work, helper, run):
    """Retain selected definitions' actual C pointer types through Clang."""
    work.mkdir(parents=True, exist_ok=True)
    flags=shlex.split(subprocess.check_output(
        ['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','passes'],text=True))
    library=Path(subprocess.check_output(['llvm-config-18','--libdir'],text=True).strip())/'libclang-cpp.so.18.1'
    tool=work/'source-declarations.so'
    run('source-type-tool',['clang++-18',*flags,'-O1','-std=c++17','-shared','-fPIC',
        '-Wl,-z,defs',helper/'source_declarations.cpp',library,'-o',tool])
    return tool


def source_type_command(command, names, tool, work):
    """The selected declarations are inputs to the C frontend, not signatures."""
    work.mkdir(parents=True, exist_ok=True)
    selected=work/'source-types.functions';selected.write_text('\n'.join(names)+'\n')
    return [*command,'-Xclang','-load','-Xclang',str(tool),'-Xclang','-add-plugin',
        '-Xclang','ebpfos-source-declarations','-Xclang',
        '-plugin-arg-ebpfos-source-declarations','-Xclang','defined-functions='+str(selected)]


def compile_source_entries(command, names, tool, work, label, run, cwd, inlining=None, partial=False):
    """Keep the configured Clang frontend and optimize after taking addresses."""
    work.mkdir(parents=True, exist_ok=True)
    command = list(command)
    target = command[command.index('-o')+1]
    raw, prepared = work/'source.bc', work/'prepared.bc'
    selected = work/'functions'; selected.write_text('\n'.join(names)+'\n')
    command[command.index('-o')+1] = raw
    run(label+'-frontend', [*command, '-emit-llvm', '-Xclang', '-disable-llvm-passes'], cwd=cwd)
    run(label+'-source-abi', [tool, '--prepare-source-partial' if partial else '--prepare-source', raw, selected, prepared], cwd=cwd)
    optimization = ['opt-18', '-passes=default<O2>', prepared, '-o', target]
    if inlining is not None:
        from runtime.link.inlining_records import opt_command
        optimization = opt_command(optimization, inlining)
    run(label, optimization, cwd=cwd)


def source_entry_reusable(command, names, work, label, out):
    """Reuse a frozen source object only for its recorded frontend and roots."""
    frontend=out/(label+'-frontend.log.gz')
    selected=work/'functions'
    expected=[*command,'-emit-llvm','-Xclang','-disable-llvm-passes']
    expected[expected.index('-o')+1]=str(work/'source.bc')
    return (selected.is_file() and selected.read_text().splitlines()==names and
            frontend.is_file() and json.loads(gzip.decompress(frontend.read_bytes()).split(b'\n',1)[0])['argv']==list(map(str,expected)))


def reservation_sources(functions, base, source, entry_report=None, *, available_sources=None,
                        source_identities=None):
    from runtime.link.source_names import source_manifest
    names = [name.strip() for name in Path(functions).read_text().splitlines()
             if name.strip() and not name.lstrip().startswith('#')] if functions else []
    if entry_report:
        data = Path(entry_report).read_bytes()
        report = json.loads(gzip.decompress(data) if str(entry_report).endswith('.gz') else data)
        for row in report['refused']:
            # Patch space and the callable contract are independent. Include
            # a missing site even when an earlier type check hid it.
            if (row['status'] == 'no_entry_trace_site' or
                    'no_entry_trace_site' in row.get('obligations', [])):
                names.append(row['function'])
    names = list(dict.fromkeys(names))
    options = {} if available_sources is None else dict(available_sources=available_sources)
    if source_identities is not None:
        options['source_identities']=source_identities
    return source_manifest(names, base, source, **options)


def source_member(row):
    command = Path(row['source_command'])
    return command.parent / command.name.removeprefix('.').removesuffix('.cmd')


def aggregate_members(members, replacements, selected, aggregate):
    """Replace selected TUs once; retain their unmerged initcall-order inputs."""
    current = dict(item.split('=', 1) for item in replacements)
    unknown = set(selected) - set(members)
    if unknown:
        raise ValueError('entry source absent from native archive: ' + str(sorted(unknown)))
    ordered = [current.get(member, member) for member in members]
    combined = []
    inserted = False
    for original, member in zip(members, ordered):
        if original in selected:
            if not inserted:
                combined.append(str(aggregate))
                inserted = True
        else:
            combined.append(member)
    return combined, ordered


def reserve_archive(*, rows, base, archive, replacements, work, out, helper, run,
                    source_identities=None):
    """Use the existing C++ reservation/ABI proof on the configured source cut.

    Linux's initcall selector is derived from separate TUs, before aggregation.
    The native link still runs its ordinary LTO, objtool, BTF and boot packaging.
    Reservation supplies space only; it cannot authorize a compiled entry.
    """
    selected = {str(base / source_member(row)) for row in rows
                if not row.get('source_error')}
    if not selected:
        raise ValueError('no configured C entry sources')
    work.mkdir(parents=True, exist_ok=True)
    members = subprocess.check_output(['llvm-ar-18', 't', archive], text=True).splitlines()
    if len(members) != len(set(members)):
        raise ValueError('duplicate native archive members')
    current = dict(item.split('=', 1) for item in replacements)
    inputs = [current.get(member, member) for member in members if member in selected]
    merged, reserved = work / 'selected.bc', work / 'reserved.bc'
    run('entry-source-link', ['llvm-link-18', *inputs, '-o', merged])
    names = work / 'functions'
    names.write_text(''.join(row['function'] + '\n' for row in rows
                             if not row.get('source_error')))
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    if source_identities:
        selected_names={row['function']for row in rows if not row.get('source_error')}
        identities=json.loads(Path(source_identities).read_text())
        selected_identities=work/'source-identities.json'
        selected_identities.write_text(json.dumps(dict(functions=[r for r in identities['functions']
            if r['function']in selected_names]))+'\n')
        identity_tool=work/'native-source-names'
        run('source-name-tool',['clang++-18','-O1',*flags,'-std=c++17','-fexceptions',
            helper/'native_source_names.cpp','-o',identity_tool])
        restored=work/'source-names.bc'
        run('source-names',[identity_tool,'--restore',merged,selected_identities,
                            restored,out/'source-names.json'])
        merged=restored
    tool = work / 'reserve-entry-slots'
    run('entry-reservation-tool', ['clang++-18', '-O1', *flags, '-std=c++17',
        '-fexceptions', helper / 'reserve_entry_slots.cpp', '-o', tool])
    report = json.loads(run('entry-reservations', [tool, merged, names, reserved]))
    (out / 'native-entry-reservations.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(intake=rows, reservations=report)).encode()))
    combined, ordered = aggregate_members(members, replacements, selected, reserved)
    native_archive, order_archive = work / 'native.a', work / 'initcalls.a'
    # llvm-ar replaces named members but retains omitted ones on a resumed
    # build. Recreate both derived archives when the selected TU set changes.
    for derived in (native_archive, order_archive):
        derived.unlink(missing_ok=True)
    run('entry-native-archive', ['llvm-ar-18', 'cDPrST', native_archive, *combined])
    run('entry-initcall-archive', ['llvm-ar-18', 'cDPrST', order_archive, *ordered])
    # Every archive-member replacement is already incorporated above. Separate
    # link objects (Linux's version timestamp) still need their normal mapping.
    remaining = [item for item in replacements if item.split('=', 1)[0] not in members]
    return native_archive, order_archive, remaining
