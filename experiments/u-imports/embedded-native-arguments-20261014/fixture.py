"""Separate native and compiled KVM controls for an embedded native input."""
from pathlib import Path
import importlib.util,gzip,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-embedded-native-arguments-20261014';R=ROOT/'results/u-embedded-native-arguments-20261014'
s=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
arm=sys.argv[1]
if arm=='native':
 image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'module/native.ko','native.ko')];commands='/bin/busybox insmod /native.ko > /output/insmod.log 2>&1\necho $? > /output/rc\n/bin/busybox dmesg > /output/records'
else:
 image=ROOT/'.build/wk-typed-store-20261014T100918Z/image/arch/x86/boot/bzImage'
 commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
 if arm in ['before','load-after']:
  a='before' if arm=='before' else 'after'
  files=[(ROOT/'.build/u-loop-regressions-20261014/stats-loader','loader'),(B/('fixture-'+a+'.o'),a+'.o'),(B/('fixture-'+a+'.fields'),a+'.fields')]
  commands+='/loader /'+a+'.o /output/'+a+' /'+a+'.fields > /output/'+a+'.load.log 2>&1\necho $? > /output/rc'
 else:
  files=[(B/'execute','execute'),(B/'fixture-after.o','after.o')]
  commands+='/execute /after.o > /output/records 2>&1\necho $? > /output/rc'
result=m.guest('fixture-'+arm,image,commands,files)
for name,data in result.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(result.get('rc',b'').decode(),result.get('records',b'').decode()[-500:])
