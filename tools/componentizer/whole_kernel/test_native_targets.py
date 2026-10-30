"""Real image BTF supplies hints; unresolved entries still reach the loader."""
import json
import subprocess

from tests.toolchain import build


def test_native_target_resolution(tmp_path):
    source = tmp_path/'source.c'
    source.write_text('long native_entry(long x){return x*3;}')
    image = tmp_path/'image.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c', source, '-o', image], check=True)
    entries, catalog, output = (tmp_path/(name+'.json') for name in ('entries', 'catalog', 'targets'))
    records = [dict(target='native_entry', object='compiler-output.o', program='load', tier='trusted')]
    entries.write_text(json.dumps(records))
    catalog.write_text(json.dumps(dict(functions=[dict(function='native_entry', native_definitions=['native_entry'])])))
    tool = build('whole_kernel/native_targets.cpp')
    subprocess.run([tool, image, entries, catalog, output], check=True)
    target = json.loads(output.read_text())
    assert not target['unbound']
    assert target['entries'][0]['target_btf_id'] > 0
    assert target['entries'][0]['source_function'] == 'native_entry'
    records.append(dict(target='missing', object='missing.o', program='missing', tier='trusted'))
    entries.write_text(json.dumps(records))
    result = subprocess.run([tool, image, entries, catalog, output])
    assert result.returncode == 0
    target = json.loads(output.read_text())
    assert target['unbound'] == [dict(source='missing', native_definitions=[], reason='native BTF entry missing')]
    assert target['entries'][1] == records[1]
