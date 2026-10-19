"""Compose checked C register interfaces in their owning native units."""
import gzip
import json
import shlex
import subprocess
from collections import defaultdict
from pathlib import Path


def export_interfaces(*, catalog, registry, base, source, work, out, helper,
                      replacements, run):
    from runtime.imports import records, REGISTRATIONS
    from runtime.source_names import source_manifest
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
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    tool = work/'export-body-abi'
    run('native-abi-tool', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        helper/'export_body_abi.cpp', '-o', tool])
    current = dict(item.split('=', 1) for item in replacements)
    fragments = []
    reports = []
    for index, (member, functions) in enumerate(sorted(units.items())):
        original = str(base/member)
        requests = work/(str(index)+'.functions')
        requests.write_text(''.join(name+'\n' for name in functions))
        exported = work/(str(index)+'.o')
        fragment = work/(str(index)+'.def')
        result = json.loads(run('native-abi-export-'+str(index), [tool,
            current.get(original, original), catalog, '--interfaces='+str(requests), exported, fragment]))
        reports.append(dict(member=str(member), functions=functions, result=result))
        (out/'native-abi-interfaces.json.gz').write_bytes(gzip.compress(json.dumps(reports).encode()))
        if any(row['status'] == 'exported' for row in result['entries']):
            current[original] = str(exported)
        if any(row['status'] in {'exported', 'retained'} for row in result['entries']):
            fragments.append(fragment.read_text())
    combined = work/'native-set.def'
    combined.write_text(Path(registry).read_text().rstrip()+'\n'+''.join(fragments))
    return combined, [name+'='+target for name, target in current.items()]
