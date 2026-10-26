"""Derive copyable operations tables from the configured image's complete IR."""
import gzip
import json
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tables(ir, work, out, run):
    tool = work/'operations-tables'
    source = ROOT/'tools/componentizer/operations_tables.cpp'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'core', 'irreader'], text=True))
    run('operations-reader-build', ['clang++-18', '-O2', source, *flags, '-std=c++17', '-o', tool])
    data = run('operations-reader', [tool, Path(ir).resolve(), 'inode_operations', 'proto_ops', 'sched_class'])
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
        command['_tables'] = [dict(symbol=table['symbol'], type=table['type'])
                              for table in relevant if table['eligible']]
        command['_table_refusals'] = [dict(symbol=table['symbol'], barriers=table['barriers'])
                                      for table in relevant if not table['eligible']]
