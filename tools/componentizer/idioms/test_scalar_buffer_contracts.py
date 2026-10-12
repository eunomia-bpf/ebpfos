#!/usr/bin/env python3
"""Byte-count contracts follow the physical packed ABI; no admission claims."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, text=True, capture_output=True)
        (args.out / (label + '.log')).write_text(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        (args.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        result.check_returncode()
        return result.stdout

    source = args.out / 'source.c'
    source.write_text(r'''typedef unsigned long word;
#define TAG(n) __attribute__((btf_decl_tag("arg:sz:" #n)))
#define RO __attribute__((btf_decl_tag("arg:readonly")))
#define NN __attribute__((btf_decl_tag("arg:nonnull")))
word moved(unsigned a, word n, unsigned b, unsigned c,
           void *dst TAG(1) NN, const void *src TAG(1) RO) {
 if(n>8)return 0; __builtin_memcpy(dst,src,n); return a+b+c+n;
}
word unmoved(void *dst TAG(2), unsigned a, word n, unsigned b,
             unsigned c, const void *src TAG(2) RO) {
 if(n>8)return 0; __builtin_memcpy(dst,src,n); return a+b+c+n;
}
word packet_count(void *dst TAG(4), const void *src TAG(4) RO,
                  unsigned a, unsigned b, word n, unsigned c) {
 if(n>8)return 0; __builtin_memcpy(dst,src,n); return a+b+c+n;
}
word invalid(void *dst TAG(9), const void *src TAG(9),
             unsigned a, unsigned b, word n, unsigned c) {
 if(n>8)return 0; __builtin_memcpy(dst,src,n); return a+b+c+n;
}
word caller(unsigned n) { char dst[8]={0},src[8]={1};
 return moved(7,n&7,11,13,dst,src)+unmoved(dst,7,n&7,11,13,src)+dst[0];
}
''')
    before, after, twice = [args.out / (name + '.bc') for name in ('before', 'after', 'twice')]
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-inline',
                  '-emit-llvm', '-c', source, '-o', before])
    passes = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
              '-passes=ebpfos-scalar-arg-packets,verify']
    run('lower', [*passes, before, '-o', after])
    run('repeat', [*passes, after, '-o', twice])
    text = run('ir', ['llvm-dis-18', after, '-o', '-'])
    repeated = run('repeat-ir', ['llvm-dis-18', twice, '-o', '-'])
    assert text.splitlines()[1:] == repeated.splitlines()[1:]
    definitions = {match[1]: match[0] for match in re.findall(
        r'^(define[^\n]*?@(\w+)\([^\n]*)', text, re.M)}
    for name in ('moved', 'unmoved'):
        assert definitions[name].count(',') == 4
        scope = re.search(r'!dbg !(\d+)', definitions[name])[1]
        locals_ = re.findall(r'^!(\d+) = !DILocalVariable\(name: "(dst|src)", arg: (\d+), scope: !' +
                             scope + r',[^\n]*annotations: !(\d+)\)', text, re.M)
        assert len(locals_) == 2, (name, locals_)
        for _, variable, argument, tags in locals_:
            assert int(argument) == (1 if variable == 'dst' else 2)
            members = re.search(r'^!' + tags + r' = !\{([^\n]*)\}', text, re.M)[1]
            descriptions = [re.search(r'^!' + tag + r' = !\{([^\n]*)\}', text, re.M)[1]
                            for tag in re.findall(r'!(\d+)', members)]
            assert any('"arg:sz:3"' in tag for tag in descriptions), descriptions
            if variable == 'src': assert any('"arg:readonly"' in tag for tag in descriptions)
            if name == 'moved' and variable == 'dst':
                assert any('"arg:nonnull"' in tag for tag in descriptions)
    for name in ('packet_count', 'invalid'):
        assert definitions[name].count(',') == 5
    assert 'r4,5,0,1,;' in text and 'r0,5,1,2,;' in text
    result = dict(remapped_functions=2, preserved_unrepresentable_functions=2,
                  unchanged_pointer_argument_remapped=True, compatible_tags_preserved=True,
                  idempotent=True, verified_ir=True)
    (args.out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
