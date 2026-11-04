"""Separate-native read-only control of real global and CPU storage."""
from pathlib import Path
import gzip,importlib.util,json,os,shutil,subprocess,sys
ROOT=Path('/workspaces/repository');HERE=Path(__file__).resolve().parent
B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014';IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def run(label,args,env=None):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env)
 (R/('fixture-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
def build():
 run('source',[B/'fixture',IMAGE/'vmlinux',B/'fixture-source.bc'])
 env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')}
 for arm in ('before','after'):
  text=run(arm+'-driver',[(B/'driver-final'if arm=='before'else B/'driver-final-corrected'),'--input',B/'fixture-source.bc','--entry','storage_read','--btf',IMAGE/'vmlinux','--out',B/('fixture-'+arm+'.bc')],env)
  print(arm,text,flush=True)
  run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
 module=B/'native-module';module.mkdir(exist_ok=True);shutil.copyfile(HERE/'native.c',module/'oracle.c')
 (module/'Makefile').write_text('obj-m += oracle.o\nccflags-y += -I/workspaces/repository/kernel -Wno-unused-function -Wno-unused-variable\n')
 run('native-module',['make','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(module),'modules','-j2'])
 for arm in ('before','after'):(B/('fixture-'+arm+'.bc')).unlink(missing_ok=True)
def guest(arm):
 spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys'];image=IMAGE/'arch/x86/boot/bzImage'
 if arm=='native':
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'native-module/oracle.ko','oracle.ko')]
  commands += ["u_namespace_address=$(/bin/busybox awk '$3==\"rcu_state\"{print \"0x\"$1}' /proc/kallsyms)",
      "u_clock_address=$(/bin/busybox awk '$3==\"timer_bases\"{print \"0x\"$1}' /proc/kallsyms)",
      '/bin/busybox insmod /oracle.ko clock_address="$u_clock_address" namespace_address="$u_namespace_address" > /output/insmod.log 2>&1',
      'echo $? > /output/rc','/bin/busybox dmesg > /output/records']
 elif arm=='after':
  files=[(B/'execute','execute'),(B/'fixture-after.o','program.o')]
  commands += ['/execute /program.o > /output/records 2>&1','echo $? > /output/rc']
 else:
  assert arm=='before';files=[(B/'loader','loader'),(B/'fixture-before.o','program.o')]
  commands += ['/loader /program.o /output/before > /output/load.log 2>&1']
 outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
 for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,len(outputs),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='build':build()
 else:guest(sys.argv[1])
