#!/usr/bin/env python3
"""Generic native scalar-tail controls, retaining complete original C bodies."""
import argparse, json, subprocess
from pathlib import Path

SOURCE = r'''
typedef unsigned long word;
struct box { word value; };
__attribute__((noinline,used)) word packet_original(word seed,struct box *box,
 unsigned salt,int direction,short narrow,word wide,_Bool flip) {
 word value=box->value*13+seed+(word)salt*65537+(word)direction*3;
 value^=(word)narrow*17+wide;
 box->value=flip ? value+0x123456789abcdef0UL : value^0xfedcba9876543210UL;
 return box->value^(seed>>7)^((word)direction<<23);
}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--exporter', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True)
        (a.out / (label + '.log')).write_bytes(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=argv, rc=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2))
        r.check_returncode(); return r.stdout.decode()

    (a.out / 'source.c').write_text(SOURCE)
    run('source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', a.out / 'source.c', '-o', a.out / 'source.bc'])
    text = run('source-ir', ['llvm-dis-18', a.out / 'source.bc', '-o', '-'])
    base = 'NATIVE_FUNCTION(packet_original, packet_original, 0)\n'
    (a.out / 'names').write_text('packet_original\n')

    def check(label, ir=text, definition=base, exported=False):
        source = a.out / (label + '.ll'); source.write_text(ir)
        (a.out / 'base.def').write_text(definition)
        result = json.loads(run(label, [a.exporter, source, a.out / 'base.def', a.out / 'names',
                                        a.out / (label + '.bc'), a.out / (label + '.def')]))
        assert (result['exported'] == 1) == exported, (label, result)
        if exported:
            run(label + '-same-body', ['llvm-diff-18', source, a.out / (label + '.bc'), 'packet_original'])
        return result

    check('valid', exported=True)
    check('prefix-contract', definition=base + 'NATIVE_ARG(packet_original, 1, "__nonnull")\n', exported=True)
    assert 'NATIVE_ARG(__ebpfos_native_packet_packet_original, 1, "__nonnull")' in (a.out / 'prefix-contract.def').read_text()
    check('tail-contract', definition=base + 'NATIVE_ARG(packet_original, 4, "arg:max:65535")\n')
    check('missing-source', ir='\n'.join(s for s in text.splitlines() if '@llvm.dbg.value(' not in s or s.startswith('declare ')))
    check('wrong-source-width', ir=text.replace('size: 16, encoding: DW_ATE_signed', 'size: 8, encoding: DW_ATE_signed'))
    (a.out / 'pointer-tail.c').write_text(SOURCE.replace('short narrow', 'short *narrow').replace('(word)narrow', '(word)*narrow'))
    run('pointer-tail-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', a.out / 'pointer-tail.c', '-o', a.out / 'pointer-tail.bc'])
    check('pointer-tail', ir=run('pointer-tail-ir', ['llvm-dis-18', a.out / 'pointer-tail.bc', '-o', '-']))
    (a.out / 'driver.c').write_text(r'''
#include <stdio.h>
typedef unsigned long word;struct box{word value;};struct tail{word slot[3];};
extern word packet_original(word,struct box*,unsigned,int,short,word,_Bool);
extern word __ebpfos_native_packet_packet_original(word,struct box*,unsigned,int,struct tail*);
int main(void){for(unsigned i=0;i<4096;i++){
 word seed=(word)i*0x9e3779b97f4a7c15UL;unsigned salt=i*2654435761U;int direction=(int)(i*1664525U);
 short narrow=(short)(i*131U);word wide=~seed;_Bool flip=i&1;
 struct box a={seed^wide},b=a;struct tail t={{(unsigned short)narrow,wide,flip}};
 word x=packet_original(seed,&a,salt,direction,narrow,wide,flip);
 word y=__ebpfos_native_packet_packet_original(seed,&b,salt,direction,&t);
 if(x!=y || a.value!=b.value)return 1;
 }puts("4096 complete result/store pairs equal");return 0;}
''')
    run('host-differential-build', ['clang-18', '-O2', a.out / 'valid.bc', a.out / 'driver.c', '-o', a.out / 'host-differential'])
    run('host-differential', [a.out / 'host-differential'])
    summary = dict(controls=6, host_pairs=4096, original_body_unchanged=True, kvm_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2)); print(json.dumps(summary))


if __name__ == '__main__':
    main()
