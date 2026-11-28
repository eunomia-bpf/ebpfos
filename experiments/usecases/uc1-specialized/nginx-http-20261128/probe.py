"""Native protocol observation through the existing realtime guest, without builds."""
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from experiments.perf.attribution.applications import SETUP,NGINX,application_files,python_runtime_files
from experiments.perf.realtime.run import execute
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
files=application_files(Path('/workspaces/store/apps/static'),('nginx',),'postgres');files.update(python_runtime_files());files['guest-http.py']=HERE/'guest-http.py'
# Reuse the exact retained configuration and start commands, before its warmup.
script=SETUP+NGINX.split('wrk --latency',1)[0]+"""
set +e
/usr/bin/python3.12 /guest-http.py > /output/probe.stdout 2>/output/probe.stderr
status=$?
nginx -p /tmp/nginx/ -c /tmp/nginx/nginx.conf -s quit
/bin/busybox dmesg > /output/dmesg
echo $status > /output/complete
exit $status
"""
subprocess.run(['sh','-n'],input=script,text=True,check=True)
(a.out/'launch.sh').write_text(script)
(a.out/'prepared.json').write_text(json.dumps(dict(tree=str(a.tree),guest_memory_mib=2048,host_cpus=[0,1,2,3],files={k:str(v) for k,v in files.items()}),indent=2)+'\n')
execute(a.tree,a.out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048),30,files,script,timeout_seconds=600)
