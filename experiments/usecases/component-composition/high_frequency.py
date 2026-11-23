"""Prepare the task-labelled filemap pair through the existing source producer.

The sources/plan actions are host preparation. Only USECASE invokes produce
on phobos; it compiles component versions, never an image or toolchain.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from alternate import scan,splice

REVISION='c6426300d83284b1a41d6fc039ca20944912e017'
FUNCTIONS=('filemap_splice_read','splice_folio_into_pipe')


def trace(event,version,object_):
    return ('trace_printk("M10V1 event='+event+' version='+str(version)+
            ' task=%px pid=%d tgid=%d object=%px\\n", current, current->pid, current->tgid, '+object_+');')


def instrument(body,name,version):
    event='outer_enter' if name==FUNCTIONS[0] else 'inner_enter'
    object_='pipe'
    if name==FUNCTIONS[1]:
        body=body.replace('size_t splice_folio_into_pipe(', 'noinline size_t splice_folio_into_pipe(',1)
    brace=body.index('{')
    body=body[:brace+1]+'\n\t'+trace(event,version,object_)+'\n'+body[brace+1:]
    if name==FUNCTIONS[0]:
        for statement,expression in [('return 0;','0'),('return total_spliced ? total_spliced : error;','total_spliced ? total_spliced : error')]:
            if body.count(statement)!=1:
                raise ValueError('pinned outer return changed: '+statement)
            body=body.replace(statement,'return ({ ssize_t m10_result = ('+expression+'); '+
                trace('outer_exit',version,object_)+' m10_result; });')
    return body


def source_text(kernel,revision):
    return subprocess.run(['git','--no-lazy-fetch','-C',str(kernel),'show',revision+':mm/filemap.c'],
        check=True,capture_output=True,text=True).stdout


def sources(kernel,revision,destination):
    original=source_text(kernel,revision)
    spans=scan(original)
    result=[]
    for label,version in (('A',1),('B',2)):
        folder=destination/label;folder.mkdir(parents=True,exist_ok=True)
        for function in FUNCTIONS:
            found=[span for span in spans if span[0]==function]
            if len(found)!=1:raise ValueError('one pinned function definition is required: '+function)
            _,start,end=found[0]
            body=instrument(original[start:end],function,version)
            path=folder/(function+'.c')
            path.write_text('// SPDX-License-Identifier: GPL-2.0-only\n'+body.strip()+'\n')
            result.append(dict(label=label,version=version,function=function,path=str(path),
                source='mm/filemap.c',revision=revision,start_line=original.count('\n',0,start)+1))
    (destination/'sources.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def produce(tree,sources_dir,out,label=None,estimated_additional_gib=None):
    import shutil
    out.mkdir(parents=True,exist_ok=True)
    spec=importlib.util.spec_from_file_location('composition_versions',HERE/'versions.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    original=(tree/'kernel/mm/filemap.c').read_text()
    result={}
    for current in ((label,) if label else ('A','B')):
        volume_before=shutil.disk_usage(out)
        replacement='\n'.join((sources_dir/current/(name+'.c')).read_text() for name in FUNCTIONS)
        updated,replaced,missing=splice(original,replacement,FUNCTIONS)
        if missing or set(replaced)!=set(FUNCTIONS):raise ValueError('pair splice is incomplete: '+str(missing))
        entries,work=module.build(tree,out,'mm/filemap.c',list(FUNCTIONS),updated,current)
        from runtime.link.image import prepare as prepare_image
        prepare_image(entries,work/'prepared',pack_objects=True,native_image=tree/'inputs/aot.vmlinux')
        result[current]=dict(entries=entries,files=str(work/'prepared/files.json'),
                           image=str(work/'prepared/image.tsv'),execution_tier='read from actual load receipt',
                           disk=dict(estimated_additional_gib=estimated_additional_gib,
                               volume_before=volume_before._asdict(),volume_after=shutil.disk_usage(out)._asdict(),
                               retained_bytes=sum(p.stat().st_size for p in (out/current).rglob('*') if p.is_file())))
        (out/('pair-'+current+'.json')).write_text(json.dumps(result[current],indent=2)+'\n')
    from tools.common import file_lock
    with file_lock(out/'pair.lock'):
        versions={name:json.loads((out/('pair-'+name+'.json')).read_text())
                  for name in ('A','B') if (out/('pair-'+name+'.json')).exists()}
        (out/'pair.json').write_text(json.dumps(dict(versions=versions,functions=FUNCTIONS,
            image_build=False,component_producer=True),indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('action',choices=['sources','produce'])
    parser.add_argument('--kernel',type=Path,default=ROOT/'kernel')
    parser.add_argument('--revision',default=REVISION)
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--sources',type=Path,default=HERE/'high-frequency-20261123/versions')
    parser.add_argument('--label',choices=('A','B'),help='one independent producer job per version')
    parser.add_argument('--estimated-additional-gib',type=float,help='pre-job estimate from retained producer sizes')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(action=args.action,functions=FUNCTIONS,revision=args.revision,
            existing_producer='experiments/usecases/component-composition/versions.py:build',
            source_directory=str(args.sources),output=str(args.out),image_build=False,
            label=args.label,estimated_additional_gib=args.estimated_additional_gib,
            producer_would_run=args.action=='produce',producer_ran=False,compile_ran=False)))
        return
    result=sources(args.kernel,args.revision,args.out) if args.action=='sources' else produce(args.tree,args.sources,args.out,args.label,args.estimated_additional_gib)
    print(json.dumps(result))


if __name__=='__main__':main()
