"""Run narrow-field controls on private bytes; native Linux is separate."""
from pathlib import Path
import gzip,importlib.util,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014'
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
arm=sys.argv[1];assert arm in ('native','bpf');commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
if arm=='native':
 image=ROOT/'.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage';files=[(B/'pair-native','execute')]
 commands+=['/execute > /output/records 2> /output/records.stderr','echo $? > /output/rc']
else:
 image=ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage';files=[(B/'pair-bpf','execute'),(B/'pair.fields','pair.fields')]
 for variant in ['before','after']:
  files.append((B/('pair-'+variant+'.o'),variant+'.o'))
  commands+=['/execute /'+variant+'.o /pair.fields > /output/'+variant+'.records 2> /output/'+variant+'.stderr','echo $? > /output/'+variant+'.rc','/bin/busybox mv /output/effects.verifier /output/'+variant+'.verifier']
outputs=m.guest('pair-'+arm,image,'\n'.join(commands),files)
for name,data in outputs.items():(R/('pair-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
print(arm,len(outputs),'files')
