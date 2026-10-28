"""Finite source bounds below the old cutoff still need explicit progress."""

from pathlib import Path

import json

import subprocess

import sys

source = '''
typedef unsigned long word;
#define N __attribute__((noinline))
N word four(const volatile unsigned char *p, unsigned stop) {
 word sum=0; for(unsigned i=0;i<4;i++) {unsigned x=p[i]; if(x==stop)break; sum+=x;} return sum;
}
N word eight(const volatile unsigned char *p) {
 word sum=0; for(unsigned i=0;i<8;i++)sum+=p[i]; return sum;
}
N word boundary(const volatile unsigned char *p) {
 word sum=0; for(unsigned i=0;i<8192;i++)sum+=p[i]; return sum;
}
N word large(const volatile unsigned char *p) {
 word sum=0; for(unsigned i=0;i<8193;i++)sum+=p[i]; return sum;
}
N word unknown(const volatile unsigned char *p) {
 word sum=0; while(*p)sum++; return sum;
}
N word one(const volatile unsigned char *p) {return *p;}
'''

commands = []

def run(label, command):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True, text=True)
    (out/(label+'.log')).write_text(result.stdout+result.stderr)
    commands.append(dict(label=label, command=command, rc=result.returncode))
    (out/'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()
    return result.stdout

rows = []


def main():
    global after, arm, before, body, expected, ir, name, out, plugin, represented
    before, after, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    (out/'source.c').write_text(source)
    run('source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-unroll-loops',
                   '-emit-llvm', '-c', out/'source.c', '-o', out/'source.bc'])
    for arm, plugin in [('before', before), ('after', after)]:
        run(arm, ['opt-18', '-load-pass-plugin='+str(plugin),
                  '-passes=ebpfos-source-loop-iterators,verify', out/'source.bc', '-o', out/(arm+'.bc')])
        ir = run(arm+'-ir', ['llvm-dis-18', out/(arm+'.bc'), '-o', '-'])
        for name in ['four', 'eight', 'boundary', 'large', 'unknown', 'one']:
            body = ir.split('@'+name+'(', 1)[1].split('\n}', 1)[0]
            represented = 'call ptr @bpf_iter_num_next' in body
            expected = name == 'large' or (arm == 'after' and name in ['four', 'eight', 'boundary'])
            assert represented == expected, (arm, name, represented, body)
            # Original volatile memory effects stay present in the same body.
            assert body.count('load volatile i8') == 1, (arm, name, body)
            rows.append(dict(arm=arm, function=name, represented=represented, pass_=True))
    (out/'summary.json').write_text(json.dumps(rows, indent=2))
    print(len(rows), 'short-source-loop controls passed')
