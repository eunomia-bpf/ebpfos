"""Never execute an undefined edge or an original exit-group function."""
from pathlib import Path
import gzip,importlib.util,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-unreachable-exits-20261015';R=ROOT/'results/u-unreachable-exits-20261015'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
arm=sys.argv[1];assert arm in ('native','bpf');commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
if arm=='native':
 image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'execute-native','execute')]
 commands+=['/execute > /output/records 2> /output/records.stderr','echo $? > /output/rc']
else:
 image=ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage';files=[(B/'execute-bpf','execute'),(B/'fixture.fields','fields')]
 for variant in ['before','after']:
  files.append((B/('fixture-'+variant+'.o'),variant+'.o'))
  commands+=['/execute /'+variant+'.o /fields > /output/'+variant+'.records 2> /output/'+variant+'.stderr','echo $? > /output/'+variant+'.rc','/bin/busybox mv /output/effects.verifier /output/'+variant+'.verifier']
outputs=m.guest('fixture-'+arm,image,'\n'.join(commands),files)
for name,data in outputs.items():(R/('fixture-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,len(outputs),'files')
