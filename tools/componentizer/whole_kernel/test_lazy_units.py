#!/usr/bin/env python3
"""Lazy extraction retains exact selected IR, source contracts and inventory IDs."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile


SOURCE = '''
typedef unsigned long word;
struct node { struct node *next; word value; };
volatile word storage[2] = {7, 11};
extern word foreign(word);
__attribute__((noinline)) word helper(word n) { return n + storage[0]; }
word recursive(word n) { return n ? recursive(n - 1) : helper(n); }
struct node *pointer_result(struct node *p) { return p->next; }
word other(word n) { return n * 3; }
word (*callback)(word) = other;
word root(word n, struct node *p) {
  return helper(n) + foreign(n) + callback(n) + pointer_result(p)->value;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    args = parser.parse_args()
    tool = args.tool.resolve()
    with tempfile.TemporaryDirectory(prefix='wk-lazy-units-') as tmp:
        work = Path(tmp)
        (work/'source.c').write_text(SOURCE)
        (work/'aliases.c').write_text(SOURCE + '''
word alias(word) __attribute__((alias("helper")));
word alias_root(word n) { return alias(n) + helper(n); }
extern volatile word data_alias[2] __attribute__((alias("storage")));
word data_root(word n) { return data_alias[n & 1]; }
''')
        (work/'data.c').write_text(SOURCE + '''
extern volatile word data_alias[2] __attribute__((alias("storage")));
word data_root(word n) { return data_alias[n & 1]; }
''')
        for source in ('source', 'aliases', 'data'):
            subprocess.run(['clang-18', '-O0', '-g', '-emit-llvm', '-c',
                            work/(source+'.c'), '-o', work/(source+'.bc')], check=True)
            subprocess.run(['llvm-dis-18', work/(source+'.bc'),
                            '-o', work/(source+'.ll')], check=True)
        cases = [('selected', 'source.bc', ['--select=0,4']),
                 ('shard', 'source.bc', ['--shard=1', '--shards=2', '--start=1', '--count=4']),
                 ('inventory', 'source.bc', ['--inventory']),
                 ('prepare', 'source.bc', ['--prepare']),
                 ('native pointer ABI', 'source.bc', ['--native-pointer-results', '--select=0,4']),
                 ('closure', 'source.bc', ['--select-function=root,recursive', '--direct-call-closure']),
                 ('aliases', 'aliases.bc', ['--select=5,6']),
                 ('data aliases', 'data.bc', ['--select=0,5']),
                 ('text', 'source.ll', ['--select=0,4'])]
        for label, source, selection in cases:
            outputs = []
            for lazy in (False, True, None):
                dest = work/(label+'-'+str(lazy))
                argv = [tool, '--input', work/source, '--out', dest, *selection]
                if lazy is not None:
                    argv.append('--lazy-input='+str(lazy).lower())
                measured = subprocess.run(argv, capture_output=True)
                assert measured.returncode == 0, (label, measured.stderr.decode())
                files = {p.name: p.read_bytes() for p in dest.iterdir()}
                outputs.append((measured.stdout, files))
                for p in dest.glob('*.bc'):
                    subprocess.run(['opt-18', '-passes=verify', p, '-disable-output'], check=True)
                    if label == 'native pointer ABI':
                        ir = subprocess.check_output(['llvm-dis-18', p, '-o', '-'], text=True)
                        assert 'ebpfos.native.pointer-results' in ir
            assert outputs[0] == outputs[1] == outputs[2], label
            assert outputs[0][1], label
            print(label, 'PASS')
        # Extraction after preparation must retain contracts on actual callees
        # when they become declarations, including body-derived result types.
        source = work/'prepare-True/linked.bc'
        outputs = []
        for lazy in (False, True):
            dest = work/('prepared-'+str(lazy))
            subprocess.run([tool, '--input', source, '--out', dest,
                            '--select=0,4', '--lazy-input='+str(lazy).lower()], check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            outputs.append({p.name: p.read_bytes() for p in dest.iterdir()})
        assert outputs[0] == outputs[1], 'prepared contracts'
        ir = subprocess.check_output(['llvm-dis-18', work/'selected-True/4.bc', '-o', '-'], text=True)
        assert 'declare' in ir and '@helper(' in ir and '@pointer_result(' in ir
        assert '@storage' in subprocess.check_output(
            ['llvm-dis-18', work/'selected-True/0.bc', '-o', '-'], text=True)
        with (work/'selected-True/functions-0.tsv').open() as stream:
            root = next(row for row in csv.DictReader(stream, delimiter='\t') if row['function']=='root')
        assert set(root['callees'].split(',')) == {'helper', 'foreign', 'pointer_result', 'other'}
        # The initializer needs the compiled function value. It does not
        # establish a closed target set for the mutable callback load.
        assert root['indirect'] == '1'
        print('prepared contracts', 'PASS')
