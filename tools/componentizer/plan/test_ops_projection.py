#!/usr/bin/env python3
"""Host diagnostics for BTF owner paths, including source/BTF layout drift."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'constructor', 'work', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    # Keep each attempt's inputs and diagnostics; reruns use another directory.
    out.mkdir(parents=True, exist_ok=False)
    commands, rows = [], []

    def pack(name, data):
        (out/(name+'.gz')).write_bytes(gzip.compress(data))

    def run(label, argv, accepted=True):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        pack(label+'.log', r.stdout+r.stderr)
        pack('commands.json', json.dumps(commands, indent=2).encode())
        assert (r.returncode == 0) == accepted, (label, r.stderr)
        return r

    for name in ['constructor_fixture.h', 'constructor_source_fixture.c', 'constructor_execute_fixture.c',
                 'ops_projection.cpp', 'ops_owner_path.h', 'ops_publication.h', 'test_ops_projection.py']:
        pack(name, (HERE/name).read_bytes())
        (work/name).write_bytes((HERE/name).read_bytes())
    for name, tool in [('ops-projection', a.tool), ('ops-constructor', a.constructor)]:
        pack(name, tool.read_bytes())
    run('source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', work/'constructor_source_fixture.c', '-o', work/'source.bc'])
    double_source=(HERE/'constructor_source_fixture.c').read_text().replace(
        'struct constructor_desc *description)', 'struct constructor_desc **input)').replace(
        '{\n if(!description', '{\n struct constructor_desc *description=*input;\n if(!description')
    (work/'double-source.c').write_text(double_source)
    pack('double-source.c', double_source.encode())
    run('double-source', ['clang-18', '-O2', '-g', '-emit-llvm', '-c', work/'double-source.c', '-o', work/'double-source.bc'])
    header = (HERE/'constructor_fixture.h').read_text()
    for name, text in [('valid', header),
                       ('offset-drift', header.replace(' struct constructor_owner *owner;\n const struct constructor_ops *operations;',
                                                      ' const struct constructor_ops *operations;\n struct constructor_owner *owner;')),
                       ('volatile', header.replace('*owner;', '* volatile owner;'))]:
        directory = work/name
        directory.mkdir()
        (directory/'constructor_fixture.h').write_text(text)
        (directory/'constructor_execute_fixture.c').write_bytes((HERE/'constructor_execute_fixture.c').read_bytes())
        pack(name+'-fixture.h', text.encode())
        run(name+'-compile', ['clang-18', '-O2', '-g', '-c', directory/'constructor_execute_fixture.c', '-o', directory/'types.o'])
        run(name+'-btf', ['pahole', '--btf_encode_detached='+str(directory/'types.btf'), directory/'types.o'])
        pack(name+'.btf', (directory/'types.btf').read_bytes())
    for label, path, owner, member, types, accepted in [
        ('valid', 'owner', 'constructor_owner', 'operations', 'valid', True),
        ('offset-drift', 'owner', 'constructor_owner', 'operations', 'offset-drift', False),
        ('volatile', 'owner', 'constructor_owner', 'operations', 'volatile', False),
        ('scalar', 'valid', 'constructor_owner', 'operations', 'valid', False),
        ('missing', 'absent', 'constructor_owner', 'operations', 'valid', False),
        ('empty-member', 'owner.', 'constructor_owner', 'operations', 'valid', False),
        ('embedded-path', 'owner.operations', 'constructor_owner', 'operations', 'valid', False),
        ('wrong-owner', 'owner', 'constructor_desc', 'operations', 'valid', False),
        ('scalar-target', 'owner', 'constructor_owner', 'unrelated', 'valid', False),
        ('double-pointer-root', 'owner', 'constructor_owner', 'operations', 'valid', False),
    ]:
        source=work/('double-source.bc' if label=='double-pointer-root' else 'source.bc')
        r = run(label, [a.tool.resolve(), '--input', source, '--function', 'original_constructor',
                       '--table', 'original_operations', '--btf', work/types/'types.btf',
                       '--owner-btf', work/'valid/types.btf', '--path', path, '--owner', owner,
                       '--member', member, '--name', 'owner_operations', '--out', work/(label+'.bc'),
                       '--report', work/(label+'.json')], accepted)
        assert (work/(label+'.bc')).exists() == accepted
        rows.append(dict(case=label, rc=r.returncode, accepted=int(accepted), diagnostic=r.stderr.decode().strip()))
    run('lower', [a.constructor.resolve(), '--input', work/'source.bc', '--projection', work/'valid.bc',
                  '--function', 'original_constructor', '--table', 'original_operations', '--lens', 'owner_operations',
                  '--name', 'bound_constructor', '--out', work/'bound.bc', '--report', work/'lowering.json'])
    run('host-build', ['clang-18', '-O2', work/'source.bc', work/'bound.bc', work/'constructor_execute_fixture.c', '-o', work/'host'])
    run('host-execute', [work/'host'])
    rows.append(dict(case='64 source-effect and refused-NULL-owner comparisons', rc=0, accepted=1,
                     diagnostic='host execution only'))
    for name in ['source.bc', 'double-source.bc', 'valid.bc', 'valid.json', 'bound.bc', 'lowering.json', 'host']:
        pack(name, (work/name).read_bytes())
    with (out/'controls.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
