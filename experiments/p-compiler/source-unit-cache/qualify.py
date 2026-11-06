"""Real-unit qualification for shared locking, source keys, and early cutoff."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from tools import toolchain
from tools.componentizer.whole_kernel.compile_source import compile_source
from tools.eval.whole_image.source_cache import SourceCache
from tools.toolchain.source_keys import SourceKeys

HERE = Path(__file__).parent
SELECTION = ['--select=0,10']


def build(args, variant):
    output = args.output/variant
    compiler = output/'compiler'
    compiler.mkdir(parents=True,exist_ok=True)
    for original in args.compiler.iterdir():
        target = compiler/original.name
        if not target.exists():
            target.symlink_to(original.resolve(),target_is_directory=original.is_dir())
    alias = output/'clang++-18'
    alias.symlink_to(shutil.which('clang++-18'))
    overlay = output/'overlay.json'
    relative = Path('tools/componentizer/idioms/stack_record_choices.cpp')
    def mapping(bases):
        overlay.write_text(json.dumps(dict(version=0,**{'use-external-names':False},
            roots=[dict(type='file',name=str(base/relative),
                        **{'external-contents':str(HERE/(variant+'.cpp'))}) for base in bases])))
    mapping([args.source_root])
    os.environ['CXXFLAGS'] = shlex.join(['-ivfsoverlay',str(overlay),'-I'+str(HERE)])
    with toolchain.configured(source_root=args.source_root,cxx=str(alias)) as work:
        mapping([args.source_root,work/'source'])
        subprocess.run(['ninja','-C',str(work),'-t','clean','stack-records.so'],check=True)
    toolchain.install('stack-records.so',compiler/'stack-records.so',
                      source_root=args.source_root,cxx=str(alias))
    metadata = SourceCache(output/'metadata',args.source_root,work=work)
    try:
        descriptor = metadata.sources.tool('stack-records.so')
        (compiler/'source-keys.json').write_text(json.dumps({'stack-records.so':descriptor})+'\n')
    finally:
        metadata.close(complete=True)
    return compiler, descriptor, str(work)


def case(args, output, compiler, shared=True):
    compile_source(args.source,compiler,args.native,output,2,
        cache=output/'legacy-cache',
        unit_source_root=args.source_root if shared else None,
        extract_options=SELECTION)
    rows=json.loads((output/'compilation.json').read_text())
    counts=json.loads(gzip.decompress((output/'cache-metrics.json.gz').read_bytes()))['operations']
    return rows,counts,json.loads((output/'compilation-metrics.json').read_text())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source','compiler','source-root','native','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--case',type=Path)
    parser.add_argument('--backend-cpu',help='exercise a backend-only flag edit')
    args=parser.parse_args()
    args.output=args.output.resolve()
    if args.backend_cpu:
        from unittest.mock import patch
        import run as runner
        original = runner.codegen_flags
        def flags():
            return ['-mcpu='+args.backend_cpu if flag.startswith('-mcpu=') else flag
                    for flag in original()]
        with patch.object(runner, 'codegen_flags', flags):
            rows, counts, metrics = case(args,args.output,args.compiler)
        executed = {name:value for name,value in counts.items()
                    if name.startswith('lower/') and name.endswith('_executed')}
        assert executed == {'lower/codegen_executed':2},counts
        assert counts.get('function_prefix_reused') == 2,counts
        report = dict(cpu=args.backend_cpu,operations=counts,metrics=metrics,
                      stages=[row['stage'] for row in rows])
        (args.output/'backend.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report),flush=True)
        return
    if args.case:
        case(args,args.case,args.compiler)
        return
    args.output.mkdir(parents=True,exist_ok=True)
    legacy,_,legacy_metrics=case(args,args.output/'legacy',args.compiler,False)
    base,base_key,base_work=build(args,'base')
    command=[sys.executable,str(Path(__file__).resolve()),
             '--source',str(args.source),'--compiler',str(base),
             '--source-root',str(args.source_root),'--native',str(args.native),
             '--output',str(args.output)]
    processes=[]
    for name in ('race-a','race-b'):
        log=(args.output/(name+'.log')).open('wb')
        processes.append((subprocess.Popen([*command,'--case',str(args.output/name)],stdout=log,stderr=subprocess.STDOUT),log))
    for process,log in processes:
        rc=process.wait();log.close()
        if rc:raise RuntimeError('concurrent Source failed: '+str(rc))
    races=[]
    for name in ('race-a','race-b'):
        folder=args.output/name
        rows=json.loads((folder/'compilation.json').read_text())
        counts=json.loads(gzip.decompress((folder/'cache-metrics.json.gz').read_bytes()))['operations']
        races.append(counts)
        for left,right in zip(legacy,rows,strict=True):
            assert left['id']==right['id'] and left['stage']==right['stage']
            assert Path(left['object']).read_bytes()==Path(right['object']).read_bytes()
    comment,comment_key,comment_work=build(args,'comment')
    comment_rows,comment_counts,comment_metrics=case(args,args.output/'comment-run',comment)
    assert base_key==comment_key,'comment/rebuild changed the source recipe'
    changed,changed_key,changed_work=build(args,'change')
    change_rows,change_counts,change_metrics=case(args,args.output/'change-run',changed)
    assert base_key!=changed_key
    for rows in (comment_rows,change_rows):
        for left,right in zip(legacy,rows,strict=True):
            assert left['id']==right['id'] and left['stage']==right['stage']
            assert Path(left['object']).read_bytes()==Path(right['object']).read_bytes()
    executed=lambda counts:{name:value for name,value in counts.items()
                            if name.startswith('lower/') and name.endswith('_executed')}
    assert not executed(comment_counts),comment_counts
    totals={}
    for counts in races:
        for name,value in executed(counts).items():totals[name]=totals.get(name,0)+value
    assert totals and all(value==2 for value in totals.values()),totals
    assert change_counts.get('lower/stack-records_executed')==2,change_counts
    for stage in ('idioms','assembly','constant-data','kernel-globals','optimize'):
        assert change_counts.get('lower/'+stage+'_executed',0)==0,change_counts
    for stage in ('memory-lowering','object-arguments','refine','types','codegen'):
        assert change_counts.get('lower/'+stage+'_executed')==1,change_counts
        assert change_counts.get('lower/'+stage+'_reused')==1,change_counts
    result=dict(legacy_metrics=legacy_metrics,races=races,comment=comment_counts,
        comment_metrics=comment_metrics,change=change_counts,change_metrics=change_metrics,
        object_differences=0,units=2,
        private_builds=[base_work,comment_work,changed_work])
    (args.output/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    main()
