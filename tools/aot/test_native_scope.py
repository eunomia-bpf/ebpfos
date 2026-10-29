"""Assembly origin cannot undo successful emission; actual ELF bodies still link."""
import csv
import gzip
import json
import subprocess

from tools.aot.link import link
from tools.aot.native_scope import retain


def test_emitted_assembly_bodies_keep_their_exported_tier(tmp_path):
    native = tmp_path/'native.c'
    native.write_text('__attribute__((section(".noinstr.text.assembly"))) int assembly(void){return 7;}'
        '__attribute__((section(".noinstr.text.assembly_second"))) int assembly_second(void){return 11;}'
        'int caller(void){return 9;}\n')
    subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', native, '-o', tmp_path/'native.o'], check=True)
    entries = []
    for name, body, new in [('assembly', 'return 99;', False),
            ('assembly_second', 'return 101;', False),
            ('caller', 'extern int assembly(void),assembly_second(void);'
                       'return assembly()+assembly_second()+5;', False),
            ('derived', 'return 13;', True)]:
        source = tmp_path/(name+'.c')
        source.write_text('int '+name+'(void){'+body+'}\n')
        obj = tmp_path/(name+'.o')
        subprocess.run(['clang-18', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                        '-c', source, '-o', obj], check=True)
        entries.append(dict(function=name, object=str(obj), tier='trusted', new=new))
    manifest, report = tmp_path/'manifest.json', tmp_path/'assembly.json.gz'
    manifest.write_text(json.dumps(entries))
    report.write_bytes(gzip.compress(json.dumps(dict(functions=[
        dict(function='assembly'), dict(function='assembly_second'),
        dict(function='derived')])).encode()))
    output, record = tmp_path/'selected.json', tmp_path/'native.csv'
    assert retain(manifest, tmp_path/'native.o', report, output, record) == 0
    rows = list(csv.DictReader(record.open()))
    assert rows == []
    selected = json.loads(output.read_text())
    assert {e['function'] for e in selected} == {'assembly', 'assembly_second', 'caller', 'derived'}
    result = link(tmp_path/'native.o', tmp_path/'image.o', tmp_path/'tiers.csv',
                  replacements=selected)
    assert result['trusted'] == 4 and result['native'] == 0
    main = tmp_path/'main.c'
    main.write_text('extern int assembly(void),caller(void),derived(void);'
                    'int main(void){return assembly()!=99||caller()!=205||derived()!=13;}')
    subprocess.run(['clang-18', main, tmp_path/'image.o', '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)

    # Neither an absent report nor an absent intermediate native image predicts
    # a compiler/JIT outcome. Existing build recipes can keep these arguments.
    assert retain(manifest, tmp_path/'absent.o', tmp_path/'absent.json.gz',
                  output, record) == 0
    assert json.loads(output.read_text()) == entries
