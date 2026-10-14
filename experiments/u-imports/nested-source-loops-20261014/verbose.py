from pathlib import Path
import gzip,json,sys,importlib.util,shlex,time
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nested-source-loops-20261014';R=ROOT/'results/u-nested-source-loops-20261014'
spec=importlib.util.spec_from_file_location('u_regression_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
rows=[x for x in json.load(gzip.open(R/'objects.json.gz','rt')) if x['function'] in ['anon_vma_interval_tree_iter_next', 'm_next', 'parse_option_str', 'perf_event_groups_next', 'propagate_mount_busy', 'rb_next', 'rb_prev', 'strcspn', 'thermal_thresholds_handle', 'vma_interval_tree_iter_next', 'btf_ctx_arg_idx']]
for chunk,start in enumerate(range(0,len(rows),7)):
 files=[(ROOT/'.build/u-busybox-loop-group/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for x in rows[start:start+7]:
  n=x['function'];d=B/n
  for arm in ['before','after']:
   label=n+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands+=['echo BEGIN '+shlex.quote(label),'/bin/busybox timeout -s 9 60 /loader /'+shlex.quote(label+'.o')+' /output/'+shlex.quote(label)+' /'+shlex.quote(label+'.fields')+' > /output/'+shlex.quote(label+'.load.log')+' 2>&1','echo END '+shlex.quote(label)+' $?']
 result=m.guest('verbose-'+str(chunk),ROOT/'.build/p-binding-target-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
 for n,data in result.items():(R/('verbose-'+str(chunk)+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print('chunk',chunk,'files',len(result),flush=True)
