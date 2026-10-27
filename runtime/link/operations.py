"""Derive copyable operations tables from the configured image's complete IR."""
import gzip
import json
import shlex
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tables(ir, work, out, run, optimized=None):
    tool = work/'operations-tables'
    source = ROOT/'tools/componentizer/operations_tables.cpp'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'irreader'], text=True))
    run('operations-reader-build', ['clang++-18', '-O2', source, *flags, '-std=c++17', '-o', tool])
    data = run('operations-reader', [tool, Path(ir).resolve(),
                                    *(['--native-ir', Path(optimized).resolve()] if optimized else []),
                                    'inode_operations', 'proto_ops', 'sched_class'])
    (out/'operations-tables.json.gz').write_bytes(gzip.compress(data))
    (out/'operations-reader.cpp.gz').write_bytes(gzip.compress(source.read_bytes()))
    return json.loads(data)['tables']


def attach(commands, records):
    """Keep unproved table addresses global; no caller-written table list."""
    functions = {member['function'] for command in commands
                 for member in command.get('bindings', [])}
    for command in commands:
        command.pop('_tables', None)
        command.pop('_table_refusals', None)
        if command.get('op') not in ('prepare', 'compose'):
            continue
        selected = ({member['function'] for member in command.get('bindings', [])}
                    if command['op'] == 'prepare' else functions)
        relevant = [table for table in records if selected.intersection(table['methods'])]
        # Distinct source names can denote one actual allocation after LLVM
        # aliasing. Configure that allocation once, using its retained symbol.
        actual = {(table.get('native_symbol', table['symbol']), table['type'])
                  for table in relevant if table['eligible']}
        command['_tables'] = [dict(symbol=symbol, type=kind) for symbol, kind in sorted(actual)]
        command['_table_refusals'] = [dict(symbol=table['symbol'], barriers=table['barriers'])
                                      for table in relevant if not table['eligible']]


def shared_owners(ir, optimized, elf, work, out, run):
    tool = work/'operations-owners'
    source = ROOT/'tools/componentizer/operations_owners.cpp'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'irreader', 'object'], text=True))
    dependencies = work/'operations-owners.d'
    run('operations-owners-build', ['clang++-18', '-O2', '-MMD', '-MF', dependencies, source,
                                   *flags, '-std=c++17', '-o', tool])
    with tarfile.open(out/'operations-owners-inputs.tar.gz', 'w:gz') as archive:
        for name in shlex.split(dependencies.read_text().replace('\\\n', ' '))[1:]:
            path = Path(name).resolve()
            if path.is_relative_to(ROOT): archive.add(path, arcname=str(path.relative_to(ROOT)))
    # Use the stock decoder for native call edges, including inline assembly
    # absent from the LLVM call graph. Keep every decoded byte in scratch.
    callers = work/'native-callers.dis'
    callers.write_bytes(run('native-callers', ['objdump', '-d', '-z', '--no-show-raw-insn', elf]))
    data = run('operations-owners', [tool, ir, optimized, elf, '--native-calls', callers,
                                    'inode_operations', 'proto_ops', 'sched_class'])
    (out/'operations-owners.json.gz').write_bytes(gzip.compress(data))
    (out/'operations-owners.cpp.gz').write_bytes(gzip.compress(source.read_bytes()))
    for name in ['native_constant_entry.h', 'native_entry_convention.h', 'native_table_entry.h']:
        (out/(name+'.gz')).write_bytes(gzip.compress((ROOT/'tools/componentizer/native_set'/name).read_bytes()))
    return json.loads(data)['methods']


def attach_shared(commands, records):
    for command in commands:
        command.pop('_shared_object', None)
        command.pop('_shared_refused', None)
        if command.get('op') != 'prepare' or 'shared_object' not in command:
            continue
        table = command.pop('shared_object')
        command['op'] = 'prepare_global'
        command['_shared_object'] = table
        eligible = {row['function'] for row in records if row['table'] == table and row['eligible']}
        if not command.get('bindings') or any(member['function'] not in eligible for member in command['bindings']):
            command['_shared_refused'] = 'method_not_exclusive_to_shared_object'
