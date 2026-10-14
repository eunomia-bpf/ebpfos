#!/usr/bin/env python3
"""Run compiled BTF/version and field-owner tools on real Clang BTF fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import csv
from btf_report import read_btf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('tools', type=Path)
    args = parser.parse_args()
    tools = args.tools.resolve()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        source = '''
struct sample {
 union { unsigned value; unsigned alias; };
 unsigned words[2];
 struct sample *next;
 ADDED
};
typedef struct { unsigned long token; } wrapped;
struct bits { unsigned asid:16; unsigned need_flush:1; };
struct sample object;
wrapped wrapper;
struct bits flags;
int access(struct sample *p) { return p->value; }
'''
        outputs = []
        for label, added in [('old', ''), ('new', 'unsigned epoch;')]:
            c = work / (label + '.c')
            c.write_text(source.replace('ADDED', added))
            obj = work / (label + '.o')
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c,
                            '-o', obj], check=True)
            out = work / (label + '.json')
            subprocess.run([tools/'btf-versions', '--btf', obj, '--elf', obj,
                            '--out', out], check=True, stdout=subprocess.DEVNULL)
            outputs.append(json.loads(out.read_text()))
            # Consumers need a JSON-only stdout stream, with diagnostics separate.
            assert read_btf(obj, elf=obj, tool=tools/'btf-versions') == outputs[-1]
        old, new = (item['type_versions'] for item in outputs)
        assert old['sample'][0]['version'] != new['sample'][0]['version']
        assert old['wrapped'] == new['wrapped']
        assert old['bits'][0]['fields'][0][3] == 16
        assert old['bits'][0]['fields'][1][3] == 1
        assert outputs[0]['functions']['access'][0]['type_versions']['sample'] == old['sample'][0]['version']
        tagged = []
        for tag in ('user', 'rcu'):
            c, obj = work/(tag+'.c'), work/(tag+'.o')
            c.write_text('struct tagged { unsigned long __attribute__((btf_type_tag("'+tag+'"))) *value; };\n'
                         'struct tagged object;\n'
                         'int access(unsigned long __attribute__((btf_type_tag("'+tag+'"))) *p) { return p != 0; }\n')
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c, '-o', obj], check=True)
            tagged.append(read_btf(obj, elf=obj, tool=tools/'btf-versions'))
        assert tagged[0]['type_versions']['tagged'][0]['version'] != tagged[1]['type_versions']['tagged'][0]['version']
        for tag, report in zip(('user', 'rcu'), tagged):
            assert 'type_tag '+tag+'(' in report['type_versions']['tagged'][0]['fields'][0][1]
            assert 'type_tag '+tag+'(' in report['functions']['access'][0]['canonical_prototype']
        # Real Clang BTF emits FWD for a pointer target when its complete
        # definition is absent. The containing layout must retain the same
        # nominal pointer contract, without confusing struct and union tags.
        nominal = {}
        for label, declaration, kind, tag in [
            ('forward', 'struct target;', 'struct', ''),
            ('complete', 'struct target { unsigned value; };', 'struct', ''),
            ('changed', 'struct target { unsigned long values[3]; };', 'struct', ''),
            ('union', 'union target;', 'union', ''),
            ('tagged', 'struct target;', 'struct', '__attribute__((btf_type_tag("rcu")))'),
        ]:
            c, obj = work/(label+'.c'), work/(label+'.o')
            c.write_text(declaration+'\nstruct holder { '+kind+' target '+tag+' *next; };\n'
                         'struct holder object;\n'+
                         ('struct target backing;\n' if label in ('complete', 'changed') else ''))
            subprocess.run(['clang', '-target', 'bpf', '-g', '-O2', '-c', c, '-o', obj], check=True)
            report = read_btf(obj, elf=obj, tool=tools/'btf-versions')
            nominal[label] = report['type_versions']['holder'][0]['version']
            if label == 'forward':
                assert 'target' not in report['type_versions']
            elif label in ('complete', 'changed'):
                assert report['type_versions']['target'][0]['size'] == (4 if label == 'complete' else 24)
        assert nominal['forward'] == nominal['complete'] == nominal['changed']
        assert nominal['union'] != nominal['forward'] != nominal['tagged']
        version = old['sample'][0]['version']
        def access(writers=('writer',), sources=('sample.c',), ambiguous=()):
            return dict(readers=[], writers=list(writers), writer_sources=list(sources),
                        ambiguous_type_writers=list(ambiguous))
        fields = {'value': access(), 'words': access(),
                  'next': access(ambiguous=('writer',)), '@bit999': access()}
        manifest = dict(components=[dict(id='struct:sample', object_type='sample',
            owned_type_version=version, field_accesses=fields, offset_accesses={})])
        path = work/'manifest.json'
        def publish():
            path.write_text(json.dumps(manifest))
            subprocess.run([tools/'field-ownership', '--manifest', path, '--btf', work/'old.o',
                '--elf', work/'old.o', '--out', work/'fields.tsv', '--summary', work/'summary.json'],
                check=True, stdout=subprocess.DEVNULL)
            with (work/'fields.tsv').open() as stream:
                return {row['field']: row for row in csv.DictReader(stream, delimiter='\t')}
        rows = publish()
        assert rows['value']['reason'] == 'overlapping_btf_members' and not rows['value']['owning_component']
        assert rows['words']['status'] == 'single_source_candidate'
        assert rows['next']['reason'] == 'ambiguous_source_type' and not rows['next']['owning_component']
        assert rows['@bit999']['reason'] == 'unresolved_btf_field'
        for sources, expected in [(('one.c','two.c'),'multiple_writer_sources'),
                                  (('<unknown>',),'unknown_writer_source')]:
            fields['words'] = access(sources=sources)
            assert publish()['words']['reason'] == expected
        fields['words'] = access(writers=(),sources=())
        assert publish()['words']['status'] == 'no_writer'
        manifest['components'][0]['owned_type_version'] = new['sample'][0]['version']
        assert all(row['reason'] == 'type_version_mismatch' and not row['owning_component']
                   for row in publish().values())
    print('Compiled BTF: bit widths, add-field versions, anonymous typedefs, interfaces, and ownership ambiguity: OK')


if __name__ == '__main__':
    main()
