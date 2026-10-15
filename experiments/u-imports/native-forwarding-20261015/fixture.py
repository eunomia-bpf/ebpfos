"""Separate native/BPF source lock round trip on the real log_wait lock."""
from pathlib import Path
import gzip,importlib.util,json,os,shlex,shutil,subprocess,sys
ROOT=Path('/workspaces/repository');H=Path(__file__).resolve().parent;B=ROOT/'.build/u-native-forwarding-20261015';R=ROOT/'results/u-native-forwarding-20261015';I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
def run(label,args,env=None):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/('fixture-'+label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
def llvm(*args):return shlex.split(subprocess.check_output(['llvm-config-18',*args],text=True))
def build():
 run('build',['clang++-18','-O0',*llvm('--cxxflags','--ldflags','--system-libs','--libs','all'),'-std=c++17','-I'+str(B/'source'),'-I'+str(ROOT/'kernel/tools/lib'),H/'fixture.cpp',I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'fixture'])
 run('source',[B/'fixture',I/'vmlinux',B/'fixture-source.bc']);env={**os.environ,'EBPFOS_TYPE_BTF':str(I/'vmlinux')}
 for arm in ['before','after']:
  run(arm+'-types',['opt-18','-load-pass-plugin='+str(B/('types-'+arm+'.so')),'-passes=ebpfos-btf-object-types,verify',B/'fixture-source.bc','-o',B/('fixture-'+arm+'-types.bc')],env)
  report=run(arm+'-driver',[B/'driver','--input',B/('fixture-'+arm+'-types.bc'),'--entry','lock_control','--btf',I/'vmlinux','--out',B/('fixture-'+arm+'.bc')],env);print(arm,report,flush=True)
  if arm=='after':assert 'log_wait'in report,report
  run(arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
 module=B/'native-module';module.mkdir(exist_ok=True);shutil.copyfile(H/'native.c',module/'oracle.c');(module/'Makefile').write_text('obj-m += oracle.o\n')
 run('native-module',['make','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(module),'modules','-j2'])
 includes=['-I'+str(B/'source'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
 for unit in ['field_authority','field_authority_load']:run(unit,['clang-18','-O2',*includes,'-c',B/('source/tools/componentizer/idioms/'+unit+'.c'),'-o',B/(unit+'.o')])
 run('executor',['clang++-18','-O2','-static',*includes,ROOT/'experiments/u-imports/static-native-storage-20261014/execute.cpp',B/'field_authority.o',B/'field_authority_load.o',I/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'execute'])
def guest(arm):
 spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys'];image=I/'arch/x86/boot/bzImage'
 if arm=='native':
  image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'native-module/oracle.ko','oracle.ko')]
  commands += ["u_head_address=$(/bin/busybox awk '$3==\"log_wait\"{print \"0x\"$1}' /proc/kallsyms)",'/bin/busybox insmod /oracle.ko head_address="$u_head_address" > /output/insmod.log 2>&1','echo $? > /output/rc','/bin/busybox dmesg > /output/records']
 elif arm=='after':
  files=[(B/'execute','execute'),(B/'fixture-after.o','program.o')];commands += ['/execute /program.o > /output/records 2>&1','echo $? > /output/rc']
 else:
  assert arm=='before';(B/'fixture.fields').write_text('function\tbtf_id\toffset\tsize\n');files=[(B/'loader','loader'),(B/'fixture-before.o','program.o'),(B/'fixture.fields','fields')];commands += ['/loader /program.o /output/before /fields > /output/load.log 2>&1']
 outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
 for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,len(outputs),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='build':build()
 else:guest(sys.argv[1])
