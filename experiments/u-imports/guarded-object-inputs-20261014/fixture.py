"""Build and run the nullable-object representative on separate kernels."""
from pathlib import Path
import gzip,json,subprocess,os,importlib.util,sys,shutil
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-guarded-object-inputs-20261014';R=ROOT/'results/u-guarded-object-inputs-20261014';HERE=Path(__file__).resolve().parent;IMAGE=ROOT/'.build/p-native-unused-bulk-20261014/image';P=ROOT/'.build/wk-busybox-open-scope-20261014T144219Z'
env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')}
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout
if sys.argv[1]=='build':
 for arm,plugin in [('before',B/'before.so'),('after',B/'types.so')]:
  run('fixture-'+arm+'-types',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-object-types,verify',B/'fixture-source.bc','-o',B/('fixture-'+arm+'.bc')])
  run('fixture-'+arm+'-body',['llvm-diff-18',B/'fixture-source.bc',B/('fixture-'+arm+'.bc'),'guarded_owner'])
  run('fixture-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
  run('fixture-'+arm+'-fields',[P/'field-tool','--input',B/('fixture-'+arm+'.bc'),'--btf',IMAGE/'vmlinux','--table',B/('fixture-'+arm+'.scalar'),'--load-table',B/('fixture-'+arm+'.fields'),'--report',B/('fixture-'+arm+'.sites')])
 module=B/'module';module.mkdir(exist_ok=True);shutil.copyfile(HERE/'oracle.c',module/'oracle.c');(module/'Makefile').write_text('obj-m := oracle.o\n')
 run('module-build',['make','-s','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(module),'-j2','modules'])
 run('executor-native-build',['clang++-18','-O2','-static','-DNATIVE',HERE/'execute.cpp','-o',B/'execute-native'])
 run('executor-bpf-build',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi'),HERE/'execute.cpp',P/'field_authority.o',P/'field_authority_load.o',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'execute-bpf'])
 ir=subprocess.check_output(['llvm-dis-18',str(B/'fixture-after.bc'),'-o','-']).decode();assert 'i64 158 to ptr'in ir
 ir=ir.replace('call ptr inttoptr (i64 158 to ptr)()','inttoptr i64 7 to ptr');(B/'invalid.ll').write_text(ir)
 run('invalid-assemble',['llvm-as-18',B/'invalid.ll','-o',B/'invalid.bc']);run('invalid-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'invalid.bc','-o',B/'invalid.o'])
 sys.exit(0)
arm=sys.argv[1];spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
commands=['/bin/busybox mkdir -p /sys /dev','/bin/busybox mount -t sysfs sysfs /sys'];files=[]
if arm=='native':
 image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'module/oracle.ko','oracle.ko'),(B/'execute-native','execute')];commands+=['/bin/busybox insmod /oracle.ko > /output/module.log 2>&1','/bin/busybox mknod /dev/u_guarded_oracle c 240 0','/execute > /output/records 2>&1','echo $? > /output/rc']
elif arm=='after':
 image=IMAGE/'arch/x86/boot/bzImage';files=[(B/'execute-bpf','execute'),(B/'fixture-after.o','program.o'),(B/'fixture-after.fields','fields')];commands+=['/execute /program.o /fields > /output/records 2>&1','echo $? > /output/rc']
else:
 assert arm=='controls';image=IMAGE/'arch/x86/boot/bzImage';files=[(P/'loader','loader')]
 for label,obj in [('before',B/'fixture-before.o'),('invalid',B/'invalid.o')]:
  files.extend([(obj,label+'.o'),(B/'fixture-after.fields',label+'.fields')]);commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,outputs.get('rc',b'').decode().strip(),outputs.get('records',b'').decode()[-160:])
