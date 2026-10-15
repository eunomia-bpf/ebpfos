#!/usr/bin/env python3
"""Matching native prototypes must preserve proven enclosing memory windows."""
import argparse,json,os,struct,subprocess
from pathlib import Path
from test_enclosing_record_writers import SOURCE
from test_abi_frame_types import btf_types


def main():
    parser=argparse.ArgumentParser(__doc__)
    for key in ('baseline','plugin','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,argv,env=None):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,env=env)
        (args.out/(label+'.log')).write_bytes(p.stdout+p.stderr)
        commands.append(dict(label=label,argv=argv,rc=p.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        p.check_returncode();return p.stdout
    source=args.out/'source.c'
    source.write_text(SOURCE+'\nword whole_write(struct node *p,word n) {p->tag=n;return p->tag;}\n')
    flags=['clang-18','-target','bpf','-O2','-g','-fno-delete-null-pointer-checks']
    run('source',[*flags,'-emit-llvm','-c',source,'-o',args.out/'source.bc'])
    run('image',[*flags,'-c',source,'-o',args.out/'image.o'])
    env={**os.environ,'EBPFOS_TYPE_BTF':str((args.out/'image.o').resolve())}
    results={}
    for arm,plugin in [('baseline',args.baseline),('candidate',args.plugin)]:
        run(arm,['opt-18','-load-pass-plugin='+str(plugin.resolve()),
            '-passes=ebpfos-btf-native-object-arguments,ebpfos-btf-types,verify',args.out/'source.bc','-o',args.out/(arm+'.bc')],env)
        run(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            args.out/(arm+'.bc'),'-o',args.out/(arm+'.o')])
        types=btf_types(args.out/(arm+'.o'))
        functions={t['name']:i for i,t in types.items()if t['kind']==12}
        tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0])
            for t in types.values()if t['kind']==17}
        results[arm]=(types,functions,tags)
    types,functions,tags=results['candidate']
    positive={'tail_write':32,'zero_write':24,'tail_atomic':32,'tail_volatile':32,'nested_read':32}
    changed=0
    for name,extent in positive.items():
        assert (functions[name],'arg:nonnull',0)in tags,name
        assert (functions[name],'arg:trusted',0)not in tags,name
        proto=types[types[functions[name]]['target']]
        pointer=types[struct.unpack_from('<II',proto['payload'])[1]]
        storage=types[pointer['target']]
        assert storage['kind']==3 and struct.unpack('<III',storage['payload'])[2]==extent,(name,storage)
        changed+=(results['baseline'][1][name],'arg:trusted',0)in results['baseline'][2]
    assert changed, 'baseline must expose the narrowing regression'
    assert (functions['whole_write'],'arg:trusted',0)in tags
    negative=('negative_access','optional','frozen_field','owned_field','wrong_member',
              'wrong_offset','const_root','pointee_write','unknown_call','escape_view','whole_write')
    for name in negative:
        observed=[]
        for _,names,annotations in results.values():
            observed.append({(tag,index)for function,tag,index in annotations if function==names[name]})
        assert observed[0]==observed[1],(name,observed)
    summary=dict(positive_windows=len(positive),unchanged_exclusions=len(negative),
                 baseline_narrowed=changed,source_extents=positive,kvm_execution_claim=False)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
