"""MUL defines CF/OF; other flag observations retain assembly for the backend."""

import argparse

import gzip

import json

from pathlib import Path

import subprocess

rows = []


def main():
    global args, argv, flag, parser, result, source, stream
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for flag in ('c', 'o', 'p', 'z', 's'):
        source = args.out / (flag + '.ll')
        source.write_text('target triple = "x86_64-pc-linux-gnu"\n'
            'define {i64,i64,i8} @multiply(i64 %a,i64 %d) {\n'
            ' %v = call {i64,i64,i8} asm "mull %edx; set' + flag + ' ${2:b}", '
            '"={ax},={dx},=r,0,1,~{flags}"(i64 %a,i64 %d)\n'
            ' ret {i64,i64,i8} %v\n}\n')
        argv = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
            '-passes=p-x86-lower,p-x86-require-lowered,verify', str(source),
            '-o', str(args.out / (flag + '.bc'))]
        result = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        with gzip.open(args.out / (flag + '.log.gz'), 'wb') as stream:
            stream.write(result.stdout)
        rows.append(dict(flag=flag, rc=result.returncode, argv=argv,
                         detail=result.stdout.decode()))
        assert result.returncode == 0, rows[-1]
        emitted = subprocess.check_output(['llvm-dis-18', str(args.out / (flag + '.bc')),
                                           '-o', '-'], text=True)
        if flag not in ('c', 'o'):
            assert 'architecturally undefined flags' in rows[-1]['detail'], rows[-1]
            assert 'asm "mull %edx; set' + flag in emitted
        else:
            assert 'asm ' not in emitted
    (args.out / 'summary.json').write_text(json.dumps(rows, indent=2) + '\n')
    print('five defined/undefined flag controls pass')
