#!/usr/bin/env python3
"""Run compiled BTF/version and field-owner tools on real Clang BTF fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import csv
import sys
from tools import toolchain
from tools.componentizer.btf.btf_report import read_btf


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('tools', type=Path, nargs='?')
    args = parser.parse_args()
    tools = args.tools.resolve() if args.tools else toolchain.path('btf-versions').parent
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
            summary = json.loads(subprocess.check_output([tools/'btf-versions', '--field-summary',
                '--btf', obj, '--elf', obj, '--out', '-'], text=True))
            sample = summary['type_versions']['sample'][0]
            assert next(field for field in sample['fields'] if field[0]=='next')[1] == 'ptr(struct sample)'
            assert next(field for field in sample['fields'] if field[0]=='(anon)')[1].startswith('union#')
            assert json.loads(summary['functions']['access'][0]['canonical_prototype'])[2] == ['ptr(struct sample)']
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
    print('Compiled BTF: bit widths, add-field versions, anonymous typedefs, interfaces: OK')

if __name__ == '__main__':
    main()
