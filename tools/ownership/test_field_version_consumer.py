#!/usr/bin/env python3
"""Check C++ field declarations against versions published from real BTF."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from btf_report import read_btf


def main():
    tools, consumer = (Path(arg).resolve() for arg in sys.argv[1:])
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        source, obj = work/'fixture.c', work/'fixture.o'
        source.write_text('struct object { unsigned value; unsigned epoch; };\n'
                          'void put(struct object *p) { p->value = 1; }\n')
        subprocess.run(['clang', '-target', 'bpf', '-O0', '-g', '-c', source, '-o', obj], check=True)
        layout = read_btf(obj, elf=obj, tool=tools/'btf-versions')['type_versions']['object'][0]
        manifest = work/'manifest.json'
        manifest.write_text(json.dumps(dict(components=[dict(id='struct:object',
            object_type='object', owned_type_version=layout['version'],
            field_accesses=dict(value=dict(writers=['put'], writer_sources=['fixture.c'])))])))
        ownership, summary = work/'ownership.tsv', work/'summary.json'
        subprocess.run([tools/'field-ownership', '--manifest', manifest, '--btf', obj,
                        '--elf', obj, '--out', ownership, '--summary', summary],
                       check=True, stdout=subprocess.DEVNULL)
        functions, bindings, fields = work/'functions.tsv', work/'bindings.tsv', work/'fields.tsv'
        functions.write_text('id\tfunction\tsource\tunit\n1\tput\tfixture.c\tfixture.bc\n')
        bindings.write_text('id\tcallee\tbinding\n')
        def declarations():
            subprocess.run([consumer, obj, bindings, work/'register.inc', work/'register.tsv', '1',
                            '--functions', functions, '--ownership', ownership, '--fields-out', fields],
                           check=True, stdout=subprocess.DEVNULL)
            with fields.open() as stream:
                return list(csv.DictReader(stream, delimiter='\t'))
        accepted = declarations()
        assert len(accepted) == 1 and accepted[0]['type_version'] == layout['version']
        with ownership.open() as stream:
            reader = csv.DictReader(stream, delimiter='\t')
            columns, rows = reader.fieldnames, list(reader)
        # BTF IDs, member names and scalar spans alone cannot bind ownership
        # to the complete struct layout. Simulate a stale cached version.
        rows[0]['type_version'] = '0'*64
        with ownership.open('w') as stream:
            writer = csv.DictWriter(stream, columns, delimiter='\t', lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
        assert not declarations(), 'stale type version produced field-write declarations'
    print('C++ field consumer: matching BTF version accepted; stale ownership version emits no grants: OK')


if __name__ == '__main__':
    main()
