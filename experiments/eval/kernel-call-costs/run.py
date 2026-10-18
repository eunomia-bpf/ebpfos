"""Run a fixed native/count/priced/native kernel-call experiment via named links."""
from pathlib import Path
import argparse,gzip,json,sys,time
ROOT=Path(__file__).resolve().parents[3]
STATE=ROOT/'.build/wk-whole-kernel/kernel-call-costs-current.json'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('arm',choices=['native-before','counted','priced','native-after']);a=p.parse_args()
 s=json.loads(STATE.read_text());raw=Path(s['raw']);build=Path(s['build']);out=raw/'matched';out.mkdir(exist_ok=True)
 assert not(out/a.arm).exists(),'retain the first actual attempt'
 sys.path.insert(0,str(ROOT/'experiments/rt-live'));from component_run import guest
 names=['function-link','manager.o','target.o','target.fields','count-observer.o','count-plan.json','catalog.json','function-measure','plan.json','driver','driver.o']
 files={n:build/n for n in names}
 prefix='RT_LINK_COUNT_PLAN=/count-plan.json RT_LINK_COUNT_OBJECT=/count-observer.o 'if a.arm=='counted'else''
 mode='native'if a.arm.startswith('native')else'resident'
 launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\n'+prefix+'/function-measure /function-link /catalog.json /manager.o /output '+mode+' /plan.json > /output/client.log 2>&1\necho $? > /output/controller.rc\n'
 begin=time.clock_gettime_ns(time.CLOCK_MONOTONIC)
 try:guest(build/'guests',out,Path(s['image']),files,launch,a.arm,timeout_seconds=300,retire_staging=True)
 finally:(raw/(a.arm+'-host.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC)-begin,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
 rc=int(gzip.decompress((out/a.arm/'controller.rc.gz').read_bytes()));print(a.arm,rc,flush=True)
 if rc:raise SystemExit(1)
if __name__=='__main__':main()
