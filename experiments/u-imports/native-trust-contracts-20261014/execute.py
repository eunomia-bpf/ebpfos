from pathlib import Path
import gzip,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014'
spec=importlib.util.spec_from_file_location('u_trust_execute_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['native','bpf']:
 files=[(B/('fixture-'+arm+'-execute'),'execute')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 if arm=='native':commands+=['/execute > /output/execution.txt 2>&1','echo EXECUTION_RC=$?'];image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
 else:
  image=ROOT/'.build/p-busybox-open-20261014/image/arch/x86/boot/bzImage';files.append((B/'fixture-after.fields','fields.tsv'));files.extend([(B/('fixture-'+a+'.o'),'fixture-'+a+'.o') for a in ['before','after']]);commands+=['/execute /fixture-before.o /fields.tsv > /output/before.txt 2>&1','echo BEFORE_RC=$?','/bin/busybox cp /output/execution.verifier /output/before.verifier','/execute /fixture-after.o /fields.tsv > /output/execution.txt 2>&1','echo EXECUTION_RC=$?']
 if arm=='bpf':
  for label in ['null','scalar','untrusted']:
   files.append((B/(label+'.o'),label+'.o'));commands+=['/execute /'+label+'.o /fields.tsv > /output/'+label+'.txt 2>&1','echo '+label.upper()+'_RC=$?','/bin/busybox cp /output/execution.verifier /output/'+label+'.verifier']
  # The final execution log remains the successful after-object log.
  commands+=['/execute /fixture-after.o /fields.tsv > /output/execution.txt 2>&1','echo FINAL_EXECUTION_RC=$?']
 result=m.guest('execution-'+arm,image,'\n'.join(commands),files)
 for n,data in result.items():(R/('execution-'+arm+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print(arm,'files',len(result),flush=True)
