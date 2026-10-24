"""Publish source-checked native object views and run owned process groups."""
import argparse
import gzip
import json
import shlex
import subprocess
from pathlib import Path
from runtime.pipeline import ROOT, guest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['session','sdk','libbpf','image','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--file',action='append',default=[],help='Guest basename=host file')
    args=parser.parse_args();work=args.work.resolve();out=args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,command):
        command=list(map(str,command));q=subprocess.run(command,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout
    for name in ['runtime/object_link.py','runtime/host/object_link.cpp','runtime/host/source_compatibility.h','runtime/host/object_views.bpf.c','runtime/include/object_views.h']:
        (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
    # Derive contracts in the framework, rather than trusting a caller-written
    # effects JSON. Native code and its source IR remain trusted build inputs.
    reader=work/'source-effects'
    run('source-reader-build',['sh',ROOT/'tools/componentizer/link_compat/build.sh',reader])
    contracts={};derived={};session=[]
    for line in args.session.read_text().splitlines():
        if not line.strip():continue
        command=json.loads(line)
        members=[command] if command.get('op')=='baseline' else command.get('bindings',[]) if command.get('op')=='prepare' else []
        for member in members:
            source=Path(member.pop('source')).resolve()
            function=member.get('replacement',member['function'])
            key=(str(source),function)
            if key not in derived:
                name='source-effect-'+str(len(derived))+'.json';destination=work/name
                run(name,[''+str(reader),'--input',source,'--function',function,'--shared-state','--linux-primitives','--output',destination])
                (out/(name+'.gz')).write_bytes(gzip.compress(destination.read_bytes()))
                derived[key]=name;contracts[name]=destination
            member['effects']='/'+derived[key]
        session.append(command)
    prepared=work/'session.jsonl';prepared.write_text(''.join(json.dumps(command)+'\n' for command in session))
    (out/'prepared-session.jsonl.gz').write_bytes(gzip.compress(prepared.read_bytes()))
    from entry_build import sdk_includes
    includes=sdk_includes(args.sdk.resolve(),work,run)
    run('object-manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/host/object_views.bpf.c','-o',work/'manager.o'])
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    run('object-controller-build',['clang++-18','-static','-O2','-std=c++17',*includes,'-I/usr/lib/llvm-18/include',ROOT/'runtime/host/object_link.cpp',args.libbpf.resolve(),*libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    files={'controller':work/'controller','manager.o':work/'manager.o','session.jsonl':prepared,**contracts}
    for item in args.file:
        name,path=item.split('=',1)
        if not name or '/' in name or name in files:parser.error('guest basename invalid or duplicated')
        files[name]=Path(path).resolve()
    launch=('/bin/busybox --install -s /bin\n/controller /manager.o /session.jsonl > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
    guest(work,out,args.image.resolve(),files,launch,'object-link',memory_mib=512,timeout_seconds=180)
    rc=int(gzip.decompress((out/'object-link/controller.rc.gz').read_bytes()))
    if rc:raise RuntimeError('object session failed: '+str(rc)+'; raw output retained')
    print(json.dumps(dict(controller_exit=rc,trust='image-resident native versions',compatibility='source effects across session global and retained versions',primitive_contracts='stock Linux spin locks, RCU read side and file references')))


if __name__=='__main__':main()
