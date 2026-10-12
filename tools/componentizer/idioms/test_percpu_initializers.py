#!/usr/bin/env python3
"""CPU template initializers and GS stores contribute to one field fact."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('tool', 'baseline', 'bindings', 'assembly', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]

    def run(label, command, env=None):
        result = subprocess.run(list(map(str, command)), capture_output=True, env=env)
        (args.out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()

    def table(path):
        return list(csv.DictReader(path.open(), delimiter='\t'))

    # Resolve actual ELF DATASEC offsets with libbpf, as image bindings do.
    resolve = args.out/'resolve.c'
    resolve.write_text('''#include <bpf/libbpf.h>
#include <bpf/btf.h>
#include <stdio.h>
int main(int argc,char **argv) {
 struct bpf_object *o=bpf_object__open_file(argv[1],0);
 if(libbpf_get_error(o))return 1;
 unsigned n;const void *p=btf__raw_data(bpf_object__btf(o),&n);
 FILE *f=fopen(argv[2],"wb");if(!f)return 2;
 int ok=fwrite(p,1,n,f)==n;fclose(f);bpf_object__close(o);return !ok;
}
''')
    run('resolve-build', ['cc', '-I', root/'kernel/tools/lib', '-I', root/'kernel/tools/include',
                         resolve, '-l:libbpf.so.1', '-lelf', '-lz', '-o', args.out/'resolve'])
    summary = []
    for name, array, initial in [('null', False, '0'), ('object', False, '&target'),
                                 ('poison', False, '(struct node *)256'),
                                 ('array', True, '{&target,0}')]:
        work = args.out/name
        work.mkdir(exist_ok=True)
        declaration = 'struct node *cpu_link' + ('[2]' if array else '')
        common = 'typedef unsigned long word; struct node { struct node *next; }; struct node target;\n'
        reference = common + declaration + ';\n'
        reference += 'struct __percpu_layout { struct node *cpu_link' + ('[2]' if array else '') + '; };\n'
        reference += 'struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));\n'
        reference += 'word bpf_ebpfos_kop_percpu_area_store64(void *p) { return 0; }\n'
        source = common + declaration + ' __attribute__((section(".data..percpu"))) = ' + initial + ';\n'
        source += 'void clear(void) { asm volatile("movq $0,%%gs:%0":"=m"(cpu_link' + ('[1]' if array else '') + ')); }\n'
        (work/'reference.c').write_text(reference)
        (work/'source.c').write_text(source)
        run(name+'-btf', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', work/'reference.c', '-o', work/'reference.o'])
        run(name+'-layout', [args.out.resolve()/'resolve', work/'reference.o', work/'reference.btf'])
        run(name+'-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', work/'source.c', '-o', work/'source.bc'])
        env = dict(os.environ, EBPFOS_TYPE_BTF=str((work/'reference.btf').resolve()))
        run(name+'-lower', ['opt-18', '-load-pass-plugin='+str(args.bindings.resolve()),
                           '-load-pass-plugin='+str(args.assembly.resolve()),
                           '-passes=ebpfos-koperation-bindings,p-x86-lower,verify',
                           work/'source.bc', '-o', work/'lowered.bc'], env)
        for form in ('source', 'lowered'):
            identity = hashlib.sha256((work/(form+'.bc')).read_bytes()).hexdigest()
            for label, tool in [('baseline', args.baseline), ('fixed', args.tool)]:
                prefix = work/(form+'-'+label)
                run(name+'-'+form+'-'+label, [tool.resolve(), '--input', work/(form+'.bc'),
                    '--btf', work/'reference.btf', '--table', str(prefix)+'.scalar',
                    '--load-table', str(prefix)+'.load', '--report', str(prefix)+'.sites',
                    '--pointer-table', str(prefix)+'.pointers', '--nullability', str(prefix)+'.facts'])
            assert identity == hashlib.sha256((work/(form+'.bc')).read_bytes()).hexdigest()
            for extension in ('scalar', 'load', 'sites', 'pointers'):
                assert (work/(form+'-baseline.'+extension)).read_bytes() == (work/(form+'-fixed.'+extension)).read_bytes()
            facts = table(work/(form+'-fixed.facts'))
            field = next(row for row in facts if row['type']=='__percpu_layout')
            assert field['field'] == ('cpu_link[]' if array else 'cpu_link'), field
            assert field['initializers'] == ('2' if array else '1'), field
            assert field['writes'] == ('1' if form=='lowered' else '0'), field
            assert int(field['nulls']) == (1 if name in ('null','array') else 0) + (form=='lowered'), field
            if name=='poison':
                assert field['integer_addresses']=='1', field
            assert all(row['effective_nullable']=='1' and row['candidate_nonnull']=='0' for row in facts)
            summary.append(dict(case=name, form=form, initializers=int(field['initializers']),
                                nulls=int(field['nulls']), passed=True))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2))
    print('CPU_INITIALIZERS', len(summary))


if __name__ == '__main__':
    main()
