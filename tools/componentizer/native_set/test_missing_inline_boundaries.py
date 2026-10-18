#!/usr/bin/env python3
"""Frontend controls: absent image entries must not manufacture inline imports."""
import argparse
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--native-pass', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve();out.mkdir(parents=True, exist_ok=True)
    def run(label, argv, env=None, check=True):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True, env=env)
        (out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=list(map(str, argv)), rc=result.returncode,
            stdout=result.stdout, stderr=result.stderr)).encode()))
        if check and result.returncode:
            raise RuntimeError(label + ': ' + result.stderr)
        return result
    image = out / 'image.c'
    image.write_text('unsigned present(unsigned x){return x+5;}\nunsigned image_alias(unsigned x){return x*7;}\n')
    run('image', ['clang-18', '-target', 'bpf', '-O2', '-g', '-c', image, '-o', out / 'image.o'])
    source = out / 'source.c'
    source.write_text('''
static __attribute__((always_inline)) inline unsigned missing(unsigned x){return x+3;}
static inline unsigned present(unsigned x){return x+5;}
static inline unsigned source_alias(unsigned x){return x*7;}
static inline unsigned requested_only(unsigned a,unsigned b){return a+3*b;}
unsigned root(unsigned x){return present(missing(x))+source_alias(x)+requested_only(x,7);}
#ifdef EXECUTE
#include <stdio.h>
int main(void){unsigned long sum=0;for(unsigned x=0;x<10000;++x)sum+=root(x);printf("%lu\\n",sum);}
#endif
''')
    declaration = out / 'native.def'
    declaration.write_text('NATIVE_FUNCTION(missing, missing, 0)\n'
                           'NATIVE_FUNCTION(present, present, 0)\n'
                           'NATIVE_FUNCTION(source_alias, image_alias, 0)\n'
                           'NATIVE_FUNCTION(requested_only, requested_only, 0)\n')
    roots = out / 'roots.txt';roots.write_text('root\nrequested_only\n')
    clean = {key:value for key,value in os.environ.items() if not key.startswith('EBPFOS_')}
    env = dict(clean, EBPFOS_NATIVE_SET=str(declaration), EBPFOS_SOURCE_ROOTS=str(roots),
               EBPFOS_TYPE_BTF=str(out / 'image.o'))
    text = {}
    for arm, plugin in [('before', args.before), ('after', args.after)]:
        result = run(arm, ['clang-18', '-O2', '-g', '-S', '-emit-llvm', source,
                          '-fpass-plugin='+str(plugin.resolve()), '-o', '-'], env)
        text[arm] = result.stdout
        (out / (arm + '.ll')).write_text(result.stdout)
    checks = []
    def check(name, predicate):
        assert predicate, name
        checks.append(dict(check=name, result='pass'))
    check('old frontend manufactures missing inline boundary', 'call i32 @missing(' in text['before'])
    check('missing native helper retains original inlining', '@missing(' not in text['after'])
    check('present image boundary remains out of line', 'call i32 @present(' in text['after'])
    check('alias is selected by image target name', 'call i32 @source_alias(' in text['after'])
    check('explicit requested absent root retains both source arguments',
          any(line.startswith('define ') and '@requested_only(i32 ' in line and line.count('i32 noundef') == 2
              for line in text['after'].splitlines()))
    legacy = dict(env);legacy.pop('EBPFOS_TYPE_BTF')
    result = run('legacy', ['clang-18', '-O2', '-S', '-emit-llvm', source,
                 '-fpass-plugin='+str(args.after.resolve()), '-o', '-'], legacy)
    check('image-free legacy controls retain declared boundaries', 'call i32 @missing(' in result.stdout)
    invalid = dict(env, EBPFOS_TYPE_BTF=str(out / 'absent.o'))
    result = run('invalid-image', ['clang-18', '-O2', '-S', '-emit-llvm', source,
                 '-fpass-plugin='+str(args.after.resolve()), '-o', '-'], invalid, check=False)
    check('invalid image remains a refusal', result.returncode != 0 and 'cannot parse source BTF' in result.stderr)
    external = out / 'external.c'
    external.write_text('extern unsigned missing(unsigned);\nunsigned root(unsigned x){return missing(x);}\n')
    run('external-frontend', ['clang-18', '-O2', '-g', '-S', '-emit-llvm', external,
        '-fpass-plugin='+str(args.after.resolve()), '-o', out / 'external.ll'], env)
    result = run('external-import', ['opt-18', '-load-pass-plugin='+str(args.native_pass.resolve()),
        '-passes=ebpfos-native-set,verify', out / 'external.ll', '-disable-output'], env, check=False)
    check('a surviving unavailable extern still refuses strict native import', result.returncode != 0 and
          'native-set missing: missing or ambiguous matching-image FUNC' in result.stderr)
    outputs = []
    for arm, plugin in [('native', None), ('before', args.before), ('after', args.after)]:
        argv = ['clang-18', '-O2', '-DEXECUTE', source, '-o', out / arm]
        if plugin:argv += ['-fpass-plugin='+str(plugin.resolve())]
        run('build-'+arm, argv, env)
        outputs.append(run('execute-'+arm, [out / arm]).stdout)
    check('native and both frontend programs agree on10000 inputs', len(set(outputs)) == 1)
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, ['check', 'result'], lineterminator='\n')
        writer.writeheader();writer.writerows(checks)
    print(json.dumps(checks))


if __name__ == '__main__':
    main()
