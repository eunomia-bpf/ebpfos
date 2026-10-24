"""Run selected object views; native and verified comparisons are explicit."""
import argparse
import gzip
import json
import shlex
import subprocess
from pathlib import Path
from runtime.pipeline import ROOT, guest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['sdk','libbpf','image','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    input_group=parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--session',type=Path,help='JSON-lines commands')
    input_group.add_argument('--plan',type=Path,help='JSON object with commands; expected errno may be keyed by mode')
    parser.add_argument('--file',action='append',default=[],help='Guest basename=host file')
    parser.add_argument('--effects-reader',type=Path,help='retained shared source-effects executable for a reproducible replay')
    parser.add_argument('--mode',choices=['protected','native-comparison','verified-comparison'],default='protected',
                        help='protected refuses changed callbacks until protected admission and guard-fault rollback are complete; comparison modes are explicit')
    args=parser.parse_args();work=args.work.resolve();out=args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,command):
        command=list(map(str,command));q=subprocess.run(command,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout
    for name in ['runtime/object_link.py','runtime/host/object_link.cpp','runtime/host/native_btf.h','runtime/host/source_compatibility.h','tools/componentizer/effects/contract.h','runtime/host/object_views.bpf.c','runtime/include/object_views.h','runtime/host/native_policy.h','runtime/host/native_entries.bpf.c','runtime/include/native_entries.h']:
        (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
    # Derive contracts in the framework, rather than trusting a caller-written
    # effects JSON. Native code and its source IR remain trusted build inputs.
    reader=args.effects_reader.resolve() if args.effects_reader else work/'source-effects'
    if not args.effects_reader:
        run('source-reader-build',['sh',ROOT/'tools/componentizer/effects/build.sh',reader])
    contracts={};derived={};session=[];objects={};object_names={}
    if args.plan:
        commands=json.loads(args.plan.read_text())['commands']
        (out/'input-plan.json.gz').write_bytes(gzip.compress(args.plan.read_bytes()))
    else:
        commands=[json.loads(line) for line in args.session.read_text().splitlines() if line.strip()]
    for command in commands:
        if isinstance(command.get('expect_errno'),dict):command['expect_errno']=command['expect_errno'][args.mode]
        members=[command] if command.get('op')=='baseline' else command.get('bindings',[]) if command.get('op') in ['prepare','prepare_global'] else []
        for member in members:
            if 'object' in member:
                artifact=Path(member['object']).resolve()
                if artifact not in object_names:
                    name='candidate-'+str(len(objects))+'.o';object_names[artifact]=name;objects[name]=artifact
                    (out/(name+'.gz')).write_bytes(gzip.compress(artifact.read_bytes()))
                member['object']='/'+object_names[artifact]
            source=Path(member.pop('source')).resolve()
            function=member.get('source_function',member.get('replacement',member['function']))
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
    if any(command['op']=='prepare_global' for command in session):
        run('native-manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/host/native_entries.bpf.c','-o',work/'native-manager.o'])
    libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
    run('object-controller-build',['clang++-18','-static','-O2','-std=c++17',*includes,'-I/usr/lib/llvm-18/include',ROOT/'runtime/host/object_link.cpp',args.libbpf.resolve(),*libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    files={'controller':work/'controller','manager.o':work/'manager.o','session.jsonl':prepared,**contracts,**objects}
    if any(command['op']=='prepare_global' for command in session):files['native-manager.o']=work/'native-manager.o'
    for item in args.file:
        name,path=item.split('=',1)
        if not name or '/' in name or name in files:parser.error('guest basename invalid or duplicated')
        files[name]=Path(path).resolve()
    mode_argument=' '+args.mode if args.mode!='protected' else ''
    launch=('/bin/busybox --install -s /bin\n/controller /manager.o /session.jsonl'+mode_argument+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
    guest(work,out,args.image.resolve(),files,launch,'object-link',memory_mib=512,timeout_seconds=180)
    rc=int(gzip.decompress((out/'object-link/controller.rc.gz').read_bytes()))
    if rc:raise RuntimeError('object session failed: '+str(rc)+'; raw output retained')
    trust={'protected':'changed callbacks refused',
           'native-comparison':'trusted native replacements; no memory-safety or termination proof',
           'verified-comparison':'verifier-admitted BPF callbacks; source-to-object correspondence trusted'}[args.mode]
    print(json.dumps(dict(controller_exit=rc,mode=args.mode,changed_function_verification=False,guard_fault_rollback=False,trust=trust,compatibility='source effects across session global and retained versions',primitive_contracts='stock Linux spin locks, RCU read side and file references')))


if __name__=='__main__':main()
