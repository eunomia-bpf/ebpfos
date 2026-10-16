#!/usr/bin/env python3
"""Packed pointer registers retain their physical source types, not native slots."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
from test_abi_frame_types import btf_types

DECLARATIONS = '''typedef unsigned long word;
struct first { struct first *next; word value; };
struct middle { word count; };
struct last { word bits; };
'''
NATIVE = DECLARATIONS + '''word packed(struct first *p, struct middle *q, struct last *out) {
 out->bits=p->value+q->count; return out->bits;
}
'''
# This is an explicit compiler-intermediate fixture: the middle address has
# already moved into an initialized word packet, and out is register slot 1.
PHYSICAL = DECLARATIONS + '''struct packet { word address; };
word packed(struct first *p, struct last *out, const struct packet *tail) {
 struct middle *q=(struct middle *)tail->address;
 out->bits=p->value+q->count; return out->bits;
}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['plugin','out']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--before',type=Path)
    parser.add_argument('--field-tool',type=Path)
    parser.add_argument('--before-field-tool',type=Path)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,env=env)
        commands.append(dict(label=label,argv=argv,rc=result.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (args.out/(label+'.log.gz')).write_bytes(gzip.compress(result.stdout+result.stderr))
        result.check_returncode();return result.stdout.decode()
    for name,source in [('native',NATIVE),('physical',PHYSICAL)]:
        (args.out/(name+'.c')).write_text(source)
        run(name,['clang-18','-target','bpf','-O1','-g','-fno-discard-value-names',
            '-emit-llvm','-S',args.out/(name+'.c'),'-o',args.out/(name+'.ll')])
    run('native-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',args.out/'native.ll','-o',args.out/'native.o'])
    source=(args.out/'physical.ll').read_text()
    source,count=re.subn(r'(^attributes #0 = \{)',r'\1 "ebpfos.scalar-tail"="r0,2,;1:i64;"',source,flags=re.M)
    assert count==1
    (args.out/'input.ll').write_text(source)
    kinds=btf_types(args.out/'native.o')
    ids={t['name']:i for i,t in kinds.items()if t['kind']==4}
    env=dict(os.environ,EBPFOS_TYPE_BTF=str((args.out/'native.o').resolve()))
    verdicts=[]
    for arm,plugin in [('after',args.plugin)]+([('before',args.before)]if args.before else []):
        output=args.out/(arm+'.ll')
        run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
            '-passes=ebpfos-btf-types,verify',args.out/'input.ll','-S','-o',output],env)
        text=output.read_text();header=next(line for line in text.splitlines()if line.startswith('define ')and '@packed('in line)
        parameters=header[header.index('@packed(')+8:header.index(')')].split(',')
        actual=[re.search(r'"ebpfos.btf.pointee"="(\d+)"',p)for p in parameters]
        actual=[int(m[1])if m else None for m in actual]
        if arm=='after':
            assert actual==[ids['first'],ids['last'],None],actual
            stores=lambda ir:[line.split(', !dbg')[0].strip()for line in ir.splitlines()if line.lstrip().startswith('store ')]
            assert stores(text)==stores(source)
            store=next(line for line in text.splitlines()if line.lstrip().startswith('store '))
            access=re.search(r'!ebpfos.btf.access !(\d+)',store)
            assert access and re.search(r'^!'+access[1]+r' = !\{i64 '+str(ids['last'])+r', i64 0,',text,re.M)
            run('repeat',['opt-18','-load-pass-plugin='+str(plugin.resolve()),
                '-passes=ebpfos-btf-types,verify',output,'-S','-o',args.out/'repeat.ll'],env)
            run('same-repeat',['llvm-diff-18',output,args.out/'repeat.ll'])
        else:
            assert actual==[ids['first'],ids['middle'],ids['last']],actual
        verdicts.append(dict(arm=arm,physical_pointee_ids=actual,store_operands_preserved=arm=='after',executed=False))
    for arm,tool in [('after',args.field_tool),('before',args.before_field_tool)]:
        if not tool:continue
        table=args.out/(arm+'.fields')
        run(arm+'-fields',[tool.resolve(),'--input',args.out/'input.ll','--btf',args.out/'native.o',
            '--table',table,'--load-table',args.out/(arm+'-load.fields'),'--report',args.out/(arm+'-sites.tsv')])
        wanted=ids['last']if arm=='after'else ids['middle']
        assert table.read_text().splitlines()==['function\tbtf_id\toffset\tsize','packed\t'+str(wanted)+'\t0\t8']
        verdicts.append(dict(arm=arm,write_type_id=wanted,physical_destination=arm=='after',executed=False))
    (args.out/'checks.json').write_text(json.dumps(verdicts,indent=2)+'\n')
    print(json.dumps(verdicts))


if __name__=='__main__':main()
