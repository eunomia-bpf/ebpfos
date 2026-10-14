"""Three separate stock KVM guests: refusal, compiled result, native oracle."""
from pathlib import Path
import importlib.util,gzip,subprocess,json,sys,shutil
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-literal-native-imports-20261014';R=ROOT/'results/u-literal-native-imports-20261014'
def run(label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
if sys.argv[1]=='build':
 d=B/'module';d.mkdir(exist_ok=True);shutil.copyfile(Path(__file__).with_name('probe.c'),d/'probe.c');(d/'Makefile').write_text('obj-m := probe.o\n');run('module-build',['make','-s','-C',ROOT/'kernel','O='+str(ROOT/'.build/kvm-test-kernel-x86_64'),'M='+str(d),'-j2','modules'])
 run('execute-build',['clang++-18','-O2','-static','-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),Path(__file__).with_name('execute.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'execute'])
 for arm in ['before','after']:
  run('fixture-'+arm+'-extract',['llvm-extract-18','--func=literal_entry','--glob=_license','--recursive',B/'controls-final'/(arm+'.bc'),'-o',B/('fixture-'+arm+'.bc')]);run('fixture-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
 sys.exit(0)
arm=sys.argv[1];s=importlib.util.spec_from_file_location('u_import_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
files=[(B/'module/probe.ko','probe.ko')];commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
if arm=='native':commands+='/bin/busybox insmod /probe.ko oracle=1 > /output/insmod.log 2>&1\necho $? > /output/rc\n/bin/busybox dmesg > /output/records'
else:
 files.extend([(B/'execute','execute'),(B/('fixture-'+arm+'.o'),'fixture.o')]);commands+='/bin/busybox insmod /probe.ko > /output/insmod.log 2>&1\necho $? > /output/insmod.rc\n/execute /fixture.o > /output/records 2>&1\necho $? > /output/rc'
outputs=m.guest('fixture-'+arm,ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage',commands,files)
for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,outputs.get('rc',b'').decode(),outputs.get('records',b'').decode()[-250:])
