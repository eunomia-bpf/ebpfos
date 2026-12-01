"""Reserve native entry instructions before Linux's ordinary native link."""
import sys
from tools import toolchain
import gzip
import json
import subprocess
from pathlib import Path


def source_entry_tool(work, helper, run):
    """Use the reservation reader to retain original C ABIs before native IPO."""
    work.mkdir(parents=True, exist_ok=True)
    tool = work/'reserve-entry-slots'
    run('source-entry-abi-tool', [sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'reserve-entry-slots', '--output', tool])
    return tool


def source_type_tool(work, helper, run):
    """Retain selected definitions' actual C pointer types through Clang."""
    work.mkdir(parents=True, exist_ok=True)
    tool=work/'source-declarations.so'
    run('source-type-tool', [sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'source-declarations.so', '--output', tool])
    return tool


def source_type_command(command, names, tool, work, *, declarations=False,
                        pass_plugin=True):
    """The selected declarations are inputs to the C frontend, not signatures.

    Restored frontend-only plugins retain the AST action but do not implement
    the later LLVM pass interface. Their producer explicitly selects that role.
    """
    work.mkdir(parents=True, exist_ok=True)
    selected=work/'source-types.functions';selected.write_text('\n'.join(names)+'\n')
    from tools.componentizer.native_set.compile_original_unit import without_source_declaration_plugin
    options=[]
    command=without_source_declaration_plugin(command,arguments=options)
    frontend=['-Xclang','-load','-Xclang',str(tool),'-Xclang','-add-plugin',
              '-Xclang','ebpfos-source-declarations']
    ir_plugin=[] if not pass_plugin or "-fpass-plugin="+str(tool) in command else ["-fpass-plugin="+str(tool)]
    if declarations:
        # Multi-unit composition needs the genuine source prototypes of
        # referenced externs too, as in the existing Native source capture.
        # The kept plugin's default mode emits those declaration witnesses.
        return [*command,*frontend,*ir_plugin]
    # Match the retained native compile job's metadata, rather than adding
    # facts only to its witness. Install the action once: duplicate actions
    # would define the same witness twice, and Clang combines their options.
    if 'abi-types' in options:
        frontend += ['-Xclang','-plugin-arg-ebpfos-source-declarations','-Xclang','abi-types']
    return [*command,*frontend,'-Xclang','-plugin-arg-ebpfos-source-declarations',
            '-Xclang','defined-functions='+str(selected),*ir_plugin]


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
