"""Fold complete local constant copies while retaining their exact bytes."""
import argparse
import gzip
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        result.check_returncode()
        return result.stdout

    driver = out / 'driver.c'
    driver.write_text('''#include <stdio.h>
extern void fill(unsigned char *,unsigned long);
int main(void){for(unsigned x=0;x<256;++x){unsigned char out[23];fill(out,x);
for(unsigned j=0;j<23;++j)printf("%02x",out[j]);puts("");}return 0;}
''')
    data = bytes((n * 37 + 11) & 255 for n in range(19))
    cases = ['full', 'slice', 'zero', 'null-pointer', 'named-address', 'nonstack',
             'mutable', 'interposable', 'externally-initialized', 'external',
             'relocation', 'poison', 'volatile', 'dynamic', 'out-of-bounds']
    for case in cases:
        folder = out / case
        folder.mkdir()
        pool = '@pool = private unnamed_addr constant [19 x i8] [' + ','.join('i8 ' + str(n) for n in data) + ']'
        length, start, copied = 19, 0, data
        if case == 'slice':
            length, start, copied = 11, 3, data[3:14]
        if case == 'zero':
            length, copied = 0, b''
        if case == 'null-pointer':
            pool = '@pool = private unnamed_addr constant {i64,ptr} {i64 -1,ptr null}'
            length, copied = 16, bytes([255] * 8 + [0] * 8)
        if case == 'mutable':
            pool = pool.replace('constant', 'global')
        if case == 'named-address':
            pool = pool.replace('unnamed_addr ', '')
        if case == 'interposable':
            pool = pool.replace('private', 'weak')
        if case == 'externally-initialized':
            pool = pool.replace('constant', 'externally_initialized constant')
        if case == 'external':
            pool = '@pool = external unnamed_addr constant [19 x i8]'
        if case == 'relocation':
            pool = '@other = external global i64\n@pool = private unnamed_addr constant {ptr,i64} {ptr @other,i64 5}'
            length = 16
        if case == 'poison':
            pool = '@pool = private unnamed_addr constant [19 x i8] poison'
        if case == 'out-of-bounds':
            start = 3
        source = folder / 'input.ll'
        volatile = 'true' if case == 'volatile' else 'false'
        size = '%dynamic' if case == 'dynamic' else str(length)
        destination = '%out' if case == 'nonstack' else '%local'
        final_copy = '' if case == 'nonstack' else ' call void @llvm.memcpy.p0.p0.i64(ptr %out,ptr %local,i64 23,i1 false)\n'
        source.write_text('''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"
''' + pool + '''
declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1 immarg)
declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)
define void @fill(ptr %out,i64 %x){
 %local = alloca [23 x i8],align 8
 %byte = trunc i64 %x to i8
 call void @llvm.memset.p0.i64(ptr ''' + destination + ''',i8 %byte,i64 23,i1 false)
 %dynamic = and i64 %x,15
 %dest = getelementptr i8,ptr ''' + destination + ''',i64 2
 %src = getelementptr i8,ptr @pool,i64 ''' + str(start) + '''
 call void @llvm.memcpy.p0.p0.i64(ptr align 1 %dest,ptr align 1 %src,i64 ''' + size + ',i1 ' + volatile + ''')
''' + final_copy + ''' ret void
}
''')
        expected = case in ['full', 'slice', 'zero', 'null-pointer', 'named-address', 'nonstack']
        count = int(run(case + '-lower', [args.tool.resolve(), source, folder / 'after.bc']))
        assert count == int(expected), (case, count)
        if expected:
            text = run(case + '-ir', ['llvm-dis-18', folder / 'after.bc', '-o', '-']).decode()
            assert text.count('@pool') == 1, 'dead source addresses must not keep a nonexistent native object live'
            run(case + '-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', folder / 'after.bc', '-o', folder / 'after.o'])
            outputs = []
            for arm, module in [('before', source), ('after', folder / 'after.bc')]:
                run(case + '-' + arm + '-build', ['clang-18', '-O2', module, driver, '-o', folder / arm])
                outputs.append(run(case + '-' + arm + '-execute', [folder / arm]))
            wanted = '\n'.join((bytes([x] * 2) + copied + bytes([x] * (21 - len(copied)))).hex() for x in range(256)) + '\n'
            assert outputs[0] == outputs[1] == wanted.encode(), case
        else:
            run(case + '-unchanged', ['llvm-diff-18', source, folder / 'after.bc'])
        rows.append(dict(case=case, lowered=count, host_comparisons=256 if expected else 0))
    (out / 'results.json').write_text(json.dumps(rows, indent=2) + '\n')
    print(json.dumps(rows))
