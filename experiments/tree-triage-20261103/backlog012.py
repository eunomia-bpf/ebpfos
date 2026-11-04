"""Exercise the shared owner identity with the real catalog reader and join.

This committed experiment uses the existing syscall/CU fixture and tool builder.
Guest execution covers catalog production/consumption, not BPF replacement.
"""
import argparse
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tests.toolchain import build
from runtime.tests.test_minimal_components_kvm import syscall_fixture, check_syscall_components
from runtime.link import components
from runtime.link.image import source_copies
from tools.kvm_guest import guest, wait_for_guest_memory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--mode', choices=('before', 'after'), required=True)
    parser.add_argument('--kernel-image', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    fixture = out/'syscalls'
    if args.mode == 'before':
        syscall_fixture(fixture)
    reader = build('component_link/link_units.cpp')
    (out/(args.mode+'-reader.json')).write_text(json.dumps(str(reader))+'\n')
    command = [reader, fixture/'source.bc', fixture/'native', '--source-module', fixture/'extra.bc']
    default = json.loads(subprocess.check_output([*command, '--components']))
    viewed = json.loads(subprocess.check_output([*command, '--task-view']))
    check_syscall_components(default, viewed)
    entries = []
    for row in viewed['functions']:
        for origin in row.get('native_definition_sources', []):
            scope = dict(name=origin['source_function'], file=origin['file'],
                         line=origin['line'], unit=origin['unit'])
            entries.append(dict(object=str(fixture/'native'), program=row['function'],
                target=row['function'], source_sections=['.text'],
                scope_records={row['function']: dict(source_origins={row['function']:
                    dict(definition=scope, inlined=[], source_owners=[])})}))
    joined = source_copies(entries, viewed)
    assert joined and all(entry['scope_records'][entry['target']]['source_copy']['observed']
                          for entry in joined)
    result = dict(default=default, viewed=viewed, joined=joined)
    (out/(args.mode+'.json')).write_text(json.dumps(result, sort_keys=True)+'\n')
    if args.mode == 'before':
        return
    assert result == json.loads((out/'before.json').read_text())
    # Literal protocol order; source display names and native spellings differ.
    origin = dict(native_symbol='native.root', unit='unit.c', file='header.h',
                  line=37, source_function='source_root', name='source_root')
    assert components.source_identity(origin) == ('unit.c', 'header.h', 37, 'source_root')
    assert components.source_identity(origin, 'name') == ('unit.c', 'header.h', 37, 'source_root')
    assert json.dumps([origin['native_symbol'], *components.source_identity(origin)],
                      separators=(',', ':')) == '["native.root","unit.c","header.h",37,"source_root"]'
    assert components.source_identity(dict(origin, unit='other.c')) != components.source_identity(origin)
    assert components.source_identity({}) == (None, None, None, None)
    files = {'before-reader': Path(json.loads((out/'before-reader.json').read_text())),
             'after-reader': reader, 'source.bc': fixture/'source.bc',
             'extra.bc': fixture/'extra.bc', 'native': fixture/'native'}
    for binary in (files['before-reader'], reader):
        for match in re.finditer(r'(?:=>\s+|^\s*)(/[^\s]+)',
                                  subprocess.check_output(['ldd', binary], text=True), re.M):
            files[match[1].lstrip('/')] = Path(match[1])
    launch = ['set -e']
    for mode in ('before', 'after'):
        for label, option in (('plain', ''), ('components', '--components'), ('view', '--task-view')):
            launch.append('/'+mode+'-reader /source.bc /native --source-module /extra.bc '+
                          option+' > /output/'+mode+'-'+label+'.json')
    for label in ('plain', 'components', 'view'):
        launch.append('/bin/busybox cmp /output/before-'+label+'.json /output/after-'+label+'.json')
    subprocess.run(['free', '-g'], check=True)
    wait_for_guest_memory('TREE BACKLOG-012', minimum=12)
    guest(out/'work', out/'kvm', args.kernel_image, files, '\n'.join(launch),
          'owners', retire_staging=True)
    raw = out/'kvm/owners'
    assert gzip.decompress((raw/'launch.rc.gz').read_bytes()).strip() == b'0'
    for label in ('plain', 'components', 'view'):
        before = gzip.decompress((raw/('before-'+label+'.json.gz')).read_bytes())
        after = gzip.decompress((raw/('after-'+label+'.json.gz')).read_bytes())
        assert before == after
    print('PASS: host catalog/join unchanged; literal selector order; six guest reader calls; three byte-identical pairs', flush=True)


if __name__ == '__main__':
    main()
