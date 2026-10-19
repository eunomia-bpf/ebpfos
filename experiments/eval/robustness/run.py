#!/usr/bin/env python3
"""Compile five faulty replacement versions and test refusal in isolated KVM."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'experiments/rt-live'))
from runtime.pipeline import guest,packed
from entry_build import sdk_includes

FAULTS=['out-of-bounds','null','endless-loop','unowned-field','wrong-return']
CONTROLS=['array-control','null-control']


def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ['work','out','manifest','unit','image','btf','sdk','compiler','libbpf']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    for name,value in vars(args).items():setattr(args,name,value.resolve())
    work,out=args.work,args.out
    work.mkdir(parents=True,exist_ok=True)
    out.mkdir(parents=True,exist_ok=True)
    commands=[]

    def run(label,argv):
        argv=list(map(str,argv))
        result=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=result.returncode))
        packed(out/(label+'.log.gz'),json.dumps(commands[-1]).encode()+b'\n'+result.stdout+result.stderr)
        packed(out/'commands.json.gz',json.dumps(commands,indent=2).encode())
        result.check_returncode()
        return result.stdout

    rows=json.loads(gzip.decompress(args.manifest.read_bytes()))
    assert len(rows)==1 and rows[0]['status']=='emitted'
    healthy=rows[0]
    name=healthy['function']
    includes=sdk_includes(args.sdk,work,run)
    flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags',
        '--system-libs','--libs','core','irreader','bitwriter'],text=True))
    run('inject-build',['clang++-18','-O1',*flags,'-std=c++17',*includes,
        HERE/'inject.cpp',args.libbpf,'-lelf','-lz','-lzstd','-o',work/'inject'])
    files={'healthy.o':Path(healthy['object']),'healthy.tsv':Path(healthy['fields'])}
    for fault in FAULTS+CONTROLS:
        unit=work/(fault+'.bc')
        run('inject-'+fault,[work/'inject',args.unit,name,fault,args.btf,unit])
        run('codegen-'+fault,[args.compiler/'bpf-codegen','-mtriple=bpf','-mcpu=v4',
            '-filetype=obj',unit,'-o',work/(fault+'.o')])
        files[fault+'.o']=work/(fault+'.o')
    defines=['-DRT_ENTRY_CAPACITY=1','-DRT_INDEPENDENT_OBJECTS']
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static',
        '--ldflags','--system-libs','--libs','support'],text=True))
    run('controller-build',['clang++-18','-static','-O2','-std=c++17',*defines,*includes,
        '-I/usr/lib/llvm-18/include','-MD','-MF',work/'controller.d',HERE/'controller.cpp',
        args.compiler/'field_authority.o',args.compiler/'field_authority_load.o',args.libbpf,
        *libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    for label,source in [('manager',ROOT/'experiments/rt-live/function_entries.bpf.c'),
                         ('hits',HERE/'hits.bpf.c')]:
        run(label+'-build',['clang-18','-target','bpf','-mcpu=v3','-O2','-g',*defines,*includes,
            '-I/usr/include/x86_64-linux-gnu','-c',source,'-o',work/(label+'.o')])
        files[label+'.o']=work/(label+'.o')
    files['controller']=work/'controller'
    healthy=dict(healthy,object='/healthy.o',fields='/healthy.tsv')
    (work/'functions.json').write_text(json.dumps([healthy]))
    files['functions.json']=work/'functions.json'
    packed(out/'inputs.json.gz',json.dumps([dict(guest=key,path=str(path),
        bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        for key,path in files.items()],indent=2).encode())
    dependencies=shlex.split((work/'controller.d').read_text().replace('\\\n',' ').split(':',1)[1])
    sources={Path(p).resolve()for p in dependencies if p.startswith(str(ROOT))}
    sources.update(p for p in HERE.iterdir()if p.is_file())
    sources.update([ROOT/'runtime/pipeline.py',ROOT/'tools/kvm_guest.py'])
    with tarfile.open(out/'source.tar.gz','w:gz')as archive:
        for source in sorted(sources):
            archive.add(source,arcname=source.relative_to(ROOT),recursive=False)
    with zipfile.ZipFile(out/'inputs.zip','w',compression=zipfile.ZIP_DEFLATED)as archive:
        for key,path in files.items():archive.write(path,key)
        archive.write(args.unit,'healthy-unit.bc')
        archive.write(args.manifest,'prepared-manifest.json.gz')
        for fault in FAULTS+CONTROLS:archive.write(work/(fault+'.bc'),fault+'.bc')
    packed(out/'method.json.gz',json.dumps(dict(argv=sys.argv,function=name,
        image=str(args.image),btf=str(args.btf),faults=FAULTS,positive_controls=CONTROLS,
        injection='evaluation-only LLVM IR after normal lowering; ordinary BPF code generation',
        authority='exact unchanged healthy write-authority table for every version',
        workload='128 middle-page read/write protection cycles; check permissions and all three page sentinels',
        canonical_inputs_copied=0),indent=2).encode())
    for arm in ['native','replacements']:
        launch=('/controller '+('--native'if arm=='native'else'/functions.json')+
                ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
        packed(out/(arm+'-launch.sh.gz'),launch.encode())
        guest(work/arm,out,args.image,{'controller':files['controller']}if arm=='native'else files,
            launch,arm,memory_mib=2048,timeout_seconds=180,retire_staging=True)
        rc=gzip.decompress((out/arm/'controller.rc.gz').read_bytes()).strip()
        summary=json.loads(gzip.decompress((out/arm/'summary.json.gz').read_bytes()))
        print(json.dumps(dict(arm=arm,rc=rc.decode(),**summary)),flush=True)
        if rc!=b'0' or summary['errors']:raise RuntimeError('retain failed '+arm+' guest')


if __name__=='__main__':main()
