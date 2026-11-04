"""UC2 experiment adapter: guest proposals use the existing compiler and linker."""
import argparse,csv,gzip,io,json,os,shutil,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest,write_serial_artifact
from runtime.link.pipeline import emit
from runtime.link.image import prepare
from tools.aot.sections import read_entry_program
from tools.componentizer.effects.contract import compare,checker

p=argparse.ArgumentParser();p.add_argument('--preflight',action='store_true');p.add_argument('--run',required=True);p.add_argument('--negative-only',action='store_true');p.add_argument('--witness-only',action='store_true');p.add_argument('--real-fixes',action='store_true');p.add_argument('--source-c',action='store_true');p.add_argument('--image-inputs',type=Path);p.add_argument('--compiler',type=Path);p.add_argument('--reuse-compiled');p.add_argument('--packager',type=Path);p.add_argument('--source-constants',action='store_true');args=p.parse_args()
inputs=Path('/workspaces/uc2-inputs');aot=Path('/workspaces/AOTDEMO-inputs');out=ROOT/'results/uc2'/args.run;out.mkdir(parents=True)
work=inputs/args.run;work.mkdir(parents=True)
context=args.image_inputs or aot
image_types=context/('native.vmlinux'if args.image_inputs else'component-aot-fixed.vmlinux')
image_kernel=context/('native.bzImage'if args.image_inputs else'component-aot-fixed.bzImage')
exporter=(args.compiler/'image_export') if args.compiler and (args.compiler/'image_export').is_file() else context/'image_export'
image_exporter=exporter if exporter.is_file() else aot/'build/image_export'
(out/'workload.c.gz').write_bytes(gzip.compress(Path(__file__).with_name('proposal.c').read_bytes()))
(out/'driver.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
commands=[];cases={};buffer=b''
def run(label,argv,**kw):
    t=time.monotonic_ns();r=subprocess.run(list(map(str,argv)),capture_output=True,text=True,**kw)
    commands.append(dict(label=label,argv=list(map(str,argv)),rc=r.returncode,nanoseconds=time.monotonic_ns()-t,stdout=r.stdout,stderr=r.stderr))
    (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
    r.check_returncode();return r.stdout

def compile_proposal(id,target,source):
    d=work/f'case-{id:02d}';d.mkdir();(d/'source.c').write_text(source)
    record=dict(id=id,target=target,compiler='pending',verifier='pending',effects='pending',reason='');cases[id]=record
    try:
        native=json.loads((inputs/'native-command.json').read_text())
        i=native.index('-disable-llvm-passes');del native[i-1:i+1]
        native[native.index(str(inputs/'original-frontend.bc'))]=str(d/'source.bc')
        native[native.index(str(ROOT/'kernel/kernel/sys.c'))]=str(d/'source.c')
        native+=['-I'+str(inputs),'-Xclang','-no-enable-noundef-analysis']
        run(f'{id}-native',native,cwd=aot/'build')
        run(f'{id}-bpf',['clang-18','-target','bpf','-O2','-g','-emit-llvm','-I'+str(inputs),'-c',d/'source.c','-o',d/'bpf.bc'])
        run(f'{id}-entry',[aot/'census-unit',d/'bpf.bc',target,d/'load.bc'])
        emit(d,d/'load.bc',d/'version.o',codegen=str(aot/'bpf-codegen'))
        plan=prepare([dict(object=str(d/'version.o'),program=read_entry_program(d/'version.o'),target=target,tier='verified')],d/'package')
        record['compiler']='compiled'
    except Exception as e:
        (d/'package').mkdir(exist_ok=True);(d/'package/compile-error').write_text(str(e));record.update(compiler='refused',reason=str(e))
    archive=io.BytesIO()
    with tarfile.open(fileobj=archive,mode='w') as tar:
        for f in (d/'package').iterdir():
            if f.is_file():
                data=f.read_bytes();info=tarfile.TarInfo(f.name);info.size=len(data);info.mode=0o644;tar.addfile(info,io.BytesIO(data))
    return archive.getvalue()

def effects(id):
    r=cases[id];d=work/f'case-{id:02d}'
    if r['compiler']!='compiled':return False
    try:
        old=inputs/(r['target']+'-effects.json')
        if not old.exists():run(f'{id}-old-effects',[inputs/'effects-reader','--input',inputs/('sys-baseline.bc' if r['target']=='__x64_sys_getegid' else 'sched-baseline.bc' if r['target']=='__x64_sys_sched_get_priority_max' else 'original.bc'),'--function',r['target'],'--shared-state','--differential','--output',old])
        run(f'{id}-new-effects',[inputs/'effects-reader','--input',d/'source.bc','--function',r['target'],'--shared-state','--differential','--output',d/'effects.json'])
        v=compare(json.loads(old.read_text()),json.loads((d/'effects.json').read_text()));(d/'comparison.json').write_text(json.dumps(v,indent=2)+'\n');r.update(effects=v['allowed'],reason=v['reason']);return v['allowed']
    except Exception as e:r.update(effects='failed',reason=str(e));return False

def serial(process,new):
    global buffer
    buffer+=new
    while b'\n' in buffer:
        line,buffer=buffer.split(b'\n',1);line=line.strip().decode(errors='replace')
        if line.startswith('UC2_SOURCE '):
            _,ident,target,hexed=line.split(' ',3);id=int(ident);print('proposal',id,target,flush=True)
            payload=compile_proposal(id,target,bytes.fromhex(hexed).decode());write_serial_artifact(process.stdin,payload)
        elif line.startswith('UC2_VERIFY '):
            _,ident,rc=line.split();id=int(ident);cases[id]['verifier']=int(rc);allowed=effects(id)
            process.stdin.write(f'UC2_EFFECT {id} {int(allowed)}\n'.encode());process.stdin.flush()
            print('admission',cases[id],flush=True)
            (out/'admission-host.json').write_text(json.dumps(list(cases.values()),indent=2)+'\n')
        elif line.startswith('UC2_DONE ') or line=='UC2_COMPLETE':print(line,flush=True)

if args.real_fixes:
    from tools.kvm_guest import available_memory_gib
    print(run('memory-before-replay',['free','-g']),flush=True)
    while available_memory_gib()<12:
        print('UC2 replay waiting for requested 12 GiB available',flush=True)
        time.sleep(30)
    from tools.componentizer.whole_kernel.compile_source import compile_source
    from runtime.native.native_build import compiler_command
    from runtime.native.native_entries import source_type_command
    front=inputs/'real-fixes/source-pairs/frontend'
    pairs=json.loads((front/'pairs.json').read_text())['pairs']
    comparator=work/'effects-checker';shutil.copy2(checker(),comparator)
    reader=work/'effects-reader'
    run('effects-reader-build',[sys.executable,ROOT/'tools/compiler.py','effects','build',reader])
    (out/'effects-toolchain.json').write_text(json.dumps(dict(reader=str(reader),comparator=str(comparator)),indent=2)+'\n')
    if args.reuse_compiled:
        previous=inputs/args.reuse_compiled
        members=json.loads((ROOT/'results/uc2'/args.reuse_compiled/'members.json').read_text())
        for row in members:
            for key in ['export_rc','stdout','stderr','effects','effects_fixed_proposal','effects_regression']:
                row.pop(key,None)
            row['directory']=str(work/f"{row['pair']:03d}-{row['version']}");Path(row['directory']).mkdir()
        compiled=previous/'compiled';compilation=json.loads((compiled/'compilation.json').read_text())
        if args.compiler:
            sources=[]
            for row in sorted((r for r in members if 'module'in r),key=lambda r:r['module']):
                folder=previous/'extracted'/str(row['module'])
                selected=next(x for x in csv.DictReader((folder/'functions-0.tsv').open(),delimiter='\t') if x['function']==row['function'])
                sources.append(folder/(selected['id']+'.bc'))
            compiled=work/'compiled'
            compilation=compile_source(sources,args.compiler,image_types,compiled)
    else:
        sources=[];members=[];extracted=work/'extracted'
        for ident,pair in enumerate(pairs):
            for version in ['old','new']:
                d=work/f'{ident:03d}-{version}';d.mkdir()
                artifact=Path(pair[version]['ir']).relative_to('/workspaces/repository/results/u-global-declarations-20261024/frontend')
                source=d/'source.bc'
                if not args.source_c:source.write_bytes(gzip.decompress((front/artifact).read_bytes()))
                row=dict(pair=ident,commit=pair['commit'],function=pair['function'],version=version,directory=str(d),source=str(source),stage='pending')
                try:
                    if args.source_c:
                        metadata=json.loads(gzip.decompress((front/pair['commit']/'frontend.json.gz').read_bytes()))
                        declaration=next(f for f in metadata['functions']if f['function']==pair['function'])
                        original=(context/'build/source').resolve()/declaration['path']
                        c=d/'source.c';c.write_bytes(gzip.decompress((front/artifact.parent/(version+'-source.c.gz')).read_bytes()))
                        recipe=context/'build'/declaration['recipe'];row['recipe_kind']='matching_unit'
                        if not recipe.exists():
                            recipe=context/'build/kernel/.sys.o.cmd';row['recipe_kind']='common_AOT_configuration'
                        native=compiler_command(recipe)
                        if row['recipe_kind']=='common_AOT_configuration':
                            native=[a for a in native if not a.startswith(('-DKBUILD_','-D__KBUILD_'))]
                            saved=json.loads(gzip.decompress((front/artifact.parent/(version+'-frontend-command.json.gz')).read_bytes()))['argv']
                            native += [a for a in saved if a.startswith(('-DKBUILD_','-D__KBUILD_'))]
                        overlay=d/'source-overlay.json'
                        overlay.write_text(json.dumps({'version':0,'roots':[{'type':'file','name':str(original),'external-contents':str(c),'use-external-name':False}]}))
                        command=[*native,'-ivfsoverlay',str(overlay),'-emit-llvm','-c',str(original),'-o',str(source)]
                        command=source_type_command(command,[pair['function']],(args.compiler/'source-declarations.so')if args.compiler and(args.compiler/'source-declarations.so').exists()else aot/'source-declarations.so',d/'declarations')
                        run(f'{ident}-{version}-C-frontend',command,cwd=context/'build')
                    module=len(sources)
                    run(f'{ident}-{version}-extract',[(args.compiler or Path('/workspaces/rung1-inputs/compiler-20261031-lazy'))/'units','--input',source,'--out',extracted/str(module),'--native-pointer-results','--select-function='+pair['function']])
                    manifest=list(csv.DictReader((extracted/str(module)/'functions-0.tsv').open(),delimiter='\t'))
                    if not manifest:
                        row.update(stage='source_root_unavailable',error='source extractor emitted no selected root')
                    else:
                        selected=next(x for x in manifest if x['function']==pair['function'])
                        sources.append(extracted/str(module)/(selected['id']+'.bc'));row['module']=module
                except Exception as error:row.update(stage='C_frontend_or_extraction_failed'if args.source_c else'extraction_failed',error=str(error))
                members.append(row)
                (out/'members.json').write_text(json.dumps(members,indent=2)+'\n')
        compiler=args.compiler or Path('/workspaces/rung1-inputs/compiler-20261031-lazy')
        compilation=compile_source(sources,compiler,image_types,work/'compiled')
        compiled=work/'compiled'
    by_module={((int(r['id'].split('_')[0]) if '_' in r['id'] else 0),r['function']):r for r in compilation}
    files={'image-export':image_exporter};launch='';loaded=[]
    for row in members:
        if 'module' not in row:continue
        r=by_module.get((row['module'],row['function']))
        if r is None:
            row.update(stage='source_root_unavailable',compiler_error='current compiler emitted no selected root');continue
        row.update(stage=r['stage'],compiler_error=r['error'])
        if r['stage']!='compiled':continue
        d=Path(row['directory']);name=row['function'];label=f"{row['pair']:03d}-{row['version']}"
        try:
            from tools.aot.census import prepare as prepare_census
            census=d/'census';unit=census/r['id'];unit.mkdir(parents=True)
            (unit/'lowered.bc').symlink_to(compiled/r['id']/'lowered.bc')
            if args.source_constants:(unit/'source.bc').symlink_to(compiled/r['id']/'source.bc')
            (census/'compilation.json').write_text(json.dumps([r]))
            prepare_census(census,context/'native.o',d/'prepared',args.packager or (args.compiler/'census-unit' if args.compiler else aot/'census-unit'),args.compiler/'bpf-codegen' if args.compiler else aot/'bpf-codegen')
            entries=json.loads((d/'prepared/entries.json').read_text())
            authority=context/'field-authority.tsv'
            prepare([{**entry,'tier':'verified',**({'field_authority':str(authority)} if authority.is_file() else {})}for entry in entries],d/'package')
            row['stage']='packaged'
            for f in (d/'package').iterdir():
                if f.is_file():files[label+'/'+f.name]=f
            launch+=f'cd /{label}\n/image-export image.tsv /output/{label} > /output/{label}.stdout 2> /output/{label}.stderr\necho $? > /output/{label}.rc\n'
            loaded.append(label)
        except Exception as error:row.update(stage='packaging_or_backend_failed',compiler_error=str(error))
        (out/'members.json').write_text(json.dumps(members,indent=2)+'\n')
    positive=inputs/'scope-witness-01/case-10/package'
    for f in positive.iterdir():
        if f.is_file():files['positive/'+f.name]=f
    control='cd /positive\n/image-export image.tsv /output/positive-{tag} > /output/positive-{tag}.stdout 2> /output/positive-{tag}.stderr\necho $? > /output/positive-{tag}.rc\n'
    launch=control.format(tag='before')+launch+control.format(tag='after')+'echo UC2_REAL_FIXES_COMPLETE > /output/complete\n'
    (out/'members.json').write_text(json.dumps(members,indent=2)+'\n')
    (out/'guest-launch.sh').write_text(launch)
    guest(work/'guest',out,image_kernel,files,launch,'admission',memory_mib=2048,retire_staging=True,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
    raw=out/'admission'
    for label in ['positive-before','positive-after']:
        rc=gzip.decompress((raw/(label+'.rc.gz')).read_bytes()).decode().strip()
        if rc!='0':raise RuntimeError('known verified control failed: '+label)
    if gzip.decompress((raw/'complete.gz').read_bytes()).strip()!=b'UC2_REAL_FIXES_COMPLETE':raise RuntimeError('incomplete real-fix guest')
    for row in members:
        if row['stage']!='packaged':continue
        label=f"{row['pair']:03d}-{row['version']}"
        row['export_rc']=int(gzip.decompress((raw/(label+'.rc.gz')).read_bytes()).decode())
        row['stdout']=gzip.decompress((raw/(label+'.stdout.gz')).read_bytes()).decode()
        row['stderr']=gzip.decompress((raw/(label+'.stderr.gz')).read_bytes()).decode()
        print(row['pair'],row['version'],row['function'],'export rc',row['export_rc'],flush=True)
    (out/'members.json').write_text(json.dumps(members,indent=2)+'\n')
    for row in members:
        if row.get('export_rc')!=0:continue
        d=Path(row['directory']);pair=pairs[row['pair']];models={}
        try:
            for version in ['old','new']:
                partner=next(x for x in members if x['pair']==row['pair'] and x['version']==version)
                output=d/(version+'-effects.json')
                run(f"{row['pair']}-{version}-effects",[reader,'--input',partner['source'],'--function',row['function'],'--shared-state','--differential','--output',output])
                models[version]=json.loads(output.read_text())
            verdict=compare(models['new'],models['old'],binary=comparator)
            (d/'effects-comparison.json').write_text(json.dumps(verdict,indent=2)+'\n');row['effects']=verdict
            row['effects_fixed_proposal']=compare(models['old'],models['new'],binary=comparator)
            (d/'effects-fixed-proposal.json').write_text(json.dumps(row['effects_fixed_proposal'],indent=2)+'\n')
        except Exception as error:row['effects']=dict(allowed=False,reason='effects_error',error=str(error))
        (out/'members.json').write_text(json.dumps(members,indent=2)+'\n')
    print('completed',len(pairs),'existing pairs;',len(loaded),'actual export attempts; no bug body published or executed',flush=True)
    sys.exit(0)

if args.negative_only:
    from tests.toolchain import libbpf
    helper_headers=str(libbpf().parent)
    files={'image-export':image_exporter}
    launch=''
    for unit,names in [('verifier_uninit',['read_uninitialized_register','read_invalid_register','t_init_r0_before_exit']),('verifier_basic_stack',['stack_out_of_bounds'])]:
        obj=inputs/(unit+'.o')
        run('upstream-'+unit,['clang-18','-target','bpf','-O2','-g','-D__TARGET_ARCH_x86',*[arg for inc in ['kernel/tools/testing/selftests/bpf','kernel/tools/lib','kernel/tools/include','kernel/tools/include/uapi',helper_headers,'/usr/include/x86_64-linux-gnu'] for arg in ['-I',ROOT/inc if not inc.startswith('/') else inc]],'-c',ROOT/('kernel/tools/testing/selftests/bpf/progs/'+unit+'.c'),'-o',obj])
        for name in names:
            package=work/name
            prepare([dict(object=str(obj),program=name,target='__x64_sys_getuid',tier='verified')],package)
            for f in package.iterdir():
                if f.is_file():files[name+'/'+f.name]=f
            launch+=f'cd /{name}\n/image-export image.tsv /output/{name} > /output/{name}.stdout 2> /output/{name}.stderr\necho $? > /output/{name}.rc\n'
    guest(work,out,image_kernel,files,launch,'negative',memory_mib=2048,retire_staging=True,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
    print('upstream admission negatives completed',flush=True)
    sys.exit(0)

run('workload',['clang-18','-O2','-static','-Wall','-Wextra','-Werror','-I'+str(ROOT),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),Path(__file__).with_name('proposal.c'),ROOT/'runtime/link/kernel_rule.c',ROOT/'runtime/link/cgroup_rule.c',Path('/workspaces/IMAGE-inputs/compiler-20261031-lazy/libbpf.a'),'-lelf','-lz','-lzstd','-o',inputs/'proposal'])
files={'proposal':inputs/'proposal','model.c':Path(__file__).with_name('model.c'),'image-link':aot/'image-link','image-export':image_exporter}
launch='''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup
/proposal '''+('--witness' if args.witness_only else '--preflight' if args.preflight else '')+''' > /output/controller.stdout
'''
guest(work,out,image_kernel,files,launch,'uc2',memory_mib=2048,retire_staging=True,on_serial=serial,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
launch_rc=gzip.decompress((out/'uc2/launch.rc.gz').read_bytes()).decode().strip()
print('launch rc',launch_rc,flush=True)
if launch_rc!='0':raise RuntimeError('guest workload failed: '+launch_rc)
for name in ['admission.csv','peer.csv']:
    print(name,gzip.decompress((out/'uc2'/(name+'.gz')).read_bytes()).decode(),flush=True)
