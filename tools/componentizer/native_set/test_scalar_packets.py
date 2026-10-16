#!/usr/bin/env python3
"""Generic native scalar-tail controls, retaining complete original C bodies."""
import argparse, json, re, subprocess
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
__attribute__((noinline,used)) word direct_original(word seed,struct box *box) {
 return seed^box->value;
}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--exporter', type=Path, required=True)
    p.add_argument('--inliner', type=Path)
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
    # Bulk selection covers physical overflow entries once, including when
    # several source aliases share them. Already matching entries stay direct.
    (a.out/'bulk.def').write_text(base+'NATIVE_ALIAS(packet_alias, packet_original)\n'
                                'NATIVE_FUNCTION(direct_original, direct_original, 0)\n')
    bulk=json.loads(run('bulk',[a.exporter,a.out/'source.bc',a.out/'bulk.def','--all',
                               a.out/'bulk.bc',a.out/'bulk-export.def']))
    assert bulk['exported']==1 and len(bulk['entries'])==1,bulk
    assert bulk['entries'][0]['function']=='packet_original',bulk
    run('bulk-direct-unchanged',['llvm-diff-18',a.out/'source.bc',a.out/'bulk.bc','direct_original'])
    run('bulk-packet-unchanged',['llvm-diff-18',a.out/'source.bc',a.out/'bulk.bc','packet_original'])
    exported_ir=run('bulk-ir',['llvm-dis-18',a.out/'bulk.bc','-o','-'])
    assert '__ebpfos_native_packet_direct_original' not in exported_ir
    entry=re.search(r'^define [^\n]*@__ebpfos_native_packet_packet_original\([^\n]*\{\n(.*?)^}',
                    exported_ir,re.M|re.S)
    assert entry and '@packet_original(' not in entry[1], 'native boundary still forwards'
    if a.inliner:
        # Replay the previously generated ABI, including its noinline body,
        # rather than assuming fresh exports cover existing registered entries.
        (a.out/'legacy.c').write_text(SOURCE+r'''
struct scalar_tail { word slot[3]; };
__attribute__((noinline,used))
word __ebpfos_native_packet_packet_original(word seed,struct box *box,
 unsigned salt,int direction,const struct scalar_tail *tail) {
 return packet_original(seed,box,salt,direction,(short)tail->slot[0],tail->slot[1],tail->slot[2]);
}
''')
        run('legacy-source',['clang-18','-O1','-g','-mno-sse','-mno-sse2','-msoft-float',
                             '-emit-llvm','-c',a.out/'legacy.c','-o',a.out/'legacy.bc'])
        (a.out/'legacy.def').write_text('NATIVE_FUNCTION(packet_original, __ebpfos_native_packet_packet_original, 0)\n'
                                      'NATIVE_FUNCTION(direct_original, direct_original, 0)\n')
        refreshed=json.loads(run('refresh',[a.inliner,a.out/'legacy.bc',a.out/'legacy.def',a.out/'refreshed.bc']))
        assert refreshed['changed']==1 and refreshed['entries'][0]['status']=='inlined',refreshed
        refreshed_ir=run('refresh-ir',['llvm-dis-18',a.out/'refreshed.bc','-o','-'])
        attrs=dict(re.findall(r'^attributes #(\d+) = (.*)$',refreshed_ir,re.M))
        original_attrs=re.search(r'^define [^\n]*@packet_original\([^\n]* #(\d+)',refreshed_ir,re.M)[1]
        entry_attrs=re.search(r'^define [^\n]*@__ebpfos_native_packet_packet_original\([^\n]* #(\d+)',refreshed_ir,re.M)[1]
        assert 'noimplicitfloat' in attrs[entry_attrs]
        for key in ['target-cpu','target-features']:
            pattern=r'"'+key+r'"="[^"]*"'
            assert re.search(pattern,attrs[original_attrs])[0]==re.search(pattern,attrs[entry_attrs])[0]
        for name in ['packet_original','direct_original']:
            run('refresh-unchanged-'+name,['llvm-diff-18',a.out/'legacy.bc',a.out/'refreshed.bc',name])
        again=json.loads(run('refresh-repeat',[a.inliner,a.out/'refreshed.bc',a.out/'legacy.def',a.out/'refreshed-twice.bc']))
        assert again['changed']==0 and again['entries'][0]['status']=='already direct body',again
        run('refresh-idempotent',['llvm-diff-18',a.out/'refreshed.bc',a.out/'refreshed-twice.bc'])
    (a.out/'bulk-next.def').write_text((a.out/'bulk-export.def').read_text()+
                                      'NATIVE_FUNCTION(direct_original, direct_original, 0)\n')
    repeated=json.loads(run('bulk-repeat',[a.exporter,a.out/'bulk.bc',a.out/'bulk-next.def','--all',
                                          a.out/'bulk-repeat.bc',a.out/'bulk-repeat.def']))
    assert repeated==dict(exported=0,entries=[]),repeated
    assert not (a.out/'bulk-repeat.bc').exists()
    check('static-call-effect', definition=
          'NATIVE_STATIC_CALL(packet_original, packet_original, key, initial, KF_DESTRUCTIVE)\n',
          exported=True)
    assert (a.out/'static-call-effect.def').read_text().strip().endswith('KF_DESTRUCTIVE)')
    first = next(line for line in text.splitlines() if 'call void @llvm.dbg.value(metadata i64 %0,' in line)
    killed = first.replace('metadata i64 %0,', 'metadata !{},', 1)
    check('killed-source-location', ir=text.replace(first, killed, 1))
    check('additional-killed-location', ir=text.replace(first, first + '\n' + killed, 1), exported=True)
    check('prefix-contract', definition=base + 'NATIVE_ARG(packet_original, 1, "__nonnull")\n', exported=True)
    assert 'NATIVE_ARG(__ebpfos_native_packet_packet_original, 1, "__nonnull")' in (a.out / 'prefix-contract.def').read_text()
    check('tail-contract', definition=base + 'NATIVE_ARG(packet_original, 4, "arg:max:65535")\n')
    check('missing-source', ir='\n'.join(s for s in text.splitlines() if '@llvm.dbg.value(' not in s or s.startswith('declare ')))
    check('wrong-source-width', ir=text.replace('size: 16, encoding: DW_ATE_signed', 'size: 8, encoding: DW_ATE_signed'))
    (a.out / 'pointer-tail.c').write_text(SOURCE.replace('short narrow', 'short *narrow').replace('(word)narrow', '(word)*narrow'))
    run('pointer-tail-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', a.out / 'pointer-tail.c', '-o', a.out / 'pointer-tail.bc'])
    pointer_ir=run('pointer-tail-ir', ['llvm-dis-18', a.out / 'pointer-tail.bc', '-o', '-'])
    row=check('pointer-tail', ir=pointer_ir, exported=True)['entries'][0]
    assert row['argument_order']==[1,4,0,2,3,5,6],row
    (a.out/'argument-name.c').write_text((a.out/'pointer-tail.c').read_text().replace('seed','entry'))
    run('argument-name-source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'argument-name.c','-o',a.out/'argument-name.bc'])
    check('argument-name',ir=run('argument-name-ir',['llvm-dis-18',a.out/'argument-name.bc','-o','-']),exported=True)
    retained=run('argument-name-export-ir',['llvm-dis-18',a.out/'argument-name.bc','-o','-'])
    assert 'DILocalVariable(name: "entry", arg: 3,' in retained
    check('reordered-contract', ir=pointer_ir, definition=base+'NATIVE_ARG(packet_original, 1, "arg:trusted")\n')
    (a.out/'many-pointers.c').write_text('struct box {unsigned long value;}; __attribute__((used,noinline)) unsigned long packet_original(struct box*a,struct box*b,struct box*c,struct box*d,struct box*e,unsigned f){return a->value+b->value+c->value+d->value+e->value+f;}')
    run('many-pointers-source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'many-pointers.c','-o',a.out/'many-pointers.bc'])
    check('many-pointers',ir=run('many-pointers-ir',['llvm-dis-18',a.out/'many-pointers.bc','-o','-']))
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
    (a.out/'permuted-driver.c').write_text((a.out/'driver.c').read_text().replace('short,word,_Bool);','short*,word,_Bool);').replace('word,struct box*,unsigned,int,struct tail*);','struct box*,short*,word,unsigned,struct tail*);').replace('struct tail t={{(unsigned short)narrow,wide,flip}};','struct tail t={{(unsigned)direction,wide,flip}};').replace('direction,narrow,wide,flip);','direction,&narrow,wide,flip);').replace('packet_original(seed,&b,salt,direction,&t);','packet_original(&b,&narrow,seed,salt,&t);'))
    run('host-permuted-build',['clang-18','-O2',a.out/'pointer-tail.bc',a.out/'permuted-driver.c','-o',a.out/'host-permuted'])
    run('host-permuted',[a.out/'host-permuted'])
    addressed = 'extern void change(short *);\n' + SOURCE.replace(
        ' word value=box->value', ' change(&narrow);\n word value=box->value')
    (a.out/'addressed.c').write_text(addressed)
    run('addressed-source', ['clang-18', '-O1', '-g', '-Xclang', '-disable-llvm-passes',
        '-emit-llvm', '-c', a.out/'addressed.c', '-o', a.out/'addressed-frontend.bc'])
    run('addressed-locals', ['opt-18', '-passes=sroa,mem2reg,instcombine<max-iterations=4>', a.out/'addressed-frontend.bc',
        '-o', a.out/'addressed-local.bc'])
    addressed_ir = run('addressed-ir', ['llvm-dis-18', a.out/'addressed-local.bc', '-o', '-'])
    check('addressed', ir=addressed_ir, exported=True)
    (a.out/'addressed-driver.c').write_text((a.out/'driver.c').read_text()+
        '\nvoid change(short *value){*value=(short)((unsigned short)*value*13U+7U);}\n')
    run('host-addressed-build', ['clang-18', '-O2', '-static', a.out/'addressed.bc',
        a.out/'addressed-driver.c', '-o', a.out/'host-addressed'])
    run('host-addressed', [a.out/'host-addressed'])
    summary = dict(controls=13, bulk_controls=4, host_pairs=12288,
                   original_body_unchanged=True, kvm_claim=False)
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2)); print(json.dumps(summary))


if __name__ == '__main__':
    main()
