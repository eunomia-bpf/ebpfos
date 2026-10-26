#!/usr/bin/env python3
"""Source-written types do not depend on exact permissions or imply safety."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess

SOURCE = '''
struct leaf { unsigned long value; };
struct holder { struct leaf *next; unsigned long other; };
struct wide { unsigned long first, second; };
unsigned long read_only(struct leaf *p) { return p->value; }
void fixed(struct leaf *p, unsigned long x) { p->value=x; }
void indexed(struct leaf *p, unsigned long i, unsigned long x) { p[i].value=x; }
void loaded(struct holder *p, unsigned long x) { p->next->value=x; }
void publish(struct holder *p, struct leaf *q) { p->next=q; }
void bulk(struct wide *p, struct wide *q) { __builtin_memcpy(p,q,sizeof(*p)); }
void erased(void *p, unsigned long x) { *(unsigned long *)p=x; }
void outside(struct holder *p) { *(unsigned long *)((char *)p+200)=1; }
void opaque(struct holder *p) { asm volatile(""::"r"(p):"memory"); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    source = out / 'source.c';source.write_text(SOURCE)
    commands = []
    def run(argv):
        argv = list(map(str, argv));result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
    run(['clang-18', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', out/'types.o'])
    run(['clang-18', '-O1', '-g', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', out/'frontend.bc'])
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out/'frontend.bc', '-o', out/'source.bc'])
    for mode in ('plain', 'types'):
        folder = out/mode;folder.mkdir(exist_ok=True)
        run([args.tool.resolve(), '--input', out/'source.bc', '--btf', out/'types.o',
             '--table', folder/'scalar.tsv', '--report', folder/'sites.tsv',
             '--load-table', folder/'fields.tsv',
             *(['--write-types', folder/'types.tsv'] if mode == 'types' else [])])
    records = list(csv.DictReader((out/'types/types.tsv').open(), delimiter='\t'))
    rows = []
    def check(name, condition):
        assert condition, name
        rows.append(dict(check=name, passed=1, verifier_runs=0))
    def types(name):
        return {row['type'] for row in records if row['function'] == name and row['btf_id'] != '0'}
    for leaf in ('scalar.tsv', 'sites.tsv', 'fields.tsv'):
        check('unchanged_' + leaf, (out/'plain'/leaf).read_bytes() == (out/'types'/leaf).read_bytes())
    check('read_grants_no_written_type', not types('read_only'))
    check('ordinary_source_write', types('fixed') == {'leaf'})
    check('unbounded_index_still_names_type', types('indexed') == {'leaf'})
    check('loaded_pointer_names_pointee_only', types('loaded') == {'leaf'})
    check('pointer_store_names_container_only', types('publish') == {'holder'})
    check('wide_copy_names_destination_type', types('bulk') == {'wide'})
    check('erased_pointer_stays_unresolved', not types('erased'))
    check('leading_object_does_not_name_enclosing_write', not types('outside'))
    check('opaque_writer_stays_explicit', any(row['function'] == 'opaque' and row['source'] == 'callee_or_opaque_effect' for row in records))
    with (out/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, rows[0], lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), verifier_runs=0)))


if __name__ == '__main__':
    main()
