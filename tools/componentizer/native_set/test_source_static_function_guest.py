"""Bind an original source import against a real kernel and record both loads."""
from functools import partial
from tools.common import run_labeled
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

import pytest
from tools.aot.bind_koperations import prepare
from tools.kvm_guest import guest


@pytest.mark.guest
def test_source_static_function_guest(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'native', 'image', 'source-btf', 'codegen',
                 'census-unit', 'koperation-ids', 'exporter', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--function', required=True)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        commands.append(dict(label=label, argv=command, rc=result.returncode))
        (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        (out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        result.check_returncode()
        return result.stdout
    run = partial(run_labeled, commands=commands, out=out)

    bound = work/'bound.bc'
    changed = run('bind', [toolchain.path('test-native_set-test_source_static_functions'),
                          args.source.resolve(), args.native.resolve(), bound]).stdout
    assert int(changed) > 0
    binding = run('koperation-bindings', [args.koperation_ids.resolve(),
                                        args.source_btf.resolve(), args.native.resolve()]).stdout
    bindings = {int(row['old_id']): {key: int(value) for key, value in row.items()}
                for row in csv.DictReader(io.StringIO(binding.decode()))}
    files, launch = {}, ''
    for arm, source in [('before', args.source.resolve()), ('after', bound)]:
        folder = work/arm
        folder.mkdir(exist_ok=True)
        run(arm+'-entry', [args.census_unit.resolve(), source, args.function, folder/'load.bc']).stdout
        run(arm+'-codegen', [args.codegen.resolve(), '-mcpu=v4', '-stack-size-section',
                            folder/'load.bc', '-o', folder/'program.o']).stdout
        entry = dict(object=str(folder/'program.o'), program='__wk_load_test',
                     target=args.function, tier='auto')
        prepare([entry], bindings, folder/'load', codegen=args.codegen.resolve())
        paths = json.loads((folder/'load/export/files.json').read_text())
        files.update({arm+'/'+name: Path(path) for name, path in paths.items()})
        launch += (f'cd /{arm}\n/image_export /{arm}/image.tsv /output/{arm}'
                   f' > /output/{arm}.stdout 2> /output/{arm}.stderr\n'
                   f'echo $? > /output/{arm}.rc\n')
    files['image_export'] = args.exporter.resolve()
    launch += '/bin/busybox dmesg > /output/kernel.log\n'
    guest(work/'guest', out, args.image.resolve(), files, launch,
          'binding', memory_mib=1024, timeout_seconds=300, retire_staging=True)
    # Admission and export are different observations. Retain the export
    # error instead of turning the successful trusted load into a native tier.
    results = []
    for arm in ['before', 'after']:
        path = out/'binding'/arm/'loads.csv.gz'
        rows = list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        assert len(rows) == 1
        results.append(dict(arm=arm, **rows[0]))
    assert results[0]['load_error'] != '0', results
    assert results[1]['load_error'] == '0', results
    assert results[1]['tier'] in ['trusted', 'verified'], results
    with (out/'loads.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(results)
