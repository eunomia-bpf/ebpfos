from pathlib import Path
import gzip,json,sys,importlib.util,shlex,time
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nested-source-loops-20261014';R=ROOT/'results/u-nested-source-loops-20261014'
spec=importlib.util.spec_from_file_location('u_regression_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
rows=[x for x in json.load(gzip.open(R/'objects.json.gz','rt')) if x['function']=='pcpu_chunk_refresh_hint'];assert len(rows)==1
for arm in ['before','after']:
 n=rows[0]['function'];d=B/n;label=n+'-'+arm
 files=[(ROOT/'.build/u-loop-regressions-20261014/stats-loader','loader'),(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/bin/busybox timeout -s 9 180 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo RETRY_RC $?']
 result=m.guest('allocator-retry-'+arm,ROOT/'.build/p-binding-target-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in result.items():(R/('allocator-retry-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,'files',len(result),flush=True)
