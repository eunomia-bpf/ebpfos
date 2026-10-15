#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One generic scalar-record / scalar-packet composition, not Linux entry tests."""
import argparse, json, subprocess
from pathlib import Path
SOURCE = r'''typedef unsigned long word;
typedef struct { unsigned low, high; } value_record;
struct box { word value; };
__attribute__((noinline,used)) word record_packet_original(word seed,unsigned salt,int direction,
 short narrow,value_record record,word wide,unsigned char flip,unsigned extra,struct box *box) {
 word value=box->value*13+seed+(word)salt*65537+(word)direction*3;
 value^=(word)narrow*17+wide+(word)record.low*19+((word)record.high<<31)+extra;
 box->value=flip ? value+0x123456789abcdef0UL : value^0xfedcba9876543210UL;
 return box->value^(seed>>7)^((word)direction<<23)^record.high;
}
'''

DRIVER = r'''#include <stdint.h>
#include <stdio.h>
typedef unsigned long word;
typedef struct {unsigned low,high;} value_record;
struct box {word value;};struct tail {word slot[5];};
extern word record_packet_original(word,unsigned,int,short,value_record,word,unsigned char,unsigned,struct box*);
extern word __ebpfos_native_packet___ebpfos_native_abi_record_packet_original(struct box*,word,unsigned,int,struct tail*);
int main(void){word state=0x84367625;for(unsigned i=0;i<8192;i++){
 state^=state<<13;state^=state>>7;state^=state<<17;
 word seed=state,wide=~state;unsigned salt=(unsigned)(state>>11),extra=i*7919U;
 int direction=(int)(state>>19);short narrow=(short)state;unsigned char flip=i&1;
 value_record record={(unsigned)(state>>7),(unsigned)(state>>32)};
 struct box a={state*19},b=a;struct tail t={{(unsigned short)narrow,record.low|((word)record.high<<32),wide,flip,extra}};
 word x=record_packet_original(seed,salt,direction,narrow,record,wide,flip,extra,&a);
 word y=__ebpfos_native_packet___ebpfos_native_abi_record_packet_original(&b,seed,salt,direction,&t);
 if(x!=y || a.value!=b.value)return 1;
 if(t.slot[0]!=(unsigned short)narrow || t.slot[1]!=(record.low|((word)record.high<<32)) || t.slot[2]!=wide || t.slot[3]!=flip || t.slot[4]!=extra)return 2;
}puts("scalar record and packet ABI: 8192 result/store/tail pairs, zero differences");return 0;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--body-tool', type=Path, required=True)
    parser.add_argument('--packet-tool', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); args.out.mkdir(parents=True, exist_ok=True)
    work = args.out; commands = []; checks = []
    def run(label, command):
        command = list(map(str, command)); result = subprocess.run(command, capture_output=True)
        (work / (label + '.log')).write_bytes(result.stdout + result.stderr)
        commands.append(dict(label=label, argv=command, rc=result.returncode))
        (work / 'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode(); return result.stdout
    def export(label, source, name, expected):
        (work/'source.c').write_text(source)
        run(label+'-source', ['clang-18','-O1','-g','-emit-llvm','-c',work/'source.c','-o',work/(label+'-source.bc')])
        (work/'base.def').write_text('NATIVE_FUNCTION('+name+', '+name+', 0)\n')
        (work/'names').write_text(name+'\n')
        report=json.loads(run(label,[args.body_tool,work/(label+'-source.bc'),work/'base.def',work/'names',work/(label+'.bc'),work/(label+'.def')]))
        assert report['exported']==int(expected),(label,report)
        if expected:
            run(label+'-original', ['llvm-diff-18',work/(label+'-source.bc'),work/(label+'.bc'),name])
        checks.append(label); return report
    export('wide', SOURCE, 'record_packet_original', True)
    report=json.loads(run('packet',[args.packet_tool,work/'wide.bc',work/'wide.def',work/'names',work/'packet.bc',work/'packet.def']))
    assert report['exported']==1 and report['entries'][0]['argument_order']==[8,0,1,2,3,4,5,6,7],report
    run('packet-verify',['opt-18','-passes=verify','-disable-output',work/'packet.bc'])
    checks.append('record bits packed; pointer stays direct')
    (work/'driver.c').write_text(DRIVER)
    run('family-build',['clang-18','-O2','-static',work/'packet.bc',work/'driver.c','-o',work/'family'])
    run('family-host',[work/'family']);checks.append('8192 generic host result/store/tail pairs')
    for count in [16,17]:
        source='typedef unsigned long word;typedef struct{word value;} record;\n'
        source+='__attribute__((used,noinline)) word cap_original('+','.join('word a'+str(i) for i in range(count-1))+',record r){return '+ '+'.join('a'+str(i) for i in range(count-1)) +'+r.value;}'
        export('cap-'+str(count),source,'cap_original',count==16)
    pointer='typedef unsigned long word;typedef struct{word*p;} record;\n'
    pointer+='__attribute__((used,noinline)) word pointer_original('+','.join('word a'+str(i) for i in range(8))+',record r){return '+ '+'.join('a'+str(i) for i in range(8))+'+*r.p;}'
    export('pointer-record',pointer,'pointer_original',False)
    summary=dict(controls=len(checks),host_pairs=8192,kvm_claim=False,bpf_execution=False,checks=checks)
    (work/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))

if __name__=='__main__':
    main()
