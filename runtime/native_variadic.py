"""Compose checked literal variadic interfaces in their original native units."""
import gzip
import json
import shlex
import subprocess
from collections import defaultdict
from pathlib import Path


def export_interfaces(*, profiles, registry, catalog, base, source, work, out,
                      helper, replacements, run):
    from runtime.source_names import source_manifest
    data = Path(profiles).read_bytes()
    rows = json.loads(gzip.decompress(data) if str(profiles).endswith('.gz') else data)
    if not isinstance(rows, list):
        raise ValueError('variadic profiles must be an array')
    groups = defaultdict(list)
    for row in rows:
        if row.get('reason') == '' and isinstance(row.get('callee'), str):
            groups[row['callee'].removeprefix('__ebpfos_direct_varargs_')].append(row)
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
    work.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    tool = work / 'variadic-word-entries'
    run('variadic-tool', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        '-I'+str(source/'tools/lib'), '-I'+str(source/'tools/include'),
        helper/'variadic_word_entries.cpp', '-l:libbpf.so.1', '-lelf', '-lz', '-lzstd', '-o', tool])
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
        dict(units=reports, refusals=refusals, copied_canonical_inputs=False)).encode()))
    return combined, [name+'='+target for name, target in current.items()]
