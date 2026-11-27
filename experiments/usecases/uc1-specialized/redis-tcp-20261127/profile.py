"""Coordinator-authorized GET-only diagnostic of the unchanged r27 component."""
import argparse,gzip,importlib.util,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('fixedget',HERE/'run.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from runtime.measure.native_trace import capture_start,capture_end
from experiments.perf.attribution.applications import runtime_dependencies
from tools.toolchain import HOME

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.preflight=False
 files,script=old.prepare(a,'candidate',a.out)
 source=(HERE/'guest-get.py').read_text()
 helper='''
def profile_tasks(label):
 rows=[]
 for pid in (OUT/'redis-server-pids').read_text().split():
  for task in Path('/proc/'+pid+'/task').iterdir():
   row=dict(pid=int(pid),tid=int(task.name))
   for n in ['stat','schedstat','status','comm']:
    try:row[n]=(task/n).read_text()
    except OSError as e:row[n]=repr(e)
   rows.append(row)
  (OUT/('redis-'+pid+'.maps')).write_text(Path('/proc/'+pid+'/maps').read_text())
 (OUT/('profile-'+label+'.json')).write_text(json.dumps(dict(monotonic_ns=time.monotonic_ns(),tasks=rows)))
'''
 source=source.replace('def main():',helper+'\ndef main():')
 source=source.replace("candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight'", "candidate=sys.argv[1]=='candidate';preflight=sys.argv[2]=='preflight'\n COMMAND[COMMAND.index('set,get')]='get'")
 source=source.replace("progress('benchmark-start')", "profile_tasks('before')\n  (OUT/'profile-kallsyms').write_text(Path('/proc/kallsyms').read_text())\n  Path('/sys/kernel/tracing/trace_marker').write_text('GET_START')\n  progress('benchmark-start')")
 source=source.replace('worker=subprocess.Popen(COMMAND,stdout=out,stderr=err)', "worker=subprocess.Popen(COMMAND,stdout=out,stderr=err)\n   (OUT/'benchmark-maps').write_text(Path('/proc/'+str(worker.pid)+'/maps').read_text())\n   (OUT/'benchmark-pid').write_text(str(worker.pid))")
 source=source.replace("result['redis_get_after']=calls()", "Path('/sys/kernel/tracing/trace_marker').write_text('GET_END')\n  profile_tasks('after')\n  result['redis_get_after']=calls()")
 guest=a.out/'profile-guest.py';guest.write_text(source);files['guest-get.py']=guest
 binary=HOME/'llvm-bpf/bin/trace-drain';
 if not binary.is_file():raise FileNotFoundError(binary)
 files['usr/local/bin/trace-drain']=binary;files.update(runtime_dependencies({'usr/local/bin/trace-drain':binary},()))
 events=('sched/sched_wakeup','sched/sched_switch')
 filters={'sched/sched_wakeup':'comm ~ "redis*" || comm ~ "io_thd*"','sched/sched_switch':'prev_comm ~ "redis*" || next_comm ~ "redis*" || prev_comm ~ "io_thd*" || next_comm ~ "io_thd*"'}
 script=script.replace('set +e\n',capture_start(events,filters=filters,stream_prefix='redis',parallel=True)+'set +e\n',1)
 script=script.replace('status=$?\n', 'status=$?\n'+capture_end('redis',streamed=True,parallel=True),1)
 subprocess.run(['sh','-n'],input=script,text=True,check=True);(a.out/'launch.sh').write_text(script)
 if a.prepare_only:return
 rips=old.execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,sampled=True,sample_interval=.1,timeout_seconds=600)
 (a.out/'profile-rips.json.gz').write_bytes(gzip.compress(json.dumps(rips).encode(),mtime=0))
 data={n:old.read(a.out,n)for n in ['get-result.json','publication.json','controller.rc','complete']}
 (a.out/'profile-result.json').write_text(json.dumps({k:json.loads(v)if k.endswith('.json')and v else v for k,v in data.items()},indent=2)+'\n')
if __name__=='__main__':main()
