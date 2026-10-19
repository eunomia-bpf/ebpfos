#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Native caller optimization must retain defined, checked ABI operands."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--native-plugin', type=Path)
    args = parser.parse_args()
    plugin = args.plugin.resolve()
    checks = []
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source = '''struct object { unsigned long value; };
static __attribute__((noinline)) unsigned long native(struct object *live, struct object *dead) {
 return ++live->value;
}
__attribute__((used)) static __typeof__(&native) saved = native;
unsigned long root(struct object *a, struct object *b) { return native(a,b); }
'''
        (work / 'native.def').write_text('NATIVE_FUNCTION(native, native, KF_DESTRUCTIVE)\n')
        (work / 'roots').write_text('root\n')
        env = {k: v for k, v in os.environ.items() if not k.startswith('EBPFOS_')}
        env.update(EBPFOS_NATIVE_SET=str(work / 'native.def'),
                   EBPFOS_SOURCE_ROOTS=str(work / 'roots'))

        def compile(label, text=source, environment=env, enabled=True):
            path = work / (label + '.c')
            path.write_text(text)
            argv = ['clang-18', '-O2', '-g', '-emit-llvm', '-S', path, '-o', '-']
            if enabled:
                argv += ['-fpass-plugin=' + str(plugin)]
            result = subprocess.run(argv, env=environment, text=True, capture_output=True, check=True)
            subprocess.run(['opt-18', '-passes=verify', '-disable-output'],
                           input=result.stdout, text=True, capture_output=True, check=True)
            return result.stdout

        def check(label, condition):
            assert condition, label
            checks.append(label)

        before = compile('before', enabled=False)
        after = compile('after')
        check('control reproduces poison in the unused pointer slot',
              bool(re.search(r'call .*@native\([^\n]*ptr poison', before)))
        call = next(line for line in after.splitlines() if 'call ' in line and '@native.source-native-boundary(' in line)
        check('native call preserves both original defined operands',
              not re.search(r'\b(poison|undef)\b', call) and '%0' in call and '%1' in call)
        check('native calls are opaque while stored addresses retain their actual body',
              bool(re.search(r'^declare .*@native.source-native-boundary\(', after, re.M)) and
              bool(re.search(r'^define .*@native\(', after, re.M)))
        declaration = next(line for line in after.splitlines() if line.startswith('declare ') and '@native.source-native-boundary(' in line)
        check('source signature remains available to the checked importer',
              '!dbg ' in declaration and '!ebpfos.source.value-abi ' in declaration)
        (work / 'roots').write_text('root\nnative\n')
        selected = compile('selected')
        check('requested replacement retains its actual body',
              bool(re.search(r'^define .*@native\(', selected, re.M)) and
              '@native.source-native-boundary' not in selected)
        (work / 'roots').write_text('root\n')
        escaped = compile('escaped', source + '\nvoid *address(void) { return native; }\n')
        check('address producers retain their source definition',
              bool(re.search(r'^define .*@native\(', escaped, re.M)))
        aliased = compile('alias', source.replace('static __attribute__', '__attribute__') +
                          '\nextern __typeof__(native) other __attribute__((alias("native")));\n')
        check('LLVM aliases retain their required definition',
              bool(re.search(r'^define .*@native\(', aliased, re.M)))
        tagged = compile('tagged', source.replace('noinline', 'noinline, btf_decl_tag("obligation")'))
        check('annotated definitions retain their declaration obligations',
              bool(re.search(r'^define .*@native\(', tagged, re.M)) and 'obligation' in tagged and
              '@native.source-native-boundary' not in tagged)
        absent = dict(env)
        absent.pop('EBPFOS_NATIVE_SET')
        unchanged = compile('absent', environment=absent)
        check('unlisted source bodies remain compiled',
              bool(re.search(r'^define .*@native\(', unchanged, re.M)))
        # Compare the caller with a separately compiled native provider; this
        # is a host diagnostic, not KVM execution or an in-place link claim.
        (work / 'after.ll').write_text(after)
        if args.native_plugin:
            (work / 'image.c').write_text('''struct object { unsigned long value; };
unsigned long native(struct object *a, struct object *b) { return ++a->value; }
''')
            subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c',
                            work / 'image.c', '-o', work / 'image.o'],
                           capture_output=True, check=True)
            def imported(environment, good=True, text=after):
                result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(args.native_plugin.resolve()),
                                         '-passes=ebpfos-native-set,verify', '-S', '-o', '-'],
                                        input=text, env=environment, text=True, capture_output=True)
                assert (result.returncode == 0) == good, result.stdout + result.stderr
                return result.stdout
            selected = dict(env, EBPFOS_TYPE_BTF=str(work / 'image.o'))
            direct = compile('direct-only', source.replace(
                '__attribute__((used)) static __typeof__(&native) saved = native;', ''))
            lowered = imported(selected, text=direct)
            check('opaque source calls reach the ordinary checked native importer',
                  '.source-native-boundary' not in '\n'.join(
                      x for x in lowered.splitlines() if 'call ' in x or x.startswith('declare ')) and
                  'section ".ksyms"' in lowered and '!ebpfos.native.entry' in lowered)
            (work / 'missing.def').write_text('')
            imported(dict(selected, EBPFOS_NATIVE_SET=str(work / 'missing.def')), good=False, text=direct)
            check('missing current native selection refuses', True)
            # Extraction drops arbitrary metadata. The retained source ABI
            # and deterministic declaration spelling must suffice on their own.
            imported(selected, text=re.sub(r' !ebpfos.source.value-abi !\d+', '', direct))
            check('checked image/source prototype does not depend on extra metadata', True)
            (work / 'wrong-image.c').write_text('''struct object { unsigned long value; };
unsigned native(struct object *a, struct object *b) { return ++a->value; }
''')
            subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-c',
                            work / 'wrong-image.c', '-o', work / 'wrong-image.o'],
                           capture_output=True, check=True)
            imported(dict(selected, EBPFOS_TYPE_BTF=str(work / 'wrong-image.o')), good=False, text=direct)
            check('incompatible native ABI still refuses', True)
        (work / 'provider.c').write_text('''struct object { unsigned long value; };
unsigned long native(struct object *, struct object *) __asm__("native.source-native-boundary");
unsigned long native(struct object *a, struct object *b) { return ++a->value; }
extern unsigned long root(struct object *, struct object *);
int main(void) { for(unsigned long i=0;i<4096;i++) {
 struct object a={i},b={i^17}; if(root(&a,&b)!=i+1 || a.value!=i+1 || b.value!=(i^17)) return 1;
} return 0; }
''')
        subprocess.run(['clang-18', work / 'after.ll', work / 'provider.c', '-o', work / 'compare'],
                       capture_output=True, check=True)
        subprocess.run([work / 'compare'], check=True)
        check('4096 host return and complete-state comparisons', True)
    print(json.dumps(dict(status='PASS', controls=len(checks), checks=checks, host_cases=4096)))


if __name__ == '__main__':
    main()
