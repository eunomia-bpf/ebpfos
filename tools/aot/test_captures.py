"""A different source fallback cannot displace a patched native implementation."""
import csv
import json
import subprocess

import pytest

from tests.toolchain import build
from tools.aot.capture_sites import bind
from tools.aot.link import link


def test_only_recorded_bisection_defect_can_omit_a_body(tmp_path):
    native = tmp_path/'native.c'
    native.write_text('int first(void){return 17;} int second(void){return 19;}\n'
        'asm(".pushsection runtime_ptr_USER_PTR_MAX,\\"a\\"\\n.long first-.\\n.popsection");\n')
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', native, '-o', tmp_path/'native.o'], check=True)
    prepared = tmp_path/'prepared'
    unit = prepared/'0'
    unit.mkdir(parents=True)
    fallback = unit/'source.c'
    fallback.write_text('int first(void){return -524;}\n')
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O1', '-emit-llvm', '-c',
                    fallback, '-o', unit/'source.bc'], check=True)
    (prepared/'preparation.csv').write_text('id,function,status\n0,first,prepared\n')
    replacements = []
    for name, body in [('first', -524), ('second', 19)]:
        source = tmp_path/(name+'.c')
        source.write_text(f'int {name}(void){{return {body};}}\n')
        obj = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                        '-c', source, '-o', obj], check=True)
        replacements.append(dict(function=name, object=str(obj), tier='trusted'))
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps(replacements))
    selected = tmp_path/'selected.json'
    compiler = build('../aot/census_unit.cpp')
    with pytest.raises(ValueError, match='no bound source capture: first'):
        bind(tmp_path/'native.o', prepared, manifest, compiler, selected)
    refusals = tmp_path/'refusals.csv'
    with pytest.raises(ValueError, match='AOT pipeline bug:.*first'):
        bind(tmp_path/'native.o', prepared, manifest, compiler, selected, refusals)
    defects = tmp_path/'bisection.json'
    defects.write_text(json.dumps(dict(open_defects=[dict(function='first',
        cause_class='source definition binding mismatch',
        reason='source fallback lacks the observed native runtime patch')])) )
    bind(tmp_path/'native.o', prepared, manifest, compiler, selected, refusals, defects=defects)
    assert [r['function'] for r in csv.DictReader(refusals.open())] == ['first']
    entries = json.loads(selected.read_text())
    assert [e['function'] for e in entries] == ['second']
    link(tmp_path/'native.o', tmp_path/'image.o', tmp_path/'tiers.csv', replacements=entries)
    main = tmp_path/'main.c'
    main.write_text('extern int first(void),second(void);\n'
                    'int main(void){return first()!=17 || second()!=19;}\n')
    subprocess.run(['clang-18', main, tmp_path/'image.o', '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
    # Removing a repaired defect also removes permission to omit the body.
    defects.write_text(json.dumps(dict(open_defects=[])))
    with pytest.raises(ValueError, match='AOT pipeline bug:.*first'):
        bind(tmp_path/'native.o', prepared, manifest, compiler, selected, refusals, defects=defects)
