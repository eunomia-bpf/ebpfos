"""Run selected object views; native and verified comparisons are explicit."""
import argparse
import gzip
import json
import subprocess
from pathlib import Path
from runtime.link.pipeline import ROOT, guest
from tools.componentizer.effects.contract import static_link_flags


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['sdk','libbpf','image','work','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    input_group=parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--session',type=Path,help='JSON-lines commands')
    input_group.add_argument('--plan',type=Path,help='JSON object with commands; expected errno may be keyed by mode')
    parser.add_argument('--file',action='append',default=[],help='Guest basename=host file')
    parser.add_argument('--memory-mib',type=int,default=512,help='KVM guest RAM; verifier limits are unchanged')
    parser.add_argument('--timeout-seconds',type=int,default=180,help='Guest watchdog including complete result export')
    parser.add_argument('--followup-plan',type=Path,action='append',default=[],help='Run another independent controller in the same boot after this plan')
    parser.add_argument('--effects-reader',type=Path,help='retained shared source-effects executable for a reproducible replay')
    parser.add_argument('--binding-ir',type=Path,help='complete original configured image IR, before binding hooks, for table address-use analysis')
    parser.add_argument('--binding-optimized-ir',type=Path,help='optimized native image IR for shared table ownership and inline-use analysis')
    parser.add_argument('--binding-elf',type=Path,help='native ELF for shared table function-address alias analysis')
    parser.add_argument('--differential-effects',action='store_true',
                        help='compare change-dependent effects and retain complete original field authority')
    parser.add_argument('--mode',choices=['protected','native-comparison','verified-comparison','mixed-comparison'],default='mixed-comparison',
                        help='protected refuses changed callbacks until protected admission and guard-fault rollback are complete; comparison modes are explicit')
    return run_session(**vars(parser.parse_args()))


def run_session(*, sdk, libbpf, image, work, out, plan=None, session=None,
                file=(), followup_plan=(), effects_reader=None, binding_ir=None, binding_optimized_ir=None, binding_elf=None,
                differential_effects=False, mode="mixed-comparison", memory_mib=512, timeout_seconds=180):
    """Run an object session through the same path as tools/rt.py.

    Source effects, compatibility and BTF/ABI checks remain in this path.
    Native bodies are trusted staged versions; BPF bodies need real admission.
    """
    from types import SimpleNamespace
    if mode not in ('protected','native-comparison','verified-comparison','mixed-comparison'):
        raise ValueError('unknown object session mode: ' + str(mode))
    if (plan is None) == (session is None):
        raise ValueError('supply exactly one plan or session')
    args = SimpleNamespace(**locals())
    for name in ['sdk', 'libbpf', 'image', 'work', 'out', 'plan', 'session', 'effects_reader', 'binding_ir', 'binding_optimized_ir', 'binding_elf']:
        value = getattr(args, name)
        if value is not None:
            setattr(args, name, Path(value))
    args.followup_plan = tuple(map(Path, followup_plan))
    work=args.work.resolve();out=args.out.resolve()
    work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,command):
        command=list(map(str,command));q=subprocess.run(command,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout
    for name in ['runtime/process/object_link.py','runtime/link/api.py','runtime/link/sdk.py','runtime/link/operations.py','runtime/link/pipeline.py','runtime/link/host/object_link.cpp','runtime/link/host/native_btf.h','runtime/link/host/source_compatibility.h','runtime/link/host/source_registry.h','tools/componentizer/effects/contract.h','tools/componentizer/effects/field_authority.h','tools/componentizer/idioms/field_authority.c','runtime/link/host/object_views.bpf.c','runtime/link/include/object_views.h','runtime/link/host/native_policy.h','runtime/link/host/retirement_wait.h','runtime/link/host/native_entries.bpf.c','runtime/link/include/native_entries.h']:
        (out/(name.replace('/','-')+'.gz')).write_bytes(gzip.compress((ROOT/name).read_bytes()))
    # Derive contracts in the framework, rather than trusting a caller-written
    # effects JSON. Native code and its source IR remain trusted build inputs.
    reader=args.effects_reader.resolve() if args.effects_reader else work/'source-effects'
    if not args.effects_reader:
        run('source-reader-build',['python3', ROOT/'tools/compiler.py', 'effects', 'build',reader])
    contracts={};derived={};session=[];objects={};object_names={}
    if args.plan:
        commands=json.loads(args.plan.read_text())['commands']
        (out/'input-plan.json.gz').write_bytes(gzip.compress(args.plan.read_bytes()))
    else:
        commands=[json.loads(line) for line in args.session.read_text().splitlines() if line.strip()]
    lengths=[len(commands)]
    for index,path in enumerate(args.followup_plan,1):
        extra=json.loads(path.read_text())['commands'];lengths.append(len(extra));commands.extend(extra)
        (out/('input-plan-'+str(index)+'.json.gz')).write_bytes(gzip.compress(path.read_bytes()))
    from runtime.link.operations import tables, attach, shared_owners, attach_shared
    attach(commands, tables(args.binding_ir, work, out, run, optimized=args.binding_optimized_ir) if args.binding_ir else [])
    if any('shared_object' in command for command in commands):
        if not all([args.binding_ir, args.binding_optimized_ir, args.binding_elf]):
            raise ValueError('shared objects require original IR, optimized IR and native ELF')
        owners = shared_owners(args.binding_ir.resolve(), args.binding_optimized_ir.resolve(),
                              args.binding_elf.resolve(), work, out, run)
    else:
        owners = []
    attach_shared(commands, owners)
    # A journal contains the complete binding unit. Use the same request
    # layout in its BPF manager and host controller, including follow-up plans.
    native_capacity=max((len(command.get('bindings', [])) for command in commands
                         if command.get('op')=='prepare_global'), default=1)
    native_defines=['-DRT_NATIVE_CAPACITY='+str(max(1, native_capacity))]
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
                run(name,[''+str(reader),'--input',source,'--function',function,'--shared-state','--linux-primitives',
                          *(['--differential'] if args.differential_effects else []),'--output',destination])
                (out/(name+'.gz')).write_bytes(gzip.compress(destination.read_bytes()))
                derived[key]=name;contracts[name]=destination
            if args.differential_effects and command['op']=='baseline':
                name=derived[key];destination=contracts[name]
                model=json.loads(destination.read_text())
                if 'original_field_authority' not in model:
                    original=work/(name+'.original.json')
                    run(name+'-original',[reader,'--input',source,'--function',function,'--shared-state',
                                         '--linux-primitives','--output',original])
                    model['original_field_authority']=json.loads(original.read_text())
                    destination.write_text(json.dumps(model)+'\n')
                    (out/(name+'.gz')).write_bytes(gzip.compress(destination.read_bytes()))
                    (out/(original.name+'.gz')).write_bytes(gzip.compress(original.read_bytes()))
            member['effects']='/'+derived[key]
        session.append(command)
    prepared=work/'session.jsonl';prepared.write_text(''.join(json.dumps(command)+'\n' for command in session[:lengths[0]]))
    (out/'prepared-session.jsonl.gz').write_bytes(gzip.compress(prepared.read_bytes()))
    from runtime.link.sdk import sdk_includes
    includes=sdk_includes(args.sdk.resolve(),work,run)
    run('object-manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2',*includes,'-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/link/host/object_views.bpf.c','-o',work/'manager.o'])
    if any(command['op']=='prepare_global' for command in session):
        run('native-manager-build',['clang-18','-target','bpf','-mcpu=v3','-g','-O2','-DRT_NATIVE_READBACK=0',*native_defines,*includes,'-I/usr/include/x86_64-linux-gnu','-c',ROOT/'runtime/link/host/native_entries.bpf.c','-o',work/'native-manager.o'])
    libraries=static_link_flags()
    run('field-binder-build',['clang-18','-O2',*includes,'-c',ROOT/'tools/componentizer/idioms/field_authority.c','-o',work/'field-binder.o'])
    run('object-controller-build',['clang++-18','-static','-O2','-pthread','-std=c++17',*native_defines,*includes,'-I/usr/lib/llvm-18/include',ROOT/'runtime/link/host/object_link.cpp',work/'field-binder.o',args.libbpf.resolve(),*libraries,'-lelf','-lz','-lzstd','-o',work/'controller'])
    files={'controller':work/'controller','manager.o':work/'manager.o','session.jsonl':prepared,**contracts,**objects}
    offset=lengths[0]
    for index,length in enumerate(lengths[1:],1):
        path=work/('session-'+str(index)+'.jsonl');path.write_text(''.join(json.dumps(command)+'\n' for command in session[offset:offset+length]));offset+=length
        files[path.name]=path;(out/('prepared-'+path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    if any(command['op']=='prepare_global' for command in session):files['native-manager.o']=work/'native-manager.o'
    for item in args.file:
        name,path=item.split('=',1)
        if not name or '/' in name or name in files:raise ValueError('guest basename invalid or duplicated')
        files[name]=Path(path).resolve()
    mode_argument=' '+args.mode if args.mode!='protected' else ''
    launch=('/bin/busybox --install -s /bin\nmkdir -p /run\n/controller /manager.o /session.jsonl'+mode_argument+' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
    launch+='[ "$(cat /output/controller.rc)" = 0 ] || exit 1\n'
    for index in range(1,len(lengths)):
        destination='/output/session-'+str(index)
        launch+='mkdir '+destination+'\ncp /run/rt-object-contracts/state.json /output/registry-before-'+str(index)+'.json\n'
        launch+='RT_OBJECT_OUTPUT='+destination+' /controller /manager.o /session-'+str(index)+'.jsonl'+mode_argument+' > '+destination+'/controller.log 2>&1\n'
        launch+='rt_controller_result=$?\necho "$rt_controller_result" > '+destination+'/controller.rc\n[ "$rt_controller_result" = 0 ] || exit 1\n'
    launch+='cp /run/rt-object-contracts/state.json /output/source-registry.json\n'
    guest(work,out,args.image.resolve(),files,launch,'object-link',memory_mib=args.memory_mib,timeout_seconds=args.timeout_seconds)
    rc=int(gzip.decompress((out/'object-link/controller.rc.gz').read_bytes()))
    if rc:raise RuntimeError('object session failed: '+str(rc)+'; raw output retained')
    for index in range(1,len(lengths)):
        path=out/('object-link/session-'+str(index)+'/controller.rc.gz')
        if not path.exists() or int(gzip.decompress(path.read_bytes())):raise RuntimeError('followup controller failed: '+str(index)+'; raw output retained')
    trust={'protected':'changed callbacks refused',
           'mixed-comparison':'native members trusted; BPF members verifier-admitted; source-to-object correspondence trusted',
           'native-comparison':'trusted native replacements; no memory-safety or termination proof',
           'verified-comparison':'verifier-admitted BPF callbacks; source-to-object correspondence trusted'}[args.mode]
    result=dict(controller_exit=rc,mode=args.mode,changed_function_verification=False,guard_fault_rollback=False,trust=trust,compatibility='boot-local shared registry; source effects across this linker’s global and retained versions',primitive_contracts='stock Linux spin locks, RCU read side and file references')
    print(json.dumps(result))
    return result


if __name__=='__main__':main()
