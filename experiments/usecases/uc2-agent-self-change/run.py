"""UC2 experiment adapter: guest proposals use the existing compiler and linker."""
import argparse,csv,gzip,io,json,os,subprocess,sys,tarfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.kvm_guest import guest,write_serial_artifact
from runtime.link.pipeline import emit
from runtime.link.image import prepare
from tools.aot.sections import read_entry_program
from tools.componentizer.effects.contract import compare

p=argparse.ArgumentParser();p.add_argument('--preflight',action='store_true');p.add_argument('--run',required=True);p.add_argument('--negative-only',action='store_true');p.add_argument('--witness-only',action='store_true');args=p.parse_args()
inputs=Path('/workspaces/uc2-inputs');aot=Path('/workspaces/AOTDEMO-inputs');out=ROOT/'results/uc2'/args.run;out.mkdir(parents=True)
work=inputs/args.run;work.mkdir()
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

if args.negative_only:
    files={'image-export':aot/'build/image_export'}
    launch=''
    for unit,names in [('verifier_uninit',['read_uninitialized_register','read_invalid_register','t_init_r0_before_exit']),('verifier_basic_stack',['stack_out_of_bounds'])]:
        obj=inputs/(unit+'.o')
        run('upstream-'+unit,['clang-18','-target','bpf','-O2','-g','-D__TARGET_ARCH_x86',*[arg for inc in ['kernel/tools/testing/selftests/bpf','kernel/tools/lib','kernel/tools/include','kernel/tools/include/uapi','/usr/include/x86_64-linux-gnu'] for arg in ['-I',ROOT/inc if not inc.startswith('/') else inc]],'-c',ROOT/('kernel/tools/testing/selftests/bpf/progs/'+unit+'.c'),'-o',obj])
        for name in names:
            package=work/name
            prepare([dict(object=str(obj),program=name,target='__x64_sys_getuid',tier='verified')],package)
            for f in package.iterdir():
                if f.is_file():files[name+'/'+f.name]=f
            launch+=f'cd /{name}\n/image-export image.tsv /output/{name} > /output/{name}.stdout 2> /output/{name}.stderr\necho $? > /output/{name}.rc\n'
    guest(work,out,aot/'component-aot-fixed.bzImage',files,launch,'negative',memory_mib=2048,retire_staging=True,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
    print('upstream admission negatives completed',flush=True)
    sys.exit(0)

run('workload',['clang-18','-O2','-static','-Wall','-Wextra','-Werror','-I'+str(ROOT),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),Path(__file__).with_name('proposal.c'),ROOT/'runtime/link/kernel_rule.c',ROOT/'runtime/link/cgroup_rule.c',Path('/workspaces/IMAGE-inputs/compiler-20261031-lazy/libbpf.a'),'-lelf','-lz','-lzstd','-o',inputs/'proposal'])
files={'proposal':inputs/'proposal','model.c':Path(__file__).with_name('model.c'),'image-link':aot/'image-link','image-export':aot/'build/image_export'}
launch='''exec 2>/output/controller.stderr
set -e
/bin/busybox ln -s busybox /bin/sh
/bin/busybox mkdir -p /sys/fs/cgroup
/proposal '''+('--witness' if args.witness_only else '--preflight' if args.preflight else '')+''' > /output/controller.stdout
'''
guest(work,out,aot/'component-aot-fixed.bzImage',files,launch,'uc2',memory_mib=2048,retire_staging=True,on_serial=serial,extra_qemu_args=('-cpu','host,pcid=off,la57=off'),kernel_args='pti=off')
launch_rc=gzip.decompress((out/'uc2/launch.rc.gz').read_bytes()).decode().strip()
print('launch rc',launch_rc,flush=True)
if launch_rc!='0':raise RuntimeError('guest workload failed: '+launch_rc)
for name in ['admission.csv','peer.csv']:
    print(name,gzip.decompress((out/'uc2'/(name+'.gz')).read_bytes()).decode(),flush=True)
